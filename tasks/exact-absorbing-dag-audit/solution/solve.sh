#!/bin/sh
set -eu
cp /solution/reference.py /app/dag_audit.py
mkdir -p /app/output
python3 /app/dag_audit.py /app/sample.json /app/output/sample.json
python3 /app/dag_audit.py /app/sample_history.json /app/output/sample_history.json
