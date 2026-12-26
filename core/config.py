"""
core/config.py  –  Central configuration for all sources and output settings.
To add a new source website, just add an entry to SOURCES.
"""

import os

# ── Output / Google Sheets ──────────────────────────────────────────────────
SHEETS_CONFIG_FILE = "sheets.json"
# Each source now writes to its own worksheet tab (see "sheet_tab" in SOURCES
# below) so portals don't share one growing "database". RunState also keys
# its rows by source "key", so sources no longer stomp each other's resume
# position when run in parallel.

# ── Scraping limits (set to None for unlimited) ─────────────────────────────
MAX_ORGANIZATIONS_TO_PROCESS = None
MAX_TENDERS_PER_ORG          = None

# After the normal discovery pass, re-fetch the detail page for already-known
# tenders whose recorded deadline falls within this many days — catches
# corrigendum-driven deadline extensions that the discovery pass alone would
# never see (it stops at the first already-known tender id it hits). Set to
# 0 to disable.
RECHECK_DEADLINE_WINDOW_DAYS = 7

# scripts/prune_expired_sheet_rows.py deletes Sheet rows whose deadline is
# more than this many days in the past — keeps the shared workbook under
# Google's 10M-cell-per-spreadsheet ceiling. Neon (scraped_tenders) is
# unaffected — it's the real, unbounded source of truth; this only trims
# the best-effort Sheets mirror.
SHEETS_PRUNE_GRACE_DAYS = 30

# ── Concurrency ─────────────────────────────────────────────────────────────
MAX_CONCURRENT_DRIVERS = 2   # how many Chrome instances to run in parallel

# ── Google API scopes ────────────────────────────────────────────────────────
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# ── Canonical output columns ────────────────────────────────────────────────
# "Fetch Date" and "Source Website" are always appended automatically.
FIXED_HEADERS = [
    "Source Website",
    "Fetch Date",
    "Organisation",
    "Tender Count",
    "Organization Chain",
    "Tender Reference Number",
    "Tender ID",
    "Tender Type",
    "Tender Category",
    "Form of Contract",
    "Tender Fee in Rs",
    "Tender Fee Exemption Allowed",
    "EMD Amount in Rs",
    "EMD Exemption Allowed",
    "EMD Fee Type",
    "Title",
    "Work Description",
    "NDA/Pre Qualification",
    "Tender Value in Rs",
    "Contract Type",
    "Location",
    "Product Category",
    "Sub Category",
    "Bid Validity(Days)",
    "Period of Work(Days)",
    "Pre Bid Meeting Place",
    "Pre Bid Meeting Address",
    "Pre Bid Meeting Date",
    "Bid Opening Place",
    "Published Date",
    "Bid Opening Date",
    "Document Download / Sale Start Date",
    "Document Download / Sale End Date",
    "Clarification Start Date",
    "Clarification End Date",
    "Bid Submission Start Date",
    "Bid Submission End Date",
    "Tender Inviting Authority Name",
    "Tender Inviting Authority Address",
    "Tender Detail URL",
]

NUMERIC_FIELDS = {"Tender Fee in Rs", "EMD Amount in Rs", "Tender Value in Rs"}

# ── Org filters (optional "org_include" per source) ─────────────────────────
# Regex matched case-insensitively against each organisation name on a NIC
# portal's "Tenders by Organisation" page; only matching orgs are walked.
# A run fails loudly if the pattern matches none, so a renamed org shows up
# as a red job rather than silently missing tenders. Leave "org_include" out
# of a source to walk every organisation (CPPP, MP, UP, ... do that today).
STATE_POWER_ORGS = (
    r"power|electric|energy|vidyut|bijli|\burja\b|transmission|"
    r"hydro|renewable|\bgrid|transco|genco|discom|nedcap|"
    r"\bseb\b|\bpdd\b|non.?conventional|"
    r"\bujvn|\bupcl\b|\bptcul\b|\bpspcl\b|\bpstcl\b|\bjbvnl\b|\bjusnl\b|\bhpsebl?\b|\bwbsedcl\b|\bwbpdcl\b|\bapdcl\b|\baegcl\b|\bapgcl\b|\bjseb\b|\b\w*reda\b"
)
CPSE_POWER_ORGS = STATE_POWER_ORGS + (
    r"|damodar|\bdvc\b|neepco|nhpc|ntpc|thdc|sjvn|\bnlc|bhel|heavy electricals|"
    r"nuclear|npcil|bhavini|ireda|power finance|\bpfc\b|\brec\b|"
    r"rural electrification|seci|solar energy|coal"
)


# ── Source definitions ───────────────────────────────────────────────────────
# Each entry tells the scraper:
#   key          – short stable id, used as the RunState row key (no spaces)
#   name         – human-readable label stored in "Source Website" column
#   base_url     – root URL of the portal
#   scraper      – dotted import path of the scraper class inside scrapers/
#   sheet_tab    – worksheet tab this source writes to (its own "database")
#   enabled      – easy on/off toggle
#
# Portals sharing the NIC eProcure template (eprocure.gov.in, mptenders,
# state GePNIC clones) all use the same CPPPScraper – just point base_url.

SOURCES = [
    {
        "key":      "CPPP",
        "name":     "CPPP / eProcure (Central)",
        "base_url": "https://eprocure.gov.in/eprocure/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData",   # existing tab with 12,000+ already-scraped rows — keep as-is, do NOT rename to TendersData_CPPP
        "enabled":  True,
    },
    {
        "key":      "MP",
        "name":     "MP Tenders",
        "base_url": "https://mptenders.gov.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",   # same template
        "sheet_tab": "TendersData_MP",
        "enabled":  False,   # flip to True once you want to activate
    },
    {
        "key":      "GeM",
        "name":     "GeMportal",
        "base_url": "https://bidplus.gem.gov.in",
        "scraper":  "scrapers.gem_scraper.GeMScraper",
        "sheet_tab": "TendersData_GeM",
        "enabled":  False,
    },
    {
        "key":      "UP",
        "name":     "UP Tenders",
        "base_url": "https://etender.up.nic.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData_UP",
        "enabled":  False,
    },
    {
        "key":      "Rajasthan",
        "name":     "Rajasthan Tenders",
        "base_url": "https://eproc.rajasthan.gov.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData_Rajasthan",
        "enabled":  False,
    },
    {
        "key":      "TN",
        "name":     "Tamil Nadu Tenders",
        "base_url": "https://tntenders.gov.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData_TN",
        "enabled":  False,
    },
    {
        "key":      "Kerala",
        "name":     "Kerala Tenders",
        "base_url": "https://etenders.kerala.gov.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData_Kerala",
        "enabled":  False,
    },
    {
        "key":      "Maharashtra",
        "name":     "Maharashtra Tenders",
        "base_url": "https://mahatenders.gov.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData_Maharashtra",
        "enabled":  False,
    },
    # ── Add more NIC/GePNIC state portals here ───────────────────────────────
    # {
    #     "key":      "Punjab",
    #     "name":     "Punjab Tenders",
    #     "base_url": "https://etenders.punjab.gov.in/nicgep/app",
    #     "scraper":  "scrapers.cppp_scraper.CPPPScraper",
    #     "sheet_tab": "TendersData_Punjab",
    #     "enabled":  False,
    # },
    {
        "key":      "NTPC",
        "name":     "NTPC eProcurement",
        "base_url": "https://eprocurentpc.nic.in/nicgep/app",
        "scraper":  "scrapers.cppp_scraper.CPPPScraper",   # same NIC/GePNIC template as CPPP
        "sheet_tab": "TendersData_NTPC",
        "enabled":  False,   # flip to True once verified
    },
    {
        "key":      "SECI",
        "name":     "Solar Energy Corporation of India (SECI)",
        "base_url": "https://www.seci.co.in",
        "scraper":  "scrapers.seci_scraper.SECIScraper",
        "sheet_tab": "TendersData_SECI",
        "enabled":  False,
    },
    {
        "key":      "SJVN",
        "name":     "SJVN Limited",
        "base_url": "https://sjvn.nic.in",
        "scraper":  "scrapers.sjvn_scraper.SJVNScraper",
        "sheet_tab": "TendersData_SJVN",
        "enabled":  False,
    },
    # ── Phase 1 coverage expansion (Nov 2026): more NIC GePNIC portals ─────
    {
        "key":         "ETENDERS",
        "name":        "eTenders (Central PSUs)",
        "base_url":    "https://etenders.gov.in/eprocure/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_ETENDERS",
        "org_include": CPSE_POWER_ORGS,   # DVC, NEEPCO and other CPSEs
        "enabled":     True,
    },
    {
        "key":         "WB",
        "name":        "West Bengal Tenders",
        "base_url":    "https://wbtenders.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_WB",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "Odisha",
        "name":        "Odisha Tenders",
        "base_url":    "https://tendersodisha.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_Odisha",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "Punjab",
        "name":        "Punjab Tenders",
        "base_url":    "https://eproc.punjab.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_Punjab",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "Haryana",
        "name":        "Haryana Tenders",
        "base_url":    "https://etenders.hry.nic.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_Haryana",
        "org_include": r"board|corporation",   # portal lists only 2 top-level orgs: "Haryana Board Corporation" (HVPN, UHBVN, DHBVN, HPGCL inside) and "Haryana Government"
        "enabled":     True,
    },
    {
        "key":         "HP",
        "name":        "Himachal Pradesh Tenders",
        "base_url":    "https://hptenders.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_HP",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "UK",
        "name":        "Uttarakhand Tenders",
        "base_url":    "https://uktenders.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_UK",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "JK",
        "name":        "Jammu & Kashmir Tenders",
        "base_url":    "https://jktenders.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_JK",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "Jharkhand",
        "name":        "Jharkhand Tenders",
        "base_url":    "https://jharkhandtenders.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_Jharkhand",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    {
        "key":         "Assam",
        "name":        "Assam Tenders",
        "base_url":    "https://assamtenders.gov.in/nicgep/app",
        "scraper":     "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab":   "TendersData_Assam",
        "org_include": STATE_POWER_ORGS,
        "enabled":     True,
    },
    # ── Phase 2 coverage (Nov 2026): PSU / nodal-agency list sites ──────────
    {
        "key":       "POWERGRID",
        "name":      "POWERGRID",
        "base_url":  "https://apps.powergrid.in",
        "scraper":   "scrapers.psu_list_scrapers.PowergridScraper",
        "sheet_tab": "TendersData_POWERGRID",
        "enabled":   True,
    },
    {
        "key":       "NTPCSITE",
        "name":      "NTPC Tender Portal",
        "base_url":  "https://ntpctender.ntpc.co.in",
        "scraper":   "scrapers.psu_list_scrapers.NTPCTenderScraper",
        "sheet_tab": "TendersData_NTPCSITE",
        "enabled":   True,
    },
    {
        "key":       "NGEL",
        "name":      "NTPC Green Energy (NGEL)",
        "base_url":  "https://www.ngel.in",
        "scraper":   "scrapers.psu_list_scrapers.NGELScraper",
        "sheet_tab": "TendersData_NGEL",
        "enabled":   True,
    },
    {
        "key":       "THDC",
        "name":      "THDC India",
        "base_url":  "https://thdc.co.in",
        "scraper":   "scrapers.psu_list_scrapers.THDCScraper",
        "sheet_tab": "TendersData_THDC",
        "enabled":   True,
    },
    {
        "key":       "PFCCL",
        "name":      "PFC Consulting (TBCB)",
        "base_url":  "https://www.pfcclindia.com",
        "scraper":   "scrapers.psu_list_scrapers.PFCCLScraper",
        "sheet_tab": "TendersData_PFCCL",
        "enabled":   True,
    },
    {
        "key":       "RECPDCL",
        "name":      "REC PDCL (TBCB + RE)",
        "base_url":  "https://www.recpdcl.in",
        "scraper":   "scrapers.psu_list_scrapers.RECPDCLScraper",
        "sheet_tab": "TendersData_RECPDCL",
        "enabled":   True,
    },
    # CPPP ePublishing module — central orgs that publish on CPPP without
    # GePNIC e-procurement. Still the old public pages (no captcha) after
    # NIC moved the GePNIC front ends to the nggepnic app in Dec 2026.
    {
        "key":       "CPPP_EPUB",
        "name":      "CPPP ePublishing",
        "base_url":  "https://eprocure.gov.in/epublish/app",
        "scraper":   "scrapers.cppp_scraper.CPPPScraper",
        "sheet_tab": "TendersData_CPPP_EPUB",
        "enabled":   True,
    },
    # PowerGrid: added above as POWERGRID, reading only its last-7-days view.
]
