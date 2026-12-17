#!/usr/bin/env bash
# shutdown-decision.sh - controlled-shutdown DECISION logic example.
#
# Computes a shutdown recommendation from power state using a two-strike
# confirmation pattern, generalized from a historical UPS watchdog design:
# act only on confirmed battery state below thresholds, never on line
# power, never on unknown state.
#
# SAFETY INVARIANT (hard, by construction): this script NEVER shuts the
# host down, powers it off, reboots it, or stops services - in ANY mode.
# It prints the decision and the recommended operator action only.
# Automatic host shutdown is deliberately out of scope for this
# repository's examples. The static "safety-invariants" check in
# scripts/check enforces that no example script invokes shutdown commands.
#
# UPS status tokens follow RFC 9271 (the NUT UPS management protocol)
# section 5.1; see classify_ups_status for the full token table and the
# exact classification policy. Recognized critical indicators (LB, FSD,
# ALARM, OVER) are reported as warnings - they never silently replace the
# threshold-based decision policy, and no automatic shutdown behavior is
# introduced by recognizing them. An online status carrying condition
# indicators (e.g. OL LB) yields the narrow ALL_CLEAR_WITH_ADVISORY
# decision - never an unqualified all-clear while the UPS reports a
# condition that requires investigation.
#
# Confirmation accounting (consecutive policy): only consecutive
# below-threshold on-battery observations confirm. Any reset event
# (utility power, bypass, unknown or contradictory status, or an invalid
# power-status observation) returns the count to zero. An invalid
# observation (missing/unreadable/unparseable status) exits non-zero AND
# best-effort resets the sequence where the state can be safely
# persisted; if the state location itself is inaccessible, the failure is
# reported loudly and any prior confirmation must be treated as
# unverified. Numeric telemetry is separate: a missing/unreadable field
# is unknown (never zero, never headroom); when no valid below-threshold
# reading exists the decision never claims headroom, and ONE valid
# below-threshold reading still confirms while the other field is
# unavailable (a warning is emitted). Recovery after any reset requires
# the full fresh consecutive count, so recurring telemetry loss can
# delay a recommendation indefinitely - the deliberate tradeoff is never
# acting on stale evidence.
#
# Strike state is persisted atomically (restrictive temp file in the
# destination directory + rename with -T). The documented invocation
# model is a single sequential polling loop: atomicity protects readers
# from torn state; it does not serialize overlapping read-modify-write
# invocations.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATUS_FILE="$SCRIPT_DIR/fixtures/ups-status-ol.txt"
# Strike-state location: a per-user private directory when available; the
# TMPDIR fallback exists only for environments without a home directory.
# On multi-user hosts (and for root-timer deployments) pass --state-file
# pointing at a root-owned directory: a world-writable default location
# would let another local user pre-seed or symlink the strike state.
if [ -n "${XDG_STATE_HOME:-}" ]; then
  STATE_DIR="$XDG_STATE_HOME/local-ai"
elif [ -n "${HOME:-}" ]; then
  STATE_DIR="$HOME/.local/state/local-ai"
else
  STATE_DIR="${TMPDIR:-/tmp}/local-ai-shutdown-decision-state"
fi
STATE_FILE="$STATE_DIR/shutdown-decision.state"
CHARGE_FLOOR=20        # example thresholds - tune to YOUR UPS and load
RUNTIME_FLOOR=300      # seconds of estimated runtime remaining
CONFIRMS_REQUIRED=2    # two-strike pattern

usage() {
  cat <<'EOF'
shutdown-decision.sh - controlled-shutdown decision logic (never executes)

Usage: shutdown-decision.sh [options]
  --status-file FILE        NUT-style status file to parse (default:
                            fixtures/ups-status-ol.txt)
  --state-file FILE         strike-state file (default: a per-user private
                            state directory; pass a root-owned path for
                            multi-user or root-timer deployments; the
                            parent directory of an explicit path must
                            already exist)
  --charge-floor PCT        shutdown-candidate charge threshold, percent
                            (default 20)
  --runtime-floor SEC       shutdown-candidate runtime threshold, seconds
                            (default 300)
  --confirms-required N     consecutive confirmations required (default 2)
  -h, --help                show this help and exit

Decision categories: ALL_CLEAR, ALL_CLEAR_WITH_ADVISORY, MONITOR_BATTERY,
MONITOR_BYPASS, WAIT_AND_RECHECK, SHUTDOWN_NOW_RECOMMENDED,
NO_ACTION_ON_UNKNOWN.
Exit status: 0 = decision computed; 1 = status source missing,
unreadable, or unparseable - the confirmation sequence is broken with a
best-effort state reset when persistence allows; 2 = argument misuse
(no state mutation).
This script never shuts anything down; the decision is an operator
recommendation only.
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
norm_num() { if is_number "${1:-}"; then printf '%s' "$1"; else printf 'unknown'; fi; }

# Token-aware UPS status classification. The status is split into
# whitespace-separated NUT tokens. Identical logic in power-monitor.sh;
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
#      independent shutdown trigger would change the confirmation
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
# trimmed. Identical logic in power-monitor.sh; pinned by the regression
# controls. The key match is a LITERAL prefix (no regex metacharacters:
# a decoy "ups-status:" line never satisfies the "ups.status" key, and
# "batteryXcharge:" never satisfies "battery.charge"). Duplicate KEY
# lines: identical values collapse to that value; conflicting values are
# ambiguous and yield an empty (unknown) value with a warning.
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
# Identical logic in power-monitor.sh; pinned by the regression controls.
# Unavailable information is never interpreted as zero. Comparisons use
# awk -v variable passing; values are never interpolated into awk
# program source.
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
# handling) instead of a bare bash expansion error. Misuse exits BEFORE
# any state-path handling: CLI misuse never mutates state.
while [ $# -gt 0 ]; do
  case "$1" in
    --status-file)
      STATUS_FILE="${2:-}"
      [ -n "$STATUS_FILE" ] || { echo "shutdown-decision: --status-file requires a value" >&2; exit 2; }
      shift 2 ;;
    --state-file)
      STATE_FILE="${2:-}"
      [ -n "$STATE_FILE" ] || { echo "shutdown-decision: --state-file requires a value" >&2; exit 2; }
      shift 2 ;;
    --charge-floor)
      CHARGE_FLOOR="${2:-}"
      [ -n "$CHARGE_FLOOR" ] || { echo "shutdown-decision: --charge-floor requires a value" >&2; exit 2; }
      shift 2 ;;
    --runtime-floor)
      RUNTIME_FLOOR="${2:-}"
      [ -n "$RUNTIME_FLOOR" ] || { echo "shutdown-decision: --runtime-floor requires a value" >&2; exit 2; }
      shift 2 ;;
    --confirms-required)
      CONFIRMS_REQUIRED="${2:-}"
      [ -n "$CONFIRMS_REQUIRED" ] || { echo "shutdown-decision: --confirms-required requires a value" >&2; exit 2; }
      shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "shutdown-decision: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

# Flag validation at parse time: a non-numeric threshold would make the
# awk comparison misbehave silently, and a non-integer strike count would
# die inside [ -ge ]; misuse must fail loudly (exit 2).
for v in "$CHARGE_FLOOR" "$RUNTIME_FLOOR"; do
  if ! is_number "$v"; then
    echo "shutdown-decision: --charge-floor/--runtime-floor must be numeric (got '$v')" >&2
    exit 2
  fi
done
case "$CONFIRMS_REQUIRED" in
  ''|*[!0-9]*)
    echo "shutdown-decision: --confirms-required must be a positive integer (got '$CONFIRMS_REQUIRED')" >&2
    exit 2 ;;
esac
[ "$CONFIRMS_REQUIRED" -ge 1 ] || {
  echo "shutdown-decision: --confirms-required must be >= 1 (got '$CONFIRMS_REQUIRED')" >&2
  exit 2
}

# --- state-path safety (before any observation) ----------------------------
# Safety refusals never mutate state. The invalid-observation path below
# needs a usable state location to break the confirmation sequence.
if [ -L "$STATE_FILE" ]; then
  echo "shutdown-decision: refusing to use a symlinked state file: $STATE_FILE" >&2
  exit 1
fi
# Only materialize the DEFAULT state directory. An explicit --state-file
# override must stay side-effect-free: its parent directory must already
# exist, and creating an unrelated default directory would be a surprise.
if [ "$STATE_FILE" = "$STATE_DIR/shutdown-decision.state" ]; then
  # umask 077 inside a subshell: every directory mkdir -p CREATES (the
  # leaf and any missing intermediates) comes up private (700), while
  # existing directories are never chmod'ed (SC2174: mkdir -p -m applies
  # the mode only to the deepest directory, and only when it creates it).
  (umask 077; mkdir -p "$STATE_DIR")
fi

# Temporary-file lifecycle: STATE_TMP is set while a temp file exists; the
# EXIT trap removes it on every exit path, and INT/TERM are trapped so an
# interrupted run also cleans up (the EXIT trap then fires via exit).
STATE_TMP=""
_state_tmp_cleanup() {
  if [ -n "$STATE_TMP" ] && [ -e "$STATE_TMP" ]; then
    rm -f -- "$STATE_TMP" 2>/dev/null || true
  fi
}
trap _state_tmp_cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# save_strikes VALUE - atomically persist the strike count.
#
# Mechanism: a restrictive (600) temporary file in the DESTINATION
# directory (mktemp), canonical content written and read back for
# verification, then an atomic rename over the destination. Readers
# therefore never observe a partial state file, and a replacement that
# fails before the rename leaves the previous valid state intact.
# Failures propagate with a readable message and a non-zero exit (via
# set -e); success is never claimed after a failure. On success the
# in-memory counter is synced, so the operator-facing confirmation line
# always reflects the successfully persisted state.
#
# Scope, stated plainly:
#   - atomic VISIBILITY, not crash durability: no fsync is performed.
#     After sudden power loss the destination may hold the last renamed
#     value, an older value, or invalid content. Invalid content is
#     rejected by the read path (strikes reset to 0). A lost
#     confirmation delays a later recommendation; a lost RESET can
#     leave a stale-high count that would advance a subsequent
#     recommendation earlier than a fully durable record would justify.
#     Full crash durability (fsync of file and directory) is
#     deliberately not implemented.
#   - the rename uses mv -T: GNU mv without -T treats an existing
#     directory destination as a target DIRECTORY and would move the
#     temp file inside it while returning success (verified against GNU
#     coreutils 9.7) - contradicting the guarantee below. With -T the
#     destination is treated strictly as a file: a destination that
#     became a directory between validation and replacement fails the
#     replacement, the failure propagates, and the temp file is cleaned
#     up. rename(2) within the destination directory has no copy
#     fallback, so a zero exit from mv -T means the destination entry
#     is the verified temp file - successful persistence always refers
#     to the intended destination file.
#   - trust model: the state directory and its parent path components
#     must be private and trusted. rename() never follows a symlink at
#     the destination path itself, but a directory an attacker can
#     write to is outside this protection - hence the --state-file
#     guidance for multi-user hosts (the TMPDIR fallback for
#     home-less environments shares the same world-writable caution).
#   - the documented invocation model is a single sequential polling loop
#     (interval timer or cron). Atomic replacement does not serialize
#     overlapping read-modify-write invocations: concurrent invocations
#     cannot tear or corrupt the state file, but a confirmation from an
#     overlapping cycle can be lost. Serialize the invoker if your
#     deployment can overlap polls.
save_strikes() {
  local dest="$STATE_FILE" dir value="$1" verified
  dir="$(dirname -- "$dest")"
  if [ ! -d "$dir" ]; then
    echo "shutdown-decision: state directory does not exist: $dir" >&2
    return 1
  fi
  if [ ! -w "$dir" ]; then
    echo "shutdown-decision: state directory is not writable: $dir" >&2
    return 1
  fi
  # Reject non-regular destinations (directory, FIFO, device, socket):
  # opening a FIFO for write would block forever, and a rename over a
  # directory would not be the intended replacement. Symlinked state
  # files are already refused above; rename() never follows a symlink at
  # the destination path, so a symlink appearing later cannot be written
  # through.
  if [ -e "$dest" ] && [ ! -f "$dest" ]; then
    echo "shutdown-decision: refusing non-regular state file: $dest" >&2
    return 1
  fi
  STATE_TMP="$(mktemp -- "$dir/.shutdown-decision.state.XXXXXX")" || {
    echo "shutdown-decision: cannot create a temporary state file in $dir" >&2
    STATE_TMP=""
    return 1
  }
  if ! chmod 600 -- "$STATE_TMP"; then
    echo "shutdown-decision: cannot restrict permissions on $STATE_TMP" >&2
    return 1
  fi
  if ! printf '%s\n' "$value" > "$STATE_TMP"; then
    echo "shutdown-decision: failed writing the temporary state file" >&2
    return 1
  fi
  verified="$(cat -- "$STATE_TMP" 2>/dev/null)" || verified="<unreadable>"
  if [ "$verified" != "$value" ]; then
    echo "shutdown-decision: temporary state file failed read-back verification" >&2
    return 1
  fi
  if ! mv -fT -- "$STATE_TMP" "$dest"; then
    echo "shutdown-decision: failed to atomically replace the state file: $dest" >&2
    return 1
  fi
  STATE_TMP=""
  strikes="$value"
}

# invalid_observation - an attempted observation that fails to establish
# a valid power-source state breaks the consecutive-confirmation
# sequence (Phase 6Q.2 Q-06). The reset is best-effort: where the state
# location itself is inaccessible the failure is reported loudly and any
# prior confirmation must be treated as unverified - success is never
# claimed falsely. Exit status stays 1 (unparseable/unavailable status
# source), distinct from CLI misuse (exit 2, no state mutation).
invalid_observation() {
  if save_strikes 0; then
    echo "shutdown-decision: invalid power-status observation; confirmation sequence broken (strikes reset)" >&2
  else
    echo "shutdown-decision: invalid power-status observation AND the confirmation sequence could NOT be reset (state location inaccessible) - treat any prior confirmation as unverified" >&2
  fi
  exit 1
}

# --- observe ---------------------------------------------------------------
if [ ! -f "$STATUS_FILE" ]; then
  echo "shutdown-decision: status file not found: $STATUS_FILE" >&2
  invalid_observation
fi
status="$(getval ups.status "$STATUS_FILE")"
charge="$(getval battery.charge "$STATUS_FILE")"
runtime="$(getval battery.runtime "$STATUS_FILE")"
if [ -z "$status" ]; then
  echo "shutdown-decision: no usable ups.status value in $STATUS_FILE (missing, blank, whitespace-only, or ambiguous duplicate)" >&2
  invalid_observation
fi

# --- strike state load (valid observation only) ----------------------------
# Validate the ORIGINAL contents before any numeric use: pre-stripping
# invalid characters (the old tr -dc '0-9') let malformed state such as
# "error1" become a valid strike count. Canonical form: "0" or a
# leading-nonzero run of digits, at most 9 digits so the increment
# below can never overflow; empty content means no state recorded.
# Mixed text, signs, whitespace, multiple lines, leading zeros and
# oversized values are rejected and never contribute toward a shutdown
# recommendation (strikes stays 0). Trailing newlines are the format
# save_strikes writes; command substitution strips them.
strikes=0
if [ -f "$STATE_FILE" ]; then
  candidate="$(cat "$STATE_FILE")"
  case "$candidate" in
    ''|0) strikes=0 ;;
    *[!0-9]*|0*)
      echo "shutdown-decision: ignoring non-canonical strike state in $STATE_FILE" >&2 ;;
    [1-9]*)
      if [ "${#candidate}" -le 9 ]; then
        strikes="$candidate"
      else
        echo "shutdown-decision: ignoring non-canonical strike state in $STATE_FILE" >&2
      fi ;;
  esac
fi

# --- classify ---------------------------------------------------------------
# Token-aware classification with the exact policy documented above (see
# classify_ups_status; identical logic in power-monitor.sh, pinned by the
# regression-control matrix). Plain function call, not a command
# substitution: the globals must survive into this shell.
classify_ups_status "$status"
state="$UPS_STATE"
if [ -n "$UPS_WARN" ]; then
  echo "warning: $UPS_WARN" >&2
fi

decision=""
action=""
case "$state" in
  ON_LINE)
    save_strikes 0
    if [ -n "$UPS_WARN" ]; then
      # Q-08: the power source is healthy, but condition indicators
      # (LB/FSD/ALARM/OVER/RB) demand investigation - never an
      # unqualified all-clear. No confirmation is ever created here.
      decision="ALL_CLEAR_WITH_ADVISORY"
      action="utility power is online, but the UPS reports condition indicator(s) - investigate the warning(s) rather than treat this as an all-clear; the power source alone indicates no shutdown"
    else
      decision="ALL_CLEAR"
      action="no action; utility power is healthy"
    fi
    ;;
  BYPASS)
    save_strikes 0
    decision="MONITOR_BYPASS"
    action="investigate: bypass means no battery protection; do not plan shutdown on UPS state"
    ;;
  UNKNOWN)
    save_strikes 0
    decision="NO_ACTION_ON_UNKNOWN"
    action="investigate UPS telemetry; never act on unknown state"
    ;;
  ON_BATTERY)
    below=""
    telemetry_unknown=0
    classify_telemetry "$charge" "$CHARGE_FLOOR" 100
    case "$TEL_VERDICT" in
      low) below="${below:+$below, }charge ${charge}% <= ${CHARGE_FLOOR}%" ;;
      missing)
        telemetry_unknown=1
        echo "warning: charge telemetry unavailable; treated as unknown, not below floor" >&2 ;;
      nonnumeric)
        telemetry_unknown=1
        echo "warning: charge telemetry not numeric ('$charge'); treated as unknown, not below floor" >&2 ;;
      out-of-range)
        telemetry_unknown=1
        echo "warning: charge telemetry out of the documented 0-100% range ('$charge'); treated as unknown, not below floor" >&2 ;;
    esac
    classify_telemetry "$runtime" "$RUNTIME_FLOOR" ""
    case "$TEL_VERDICT" in
      low) below="${below:+$below, }runtime ${runtime}s <= ${RUNTIME_FLOOR}s" ;;
      missing)
        telemetry_unknown=1
        echo "warning: runtime telemetry unavailable; treated as unknown, not below floor" >&2 ;;
      nonnumeric)
        telemetry_unknown=1
        echo "warning: runtime telemetry not numeric ('$runtime'); treated as unknown, not below floor" >&2 ;;
    esac
    if [ -n "$below" ]; then
      strikes=$((strikes + 1))
      save_strikes "$strikes"
      if [ "$strikes" -ge "$CONFIRMS_REQUIRED" ]; then
        decision="SHUTDOWN_NOW_RECOMMENDED"
        action="operator: begin a controlled shutdown now (this script will not execute it)"
      else
        decision="WAIT_AND_RECHECK"
        action="confirmation $strikes of $CONFIRMS_REQUIRED; re-evaluate on the next poll before concluding"
      fi
    else
      save_strikes 0
      decision="MONITOR_BATTERY"
      if [ "$telemetry_unknown" -eq 1 ]; then
        action="on battery; telemetry unknown (charge/runtime unavailable or not numeric) - investigate rather than assume headroom"
      else
        action="on battery but above thresholds; keep monitoring"
      fi
    fi
    ;;
  *)
    # Defensive fallback: classify_ups_status always yields one of the
    # four states; the fallback keeps every branch printing a complete,
    # consistent output even if that contract is ever broken.
    save_strikes 0
    decision="NO_ACTION_ON_UNKNOWN"
    action="investigate UPS telemetry; never act on unknown state"
    ;;
esac

echo "DECISION: $decision"
echo "power-state: $state (charge=$(norm_num "$charge"), runtime=$(norm_num "$runtime")s)"
echo "confirmation-strikes: $strikes/$CONFIRMS_REQUIRED"
echo "recommended-operator-action: $action"
echo "[invariant] this script never executes shutdown, power-off, reboot, or service-stop actions"

exit 0