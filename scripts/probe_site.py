"""
scripts/probe_site.py

Diagnostic for adding a new tender source: loads each URL in a real Chrome
on the GitHub runner (the same place the scraper will run) and prints what
a scraper needs to know — whether the site is reachable from there, the
final URL and title, the tables on the page with their first rows, and the
links that look like tenders, documents or pagination.

Run it from Actions → "Probe Sites" with a space-separated URL list, or
locally:  python scripts/probe_site.py URL [URL ...]
"""

import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bs4 import BeautifulSoup  # noqa: E402

from core.driver import get_driver  # noqa: E402

DUMP_MENU = True
LINK_HINT = re.compile(
    r"tender|nit\b|rfp|rfs|rfq|bid|eoi|notice|corrigend|\.pdf|page=|pageno|next|›|»|archive|active|"
    r"last\s*\d+\s*days|all tenders|search",
    re.IGNORECASE,
)


def cell_text(c, n=50):
    return re.sub(r"\s+", " ", c.get_text(" ", strip=True))[:n]


def probe(driver, url):
    print("=" * 100)
    print(f"PROBE {url}")
    try:
        driver.get(url)
        time.sleep(6)
    except Exception as e:
        print(f"  LOAD ERROR: {str(e)[:200]}")
        try:
            driver.execute_script("window.stop();")
        except Exception:
            pass
        return
    soup = BeautifulSoup(driver.page_source, "html.parser")
    body = soup.get_text(" ", strip=True)
    print(f"  final url : {driver.current_url}")
    print(f"  title     : {soup.title.get_text(strip=True) if soup.title else '-'}")
    print(f"  html size : {len(driver.page_source)} chars, text {len(body)} chars")
    print(f"  text head : {body[:300]}")

    tables = soup.find_all("table")
    print(f"  tables    : {len(tables)}")
    for ti, t in enumerate(tables[:15]):
        rows = t.find_all("tr")
        attrs = {k: v for k, v in t.attrs.items() if k in ("id", "class")}
        print(f"   table {ti} {attrs} rows={len(rows)}")
        for tr in rows[:4]:
            cells = tr.find_all(["td", "th"])
            print(f"      {[cell_text(c) for c in cells[:7]]}")
            for a in tr.find_all("a", href=True)[:3]:
                print(f"        a: {cell_text(a, 40)!r} -> {urljoin(driver.current_url, a['href'])[:160]}")

    # card / list layouts (no tables)
    for sel in ("div.views-row", "li.list-group-item", "div.card", "article", "div.tender", "div[class*=tender]"):
        items = soup.select(sel)
        if len(items) >= 3:
            print(f"  repeated '{sel}': {len(items)} items; first two:")
            for it in items[:2]:
                print(f"      {cell_text(it, 250)!r}")
                for a in it.find_all("a", href=True)[:3]:
                    print(f"        a: {cell_text(a, 40)!r} -> {urljoin(driver.current_url, a['href'])[:160]}")

    seen, shown = set(), 0
    print("  tender-ish links:")
    for a in soup.find_all("a", href=True):
        href = urljoin(driver.current_url, a["href"])
        text = cell_text(a, 60)
        if href in seen or not (LINK_HINT.search(text) or LINK_HINT.search(href)):
            continue
        seen.add(href)
        print(f"      {text!r} -> {href[:180]}")
        shown += 1
        if shown >= 45:
            break
    # elements naming a menu entry we may need to click (NIC menus)
    for word in ("Organisation", "Organization", "Closing Date"):
        hits = [el for el in soup.find_all(string=re.compile(word)) if el.parent is not None][:4]
        for h in hits:
            el = h.parent
            for _ in range(2):
                if el.parent is not None and el.name not in ("a", "button", "li"):
                    el = el.parent
            print(f"  menu '{word}': {str(el)[:500]}")
    if "--dump-menu" in sys.argv[0:0] or DUMP_MENU:
        a = soup.find("a", string=re.compile("Closing Date"))
        ul = a.find_parent("ul") if a else None
        while ul is not None and ul.find_parent("ul") is not None:
            ul = ul.find_parent("ul")
        print(f"  MENU HTML: {str(ul)[:3000] if ul else '-'}")
        for sc in soup.find_all("script"):
            txt = sc.string or ""
            for m_ in re.finditer(r".{0,160}(FrontEnd|service=|page=).{0,200}", txt):
                print(f"  SCRIPT: {m_.group(0)[:360]}")
        for f in soup.find_all("form"):
            print(f"  FORM {f.get('id')} action={f.get('action')} method={f.get('method')}: "
                  + str([(i.get('name'), (i.get('value') or '')[:40]) for i in f.find_all('input')])[:800])
    forms = soup.find_all("form")
    if forms:
        print(f"  forms     : {[(f.get('id'), f.get('action')) for f in forms[:5]]}")


def _fresh_driver():
    d = get_driver(headless=True)
    d.set_page_load_timeout(60)
    return d


def main(urls):
    driver = _fresh_driver()
    try:
        for u in urls:
            try:
                probe(driver, u)
            except Exception as e:
                print(f"  PROBE FAILED: {e}")
            # a site that hangs can leave the driver session unusable;
            # always continue the next URL on a clean browser
            try:
                driver.current_url
            except Exception:
                try:
                    driver.quit()
                except Exception:
                    pass
                driver = _fresh_driver()
    finally:
        driver.quit()


if __name__ == "__main__":
    main(sys.argv[1:])
