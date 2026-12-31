"""The range of the two sums for India in Section 4.1 (Appendix D.2): 4,000 draws of the utilisation, the PUE and the water values, one value for all sites
in each draw.

Usage, from the repository root: PYTHONPATH=dcfootprint/src python dcfootprint/experiments/paper_tests/range_of_the_sums.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                             # dcfootprint/
sys.path.insert(0, str(ROOT / "experiments"))

import pandas as pd

from dcfootprint.uncertainty.monte_carlo import monte_carlo

if __name__ == "__main__":
    print(monte_carlo(pd.read_parquet(ROOT / "results" / "paper" / "account_india.parquet"), n=4000))
