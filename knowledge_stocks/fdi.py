"""FDI channel: bilateral FDI positions by source country, host country and host sector (WTO/GTAP trilateral database,
variable FDIP, file fdi_158_65.har). The weights are static: only the R&D stocks change over time.

Notation: c investing country, h host (receiving) country, s host sector, S the R&D stock.
  rd_dir_fdips          [(h, s), c]       = w_c(h, s) S(h, s)
        outwards: the investor receives the R&D of the places where it invests, weighted by their share in its whole FDI
        portfolio, w_c(h, s) = FDI(c -> h, s) / sum_(h', s') FDI(c -> h', s'). Rows = origin of the R&D (h, s),
        columns = investing country (no sector).
  rd_dir_fdips_inwards  [(c, s), (h, s)]  = w_c(h | s) S(c, s)
        inwards: the investor transfers the R&D of the same sector s (horizontal FDI assumption: the data do not give the
        sector of the investor), shared among the host countries of that sector, w_c(h | s) = FDI(c -> h, s) /
        sum_h' FDI(c -> h', s); summed over h it gives back S(c, s). Domestic positions (c == h) are excluded by default.
        Rows = origin (c, s), columns = destination (h, s), as the MRIO metrics: the vector is the R&D received by (h, s).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .rd_stock import stock_for_year


def load_fdi_positions(path_har, dict_region, dict_sector, verbose: bool = True) -> pd.DataFrame:
    """FDIP matrix of the .har file -> aggregated FDI positions (not normalised): rows = host (Region, Sector), columns =
    investing country, in the working classification."""
    if not hasattr(np, "chararray"):   # harpy3 uses np.chararray, removed from the numpy namespace in numpy 2.5
        np.chararray = np.char.chararray
    from harpy import HarFileObj

    har = HarFileObj.loadFromDisk(str(path_har))
    headers = har.getHeaderArrayObjs(har.getHeaderArrayNames())
    obj = [o for o in headers if o["name"] == "FDIP"][0]
    reg, comm, arr = obj["sets"][0]["dim_desc"], obj["sets"][2]["dim_desc"], obj["array"]

    if verbose:
        n = min(arr.shape[0], arr.shape[1])
        dom = sum(arr[i, i, :][arr[i, i, :] > 0].sum() for i in range(n))
        tot = arr[arr > 0].sum()
        print(f"  FDIP: domestic positions (source == host) = {dom / tot:.1%} of the total" if tot else "  FDIP: empty")

    src, hst, sec = np.nonzero(arr > 0)
    df = pd.DataFrame({"source": [reg[i] for i in src], "host": [reg[j] for j in hst],
                       "sector": [comm[k] for k in sec], "FDIP": arr[src, hst, sec]})
    return positions_from_long(df, dict_region, dict_sector)


def positions_from_long(df: pd.DataFrame, dict_region: dict, dict_sector: dict) -> pd.DataFrame:
    """Long table [source, host, sector, FDIP] -> positions (rows = host (Region, Sector), columns = investing country)
    mapped to the working classification."""
    piv = df.pivot(index=["host", "sector"], columns="source", values="FDIP").reset_index()
    piv.columns.name = None
    piv = piv.fillna(0).set_index(["host", "sector"]).rename_axis(index=["Region", "Sector"])

    piv.columns = piv.columns.map(dict_region)
    piv = piv.T.groupby(level=0).sum().T
    piv = piv.reset_index().assign(Region=lambda x: x["Region"].map(dict_region)).groupby(["Region", "Sector"]).sum()
    piv = piv.reset_index().assign(Sector=lambda x: x["Sector"].map(dict_sector)).groupby(["Region", "Sector"]).sum()
    piv.columns.name = None
    return piv


def shares_outwards(positions: pd.DataFrame) -> pd.DataFrame:
    """w_c(h, s): share of (h, s) in ALL the FDI of the investing country c (each column sums to 1)."""
    tot = positions.sum()
    return positions.div(np.where(tot == 0, np.nan, tot), axis=1)


def shares_inwards(positions: pd.DataFrame, exclude_domestic: bool = True) -> pd.DataFrame:
    """w_c(h | s): share of host country h in the FDI of investor c in sector s (sums to 1 over h for each (c, s))."""
    P = positions.copy()
    if exclude_domestic:
        host = P.index.get_level_values("Region").to_numpy()[:, None]
        P = P.where(host != P.columns.to_numpy()[None, :], 0.0)
    total = P.groupby(level="Sector").transform("sum")
    return P.div(total.where(total != 0)).fillna(0.0)


def metric_fdi_for_year(positions, stock, year, direction: str = "both", exclude_domestic: bool = True):
    out = {}
    if direction in ("outwards", "both"):
        w = shares_outwards(positions)
        out["rd_dir_fdips"] = w.multiply(stock_for_year(stock, year, w.index), axis=0)

    if direction in ("inwards", "both"):
        w_in = shares_inwards(positions, exclude_domestic=exclude_domestic)
        long = w_in.stack().rename("w").reset_index()
        long.columns = ["host", "sector", "investor", "w"]
        long = long[long["w"] != 0]

        S = stock.loc[year].copy()
        S.index = S.index.set_names(["Region", "Sector"])
        key = pd.MultiIndex.from_arrays([long["investor"], long["sector"]])
        s_cs = S.reindex(key)
        missing = long.loc[np.isnan(s_cs.to_numpy()), "investor"].unique()
        if len(missing):
            print(f"  [warning] investing countries with FDI but no R&D stock (counted as 0): {sorted(map(str, missing))}")
        long["rd"] = long["w"] * s_cs.fillna(0.0).to_numpy()
        long["sector_dest"] = long["sector"]
        M = long.pivot_table(index=["investor", "sector"], columns=["host", "sector_dest"], values="rd",
                             aggfunc="sum", fill_value=0.0)
        M.index.names = ["Region", "Sector"]
        M.columns.names = ["Region", "Sector"]
        out["rd_dir_fdips_inwards"] = M
    return out
