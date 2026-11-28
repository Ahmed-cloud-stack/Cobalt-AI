#!/usr/bin/env python3
import difflib, json, os, pathlib, resource, subprocess, sys, tempfile, time
from cases import all_cases

APP=pathlib.Path("/app"); LOG=pathlib.Path("/logs/verifier"); LOG.mkdir(parents=True,exist_ok=True)
checks=[]
def check(name, ok, detail=""):
    checks.append(ok); print(f"{name}: {'PASS' if ok else 'FAIL'}{(': '+detail) if detail else ''}")

def limited():
    cap=64*1024*1024; resource.setrlimit(resource.RLIMIT_AS,(cap,cap)); os.setgid(65534); os.setuid(65534)

original=pathlib.Path("/tests/original.py.txt").read_text()
candidate=(APP/"reconcile.py").read_text()
d=list(difflib.unified_diff(original.splitlines(),candidate.splitlines()))
changed=sum(1 for x in d if (x.startswith("+") and not x.startswith("+++")) or (x.startswith("-") and not x.startswith("---")))
check("patch-budget",changed<=260,f"{changed}/260")
try:
    sample=json.loads((APP/"sample.json").read_text())
    cases=all_cases(sample)
except Exception as e:
    print("fixture-error:",e); cases=[]; check("fixtures",False,str(e))
for name,doc,expected in cases:
    with tempfile.TemporaryDirectory() as td:
        ip=pathlib.Path(td)/"in.json"; op=pathlib.Path(td)/"out.json"
        ip.write_text(json.dumps(doc,separators=(",",":"),ensure_ascii=False))
        os.chmod(td,0o777); os.chmod(ip,0o644)
        started=time.monotonic()
        try:
            p=subprocess.run([sys.executable,str(APP/"reconcile.py"),str(ip),str(op)],capture_output=True,text=True,timeout=20,preexec_fn=limited)
            got=json.loads(op.read_text()) if p.returncode==0 else None
            ok=p.returncode==0 and got==expected
            detail=f"{time.monotonic()-started:.2f}s" if ok else (p.stderr[-160:] or "wrong manifest")
        except Exception as e: ok=False; detail=str(e)
        check(name,ok,detail)
sample_out=APP/"output/sample.json"
check("saved-sample",sample_out.exists() and json.loads(sample_out.read_text())==cases[0][2] if cases else False)
passed=sum(checks); total=len(checks); reward=passed==total
print(f"{passed}/{total} checks passed"); (LOG/"reward.txt").write_text("1\n" if reward else "0\n")
sys.exit(0 if reward else 1)
