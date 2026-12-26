"""One-off diagnostic: NIC nggepnic — request shapes for org list / tender list / detail."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.driver import get_driver

host = sys.argv[1].rstrip("/")
API = f"{host}/nggepnic_home_service"
d = get_driver(headless=True)
GET = "const r = new XMLHttpRequest(); r.open('GET', arguments[0], false); r.send(); return r.responseText;"
POST = ("const r = new XMLHttpRequest(); r.open('POST', arguments[0], false); r.setRequestHeader('Content-Type','application/json');"
        "r.send(arguments[1]); return [r.status, r.responseText.slice(0, 3000)];")
try:
    d.get(f"{host}/nggepnic/#/TendersByOrganisation"); time.sleep(10)
    chunks = d.execute_script("return performance.getEntriesByType('resource').map(e => e.name).filter(n => n.endsWith('.js'));")
    print("CHUNKS", chunks)
    for c in chunks:
        if "chunk-vendors" in c:
            continue
        js = d.execute_script(GET, c)
        for kw in ["tendersOrganisationList", "tenderListByOrganisation", "tenderHomeDetails", "tenderInfoDetails", "frontendTenderDetailsExternal"]:
            for m in list(re.finditer(kw, js))[:3]:
                print(f"CTX[{kw}] {c.rsplit('/',1)[-1]}:", js[max(0, m.start()-700):m.end()+700].replace("\n", " "))
    for path, body in [("/rightmenu/tenders-organisation-list", "{}"),
                       ("/rightmenu/tenders-organisation-list", json.dumps({"tenderCategory": "", "productCategory": "", "tenderExpire": ""})),
                       ("/home/tenderSearchByOrganisation", "{}"),
                       ("/home/tenderSearchByOrganisationCount", "{}"),
                       ("/activesearch/get-org-list", "{}")]:
        st, txt = d.execute_script(POST, API + path, body)
        print(f"POST {path} {body} -> {st}: {txt[:1500]}")
finally:
    d.quit()
