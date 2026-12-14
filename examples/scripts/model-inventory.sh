#!/usr/bin/env bash
# model-inventory.sh - model inventory + checksum manifest example.
#
# Scans a model storage directory for model-pack files, reports sizes, and
# emits a SHA256SUMS-format manifest so inventory can be verified over
# time (drift detection, backup comparison, restore validation).
#
# READ-ONLY against the model directory. Defaults run against synthetic
# fixtures. In production, hashing multi-gigabyte packs is I/O-heavy: run
# under nice/ionice and expect contention with serving reads (see
# examples/scripts/README.md "Failure cases and limitations").
#
# GNU/Linux tool assumptions: stat -c, sha256sum, find. macOS equivalents
# are noted in the README.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODEL_DIR="$SCRIPT_DIR/fixtures/model-store"
EXTENSIONS="basalt,gguf,safetensors,ckpt,pt,bin"
MANIFEST_OUT=""

usage() {
  cat <<'EOF'
model-inventory.sh - model inventory and checksum manifest (read-only)

Usage: model-inventory.sh [options]
  --model-dir DIR       directory to scan (default: fixtures/model-store)
  --extensions LIST     comma-separated pack extensions (default:
                        basalt,gguf,safetensors,ckpt,pt,bin)
  --write-manifest FILE also write SHA256SUMS lines to FILE (in addition
                        to stdout; the script itself never writes to the
                        model directory — point FILE wherever you want
                        the manifest, inside or outside it)
  -h, --help            show this help and exit

Exit status: 0 = inventory complete; 1 = directory missing or empty.
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --model-dir) MODEL_DIR="${2:?--model-dir requires a value}"; shift 2 ;;
    --extensions) EXTENSIONS="${2:?--extensions requires a value}"; shift 2 ;;
    --write-manifest) MANIFEST_OUT="${2:?--write-manifest requires a value}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "model-inventory: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

# Normalize a trailing slash: find(1) echoes the path as given, so
# "dir/" would produce "dir//rel" names that the manifest stripper
# below does not clean, breaking sha256sum -c usage from the model dir.
case "$MODEL_DIR" in
  ?*/) MODEL_DIR="${MODEL_DIR%/}" ;;
esac

[ -d "$MODEL_DIR" ] || { echo "model-inventory: model directory not found: $MODEL_DIR" >&2; exit 1; }

# Build find(1) extension predicates from the comma-separated list.
predicates=()
first=1
OLD_IFS="$IFS"; IFS=','
for ext in $EXTENSIONS; do
  IFS="$OLD_IFS"
  [ -n "$ext" ] || { IFS="$OLD_IFS"; continue; }
  if [ "$first" -eq 1 ]; then
    predicates+=(-name "*.$ext"); first=0
  else
    predicates+=(-o -name "*.$ext")
  fi
  IFS=','
done
IFS="$OLD_IFS"

[ "${#predicates[@]}" -gt 0 ] || {
  echo "model-inventory: --extensions produced no usable predicate (empty extension value?)" >&2
  usage >&2
  exit 2
}

echo "# model inventory (read-only scan)"
echo "# directory: $MODEL_DIR"
printf 'name\tsize_bytes\tsha256\n'

total_bytes=0
count=0
manifest_lines=""
while IFS= read -r f; do
  size="$(stat -c %s "$f")"
  hash="$(sha256sum "$f" | cut -d' ' -f1)"
  printf '%s\t%s\t%s\n' "${f#"$MODEL_DIR"/}" "$size" "$hash"
  total_bytes=$((total_bytes + size))
  count=$((count + 1))
  manifest_lines="${manifest_lines}${hash}  ${f#"$MODEL_DIR"/}"$'\n'
done < <(find "$MODEL_DIR" -type f \( "${predicates[@]}" \) | sort)

if [ "$count" -eq 0 ]; then
  echo "model-inventory: no model files found under $MODEL_DIR with extensions: $EXTENSIONS" >&2
  exit 1
fi

echo "# total: $count file(s), $total_bytes bytes"
echo "# manifest (SHA256SUMS format, paths relative to the model directory):"
printf '%s' "$manifest_lines"

if [ -n "$MANIFEST_OUT" ]; then
  printf '%s' "$manifest_lines" > "$MANIFEST_OUT"
  echo "# manifest written to: $MANIFEST_OUT"
fi

exit 0