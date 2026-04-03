# progress_Bar.py — Shows a compact one-line progress bar in the terminal.
# Format: Progress [x/2000] yy% | A:x N:x E:x
#   A = appended to CSV, N = no metrics found, E = errors

import time


class TaskProgressBar:
    def __init__(self, total: int) -> None:
        self.total = max(total, 0)
        self._last_len = 0        # Length of the last printed line (for padding)
        self._last_pct = -1       # Last percentage shown (to avoid duplicate redraws)
        self._last_draw = 0.0     # Timestamp of last redraw

    def update(self, completed: int, appended: int, no_metrics: int, errors: int) -> None:
        clamped = min(max(completed, 0), self.total)
        pct = int((clamped / self.total) * 100) if self.total else 0
        now = time.monotonic()
        # Skip redrawing if nothing visually changed and it's been less than 0.10s
        if completed < self.total and pct == self._last_pct and (now - self._last_draw) < 0.10:
            return
        line = f"Progress [{clamped}/{self.total}] {pct:3d}% | A:{appended} N:{no_metrics} E:{errors}"
        # Pad with spaces so a shorter line overwrites the old one completely
        pad = " " * max(0, self._last_len - len(line))
        self._last_len = len(line)
        # \r returns the cursor to the start of the line so we overwrite in place
        print(f"\r{line}{pad}", end="", flush=True)
        self._last_pct = pct
        self._last_draw = now

    def finish(self) -> None:
        # Print a newline so the next output starts on a fresh line
        print()
