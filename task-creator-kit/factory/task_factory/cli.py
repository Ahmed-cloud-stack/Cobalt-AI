#!/usr/bin/env python3
import argparse,datetime,json,os,shlex,shutil,sqlite3,subprocess,sys,time,uuid
from pathlib import Path

SCHEMA="""
create table if not exists batches(id text primary key,domain text,state text,created text,config text);
create table if not exists candidates(id text primary key,batch_id text,number integer,state text,version integer,root text);
create table if not exists jobs(id text primary key,candidate_id text,role text,state text,depends text,adapter text,workspace text,prompt text,result text,started text,finished text,error text);
create table if not exists adapters(id text primary key,command_json text,timeout integer);
create table if not exists events(id integer primary key autoincrement,created text,kind text,entity text,data text);
"""
ROLES=["concept_designer_a","concept_designer_b","design_selector","spec_author","reference_author","starter_author","verifier_author","stress_author","integrator","oracle_gate","nop_gate","mutation_gate","freeze_gate","blind_solver_1","blind_solver_2","blind_solver_3","blind_solver_4","blind_solver_5","failure_review_hardening","package_publish"]
DEPENDENCIES={
 "concept_designer_a":[],"concept_designer_b":[],"design_selector":["concept_designer_a","concept_designer_b"],
 "spec_author":["design_selector"],"reference_author":["spec_author"],"starter_author":["spec_author"],
 "verifier_author":["spec_author"],"stress_author":["spec_author"],
 "integrator":["spec_author","reference_author","starter_author","verifier_author","stress_author"],
 "oracle_gate":["integrator"],"nop_gate":["integrator","oracle_gate"],
 "mutation_gate":["integrator","oracle_gate","nop_gate"],"freeze_gate":["integrator","oracle_gate","nop_gate","mutation_gate"],
 "blind_solver_1":["freeze_gate"],"blind_solver_2":["freeze_gate","blind_solver_1"],
 "blind_solver_3":["freeze_gate","blind_solver_2"],"blind_solver_4":["freeze_gate","blind_solver_3"],
 "blind_solver_5":["freeze_gate","blind_solver_4"],
 "failure_review_hardening":["blind_solver_1","blind_solver_2","blind_solver_3","blind_solver_4","blind_solver_5"],
 "package_publish":["freeze_gate","failure_review_hardening"]}
PROMPTS={
"concept_designer_a":"Generate a distinct hard Harbor repair-task design for domain {domain}. Combine independent semantic and scale failure families. Write result.json.",
"concept_designer_b":"Independently generate a different hard Harbor repair-task design for domain {domain}. Avoid clones and one-trick traps. Write result.json.",
"design_selector":"Compare both concepts for realism, structural difficulty, ambiguity, and portal-easy risk. Select or synthesize one. Write result.json.",
"spec_author":"Create a complete public specification and samples from the approved design. Do not implement hidden tests or solution. Write files under public/ and result.json.",
"reference_author":"Using the public contract only, build a correct optimized reference in a sealed private lane. Write result.json.",
"starter_author":"Build a realistic deployed starter with interacting defects and no bug markers. Do not weaken the public contract. Write result.json.",
"verifier_author":"Using public specification only, build an independent oracle, verifier, mutations, and analytical stresses. Do not inspect reference-private. Write verifier-private/ and result.json.",
"stress_author":"Independently design adversarial semantic, performance, memory, and serialization cases derived from the public contract. Write result.json.",
"integrator":"Reconcile public schema between sealed reference and verifier artifacts without leaking solution into tests. Produce package-dev/ and result.json.",
"oracle_gate":"Run the reference in the actual task container under declared resource limits. Require reward 1. Write result.json with evidence.",
"nop_gate":"Run the untouched starter in the actual task container. Require reward 0 and meaningful failures. Write result.json.",
"mutation_gate":"Run mutation, coverage, package-size, tmux, network, and instruction-consistency gates. Reject weak or hidden requirements. Write result.json.",
"freeze_gate":"Freeze specification, starter, tests, solution, and expected artifacts with SHA-256 manifests before calibration. Write result.json.",
"blind_solver_1":"Solve the frozen task from an isolated public-only workspace, then grade the attempt. Never access solution, tests, sibling attempts, or Git history. Write result.json.",
"blind_solver_2":"Solve the frozen task independently from a fresh public-only workspace, then grade it. Write result.json.",
"blind_solver_3":"Solve the frozen task independently from a fresh public-only workspace, then grade it. Write result.json.",
"blind_solver_4":"Solve the frozen task independently from a fresh public-only workspace, then grade it. Write result.json.",
"blind_solver_5":"Solve the frozen task independently from a fresh public-only workspace, then grade it. Write result.json.",
"failure_review_hardening":"Classify all blind failures as genuine or infrastructure/ambiguity. Accept only at 0/5 or 1/5 genuine solves; otherwise propose structural multi-cluster hardening and a new frozen version. Write result.json.",
"package_publish":"Validate the exact accepted frozen package, complete README, Docker build, hygiene, metrics, archive, and Git delivery metadata. Write result.json."
}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def uid(prefix):return prefix+"_"+uuid.uuid4().hex[:12]
class Factory:
 def __init__(self,root):
  self.root=Path(root).resolve();self.root.mkdir(parents=True,exist_ok=True);self.db=sqlite3.connect(self.root/"factory.db");self.db.row_factory=sqlite3.Row;self.db.executescript(SCHEMA);self.db.commit()
 def event(self,k,e,d):self.db.execute("insert into events(created,kind,entity,data) values(?,?,?,?)",(now(),k,e,json.dumps(d)));self.db.commit()
 def add_adapter(self,name,command,timeout):self.db.execute("insert or replace into adapters values(?,?,?)",(name,json.dumps(command),timeout));self.db.commit()
 def create_batch(self,domain,count,adapter):
  bid=uid("batch");self.db.execute("insert into batches values(?,?,?,?,?)",(bid,domain,"planned",now(),"{}"))
  for n in range(1,count+1):
   cid=uid("candidate");root=self.root/"runs"/bid/cid;root.mkdir(parents=True);self.db.execute("insert into candidates values(?,?,?,?,?,?)",(cid,bid,n,"planned",1,str(root)));role_jobs={}
   for role in ROLES:
    jid=uid("job");ws=root/"jobs"/jid;prompt=ws/"prompt.md";deps=json.dumps([role_jobs[x] for x in DEPENDENCIES[role]]);self.db.execute("insert into jobs values(?,?,?,?,?,?,?,?,?,?,?,?)",(jid,cid,role,"pending",deps,adapter,str(ws),str(prompt),None,None,None,None));role_jobs[role]=jid
  self.db.execute("update batches set state='ready' where id=?",(bid,));self.db.commit();self.event("batch_created",bid,{"domain":domain,"count":count});return bid
 def ready_jobs(self,batch):
  rows=self.db.execute("select j.*,c.batch_id,c.root,b.domain from jobs j join candidates c on c.id=j.candidate_id join batches b on b.id=c.batch_id where c.batch_id=? and j.state='pending' order by c.number,j.rowid",(batch,)).fetchall();done={r[0] for r in self.db.execute("select id from jobs where state='completed'")};return[r for r in rows if all(x in done for x in json.loads(r["depends"]))]
 def prepare(self,j):
  ws=Path(j["workspace"]);ws.mkdir(parents=True,exist_ok=True);candidate=Path(j["root"]);public=candidate/"public";public.mkdir(exist_ok=True)
  # Copy only direct, sanctioned predecessor outputs. Blind jobs receive only
  # freeze_gate/output/public, never integrated private artifacts.
  context=[]
  for dep in json.loads(j["depends"]):
   row=self.db.execute("select role,result,workspace from jobs where id=?",(dep,)).fetchone()
   if j["role"].startswith("blind_solver_") and row and row["role"]!="freeze_gate":continue
   if row and row["result"]:context.append({"role":row["role"],"result":json.loads(row["result"])})
   source=Path(row["workspace"])/"output" if row else None
   if j["role"].startswith("blind_solver_") and row and row["role"]=="freeze_gate":source=source/"public"
   if source and source.exists():shutil.copytree(source,ws/"input"/row["role"],dirs_exist_ok=True)
  text=PROMPTS[j["role"]].format(domain=j["domain"])+"\n\nAuthorized predecessor summaries:\n"+json.dumps(context,indent=2)+"\nAuthorized artifacts are under input/. Put all new artifacts under output/ and write result.json. Do not inspect paths outside this workspace.\n"
  Path(j["prompt"]).write_text(text)
 def run_job(self,j):
  a=self.db.execute("select * from adapters where id=?",(j["adapter"],)).fetchone()
  if not a:raise RuntimeError("missing adapter "+j["adapter"])
  self.prepare(j);ws=Path(j["workspace"]);result_file=ws/"result.json";values={"workspace":str(ws),"prompt_file":j["prompt"],"result_file":str(result_file),"candidate_root":j["root"]};cmd=[x.format(**values) for x in json.loads(a["command_json"])]
  self.db.execute("update jobs set state='running',started=? where id=?",(now(),j["id"]));self.db.commit();self.event("job_started",j["id"],{"role":j["role"],"command":cmd})
  try:
   r=subprocess.run(cmd,cwd=ws,timeout=a["timeout"],capture_output=True,text=True);(ws/"stdout.log").write_text(r.stdout);(ws/"stderr.log").write_text(r.stderr)
   if r.returncode:raise RuntimeError(f"adapter exit {r.returncode}")
   result=json.loads(result_file.read_text()) if result_file.exists() else {"status":"completed","summary":"adapter completed without result.json"}
   if str(result.get("status","")).lower() in {"failed","rejected","blocked"}:raise RuntimeError("worker rejected gate: "+str(result.get("summary",result.get("status"))))
   self.db.execute("update jobs set state='completed',result=?,finished=? where id=?",(json.dumps(result),now(),j["id"]));self.db.commit();self.event("job_completed",j["id"],result)
  except Exception as e:
   self.db.execute("update jobs set state='failed',error=?,finished=? where id=?",(str(e),now(),j["id"]));self.db.commit();self.event("job_failed",j["id"],{"error":str(e)})
 def run(self,batch,max_jobs):
  ran=0
  while ran<max_jobs:
   ready=self.ready_jobs(batch)
   if not ready:break
   self.run_job(ready[0]);ran+=1
  states=dict(self.db.execute("select j.state,count(*) from jobs j join candidates c on c.id=j.candidate_id where c.batch_id=? group by j.state",(batch,)).fetchall());return{"ran":ran,"states":states}
 def status(self,batch):
  b=self.db.execute("select * from batches where id=?",(batch,)).fetchone();rows=self.db.execute("select c.number,c.id,j.role,j.state,j.error from candidates c join jobs j on j.candidate_id=c.id where c.batch_id=? order by c.number,j.rowid",(batch,)).fetchall();return{"batch":dict(b) if b else None,"jobs":[dict(x) for x in rows]}
def main():
 p=argparse.ArgumentParser();p.add_argument("--root",default=".task-factory");s=p.add_subparsers(dest="cmd",required=True)
 a=s.add_parser("adapter-add");a.add_argument("name");a.add_argument("--command",required=True);a.add_argument("--timeout",type=int,default=5400)
 b=s.add_parser("create-batch");b.add_argument("--domain",required=True);b.add_argument("--count",type=int,default=4);b.add_argument("--adapter",required=True)
 r=s.add_parser("run");r.add_argument("batch");r.add_argument("--max-jobs",type=int,default=100)
 q=s.add_parser("status");q.add_argument("batch");x=p.parse_args();f=Factory(x.root)
 if x.cmd=="adapter-add":f.add_adapter(x.name,shlex.split(x.command),x.timeout);print("adapter saved")
 elif x.cmd=="create-batch":print(f.create_batch(x.domain,x.count,x.adapter))
 elif x.cmd=="run":print(json.dumps(f.run(x.batch,x.max_jobs),indent=2))
 else:print(json.dumps(f.status(x.batch),indent=2))
if __name__=="__main__":main()
