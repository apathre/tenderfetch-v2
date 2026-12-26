"""
scrapers/cppp_scraper.py
Handles CPPP (eprocure.gov.in) and any NIC/GePNIC state-portal clone.

Key change: fetch_tender_list_incremental() extracts Tender ID directly
from the listing row (last [bracketed] value in the Title cell) and stops
pagination as soon as a known ID is encountered — no wasted detail page loads.
"""

import re
import time
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By

from core.base_scraper import BaseScraper
from core.config import FIXED_HEADERS, NUMERIC_FIELDS

# ── page timing (seconds) ────────────────────────────────────────────────────
T_ORG_LIST  = 6
T_ORG_PAGE  = 4
T_DETAIL    = 4
T_NEXT_PAGE = 4

# Tender ID pattern: YYYY_ORGCODE_NUMBER_VERSION  e.g. 2026_DDA_914625_1
_TENDER_ID_RE = re.compile(r'\d{4}_[A-Z0-9]+_\d+_\d+')


def _extract_tender_id(cell_text: str) -> str:
    """Extract Tender ID from the Title+Ref cell on the listing page."""
    matches = _TENDER_ID_RE.findall(cell_text)
    return matches[-1] if matches else ""


class CPPPScraper(BaseScraper):

    # ── fetch_org_list ───────────────────────────────────────────────────────

    def _session_expired(self) -> bool:
        src = self.driver.page_source
        return "exceptionBox" in src and "session" in src.lower() and "expired" in src.lower()

    def fetch_org_list(self) -> list[dict]:
        url = self.base_url + "?page=FrontEndTendersByOrganisation&service=page"
        print(f"[{self.name}] Loading org list → {url}")
        self.driver.get(url)
        time.sleep(T_ORG_LIST)

        # NIC portals now answer a deep link opened without a session with
        # "Your session in the client area has expired". Open the portal's
        # home page first to get a session, then follow its own
        # "Tenders by Organisation" link (falling back to the direct URL).
        if self._session_expired():
            print(f"[{self.name}] no session yet — opening the home page first")
            self.driver.get(self.base_url)
            time.sleep(T_ORG_LIST)
            link = None
            try:
                link = self.driver.find_element(
                    By.XPATH, "//a[contains(@href,'FrontEndTendersByOrganisation')]")
            except Exception:
                pass
            if link is not None:
                self.driver.execute_script("arguments[0].click();", link)
            else:
                self.driver.get(url)
            time.sleep(T_ORG_LIST)
            if self._session_expired():
                print(f"[{self.name}] still 'session expired' after visiting the home page")
        self.page_has_captcha()

        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        rows = soup.find_all("tr", attrs={"id": lambda x: x and "informal" in x.lower()})

        if len(rows) < 3:
            rows = [
                tr for tr in soup.select("table tr")
                if len(tr.find_all("td")) >= 3
                and tr.find_all("td")[1].get_text(strip=True)
            ]

        orgs = []
        for row in rows:
            tds = row.find_all("td")
            if len(tds) < 3:
                continue
            org_name     = tds[1].get_text(strip=True)
            count_cell   = tds[2]
            tender_count = count_cell.get_text(strip=True)
            link_tag     = count_cell.find("a", href=True)
            if not link_tag:
                continue
            # a real org row has a short name and a numeric count; anything
            # else is layout text caught by the loose fallback selector
            if len(org_name) > 200 or not tender_count.isdigit():
                continue
            org_url = urljoin(self.base_url, link_tag["href"])
            orgs.append({"org_name": org_name, "tender_count": tender_count, "org_url": org_url})

        print(f"[{self.name}] Found {len(orgs)} organisations")
        if len(orgs) < 3:
            # unexpected layout — keep the page for the "Upload debug
            # artifacts" step so the selector can be fixed
            self.save_debug_html(f"debug_orglist_{self.source['key']}.html")
            # also print the page's table layout into the job log, which is
            # readable without downloading the artifact
            print(f"[{self.name}] page title: {soup.title.get_text(strip=True) if soup.title else '-'}"
                  f" | url: {self.driver.current_url}")
            for ti, table in enumerate(soup.find_all("table")[:25]):
                trs = table.find_all("tr", recursive=False) or table.find_all("tr")
                attrs = {k: v for k, v in table.attrs.items() if k in ("id", "class")}
                print(f"[{self.name}] table {ti} {attrs} rows={len(trs)}")
                for tr in trs[:3]:
                    cells = [c.get_text(" ", strip=True)[:40] for c in tr.find_all(["td", "th"], recursive=False)]
                    print(f"[{self.name}]    {cells[:6]}")
        return orgs

    # ── fetch_tender_list_incremental ────────────────────────────────────────

    def fetch_tender_list_incremental(
        self, org_url: str, known_ids: set[str]
    ) -> tuple[list[dict], bool]:
        """
        Paginate through tender list, stopping as soon as a known Tender ID
        is encountered. Tenders are listed newest-first so this is safe.

        Returns (new_stubs, hit_known_id).
        """
        self.driver.get(org_url)
        time.sleep(T_ORG_PAGE)
        self.page_has_captcha()

        stubs: list[dict] = []
        hit_known = False

        while True:
            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            rows = soup.find_all("tr", attrs={"id": lambda x: x and "informal" in x.lower()})

            if len(rows) < 3:
                rows = [
                    tr for tr in soup.select("table tr")
                    if len(tr.find_all("td")) >= 6 and tr.find_all("td")[4].find("a")
                ]

            for tr in rows:
                cells = tr.find_all("td")
                if len(cells) < 6:
                    continue

                title_cell = cells[4]
                cell_text  = title_cell.get_text(separator=" ", strip=True)
                tender_id  = _extract_tender_id(cell_text)

                # ── early exit: hit territory we already have ────────────────
                if tender_id and tender_id in known_ids:
                    hit_known = True
                    return stubs, hit_known

                detail_link = title_cell.find("a", href=True)
                if not detail_link:
                    continue

                href = detail_link["href"]
                # skip navigation links — real detail pages contain service=direct
                if "service=direct" not in href:
                    continue

                detail_url = urljoin(self.base_url, href)
                stubs.append({
                    "title":      cell_text,
                    "detail_url": detail_url,
                    "tender_id":  tender_id,
                })

            # ── pagination ───────────────────────────────────────────────────
            try:
                next_btn = self.driver.find_element(
                    By.XPATH,
                    "//a[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ',"
                    "'abcdefghijklmnopqrstuvwxyz'),'next')]",
                )
                cls = next_btn.get_attribute("class") or ""
                if "disabled" in cls or not next_btn.is_enabled():
                    break
                next_btn.click()
                time.sleep(T_NEXT_PAGE)
            except Exception:
                break

        return stubs, hit_known

    # ── fetch_tender_detail ──────────────────────────────────────────────────

    def fetch_tender_detail(self, detail_url: str) -> dict:
        self.driver.get(detail_url)
        time.sleep(T_DETAIL)
        self.page_has_captcha()

        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        data: dict[str, str] = {h: "" for h in FIXED_HEADERS}
        data["Tender Detail URL"] = detail_url

        ct = self.clean_text
        cn = self.clean_number

        # ── generic td_caption / td_field pairs ─────────────────────────────
        for table in soup.find_all("table", class_="tablebg"):
            for tr in table.find_all("tr"):
                tds = tr.find_all("td")
                i = 0
                while i < len(tds):
                    cell = tds[i]
                    if "td_caption" in cell.get("class", []):
                        caption = ct(cell.get_text())
                        val = ""
                        if i + 1 < len(tds) and "td_field" in tds[i + 1].get("class", []):
                            val = ct(tds[i + 1].get_text())
                            i += 1
                        self._map_caption(data, caption, val, cn)
                    i += 1

        # ── named sections ───────────────────────────────────────────────────
        self._parse_section(soup, "Work Item Details", data, cn, {
            "Title":                 "Title",
            "Work Description":      "Work Description",
            "NDA/Pre Qualification": "NDA/Pre Qualification",
            "Tender Value":          ("Tender Value in Rs", "number"),
            "Product Category":      "Product Category",
            "Sub category":          "Sub Category",
            "Bid Validity":          "Bid Validity(Days)",
            "Period Of Work":        "Period of Work(Days)",
            "Location":              "Location",
            "Pre Bid Meeting Place":    "Pre Bid Meeting Place",
            "Pre Bid Meeting Address":  "Pre Bid Meeting Address",
            "Pre Bid Meeting Date":     "Pre Bid Meeting Date",
            "Bid Opening Place":        "Bid Opening Place",
        })

        self._parse_section(soup, "Critical Dates", data, cn, {
            "Published Date":                      "Published Date",
            "Bid Opening Date":                    "Bid Opening Date",
            "Document Download / Sale Start Date": "Document Download / Sale Start Date",
            "Document Download / Sale End Date":   "Document Download / Sale End Date",
            "Clarification Start Date":            "Clarification Start Date",
            "Clarification End Date":              "Clarification End Date",
            "Bid Submission Start Date":           "Bid Submission Start Date",
            "Bid Submission End Date":             "Bid Submission End Date",
        })

        self._parse_section(soup, "Tender Inviting Authority", data, cn, {
            "Name":    "Tender Inviting Authority Name",
            "Address": "Tender Inviting Authority Address",
        })

        filled = sum(1 for v in data.values() if v)
        print(f"[{self.name}]   extracted {filled}/{len(FIXED_HEADERS)} fields")
        return data

    # ── private helpers ──────────────────────────────────────────────────────

    def _map_caption(self, data, caption, val, cn):
        cap_lower = caption.lower()
        if "organisation chain" in cap_lower:
            data["Organization Chain"] = val; return
        if "tender reference number" in cap_lower:
            data["Tender Reference Number"] = val; return
        if "tender id" in cap_lower:
            data["Tender ID"] = val; return

        for header in FIXED_HEADERS[4:]:
            h_lower = (
                header.lower()
                .replace(" in rs", "")
                .replace("(days)", "")
                .strip()
            )
            if h_lower in cap_lower or cap_lower in h_lower:
                data[header] = cn(val) if header in NUMERIC_FIELDS else val
                return

    def _parse_section(self, soup, section_label, data, cn, mapping):
        anchor = soup.find(string=lambda s: s and section_label in s)
        if not anchor:
            return
        table = anchor.find_parent("table")
        if not table:
            return
        for tr in table.find_all("tr"):
            tds = tr.find_all("td")
            if len(tds) < 2:
                continue
            raw_key = self.clean_text(tds[0].get_text())
            val     = self.clean_text(" ".join(td.get_text() for td in tds[1:]))
            for map_key, target in mapping.items():
                if map_key.lower() in raw_key.lower():
                    if isinstance(target, tuple):
                        header, mode = target
                        data[header] = cn(val) if mode == "number" else val
                    else:
                        data[target] = val
                    break
