"""
Run the whole pipeline end to end.

    python run_all.py            # every step, skipping the download if present
    python run_all.py --from 3   # start at step 3 (analysis onward)

Steps 0-2 are slow (a ~46 MB download, then parsing a large workbook); steps 3-7
take a few seconds and are the ones worth re-running while iterating.
"""

from pathlib import Path
import argparse
import subprocess
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parent
SRC = PROJECT_ROOT / "src"

STEPS = [
    (0, "00_download_data.py", "Download the dataset from UCI"),
    (1, "01_clean_data.py", "Clean the raw transactions"),
    (2, "02_build_database.py", "Load into SQLite"),
    (3, "03_q1_customer_value.py", "Business question 1 - customer value"),
    (4, "04_q2_returns_leakage.py", "Business question 2 - returns leakage"),
    (5, "05_make_figures.py", "Render the static figures"),
    (6, "06_build_dashboard.py", "Build the dashboard"),
    (7, "07_export_excel.py", "Export the Excel workbook"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="start", type=int, default=0,
                        help="first step to run (0-7)")
    parser.add_argument("--to", dest="end", type=int, default=7,
                        help="last step to run (0-7)")
    args = parser.parse_args()

    started = time.time()
    for number, script, description in STEPS:
        if not (args.start <= number <= args.end):
            continue
        print(f"\n{'=' * 72}\nSTEP {number}  {description}\n{'=' * 72}")
        result = subprocess.run([sys.executable, str(SRC / script)])
        if result.returncode != 0:
            print(f"\nStep {number} ({script}) failed with exit code "
                  f"{result.returncode}. Stopping.", file=sys.stderr)
            return result.returncode

    print(f"\n{'=' * 72}")
    print(f"Pipeline finished in {time.time() - started:.0f}s")
    print("  Dashboard   docs/index.html")
    print("  Figures     outputs/figures/")
    print("  Tables      outputs/tables/")
    print("  Workbook    outputs/ecommerce_analysis.xlsx")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
