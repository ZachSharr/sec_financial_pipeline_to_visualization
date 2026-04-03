# data_Transform.py — This is where most of the messy work happens.
# It reads the raw JSON files, pulls out the metrics I care about, deduplicates entries,
# filters down to 10-Q/10-K filings from 2016 onward, and appends everything to one CSV.

import json, re
import pandas as pd
from pathlib import Path
from typing import Generator
from pandas.errors import ParserError
from config import (RAW_DATA_FOLDER, METRICS_TO_EXTRACT, METRIC_TAG_ALIASES, ACCEPTED_FORMS,
                    MIN_REPORT_YEAR, PROCESSED_DATA_FOLDER, OUTPUT_CSV_FILENAME,
                    COMPANY_FACTS_SUFFIX, SIC_SUFFIX, DEFAULT_ENCODING)

# Normalize a tag name by stripping everything except lowercase letters and digits.
# This helps us match tags that differ only in casing or punctuation.
_normalize_tag = lambda tag: re.sub(r"[^a-z0-9]", "", tag.lower())

# Build a lookup table: normalized tag name -> our standard metric name.
# This way, no matter what name the SEC filing uses, we map it to our canonical name.
_CANONICAL_BY_NORMALIZED_TAG = {_normalize_tag(c): c for c in METRICS_TO_EXTRACT}
for _metric, _aliases in METRIC_TAG_ALIASES.items():
    if _metric in METRICS_TO_EXTRACT:
        for _alias in _aliases:
            _CANONICAL_BY_NORMALIZED_TAG[_normalize_tag(_alias)] = _metric


def _to_canonical_metric(metric_tag: str) -> str | None:
    """Look up a tag name and return our standard metric name, or None if we don't track it."""
    return _CANONICAL_BY_NORMALIZED_TAG.get(_normalize_tag(metric_tag))


def _load_sic(file_path: Path) -> tuple[str | None, str | None]:
    """Load the SIC code and description from the companion _sic_data.json file."""
    ticker = file_path.name.removesuffix(COMPANY_FACTS_SUFFIX)
    sic_path = file_path.parent / f"{ticker}{SIC_SUFFIX}"
    if not sic_path.exists():
        return None, None
    with open(sic_path, "r", encoding=DEFAULT_ENCODING) as f:
        d = json.load(f)
    sic = d.get("sic")
    desc = d.get("description") or d.get("sicDescription")
    # Clean up the values — they can be strings, ints, or None
    sic = (sic.strip() or None) if isinstance(sic, str) else (str(sic) if sic is not None else None)
    desc = (desc.strip() or None) if isinstance(desc, str) else (str(desc) if desc is not None else None)
    return sic, desc


def _cleanup_raw(folder: Path, ticker: str, file_path: Path) -> None:
    """Delete raw JSON files after they've been processed to save disk space."""
    for p in [file_path, folder / f"{ticker}{SIC_SUFFIX}"]:
        if p.exists():
            p.unlink()


def _read_existing_csv(output_path: Path) -> pd.DataFrame:
    """Read the existing CSV, handling malformed rows gracefully."""
    kw = {"dtype": {"ticker": "string", "sic": "string"}, "low_memory": False, "encoding": DEFAULT_ENCODING}
    try:
        return pd.read_csv(output_path, **kw)
    except ParserError:
        # If there are bad rows (e.g., from a previous crash), skip them instead of failing
        kw.pop("low_memory")
        return pd.read_csv(output_path, engine="python", on_bad_lines="skip", **kw)


def extract_financial_metrics(company_facts: dict) -> list[dict]:
    """Walk the SEC facts JSON and pull out every metric we track, deduplicated and sorted."""
    metrics = []
    facts = company_facts.get("facts", company_facts)
    if not isinstance(facts, dict):
        return metrics
    # SEC data is organized by taxonomy (e.g., "us-gaap"), then by tag name
    for taxonomy in facts.values():
        if not isinstance(taxonomy, dict):
            continue
        for name, data in taxonomy.items():
            # Check if this tag matches one of our target metrics (or an alias)
            canonical = _to_canonical_metric(name)
            if not canonical:
                continue
            # Each metric can have multiple units (USD, shares, etc.)
            for unit, entries in data.get("units", {}).items():
                for item in entries:
                    # Only keep 10-Q/10-K filings from 2016 onward
                    if item.get("form") in ACCEPTED_FORMS and (end := item.get("end")):
                        try:
                            if int(end[:4]) >= MIN_REPORT_YEAR:
                                metrics.append({"metric": canonical, "value": item.get("val"),
                                                "date": end, "unit": unit, "form": item.get("form")})
                        except ValueError:
                            pass
    # Remove duplicates — same metric, date, unit, and value
    seen = set()
    unique = []
    for m in metrics:
        key = (m["metric"], m["date"], m["unit"], str(m["value"]))
        if key not in seen:
            seen.add(key)
            unique.append(m)
    unique.sort(key=lambda x: (x["metric"], x["date"]))
    return unique


def load_all_company_facts() -> Generator[tuple[str, dict, str | None, str | None], None, None]:
    """Yield (ticker, facts_dict, sic_code, sic_description) for every raw JSON on disk."""
    folder = Path(__file__).parent
    data_folder = folder / RAW_DATA_FOLDER
    search = data_folder if data_folder.exists() else folder
    files = list(search.glob(f"*{COMPANY_FACTS_SUFFIX}"))
    if not files and search == data_folder:
        files = list(folder.glob(f"*{COMPANY_FACTS_SUFFIX}"))
    if not files:
        raise FileNotFoundError(f"No *{COMPANY_FACTS_SUFFIX} files found")
    for fp in files:
        ticker = fp.name.removesuffix(COMPANY_FACTS_SUFFIX)
        with open(fp, "r", encoding=DEFAULT_ENCODING) as f:
            data = json.load(f)
        yield ticker, data, *_load_sic(fp)


def pivot_quarterly_metrics(metrics: list[dict], ticker: str = "",
                            sic: str | None = None, sic_description: str | None = None) -> pd.DataFrame:
    """Reshape the list of metric dicts into a flat DataFrame ready for CSV output."""
    df = pd.DataFrame(metrics)
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["ticker"], df["sic"], df["sic_description"] = ticker, sic or "", sic_description or ""
    df = df[["ticker", "date", "metric", "value", "sic", "sic_description"]]
    return df.rename(columns={"value": "metric_value", "metric": "metric_name"})


def combine_one_to_csv(ticker: str, output_filename: str = OUTPUT_CSV_FILENAME) -> str:
    """Run the full transform for one ticker and append results to the CSV. Returns a status string."""
    folder = Path(__file__).parent
    data_folder = folder / RAW_DATA_FOLDER
    search = data_folder if data_folder.exists() else folder
    file_path = search / f"{ticker}{COMPANY_FACTS_SUFFIX}"
    if not file_path.exists():
        return "missing_raw"
    processed = folder / PROCESSED_DATA_FOLDER
    processed.mkdir(parents=True, exist_ok=True)
    output_path = processed / output_filename
    # Skip if this ticker is already in the CSV (avoids duplicate data)
    if output_path.exists():
        if ticker in _read_existing_csv(output_path)["ticker"].values:
            _cleanup_raw(search, ticker, file_path)
            return "already_exists"
    with open(file_path, "r", encoding=DEFAULT_ENCODING) as f:
        data = json.load(f)
    sic_code, sic_desc = _load_sic(file_path)
    try:
        metrics = extract_financial_metrics(data)
        if not metrics:
            result = "no_metrics"
        else:
            df = pivot_quarterly_metrics(metrics, ticker, sic_code, sic_desc)
            if df.empty:
                result = "no_metrics"
            else:
                # Append to CSV (write header only if the file is new)
                df.to_csv(output_path, mode="a" if output_path.exists() else "w",
                          header=not output_path.exists(), index=False)
                result = "appended"
    except Exception:
        result = "error"
    # Always clean up raw files after processing
    _cleanup_raw(search, ticker, file_path)
    return result