#!/bin/sh
set -eu
cp /solution/reference.py /app/gp_audit.py
mkdir -p /app/output
python3 /app/gp_audit.py /app/sample.json /app/output/sample.json
