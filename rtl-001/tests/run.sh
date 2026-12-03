#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
iverilog -V > "$work/version"
head -n 1 "$work/version"

iverilog -g2012 -s tb -o "$work/before" before/elastic_buffer.sv tests/tb.sv
if vvp "$work/before" > "$work/before.log" 2>&1; then
    cat "$work/before.log"
    echo "Baseline unexpectedly passed" >&2
    exit 1
fi
cat "$work/before.log"
grep -Fq "simultaneous replacement: occupancy mismatch" "$work/before.log"

iverilog -g2012 -s tb -o "$work/after" after/elastic_buffer.sv tests/tb.sv
vvp "$work/after"
