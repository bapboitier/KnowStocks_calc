"""Patent-citation channel: fractional citations between country-sectors.

  rd_dir_cit[(cited), (citing)] = S(cited) x Cit(citing -> cited) / sum over cited of Cit(citing -> .)
The rest of the world and sectors without correspondence are dropped; each column (citing unit) is normalised to 1.
Rows carry an extra "Year" level (Year, Region, Sector).

Data: TWINRD D2.1 knowledge-flow indicators (UNU-MERIT, 2025, Zenodo record 15796025, CC BY 4.0), file
Fractional_Citations_6_yearlyCohorts_Of_CitingFam.zip (downloaded if missing). When reading it, the program keeps:
  - the cohorts of citing patent families 2012-2017 and 2018-2023 (column time_cohort_citing_fam);
  - the records without invalid country code ("97");
  - the records without "NtAv" (not available) value.
The two cohorts are summed, so that the citation weights are static and applied to the R&D stocks of every year (weights
by cohort would create a level break in 2018).
"""
from __future__ import annotations

import os
import re
import zipfile

import numpy as np
import pandas as pd

from .io import download_file
from .rd_stock import stock_for_year


def _clean(d: dict) -> dict:
    return {str(k).strip(): str(v).strip() for k, v in d.items() if pd.notna(k) and pd.notna(v)}


COHORT = "time_cohort_citing_fam"
COHORT_YEARS = (2012, 2023)      # cohorts kept: entirely within these years (2012-2017 and 2018-2023)
INVALID_COUNTRY = "97"
NOT_AVAILABLE = "NtAv"
VALUE = "fr_nr_citations"
KEYS = ["Cited_Inv_Country", "Cited_nace2_code", "Citing_Inv_Country", "Citing_nace2_code"]
CITATIONS_URL = "https://zenodo.org/api/records/15796025/files/{name}/content"


def download_citations(path, attempts: int = 3):
    """Downloads the citation zip from Zenodo (record 15796025)."""
    download_file(CITATIONS_URL.format(name=os.path.basename(path)), path, attempts, label="patent-citation data")


def keep_cohort(cohort) -> bool:
    """'2012-2017' -> True if the cohort lies within COHORT_YEARS ('2000_2005' and '2006_2011' are dropped)."""
    years = [int(y) for y in re.findall(r"\d{4}", str(cohort))]
    return bool(years) and min(years) >= COHORT_YEARS[0] and max(years) <= COHORT_YEARS[1]


def filter_citations(chunk: pd.DataFrame) -> pd.DataFrame:
    """Keeps the cohorts of COHORT_YEARS and drops the records with an invalid country code or a "NtAv" value
    (chunk read as strings)."""
    if COHORT in chunk.columns:
        chunk = chunk[chunk[COHORT].map(keep_cohort)]
    countries = [c for c in chunk.columns if "country" in c.lower()]
    bad = chunk[countries].apply(lambda s: s.str.strip().eq(INVALID_COUNTRY)).any(axis=1)
    na = chunk.apply(lambda s: s.str.strip().eq(NOT_AVAILABLE)).any(axis=1)
    return chunk[~(bad | na)]


def _open_csv(path):
    """The citation file itself, or the single csv of the zip downloaded from Zenodo."""
    if str(path).lower().endswith(".zip"):
        zf = zipfile.ZipFile(path)
        csvs = [m for m in zf.namelist() if m.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"{path}: expected one csv file in the zip, found {csvs}")
        return zf.open(csvs[0])
    return open(path, "rb")


def read_citations(path, chunksize: int = 2_000_000) -> pd.DataFrame:
    """Reads the citation data by chunks (zip from Zenodo or csv), filters them (filter_citations) and sums the citations
    over the technology flags (Green, J-tag, digital), which the metric does not use."""
    if not os.path.exists(path):
        if not str(path).lower().endswith(".zip"):
            raise FileNotFoundError(path)
        print(f"  downloading {os.path.basename(path)} from Zenodo (record 15796025, about 640 MB)")
        download_citations(path)
    parts = []
    with _open_csv(path) as f:
        for chunk in pd.read_csv(f, chunksize=chunksize, dtype=str, encoding="utf-8-sig"):
            chunk = filter_citations(chunk)
            keys = ([COHORT] if COHORT in chunk.columns else []) + KEYS
            chunk = chunk.copy()
            chunk[VALUE] = pd.to_numeric(chunk[VALUE])
            for k in KEYS:
                chunk[k] = chunk[k].str.strip()
            for k in ("Cited_nace2_code", "Citing_nace2_code"):   # numeric NACE codes written as in the mapping ("30.0",
                chunk[k] = pd.to_numeric(chunk[k], errors="coerce").astype(str)   # "26.1"), as pandas reads them
            parts.append(chunk.groupby(keys, as_index=False)[VALUE].sum())
    df = pd.concat(parts, ignore_index=True)
    return df.groupby([c for c in df.columns if c != VALUE], as_index=False)[VALUE].sum()


def citation_shares(df: pd.DataFrame, dict_sector: dict, dict_region: dict, year: int) -> pd.DataFrame:
    """Raw citation table (all cohorts) -> square matrix of citation shares, labelled with `year`."""
    df = df.copy()
    for c in ("Cited_nace2_code", "Citing_nace2_code", "Cited_Inv_Country", "Citing_Inv_Country"):
        df[c] = df[c].astype(str).str.strip()
    sec, reg = _clean(dict_sector), _clean(dict_region)
    df["Cited_Inv_Country"] = df["Cited_Inv_Country"].map(reg).fillna("RW")
    df["Citing_Inv_Country"] = df["Citing_Inv_Country"].map(reg).fillna("RW")
    df["Cited_nace2_code"] = df["Cited_nace2_code"].map(sec)
    df["Citing_nace2_code"] = df["Citing_nace2_code"].map(sec)

    df = df.dropna(subset=["Cited_nace2_code", "Citing_nace2_code"])
    df = df[(df["Cited_Inv_Country"] != "RW") & (df["Citing_Inv_Country"] != "RW")]

    cit = pd.pivot_table(df, index=["Cited_Inv_Country", "Cited_nace2_code"],
                         columns=["Citing_Inv_Country", "Citing_nace2_code"], values=VALUE,
                         aggfunc="sum", fill_value=0)
    rows = [(str(a), str(b)) for a, b in cit.index]
    cols = [(str(a), str(b)) for a, b in cit.columns]
    cit.index = pd.MultiIndex.from_tuples(rows, names=["Region", "Sector"])
    cit.columns = pd.MultiIndex.from_tuples(cols, names=["Region", "Sector"])
    pairs = sorted(set(rows) | set(cols))
    cit = cit.reindex(index=pairs, columns=pairs, fill_value=0)

    tot = cit.sum()
    shares = cit.div(np.where(tot == 0, np.nan, tot), axis=1).fillna(0)
    shares.index = pd.MultiIndex.from_tuples([(int(year), r, s) for r, s in shares.index],
                                             names=["Year", "Region", "Sector"])
    return shares


def metric_citation_for_year(shares: pd.DataFrame, stock: pd.DataFrame, year: int) -> dict[str, pd.DataFrame]:
    s = stock_for_year(stock, year, shares.index.droplevel("Year"))
    s.index = shares.index
    return {"rd_dir_cit": shares.multiply(s, axis=0)}
