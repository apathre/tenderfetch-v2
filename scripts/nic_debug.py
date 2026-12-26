"""One-off diagnostic: NIC nggepnic — API endpoints from the JS bundle + org form."""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from selenium.webdriver.common.by import By
from core.driver import get_driver

host = sys.argv[1].rstrip("/")
d = get_driver(headless=True)
try:
    d.get(f"{host}/nggepnic/#/TendersByOrganisation"); time.sleep(10)
    scripts = d.execute_script("return [...document.scripts].map(s => s.src).filter(Boolean);")
    print("SCRIPTS", scripts)
    for src in scripts:
        js = d.execute_script("const r = new XMLHttpRequest(); r.open('GET', arguments[0], false); r.send(); return r.responseText;", src)
        print(f"== {src} ({len(js)} chars)")
        names = sorted(set(re.findall(r"""["'`](/?(?:home|rightmenu|activesearch|tender|search|common|view|detail|org)[A-Za-z0-9_\-/]*)["'`]""", js)))
        print("  ENDPOINTS:", names[:400])
        for kw in ["tenders-organisation-search-criteria", "organisation", "tender-detail", "view-tender", "captcha"]:
            for m in list(re.finditer(re.escape(kw), js, re.I))[:3]:
                print(f"  CTX[{kw}]:", js[max(0, m.start()-300):m.end()+400].replace("\n", " "))
    print("BUTTONS", [(b.tag_name, b.text[:30], b.get_attribute("class")) for b in d.find_elements(By.CSS_SELECTOR, "button, input[type=button], input[type=submit]")][:30])
    print("FORM HTML", d.execute_script("const t = document.querySelector('form') || document.querySelector('.card'); return t ? t.outerHTML.slice(0, 5000) : '-';"))
finally:
    d.quit()
