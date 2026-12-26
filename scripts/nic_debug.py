"""One-off diagnostic: capture NIC nggepnic API requests/responses."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from selenium.webdriver.common.by import By
from core.driver import get_driver

HOOK = r"""
window.__log = [];
const _open = XMLHttpRequest.prototype.open, _send = XMLHttpRequest.prototype.send, _set = XMLHttpRequest.prototype.setRequestHeader;
XMLHttpRequest.prototype.open = function(m, u){ this.__m = m; this.__u = u; this.__h = {}; return _open.apply(this, arguments); };
XMLHttpRequest.prototype.setRequestHeader = function(k, v){ this.__h[k] = v; return _set.apply(this, arguments); };
XMLHttpRequest.prototype.send = function(b){ const x = this; x.addEventListener('load', function(){
  window.__log.push({m: x.__m, u: x.__u, h: x.__h, body: (b || '').toString().slice(0, 1500), status: x.status, resp: (x.responseText || '').slice(0, 2500)}); });
  return _send.apply(this, arguments); };
"""
host = sys.argv[1].rstrip("/")
d = get_driver(headless=True)
d.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": HOOK})
def dump(tag, skip=("header-content", "footer-content", "date-time", "home-page-content")):
    print(f"##### {tag}")
    for e in d.execute_script("return window.__log || [];"):
        if any(s in e["u"] for s in skip):
            continue
        print(json.dumps(e)[:4500])
    d.execute_script("window.__log = [];")
def click_text(txt):
    els = d.find_elements(By.XPATH, f"//button[contains(normalize-space(.), '{txt}')] | //input[@value='{txt}']")
    print(f"  click '{txt}': {len(els)}")
    if els:
        d.execute_script("arguments[0].click();", els[-1]); time.sleep(8)
try:
    d.get(f"{host}/nggepnic/#/TendersByOrganisation"); time.sleep(9); dump("org page load")
    click_text("Search"); dump("org search")
    rows = d.find_elements(By.CSS_SELECTOR, "table tbody tr")
    print("  org rows:", len(rows), [r.text[:80] for r in rows[:3]])
    links = d.find_elements(By.CSS_SELECTOR, "table tbody tr a, table tbody tr button")
    if links:
        d.execute_script("arguments[0].click();", links[0]); time.sleep(8); dump("org -> tender list")
        print("  url:", d.current_url)
        rows = d.find_elements(By.CSS_SELECTOR, "table tbody tr")
        print("  tender rows:", len(rows), [r.text[:150] for r in rows[:2]])
        links = d.find_elements(By.CSS_SELECTOR, "table tbody tr a, table tbody tr button")
        if links:
            d.execute_script("arguments[0].click();", links[0]); time.sleep(8); dump("tender detail")
            print("  url:", d.current_url)
            print("  detail text:", d.find_element(By.TAG_NAME, "body").text[:1500])
finally:
    d.quit()
