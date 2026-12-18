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


# waits (seconds) before each new attempt when the server refuses or does not answer for a while (HTTP 429 "too many
# requests", HTTP 5xx, time-out, lost connection): about 33 minutes in all
NETWORK_WAITS = (30, 60, 120, 300, 600, 900)


def _temporary_error(exc) -> bool:
    """True for a temporary refusal or failure of the server or of the connection (worth waiting and trying again)."""
    import socket
    import urllib.error
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code == 429 or exc.code >= 500
    return isinstance(exc, (urllib.error.URLError, TimeoutError, ConnectionError, socket.timeout))


def _retry_after(exc) -> int | None:
    """Delay asked by the server (Retry-After header, in seconds), if any."""
    try:
        return int(exc.headers.get("Retry-After"))
    except (AttributeError, TypeError, ValueError):
        return None


def download_file(url: str, path, attempts: int = 3, label: str = "file"):
    """Downloads `url` to `path` (written under a .part name first, so that a failed download leaves nothing).
    A temporary refusal of the server (HTTP 429 or 5xx, time-out, lost connection) is followed by new attempts after
    the waits of NETWORK_WAITS (or the delay asked by the server, if longer); any other error is tried `attempts`
    times in all, a few seconds apart."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    part = str(path) + ".part"
    waits = list(NETWORK_WAITS)
    k = 0
    while True:
        try:
            urllib.request.urlretrieve(url, part)
            os.replace(part, path)
            return
        except Exception as exc:
            if os.path.exists(part):
                os.remove(part)
            if _temporary_error(exc) and waits:
                wait = max(waits.pop(0), min(_retry_after(exc) or 0, 3600))
                print(f"  {label}: server not available ({exc}); new attempt in {wait} s", flush=True)
                time.sleep(wait)
                continue
            k += 1
            if k >= attempts:
                raise RuntimeError(f"{label} download failed ({url}): {exc}") from exc
            time.sleep(3 * k)
