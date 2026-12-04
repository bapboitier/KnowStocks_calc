"""Step 'panel': knowledge received by each destination (Region, Sector, year), split into four origin blocks.

  rd_same_sector_same_country_<metric>   intra-sectoral, national
  rd_same_sector_diff_country_<metric>   intra-sectoral, foreign
  rd_diff_sector_same_country_<metric>   inter-sectoral, national
  rd_diff_sector_diff_country_<metric>   inter-sectoral, foreign
The four blocks add up to the total received (column total of the matrix). For the MRIO bases, the trade and production
variables (exports, intermediate and final-demand imports, production) are attached.
The result, output/know_panels/<run>/panel_estimation_<BASE>.csv, is the input of the estimation repository.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from .io import PHYSICAL, read_matrix, to_region_sector

# metrics decomposed for each base (same columns as ENTICE_estimation, in the same order)
PANEL_METRICS = {
    "EXIOBASE": ["rd_dir_CI", "rd_embod_CI"], "FIGARO": ["rd_dir_CI", "rd_embod_CI"],
    "OECD_ICIO": ["rd_dir_CI", "rd_embod_CI"], "GTAP": ["rd_dir_CI", "rd_embod_CI"],
    "CAPITAL": ["rd_dir_CAPITAL", "rd_embod_CAPITAL", "rd_embod_investment_CAPITAL"],
    "FDI": ["rd_dir_fdips_inwards"], "Patents_Citation": ["rd_dir_cit"],
}
BLOCKS = ("same_sector_same_country", "same_sector_diff_country", "diff_sector_same_country", "diff_sector_diff_country")


def compute_4_blocks(matrix: pd.DataFrame, metric: str) -> pd.DataFrame:
    """matrix: rows = origin (Region, Sector), columns = destination (Region, Sector). One row per destination."""
    r_o = matrix.index.get_level_values("Region").to_numpy()
    s_o = matrix.index.get_level_values("Sector").to_numpy()
    r_d = matrix.columns.get_level_values("Region").to_numpy()
    s_d = matrix.columns.get_level_values("Sector").to_numpy()
    same_r = r_o[:, None] == r_d[None, :]
    same_s = s_o[:, None] == s_d[None, :]
    values = matrix.to_numpy()

    def block(mask):
        return pd.Series(np.where(mask, values, 0.0).sum(axis=0), index=matrix.columns)

    out = pd.DataFrame({
        f"rd_same_sector_same_country_{metric}": block(same_s & same_r),
        f"rd_same_sector_diff_country_{metric}": block(same_s & ~same_r),
        f"rd_diff_sector_same_country_{metric}": block(~same_s & same_r),
        f"rd_diff_sector_diff_country_{metric}": block(~same_s & ~same_r),
    })
    out.index.names = ["Region", "Sector"]
    return out


def load_agg_matrix(cfg, metric: str, year: int, tech=None, suffix: str = "_agg") -> pd.DataFrame:
    path = cfg.year_dir(year, tech) / f"{metric}_{cfg.base}_{year}{suffix}.csv"
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path} (run the 'metrics' and 'aggregate' steps first)")
    return to_region_sector(read_matrix(path, cfg.base, metric), metric)


def add_trade_and_production(cfg, panel: pd.DataFrame, tech=None) -> pd.DataFrame:
    folder = cfg.trade_dir(tech)

    def melt(name, ids):
        wide = pd.read_csv(folder / f"{name}_{cfg.base}_agg.csv", sep=";")
        long = wide.melt(id_vars=ids, value_vars=[c for c in wide.columns if c not in ids], var_name="year",
                         value_name=name)
        long["year"] = long["year"].astype(int)
        return long

    tables = {"exports": ["Region", "Sector"], "imports_final_demand": ["Region"],
              "imports_intermediate": ["Region", "Sector"], "production": ["Region", "Sector"]}
    df = panel.reset_index()
    for name, ids in tables.items():
        long = melt(name, ids)
        missing = [y for y in cfg.years if y not in long["year"].values]
        if missing:
            raise AssertionError(f"Years {missing} not in {name}_{cfg.base}_agg.csv")
        df = df.merge(long, on=ids + ["year"], how="left")
    return df[df["year"].isin(cfg.years)].set_index(["Region", "Sector", "year"])


def build_knowledge_panel(cfg, tech=None, save: bool = True) -> pd.DataFrame:
    parts = []
    for metric in PANEL_METRICS[cfg.base]:
        rows = []
        for year in cfg.years:
            df = compute_4_blocks(load_agg_matrix(cfg, metric, year, tech), metric)
            df["year"] = year
            rows.append(df.reset_index())
        parts.append(pd.concat(rows, ignore_index=True).set_index(["Region", "Sector", "year"]))
    panel = pd.concat(parts, axis=1)
    if cfg.base in PHYSICAL:
        panel = add_trade_and_production(cfg, panel, tech)
    if save:
        out = cfg.panel_file(tech)
        os.makedirs(out.parent, exist_ok=True)
        panel.to_csv(out)
        print(f"panel: {out}")
    return panel


def run_panel(cfg) -> dict:
    if cfg.base == "FDI" and cfg.fdi_direction == "outwards":
        print("panel: skipped for FDI outwards (no destination sector); the FDI panel uses rd_dir_fdips_inwards")
        return {}
    return {label: build_knowledge_panel(cfg, label) for label in cfg.tech_labels}
