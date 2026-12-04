"""Capital channel: capital flow matrices Kbar of EXIOBASE 3.8.2 (Södersten et al., Zenodo record 7073276).

Notation: Kbar capital flows (capital goods produced by i and used up by j, in euros), K = Kbar x_hat^-1 the capital
coefficients, A the technical coefficients, e = S / x the R&D intensity of the producer.
  rd_dir_CAPITAL              = e_hat Kbar                 direct R&D content of the capital used up
  rd_embod_CAPITAL            = e_hat (I - A - K)^-1 Kbar  capital endogenised: intermediate AND capital supply chains
  rd_embod_investment_CAPITAL = e_hat (I - A)^-1 Kbar      intermediate supply chains only, capital as the last link
With capital_direct = "coefficients", rd_dir_CAPITAL = e_hat K (former ENTICE_estimation version, R&D per unit of output of
the user): kept only to compare with former results.
"""
from __future__ import annotations

import os
import time
import urllib.request

import numpy as np
import pandas as pd

from .mapping import load_mapping

CAPITAL_METRICS = {"rd_embod_CAPITAL", "rd_dir_CAPITAL", "rd_embod_investment_CAPITAL"}
KBAR_URL = "https://zenodo.org/api/records/7073276/files/{name}/content"


def download_kbar(path, attempts: int = 3):
    """Downloads one Kbar file from Zenodo (written under a .part name first, so that a failed download leaves nothing)."""
    url = KBAR_URL.format(name=os.path.basename(path))
    os.makedirs(os.path.dirname(path), exist_ok=True)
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
                raise RuntimeError(f"Kbar download failed ({url}): {exc}") from exc
            time.sleep(3 * k)


def load_kbar_for_year(cfg, year: int, files: dict) -> pd.DataFrame:
    """Kbar of `year` (downloaded if missing), ISO3 -> ISO2, product x industry -> industry x industry, aggregated to the
    working classification. files: paths of kbar_to_common, product_to_industry and iso3_to_iso2."""
    import scipy.io

    kbar_path = cfg.raw("kbar", year=year)
    downloaded = not kbar_path.exists()
    if downloaded:
        print(f"  Kbar {year}: downloading {kbar_path.name} from Zenodo")
        download_kbar(kbar_path)
    try:
        data = scipy.io.loadmat(kbar_path)
    finally:
        if downloaded and cfg.kbar_delete_after_use and kbar_path.exists():
            os.remove(kbar_path)

    reg = [str(c[0]).strip() for c in data["countries"].flatten()]
    ind = [str(i[0]).strip() for i in data["indLabels"].flatten()]
    prod = [str(p[0]).strip() for p in data["prodLabels"].flatten()]
    df = pd.DataFrame(data["Kbar"],
                      index=pd.MultiIndex.from_product([reg, ["Sector"], prod], names=["Region", "Level", "prod"]),
                      columns=pd.MultiIndex.from_product([reg, ["Sector"], ind], names=["Region", "Level", "Item"]))

    iso = load_mapping(files["iso3_to_iso2"], "ISO", "iso3", "iso2")
    df.index = df.index.set_levels(df.index.levels[0].map(iso), level=0)
    df.columns = df.columns.set_levels(df.columns.levels[0].map(iso), level=0)

    p2i = load_mapping(files["product_to_industry"], "Mapping", 0, 1)
    flat = df.reset_index()
    flat["ind_mapped"] = flat["prod"].map(p2i)
    df = flat.drop(columns="prod").groupby(["Region", "Level", "ind_mapped"], sort=False).sum()
    df.index.names = ["Region", "Level", "Item"]

    dict_sec = load_mapping(files["kbar_to_common"], "Sector", "Item", "Aggregation")
    dict_reg = load_mapping(files["kbar_to_common"], "Region", "Region", "Aggregation")
    for axis in ("index", "columns"):
        frame = getattr(df, axis).to_frame(index=False)
        frame["Item"] = frame["Item"].map(dict_sec).fillna(frame["Item"])
        frame["Region"] = frame["Region"].map(dict_reg).fillna(frame["Region"])
        setattr(df, axis, pd.MultiIndex.from_frame(frame))
    df = df.groupby(level=["Region", "Level", "Item"]).sum()
    return df.T.groupby(level=["Region", "Level", "Item"]).sum().T


def compute_capital_metrics(db, extended_db, kbar: pd.DataFrame, metrics_wanted, cache: dict | None = None,
                            direct: str = "flows") -> dict[str, pd.DataFrame]:
    """Capital metrics of one year. db: aggregated mario database (uses .X, .z); extended_db: the same with the R&D
    satellite accounts (uses .e, .w); kbar: capital flows in the working classification. cache: matrices that do not
    depend on the R&D stock, shared between technologies."""
    cache = {} if cache is None else cache
    if "K" not in cache:
        idx = db.z.index
        X = db.X.reindex(kbar.columns).values.flatten()
        K = kbar.div(np.where(X == 0, np.nan, X), axis=1)
        K = K.reindex(index=idx, columns=db.z.columns).fillna(0)
        I = pd.DataFrame(np.eye(len(idx)), index=idx, columns=db.z.columns)
        cache["K"] = K
        cache["L_AK"] = pd.DataFrame(np.linalg.inv((I - (db.z + K)).values), index=idx, columns=db.z.columns)
        cache["Kbar"] = kbar.reindex(index=K.columns, columns=K.columns, fill_value=0)
    K, L_AK, Kbar = cache["K"], cache["L_AK"], cache["Kbar"]

    e_rd = extended_db.e.loc["R&D_stock"].copy()
    results = {}
    if "rd_embod_CAPITAL" in metrics_wanted:
        results["rd_embod_CAPITAL"] = L_AK.multiply(e_rd, axis=0) @ Kbar
    if "rd_embod_investment_CAPITAL" in metrics_wanted:
        L = cache["w"] if "w" in cache else extended_db.w                       # (I - A)^-1
        results["rd_embod_investment_CAPITAL"] = L.multiply(e_rd, axis=0) @ Kbar
    if "rd_dir_CAPITAL" in metrics_wanted:
        results["rd_dir_CAPITAL"] = (Kbar if direct == "flows" else K).multiply(e_rd, axis=0)
    return results
