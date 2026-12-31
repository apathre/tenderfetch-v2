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
    # 1. what link format the public org-wise page expects (its own code)
    d.get("https://eprocure.gov.in/nggepnic/#/FrontEndLatestActiveTendersOrgwise"); time.sleep(12)
    for c in d.execute_script("return performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.endsWith('.js'))"):
        if "vendors" in c: continue
        js = d.execute_script("const r=new XMLHttpRequest();r.open('GET',arguments[0],false);r.send();return r.responseText;", c)
        for m in list(re.finditer(r"frontendLatestTenders", js))[:3]:
            print("CTX", c.rsplit("/",1)[-1], js[max(0,m.start()-1500):m.end()+900].replace("\n"," "))
        for m in list(re.finditer(r"FrontEndLatestActiveTendersOrgwise", js))[:4]:
            print("ROUTE", c.rsplit("/",1)[-1], js[max(0,m.start()-250):m.end()+350].replace("\n"," "))
    # 2. GeM-CPPP 2.0 recent tenders: tabs and paging, as a visitor clicks them
    d.get("about:blank"); d.get("https://eprocure.gov.in/cppp/#/activeTenders"); time.sleep(14)
    def grid(tag):
        s = BeautifulSoup(d.page_source, "html.parser"); t = s.get_text(" ", strip=True)
        print("GRID", tag, re.findall(r"Total Count: ?[\d,]+", t), "url", d.current_url)
        for tr in s.select("table tbody tr")[:12]: print("   ", tr.get_text(" | ", strip=True)[:260])
    grid("central")
    for tab in ("State - Active Tenders", "GeM - Active Bids"):
        els = [e for e in d.find_elements("xpath", f"//*[normalize-space(text())='{tab}' or normalize-space(.)='{tab}']")]
        if els: d.execute_script("arguments[0].click();", els[-1]); time.sleep(12)
        grid(f"{tab} (clicked {len(els)})")
        n = d.find_elements("xpath", "//button[normalize-space(.)='2']")
        if n: d.execute_script("arguments[0].click();", n[0]); time.sleep(8); grid(tab + " page 2")
    # 3. where state / CPSE portals live now
    for u in ("https://etenders.gov.in/", "https://etenders.kerala.gov.in/", "https://wbtenders.gov.in/", "https://eprocurentpc.nic.in/"):
        try:
            d.get("about:blank"); d.get(u); time.sleep(12)
            print("PORTAL", u, "->", d.current_url, d.title, len(d.page_source), d.find_element("tag name","body").text[:150].replace("\n"," "))
        except Exception as e: print("PORTAL", u, "ERR", str(e)[:100])
finally:
    d.quit()
