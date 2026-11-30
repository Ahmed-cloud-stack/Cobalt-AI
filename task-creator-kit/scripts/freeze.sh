#!/bin/sh
set -eu
if [ "$#" -ne 2 ]; then echo "usage: $0 PACKAGE FREEZE_DIR" >&2; exit 2; fi
package=$(cd "$1" && pwd); freeze=$2
mkdir -p "$freeze"
find "$package" -type f ! -path '*/__pycache__/*' -print0 | sort -z | xargs -0 sha256sum > "$freeze/SHA256SUMS"
cp "$package/instruction.md" "$freeze/instruction.md"
cp "$package/environment/"* "$freeze/" 2>/dev/null || true
printf 'package=%s\nfrozen_utc=%s\n' "$package" "$(date -u +%FT%TZ)" > "$freeze/METADATA"
echo "Frozen hashes: $freeze/SHA256SUMS"
