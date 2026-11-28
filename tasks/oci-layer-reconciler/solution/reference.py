#!/usr/bin/env python3
import hashlib, json, sys

def reconcile(doc):
    nodes, kids = {}, {"": set()}
    serial = 0
    def parent(p): return p.rpartition("/")[0]
    def remove(p):
        stack = [p]
        while stack:
            q = stack.pop(); stack.extend(tuple(kids.get(q, ())))
            kids.pop(q, None)
            if q in nodes:
                kids.get(parent(q), set()).discard(q); del nodes[q]
    def put(p, node):
        old = nodes.get(p)
        if old and old[0] == "dir" and node[0] != "dir": remove(p)
        elif old: nodes.pop(p)
        nodes[p] = node; kids.setdefault(parent(p), set()).add(p)
        if node[0] == "dir": kids.setdefault(p, set())
    def make_parents(p, layer):
        cur = ""
        for bit in p.split("/")[:-1]:
            cur = bit if not cur else cur + "/" + bit
            n = nodes.get(cur)
            if not n or n[0] != "dir":
                if n: remove(cur)
                put(cur, ("dir", 493, None, layer))
    for layer, entries in enumerate(doc["layers"]):
        for e in entries:
            p, op = e["path"], e["op"]
            if op == "whiteout": remove(p); continue
            if op == "copytree":
                src = e["source"]
                snap = [(q, nodes[q]) for q in nodes if q == src or q.startswith(src + "/")]
                remove(p); make_parents(p, layer)
                remap = {}
                for q, n in sorted(snap, key=lambda x: (x[0].count("/"), x[0])):
                    dest = p + q[len(src):]
                    kind, mode, payload, _ = n
                    if kind == "file":
                        oldid = payload[0]
                        if oldid not in remap:
                            serial += 1; remap[oldid] = (serial, payload[1], payload[2], payload[3])
                        payload = remap[oldid]
                    put(dest, (kind, mode, payload, layer))
                continue
            if op == "opaque":
                current = {q for q, n in nodes.items() if n[3] == layer and (q == p or q.startswith(p + "/"))}
                keep = set(current)
                for q in current:
                    while q.startswith(p + "/"): q = parent(q); keep.add(q)
                doomed = [q for q in nodes if q.startswith(p + "/") and q not in keep]
                for q in sorted(doomed, key=lambda x: -x.count("/")):
                    if q in nodes: remove(q)
                continue
            make_parents(p, layer)
            if op == "dir":
                n = nodes.get(p)
                if n and n[0] == "dir": nodes[p] = ("dir", e["mode"], None, layer)
                else:
                    if n: remove(p)
                    put(p, ("dir", e["mode"], None, layer))
            elif op == "file":
                serial += 1; b = e["data"].encode()
                inode = (serial, e["mode"], hashlib.sha256(b).hexdigest(), len(b))
                put(p, ("file", e["mode"], inode, layer))
            elif op == "symlink": put(p, ("symlink", e["mode"], e["target"], layer))
            else:
                target = nodes[e["target"]]; put(p, ("file", target[1], target[2], layer))
    doc["layers"].clear()
    names = {}
    for p, n in nodes.items():
        if n[0] == "file": names.setdefault(n[2][0], []).append(p)
    groups = {i: min(ps) for i, ps in names.items() if len(ps) > 1}
    tree = {}
    for d in sorted((p for p,n in nodes.items() if n[0] == "dir"), key=lambda x: -x.count("/")):
        digest = hashlib.sha256(); first = True
        for q in sorted(kids.get(d, ()), key=lambda x: x.rpartition("/")[2]):
            kind, mode, payload, _ = nodes[q]; name = q.rpartition("/")[2]
            if kind == "dir": value = tree[q]
            elif kind == "symlink": value = payload
            else: value = [payload[2], payload[3], groups.get(payload[0])]
            record = json.dumps([name,kind,mode,value], ensure_ascii=False, separators=(",", ":")).encode()
            if not first: digest.update(b"\n")
            digest.update(record); first = False
        tree[d] = digest.hexdigest()
    out = []
    for p in sorted(nodes):
        kind, mode, payload, _ = nodes[p]; row = {"path": p, "kind": kind, "mode": mode}
        if kind == "dir": row["tree_sha256"] = tree[p]
        elif kind == "symlink": row["target"] = payload
        elif kind == "file":
            row.update(sha256=payload[2], size=payload[3])
            if payload[0] in groups: row["link_group"] = groups[payload[0]]
        out.append(row)
    return out

def main():
    with open(sys.argv[1], encoding="utf-8") as f: doc = json.load(f)
    with open(sys.argv[2], "w", encoding="utf-8") as f: json.dump(reconcile(doc), f, ensure_ascii=False, separators=(",", ":"))
if __name__ == "__main__": main()
