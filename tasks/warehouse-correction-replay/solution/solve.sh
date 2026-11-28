#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
install -m 644 "$here/reference.py" /app/replay.py
mkdir -p /app/output
python3 -I -S /app/replay.py /app/sample.json /app/output/sample.json
