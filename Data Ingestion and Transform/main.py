# main.py — Entry point for Phase 1. Loads the ticker map, spins up worker threads,
# runs each company through fetch + transform, and prints a summary when done.

import json
from pathlib import Path
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from get_CIK import build_ticker_map
from get_CompanyData import fetch_company_and_sic_data
from data_Transform import combine_one_to_csv
from print_Logs import configure_error_logging, log_exception, log_error
from progress_Bar import TaskProgressBar
from config import ENABLE_PARALLEL_FETCH, MAX_WORKERS, TICKER_MAP_FILENAME, TICKER_PROCESS_LIMIT, DEFAULT_ENCODING

# These statuses mean something went wrong, so we don't count them toward our target.
ERROR_STATUSES = {"error", "fetch_error"}


def process_ticker(ticker: str, cik: str) -> str:
    """Fetch SEC data for one company, transform it, and return a status string."""
    try:
        fetch_company_and_sic_data(cik, ticker)  # Download raw JSON from SEC
        return combine_one_to_csv(ticker)         # Transform and append to CSV
    except Exception:
        log_exception(f"Ticker processing failed for ticker={ticker} cik={cik}")
        return "fetch_error"


def _load_ticker_map(path: Path) -> dict[str, str]:
    """Load the ticker-to-CIK mapping from disk, or download it if it doesn't exist yet."""
    if not path.exists():
        build_ticker_map(path=path)
    with open(path, "r", encoding=DEFAULT_ENCODING) as f:
        return json.load(f)


def _build_tasks(ticker_map: dict[str, str]) -> list[tuple[str, str]]:
    """Turn the ticker map into a list of (ticker, cik) pairs for processing."""
    return [(t, c) for t in ticker_map if (c := ticker_map.get(t.upper()))]


def _run_tasks(tasks: list[tuple[str, str]]) -> dict[str, int]:
    """Process every ticker, track how each one went, and return the final counts."""
    target = TICKER_PROCESS_LIMIT
    counts = {"appended": 0, "already_exists": 0, "missing_raw": 0, "no_metrics": 0,
              "error": 0, "fetch_error": 0, "attempted": 0, "counted": 0, "target": target}
    progress = TaskProgressBar(total=target)

    def _draw():
        """Redraw the progress bar with the latest counts."""
        progress.update(counts["counted"], counts["appended"],
                        counts["no_metrics"], counts["error"] + counts["fetch_error"])

    def _record(status: str):
        """Tally a result — errors still get counted, but don't move us toward the target."""
        counts[status if status in counts else "error"] += 1
        if status not in counts:
            status = "error"
        # Only successful results count toward our target of 2000
        if status not in ERROR_STATUSES:
            counts["counted"] += 1
        _draw()

    # --- Parallel mode: use a thread pool for speed ---
    if ENABLE_PARALLEL_FETCH:
        task_iter = iter(tasks)
        # Buffer size controls how many tasks we submit ahead of time
        buffer_size = MAX_WORKERS * 4

        def _submit_next(executor, pending):
            """Submit the next task from our iterator into the thread pool."""
            try:
                ticker, cik = next(task_iter)
            except StopIteration:
                return False
            counts["attempted"] += 1
            pending.add(executor.submit(process_ticker, ticker, cik))
            return True

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            pending = set()
            # Fill up the initial buffer with tasks
            while len(pending) < buffer_size and _submit_next(executor, pending):
                pass
            # Process results as they finish, and keep submitting new tasks
            while pending and counts["counted"] < target:
                done, _ = wait(pending, return_when=FIRST_COMPLETED)
                for future in done:
                    pending.remove(future)
                    try:
                        _record(future.result())
                    except Exception:
                        log_exception("Unexpected worker failure")
                        counts["error"] += 1
                        _draw()
                # Refill the buffer to keep workers busy
                while counts["counted"] < target and len(pending) < buffer_size and _submit_next(executor, pending):
                    pass
            # Cancel any leftover tasks if we hit the target
            for future in pending:
                future.cancel()
        progress.finish()
        return counts

    # --- Sequential mode (fallback if parallel is disabled) ---
    for ticker, cik in tasks:
        if counts["counted"] >= target:
            break
        counts["attempted"] += 1
        _record(process_ticker(ticker, cik))
    if counts["counted"] < target:
        log_error(f"Target not reached: counted={counts['counted']} target={target} attempted={counts['attempted']}")
    progress.finish()
    return counts


if __name__ == "__main__":
    # Set up error logging first so any failures get recorded to a file
    configure_error_logging(Path(__file__).parent)

    # Step 1: Load (or download) the ticker-to-CIK map
    ticker_map_path = Path(__file__).parent / TICKER_MAP_FILENAME
    ticker_map = _load_ticker_map(ticker_map_path)

    # Step 2: Build a list of tasks and run them
    tasks = _build_tasks(ticker_map)
    counts = _run_tasks(tasks)

    # Step 3: Print a final summary of what happened
    print(f"Done | requested={counts['target']} counted={counts['counted']} "
          f"attempted={counts['attempted']} appended={counts['appended']} "
          f"existing={counts['already_exists']} no_metrics={counts['no_metrics']} "
          f"errors={counts['error'] + counts['fetch_error']}")