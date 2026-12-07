"""Writing and reading the knowledge matrices.

Convention for every metric: rows = origin of the knowledge, columns = destination, so that the vector (total received by
each destination) is the sum over the rows. Files use ";" as separator.
"""
from __future__ import annotations

import os
import time
import urllib.request
from pathlib import Path

import pandas as pd

PHYSICAL = ("EXIOBASE", "FIGARO", "OECD_ICIO", "GTAP", "CAPITAL")


def save_metrics(metrics: dict, folder: Path, base: str, year: int, output_type=("matrix", "vector")):
    """{metric}_{base}_{year}.csv (matrix) and / or vector_{metric}_{base}_{year}.csv in `folder`."""
    os.makedirs(folder, exist_ok=True)
    for name, mat in metrics.items():
        if isinstance(mat, pd.Series):   # already a vector (intensity_vector)
            mat.sort_index().to_frame(name).to_csv(Path(folder) / f"vector_{name}_{base}_{year}.csv", sep=";")
            continue
        mat = mat.sort_index().sort_index(axis=1)
        if "matrix" in output_type:
            mat.to_csv(Path(folder) / f"{name}_{base}_{year}.csv", sep=";")
        if "vector" in output_type:
            mat.sum(axis=0).to_frame(name).to_csv(Path(folder) / f"vector_{name}_{base}_{year}.csv", sep=";")


def read_matrix(path, base: str, metric: str) -> pd.DataFrame:
    """Reads a matrix written by save_metrics (raw or _agg) with its own layout."""
    if metric == "rd_dir_fdips":           # rows (Region, Sector) of the host, columns = investing country
        return pd.read_csv(path, sep=";", index_col=[0, 1])
    if metric == "rd_dir_fdips_inwards":   # (Region, Sector) on both axes
        m = pd.read_csv(path, sep=";", header=[0, 1], index_col=[0, 1])
        if list(m.index.names) != ["Region", "Sector"] or list(m.columns.names) != ["Region", "Sector"]:
            raise ValueError(f"Expected (Region, Sector) on both axes of the inward FDI matrix: {path}")
        return m
    if metric == "rd_dir_cit":             # rows (Year, Region, Sector), columns (Region, Sector)
        m = pd.read_csv(path, sep=";", header=[0, 1], index_col=[0, 1, 2])
        m.index.names, m.columns.names = ["Year", "Region", "Sector"], ["Region", "Sector"]
        return m
    m = pd.read_csv(path, sep=";", header=[0, 1, 2], index_col=[0, 1, 2])   # mario layout (Region, Level, Item)
    m.index.names = m.columns.names = ["Region", "Level", "Item"]
    return m


def to_region_sector(m: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Drops the mario 'Level' or the citation 'Year' level: (Region, Sector) on both axes."""
    if metric == "rd_dir_fdips":
        raise ValueError("rd_dir_fdips has no destination sector: it cannot be decomposed by origin")
    m = m.copy()
    if "Level" in m.index.names:
        m.index = m.index.droplevel("Level")
    if "Level" in (m.columns.names or []):
        m.columns = m.columns.droplevel("Level")
    if "Year" in m.index.names:
        m.index = m.index.droplevel("Year")
    m.index.names = ["Region", "Sector"]
    m.columns.names = ["Region", "Sector"]
    return m


def download_file(url: str, path, attempts: int = 3, label: str = "file"):
    """Downloads `url` to `path` (written under a .part name first, so that a failed download leaves nothing)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    part = str(path) + ".part"
    for k in range(1, attempts + 1):
        try:
            urllib.request.urlretrieve(url, part)
            os.replace(part, path)
            return
        except Exception as exc:
            if os.path.exists(part):
                os.remove(part)
            if k == attempts:
                raise RuntimeError(f"{label} download failed ({url}): {exc}") from exc
            time.sleep(3 * k)
