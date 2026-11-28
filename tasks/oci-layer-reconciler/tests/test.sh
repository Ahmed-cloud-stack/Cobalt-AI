#!/bin/sh
set -u
python3 /tests/verify.py 2>&1 | tee /logs/verifier/verifier.log
exit ${PIPESTATUS:-0}
