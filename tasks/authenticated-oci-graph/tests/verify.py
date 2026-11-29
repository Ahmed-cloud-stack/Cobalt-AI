#!/usr/bin/env python3
import difflib,json,os,pathlib,resource,subprocess,sys,tempfile,time
from cases import small_cases,wide_case,wide_expected,chain_case,chain_expected
APP=pathlib.Path("/app");LOG=pathlib.Path("/logs/verifier");LOG.mkdir(parents=True,exist_ok=True);checks=[]
def mark(name,ok,detail=""):
    checks.append(ok);print(f"{name}: {'PASS' if ok else 'FAIL'}{(': '+detail) if detail else ''}",flush=True)
def limit():
    cap=512*1024*1024;resource.setrlimit(resource.RLIMIT_AS,(cap,cap));os.setgid(65534);os.setuid(65534)
def run(name,doc,expected):
    with tempfile.TemporaryDirectory() as td:
        ip=pathlib.Path(td)/"i.json";op=pathlib.Path(td)/"o.json"
        ip.write_text(json.dumps(doc,ensure_ascii=False,separators=(",",":")));os.chmod(td,0o777);os.chmod(ip,0o644)
        start=time.monotonic()
        try:
            p=subprocess.run([sys.executable,str(APP/"reconcile.py"),str(ip),str(op)],capture_output=True,text=True,timeout=20,preexec_fn=limit)
            got=json.loads(op.read_text()) if p.returncode==0 else None;ok=got==expected
            detail=f"{time.monotonic()-start:.2f}s" if ok else (p.stderr[-200:] or "wrong answer")
        except Exception as e:ok=False;detail=str(e)
        mark(name,ok,detail)
original=pathlib.Path("/tests/original.py.txt").read_text();candidate=(APP/"reconcile.py").read_text()
diff=difflib.unified_diff(original.splitlines(),candidate.splitlines());changed=sum(1 for x in diff if (x.startswith("+") and not x.startswith("+++")) or (x.startswith("-") and not x.startswith("---")))
mark("patch-budget",changed<=520,f"{changed}/520")
sample=json.loads((APP/"sample.json").read_text())
for name,doc,expected in small_cases(sample):run(name,doc,expected)
doc=wide_case();expected=wide_expected();run("wide-siblings-24000",doc,expected);del doc,expected
doc=chain_case();expected=chain_expected();run("chain-35000",doc,expected);del doc,expected
saved=APP/"output/sample.json";mark("saved-sample",saved.exists() and json.loads(saved.read_text())==small_cases(sample)[0][2])
passed=sum(checks);total=len(checks);reward=passed==total
print(f"{passed}/{total} checks passed");(LOG/"reward.txt").write_text("1\n" if reward else "0\n");sys.exit(0 if reward else 1)
