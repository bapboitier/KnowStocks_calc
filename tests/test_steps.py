"""Steps 'aggregate' and 'panel' on small files written in a temporary output folder (no MRIO data needed)."""
import numpy as np
import pandas as pd

from knowledge_stocks import run
from knowledge_stocks.config import REPO_ROOT, build_config
from knowledge_stocks.io import save_metrics

SECTORS = ["A", "C20_C21", "C22"]       # working classification of EXIOBASE; C20_C21 -> C20+C21 in common_to_final
REGIONS = ["FR", "DE"]


def _cfg(tmp_path):
    return build_config({"base": "EXIOBASE", "years": 2015, "steps": ["aggregate", "panel"],
                         "paths": {"mapping": str(REPO_ROOT / "mapping"), "output": str(tmp_path),
                                   "rd": str(REPO_ROOT / "input/R&D"), "raw": str(tmp_path / "raw")}})


def _write_inputs(cfg):
    idx = pd.MultiIndex.from_product([REGIONS, ["Sector"], SECTORS], names=["Region", "Level", "Item"])
    rng = np.random.default_rng(1)
    mats = {m: pd.DataFrame(rng.uniform(0, 10, (6, 6)), index=idx, columns=idx) for m in ("rd_dir_CI", "rd_embod_CI")}
    save_metrics(mats, cfg.year_dir(2015), "EXIOBASE", 2015)
    trade_dir = cfg.trade_dir()
    trade_dir.mkdir(parents=True)
    rs = pd.DataFrame([(r, s) for r in REGIONS for s in SECTORS], columns=["Region", "Sector"])
    for name in ("exports", "imports_intermediate", "production"):
        rs.assign(**{"2015": np.arange(6.0)}).to_csv(trade_dir / f"{name}_EXIOBASE.csv", sep=";", index=False)
    pd.DataFrame({"Region": REGIONS, "2015": [1.0, 2.0]}).to_csv(trade_dir / "imports_final_demand_EXIOBASE.csv",
                                                                  sep=";", index=False)
    return mats


def test_aggregate_and_panel(tmp_path):
    cfg = _cfg(tmp_path)
    mats = _write_inputs(cfg)
    out = run(cfg)
    assert out["aggregate"] == 2 * 2 + 4          # 2 matrices + 2 vectors, 4 trade tables

    agg = pd.read_csv(cfg.year_dir(2015) / "rd_embod_CI_EXIOBASE_2015_agg.csv", sep=";", header=[0, 1, 2],
                      index_col=[0, 1, 2])
    assert "C20+C21" in agg.index.get_level_values(2)
    np.testing.assert_allclose(agg.values.sum(), mats["rd_embod_CI"].values.sum())   # aggregation keeps the total

    panel = pd.read_csv(cfg.panel_file(), index_col=[0, 1, 2])
    blocks = [f"rd_{b}_rd_embod_CI" for b in ("same_sector_same_country", "same_sector_diff_country",
                                               "diff_sector_same_country", "diff_sector_diff_country")]
    received = mats["rd_embod_CI"].sum(axis=0)
    received.index = [(r, s.replace("C20_C21", "C20+C21"), 2015) for r, _, s in received.index]
    np.testing.assert_allclose(panel.loc[received.index, blocks].sum(axis=1).values, received.values)
    assert {"exports", "imports_final_demand", "imports_intermediate", "production"} <= set(panel.columns)


def test_rd_stock_real_files():
    """R&D stocks from the files of input/R&D/ with the EXIOBASE mapping (smoke test on the real data)."""
    from knowledge_stocks.config import load_config
    from knowledge_stocks.pipeline import compute_stocks

    (flows, stock), = compute_stocks(load_config(base="EXIOBASE", years=2015)).values()
    assert stock.index.min() == 1995 and stock.index.max() == 2022
    assert list(stock.columns.names) == ["Region", "Sector"]
    assert (stock.loc[2015] >= 0).all() and stock.loc[2015].sum() > 0



def test_oecd_period():
    from knowledge_stocks.mrio import oecd_period
    assert [oecd_period(y) for y in (1995, 2000, 2001, 2010, 2015, 2016, 2022)] == \
           ["1995-2000_EXT", "1995-2000_EXT", "2001-2005_EXT", "2006-2010_EXT", "2011-2015_EXT", "2016-2022_EXT",
            "2016-2022_EXT"]


def test_download_exiobase_windows_permission_error(tmp_path):
    """mario fails to delete the empty nested folder (WinError 5): the folder is removed and the download completes."""
    import os
    from knowledge_stocks.mrio import download_exiobase

    class FakeMario:
        @staticmethod
        def download_exiobase3(path, years, **kw):
            nested = os.path.join(path, f"IOT_{years[0]}_ixi", f"IOT_{years[0]}_ixi")
            os.makedirs(nested)
            open(os.path.join(path, f"IOT_{years[0]}_ixi", "A.txt"), "w").close()
            open(os.path.join(path, f"IOT_{years[0]}_ixi.zip"), "w").close()
            raise PermissionError(5, "Access is denied", nested)

    target = download_exiobase(FakeMario, str(tmp_path), 1996, "3.8.2")
    assert os.listdir(target) == ["A.txt"] and os.listdir(tmp_path) == ["IOT_1996_ixi"]
