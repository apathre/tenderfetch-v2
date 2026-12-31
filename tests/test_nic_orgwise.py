"""Offline checks for scrapers/nic_orgwise_scraper.py (no network, no Chrome).
    python tests/test_nic_orgwise.py
"""
import json, sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import selenium  # noqa: F401
except ImportError:
    for n in ["selenium", "selenium.webdriver", "selenium.webdriver.remote", "selenium.webdriver.remote.webdriver"]:
        sys.modules[n] = types.ModuleType(n)
    sys.modules["selenium.webdriver.remote.webdriver"].WebDriver = object
import scrapers.nic_orgwise_scraper as m  # noqa: E402
from core.config import FIXED_HEADERS, SOURCES  # noqa: E402
m.time.sleep = lambda s: None
DETAIL = {"tenderDetails": {"tenderId": "2026_NHPC_1_1", "orgChain": "NHPC Limited||HO", "tenderRefNo": "R/1"},
          "tenderOtherInfo": {"tenderWorkItemDetails": {"tenderTitle": "Solar", "tenderValue": "64,90,000", "remarks": "NA", "prebidMeetingPlace": "NA"},
                              "emdfeeDetails": {"emdAmount": "1,30,000"}, "tenderCriticalDates": {"bidSubEndDate": "20-Jan-2027 05:00 PM"}}}


class Driver:
    def __init__(self, n, status=200, text=None): self.n, self.status, self.text, self.calls = n, status, text, []
    def set_page_load_timeout(self, t): pass
    set_script_timeout = set_page_load_timeout
    def get(self, u): pass
    def execute_async_script(self, js, url, body):
        b = json.loads(body); self.calls.append((url, b))
        if self.text is not None: return [self.status, self.text]
        if "tender-info" in url: return [200, json.dumps(DETAIL)]
        rows = [{"tenderId": f"T{i}", "tenderTitle": "x", "workItemId": f"w-{i}_="} for i in range(self.n)][b["offset"]:b["offset"] + int(b["limit"])]
        return [200, json.dumps({"frontEndLatestActiveTendersList": rows, "tendersCount": self.n}) if rows else ""]


def make(d): return m.NicOrgwiseScraper(d, {"key": "X", "name": "X", "base_url": "https://eprocure.gov.in/nggepnic/", "orgs": ["A & B (P) Ltd"]})


def test_paging_and_detail():
    d = Driver(120); s = make(d); org = s.fetch_org_list()[0]
    stubs, hit = s.fetch_tender_list_incremental(org["org_url"], set())
    assert len(stubs) == 120 and not hit and d.calls[0][1]["org"] == "A & B (P) Ltd", d.calls[0]
    assert d.calls[0][0] == "https://eprocure.gov.in/nggepnic_home_service/home/front-end-latest-active-tenders-orgwise"
    rec = s.fetch_tender_detail(stubs[7]["detail_url"])
    assert d.calls[-1][1] == {"workItemId": "w-7_="}, d.calls[-1]
    assert rec["Tender Value in Rs"] == "6490000" and rec["EMD Amount in Rs"] == "130000" and rec["Pre Bid Meeting Place"] == ""
    assert set(rec) <= set(FIXED_HEADERS), set(rec) - set(FIXED_HEADERS)


def test_stops_after_page_with_known_id():
    d = Driver(120); s = make(d)
    stubs, hit = s.fetch_tender_list_incremental(s.fetch_org_list()[0]["org_url"], {"T10"})
    assert hit and len(stubs) == 49 and len(d.calls) == 1


def test_empty_org_and_captcha():
    s = make(Driver(0)); assert s.fetch_tender_list_incremental(s.fetch_org_list()[0]["org_url"], set()) == ([], False)
    s = make(Driver(0, 400, '{"error-details":{"captcha":"invalid Captcha."}}'))
    try: s.fetch_tender_list_incremental(s.fetch_org_list()[0]["org_url"], set())
    except RuntimeError as e: assert "captcha" in str(e)
    else: raise AssertionError("captcha must stop the run")


def test_unreachable_fails_fast():
    d = Driver(5); tries = []
    def down(u): tries.append(u); raise RuntimeError("timeout")
    d.get = down; s = make(d)
    for _ in range(3):
        try: s.fetch_tender_list_incremental(s.fetch_org_list()[0]["org_url"], set())
        except RuntimeError as e: assert "cannot connect" in str(e)
        else: raise AssertionError
    assert len(tries) == 1


def test_config():
    for s in SOURCES:
        if s["scraper"].endswith("NicOrgwiseScraper"):
            assert s["base_url"].endswith("/") and s["orgs"] and len(set(s["orgs"])) == len(s["orgs"]), s["key"]


if __name__ == "__main__":
    bad = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_"):
            try: fn(); print("PASS ", k)
            except Exception as e: bad += 1; print("FAIL ", k, repr(e)[:400])
    sys.exit(1 if bad else 0)
