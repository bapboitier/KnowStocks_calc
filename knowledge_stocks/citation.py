"""Patent-citation channel: fractional citations between country-sectors.

  rd_dir_cit[(cited), (citing)] = S(cited) x Cit(citing -> cited) / sum over cited of Cit(citing -> .)
The rest of the world and sectors without correspondence are dropped; each column (citing unit) is normalised to 1.
Rows carry an extra "Year" level (Year, Region, Sector).

The file distinguishes two cohorts of citing patent families (column time_cohort_citing_fam: 2012-2017 and 2018-2023):
they are summed, so that the citation weights are static (as in ENTICE_estimation) and applied to the R&D stocks of every
year. Time-varying weights by cohort were tested and dropped: they create a level break in 2018.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .rd_stock import stock_for_year


def _clean(d: dict) -> dict:
    return {str(k).strip(): str(v).strip() for k, v in d.items() if pd.notna(k) and pd.notna(v)}


COHORT = "time_cohort_citing_fam"


KEYS = ["Cited_Inv_Country", "Cited_nace2_code", "Citing_Inv_Country", "Citing_nace2_code"]


def read_citations(path, chunksize: int = 2_000_000) -> pd.DataFrame:
    """Reads the citation file by chunks and sums the citations over the technology flags (Green, J-tag, digital), which
    the metric does not use: same result as reading the whole file, with much less memory."""
    parts = []
    for chunk in pd.read_csv(path, chunksize=chunksize, dtype=str):
        keys = ([COHORT] if COHORT in chunk.columns else []) + KEYS
        chunk["fr_nr_citations"] = pd.to_numeric(chunk["fr_nr_citations"])
        for k in KEYS:
            chunk[k] = chunk[k].str.strip()
        for k in ("Cited_nace2_code", "Citing_nace2_code"):   # numeric NACE codes written as in the mapping ("30.0", "26.1"),
            chunk[k] = pd.to_numeric(chunk[k], errors="coerce").astype(str)   # i.e. as pandas reads them by default
        parts.append(chunk.groupby(keys, as_index=False)["fr_nr_citations"].sum())
    df = pd.concat(parts, ignore_index=True)
    return df.groupby([c for c in df.columns if c != "fr_nr_citations"], as_index=False)["fr_nr_citations"].sum()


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
                         columns=["Citing_Inv_Country", "Citing_nace2_code"], values="fr_nr_citations",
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
