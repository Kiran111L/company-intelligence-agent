import asyncio, json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import select
from . import config
from .pipeline import Session, init_db, run_pipeline, add_and_process
from .models import Company

async def scheduler():
    while True:
        await asyncio.sleep(config.POLL_SECONDS)
        try: await run_pipeline()
        except Exception: pass

@asynccontextmanager
async def lifespan(app):
    init_db(); task=asyncio.create_task(scheduler()); yield; task.cancel()

app=FastAPI(title="Company Intelligence Agent", lifespan=lifespan)

@app.get("/",response_class=HTMLResponse)
def home():
    return """<h1>Company Intelligence Agent</h1><p>Companies in (Google Sheet) → browser+web signals → DB → LLM verdict → back to Sheet.</p>
<ul><li><a href="/health">/health</a></li><li><a href="/companies">/companies</a></li>
<li>POST /trigger — run pipeline now</li><li>POST /companies {"name":"...","website":"..."} — add &amp; judge on demand</li></ul>"""

@app.get("/health")
def health(): return {"ok":True,"sheet_configured":bool(config.SHEET_ID and config.GOOGLE_CREDS_JSON),"llm_configured":bool(config.LLM_API_KEY)}

def serialize(c:Company):
    return {"id":c.id,"name":c.name,"website":c.website,"status":c.status,
      "signals":[{"kind":s.kind,"method":s.method,"source_url":s.source_url,"ok":bool(s.ok)} for s in c.signals],
      "verdict":({"fit":c.verdict.fit,"confidence":c.verdict.confidence,"evidence":json.loads(c.verdict.evidence),
                   "follow_up_question":c.verdict.follow_up,"model":c.verdict.model} if c.verdict else None)}

@app.get("/companies")
def companies():
    with Session() as db: return [serialize(c) for c in db.scalars(select(Company)).all()]

@app.get("/companies/{cid}")
def company(cid:int):
    with Session() as db:
        c=db.get(Company,cid)
        if not c: raise HTTPException(404)
        return serialize(c)

class AddCompany(BaseModel): name:str; website:str|None=None
@app.post("/companies")
async def add(body:AddCompany):
    cid=await add_and_process(body.name,body.website)
    with Session() as db: return serialize(db.get(Company,cid))

@app.post("/trigger")
async def trigger(x_trigger_token:str|None=Header(default=None)):
    if config.TRIGGER_TOKEN and x_trigger_token!=config.TRIGGER_TOKEN: raise HTTPException(401)
    return await run_pipeline()
