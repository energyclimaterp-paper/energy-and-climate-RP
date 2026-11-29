"""L7 — ranking with deterministic ties, shared by the Q1 siting ranking and the Q2 scorecard.

Facilities or cells with identical inputs (same zone, facility type and basin) have identical scores in
exact arithmetic, but a different summation order can separate them by ~1e-16, and an unstable sort puts
exact ties in an order set by the sort algorithm (numpy/pandas version, CPU instruction set). Either way a
rank or percentile would change from one machine to another. Here:
  snap_ties      values equal up to floating-point noise (|a - b| <= atol + rtol * max(|a|, |b|), in sorted
                 order) are made exactly equal;
  average_ranks  entries tied after snapping share the mean of their positions;
  pct_rank       the same, as a 0-100 percentile;
and the final order of a ranking uses a stable sort with explicit tie-break keys (decisions/siting._order).
The tolerances sit far below any difference the inputs can resolve and far above summation noise.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RTOL, ATOL = 1e-9, 1e-12


def snap_ties(x, rtol: float = RTOL, atol: float = ATOL) -> np.ndarray:
    """`x` (1-D, or 2-D handled column by column) with every run of values that are equal up to noise set to
    the run's first (smallest) value. NaN and inf are left as they are and never tie."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return x.copy()
    x2 = x.reshape(len(x), -1)
    order = np.argsort(x2, axis=0, kind="stable")
    s = np.take_along_axis(x2, order, axis=0)
    with np.errstate(invalid="ignore"):
        gap = np.abs(np.diff(s, axis=0))
        tol = atol + rtol * np.maximum(np.abs(s[1:]), np.abs(s[:-1]))
        tied = np.isfinite(s[1:]) & np.isfinite(s[:-1]) & (gap <= tol)
    tied = np.vstack([np.zeros((1, s.shape[1]), dtype=bool), tied])
    start = np.maximum.accumulate(np.where(tied, 0, np.arange(len(s))[:, None]), axis=0)   # row of each run's start
    out = np.empty_like(x2)
    np.put_along_axis(out, order, np.take_along_axis(s, start, axis=0), axis=0)
    return out.reshape(x.shape)


def average_ranks(S) -> np.ndarray:
    """Rank within each column of S (1 = lowest value); entries tied after snap_ties share the mean of their
    positions, so identical cells get identical rank statistics on every platform."""
    from scipy.stats import rankdata
    return rankdata(snap_ties(S), method="average", axis=0)


def pct_rank(v: pd.Series) -> pd.Series:
    """Percentile rank 0-100 (rounded to an integer) within `v`; ties after snap_ties are averaged, NaN stays NaN."""
    snapped = pd.Series(snap_ties(v.to_numpy(dtype=float)), index=v.index)
    return (snapped.rank(pct=True) * 100).round(0)
