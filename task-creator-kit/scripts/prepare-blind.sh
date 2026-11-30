#!/bin/sh
set -eu
if [ "$#" -ne 3 ]; then echo "usage: $0 PACKAGE DEST COUNT" >&2; exit 2; fi
package=$(cd "$1" && pwd); dest=$2; count=$3
i=1
while [ "$i" -le "$count" ]; do
  root="$dest/blind-$i"
  mkdir -p "$root/environment"
  cp "$package/instruction.md" "$root/"
  cp "$package/environment/"* "$root/environment/"
  i=$((i+1))
done
echo "Prepared $count isolated public snapshots under $dest"
