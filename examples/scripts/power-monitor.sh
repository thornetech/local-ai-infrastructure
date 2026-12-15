#!/usr/bin/env bash
# power-monitor.sh - power-state monitoring example (read-only; never acts).
#
# Parses NUT-style status output (the `upsc <ups>` key: value format) and
# classifies the power state, printing a recommendation category for a
# monitoring loop or dashboard. This script NEVER controls power, services,
# or the host - it observes and reports only. Decision logic with
# confirmation patterns lives in shutdown-decision.sh (which also never
# executes anything).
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
recommendation category. Exit status: 0 = status parsed; 1 = status
source missing or unparseable.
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
# whitespace-separated NUT tokens; ANY token outside the supported set
# makes the whole status UNKNOWN - an unknown or malformed status never
# silently becomes a healthy online state. Conservative priority:
# battery/discharge conditions (OB, DISCHRG) outrank bypass, which
# outranks online (OL, ON_LINE); CHRG is a charging indicator and never
# a state by itself. Supported tokens: OL ON_LINE OB DISCHRG CHRG
# BYPASS. Identical logic in power-monitor.sh and shutdown-decision.sh;
# the regression-control matrix pins both copies.
classify_ups_status() {
  local status="$1" token
  local saw_online=0 saw_battery=0 saw_bypass=0 saw_token=0
  local -a tokens=()
  local i
  read -r -a tokens <<< "$status"
  for ((i = 0; i < ${#tokens[@]}; i++)); do
    token="${tokens[i]}"
    saw_token=1
    case "$token" in
      OL|ON_LINE) saw_online=1 ;;
      OB|DISCHRG) saw_battery=1 ;;
      BYPASS) saw_bypass=1 ;;
      CHRG) ;;
      *) printf 'UNKNOWN'; return ;;
    esac
  done
  [ "$saw_token" -eq 1 ] || { printf 'UNKNOWN'; return; }
  if [ "$saw_battery" -eq 1 ]; then
    printf 'ON_BATTERY'
  elif [ "$saw_bypass" -eq 1 ]; then
    printf 'BYPASS'
  elif [ "$saw_online" -eq 1 ]; then
    printf 'ON_LINE'
  else
    printf 'UNKNOWN'
  fi
}

while [ $# -gt 0 ]; do
  case "$1" in
    --status-file) STATUS_FILE="${2:?--status-file requires a value}"; shift 2 ;;
    --upsc) UPSC_NAME="${2:?--upsc requires a value}"; shift 2 ;;
    --charge-floor) CHARGE_FLOOR="${2:?--charge-floor requires a value}"; shift 2 ;;
    --runtime-floor) RUNTIME_FLOOR="${2:?--runtime-floor requires a value}"; shift 2 ;;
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

getval() {
  # getval KEY FILE - value of "KEY: value" (NUT upsc format), trimmed.
  grep -m1 "^$1:" "$2" 2>/dev/null | cut -d: -f2- | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' || true
}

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

# Token-aware classification with conservative priority (see
# classify_ups_status; identical logic in shutdown-decision.sh, pinned by
# the regression-control matrix).
state="$(classify_ups_status "$status")"

recommendation="NO_ACTION"
warn=""
case "$state" in
  ON_LINE)
    recommendation="NO_ACTION"
    ;;
  ON_BATTERY)
    low=""
    if [ -n "$charge" ] && ! is_number "$charge"; then warn="${warn:+$warn; }charge telemetry not numeric ('$charge'); treated as unknown, not below floor"; fi
    if [ -n "$runtime" ] && ! is_number "$runtime"; then warn="${warn:+$warn; }runtime telemetry not numeric ('$runtime'); treated as unknown, not below floor"; fi
    if [ -n "$charge" ] && is_number "$charge" && awk "BEGIN{exit !($charge <= $CHARGE_FLOOR)}"; then low="charge"; fi
    if [ -n "$runtime" ] && is_number "$runtime" && awk "BEGIN{exit !($runtime <= $RUNTIME_FLOOR)}"; then low="${low:+$low+}runtime"; fi
    if [ -n "$low" ]; then
      recommendation="PREPARE_SHUTDOWN"
    else
      recommendation="MONITOR_BATTERY"
    fi
    ;;
  BYPASS)
    recommendation="MONITOR_BYPASS"
    warn="UPS in bypass: no battery protection - investigate"
    ;;
  UNKNOWN)
    recommendation="NO_ACTION_ON_UNKNOWN"
    warn="unrecognized status '$status': never act on unknown state; investigate UPS telemetry"
    ;;
esac

echo "POWER-STATE: $state (source: $SOURCE)"
[ -n "$charge" ] && echo "battery.charge: $charge"
[ -n "$runtime" ] && echo "battery.runtime: $runtime"
echo "thresholds: charge<=$CHARGE_FLOOR% or runtime<=${RUNTIME_FLOOR}s"
echo "recommendation: $recommendation"
[ -n "$warn" ] && echo "warning: $warn" >&2

exit 0