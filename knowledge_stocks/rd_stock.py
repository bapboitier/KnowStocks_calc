"""R&D flows -> R&D stocks (perpetual inventory method), mapped to the working classification of a database."""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path

import pandas as pd

from .mapping import load_mapping

# R&D files of input/R&D/ (made by prep/build_rd_files.py)
RD_FILES = {
    "volume_c_s": {"file": "RDQ_c_s.csv", "sep": ";", "col": "rd_value_volume_M€"},
    "volume_c_s_t": {"file": "RDQ_c_s_t.csv", "sep": ",", "col": None},
    "value_c_s": {"file": "RDV_c_s.csv", "sep": ",", "col": "rd_value_M€"},
    "value_c_s_t": {"file": "RDV_c_s_t.csv", "sep": ",", "col": None},
}

# sector code of the c_s_t files -> nace_code of the c_s files (and so of the rd_to_common mappings)
TECH_SECTOR_MAP = {
    "S10": "C10_C12", "S13": "C13_C15", "S16": "C16_C18", "S19": "C19", "S20": "C20", "S21": "C21", "S22": "C22",
    "S23": "C23", "S24": "C24", "S25": "C25",
    "261": "C261", "262": "C262", "263": "C263", "264": "C264", "265": "C265", "266": "C266", "267": "C267", "268": "C268",
    "S27": "C27", "S28": "C28", "S29": "C29", "S30": "C30", "S31": "C31_C33",
    "S62": "J62_J63",
}


def rd_file(rd_dir: Path, rd_unit: str, dimension: str) -> tuple[Path, dict]:
    spec = RD_FILES[f"{rd_unit}_{dimension}"]
    return Path(rd_dir) / spec["file"], spec


def load_rd_flows(path_rd, spec: dict, tech: list[str] | None = None) -> pd.DataFrame:
    """R&D flow file -> long DataFrame [year, country_code, nace_code, rd_value].
    tech=None : c_s file (long format).
    tech=list of patterns : c_s_t file (wide format, one row per VAR = RDQ_<country>_<sector>_<tech>_<group>, one column per
    year); keeps the technologies matching a pattern and sums them (and their groups) by country x sector x year."""
    raw = pd.read_csv(path_rd, sep=spec["sep"])
    if tech is None:
        return raw[["year", "country_code", "nace_code", spec["col"]]].rename(columns={spec["col"]: "rd_value"})

    parts = raw["VAR"].str.split("_", expand=True)
    tech_code = parts[3]
    keep = tech_code.map(lambda code: any(fnmatch.fnmatchcase(code, p) for p in tech))
    if not keep.any():
        raise ValueError(f"No technology of the file matches {tech}. Available codes: {sorted(tech_code.unique())}")
    raw = raw[keep.to_numpy()].copy()
    raw["country_code"] = parts.loc[keep, 1].to_numpy()
    sector_code = parts.loc[keep, 2]
    raw["nace_code"] = sector_code.map(TECH_SECTOR_MAP).to_numpy()
    unknown = sorted(sector_code[raw["nace_code"].isna().to_numpy()].unique())
    if unknown:
        print(f"  [warning] sector codes without nace_code in TECH_SECTOR_MAP (dropped): {unknown}")
    raw = raw.dropna(subset=["nace_code"])

    year_cols = [c for c in raw.columns if re.fullmatch(r"\d{4}Y1", str(c))]
    long = raw.melt(id_vars=["country_code", "nace_code"], value_vars=year_cols, var_name="ycol", value_name="rd_value")
    long["year"] = long["ycol"].str[:4].astype(int)
    return long.groupby(["year", "country_code", "nace_code"], as_index=False)["rd_value"].sum(min_count=1)


def perpetual_inventory(df_rd: pd.DataFrame, y0: int, yn: int, dep: float = 0.15, max_growth: float = 0.10) -> pd.DataFrame:
    """Stock of every column of df_rd (rows = years):
        S(y0) = F(y0) / (dep + g),   g = (F(yn) / F(y0))^(1 / (yn - y0)) - 1, bounded to [0, max_growth]
                                     (0 if F(y0) or F(yn) is missing or zero)
        S(t)  = (1 - dep) S(t-1) + F(t)   for t > y0;   S(t) = S(y0) for t <= y0."""
    time = df_rd.index
    stock = pd.DataFrame(0.0, index=df_rd.index, columns=df_rd.columns)
    for col in df_rd.columns:
        flux = df_rd[col]
        f0, fn = flux.loc[y0], flux.loc[yn]
        if pd.isna(f0) or pd.isna(fn) or f0 == 0 or fn == 0:
            tx = 0
        else:
            tx = (fn / f0) ** (1 / (yn - y0)) - 1
        tx = min(max(tx, 0), max_growth)

        stock.loc[y0, col] = f0 / (dep + tx)
        for t in time:
            if t <= y0:
                stock.loc[t, col] = stock.loc[y0, col]
            else:
                stock.loc[t, col] = (1 - dep) * stock.loc[t - 1, col] + flux.loc[t]
    return stock


def compute_rd_stock(cfg, path_rd_to_common, tech: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """R&D flows of the run (cfg.rd_unit, cfg.dimension), mapped with rd_to_common.xlsx -> (flows, stocks), both with
    rows = years and columns = (Region, Sector) of the working classification.
    With tech (c_s_t), the stock is computed over the years of that file and a missing flow counts as 0."""
    path_rd, spec = rd_file(cfg.paths["rd"], cfg.rd_unit, cfg.dimension)
    rd_vector = load_rd_flows(path_rd, spec, tech)

    dict_nace = load_mapping(path_rd_to_common, "Sector", "nace_code", "aggregation")
    dict_country = load_mapping(path_rd_to_common, "Region", "country_code", "aggregation")
    rd_vector["nace_code"] = rd_vector["nace_code"].map(dict_nace)
    rd_vector["country_code"] = rd_vector["country_code"].map(dict_country)

    data_rd_agg = rd_vector.groupby(["year", "country_code", "nace_code"], as_index=False)["rd_value"].sum()
    df_rd = data_rd_agg.pivot_table(index="year", columns=["country_code", "nace_code"], values="rd_value")
    df_rd.columns.names = ["Region", "Sector"]

    p = cfg.rd_stock
    y0, yn = int(p["first_year"]), int(p["last_year"])
    if tech is not None:
        df_rd = df_rd.fillna(0.0)
        y0, yn = int(df_rd.index.min()), int(df_rd.index.max())
    stock = perpetual_inventory(df_rd, y0, yn, float(p["depreciation"]), float(p["max_growth"]))
    return df_rd, stock


def stock_for_year(stock: pd.DataFrame, year: int, target_index: pd.MultiIndex) -> pd.Series:
    """R&D stock of `year`, aligned on target_index ((Region, Sector) pairs; missing pairs = 0)."""
    s = stock.loc[[year]].copy()
    s.columns = pd.MultiIndex.from_arrays(
        [s.columns.get_level_values("Region"), s.columns.get_level_values("Sector")], names=["Region", "Sector"])
    s = s.reindex(columns=target_index, fill_value=0)
    return pd.Series(s.values.flatten(), index=target_index)
