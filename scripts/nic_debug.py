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
  window.__log.push({m:x.__m, u:x.__u, body:(b||'').toString().slice(0,600), status:x.status, len:r.length, resp:r.slice(0,12000)}); });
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
    from urllib.parse import quote
    d.set_page_load_timeout(60)
    for item in " ".join(sys.argv[2:]).split("~"):
        base, org = item.split("|"); org = org.replace("_", " ")
        try:
            d.get("about:blank")
            d.get(f"{base.strip()}#/FrontEndLatestActiveTendersOrgwise?org={quote(org)}"); time.sleep(13)
            s = BeautifulSoup(d.page_source, "html.parser"); t = s.get_text(" ", strip=True)
            print(f"ORG {base} [{org}] captcha={'captcha' in t.lower()} url={d.current_url}")
            for e in d.execute_script("return window.__log || [];"):
                if "orgwise" in e["u"]: print("  XHR", json.dumps(e)[:1500])
            for tr in s.select("table tbody tr")[:3]: print("  ROW", tr.get_text(" | ", strip=True)[:300])
            els = d.find_elements("css selector", "table tbody tr button, table tbody tr a, table tbody tr i, table tbody tr svg")
            print("  view buttons", len(els))
            if els:
                d.execute_script("window.__log=[]; (arguments[0].click ? arguments[0] : arguments[0].parentElement).click();", els[0]); time.sleep(9)
                b = d.find_element("tag name", "body").text
                print("  DETAIL url", d.current_url, "captcha", "captcha" in b.lower(), b[250:1500].replace("\n", " / "))
                for e in d.execute_script("return window.__log || [];"): print("  DXHR", json.dumps(e)[:9000])
        except Exception as e: print("ORG", item, "ERR", str(e)[:150])
finally:
    d.quit()
