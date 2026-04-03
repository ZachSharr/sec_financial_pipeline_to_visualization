# main.py — Top-level entry point. Prompts you to pick which phase to run.
# You can also skip this and run main.py directly inside either phase folder.

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent

PHASES = {
    "1": ("Data Ingestion and Transform", "Phase 1: Data Ingestion and Transform"),
    "2": ("SQL and Visualization", "Phase 2: Load CSV into PostgreSQL"),
}


def run_phase(folder_name: str, description: str) -> None:
    """Run a phase by calling its main.py as a subprocess."""
    phase_dir = ROOT / folder_name
    print(f"\n{'=' * 60}")
    print(f"  {description}")
    print(f"{'=' * 60}\n")
    result = subprocess.run([sys.executable, "main.py"], cwd=str(phase_dir))
    if result.returncode != 0:
        print(f"\n[ERROR] {folder_name} failed with exit code {result.returncode}")
        sys.exit(result.returncode)


if __name__ == "__main__":
    print("Which phase would you like to run?")
    print("  1 — Data Ingestion and Transform (download SEC data → CSV)")
    print("  2 — SQL and Visualization (CSV → SQLite database)")
    print("  3 — Both (run Phase 1 then Phase 2)")
    choice = input("Enter 1, 2, or 3: ").strip()

    if choice == "1":
        run_phase(*PHASES["1"])
    elif choice == "2":
        run_phase(*PHASES["2"])
    elif choice == "3":
        run_phase(*PHASES["1"])
        run_phase(*PHASES["2"])
    else:
        print("Invalid choice. Please enter 1, 2, or 3.")
        sys.exit(1)

    print(f"\n{'=' * 60}")
    print("  Done!")
    print(f"{'=' * 60}")
