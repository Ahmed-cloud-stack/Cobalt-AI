#!/usr/bin/env python3
"""Small tool-using OpenAI-compatible coding worker with workspace confinement."""
import argparse,json,os,subprocess,urllib.request,urllib.error
from pathlib import Path

TOOLS=[
 {"type":"function","function":{"name":"list_files","description":"List workspace files","parameters":{"type":"object","properties":{"path":{"type":"string"}},"required":[]}}},
 {"type":"function","function":{"name":"read_file","description":"Read UTF-8 workspace file","parameters":{"type":"object","properties":{"path":{"type":"string"}},"required":["path"]}}},
 {"type":"function","function":{"name":"write_file","description":"Write complete UTF-8 workspace file","parameters":{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}},"required":["path","content"]}}},
 {"type":"function","function":{"name":"run_command","description":"Run command argv inside workspace; no shell","parameters":{"type":"object","properties":{"argv":{"type":"array","items":{"type":"string"}},"timeout":{"type":"integer"}},"required":["argv"]}}}
]
def inside(root,name):
 p=(root/name).resolve()
 if p!=root and root not in p.parents:raise ValueError("path outside workspace")
 return p
def execute(root,name,args):
 if name=="list_files":
  p=inside(root,args.get("path","."));return "\n".join(str(x.relative_to(root)) for x in sorted(p.rglob("*")) if x.is_file())[:100000]
 if name=="read_file":return inside(root,args["path"]).read_text(encoding="utf-8")[:200000]
 if name=="write_file":
  p=inside(root,args["path"]);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(args["content"],encoding="utf-8");return "written"
 if name=="run_command":
  argv=args["argv"]
  if not argv or any("\x00" in x for x in argv):raise ValueError("invalid argv")
  r=subprocess.run(argv,cwd=root,timeout=min(int(args.get("timeout",120)),600),capture_output=True,text=True,env={**os.environ,"HOME":str(root/".home")})
  return json.dumps({"returncode":r.returncode,"stdout":r.stdout[-50000:],"stderr":r.stderr[-50000:]})
 raise ValueError("unknown tool")
def request(url,key,payload):
 req=urllib.request.Request(url.rstrip("/")+"/chat/completions",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
 try:
  with urllib.request.urlopen(req,timeout=300) as r:return json.loads(r.read())
 except urllib.error.HTTPError as e:raise RuntimeError(f"API HTTP {e.code}: {e.read()[:500].decode(errors='replace')}")
def run(root,prompt,model,max_turns):
 base=os.environ.get("TASK_FACTORY_BASE_URL","https://token.sensenova.ai/v1");key=os.environ.get("TASK_FACTORY_API_KEY")
 if not key:raise RuntimeError("TASK_FACTORY_API_KEY is not set")
 messages=[{"role":"system","content":"You are an autonomous coding worker. Work only in the provided workspace. Use tools to inspect, edit, and test. Never seek hidden files outside it. Complete the assigned role and write result.json."},{"role":"user","content":prompt}]
 for _ in range(max_turns):
  data=request(base,key,{"model":model,"messages":messages,"tools":TOOLS,"tool_choice":"auto","temperature":0})
  msg=data["choices"][0]["message"];messages.append(msg);calls=msg.get("tool_calls") or []
  if not calls:return msg.get("content") or ""
  for call in calls:
   try:out=execute(root,call["function"]["name"],json.loads(call["function"].get("arguments") or "{}"))
   except Exception as e:out="ERROR: "+str(e)
   messages.append({"role":"tool","tool_call_id":call["id"],"content":out})
 raise RuntimeError("maximum agent turns exceeded")
def main():
 p=argparse.ArgumentParser();p.add_argument("--workspace",required=True);p.add_argument("--prompt-file",required=True);p.add_argument("--result-file",required=True);p.add_argument("--model",default=os.environ.get("TASK_FACTORY_MODEL","sensenova-6.8-flash"));p.add_argument("--max-turns",type=int,default=80);a=p.parse_args();root=Path(a.workspace).resolve();root.mkdir(parents=True,exist_ok=True);content=run(root,Path(a.prompt_file).read_text(),a.model,a.max_turns);result=Path(a.result_file)
 if not result.exists():result.write_text(json.dumps({"status":"completed","summary":content[-10000:]},indent=2)+"\n")
if __name__=="__main__":main()
