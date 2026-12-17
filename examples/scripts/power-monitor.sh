#!/usr/bin/env bash
# power-monitor.sh - power-state monitoring example (read-only; never acts).
#
# Parses NUT-style status output (the `upsc <ups>` key: value format) and
# classifies the power state, printing a recommendation category for a
# monitoring loop or dashboard. This script NEVER controls power, services,
# or the host - it observes and reports only. Decision logic with
# confirmation patterns lives in shutdown-decision.sh (which also never
# executes anything); this script keeps no state, so an invalid
# observation simply exits non-zero here.
#
# UPS status tokens follow RFC 9271 (the NUT UPS management protocol)
# section 5.1; see classify_ups_status for the full token table and the
# exact classification policy (identical to shutdown-decision.sh).
# Recognized critical indicators (LB, FSD, ALARM, OVER) are reported as
# warnings - observing and reporting them changes no recommendation
# policy silently. An online status carrying condition indicators (e.g.
# OL LB) yields the narrow MONITOR_ADVISORY recommendation, never an
# unqualified NO_ACTION while the UPS reports a condition that requires
# investigation.
#
# Defaults parse the synthetic fixture status file. The --upsc path queries
# a real UPS through NUT's upsc(8); the repository quality gate never runs
# that path (no UPS interaction is authorized from this repository).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATUS_FILE="$SCRIPT_DIR/fixtures/ups-status-ol.txt"
UPSC_NAME=""
CHARGE_FLOOR=20      # example thresholds - tune to YOUR UPS and load
RUNTIME_FLOOR=300    # (seconds of estimated runtime remaining)

usage() {
  cat <<'EOF'
power-monitor.sh - power-state monitoring (read-only; never acts)

Usage: power-monitor.sh [options]
  --status-file FILE  NUT-style status file to parse (default:
                      fixtures/ups-status-ol.txt)
  --upsc NAME         query a real UPS via upsc(8) instead of a file
                      (requires NUT tools; not exercised by the gate)
  --charge-floor PCT  battery-charge warning threshold, percent (default 20)
  --runtime-floor SEC battery-runtime warning threshold, seconds (default 300)
  -h, --help          show this help and exit

Prints POWER-STATE classification plus observed values and a
recommendation category. Recommendation categories: NO_ACTION,
MONITOR_ADVISORY, PREPARE_SHUTDOWN, MONITOR_BATTERY, MONITOR_BYPASS,
NO_ACTION_ON_UNKNOWN. Exit status: 0 = status parsed; 1 = status
source missing or unparseable; 2 = argument misuse (no state exists to
mutate).
EOF
}

# Numeric telemetry guard: non-numeric charge/runtime values (e.g. NUT
# "NaN" when the fuel gauge is unavailable) are unknown, never zero.
is_number() {
  case "${1:-}" in
    ''|*[!0-9.]*) return 1 ;;
    .|..|*.*.*) return 1 ;;
  esac
  return 0
}

# Token-aware UPS status classification. The status is split into
# whitespace-separated NUT tokens. Identical logic in shutdown-decision.sh;
# the regression-control matrix pins both copies (callers MUST invoke this
# as a plain function call - the globals do not survive a subshell).
#
# Supported tokens: the RFC 9271 (NUT) section 5.1 status symbols
#   ALARM BOOST BYPASS CAL CHRG COMM DISCHRG FSD LB NOCOMM OB OFF OL
#   OVER RB TEST TICK TOCK TRIM
# plus the legacy ON_LINE alias this repository's examples have always
# accepted (RFC 9271's spelling is OL; ON_LINE maps to the same online
# semantics and is kept for compatibility).
#
# Sets two globals:
#   UPS_STATE  ON_LINE | ON_BATTERY | BYPASS | UNKNOWN
#   UPS_WARN   indicator/contradiction/unsupported-token warnings ("" when none)
#
# Policy (exact rules, in evaluation order):
#   1. ANY unsupported token -> UNKNOWN, token(s) listed in the warning
#      (never silently discarded, never healthy).
#   2. NOCOMM (no effective contact) or OFF (UPS off; does not react to
#      public-power failure) -> UNKNOWN: telemetry or protection cannot
#      be trusted, whatever else the status claims.
#   3. Contradictory primary power-source information -> UNKNOWN with an
#      explicit contradictory-status warning. Contradictory sources must
#      never establish confirmed battery operation - in particular never
#      a battery confirmation:
#        OL/ON_LINE with OB      (mutually exclusive primary states)
#        OL/ON_LINE with DISCHRG (discharge implies a battery source)
#        OB with BYPASS          (bypass disconnects the backup)
#        DISCHRG with BYPASS     (discharge implies a battery source;
#                                 bypass disconnects the backup)
#        CHRG with DISCHRG       (mutually exclusive indicators)
#      Legitimate, unambiguous combinations are preserved: OB with
#      DISCHRG or CHRG; OL/ON_LINE with CHRG; OL/ON_LINE with BYPASS
#      (mains-derived in both - the unprotected-bypass semantics still
#      win the classification).
#   4. Conservative priority: battery (explicit OB only) > bypass >
#      online (OL, ON_LINE). DISCHRG is a discharge indicator, not a
#      primary source: RFC 9271 says it usually implies OB (with a
#      documented OFF exception), but this conservative
#      recommendation-only reference requires explicit OB evidence
#      before an observation can contribute a battery confirmation.
#      DISCHRG without OB classifies UNKNOWN with an
#      insufficient-primary-source warning - no confirmation. CHRG,
#      COMM, BOOST, TRIM, CAL, TEST, TICK, TOCK and RB are indicators,
#      never a state by themselves; indicator-only statuses are
#      UNKNOWN.
#   5. LB (low battery), FSD (forced-shutdown sequence begun), ALARM
#      (intervention required), OVER (overloaded) and RB (replace
#      battery) are reported as warnings. Treating any of them as an
#      independent shutdown trigger would change the recommendation
#      policy; that is a deliberate owner decision, not a silent
#      behavior change of this example.
classify_ups_status() {
  local status="$1" token
  UPS_STATE="UNKNOWN"
  UPS_WARN=""
  local saw_online=0 saw_ob=0 saw_dischg=0 saw_bypass=0 saw_chrg=0
  local saw_off=0 saw_nocomm=0 saw_token=0
  local -a tokens=() unsupported=()
  local i joined conflicts
  read -r -a tokens <<< "$status"
  for ((i = 0; i < ${#tokens[@]}; i++)); do
    token="${tokens[i]}"
    saw_token=1
    case "$token" in
      OL|ON_LINE) saw_online=1 ;;
      OB) saw_ob=1 ;;
      DISCHRG) saw_dischg=1 ;;
      BYPASS) saw_bypass=1 ;;
      OFF) saw_off=1 ;;
      NOCOMM) saw_nocomm=1 ;;
      CHRG) saw_chrg=1 ;;
      COMM|BOOST|TRIM|CAL|TEST|TICK|TOCK) ;;
      LB) UPS_WARN="${UPS_WARN:+$UPS_WARN; }low-battery indication (LB): battery below the UPS's chosen limit" ;;
      FSD) UPS_WARN="${UPS_WARN:+$UPS_WARN; }forced-shutdown indication (FSD): the UPS shutdown sequence has begun" ;;
      ALARM) UPS_WARN="${UPS_WARN:+$UPS_WARN; }ALARM: the UPS reports it requires intervention" ;;
      OVER) UPS_WARN="${UPS_WARN:+$UPS_WARN; }OVER: load beyond the UPS's normal operating maximum" ;;
      RB) UPS_WARN="${UPS_WARN:+$UPS_WARN; }RB: the UPS reports its battery should be replaced" ;;
      *) unsupported+=("$token") ;;
    esac
  done
  if [ "${#unsupported[@]}" -gt 0 ]; then
    joined="$(printf '%s, ' "${unsupported[@]}")"
    joined="${joined%, }"
    UPS_WARN="${UPS_WARN:+$UPS_WARN; }unsupported status token(s): $joined"
    return
  fi
  if [ "$saw_token" -ne 1 ]; then
    UPS_WARN="status carries no tokens"
    return
  fi
  if [ "$saw_nocomm" -eq 1 ]; then
    UPS_WARN="${UPS_WARN:+$UPS_WARN; }NOCOMM: no effective contact with the UPS - telemetry unreliable"
    return
  fi
  if [ "$saw_off" -eq 1 ]; then
    UPS_WARN="${UPS_WARN:+$UPS_WARN; }OFF: the UPS is off and does not react to public-power failure (exact meaning is model-dependent)"
    return
  fi
  # Contradictory primary power-source information (Phase 6Q.2 Q-05):
  # never establish a confirmed source - in particular never a battery
  # confirmation. UNKNOWN + an explicit warning; the comment block above
  # documents the exact contradiction pairs and the preserved legitimate
  # combinations.
  conflicts=""
  if [ "$saw_online" -eq 1 ] && [ "$saw_ob" -eq 1 ]; then
    conflicts="${conflicts:+$conflicts; }contradictory status: online (OL/ON_LINE) with on-battery (OB)"
  fi
  if [ "$saw_online" -eq 1 ] && [ "$saw_dischg" -eq 1 ]; then
    conflicts="${conflicts:+$conflicts; }contradictory status: online (OL/ON_LINE) with discharging (DISCHRG)"
  fi
  if [ "$saw_ob" -eq 1 ] && [ "$saw_bypass" -eq 1 ]; then
    conflicts="${conflicts:+$conflicts; }contradictory status: on-battery (OB) with bypass (BYPASS disconnects the backup)"
  fi
  if [ "$saw_dischg" -eq 1 ] && [ "$saw_bypass" -eq 1 ]; then
    conflicts="${conflicts:+$conflicts; }contradictory status: discharging (DISCHRG) with bypass (BYPASS)"
  fi
  if [ "$saw_chrg" -eq 1 ] && [ "$saw_dischg" -eq 1 ]; then
    conflicts="${conflicts:+$conflicts; }contradictory status: charging (CHRG) with discharging (DISCHRG)"
  fi
  if [ -n "$conflicts" ]; then
    UPS_WARN="${UPS_WARN:+$UPS_WARN; }$conflicts"
    return
  fi
  # Phase 6R.1 Q-09: a discharge indicator without explicit OB evidence
  # never establishes battery operation in this conservative
  # recommendation-only reference implementation - UNKNOWN with an
  # explicit insufficient-primary-source warning, no confirmation.
  if [ "$saw_dischg" -eq 1 ] && [ "$saw_ob" -eq 0 ]; then
    UPS_WARN="${UPS_WARN:+$UPS_WARN; }insufficient primary source: DISCHRG indicates discharge but no explicit OB on-battery status is present; discharge-only evidence never confirms a battery shutdown"
    return
  fi
  if [ "$saw_ob" -eq 1 ]; then
    UPS_STATE="ON_BATTERY"
  elif [ "$saw_bypass" -eq 1 ]; then
    UPS_STATE="BYPASS"
  elif [ "$saw_online" -eq 1 ]; then
    UPS_STATE="ON_LINE"
  fi
}

# getval KEY FILE - value of a "KEY: value" line (NUT upsc format),
# trimmed. Identical logic in shutdown-decision.sh; pinned by the
# regression controls. The key match is a LITERAL prefix (no regex
# metacharacters: a decoy "ups-status:" line never satisfies the
# "ups.status" key, and "batteryXcharge:" never satisfies
# "battery.charge"). Duplicate KEY lines: identical values collapse to
# that value; conflicting values are ambiguous and yield an empty
# (unknown) value with a warning.
getval() {
  awk -v key="$1" '
    index($0, key ":") == 1 {
      n++
      v = substr($0, length(key) + 2)
      sub(/^[ \t]+/, "", v)
      sub(/[ \t\r]+$/, "", v)
      if (n == 1) { first = v }
      else if (v != first) { amb = 1 }
    }
    END {
      if (n > 1 && amb) {
        printf "getval: ambiguous duplicate %s line(s); treating the field as unknown\n", key > "/dev/stderr"
        print ""
      } else if (n >= 1) {
        print first
      }
    }
  ' "$2" || true
}

# Classify one telemetry field against its floor. Sets TEL_VERDICT:
#   low          numeric, within the documented range, <= floor
#   ok           numeric, within the documented range, > floor
#   missing      absent or blank
#   nonnumeric   present but not a valid number (e.g. NUT "NaN")
#   out-of-range numeric but outside the field's documented range
# Identical logic in shutdown-decision.sh; pinned by the regression
# controls. Unavailable information is never interpreted as zero.
# Comparisons use awk -v variable passing; values are never interpolated
# into awk program source.
classify_telemetry() {
  # $1 = raw value ("" when absent), $2 = floor, $3 = documented maximum
  # ("" = no maximum; charge is 0-100%, runtime seconds have no ceiling)
  local value="$1" floor="$2" max="$3"
  if [ -z "$value" ]; then
    TEL_VERDICT="missing"
    return 0
  fi
  if ! is_number "$value"; then
    TEL_VERDICT="nonnumeric"
    return 0
  fi
  if [ -n "$max" ] && ! awk -v v="$value" -v m="$max" 'BEGIN { exit !(v <= m) }'; then
    TEL_VERDICT="out-of-range"
    return 0
  fi
  if awk -v v="$value" -v f="$floor" 'BEGIN { exit !(v <= f) }'; then
    TEL_VERDICT="low"
    return 0
  fi
  TEL_VERDICT="ok"
}

# Option parsing: every option requires a value; misuse fails loudly with
# a prefixed message and exit 2 (consistent with unknown-argument
# handling) instead of a bare bash expansion error.
while [ $# -gt 0 ]; do
  case "$1" in
    --status-file)
      STATUS_FILE="${2:-}"
      [ -n "$STATUS_FILE" ] || { echo "power-monitor: --status-file requires a value" >&2; exit 2; }
      shift 2 ;;
    --upsc)
      UPSC_NAME="${2:-}"
      [ -n "$UPSC_NAME" ] || { echo "power-monitor: --upsc requires a value" >&2; exit 2; }
      shift 2 ;;
    --charge-floor)
      CHARGE_FLOOR="${2:-}"
      [ -n "$CHARGE_FLOOR" ] || { echo "power-monitor: --charge-floor requires a value" >&2; exit 2; }
      shift 2 ;;
    --runtime-floor)
      RUNTIME_FLOOR="${2:-}"
      [ -n "$RUNTIME_FLOOR" ] || { echo "power-monitor: --runtime-floor requires a value" >&2; exit 2; }
      shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "power-monitor: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

# Threshold validation at parse time: a non-numeric floor would make the
# awk comparison misbehave silently; misuse must fail loudly (exit 2).
for v in "$CHARGE_FLOOR" "$RUNTIME_FLOOR"; do
  if ! is_number "$v"; then
    echo "power-monitor: --charge-floor/--runtime-floor must be numeric (got '$v')" >&2
    exit 2
  fi
done

if [ -n "$UPSC_NAME" ]; then
  command -v upsc >/dev/null 2>&1 || { echo "power-monitor: upsc not found (install NUT tools for the real-query path)" >&2; exit 1; }
  status_src="$(mktemp "${TMPDIR:-/tmp}/power-monitor-upsc.XXXXXX")"
  trap 'rm -f "$status_src"' EXIT
  upsc "$UPSC_NAME" > "$status_src" 2>/dev/null || { echo "power-monitor: upsc query failed for: $UPSC_NAME" >&2; exit 1; }
  STATUS_FILE="$status_src"
  SOURCE="upsc:$UPSC_NAME"
else
  SOURCE="file:$STATUS_FILE"
fi

[ -f "$STATUS_FILE" ] || { echo "power-monitor: status file not found: $STATUS_FILE" >&2; exit 1; }

status="$(getval ups.status "$STATUS_FILE")"
charge="$(getval battery.charge "$STATUS_FILE")"
runtime="$(getval battery.runtime "$STATUS_FILE")"

if [ -z "$status" ]; then
  echo "power-monitor: no ups.status line found in $SOURCE - status source unparseable" >&2
  exit 1
fi

# Token-aware classification with the exact policy documented above (see
# classify_ups_status; identical logic in shutdown-decision.sh, pinned by
# the regression-control matrix). Plain function call, not a command
# substitution: the globals must survive into this shell.
classify_ups_status "$status"
state="$UPS_STATE"
warn="$UPS_WARN"

recommendation="NO_ACTION"
case "$state" in
  ON_LINE)
    if [ -n "$warn" ]; then
      # Q-08: online power, but condition indicators (LB/FSD/ALARM/
      # OVER/RB) demand investigation - the recommendation reflects the
      # warning instead of an unqualified NO_ACTION.
      recommendation="MONITOR_ADVISORY"
    else
      recommendation="NO_ACTION"
    fi
    ;;
  ON_BATTERY)
    low=""
    classify_telemetry "$charge" "$CHARGE_FLOOR" 100
    case "$TEL_VERDICT" in
      low) low="charge" ;;
      missing) warn="${warn:+$warn; }charge telemetry unavailable; treated as unknown, not below floor" ;;
      nonnumeric) warn="${warn:+$warn; }charge telemetry not numeric ('$charge'); treated as unknown, not below floor" ;;
      out-of-range) warn="${warn:+$warn; }charge telemetry out of the documented 0-100% range ('$charge'); treated as unknown, not below floor" ;;
    esac
    classify_telemetry "$runtime" "$RUNTIME_FLOOR" ""
    case "$TEL_VERDICT" in
      low) low="${low:+$low+}runtime" ;;
      missing) warn="${warn:+$warn; }runtime telemetry unavailable; treated as unknown, not below floor" ;;
      nonnumeric) warn="${warn:+$warn; }runtime telemetry not numeric ('$runtime'); treated as unknown, not below floor" ;;
    esac
    if [ -n "$low" ]; then
      recommendation="PREPARE_SHUTDOWN"
    else
      recommendation="MONITOR_BATTERY"
    fi
    ;;
  BYPASS)
    warn="${warn:+$warn; }UPS in bypass: no battery protection - investigate"
    recommendation="MONITOR_BYPASS"
    ;;
  UNKNOWN)
    warn="${warn:+$warn; }no classifiable power-source state: never act on unknown state; investigate UPS telemetry"
    recommendation="NO_ACTION_ON_UNKNOWN"
    ;;
  *)
    # Defensive fallback: classify_ups_status always yields one of the
    # four states; the fallback keeps every branch printing a complete,
    # consistent output even if that contract is ever broken.
    warn="${warn:+$warn; }no classifiable power-source state: never act on unknown state; investigate UPS telemetry"
    recommendation="NO_ACTION_ON_UNKNOWN"
    ;;
esac

echo "POWER-STATE: $state (source: $SOURCE)"
[ -n "$charge" ] && echo "battery.charge: $charge"
[ -n "$runtime" ] && echo "battery.runtime: $runtime"
echo "thresholds: charge<=$CHARGE_FLOOR% or runtime<=${RUNTIME_FLOOR}s"
echo "recommendation: $recommendation"
[ -n "$warn" ] && echo "warning: $warn" >&2

exit 0