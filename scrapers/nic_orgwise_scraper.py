"""
scrapers/nic_orgwise_scraper.py

NIC GePNIC portals on the new front end (nggepnic, rolled out Oct-Dec 2026).

NIC's search pages (Active Tenders, Tenders by Organisation, ...) now need a
captcha on every query, and this scraper does not touch them. It reads the
one listing NIC publishes without a captcha: the organisation-wise page that
buyers link to from their own websites,

    <portal>/#/FrontEndLatestActiveTendersOrgwise?org=<exact organisation name>

and the tender detail page that listing opens. If either ever starts asking
for a captcha, the source fails loudly; do not add a solver.

Each source lists its organisations under "orgs" in core/config.py. The name
must match the portal's own spelling exactly ("NHPC Limited" works, "NHPC
Ltd" returns nothing). One request at a time, REQUEST_GAP seconds apart.
"""

import json
import re
import time
from urllib.parse import parse_qs, quote, urlsplit

from core.base_scraper import BaseScraper

REQUEST_GAP = 1.2
PAGE_SIZE = 50
MAX_PAGES = 40

_FETCH_JS = """
const done = arguments[arguments.length - 1];
fetch(arguments[0], {method: 'POST', headers: {'Content-Type': 'application/json'}, body: arguments[1]})
  .then(r => r.text().then(t => done([r.status, t])))
  .catch(e => done([0, String(e)]));
"""


def _s(v) -> str:
    v = "" if v is None else re.sub(r"\s+", " ", str(v)).strip()
    return "" if v == "NA" else v


def _num(v) -> str:
    return re.sub(r"[^\d.]", "", _s(v))


def map_detail(payload: dict) -> dict:
    """nggepnic tender-info-details JSON -> our column names."""
    head = payload.get("tenderDetails") or {}
    info = payload.get("tenderOtherInfo") or {}
    basic = info.get("tenderBasicDetails") or {}
    fee = info.get("tenderFeeDetails") or {}
    emd = info.get("emdfeeDetails") or {}
    work = info.get("tenderWorkItemDetails") or {}
    dates = info.get("tenderCriticalDates") or {}
    auth = info.get("tenderInvitingAuthority") or {}
    return {
        "Organization Chain": _s(head.get("orgChain")),
        "Tender Reference Number": _s(head.get("tenderRefNo")),
        "Tender ID": _s(head.get("tenderId")),
        "Tender Type": _s(basic.get("tenderType")),
        "Tender Category": _s(basic.get("tenderCategory")),
        "Form of Contract": _s(basic.get("formOfContract") or head.get("formOfContract")),
        "Tender Fee in Rs": _num(fee.get("tenderFee")),
        "Tender Fee Exemption Allowed": _s(fee.get("exemptionAllowed")),
        "EMD Amount in Rs": _num(emd.get("emdAmount")),
        "EMD Exemption Allowed": _s(emd.get("emdExemptionAllowed")),
        "EMD Fee Type": _s(emd.get("emdFeeType")),
        "Title": _s(work.get("tenderTitle") or head.get("tenderTitle")),
        "Work Description": _s(work.get("workDescription")),
        "NDA/Pre Qualification": _s(work.get("preQualDetails")),
        "Tender Value in Rs": _num(work.get("tenderValue")),
        "Contract Type": _s(work.get("contractType")),
        "Location": _s(work.get("location")),
        "Product Category": _s(work.get("productCategory")),
        "Sub Category": _s(work.get("productSubCategory")),
        "Bid Validity(Days)": _s(work.get("bidValidity")),
        "Period of Work(Days)": _s(work.get("periodOfWork")),
        "Pre Bid Meeting Place": _s(work.get("prebidMeetingPlace")),
        "Pre Bid Meeting Address": _s(work.get("prebidMeetingAddress")),
        "Pre Bid Meeting Date": _s(work.get("preBidMeetingDate")),
        "Bid Opening Place": _s(work.get("bidOpeningPlace")),
        "Published Date": _s(dates.get("publishDate") or basic.get("publishDate")),
        "Bid Opening Date": _s(dates.get("bidOpeningDate")),
        "Document Download / Sale Start Date": _s(dates.get("docSaleStartDate")),
        "Document Download / Sale End Date": _s(dates.get("docSaleEndDate")),
        "Clarification Start Date": _s(dates.get("clarificationStartDate")),
        "Clarification End Date": _s(dates.get("clarificationEndDate")),
        "Bid Submission Start Date": _s(dates.get("bidSubStartDate")),
        "Bid Submission End Date": _s(dates.get("bidSubEndDate")),
        "Tender Inviting Authority Name": _s(auth.get("invitingOfficer")),
        "Tender Inviting Authority Address": _s(auth.get("invitingOfficerAddress")),
    }


class NicOrgwiseScraper(BaseScraper):

    def __init__(self, driver, source):
        super().__init__(driver, source)
        p = urlsplit(self.base_url)
        self._api = f"{p.scheme}://{p.netloc}/nggepnic_home_service/home"
        self._opened = False
        self._orgs_with_tenders = 0
        self._last_error = ""
        self._unreachable = ""   # set once, so the other orgs fail at once

    # ── plumbing ─────────────────────────────────────────────────────────────

    def _org_url(self, org: str) -> str:
        return f"{self.base_url}#/FrontEndLatestActiveTendersOrgwise?org={quote(org)}"

    def _post(self, path: str, body: dict):
        """The same call the page itself makes, sent from inside that page."""
        if not self._opened:
            self.driver.set_page_load_timeout(90)
            self.driver.set_script_timeout(90)
            if self._unreachable:
                raise RuntimeError(self._unreachable)
            try:
                self.driver.get(self._org_url(self.source["orgs"][0]))
            except Exception as e:
                self._unreachable = (f"cannot connect to {self.base_url} from this server "
                                     f"({str(e).splitlines()[0][:90]})")
                raise RuntimeError(self._unreachable)
            time.sleep(8)
            self._opened = True
        time.sleep(REQUEST_GAP)
        status, text = self.driver.execute_async_script(
            _FETCH_JS, f"{self._api}/{path}", json.dumps(body))
        if "captcha" in text[:600].lower() and status != 200:
            raise RuntimeError(f"portal now asks for a captcha on {path} — stopping")
        if status != 200:
            raise RuntimeError(f"{path} answered HTTP {status}: {text[:150]}")
        return json.loads(text) if text.strip() else None   # empty body = no tenders

    # ── BaseScraper interface ────────────────────────────────────────────────

    def fetch_org_list(self) -> list[dict]:
        return [{"org_name": o, "tender_count": "", "org_url": self._org_url(o)}
                for o in self.source["orgs"]]

    def fetch_tender_list_incremental(self, org_url, known_ids):
        org = parse_qs(org_url.split("?", 1)[1])["org"][0]
        stubs, hit_known, seen, total = [], False, 0, 0
        try:
            for page in range(MAX_PAGES):
                data = self._post("front-end-latest-active-tenders-orgwise", {
                    "limit": str(PAGE_SIZE), "offset": page * PAGE_SIZE,
                    "isCountRequest": page == 0, "org": org})
                rows = (data or {}).get("frontEndLatestActiveTendersList") or []
                if page == 0:
                    total = (data or {}).get("tendersCount") or 0
                seen += len(rows)
                for r in rows:
                    tid = _s(r.get("tenderId"))
                    if tid in known_ids:
                        hit_known = True
                        continue
                    stubs.append({
                        "tender_id": tid,
                        "title": _s(r.get("tenderTitle")),
                        # opens the buyer's public list; "w" is only for us
                        "detail_url": f"{org_url}&w={quote(_s(r.get('workItemId')))}",
                    })
                # newest first: once a page holds a tender we already have,
                # everything after that page was seen by an earlier run
                if len(rows) < PAGE_SIZE or hit_known:
                    break
        except Exception as e:
            self._last_error = str(e)
            raise
        if seen:
            self._orgs_with_tenders += 1
        print(f"[{self.name}]   {org}: read {seen} of {total} active tenders")
        return stubs, hit_known

    def fetch_tender_detail(self, detail_url: str) -> dict:
        wid = parse_qs(detail_url.partition("?")[2]).get("w", [""])[0]
        if "FrontEndLatestActiveTendersOrgwise" not in detail_url or not wid:
            raise RuntimeError("old-portal link, no longer readable")
        data = self._post("tender-info-details", {"workItemId": wid})
        rec = map_detail(data or {})
        if not rec["Tender ID"]:
            raise RuntimeError("detail page returned no tender")
        rec["Tender Detail URL"] = detail_url
        return rec

    def scrape(self, max_orgs=None, max_per_org=None) -> int:
        written = super().scrape(max_orgs=max_orgs, max_per_org=max_per_org)
        if self._unreachable:
            raise RuntimeError(f"[{self.name}] {self._unreachable}")
        if not self._orgs_with_tenders:
            raise RuntimeError(
                f"[{self.name}] no organisation returned any tender — portal down, "
                f"page changed, or names in \"orgs\" are wrong. {self._last_error}")
        return written
