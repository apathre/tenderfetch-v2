"""Diagnostic: load NIC's public pages as a visitor and log the traffic each
page makes by itself. Fills no captcha and replays no request."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bs4 import BeautifulSoup
from core.driver import get_driver

HOOK = r"""
window.__log = [];
const _o = XMLHttpRequest.prototype.open, _s = XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.open = function(m, u){ this.__m = m; this.__u = u; return _o.apply(this, arguments); };
XMLHttpRequest.prototype.send = function(b){ const x = this; x.addEventListener('load', function(){
  let r=''; try { r = x.responseText; } catch(e) {}
  window.__log.push({m:x.__m, u:x.__u, body:(b||'').toString().slice(0,600), status:x.status, len:r.length, resp:r.slice(0,1500)}); });
  return _s.apply(this, arguments); };
"""
host = sys.argv[1].rstrip("/")
d = get_driver(headless=True)
d.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": HOOK})
SKIP = ("header-content", "footer-content", "date-time", "getToken", "welcomemsg")
def show(tag):
    s = BeautifulSoup(d.page_source, "html.parser")
    t = s.get_text(" ", strip=True)
    print(f"=== {tag} url={d.current_url} captcha_on_page={'captcha' in t.lower()} rows={len(s.select('table tbody tr'))}")
    print("  TEXT", t[250:900])
    for tr in s.select("table tbody tr")[:4]:
        print("  ROW", tr.get_text(" | ", strip=True)[:220])
    for e in d.execute_script("return window.__log || [];"):
        if not any(k in e["u"] for k in SKIP):
            print("  XHR", json.dumps(e)[:2300])
try:
    d.get(f"{host}/nggepnic/#/"); time.sleep(10); show("home")
    app = next((x for x in d.execute_script("return [...document.scripts].map(s=>s.src)") if "/app." in x), None)
    if app:
        js = d.execute_script("const r=new XMLHttpRequest();r.open('GET',arguments[0],false);r.send();return r.responseText;", app)
        print("ROUTES", sorted(set(re.findall(r'path:"([^"]+)"', js)))[:150])
    for r in sys.argv[2:]:
        d.get("about:blank"); d.get(f"{host}/nggepnic/#/{r}"); time.sleep(10); show(r)
    for u in ("https://eprocure.gov.in/cppp/", "https://eprocure.gov.in/cppp/latestactivetendersnew/cpppdata"):
        d.get(u); time.sleep(8); show(u)
        s = BeautifulSoup(d.page_source, "html.parser")
        print("  LINKS", [(a.get_text(" ", strip=True)[:40], a["href"][:110]) for a in s.find_all("a", href=True)
                          if re.search(r"tender|rss|feed|bid|xml", a["href"] + a.get_text(), re.I)][:40])
finally:
    d.quit()
