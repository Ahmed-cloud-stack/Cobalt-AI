"""Stable, type-strict fingerprint for a report object."""
import hashlib
import json


def fingerprint(report):
    payload = json.dumps(
        report,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
