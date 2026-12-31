"""Google Sheets via service account. Sheet columns (row1 headers):
Company | Website | Fit | Confidence | Evidence | Follow-up | Status | Updated
New rows = Company filled, Status empty/pending. Verdict written back to same row."""
import base64, json
from datetime import datetime, timezone
from . import config

def _client():
    import gspread
    from google.oauth2.service_account import Credentials
    raw=config.GOOGLE_CREDS_JSON.strip()
    if not raw: raise RuntimeError("GOOGLE_SERVICE_ACCOUNT_JSON not set")
    if not raw.startswith("{"): raw=base64.b64decode(raw).decode()
    creds=Credentials.from_service_account_info(json.loads(raw),
        scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds)

def worksheet():
    if not config.SHEET_ID: raise RuntimeError("GOOGLE_SHEET_ID not set")
    sh=_client().open_by_key(config.SHEET_ID)
    try: return sh.worksheet(config.SHEET_NAME)
    except Exception: return sh.sheet1

def read_rows():
    ws=worksheet(); values=ws.get_all_values()
    if not values: return ws,[]
    headers=[h.strip().lower() for h in values[0]]
    def idx(name,default): return headers.index(name) if name in headers else default
    ci,wi,si=idx("company",0),idx("website",1),idx("status",6)
    rows=[]
    for i,row in enumerate(values[1:],start=2):
        row=row+[""]*10
        if row[ci].strip():
            rows.append(dict(row_number=i,sheet_row_id=f"{config.SHEET_ID}:{i}:{row[ci].strip().lower()}",
                             name=row[ci].strip(),website=row[wi].strip() or None,status=row[si].strip().lower()))
    return ws,rows

def write_verdict(ws,row_number,verdict):
    # Fit..Updated = columns C..H
    ws.update(f"C{row_number}:H{row_number}",[[verdict.fit,round(verdict.confidence,2),
        " | ".join(verdict.evidence)[:900],verdict.follow_up_question,"done",
        datetime.now(timezone.utc).isoformat()]])
