#!/usr/bin/env python3
import difflib,json,math,os,pathlib,resource,subprocess,sys,tempfile,time
from cases import small_cases,coupled_case,independent_case,numeric_expected,message_base,independent_expected,panel_pairs_case,panel_pairs_expected
APP=pathlib.Path('/app');LOG=pathlib.Path('/logs/verifier');LOG.mkdir(parents=True,exist_ok=True);checks=[]
def mark(name,ok,detail=''):
    checks.append(ok);print(f"{name}: {'PASS' if ok else 'FAIL'}{(': '+detail) if detail else ''}",flush=True)
def limit():
    cap=256*1024*1024;resource.setrlimit(resource.RLIMIT_AS,(cap,cap));os.setgid(65534);os.setuid(65534)
def close(g,e,path=''):
    if isinstance(e,dict):return isinstance(g,dict) and g.keys()==e.keys() and all(close(g[k],v,path+'/'+k) for k,v in e.items())
    if isinstance(e,list):return isinstance(g,list) and len(g)==len(e) and all(close(a,b,path) for a,b in zip(g,e))
    if isinstance(e,(int,float)) and not isinstance(e,bool):
        if not isinstance(g,(int,float)) or not math.isfinite(g):return False
        tol=(2e-6+3e-6*abs(e)) if 'gradient' in path else (3e-9+3e-9*abs(e));return abs(g-e)<=tol
    return g==e
def run(name,doc,expected):
    with tempfile.TemporaryDirectory() as td:
        ip=pathlib.Path(td)/'i.json';op=pathlib.Path(td)/'o.json';ip.write_text(json.dumps(doc,separators=(',',':')));os.chmod(td,0o777);os.chmod(ip,0o644);start=time.monotonic()
        try:
            p=subprocess.run([sys.executable,str(APP/'gp_audit.py'),str(ip),str(op)],capture_output=True,text=True,timeout=20,preexec_fn=limit)
            got=json.loads(op.read_text()) if p.returncode==0 else None;ok=close(got,expected);detail=f'{time.monotonic()-start:.2f}s' if ok else (p.stderr[-200:] or 'wrong answer')
        except Exception as ex:ok=False;detail=str(ex)
        mark(name,ok,detail)
orig=pathlib.Path('/tests/original.py.txt').read_text();cand=(APP/'gp_audit.py').read_text();d=difflib.unified_diff(orig.splitlines(),cand.splitlines());changed=sum(1 for x in d if (x.startswith('+') and not x.startswith('+++')) or (x.startswith('-') and not x.startswith('---')))
mark('patch-budget',changed<=340,f'{changed}/340');sample=json.loads((APP/'sample.json').read_text());small=small_cases(sample)
for name,doc,expected in small:run(name,doc,expected)
doc=coupled_case();expected=numeric_expected(doc,basefun=message_base);run('coupled-30000',doc,expected);del doc,expected
doc=panel_pairs_case();expected=panel_pairs_expected(doc);run('panel-pairs-4000',doc,expected);del doc,expected
doc=independent_case();expected=independent_expected(doc);run('independent-60000',doc,expected);del doc,expected
saved=APP/'output/sample.json';mark('saved-sample',saved.exists() and close(json.loads(saved.read_text()),small[0][2]))
passed=sum(checks);total=len(checks);reward=passed==total;print(f'{passed}/{total} checks passed');(LOG/'reward.txt').write_text('1\n' if reward else '0\n');sys.exit(0 if reward else 1)
