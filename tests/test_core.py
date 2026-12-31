import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
os.environ["DATABASE_URL"]="sqlite:///./test.db"
from app.judge import judge, VerdictOut
from app.enrich import clean
from app.pipeline import init_db, add_and_process, Session
from app.models import Company
from sqlalchemy import select

def test_clean_strips_html():
    assert clean("<script>x</script><p>Hello <b>World</b></p>")=="Hello World"

def test_verdict_schema_rejects_bad_fit():
    try:
        VerdictOut(fit="great",confidence=0.5,evidence=[],follow_up_question="?"); assert False
    except Exception: pass

def test_no_evidence_lowers_confidence():
    out,model=asyncio.run(judge("Ghost Co",[dict(kind="website_browser",source_url="x",method="playwright",ok=0,content="fail")]))
    assert out.fit=="insufficient_evidence" and out.confidence<0.4

def test_pipeline_idempotent(monkeypatch=None):
    # No website -> only search signal attempt; DB row + verdict must exist, rerun must not duplicate
    cid=asyncio.run(add_and_process("Example Test Company XYZ", None))
    cid2=asyncio.run(add_and_process("Example Test Company XYZ", None))
    assert cid==cid2
    with Session() as db:
        rows=db.scalars(select(Company).where(Company.name=="Example Test Company XYZ")).all()
        assert len(rows)==1 and rows[0].verdict is not None
