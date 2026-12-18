"""Builds the R&D files of input/R&D/ used by KnowStocks_calc.

Inputs (this folder):
    BERD_56S_non_additive_TWINRD_dec2026.csv
        R&D expenditure (BERD) in value, M euros at current prices, 45 countries x 56 sectors, 1995-2022
        (TWINRD data, December 2026 version, "non-additive" completion of the 56 sectors, the closest to the raw
        data; not redistributed, see README)
        Previous version (November 2026): input/R&D_nov26/, local only, not on GitHub
    WorldBank_GDPDeflator_1995-2025.csv
        GDP deflator by country (national currency, base year varying by country):
        World Bank WDI NY.GDP.DEFL.ZS, and IMF WEO for Taiwan (column "source")
    ../input/R&D/RDV_c_s_t.csv
        R&D by technology in value (kept as it is)

Price index:  pi(c, y) = deflator(c, y) / deflator(c, 2020)      (= 1 in 2020 for every country)
Volume:       RDQ = RDV / pi                                      (M euros at constant 2020 prices)

Outputs (../input/R&D/), in the format read by knowledge_stocks/rd_stock.py:
    RDV_c_s.csv      year,country_code,nace_code,rd_value_M€             (separator ",")
    RDQ_c_s.csv      year;country_code;nace_code;rd_value_volume_M€      (separator ";")
    RDQ_c_s_t.csv    VAR,2000Y1,...  (RDV_c_s_t.csv divided by the same price index; VAR prefix RDV_ -> RDQ_)

A country-year without deflator stops the script (no silent zero volume).

Run (from the repository folder):
    python prep_RD_files/build_rd_files.py           compares with the files of input/R&D/, writes nothing
    python prep_RD_files/build_rd_files.py write     writes the three files in input/R&D/

Another version of the R&D data, written next to the current one (the files of input/R&D/ are not touched):
    python prep_RD_files/build_rd_files.py write --berd <BERD 56S file> --out input/R&D_test
--berd: BERD file in the same format (YEAR, COUNTRYCODE, NACECODE, value in M euros); --out: output folder, which
also receives copies of RDV_c_s_t.csv and RD_codes_definitions.xlsx. The comparison is always made with input/R&D/.
Run KnowStocks_calc on it with a copy of config.yaml whose paths.rd points to that folder and paths.output to another
output folder (e.g. output_test), so that the current results are kept.
Every write also writes SOURCE.txt (BERD file and price index used).
"""
import argparse
import shutil
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RD_DIR = HERE.parent / "input" / "R&D"
BERD_56S = HERE / "BERD_56S_non_additive_TWINRD_dec2026.csv"
DEFLATOR = HERE / "WorldBank_GDPDeflator_1995-2025.csv"
REF_YEAR = 2020
COL_V, COL_Q = "rd_value_M€", "rd_value_volume_M€"
KEY = ["year", "country_code", "nace_code"]
_args = argparse.ArgumentParser(description="Builds the R&D files of KnowStocks_calc (see the docstring).")
_args.add_argument("write", nargs="?", choices=["write"], help="write the files (default: comparison only)")
_args.add_argument("--berd", type=Path, default=BERD_56S, help="BERD 56S file in value (default: the file of this folder)")
_args.add_argument("--out", type=Path, default=RD_DIR, help="output folder (default: input/R&D)")
_a = _args.parse_args()
WRITE = _a.write == "write"
BERD_56S = _a.berd.resolve()
OUT_DIR = _a.out if _a.out.is_absolute() else (HERE.parent / _a.out)
print(f"BERD file: {BERD_56S}\noutput folder: {OUT_DIR.resolve()}")


def nace_code(code: str) -> str:
    """C10TC12 -> C10_C12 (the other codes are kept: C20, G4791, J62...)."""
    return re.sub(r"^([A-Z])(\d+)T[A-Z]?(\d+)$", r"\1\2_\1\3", code)


# ---- price index -------------------------------------------------------------------------------------------------------
defl = pd.read_csv(DEFLATOR)
d = defl.pivot(index="country_code", columns="year", values="gdp_deflator")
if REF_YEAR not in d.columns or d[REF_YEAR].isna().any():
    raise SystemExit(f"deflator missing in {REF_YEAR} for {sorted(d.index[d.get(REF_YEAR).isna()])}")
pi = d.div(d[REF_YEAR], axis=0).stack().rename("pi")          # (country_code, year) -> index, 2020 = 1
pi.index.names = ["country_code", "year"]

# ---- c_s files (56 sectors) ----------------------------------------------------------------------------------------------
raw = pd.read_csv(BERD_56S, encoding="utf-8-sig")
rdv = raw.rename(columns={"YEAR": "year", "COUNTRYCODE": "country_code", "NACECODE": "nace_code", raw.columns[3]: COL_V})
rdv["nace_code"] = rdv["nace_code"].map(nace_code)
assert not rdv.duplicated(KEY).any(), "duplicated (year, country, sector) keys"
assert rdv[COL_V].notna().all() and (rdv[COL_V] >= 0).all(), "missing or negative values"

idx = pd.MultiIndex.from_frame(rdv[["country_code", "year"]])
p = pi.reindex(idx).to_numpy()
missing = sorted(set(map(tuple, rdv.loc[np.isnan(p), ["country_code", "year"]].drop_duplicates().to_numpy())))
if missing:
    raise SystemExit(f"no deflator for {missing}")
rdq = rdv[KEY].copy()
rdq[COL_Q] = rdv[COL_V].to_numpy() / p
print(f"c_s: {rdv['country_code'].nunique()} countries, {rdv['nace_code'].nunique()} sectors, "
      f"{rdv['year'].min()}-{rdv['year'].max()}, {len(rdv)} rows")

# ---- c_s_t volume file ---------------------------------------------------------------------------------------------------
tv = pd.read_csv(RD_DIR / "RDV_c_s_t.csv")
year_cols = [c for c in tv.columns if c != "VAR"]
country = tv["VAR"].str.split("_").str[1]
factor = pd.DataFrame({c: pi.reindex(pd.MultiIndex.from_arrays([country, np.full(len(tv), int(c[:4]))])).to_numpy()
                       for c in year_cols})
no_defl = factor.isna().to_numpy() & (tv[year_cols].fillna(0).to_numpy() != 0)   # rows without deflator must be empty
if no_defl.any():                                                              # (the file has empty "RW" rows)
    raise SystemExit(f"no deflator for some c_s_t countries: {sorted(country[no_defl.any(axis=1)].unique())}")
tq = tv.copy()
tq[year_cols] = tv[year_cols].to_numpy() / factor.fillna(1.0).to_numpy()
tq["VAR"] = tq["VAR"].str.replace(r"^RDV_", "RDQ_", regex=True)
print(f"c_s_t: {country.nunique()} countries, {len(tv)} rows, {year_cols[0][:4]}-{year_cols[-1][:4]}")


# ---- comparison with the existing files ----------------------------------------------------------------------------------
def compare_cs(new: pd.DataFrame, file: str, sep: str, col: str) -> None:
    path = RD_DIR / file
    if not path.exists():
        print(f"  {file}: no existing file")
        return
    old = pd.read_csv(path, sep=sep)
    m = new.merge(old, on=KEY, how="outer", suffixes=("_new", "_old"), indicator=True)
    a, b = m[col + "_new"], m[col + "_old"]
    rel = ((a - b).abs() / b.abs().where(b.abs() > 0)).groupby(m["country_code"]).max()
    print(f"  {file}: rows {m['_merge'].value_counts().to_dict()}; max relative change by country (>0.01%):")
    print("   ", {c: f"{r:.2%}" for c, r in rel.items() if r > 1e-4} or "none")
    zero_old = m[(b == 0) & (a > 0)].groupby("country_code")["year"].agg(lambda s: f"{s.min()}-{s.max()}")
    if len(zero_old):
        print("    volume 0 in the existing file, positive now:", zero_old.to_dict())


compare_cs(rdv, "RDV_c_s.csv", ",", COL_V)
compare_cs(rdq, "RDQ_c_s.csv", ";", COL_Q)
old_t = RD_DIR / "RDQ_c_s_t.csv"
if old_t.exists():
    o = pd.read_csv(old_t).set_index("VAR").reindex(tq["VAR"])[year_cols].to_numpy()
    n = tq.set_index("VAR")[year_cols].to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.where(np.abs(o) > 0, np.abs(n - o) / np.abs(o), 0.0)
    by_c = pd.Series(np.nan_to_num(rel).max(axis=1), index=country).groupby(level=0).max()
    print("  RDQ_c_s_t.csv: max relative change by country (>0.01%):",
          {c: f"{r:.2%}" for c, r in by_c.items() if r > 1e-4} or "none")

# ---- write ---------------------------------------------------------------------------------------------------------------
if WRITE:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rdv[KEY + [COL_V]].to_csv(OUT_DIR / "RDV_c_s.csv", sep=",", index=False, encoding="utf-8")
    rdq.to_csv(OUT_DIR / "RDQ_c_s.csv", sep=";", index=False, encoding="utf-8")
    tq.to_csv(OUT_DIR / "RDQ_c_s_t.csv", index=False, encoding="utf-8")
    written = ["RDV_c_s.csv", "RDQ_c_s.csv", "RDQ_c_s_t.csv"]
    if OUT_DIR.resolve() != RD_DIR.resolve():                    # other version: same technology and code files
        for f in ("RDV_c_s_t.csv", "RD_codes_definitions.xlsx"):
            if (RD_DIR / f).exists():
                shutil.copy2(RD_DIR / f, OUT_DIR / f)
                written.append(f)
    (OUT_DIR / "SOURCE.txt").write_text(f"BERD 56S file: {BERD_56S.name}\nprice index: {DEFLATOR.name} (base {REF_YEAR})\n",
                                       encoding="utf-8")
    written.append("SOURCE.txt")
    print(f"written: {', '.join(written)} in {OUT_DIR.resolve()}")
else:
    print("(comparison only, nothing written; add 'write' to write the files)")
