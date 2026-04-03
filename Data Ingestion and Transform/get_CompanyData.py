# get_CompanyData.py — Fetches raw data from the SEC for one company at a time.
# Two calls per company: one for the actual financials, one for the SIC industry code.
# Both get saved to raw_data/ as JSON so the transform step can pick them up later.

import json, threading, time
from collections import deque
from pathlib import Path
import requests
from config import (HEADERS, RAW_DATA_FOLDER, MAX_REQUESTS_PER_SECOND, REQUEST_TIMEOUT_SECONDS,
                    REQUEST_RETRIES, SEC_COMPANY_FACTS_URL_TEMPLATE, SEC_SUBMISSIONS_URL_TEMPLATE,
                    COMPANY_FACTS_SUFFIX, SIC_SUFFIX, DEFAULT_ENCODING)

# Rate limiting — we use a sliding window to track when we made recent requests.
# This prevents us from exceeding the SEC's rate limit (10 req/sec).
_rate_lock = threading.Lock()  # Protects _request_times from concurrent access
_request_times = deque()       # Timestamps of recent requests
_RAW_FOLDER = Path(__file__).parent / RAW_DATA_FOLDER


def _throttled_get(url: str, timeout: int = REQUEST_TIMEOUT_SECONDS, retries: int = REQUEST_RETRIES):
    """Make an HTTP GET with rate limiting and automatic retries."""
    for attempt in range(retries):
        # Check how many requests we've made in the last second
        with _rate_lock:
            now = time.monotonic()
            # Remove timestamps older than 1 second
            while _request_times and (now - _request_times[0]) >= 1.0:
                _request_times.popleft()
            # If we've hit the limit, calculate how long to wait
            wait_time = (1.0 - (now - _request_times[0])) if len(_request_times) >= MAX_REQUESTS_PER_SECOND else 0.0
        if wait_time > 0:
            time.sleep(wait_time)
        # Record this request's timestamp
        with _rate_lock:
            _request_times.append(time.monotonic())
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        if response.status_code != 429:  # 429 = Too Many Requests
            return response
        # If rate-limited, wait longer on each retry
        time.sleep(1.0 * (attempt + 1))
    return response


def fetch_company_and_sic_data(cik: str, ticker: str):
    """Download company facts and SIC data from SEC, then save as JSON files."""
    padded_cik = str(cik).zfill(10)  # SEC expects a 10-digit CIK
    # Fetch the financial facts (revenue, net income, etc.)
    facts = _throttled_get(SEC_COMPANY_FACTS_URL_TEMPLATE.format(cik=padded_cik))
    facts.raise_for_status()
    company_facts = facts.json().get("facts", {})
    # Fetch the SIC code (industry classification)
    sic = _throttled_get(SEC_SUBMISSIONS_URL_TEMPLATE.format(cik=padded_cik))
    sic.raise_for_status()
    d = sic.json()
    sic_info = {"cik": d.get("cik"), "sic": d.get("sic"), "sicDescription": d.get("sicDescription")}
    # Save both files to raw_data/ for later transformation
    _RAW_FOLDER.mkdir(parents=True, exist_ok=True)
    (_RAW_FOLDER / f"{ticker}{COMPANY_FACTS_SUFFIX}").write_text(json.dumps(company_facts, indent=2), encoding=DEFAULT_ENCODING)
    (_RAW_FOLDER / f"{ticker}{SIC_SUFFIX}").write_text(json.dumps(sic_info, indent=2), encoding=DEFAULT_ENCODING)