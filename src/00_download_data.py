"""
Step 0 - Download the source dataset.

Dataset: Online Retail II (UCI Machine Learning Repository, ID 502)
    https://archive.ics.uci.edu/dataset/502/online+retail+ii

Real transaction records from a UK-based online gift retailer covering
01/12/2009 - 09/12/2011. The raw file is ~45 MB and is deliberately NOT
committed to this repository (see .gitignore); run this script once to
fetch it into data/raw/.

Usage:
    python src/00_download_data.py
"""

from pathlib import Path
import sys
import urllib.request
import zipfile

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
ZIP_PATH = RAW_DIR / "online_retail_II.zip"
XLSX_PATH = RAW_DIR / "online_retail_II.xlsx"


def download() -> None:
    """Fetch the zipped dataset from UCI if we do not already have it."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if XLSX_PATH.exists():
        size_mb = XLSX_PATH.stat().st_size / 1_000_000
        print(f"Already present: {XLSX_PATH.name} ({size_mb:.1f} MB) - skipping download.")
        return

    print(f"Downloading from {URL}")
    print("The UCI server is slow; this usually takes a few minutes.")
    try:
        urllib.request.urlretrieve(URL, ZIP_PATH)
    except Exception as exc:  # noqa: BLE001 - surface any network failure plainly
        print(f"Download failed: {exc}", file=sys.stderr)
        print(
            "If UCI is unreachable, download the file manually from\n"
            "  https://archive.ics.uci.edu/dataset/502/online+retail+ii\n"
            f"and place online_retail_II.xlsx in {RAW_DIR}",
            file=sys.stderr,
        )
        raise SystemExit(1)

    print(f"Extracting {ZIP_PATH.name}")
    with zipfile.ZipFile(ZIP_PATH) as archive:
        archive.extractall(RAW_DIR)
    ZIP_PATH.unlink()

    size_mb = XLSX_PATH.stat().st_size / 1_000_000
    print(f"Ready: {XLSX_PATH} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    download()
