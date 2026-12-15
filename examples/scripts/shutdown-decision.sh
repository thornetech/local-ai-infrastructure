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
# Defaults parse the synthetic fixture status file and keep strike state in
# a per-user private state directory (never inside the repository tree).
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
  --charge-floor PCT        shutdown-candidate charge threshold (default 20)
  --runtime-floor SEC       shutdown-candidate runtime threshold (default 300)
  --confirms-required N     consecutive confirmations required (default 2)
  -h, --help                show this help and exit

Decision categories: ALL_CLEAR, MONITOR_BATTERY, MONITOR_BYPASS,
WAIT_AND_RECHECK, SHUTDOWN_NOW_RECOMMENDED, NO_ACTION_ON_UNKNOWN.
Exit status: 0 = decision computed; 1 = status source unparseable.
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
    --state-file) STATE_FILE="${2:?--state-file requires a value}"; shift 2 ;;
    --charge-floor) CHARGE_FLOOR="${2:?--charge-floor requires a value}"; shift 2 ;;
    --runtime-floor) RUNTIME_FLOOR="${2:?--runtime-floor requires a value}"; shift 2 ;;
    --confirms-required) CONFIRMS_REQUIRED="${2:?--confirms-required requires a value}"; shift 2 ;;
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

getval() {
  grep -m1 "^$1:" "$2" 2>/dev/null | cut -d: -f2- | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' || true
}

[ -f "$STATUS_FILE" ] || { echo "shutdown-decision: status file not found: $STATUS_FILE" >&2; exit 1; }
status="$(getval ups.status "$STATUS_FILE")"
charge="$(getval battery.charge "$STATUS_FILE")"
runtime="$(getval battery.runtime "$STATUS_FILE")"
[ -n "$status" ] || { echo "shutdown-decision: no ups.status line in $STATUS_FILE" >&2; exit 1; }

# --- strike state ----------------------------------------------------------
# Refuse symlinked state files (write-through attack under root timers) and
# ignore non-canonical digit strings (a pre-seeded state must not decide).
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
strikes=0
if [ -f "$STATE_FILE" ]; then
  # Validate the ORIGINAL contents before any numeric use: pre-stripping
  # invalid characters (the old tr -dc '0-9') let malformed state such as
  # "error1" become a valid strike count. Canonical form: "0" or a
  # leading-nonzero run of digits, at most 9 digits so the increment
  # below can never overflow; empty content means no state recorded.
  # Mixed text, signs, whitespace, multiple lines, leading zeros and
  # oversized values are rejected and never contribute toward a shutdown
  # recommendation (strikes stays 0). Trailing newlines are the format
  # save_strikes writes; command substitution strips them.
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

save_strikes() {
  printf '%s\n' "$1" > "$STATE_FILE"
}

# --- classify ---------------------------------------------------------------
# Token-aware classification with conservative priority (see
# classify_ups_status; identical logic in power-monitor.sh, pinned by the
# regression-control matrix).
state="$(classify_ups_status "$status")"

decision=""
action=""
case "$state" in
  ON_LINE)
    save_strikes 0
    decision="ALL_CLEAR"
    action="no action; utility power is healthy"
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
    if [ -n "$charge" ] && ! is_number "$charge"; then telemetry_unknown=1; echo "warning: charge telemetry not numeric ('$charge'); treated as unknown, not below floor" >&2; fi
    if [ -n "$charge" ] && is_number "$charge" && awk "BEGIN{exit !($charge <= $CHARGE_FLOOR)}"; then below="${below:+$below, }charge ${charge}% <= ${CHARGE_FLOOR}%"; fi
    if [ -n "$runtime" ] && ! is_number "$runtime"; then telemetry_unknown=1; echo "warning: runtime telemetry not numeric ('$runtime'); treated as unknown, not below floor" >&2; fi
    if [ -n "$runtime" ] && is_number "$runtime" && awk "BEGIN{exit !($runtime <= $RUNTIME_FLOOR)}"; then below="${below:+$below, }runtime ${runtime}s <= ${RUNTIME_FLOOR}s"; fi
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
        action="on battery; telemetry unknown — investigate rather than assume headroom"
      else
        action="on battery but above thresholds; keep monitoring"
      fi
    fi
    ;;
esac

echo "DECISION: $decision"
echo "power-state: $state (charge=$(norm_num "$charge"), runtime=$(norm_num "$runtime")s)"
echo "confirmation-strikes: $strikes/$CONFIRMS_REQUIRED"
echo "recommended-operator-action: $action"
echo "[invariant] this script never executes shutdown, power-off, reboot, or service-stop actions"

exit 0