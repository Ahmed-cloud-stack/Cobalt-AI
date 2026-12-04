#!/usr/bin/env python3
import argparse,json,os,sys,threading,time
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .cli import Factory

ROOT=Path(os.environ.get("TASK_FACTORY_ROOT","/data"));STATIC=Path(__file__).parent/"static";app=FastAPI(title="Harbor Task-Creator Factory")
stop=threading.Event();runner=None
class BatchIn(BaseModel):domain:str="mixed";count:int=4;adapter:str="sensenova-flash"
class AdapterIn(BaseModel):name:str;command:list[str];timeout:int=5400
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
@app.on_event("startup")
def startup():
 global runner;ROOT.mkdir(parents=True,exist_ok=True);ensure_defaults();runner=threading.Thread(target=loop,daemon=True);runner.start()
@app.get("/api/health")
def health():return{"ok":True,"api_key_configured":bool(os.environ.get("TASK_FACTORY_API_KEY")),"root":str(ROOT)}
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
