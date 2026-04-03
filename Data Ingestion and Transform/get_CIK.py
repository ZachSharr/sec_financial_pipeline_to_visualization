# get_CIK.py — Downloads the SEC's master list of tickers and their CIK numbers.
# CIK (Central Index Key) is the unique ID the SEC uses for each company.
# This mapping lets us look up any company's SEC data by its stock ticker.

import json
from pathlib import Path
import requests
from config import HEADERS, REQUEST_TIMEOUT_SECONDS, SEC_TICKERS_URL, TICKER_MAP_FILENAME, DEFAULT_ENCODING


def build_ticker_map(path: Path | str | None = None, save: bool = True) -> dict[str, str]:
    """Download the SEC ticker list and return a {ticker: cik} dictionary."""
    response = requests.get(SEC_TICKERS_URL, headers=HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()  # Raise an error if the request failed
    # Build a dictionary mapping each ticker (uppercase) to its CIK string
    mapping = {item["ticker"].upper(): item["cik_str"] for item in response.json().values()}
    if save:
        if path is None:
            path = Path(__file__).with_name(TICKER_MAP_FILENAME)
        # Save to disk so we don't have to download it again next time
        Path(path).write_text(json.dumps(mapping, indent=2), encoding=DEFAULT_ENCODING)
    return mapping