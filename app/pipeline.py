import json, logging
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from . import config
from .models import Base, Company, Signal, Verdict
from .enrich import collect
from .judge import judge

log=logging.getLogger("pipeline")
engine=create_engine(config.DATABASE_URL, connect_args={"check_same_thread":False} if config.DATABASE_URL.startswith("sqlite") else {})
Session=sessionmaker(bind=engine)
def init_db(): Base.metadata.create_all(engine)

async def process_company(db, company:Company):
    """Idempotent: signals replaced, verdict upserted; one failure never kills the run."""
    try:
        signals=await collect(company.name, company.website)
        company.signals.clear(); db.flush()
        for s in signals: company.signals.append(Signal(**s))
        verdict,model=await judge(company.name, signals)
        if company.verdict:
            v=company.verdict; v.fit,v.confidence=verdict.fit,verdict.confidence
            v.evidence=json.dumps(verdict.evidence); v.follow_up=verdict.follow_up_question; v.model=model
        else:
            company.verdict=Verdict(fit=verdict.fit,confidence=verdict.confidence,
                evidence=json.dumps(verdict.evidence),follow_up=verdict.follow_up_question,model=model)
        company.status="done"; db.commit()
        return verdict
    except Exception as e:
        db.rollback(); company.status=f"error: {e}"[:200]; db.commit(); log.exception("company failed"); return None

async def run_pipeline(force=False):
    """Poll Sheet -> process new/pending rows -> sync verdicts back. Returns summary."""
    from .sheets import read_rows, write_verdict
    init_db(); summary={"seen":0,"processed":0,"skipped":0,"errors":[]}
    try: ws,rows=read_rows()
    except Exception as e:
        summary["errors"].append(f"sheets: {e}"); return summary
    with Session() as db:
        for r in rows:
            summary["seen"]+=1
            company=db.scalar(select(Company).where(Company.sheet_row_id==r["sheet_row_id"]))
            if company and company.status=="done" and r["status"]=="done" and not force:
                summary["skipped"]+=1; continue
            if not company:
                company=Company(sheet_row_id=r["sheet_row_id"],name=r["name"],website=r["website"]); db.add(company); db.commit()
            verdict=await process_company(db,company)
            if verdict:
                try: write_verdict(ws,r["row_number"],verdict); summary["processed"]+=1
                except Exception as e: summary["errors"].append(f"writeback {r['name']}: {e}")
            else: summary["errors"].append(r["name"])
    return summary

async def add_and_process(name,website=None):
    """On-demand path (also used for demo without Sheet)."""
    init_db()
    with Session() as db:
        key=f"api:{name.strip().lower()}"
        company=db.scalar(select(Company).where(Company.sheet_row_id==key))
        if not company:
            company=Company(sheet_row_id=key,name=name,website=website); db.add(company); db.commit()
        elif website: company.website=website; db.commit()
        await process_company(db,company)
        return company.id
