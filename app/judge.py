"""LLM structured verdict with validated schema; heuristic fallback lowers confidence."""
import json, httpx
from pydantic import BaseModel, Field, field_validator
from . import config

class VerdictOut(BaseModel):
    fit:str=Field(description="strong_fit | possible_fit | weak_fit | insufficient_evidence")
    confidence:float=Field(ge=0,le=1)
    evidence:list[str]
    follow_up_question:str
    @field_validator("fit")
    @classmethod
    def check(cls,v):
        assert v in {"strong_fit","possible_fit","weak_fit","insufficient_evidence"}; return v

PROMPT="""You judge whether a company is a fit for an AI-automation vendor (LH2-style: agents/automation for business operations).
FIT = evidence of: growing/hiring team, operational complexity, digital product, recent momentum. NOT fit = no web presence, defunct, purely offline micro-business.
Use ONLY the signals. Every evidence item must cite a signal kind/URL. Weak/missing evidence => insufficient_evidence and confidence <0.4.
Return ONLY JSON: {"fit":...,"confidence":0-1,"evidence":[...],"follow_up_question":"..."}"""

async def judge(name, signals):
    ok=[s for s in signals if s["ok"] and len(s["content"])>80]
    if config.LLM_API_KEY and ok:
        payload={"model":config.LLM_MODEL,"temperature":0.2,"response_format":{"type":"json_object"},
          "messages":[{"role":"system","content":PROMPT},
                      {"role":"user","content":f"Company: {name}\n\n"+"\n\n".join(f"[{s['kind']} via {s['method']} {s['source_url']}]\n{s['content'][:2500]}" for s in ok)}]}
        async with httpx.AsyncClient(timeout=60) as c:
            r=await c.post(f"{config.LLM_BASE_URL}/chat/completions",json=payload,headers={"Authorization":f"Bearer {config.LLM_API_KEY}"})
            r.raise_for_status()
            out=VerdictOut.model_validate(json.loads(r.json()["choices"][0]["message"]["content"]))
            # Grounding guard: cap confidence by evidence volume
            out.confidence=min(out.confidence, 0.45+0.15*len(ok))
            return out, config.LLM_MODEL
    # Fallback: transparent heuristic, deliberately low confidence
    text=" ".join(s["content"].lower() for s in ok)
    hits=[k for k in ("careers","hiring","jobs","ai","automation","platform","customers","growth") if k in text]
    if not ok:
        return VerdictOut(fit="insufficient_evidence",confidence=0.15,evidence=["No signal fetched successfully"],follow_up_question=f"What is {name}'s official website?"),"heuristic-fallback"
    fit="possible_fit" if len(hits)>=3 else "weak_fit"
    return VerdictOut(fit=fit,confidence=min(0.35+0.05*len(hits),0.6),
        evidence=[f"Keyword signals found: {', '.join(hits) or 'none'} (heuristic, no LLM key configured)"],
        follow_up_question=f"Who owns operations/automation at {name}?"),"heuristic-fallback"
