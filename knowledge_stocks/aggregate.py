"""Step 'aggregate': matrices, vectors and trade tables -> common sector classification of all the databases.

Uses mapping/<BASE>/common_to_final.xlsx (sheet Sector: 'Sector' -> 'aggregation'). Each result is written next to the
original file with the suffix _agg (e.g. rd_dir_CI_EXIOBASE_2015_agg.csv); nothing is overwritten. Sectors missing from
the mapping are reported and kept unchanged. All years found in the output folders are processed.
"""
from __future__ import annotations

import glob
import os

import pandas as pd

from .config import METRICS_BY_BASE
from .mapping import load_final_mapping

MATRIX_PREFIXES = sorted({m for ms in METRICS_BY_BASE.values() for m in ms}, key=len, reverse=True)
LONG_SECTOR_FILES = ["production_{base}.csv", "exports_{base}.csv", "imports_intermediate_{base}.csv"]
NO_SECTOR_FILES = ["imports_final_demand_{base}.csv"]


def warn_unmapped(items, mapping, source):
    missing = sorted(set(items) - set(mapping))
    if missing:
        print(f"  [warning] {os.path.basename(str(source))}: sectors missing from common_to_final (kept as-is) -> {missing}")
    return missing


def apply_mapping(values, mapping):
    return [mapping.get(v, v) for v in values]


def aggregate_matrix(df: pd.DataFrame, mapping: dict, source="") -> pd.DataFrame:
    """mario layout: (Region, Level, Item) on both axes."""
    warn_unmapped(df.index.get_level_values("Item").unique(), mapping, source)
    for axis in ("index", "columns"):
        frame = getattr(df, axis).to_frame(index=False)
        frame["Item"] = apply_mapping(frame["Item"], mapping)
        setattr(df, axis, pd.MultiIndex.from_frame(frame))
    df = df.groupby(level=["Region", "Level", "Item"]).sum()
    df = df.T.groupby(level=["Region", "Level", "Item"]).sum().T
    return df.sort_index().sort_index(axis=1)


def aggregate_matrix_file(path, mapping):
    df = pd.read_csv(path, sep=";", header=[0, 1, 2], index_col=[0, 1, 2])
    df.index.names = df.columns.names = ["Region", "Level", "Item"]
    return aggregate_matrix(df, mapping, path)


def aggregate_citation_matrix_file(path, mapping):
    """rows (Year, Region, Sector), columns (Region, Sector)."""
    df = pd.read_csv(path, sep=";", header=[0, 1], index_col=[0, 1, 2])
    df.index.names, df.columns.names = ["Year", "Region", "Sector"], ["Region", "Sector"]
    warn_unmapped(df.index.get_level_values("Sector").unique(), mapping, path)
    for axis in ("index", "columns"):
        frame = getattr(df, axis).to_frame(index=False)
        frame["Sector"] = apply_mapping(frame["Sector"], mapping)
        setattr(df, axis, pd.MultiIndex.from_frame(frame))
    df = df.groupby(level=["Year", "Region", "Sector"]).sum()
    df = df.T.groupby(level=["Region", "Sector"]).sum().T
    return df.sort_index().sort_index(axis=1)


def aggregate_fdi_matrix_file(path, mapping):
    """rd_dir_fdips: rows (Region, Sector) of the host, columns = investing country (only the rows are aggregated)."""
    df = pd.read_csv(path, sep=";", index_col=[0, 1])
    df.index.names = ["Region", "Sector"]
    warn_unmapped(df.index.get_level_values("Sector").unique(), mapping, path)
    frame = df.index.to_frame(index=False)
    frame["Sector"] = apply_mapping(frame["Sector"], mapping)
    df.index = pd.MultiIndex.from_frame(frame)
    return df.groupby(level=["Region", "Sector"]).sum().sort_index().sort_index(axis=1)


def aggregate_fdi_inward_matrix_file(path, mapping):
    """rd_dir_fdips_inwards: (Region, Sector) on both axes."""
    m = pd.read_csv(path, sep=";", header=[0, 1], index_col=[0, 1])
    if list(m.index.names) != ["Region", "Sector"] or list(m.columns.names) != ["Region", "Sector"]:
        raise ValueError(f"Expected (Region, Sector) on both axes of the inward FDI matrix: {path}")
    warn_unmapped(m.index.get_level_values("Sector").unique().union(m.columns.get_level_values("Sector").unique()),
                  mapping, path)
    m = m.rename(index=mapping, columns=mapping, level="Sector")
    m = m.groupby(level=["Region", "Sector"]).sum()
    return m.T.groupby(level=["Region", "Sector"]).sum().T


AGGREGATORS = {"rd_dir_cit": aggregate_citation_matrix_file, "rd_dir_fdips": aggregate_fdi_matrix_file,
               "rd_dir_fdips_inwards": aggregate_fdi_inward_matrix_file}


def aggregate_vector_file(path, mapping):
    """vector_...: keys (Region, Level, Item), (Region, Sector), or Region only (outward FDI: copied as it is)."""
    df = pd.read_csv(path, sep=";", dtype={"Region": str, "Level": str, "Item": str, "Sector": str})
    keys, value = list(df.columns[:-1]), df.columns[-1]
    sector = next((k for k in ("Item", "Sector") if k in keys), None)
    if sector is None:
        return df
    warn_unmapped(df[sector].unique(), mapping, path)
    df[sector] = apply_mapping(df[sector], mapping)
    return df.groupby(keys, as_index=False)[value].sum().sort_values(keys)


def aggregate_long_file(path, mapping):
    df = pd.read_csv(path, sep=";", dtype={"Region": str, "Sector": str})
    warn_unmapped(df["Sector"].unique(), mapping, path)
    df["Sector"] = apply_mapping(df["Sector"], mapping)
    years = [c for c in df.columns if c not in ("Region", "Sector")]
    return df.groupby(["Region", "Sector"], as_index=False)[years].sum()


def out_path(path) -> str:
    root, ext = os.path.splitext(str(path))
    return root + "_agg" + ext


def is_aggregated(path) -> bool:
    return "_agg" in os.path.basename(str(path))


def _prefix_of(filename: str, base: str):
    """Metric of a file name {metric}_{base}_{year}.csv (longest prefix first: rd_dir_fdips_inwards before rd_dir_fdips)."""
    return next((p for p in MATRIX_PREFIXES if filename.startswith(f"{p}_{base}_")), None)


def run_aggregate(cfg) -> int:
    """Aggregates every raw file of cfg.base found in the output folders of the run. Returns the number of files written."""
    base = cfg.base
    mapping = load_final_mapping(cfg.paths["mapping"], base)
    done = 0
    for label in cfg.tech_labels:
        base_dir = cfg.matrices_dir(label)
        if not base_dir.is_dir():
            print(f"[{base}] folder missing, skipped: {base_dir}")
            continue
        for year_dir in sorted(glob.glob(str(base_dir / f"output_loop_{base}_*"))):
            for f in sorted(glob.glob(os.path.join(year_dir, "*.csv"))):
                name = os.path.basename(f)
                if is_aggregated(f):
                    continue
                if name.startswith("vector_"):
                    if _prefix_of(name[len("vector_"):], base):
                        aggregate_vector_file(f, mapping).to_csv(out_path(f), sep=";", index=False)
                        done += 1
                    continue
                prefix = _prefix_of(name, base)
                if prefix:
                    AGGREGATORS.get(prefix, aggregate_matrix_file)(f, mapping).to_csv(out_path(f), sep=";")
                    done += 1
        trade_dir = cfg.trade_dir(label)
        if trade_dir.is_dir():
            for pattern in LONG_SECTOR_FILES:
                f = trade_dir / pattern.format(base=base)
                if f.exists():
                    aggregate_long_file(f, mapping).to_csv(out_path(f), sep=";", index=False)
                    done += 1
            for pattern in NO_SECTOR_FILES:
                f = trade_dir / pattern.format(base=base)
                if f.exists():
                    pd.read_csv(f, sep=";").to_csv(out_path(f), sep=";", index=False)
                    done += 1
    print(f"aggregate: {done} _agg files written for {base}")
    return done
