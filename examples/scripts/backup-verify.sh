#!/usr/bin/env bash
# backup-verify.sh - backup verification example (manifest recomputation).
#
# Generic verification pattern: every snapshot stores a SHA256SUMS-format
# manifest; verification recomputes hashes from the stored files and
# compares. This teaches the pattern without requiring a specific backup
# tool. For a restic-based repository the equivalents are `restic check`
# (data integrity) and `restic stats` (repository contents) - map this
# script's per-snapshot loop onto those commands in production (see
# examples/scripts/README.md).
#
# READ-ONLY against the repository. Defaults run against the synthetic
# fixture repository shipped with this repository.
#
# Synthetic repository layout (documented in the README):
#   <repo>/snapshots.tsv          id <TAB> date <TAB> tier <TAB> manifest-path
#   <repo>/<manifest-dir>/...     stored files
#   <repo>/<manifest-dir>/SHA256SUMS   per-snapshot manifest
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$SCRIPT_DIR/fixtures/backup-repo"
SNAPSHOT=""

usage() {
  cat <<'EOF'
backup-verify.sh - backup verification by manifest recomputation (read-only)

Usage: backup-verify.sh [options]
  --repo DIR        backup repository directory (default: fixtures/backup-repo)
  --snapshot ID     verify only this snapshot (default: all snapshots)
  -h, --help        show this help and exit

Exit status: 0 = all selected snapshots verified; 1 = at least one
snapshot failed verification or the repository/index is unusable.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --repo) REPO="${2:?--repo requires a value}"; shift 2 ;;
    --snapshot) SNAPSHOT="${2:?--snapshot requires a value}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "backup-verify: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[ -d "$REPO" ] || { echo "backup-verify: repository directory not found: $REPO" >&2; exit 1; }
INDEX="$REPO/snapshots.tsv"
[ -f "$INDEX" ] || { echo "backup-verify: snapshot index not found: $INDEX" >&2; exit 1; }

total=0
verified=0
while IFS=$'\t' read -r id date tier manifest_rel || [ -n "$id" ]; do
  case "$id" in
    ""|"#"*|snapshot_id) continue ;;
  esac
  [ -n "$manifest_rel" ] || continue
  if [ -n "$SNAPSHOT" ] && [ "$id" != "$SNAPSHOT" ]; then
    continue
  fi
  total=$((total + 1))
  manifest="$REPO/$manifest_rel"
  snap_dir="$(dirname "$manifest")"
  if [ ! -f "$manifest" ]; then
    echo "VERIFY-FAIL $id: manifest not found: $manifest_rel"
    continue
  fi
  if verify_out="$(cd "$snap_dir" && sha256sum --quiet -c "$(basename "$manifest")" 2>&1)"; then
    nfiles="$(grep -c . "$manifest" || true)"
    echo "VERIFY-OK $id ($date, tier $tier, $nfiles file(s))"
    verified=$((verified + 1))
  else
    # Mask detail lines: report only which entries failed, never contents.
    echo "VERIFY-FAIL $id: manifest recomputation mismatch:"
    printf '%s\n' "$verify_out" | grep -v ': OK$' | sed 's/^/  /' || true
  fi
done < "$INDEX"

if [ "$total" -eq 0 ]; then
  echo "backup-verify: no snapshots selected (index: $INDEX)" >&2
  exit 1
fi

echo "snapshots verified: $verified/$total"
[ "$verified" -eq "$total" ] || exit 1
exit 0