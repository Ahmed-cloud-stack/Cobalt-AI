#!/usr/bin/env python3
import argparse,datetime,json,os,shutil,sys,threading,time,uuid
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .cli import Factory
from .fast_engine import generate
from .fast_gates import validate_package

ROOT=Path(os.environ.get("TASK_FACTORY_ROOT","/data"));STATIC=Path(__file__).parent/"static";app=FastAPI(title="Harbor Task-Creator Factory")
stop=threading.Event();runner=None
class BatchIn(BaseModel):domain:str="mixed";count:int=4;adapter:str="sensenova-flash"
class AdapterIn(BaseModel):name:str;command:list[str];timeout:int=5400
class FastRunIn(BaseModel):domain:str="surprise";count:int=1;model:str="sensenova-6.8-flash";time_budget_seconds:int=300
def factory():return Factory(ROOT)
def ensure_defaults():
 f=factory();python=sys.executable
 f.db.execute("update jobs set state='pending',started=null where state='running'");f.db.commit()
 for name,model in (("sensenova-flash","sensenova-6.8-flash"),("sensenova-flash-lite","sensenova-6.8-flash-lite")):
  cmd=[python,"-m","task_factory.openai_worker","--workspace","{workspace}","--prompt-file","{prompt_file}","--result-file","{result_file}","--model",model]
  f.add_adapter(name,cmd,5400)
def loop():
 while not stop.is_set():
  f=factory();rows=f.db.execute("select id from batches where state in ('ready','running') order by created").fetchall()
  for row in rows:
   bid=row[0];f.db.execute("update batches set state='running' where id=?",(bid,));f.db.commit();ready=f.ready_jobs(bid)
   if ready:f.run_job(ready[0])
   else:
    states=dict(f.db.execute("select j.state,count(*) from jobs j join candidates c on c.id=j.candidate_id where c.batch_id=? group by j.state",(bid,)).fetchall())
    if states.get("failed",0):f.db.execute("update batches set state='failed' where id=?",(bid,));f.db.commit()
    elif states.get("pending",0)==0 and states.get("running",0)==0:f.db.execute("update batches set state='completed' where id=?",(bid,));f.db.commit()
  stop.wait(2)
def fast_root():
 p=ROOT/"fast";p.mkdir(parents=True,exist_ok=True);return p
def fast_state(run_id):
 path=fast_root()/run_id/"state.json"
 return json.loads(path.read_text()) if path.exists() else None
def save_fast(run_id,state):
 path=fast_root()/run_id/"state.json";path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(".tmp");tmp.write_text(json.dumps(state,indent=2)+"\n");tmp.replace(path)
def template_text(domain):
 base=Path(__file__).parent/"fast_templates";parts=[]
 for name in ("manifest.json","blueprints.json","hardness_clusters.json"):parts.append(f"--- {name} ---\n"+(base/name).read_text())
 for path in sorted((base/"package").rglob("*")):
  if path.is_file():parts.append(f"--- skeleton/{path.relative_to(base/'package')} ---\n"+path.read_text())
 return "\n".join(parts)+f"\nRequested domain: {domain}\n"
def execute_fast(run_id,data):
 state=fast_state(run_id);started=time.monotonic()
 try:
  state.update(state="running",phase="five_agents",progress=10,message="Five specialists are working concurrently");save_fast(run_id,state)
  for number in range(1,data["count"]+1):
   target=fast_root()/run_id/f"candidate_{number}"
   generate(f"Create a fresh, non-clone hard Harbor repair task in {data['domain']}",target,template_text(data["domain"]),timeout=max(30,min(150,data["time_budget_seconds"]//2)),model=data["model"])
   state.update(phase="structural_gates",progress=70,message=f"Checking candidate {number}");save_fast(run_id,state)
   report=validate_package(target/"package").to_dict();(target/"gate_report.json").write_text(json.dumps(report,indent=2)+"\n")
  archive=shutil.make_archive(str(fast_root()/(run_id+"-candidates")),"zip",fast_root()/run_id)
  state.update(state="completed",phase="ready_for_oracle",progress=100,message="Generated and structurally checked; container Oracle/NOP and blind calibration are still required",archive=archive,elapsed_seconds=round(time.monotonic()-started),finished=datetime.datetime.now(datetime.timezone.utc).isoformat())
 except Exception as exc:
  state.update(state="failed",phase="failed",message=str(exc)[:500],elapsed_seconds=round(time.monotonic()-started),finished=datetime.datetime.now(datetime.timezone.utc).isoformat())
 save_fast(run_id,state)
@app.on_event("startup")
def startup():
 global runner;ROOT.mkdir(parents=True,exist_ok=True);ensure_defaults();runner=threading.Thread(target=loop,daemon=True);runner.start()
@app.get("/api/health")
def health():return{"ok":True,"api_key_configured":bool(os.environ.get("TASK_FACTORY_API_KEY")),"root":str(ROOT)}
@app.get("/api/fast/config")
def fast_config():
 slots=[{"slot":n,"configured":bool(os.environ.get(f"TASK_FACTORY_API_KEY_{n}") or os.environ.get("TASK_FACTORY_API_KEY"))} for n in range(1,6)]
 return{"ready":all(x["configured"] for x in slots),"model":os.environ.get("TASK_FACTORY_MODEL","sensenova-6.8-flash"),"slots":slots,"configured_count":sum(x["configured"] for x in slots)}
@app.get("/api/fast/runs")
def fast_runs():return sorted([json.loads(p.read_text()) for p in fast_root().glob("*/state.json")],key=lambda x:x["created"],reverse=True)
@app.post("/api/fast/runs")
def create_fast(data:FastRunIn):
 if data.count<1 or data.count>5:raise HTTPException(400,"count must be 1..5")
 if not fast_config()["ready"]:raise HTTPException(400,"configure five API key slots in the server .env")
 run_id="fast_"+uuid.uuid4().hex[:10];state={"id":run_id,"state":"queued","phase":"queued","progress":0,"domain":data.domain,"count":data.count,"created":datetime.datetime.now(datetime.timezone.utc).isoformat(),"message":"Queued"};save_fast(run_id,state)
 threading.Thread(target=execute_fast,args=(run_id,data.model_dump()),daemon=True).start();return state
@app.get("/api/fast/runs/{run_id}")
def get_fast(run_id:str):
 state=fast_state(run_id)
 if not state:raise HTTPException(404,"run not found")
 return state
@app.get("/api/fast/runs/{run_id}/download")
def download_fast(run_id:str):
 state=fast_state(run_id);path=Path(state.get("archive","")) if state else Path()
 if not state or state.get("state")!="completed" or not path.is_file():raise HTTPException(404,"archive not ready")
 return FileResponse(path,filename=f"{run_id}-candidates.zip",media_type="application/zip")
@app.get("/api/batches")
def batches():return[dict(x) for x in factory().db.execute("select * from batches order by created desc")]
@app.post("/api/batches")
def create(data:BatchIn):
 if data.count<1 or data.count>100:raise HTTPException(400,"count must be 1..100")
 f=factory();return{"id":f.create_batch(data.domain,data.count,data.adapter)}
@app.get("/api/batches/{bid}")
def status(bid:str):
 result=factory().status(bid)
 if not result["batch"]:raise HTTPException(404,"batch not found")
 return result
@app.post("/api/batches/{bid}/pause")
def pause(bid:str):
 f=factory();f.db.execute("update batches set state='paused' where id=?",(bid,));f.db.commit();return{"ok":True}
@app.post("/api/batches/{bid}/resume")
def resume(bid:str):
 f=factory();f.db.execute("update batches set state='ready' where id=?",(bid,));f.db.commit();return{"ok":True}
@app.get("/api/events")
def events(after:int=0,limit:int=300):return[dict(x) for x in factory().db.execute("select * from events where id>? order by id desc limit ?",(after,min(limit,1000)))]
@app.get("/api/adapters")
def adapters():return[{"id":x["id"],"timeout":x["timeout"]} for x in factory().db.execute("select * from adapters")]
@app.post("/api/adapters")
def adapter(data:AdapterIn):factory().add_adapter(data.name,data.command,data.timeout);return{"ok":True}
app.mount("/static",StaticFiles(directory=STATIC),name="static")
@app.get("/")
def index():return FileResponse(STATIC/"index.html")
def main():
 import uvicorn;p=argparse.ArgumentParser();p.add_argument("--host",default="0.0.0.0");p.add_argument("--port",type=int,default=8000);a=p.parse_args();uvicorn.run("task_factory.service:app",host=a.host,port=a.port,reload=False)
if __name__=="__main__":main()
