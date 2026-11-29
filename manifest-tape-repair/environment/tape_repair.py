"""Starter program for the manifest tape repair task."""
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    json.load(source)

with open(sys.argv[2], "w", encoding="utf-8") as output:
    output.write("report\n")
