"""Reproducible econometric and figure pipeline for Paper #8 (xStocks)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    for script in [
        ROOT / "scripts" / "02_microstructure_analysis.py",
        ROOT / "scripts" / "05_deepen_journal_analysis.py",
        ROOT / "scripts" / "06_deepen_vecm_cme_holiday.py",
        ROOT / "scripts" / "03_make_figures.py",
    ]:
        subprocess.run([sys.executable, str(script)], check=True)


if __name__ == "__main__":
    main()
