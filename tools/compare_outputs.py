"""Compares the CSV files of two output folders (e.g. ENTICE_estimation/output/matrices/SRDQ_c_s/EXIOBASE and
KnowStocks_calc/output/matrices/SRDQ_c_s/EXIOBASE), or two files. Used to check that a new version of the code gives the
same results as a validated one (non-regression).

Usage
  python tools/compare_outputs.py <reference folder or file> <new folder or file> [--rtol 1e-9] [--atol 1e-6]

For every file of the reference found in the new folder (same relative path), it reports the largest absolute and
relative differences on the common rows / columns, and the rows / columns present on one side only. Exit code 1 if a
difference exceeds the tolerance.
Expected difference: rd_dir_CAPITAL, if the new run uses capital_direct = flows (set capital_direct: coefficients to
reproduce the former version), and the CAPITAL metrics if capital_exio_version differs from the version used before.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def read_any(path: Path) -> pd.DataFrame:
    """Reads a CSV written by the project whatever its layout (number of header rows / index columns guessed)."""
    with open(path, encoding="utf-8") as fh:
        head = [next(fh, "") for _ in range(4)]
    first = head[0].rstrip("\n").split(";")
    n_idx = sum(1 for v in first if v == "") or None
    for n_header in (3, 2, 1):
        try:
            if n_idx:
                df = pd.read_csv(path, sep=";", header=list(range(n_header)), index_col=list(range(n_idx)))
            else:
                df = pd.read_csv(path, sep=";")
                ids = [c for c in df.columns if df[c].dtype == object]
                df = df.set_index(ids) if ids else df
            num = df.apply(pd.to_numeric, errors="coerce")
            if num.notna().values.any():
                return num
        except Exception:
            continue
    raise ValueError(f"cannot read {path}")


def compare(ref: Path, new: Path, rtol: float, atol: float):
    a, b = read_any(ref), read_any(new)
    rows, cols = a.index.intersection(b.index), a.columns.intersection(b.columns)
    x, y = a.loc[rows, cols].to_numpy(float), b.loc[rows, cols].to_numpy(float)
    diff = np.abs(x - y)
    finite = np.isfinite(diff)
    max_abs = float(np.nanmax(diff)) if finite.any() else 0.0
    rel = diff / np.maximum(np.abs(x), atol)
    max_rel = float(np.nanmax(rel)) if finite.any() else 0.0
    nan_mismatch = int((np.isnan(x) != np.isnan(y)).sum())
    only = (len(a.index.difference(b.index)), len(b.index.difference(a.index)),
            len(a.columns.difference(b.columns)), len(b.columns.difference(a.columns)))
    ok = (not np.any(diff[finite] > atol + rtol * np.abs(x[finite]))) and nan_mismatch == 0 and not any(only)
    return ok, max_abs, max_rel, nan_mismatch, only


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reference")
    p.add_argument("new")
    p.add_argument("--rtol", type=float, default=1e-9)
    p.add_argument("--atol", type=float, default=1e-6)
    a = p.parse_args(argv)
    ref, new = Path(a.reference), Path(a.new)
    pairs = [(ref, new)] if ref.is_file() else [(f, new / f.relative_to(ref)) for f in sorted(ref.rglob("*.csv"))]

    n_bad = n_missing = 0
    for r, n in pairs:
        name = r.name if ref.is_file() else str(r.relative_to(ref))
        if not n.exists():
            n_missing += 1
            print(f"MISSING  {name}")
            continue
        try:
            ok, mabs, mrel, nanm, only = compare(r, n, a.rtol, a.atol)
        except Exception as exc:
            n_bad += 1
            print(f"ERROR    {name}: {exc}")
            continue
        n_bad += not ok
        extra = "" if not any(only) else f" | rows only ref/new {only[0]}/{only[1]}, columns only ref/new {only[2]}/{only[3]}"
        extra += f" | NaN mismatches {nanm}" if nanm else ""
        print(f"{'OK      ' if ok else 'DIFF    '} {name}: max abs {mabs:.3g}, max rel {mrel:.3g}{extra}")
    print(f"\n{len(pairs)} files compared, {n_bad} with differences, {n_missing} missing in the new folder")
    return 1 if n_bad or n_missing else 0


if __name__ == "__main__":
    sys.exit(main())
