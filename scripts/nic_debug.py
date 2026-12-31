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
    for u in sys.argv[2:]:
        d.get("about:blank"); d.get(u); time.sleep(14); show(u)
        s = BeautifulSoup(d.page_source, "html.parser")
        print("  CAPTCHA IMG", [str(x)[:120] for x in s.find_all(["img", "canvas", "input"]) if "captcha" in str(x).lower()][:4])
        print("  INPUTS", [(x.get("id"), x.get("placeholder"), x.get("type")) for x in s.find_all(["input", "select"])][:15])
        print("  TAIL", s.get_text(" ", strip=True)[900:2200])
        # the page's own first row link: open it the way a visitor would
        els = d.find_elements("css selector", "table tbody tr a, table tbody tr button, table tbody tr .cursor-pointer")
        print("  row links", len(els), [e.text[:50] for e in els[:5]])
        if els:
            d.execute_script("window.__log=[]; arguments[0].click();", els[0]); time.sleep(10); show("after first row click")
finally:
    d.quit()
