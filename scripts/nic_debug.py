"""One-off diagnostic: NIC's new GePNIC SPA (nggepnic) — routes and API calls."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bs4 import BeautifulSoup
from core.driver import get_driver

host = sys.argv[1].rstrip("/")          # e.g. https://eprocure.gov.in
d = get_driver(headless=True)
try:
    for route in ["TendersByOrganisation", "TendersByOrganization", "TendersByClosingDate", "ActiveTenders"]:
        d.get(f"{host}/nggepnic/#/{route}"); time.sleep(9)
        soup = BeautifulSoup(d.page_source, "html.parser")
        print(f"=== {route}: url={d.current_url}")
        print("  text:", soup.get_text(" ", strip=True)[300:1100])
        res = d.execute_script("return performance.getEntriesByType('resource').map(e => [e.initiatorType, e.name]);")
        for t, n in res:
            if t in ("xmlhttprequest", "fetch"):
                print("  XHR", n[:300])
        for tr in soup.select("table tr")[:4]:
            print("  ROW", [c.get_text(" ", strip=True)[:50] for c in tr.find_all(["td", "th"])][:7])
        links = [a.get("href") for a in soup.find_all("a", href=True)]
        print("  hrefs:", [h for h in links if h and h != "#"][:30])
        d.execute_script("performance.clearResourceTimings();")
    # replay first API call found with requests-like fetch to see JSON shape
finally:
    d.quit()
