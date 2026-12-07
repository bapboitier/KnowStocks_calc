"""Formulas of the knowledge metrics on the synthetic economy of conftest.py."""
import numpy as np
import pandas as pd

from knowledge_stocks.blocks import compute_4_blocks
from knowledge_stocks.capital import compute_capital_metrics
from knowledge_stocks.fdi import metric_fdi_for_year, shares_inwards, shares_outwards
from knowledge_stocks.mrio import compute_mrio_metrics, gtap_period
from knowledge_stocks.rd_stock import perpetual_inventory


def close(a, b):
    np.testing.assert_allclose(np.asarray(a, float), np.asarray(b, float), rtol=1e-10, atol=1e-12)


# ------------------------------------------------------------------ intermediate consumption
def test_mrio_metrics(economy):
    ev = economy
    m = compute_mrio_metrics(ev.ext, ["rd_dir_CI", "rd_embod_CI", "rd_imp_CI", "rd_tot_CI", "z_CI"])
    E = np.diag(ev.e.values)
    close(m["rd_dir_CI"], E @ ev.Z.values)
    close(m["rd_embod_CI"], E @ ev.L.values @ ev.Z.values)
    Zimp = ev.Z.values.copy()
    Zimp[:2, :2] = 0
    Zimp[2:, 2:] = 0
    close(m["rd_imp_CI"], E @ ev.L.values @ Zimp)
    close(m["z_CI"], ev.Z)
    # rd_tot_CI: rows = supplier, same column totals as rd_embod_CI
    close(m["rd_tot_CI"].sum(axis=0), m["rd_embod_CI"].sum(axis=0))


def test_total_intensity_consistency(economy):
    """With y = x - Z 1 the final demand, e L y = S: the total intensities e L allocate the whole R&D stock to final
    demand (so that the embodied metric applied to intermediate flows counts some R&D several times along the chain)."""
    ev = economy
    y = ev.x.values - ev.Z.values.sum(axis=1)
    close(ev.e.values @ ev.L.values @ y, ev.S.sum())


# ------------------------------------------------------------------ capital
def test_capital_metrics(economy):
    ev = economy
    m = compute_capital_metrics(ev.db, ev.ext, ev.Kbar, ["rd_dir_CAPITAL", "rd_embod_CAPITAL",
                                                          "rd_embod_investment_CAPITAL"])
    E = np.diag(ev.e.values)
    K = ev.Kbar.values / ev.x.values[None, :]
    close(m["rd_dir_CAPITAL"], E @ ev.Kbar.values)                                   # e_hat Kbar (flows)
    close(m["rd_embod_CAPITAL"], E @ np.linalg.inv(np.eye(4) - ev.A.values - K) @ ev.Kbar.values)
    close(m["rd_embod_investment_CAPITAL"], E @ ev.L.values @ ev.Kbar.values)


def test_capital_direct_does_not_depend_on_user_output(economy):
    """Doubling the output of a user, with the same capital, must not change the knowledge it receives."""
    ev = economy
    m1 = compute_capital_metrics(ev.db, ev.ext, ev.Kbar, ["rd_dir_CAPITAL"])["rd_dir_CAPITAL"]
    db2 = type(ev.db)(z=ev.db.z, Z=ev.db.Z, X=ev.db.X * np.array([[1], [1], [2], [1]]))
    m2 = compute_capital_metrics(db2, ev.ext, ev.Kbar, ["rd_dir_CAPITAL"])["rd_dir_CAPITAL"]
    close(m1, m2)


# ------------------------------------------------------------------ FDI
def _positions():
    rows = pd.MultiIndex.from_tuples([("FR", "C"), ("FR", "G"), ("DE", "C"), ("DE", "G"), ("US", "C")],
                                     names=["Region", "Sector"])
    # columns = investing country; FR->FR and DE->DE are domestic positions
    return pd.DataFrame({"FR": [5, 1, 4, 2, 6], "DE": [3, 0, 7, 1, 2]}, index=rows, dtype=float)


def _stock():
    cols = pd.MultiIndex.from_tuples([("FR", "C"), ("FR", "G"), ("DE", "C"), ("DE", "G"), ("US", "C")],
                                     names=["Region", "Sector"])
    return pd.DataFrame([[50, 5, 80, 4, 100]], index=[2015], columns=cols, dtype=float)


def test_fdi_outward_shares_and_metric():
    P = _positions()
    w = shares_outwards(P)
    close(w.sum(), [1, 1])
    m = metric_fdi_for_year(P, _stock(), 2015, "outwards")["rd_dir_fdips"]
    close(m["FR"], w["FR"].values * np.array([50, 5, 80, 4, 100]))


def test_fdi_inward_orientation_and_totals():
    P = _positions()
    w = shares_inwards(P, exclude_domestic=True)
    # domestic positions removed, shares sum to 1 over host countries for each (investor, sector)
    assert w.loc[("FR", "C"), "FR"] == 0 and w.loc[("DE", "C"), "DE"] == 0
    close(w.loc[(slice(None), "C"), "FR"].sum(), 1)
    M = metric_fdi_for_year(P, _stock(), 2015, "inwards")["rd_dir_fdips_inwards"]
    # rows = origin (investor, sector), columns = destination (host, sector), block-diagonal by sector
    assert list(M.index.names) == ["Region", "Sector"] and list(M.columns.names) == ["Region", "Sector"]
    assert ("FR", "C") in M.index and ("US", "C") in M.columns
    # summed over hosts, each investor transfers its whole sectoral stock S(c, s)
    close(M.loc[("FR", "C")].sum(), 50)
    close(M.loc[("DE", "C")].sum(), 80)
    # the vector (column totals) is the R&D RECEIVED by each host
    us = M[("US", "C")].sum()
    close(us, 50 * 6 / (4 + 6) + 80 * 2 / (3 + 2))


# ------------------------------------------------------------------ origin blocks
def test_blocks_add_up(economy):
    m = compute_mrio_metrics(economy.ext, ["rd_embod_CI"])["rd_embod_CI"]
    m.index = m.index.droplevel("Level")
    m.columns = m.columns.droplevel("Level")
    m.index.names = m.columns.names = ["Region", "Sector"]
    b = compute_4_blocks(m, "x")
    close(b.sum(axis=1), m.sum(axis=0))
    close(b.loc[("FR", "C"), "rd_same_sector_same_country_x"], m.loc[("FR", "C"), ("FR", "C")])
    close(b.loc[("FR", "C"), "rd_same_sector_diff_country_x"], m.loc[("DE", "C"), ("FR", "C")])


# ------------------------------------------------------------------ R&D stock, GTAP periods
def test_perpetual_inventory():
    flows = pd.DataFrame({"a": [10.0, 11.0, 12.1], "b": [0.0, 5.0, 5.0]}, index=[1995, 1996, 1997])
    s = perpetual_inventory(flows, 1995, 1997, dep=0.15, max_growth=0.10)
    g = 0.10                                   # (12.1 / 10)^(1/2) - 1 = 10 %
    close(s.loc[1995, "a"], 10 / (0.15 + g))
    close(s.loc[1997, "a"], 0.85 * (0.85 * 10 / 0.25 + 11) + 12.1)
    close(s["b"], [0, 5, 0.85 * 5 + 5])         # zero first flow: growth set to 0, initial stock 0


def test_gtap_period():
    assert [gtap_period(y) for y in (1995, 2005, 2006, 2010, 2013, 2016, 2020, 2022)] == \
           [2004, 2004, 2007, 2011, 2014, 2017, 2019, 2023]



# ------------------------------------------------------------------ patent citations
def test_citation_shares_sum_cohorts():
    """Both cohorts of citing families are summed (static weights), each citing column normalised to 1."""
    from knowledge_stocks.citation import citation_shares

    raw = pd.DataFrame({
        "time_cohort_citing_fam": ["2012-2017", "2012-2017", "2018-2023", "2018-2023"],
        "Cited_Inv_Country": ["FR", "DE", "FR", "DE"], "Cited_nace2_code": ["20", "20", "20", "20"],
        "Citing_Inv_Country": ["FR", "FR", "FR", "FR"], "Citing_nace2_code": ["20", "20", "20", "20"],
        "fr_nr_citations": [3.0, 1.0, 1.0, 1.0]})
    shares = citation_shares(raw, {"20": "C20"}, {"FR": "FR", "DE": "DE"}, 2015)
    close(shares.loc[(2015, "FR", "C20"), ("FR", "C20")], 4 / 6)
    close(shares[("FR", "C20")].sum(), 1)


def test_read_citations_filters_zip(tmp_path):
    """The Zenodo zip is read directly: only the cohorts 2012-2017 and 2018-2023 are kept, records with country code 97
    or a NtAv value are dropped, and the technology flags are summed."""
    import zipfile
    from knowledge_stocks.citation import read_citations

    rows = []
    for cohort in ["2000_2005", "2006_2011", "2012-2017", "2018-2023"]:
        for cited, green in [("FR", "1"), ("FR", "0"), ("97", "0")]:
            rows.append([cohort, cited, "20", green, "US", "26.1", "1.5"])
    rows.append(["2012-2017", "DE", "NtAv", "0", "US", "26.1", "2.0"])
    raw = pd.DataFrame(rows, columns=["time_cohort_citing_fam", "Cited_Inv_Country", "Cited_nace2_code",
                                      "Cited_has_Green", "Citing_Inv_Country", "Citing_nace2_code", "fr_nr_citations"])
    raw.to_csv(tmp_path / "data.csv", index=False)
    with zipfile.ZipFile(tmp_path / "cit.zip", "w") as z:
        z.write(tmp_path / "data.csv", "Fractional_Citations_6_yearlyCohorts_Of_CitingFam.csv")
    out = read_citations(tmp_path / "cit.zip", chunksize=3)
    assert sorted(out["time_cohort_citing_fam"].unique()) == ["2012-2017", "2018-2023"]
    assert set(out["Cited_Inv_Country"]) == {"FR"}
    close(out["fr_nr_citations"].sum(), 2 * 2 * 1.5)        # 2 cohorts x 2 technology flags x 1.5
    assert len(out) == 2                                     # flags summed: one row per cohort
