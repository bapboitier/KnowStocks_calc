"""Intermediate-consumption channel: MRIO databases (EXIOBASE, FIGARO, OECD ICIO, GTAP) read with mario.

Notation: Z intermediate flows (rows = supplier (Region, Sector), columns = user), x output, e = S / x the R&D intensity of
the supplier (R&D stock per unit of output), L = (I - A)^-1 the Leontief inverse.
  rd_dir_CI   = e_hat Z               direct R&D content of the intermediate inputs
  rd_embod_CI = e_hat L Z             R&D of the whole upstream supply chain (rows = country-sector where the R&D was done)
  rd_imp_CI   = e_hat L Z_imp         same, imported inputs only (flows within a country set to 0)
  rd_tot_CI   = diag(lambda) Z        lambda = e L the total R&D intensity of each product; rows = SUPPLIER of the flow
                                      (what a trade shock acts on); column totals equal to those of rd_embod_CI
  z_CI        = Z                     intermediate flows (inputs of the trade-shock calculations)
"""
from __future__ import annotations

import os
import shutil
import stat
import time

import numpy as np
import pandas as pd

MRIO_METRICS = {"rd_embod_CI", "rd_imp_CI", "rd_dir_CI", "rd_tot_CI", "z_CI", "intensity_vector"}
GTAP_PERIODS = (2004, 2007, 2011, 2014, 2017, 2019, 2023)
# OECD ICIO, 2025 edition, extended version: one zip per period, whose csv files <year>.csv go to the folder of the
# period (setting raw_files.oecd_icio: data_OECD_ICIO/{period}/{year}.csv). All periods have the same countries,
# sectors and layout. Download: https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html (the OECD
# server refuses automated downloads of the zip files, HTTP 403).
OECD_ICIO_PERIODS = ((1995, 2000), (2001, 2005), (2006, 2010), (2011, 2015), (2016, 2022))
OECD_ICIO_PAGE = "https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html"


def oecd_period(year: int) -> str:
    """Folder (and zip) name of the OECD ICIO period that contains `year`, e.g. 2003 -> '2001-2005_EXT'."""
    for first, last in OECD_ICIO_PERIODS:
        if first <= year <= last:
            return f"{first}-{last}_EXT"
    raise ValueError(f"no OECD ICIO period for {year}")


def gtap_period(year: int) -> int:
    """GTAP period whose input-output structure is used for `year` (nearest period, the earlier one in case of a tie)."""
    for upper, period in ((2005, 2004), (2009, 2007), (2012, 2011), (2015, 2014), (2018, 2017), (2021, 2019)):
        if year <= upper:
            return period
    return 2023


def _force_remove(func, path, exc):
    """Windows: extracted folders can be read-only, which blocks their deletion -> clear the flag and retry."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_folder(path):
    if os.path.exists(path):
        shutil.rmtree(path, onexc=_force_remove)


# waits (seconds) before each new attempt when Zenodo does not answer (HTTP 5xx / 429, time-out, lost connection)
NETWORK_WAITS = (30, 60, 120, 300, 600, 900)


def _network_error(exc) -> bool:
    """True for a temporary failure of the server or of the connection (worth a new attempt)."""
    try:
        import requests
    except ImportError:
        return False
    if isinstance(exc, (requests.exceptions.ConnectionError, requests.exceptions.Timeout,
                        requests.exceptions.ChunkedEncodingError)):
        return True
    if isinstance(exc, requests.exceptions.HTTPError):
        r = exc.response
        return r is not None and (r.status_code >= 500 or r.status_code == 429)
    return False


def download_exiobase(mario, download: str, year: int, version: str | None, attempts: int = 5):
    """mario.download_exiobase3 with two fixes.
    1. Zenodo is sometimes unavailable for a while (HTTP 500 / 504, time-out): the download is tried again after the
       waits of NETWORK_WAITS (about 33 minutes in all) before stopping.
    2. Windows: after extracting the zip, mario moves the files out of the single sub-folder
       IOT_<year>_ixi/IOT_<year>_ixi and deletes it; this deletion can fail with 'PermissionError: [WinError 5]'
       (folder still held by the antivirus or the indexer, or read-only). The files are then already in place: the
       empty sub-folder is removed here (read-only flag cleared, a few retries) and the download is complete."""
    target = os.path.join(download, f"IOT_{year}_ixi")
    nested = os.path.join(target, f"IOT_{year}_ixi")
    try:
        for wait in (*NETWORK_WAITS, None):
            try:
                mario.download_exiobase3(path=download, years=[year], table="IOT", system="ixi", version=version,
                                         overwrite=True)
                break
            except PermissionError:
                raise
            except Exception as exc:
                if wait is None or not _network_error(exc):
                    raise
                print(f"  EXIOBASE {year}: Zenodo not available ({exc}); new attempt in {wait} s", flush=True)
                time.sleep(wait)
    except PermissionError as exc:
        if os.path.normcase(os.path.abspath(str(exc.filename or ""))) != os.path.normcase(os.path.abspath(nested)):
            raise
        for k in range(attempts):
            try:
                if os.path.isdir(nested):
                    if os.listdir(nested):
                        raise RuntimeError(f"{nested} is not empty: the extraction of EXIOBASE {year} is incomplete")
                    os.chmod(nested, stat.S_IWRITE)
                    os.rmdir(nested)
                break
            except PermissionError:
                time.sleep(2 * (k + 1))
        if os.path.isdir(nested):
            print(f"  warning: empty folder {nested} could not be deleted (it is removed with the download folder)")
        for f in os.listdir(download):   # zip left by the interrupted mario call
            if f.lower().endswith(".zip") and f"IOT_{year}" in f:
                os.remove(os.path.join(download, f))
    return target


def parse_mrio_for_year(cfg, base: str, year: int, agg_file, version: str | None = None):
    """Downloads (if needed) and parses EXIOBASE, FIGARO or OECD ICIO for `year` with mario, then aggregates it to the
    working classification (agg_file = mapping/<BASE>/base_to_common.xlsx)."""
    import mario   # imported here so that the rest of the package works without mario (tests, aggregation)

    download = str(cfg.raw("download"))
    if base == "FIGARO":
        db = mario.parse_figaro(table="IOT", year=year, iot_mode="industry", path=download)
    elif base == "EXIOBASE":
        remove_folder(f"{download}/IOT_{year}_ixi")   # leftover of an interrupted run
        target = download_exiobase(mario, download, year, version)
        db = mario.parse_exiobase(path=target, table="IOT", unit="Monetary")
    elif base == "OECD_ICIO":
        path = str(cfg.raw("oecd_icio", year=year, period=oecd_period(year)))
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} not found: download {oecd_period(year)}.zip from {OECD_ICIO_PAGE} and "
                                    f"extract its csv files into {os.path.dirname(path)}")
        db = mario.parse_oecd(path=path, year=year)
    else:
        raise ValueError(f"MRIO database not handled: {base}")
    db.aggregate(str(agg_file), ignore_nan=True)
    return db


def parse_gtap_for_year(cfg, period: int, agg_post2007, agg_pre2007):
    """Parses one GTAP period and aggregates it (the classification of GTAP changes after 2007)."""
    import mario

    db = mario.parse_gtap(path=str(cfg.raw("gtap", year=period)), table="IOT", input_format="auto", calc_all=False)
    db.aggregate(str(agg_post2007 if period > 2007 else agg_pre2007), ignore_nan=True)
    return db


def build_rd_extensions(stock: pd.DataFrame, df_rd: pd.DataFrame, year: int, E_columns, units_template):
    """R&D stock and flow of `year` as two satellite accounts of the mario database (aligned on E_columns, in M€)."""
    rd_ext = pd.concat([stock.loc[[year]].rename(index={year: "R&D_stock"}),
                        df_rd.loc[[year]].rename(index={year: "R&D_flux"})], axis=0)
    rd_ext.columns = pd.MultiIndex.from_arrays(
        [rd_ext.columns.get_level_values("Region"), ["Sector"] * len(rd_ext.columns),
         rd_ext.columns.get_level_values("Sector")], names=["Region", "Level", "Item"])
    rd_ext.columns.names = E_columns.names
    rd_ext = rd_ext.reindex(columns=E_columns, fill_value=0)

    units = pd.concat([units_template.iloc[:1].copy()] * 2)
    units.index = ["R&D_stock", "R&D_flux"]
    units.loc[:, "unit"] = "M€"
    return rd_ext, units


def compute_mrio_metrics(extended_db, metrics_wanted, w=None) -> dict[str, pd.DataFrame]:
    """Metrics of the intermediate-consumption channel. extended_db: mario database with the R&D satellite accounts
    (uses .e, .w, .Z); w: Leontief inverse already computed (it does not depend on the R&D stock)."""
    results = {}
    e_rd = extended_db.e.loc["R&D_stock"].copy()      # intensity e = S / x of each supplier

    if {"rd_embod_CI", "rd_imp_CI", "rd_tot_CI"} & set(metrics_wanted):
        f = (extended_db.w if w is None else w).multiply(e_rd, axis=0)      # e_hat L
        if "rd_embod_CI" in metrics_wanted:
            results["rd_embod_CI"] = f @ extended_db.Z
        if "rd_imp_CI" in metrics_wanted:
            Z = extended_db.Z
            reg_prod = np.array(Z.index.get_level_values("Region"))
            reg_cons = np.array(Z.columns.get_level_values("Region"))
            Z_imp = pd.DataFrame(np.where(reg_prod[:, None] == reg_cons[None, :], 0, Z.values),
                                 index=Z.index, columns=Z.columns)
            results["rd_imp_CI"] = f @ Z_imp
        if "rd_tot_CI" in metrics_wanted:
            lam = f.sum(axis=0)                                             # lambda = e L
            results["rd_tot_CI"] = extended_db.Z.multiply(lam, axis=0)

    if "rd_dir_CI" in metrics_wanted:
        results["rd_dir_CI"] = extended_db.Z.multiply(e_rd, axis=0)
    if "z_CI" in metrics_wanted:
        results["z_CI"] = extended_db.Z.copy()
    if "intensity_vector" in metrics_wanted:
        results["intensity_vector"] = e_rd
    return results


def trade_and_production(db) -> dict[str, pd.DataFrame]:
    """Exports, intermediate imports, final-demand imports (by region) and production of each (Region, Sector)."""
    Z = db.query(matrices="Z", scenarios="baseline")
    Y = db.query(matrices="Y", scenarios="baseline")
    row_reg = Z.index.get_level_values("Region").to_numpy()
    col_reg_Z = Z.columns.get_level_values("Region").to_numpy()
    col_reg_Y = Y.columns.get_level_values("Region").to_numpy()
    Zv, Yv = Z.to_numpy(), Y.to_numpy()
    foreign_Z = row_reg[:, None] != col_reg_Z[None, :]
    foreign_Y = row_reg[:, None] != col_reg_Y[None, :]

    def tidy(series):
        return series.reset_index().drop(columns="Level").rename(columns={"Item": "Sector"})

    exports = tidy(pd.Series(np.where(foreign_Z, Zv, 0).sum(axis=1) + np.where(foreign_Y, Yv, 0).sum(axis=1),
                             index=Z.index, name="exports"))
    imports_inter = tidy(pd.Series(np.where(foreign_Z, Zv, 0).sum(axis=0), index=Z.columns, name="imports_intermediate"))

    block = (pd.DataFrame(Yv, index=row_reg, columns=col_reg_Y).groupby(level=0).sum().T.groupby(level=0).sum().T)
    domestic = pd.Series(np.diag(block.reindex(block.columns)), index=block.columns)
    imports_final = (block.sum(axis=0) - domestic).rename("imports_final_demand").reset_index().rename(
        columns={"index": "Region"})

    production = db.X.copy()
    if isinstance(production, pd.DataFrame):
        production = production.iloc[:, 0]
    production = tidy(production.rename("production"))
    return {"exports": exports, "imports_intermediate": imports_inter, "imports_final_demand": imports_final,
            "production": production}


class TradeTables:
    """Accumulates the trade / production tables of every year of a run and writes one file per variable (years as
    columns) in output_loop_<BASE>/; years already in an existing file are replaced, the others are kept."""
    KEYS = {"exports": ["Region", "Sector"], "imports_intermediate": ["Region", "Sector"],
            "imports_final_demand": ["Region"], "production": ["Region", "Sector"]}

    def __init__(self):
        self.rows = {k: [] for k in self.KEYS}

    def add(self, tables: dict[str, pd.DataFrame], year: int):
        for k, df in tables.items():
            self.rows[k].append(df.assign(year=year))

    def __bool__(self):
        return any(self.rows.values())

    def write(self, folder, base: str):
        os.makedirs(folder, exist_ok=True)
        for name, ids in self.KEYS.items():
            new = pd.concat(self.rows[name], ignore_index=True).pivot(index=ids, columns="year", values=name).reset_index()
            new.columns = [str(c) for c in new.columns]
            new.columns.name = None
            path = os.path.join(folder, f"{name}_{base}.csv")
            if os.path.exists(path):
                old = pd.read_csv(path, sep=";", dtype={"Region": str, "Sector": str})
                keep = [c for c in old.columns if c in ids or c not in new.columns]
                new = old[keep].merge(new, on=ids, how="outer")
                years = sorted(c for c in new.columns if c not in ids)
                new = new[ids + years]
            new.to_csv(path, sep=";", index=False)
