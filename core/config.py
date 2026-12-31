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

# NIC portals ("orgs"): exact organisation names as the portal spells them,
# taken from our own runs before NIC's Dec 2026 change. See
# scrapers/nic_orgwise_scraper.py.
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
        "base_url": "https://eprocure.gov.in/nggepnic/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData",   # existing tab with 12,000+ already-scraped rows — keep as-is, do NOT rename to TendersData_CPPP
        "enabled":  True,
        "orgs": [
            "NHPC Limited",
            "Chenab Valley Power Projects (P) Ltd",
            "Grid Controller of India Limited",
            "Department of Atomic Energy",
            "Nuclear Fuel Complex",
            "Nuclear Recycle Board",
            "Heavy Water Board",
            "Central Water and Power Research Station",
            "Department of Heavy Industry",
        ],
    },
    {
        "key":      "MP",
        "name":     "MP Tenders",
        "base_url": "https://mptenders.gov.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData_MP",
        "enabled":  False,   # flip to True once you want to activate
        "orgs": [
            "MP Power Transmission Co. Ltd.",
            "Madhya Pradesh Power Generating Company Limited",
            "Madhya Pradesh Power Management Company Limited-Jabalpur",
            "Madhya Pradesh Madhya Kshetra Vidyut Vitaran Company Limited",
            "Madhya Pradesh Paschim Kshetra Vidyut Vitran Company Ltd",
            "Madhya Pradesh Poorv Kshetra Vidyut Vitaran Company Limited",
            "Madhya Pradesh Urja Vikas Nigam Limitted",
            "Rewa Ultra Mega Solar Limited",
        ],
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
        "base_url": "https://etender.up.nic.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData_UP",
        "enabled":  False,
        "orgs": [
            "Uttar Pradesh Power Corporation Ltd.",
            "U.P. Power Transmission Corporation Ltd.",
            "UP Power Transmission Corp.Ltd (Operation)",
            "UP Power Transmission Corp.Ltd (Works and Projects))",
            "UP Rajya Vidyut Utpadan Nigam Ltd",
            "Uttar Pradesh Jal Vidyut Nigam Limited",
            "UP New and Renewable Energy Development Agency",
            "Dakshinanchal Vidyut Vitran Nigam Ltd.",
            "Madhyanchal Vidyut Vitran Nigam Ltd",
            "Paschimanchal Vidyut Vitran Nigam Ltd.",
            "Purvanchal Vidyut Vitran Nigam Limited  Varanasi",
            "Kanpur Electricity Supply Company Limited",
        ],
    },
    {
        "key":      "Rajasthan",
        "name":     "Rajasthan Tenders",
        "base_url": "https://eproc.rajasthan.gov.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData_Rajasthan",
        "enabled":  False,
        "orgs": [
            "JVVNL - CMD",
            "Ajmer VVNL - MD",
            "Jodhpur VVNL - MD",
            "BARMER LIGNITE MINING COMPANY LIMITED",
        ],
    },
    {
        "key":      "TN",
        "name":     "Tamil Nadu Tenders",
        "base_url": "https://tntenders.gov.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData_TN",
        "enabled":  False,
        "orgs": [
            "TNEB Limited",
            "TNEB Limited - WB / MDB Tenders",
            "Energy Department",
        ],
    },
    {
        "key":      "Kerala",
        "name":     "Kerala Tenders",
        "base_url": "https://etenders.kerala.gov.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData_Kerala",
        "enabled":  False,
        "orgs": [
            "Kerala State Electricity Board Ltd",
            "Kerala State Electricity Board",
            "KSEB Ltd",
            "KSEBL",
            "Kerala State Electricity Board Ltd.",
            "ANERT",
            "Transformers and Electricals Kerala Ltd.",
            "United Electrical Industries Ltd",
        ],
    },
    {
        "key":      "Maharashtra",
        "name":     "Maharashtra Tenders",
        "base_url": "https://mahatenders.gov.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab": "TendersData_Maharashtra",
        "enabled":  False,
        "orgs": [
            "CE (Electrical) Hydro Electric Projects Mumbai",
            "Brihanmumbai Electric Supply and Transport Undertaking",
        ],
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
        "base_url": "https://eprocurentpc.nic.in/",
        "scraper":  "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",   # same NIC/GePNIC template as CPPP
        "sheet_tab": "TendersData_NTPC",
        "enabled":  False,   # flip to True once verified
        "orgs": [
            "NTPC Limited",
            "NTPC Green Energy Limited",
            "NTPC Renewable Energy Limited",
            "NTPC MINING LIMITED",
            "NTPC Vidyut Vyapar Nigam Limited",
            "Patratu Vidyut Utpadan Nigam Limited",
        ],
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
        "base_url":    "https://etenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_ETENDERS",
        "enabled":     True,
        "orgs": [
            "Damodar Valley Corporation",
            "North Eastern Electric Power Corporation Limited",
            "Nuclear Power Corporation Of India Limited",
            "Bharatiya Nabhikiya Vidyut Nigam Limited (BHAVINI)",
            "NTPC SAIL POWER COMPANY LIMITED",
            "Meja Urja Nigam Pvt Ltd",
            "Aravali Power Company Pvt. Ltd - IGSTPP",
            "ONGC Tripura Power Company",
            "Ratle Hydroelectric Power Corporation Limited",
            "Bokaro Power Supply Company (P) Limited",
            "Jhabua Power Ltd",
        ],
    },
    {
        "key":         "WB",
        "name":        "West Bengal Tenders",
        "base_url":    "https://wbtenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_WB",
        "enabled":     True,
        "orgs": [
            "WEST BENGAL STATE ELECTRICITY DISTRIBUTION CO. LTD",
            "WEST BENGAL STATE ELECTRICITY TRANSMISSION COMPANY LIMITED",
            "THE WEST BENGAL POWER DEVELOPMENT CORPORATION LTD.",
            "WEST BENGAL GREEN ENERGY DEV. CORP. LTD.",
            "WEST BENGAL RENEWABLE ENERGY DEVELOPMENT AGENCY",
        ],
    },
    {
        "key":         "Odisha",
        "name":        "Odisha Tenders",
        "base_url":    "https://tendersodisha.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_Odisha",
        "enabled":     True,
        "orgs": [
            "Orissa Power Transmission Corporation Ltd",
            "Odisha Hydro Power Corporation Ltd",
            "Odisha Power Generation Corporation Limited",
            "Odisha Coal and Power Limited",
        ],
    },
    {
        "key":         "Punjab",
        "name":        "Punjab Tenders",
        "base_url":    "https://eproc.punjab.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_Punjab",
        "enabled":     True,
        "orgs": [
            "Department of Power",
            "Department of Punjab Energy Development Agency",
        ],
    },
    {
        "key":         "Haryana",
        "name":        "Haryana Tenders",
        "base_url":    "https://etenders.hry.nic.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_Haryana",
        "enabled":     True,
        "orgs": [
            "Haryana Board Corporation",
        ],
    },
    {
        "key":         "HP",
        "name":        "Himachal Pradesh Tenders",
        "base_url":    "https://hptenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_HP",
        "enabled":     True,
        "orgs": [
            "HP Power Transmission Corporation limited",
            "Department of MPP and Power Govt of Himachal Pradesh",
            "Directorate of Energy",
            "Non Conventional Energy Sources",
        ],
    },
    {
        "key":         "UK",
        "name":        "Uttarakhand Tenders",
        "base_url":    "https://uktenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_UK",
        "enabled":     True,
        "orgs": [
            "MD - UPCL",
            "SE-UPCL Corporate (Contract and Procurement)",
            "MD- UJVN",
            "MD (Power Transmisison Corporation of Uttarakhand Limited)",
            "MD (Power Transmission Corporation of Uttarakhand Limited) - ADB",
            "Director (UREDA)",
        ],
    },
    {
        "key":         "JK",
        "name":        "Jammu & Kashmir Tenders",
        "base_url":    "https://jktenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_JK",
        "enabled":     True,
        "orgs": [
            "DC-PDD",
        ],
    },
    {
        "key":         "Jharkhand",
        "name":        "Jharkhand Tenders",
        "base_url":    "https://jharkhandtenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_Jharkhand",
        "enabled":     True,
        "orgs": [
            "Energy CEE",
            "JSEB",
        ],
    },
    {
        "key":         "Assam",
        "name":        "Assam Tenders",
        "base_url":    "https://assamtenders.gov.in/",
        "scraper":     "scrapers.nic_orgwise_scraper.NicOrgwiseScraper",
        "sheet_tab":   "TendersData_Assam",
        "enabled":     True,
        "orgs": [
            "Assam Power Distribution Company Ltd",
            "Assam Electricity Grid Corporation Ltd",
            "Assam Electricity Grid Corporation Ltd. - Externally Funded Projects",
            "Assam Power Generation Company Limited",
        ],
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
