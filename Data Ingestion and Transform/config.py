# config.py — All settings for the pipeline live here so they're easy to change in one place.

# SEC requires a User-Agent string with your name/email so they know who's calling their API.
USER_AGENT = "Your Name <YourEmail@email.com>"
HEADERS = {"User-Agent": USER_AGENT}
REQUEST_TIMEOUT_SECONDS = 30
REQUEST_RETRIES = 3

# SEC API endpoints — we use these to download company financial data.
SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_COMPANY_FACTS_URL_TEMPLATE = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
SEC_SUBMISSIONS_URL_TEMPLATE = "https://data.sec.gov/submissions/CIK{cik}.json"

# The financial metrics we want to pull from SEC filings.
METRICS_TO_EXTRACT = ["Revenues", "NetIncomeLoss", "Assets", "Liabilities", "StockholdersEquity"]

# Companies report the same metric under different tag names, so we map aliases to our standard names.
METRIC_TAG_ALIASES = {
	"Revenues": [
		"RevenueFromContractWithCustomerExcludingAssessedTax",
		"RevenueFromContractWithCustomerIncludingAssessedTax",
		"SalesRevenueNet", "SalesRevenueGoodsNet", "SalesRevenueServicesNet",
		"SalesRevenueGoodsGross", "RegulatedAndUnregulatedOperatingRevenue",
		"OperatingRevenue", "SalesRevenueServicesGross",
	],
	"NetIncomeLoss": [
		"ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic",
		"NetIncomeLossAvailableToCommonStockholdersDiluted",
		"NetIncomeLossAttributableToParent", "IncomeLossFromContinuingOperations",
	],
	"Assets": ["AssetsNet"],
	"Liabilities": ["LiabilitiesNet"],
	"StockholdersEquity": [
		"StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
		"CommonStockholdersEquity",
		"PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
		"MembersEquity",
	],
}

# We only care about quarterly (10-Q) and annual (10-K) filings, from 2016 onward.
ACCEPTED_FORMS = ("10-Q", "10-K")
MIN_REPORT_YEAR = 2016

# File/folder naming conventions used throughout the project.
DEFAULT_ENCODING = "utf-8"
RAW_DATA_FOLDER = "raw_data"
PROCESSED_DATA_FOLDER = "processed_data"
TICKER_MAP_FILENAME = "ticker_to_cik.json"
SIC_SUFFIX = "_sic_data.json"
COMPANY_FACTS_SUFFIX = "_company_facts.json"
OUTPUT_CSV_FILENAME = "combined_financial_metrics.csv"

# Pipeline settings — how many companies to process and how fast.
TICKER_PROCESS_LIMIT = 2000
ENABLE_PARALLEL_FETCH = True
MAX_WORKERS = 8
# SEC rate limit is 10 requests/sec — we stay safely under at 8.
MAX_REQUESTS_PER_SECOND = 8

