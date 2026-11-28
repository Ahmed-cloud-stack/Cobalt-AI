import hashlib, random

def oracle(doc):
    ns, ino, born, serial = {}, {}, {}, 0
    def descendants(p): return [q for q in ns if q == p or q.startswith(p + "/")]
    def drop(p):
        for q in descendants(p): ns.pop(q, None); born.pop(q, None)
    def parents(p, layer):
        cur = ""
        for x in p.split("/")[:-1]:
            cur = x if not cur else cur + "/" + x
            if cur not in ns or ns[cur][0] != "dir":
                drop(cur); ns[cur] = ("dir", 493, None); born[cur] = layer
    for layer, entries in enumerate(doc["layers"]):
        for e in entries:
            p, op = e["path"], e["op"]
            if op == "whiteout": drop(p); continue
            if op == "copytree":
                src=e["source"]; snap=[(q,ns[q]) for q in ns if q==src or q.startswith(src+"/")]
                drop(p); parents(p,layer); remap={}
                for q,n in sorted(snap,key=lambda x:(x[0].count("/"),x[0])):
                    dest=p+q[len(src):]; k,m,v=n
                    if k=="file":
                        if v not in remap:
                            serial+=1; remap[v]=serial; ino[serial]=ino[v]
                        v=remap[v]
                    ns[dest]=(k,m,v); born[dest]=layer
                continue
            if op == "opaque":
                live = {q for q in ns if born[q] == layer and q.startswith(p + "/")}
                keep = set(live)
                for q in live:
                    while q.startswith(p + "/"): q = q.rpartition("/")[0]; keep.add(q)
                for q in sorted([q for q in ns if q.startswith(p + "/") and q not in keep], reverse=True): drop(q)
                continue
            parents(p, layer)
            old = ns.get(p)
            if old and old[0] == "dir" and op != "dir": drop(p)
            if op == "dir":
                if old and old[0] != "dir": drop(p)
                ns[p] = ("dir", e["mode"], None)
            elif op == "file":
                serial += 1; b = e["data"].encode(); ino[serial] = (e["mode"], hashlib.sha256(b).hexdigest(), len(b)); ns[p] = ("file", e["mode"], serial)
            elif op == "symlink": ns[p] = ("symlink", e["mode"], e["target"])
            else:
                t = ns[e["target"]]; ns[p] = ("file", t[1], t[2])
            born[p] = layer
    links = {}
    for p, n in ns.items():
        if n[0] == "file": links.setdefault(n[2], []).append(p)
    groups={i:min(ps) for i,ps in links.items() if len(ps)>1}
    tree={}
    dirs=sorted((p for p,n in ns.items() if n[0]=="dir"),key=lambda x:-x.count("/"))
    for d in dirs:
        records=[]
        children=[q for q in ns if q.rpartition("/")[0]==d]
        for q in sorted(children,key=lambda x:x.rpartition("/")[2]):
            k,m,v=ns[q]; name=q.rpartition("/")[2]
            if k=="dir": payload=tree[q]
            elif k=="symlink": payload=v
            else:
                _,h,z=ino[v]; payload=[h,z,groups.get(v)]
            import json
            records.append(json.dumps([name,k,m,payload],ensure_ascii=False,separators=(",",":")))
        tree[d]=hashlib.sha256("\n".join(records).encode()).hexdigest()
    out = []
    for p in sorted(ns):
        k, m, v = ns[p]; r = {"path":p,"kind":k,"mode":m}
        if k == "dir": r["tree_sha256"] = tree[p]
        elif k == "symlink": r["target"] = v
        elif k == "file":
            _, h, z = ino[v]; r.update(sha256=h,size=z)
            if len(links[v]) > 1: r["link_group"] = min(links[v])
        out.append(r)
    return out

def all_cases(sample):
    docs = [("sample", sample)]
    docs += [
      ("opaque-order", {"layers":[[{"path":"d/a","op":"file","mode":420,"data":"a"},{"path":"d/b","op":"file","mode":420,"data":"b"}],[{"path":"d/a","op":"file","mode":384,"data":"A"},{"path":"d","op":"opaque"},{"path":"d/c","op":"file","mode":420,"data":"c"}]]}),
      ("hardlink-life", {"layers":[[{"path":"a","op":"file","mode":420,"data":"x"},{"path":"b","op":"hardlink","target":"a"},{"path":"c","op":"hardlink","target":"b"}],[{"path":"b","op":"file","mode":384,"data":"y"},{"path":"a","op":"whiteout"}]]}),
      ("ancestor-convert", {"layers":[[{"path":"a","op":"symlink","mode":511,"target":"nowhere"}],[{"path":"a/b/c","op":"file","mode":420,"data":"z"}],[{"path":"a/b","op":"file","mode":384,"data":"q"}]]}),
      ("unicode", {"layers":[[{"path":"é","op":"file","mode":420,"data":"é"},{"path":"z","op":"symlink","mode":511,"target":"../../x"},{"path":"α/x","op":"file","mode":493,"data":"α"}]]}),
      ("directory-mode", {"layers":[[{"path":"d/x","op":"file","mode":420,"data":"x"},{"path":"d","op":"dir","mode":448}]]}),
      ("copy-hardlinks", {"layers":[[{"path":"s/a","op":"file","mode":420,"data":"x"},{"path":"s/b","op":"hardlink","target":"s/a"},{"path":"outside","op":"hardlink","target":"s/a"}],[{"path":"d","op":"copytree","source":"s"},{"path":"d/a","op":"whiteout"}]]}),
      ("copy-overlap-down", {"layers":[[{"path":"a/x","op":"file","mode":420,"data":"x"},{"path":"a/q/y","op":"file","mode":384,"data":"y"}],[{"path":"a/q","op":"copytree","source":"a"}]]}),
      ("copy-overlap-up", {"layers":[[{"path":"a/b/x","op":"file","mode":420,"data":"x"},{"path":"a/b/c/y","op":"symlink","mode":511,"target":"x"}],[{"path":"a","op":"copytree","source":"a/b"}]]}),
      ("copy-then-opaque", {"layers":[[{"path":"s/a","op":"file","mode":420,"data":"a"},{"path":"d/old","op":"file","mode":420,"data":"o"}],[{"path":"d/c","op":"copytree","source":"s"},{"path":"d","op":"opaque"}]]}),
    ]
    rng = random.Random(94217)
    for n in range(10):
        layers=[]; known=[]
        for li in range(4):
            es=[]
            for j in range(18):
                p=f"r{rng.randrange(5)}/d{rng.randrange(4)}/f{rng.randrange(9)}"
                if rng.randrange(5)==0: es.append({"path":p,"op":"whiteout"})
                else: es.append({"path":p,"op":"file","mode":384+rng.randrange(100),"data":f"{n}:{li}:{j}:{rng.randrange(99)}"}); known.append(p)
            layers.append(es)
        docs.append((f"random-{n}",{"layers":layers}))
    wide=[{"path":f"w/f{i:06d}","op":"file","mode":420+(i&1),"data":str(i)} for i in range(30000)]
    wide += [{"path":f"w/h{i:05d}","op":"hardlink","target":f"w/f{i:06d}"} for i in range(10000)]
    docs.append(("wide-40000",{"layers":[wide]}))
    churn=[]
    for i in range(60000):
        churn.append({"path":"tree/x","op":"file","mode":420,"data":str(i)})
        churn.append({"path":"tree/x","op":"whiteout"})
    docs.append(("churn-120000",{"layers":[churn]}))
    base=[{"path":f"src/f{i:05d}","op":"file","mode":420,"data":str(i)} for i in range(12000)]
    base += [{"path":f"src/h{i:05d}","op":"hardlink","target":f"src/f{i:05d}"} for i in range(6000)]
    docs.append(("copytree-18000",{"layers":[base,[{"path":"dst","op":"copytree","source":"src"},{"path":"dst/src","op":"copytree","source":"dst"}]]}))
    return [(name,doc,oracle(doc)) for name,doc in docs]
