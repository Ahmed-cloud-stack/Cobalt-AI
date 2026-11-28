#!/usr/bin/env python3
import hashlib, json, sys

def reconcile(doc):
    nodes = {}
    for layer in doc["layers"]:
        for e in layer:
            path, op = e["path"], e["op"]
            if op == "whiteout":
                nodes.pop(path, None)  # BUG: descendants remain
            elif op == "opaque":
                continue  # BUG: ignored
            elif op == "dir":
                nodes[path] = {"kind": "dir", "mode": e["mode"]}
            elif op == "file":
                data = e["data"].encode()
                nodes[path] = {"kind": "file", "mode": e["mode"], "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
            elif op == "symlink":
                nodes[path] = {"kind": "symlink", "mode": e["mode"], "target": e["target"]}
            elif op == "hardlink":
                nodes[path] = dict(nodes[e["target"]])  # BUG: loses inode identity
    return [{"path": p, **nodes[p]} for p in sorted(nodes)]

def main():
    with open(sys.argv[1], encoding="utf-8") as f: doc = json.load(f)
    with open(sys.argv[2], "w", encoding="utf-8") as f: json.dump(reconcile(doc), f, ensure_ascii=False, separators=(",", ":"))

if __name__ == "__main__": main()
