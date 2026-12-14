#!/usr/bin/env bash
# restore-rehearsal.sh - restore rehearsal example.
#
# Restores one snapshot from a (synthetic by default) backup repository
# into a scratch directory, then verifies checksums against the snapshot's
# stored manifest. A restore that has never been rehearsed is a hypothesis,
# not a capability - this script makes rehearsal cheap and safe.
#
# Safety invariants:
#   - the repository is READ-ONLY here;
#   - refuses to restore into an existing non-empty --target directory;
#   - cleans up only a scratch directory THIS script created (labeled),
#     never a user-specified target.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$SCRIPT_DIR/fixtures/backup-repo"
SNAPSHOT=""
TARGET=""
KEEP_TARGET=0

usage() {
  cat <<'EOF'
restore-rehearsal.sh - restore rehearsal with checksum verification

Usage: restore-rehearsal.sh [options]
  --repo DIR        backup repository directory (default: fixtures/backup-repo)
  --snapshot ID     snapshot to restore (default: the newest by date)
  --target DIR      restore target; must not exist or be empty (default:
                    a scratch directory under TMPDIR, removed afterwards
                    unless --keep-target)
  --keep-target     keep a script-created scratch target for inspection
  -h, --help        show this help and exit

Exit status: 0 = restore verified; 1 = repository/snapshot unusable or
checksum verification failed.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --repo) REPO="${2:?--repo requires a value}"; shift 2 ;;
    --snapshot) SNAPSHOT="${2:?--snapshot requires a value}"; shift 2 ;;
    --target) TARGET="${2:?--target requires a value}"; shift 2 ;;
    --keep-target) KEEP_TARGET=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "restore-rehearsal: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

[ -d "$REPO" ] || { echo "restore-rehearsal: repository directory not found: $REPO" >&2; exit 1; }
INDEX="$REPO/snapshots.tsv"
[ -f "$INDEX" ] || { echo "restore-rehearsal: snapshot index not found: $INDEX" >&2; exit 1; }

# --- select snapshot -----------------------------------------------------
pick_line=""
if [ -n "$SNAPSHOT" ]; then
  pick_line="$(awk -F'\t' -v id="$SNAPSHOT" '$1 == id' "$INDEX" || true)"
  [ -n "$pick_line" ] || { echo "restore-rehearsal: snapshot not found in index: $SNAPSHOT" >&2; exit 1; }
else
  # newest by date field (TSV column 2; lexicographic on ISO dates)
  pick_line="$(grep -v '^#' "$INDEX" | grep -v '^snapshot_id' | grep . | sort -t"$(printf '\t')" -k2,2 | tail -n 1 || true)"
  [ -n "$pick_line" ] || { echo "restore-rehearsal: no snapshots in index: $INDEX" >&2; exit 1; }
fi
IFS=$'\t' read -r snap_id snap_date snap_tier manifest_rel <<< "$pick_line"
manifest="$REPO/$manifest_rel"
snap_dir="$(dirname "$manifest")"
[ -f "$manifest" ] || { echo "restore-rehearsal: snapshot manifest not found: $manifest_rel" >&2; exit 1; }

# --- choose target --------------------------------------------------------
SELF_MADE=0
if [ -z "$TARGET" ]; then
  TARGET="$(mktemp -d "${TMPDIR:-/tmp}/restore-rehearsal.XXXXXX")"
  SELF_MADE=1
else
  if [ -d "$TARGET" ] && [ -n "$(ls -A "$TARGET" 2>/dev/null)" ]; then
    echo "restore-rehearsal: refusing to restore into non-empty directory: $TARGET" >&2
    exit 1
  fi
  mkdir -p "$TARGET"
fi

# --- restore (copy preserving relative layout) ---------------------------
nfiles=0
while IFS= read -r relpath; do
  case "$relpath" in
    ""|"#"*) continue ;;
    /*|../*|*/..|*/../*)
      echo "restore-rehearsal: refusing manifest path that escapes the target: $relpath" >&2
      exit 1 ;;
  esac
  src="$snap_dir/$relpath"
  [ -f "$src" ] || { echo "restore-rehearsal: stored file missing from repository: $relpath" >&2; exit 1; }
  dest_dir="$TARGET/$(dirname "$relpath")"
  mkdir -p "$dest_dir"
  cp -p "$src" "$TARGET/$relpath"
  nfiles=$((nfiles + 1))
done < <(sed 's/^[^ ]*  *//' "$manifest")

# --- verify against the stored manifest ----------------------------------
if ! verify_out="$(cd "$TARGET" && sha256sum --quiet -c "$manifest" 2>&1)"; then
  echo "restore-rehearsal: checksum verification FAILED after restore:" >&2
  printf '%s\n' "$verify_out" | sed 's/^/  /' >&2
  echo "restore-rehearsal: target kept for inspection (not removed on failure): $TARGET" >&2
  exit 1
fi

echo "RESTORE-OK $snap_id ($snap_date, tier $snap_tier): $nfiles file(s) restored and verified"
echo "target: $TARGET"

if [ "$SELF_MADE" -eq 1 ] && [ "$KEEP_TARGET" -eq 0 ]; then
  rm -rf "$TARGET"
  echo "[cleanup] removed the scratch target created by this script: $TARGET"
elif [ "$KEEP_TARGET" -eq 1 ]; then
  echo "[keep] scratch target kept for inspection: $TARGET (remove it manually when done)"
else
  echo "[keep] user-specified target left in place: $TARGET (this script never deletes user directories)"
fi

exit 0