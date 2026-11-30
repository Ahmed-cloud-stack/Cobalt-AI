#!/usr/bin/env python3
import argparse,json,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--adapters",required=True);p.add_argument("--id",required=True);p.add_argument("--workspace",required=True);p.add_argument("--prompt",required=True);p.add_argument("--log",required=True);p.add_argument("--timeout",type=int,default=5400);a=p.parse_args();cfg=json.loads(Path(a.adapters).read_text());item=next(x for x in cfg["adapters"] if x["id"]==a.id);v={"workspace":str(Path(a.workspace).resolve()),"prompt_file":str(Path(a.prompt).resolve())};cmd=[x.format(**v) for x in item["command"]];start=time.time()
try:r=subprocess.run(cmd,cwd=v["workspace"],timeout=a.timeout,capture_output=True,text=True);out={"adapter":a.id,"returncode":r.returncode,"elapsed_sec":time.time()-start,"stdout":r.stdout,"stderr":r.stderr,"infrastructure_ok":r.returncode==0}
except subprocess.TimeoutExpired as e:out={"adapter":a.id,"elapsed_sec":time.time()-start,"stdout":e.stdout or "","stderr":e.stderr or "","infrastructure_ok":False,"error":"timeout"}
Path(a.log).write_text(json.dumps(out,indent=2)+"\n");print(json.dumps({k:v for k,v in out.items() if k not in("stdout","stderr")}));raise SystemExit(0 if out["infrastructure_ok"] else 1)
