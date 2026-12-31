"""Independent signals. Browser automation first (Playwright), HTTP fallback recorded honestly."""
import re, httpx
from urllib.parse import urlparse, urljoin

def clean(html:str, limit=4000):
    text=re.sub(r"<script.*?</script>|<style.*?</style>"," ",html,flags=re.S|re.I)
    text=re.sub(r"<[^>]+>"," ",text); text=re.sub(r"\s+"," ",text).strip()
    return text[:limit]

async def browser_signal(url:str):
    """Real browser automation on a public page. Raises if Playwright/browser unavailable."""
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True, args=["--no-sandbox"])
        page=await browser.new_page(user_agent="LH2CompanyIntel/1.0")
        await page.goto(url, timeout=20000, wait_until="domcontentloaded")
        title=await page.title()
        text=await page.inner_text("body")
        await browser.close()
        return f"TITLE: {title}\n{re.sub(r'\\s+',' ',text)[:4000]}"

async def http_signal(url:str):
    async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent":"LH2CompanyIntel/1.0"}) as c:
        r=await c.get(url); r.raise_for_status()
        return clean(r.text)

async def collect(name:str, website:str|None):
    signals=[]
    base=website or ""
    if base and not base.startswith("http"): base="https://"+base
    if base:
        # 1) Browser automation on homepage
        try:
            signals.append(dict(kind="website_browser",source_url=base,method="playwright",ok=1,content=await browser_signal(base)))
        except Exception as e:
            try: signals.append(dict(kind="website_browser",source_url=base,method="http_fallback_after_browser_error",ok=1,content=await http_signal(base)))
            except Exception as e2: signals.append(dict(kind="website_browser",source_url=base,method="playwright",ok=0,content=f"browser:{e}; http:{e2}"[:500]))
        # 2) Careers page probe (independent signal: hiring activity)
        for path in ("/careers","/jobs","/about"):
            u=urljoin(base+"/",path.lstrip("/"))
            try:
                signals.append(dict(kind=f"page{path}",source_url=u,method="http",ok=1,content=await http_signal(u))); break
            except Exception as e:
                signals.append(dict(kind=f"page{path}",source_url=u,method="http",ok=0,content=str(e)[:300]))
    # 3) Public search/news signal via DuckDuckGo HTML (no key, public)
    q=f"https://html.duckduckgo.com/html/?q={httpx.QueryParams({'q':name+' company news hiring'})['q']}"
    try: signals.append(dict(kind="web_search",source_url=q,method="http",ok=1,content=await http_signal(q)))
    except Exception as e: signals.append(dict(kind="web_search",source_url=q,method="http",ok=0,content=str(e)[:300]))
    return signals
