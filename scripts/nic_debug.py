"""One-off diagnostic for NIC GePNIC navigation (Dec 2026 portal change)."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from core.driver import get_driver

base = sys.argv[1]
d = get_driver(headless=True)
def state(tag):
    s = d.page_source
    print(f"--- {tag}: url={d.current_url} expired={'has expired' in s} size={len(s)} cookies={[c['name'] for c in d.get_cookies()]}")
try:
    d.get(base); time.sleep(6); state("home")
    soup = BeautifulSoup(d.page_source, "html.parser")
    for a in soup.find_all("a"):
        t = a.get_text(" ", strip=True)
        if t and len(t) < 60:
            print("A", repr(t), {k: (v if isinstance(v, str) else " ".join(v))[:200] for k, v in a.attrs.items()})
    for el in soup.find_all(attrs={"onclick": True})[:40]:
        print("ONCLICK", el.name, el.get_text(" ", strip=True)[:40], el["onclick"][:200])
    for label in ["Tenders by Organisation", "Tenders by Organization", "Tenders by Closing Date", "Search Active Tenders"]:
        d.get(base); time.sleep(5)
        els = d.find_elements(By.XPATH, f"//a[contains(normalize-space(.), '{label}')]")
        print(f"=== click '{label}': {len(els)} matches")
        if not els:
            continue
        d.execute_script("arguments[0].click();", els[0]); time.sleep(6); state(f"after click {label}")
        soup = BeautifulSoup(d.page_source, "html.parser")
        print("  text:", soup.get_text(" ", strip=True)[:400])
        for a in soup.find_all("a", href=True)[:200]:
            if "Organi" in a.get_text() or "Organi" in a["href"]:
                print("  ORG LINK", a.get_text(" ", strip=True)[:60], a["href"][:250])
    d.get(base + "?page=FrontEndTendersByOrganisation&service=page"); time.sleep(5); state("direct org url after home")
finally:
    d.quit()
