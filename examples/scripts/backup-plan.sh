#!/usr/bin/env bash
# backup-plan.sh - configuration backup PLANNING example (read-only).
#
# Classifies a source tree into backup tiers and prints a TSV plan
# manifest. READ-ONLY against every source path: this script never copies,
# moves, deletes, or prunes anything. Destructive backup operations
# (snapshot pruning, --delete syncs) are deliberately out of scope and
# require explicit human review - see examples/scripts/README.md.
#
# Defaults run against the synthetic fixtures shipped with this repository.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLAN_FILE="$SCRIPT_DIR/fixtures/backup-plan.conf"
BASE_DIR=""

usage() {
  cat <<'EOF'
backup-plan.sh - configuration backup planning (read-only)

Usage: backup-plan.sh [options]
  --plan FILE   plan configuration file (default: fixtures/backup-plan.conf)
  --base DIR    base directory for relative source paths (default: the
                plan file's directory)
  -h, --help    show this help and exit

Plan file format (pipe-separated, '#' comments allowed):
  tier|relative/source/path|include-glob|note

Prints a TSV manifest: tier, path, file count, apparent bytes, note.
Exit status: 0 = plan complete; 1 = a listed source path is missing.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --plan) PLAN_FILE="${2:?--plan requires a value}"; shift 2 ;;
    --base) BASE_DIR="${2:?--base requires a value}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "backup-plan: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[ -f "$PLAN_FILE" ] || { echo "backup-plan: plan file not found: $PLAN_FILE" >&2; exit 1; }
if [ -z "$BASE_DIR" ]; then
  BASE_DIR="$(cd "$(dirname "$PLAN_FILE")" && pwd)"
fi

echo "# backup-plan manifest (read-only planning; nothing is copied or deleted)"
echo "# plan: $PLAN_FILE"
echo "# base: $BASE_DIR"
printf 'tier\tpath\tfiles\tbytes\tnote\n'

rc=0
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    ""|"#"*) continue ;;
  esac
  IFS='|' read -r tier relpath glob note <<< "$line"
  [ -n "$tier" ] && [ -n "$relpath" ] || continue
  src="$BASE_DIR/$relpath"
  if [ ! -d "$src" ]; then
    printf '%s\t%s\t-\t-\tMISSING-SOURCE: %s\n' "$tier" "$relpath" "$src"
    rc=1
    continue
  fi
  if [ -z "$glob" ]; then
    echo "backup-plan: warning: tier $tier ($relpath) has an empty glob; treating as no-match (check the plan line)" >&2
    rc=1
  fi
  files=()
  listing="$(mktemp)"
  if find "$src" -type f -name "$glob" > "$listing" 2>/dev/null; then
    sort -o "$listing" "$listing"
  else
    echo "backup-plan: warning: find failed under $src (tier $tier); count may be low" >&2
    rc=1
  fi
  while IFS= read -r f; do
    files+=("$f")
  done < "$listing"
  rm -f "$listing"
  count="${#files[@]}"
  bytes=0
  if [ "$count" -gt 0 ]; then
    # Batch through xargs so real-world trees cannot exceed ARG_MAX;
    # stat -c %s sums apparent bytes with the same semantics as the
    # previous single du -cb call (du -cb is apparent size too).
    bytes="$(printf '%s\0' "${files[@]}" | xargs -0 -n 500 stat -c %s -- | awk '{s+=$1} END {print s+0}')"
  fi
  printf '%s\t%s\t%s\t%s\t%s\n' "$tier" "$relpath" "$count" "$bytes" "$note"
done < "$PLAN_FILE"

exit "$rc"