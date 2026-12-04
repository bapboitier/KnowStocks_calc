"""Correspondence tables (mapping/<BASE>/) and their consistency checks.

For each database, three tables bring the data to the same classification:
  base_to_common.xlsx   native classification of the database -> working classification (read by mario for the MRIO bases)
  rd_to_common.xlsx     NACE codes / countries of the R&D file  -> the SAME working classification
  common_to_final.xlsx  working classification -> common sectors of all the databases (_agg files)
The target sectors of base_to_common and rd_to_common must be identical: a target present on one side only sets the
corresponding R&D to zero. check_mapping() reports such differences.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

# file names inside mapping/<BASE>/ (the column names inside the files are those of the original ENTICE files)
FILES = {
    "base_to_common": "base_to_common.xlsx",
    "rd_to_common": "rd_to_common.xlsx",
    "common_to_final": "common_to_final.xlsx",
}
EXTRA_FILES = {   # files specific to one database
    "GTAP": {"base_to_common_pre2007": "base_to_common_pre2007.xlsx"},
    "CAPITAL": {"kbar_to_common": "kbar_to_common.xlsx", "product_to_industry": "product_to_industry.xlsx",
                "iso3_to_iso2": "iso3_to_iso2.xlsx"},
}
# (sheet, source column, target column) of base_to_common for the non-MRIO bases
NON_MRIO_COLUMNS = {
    "FDI": {"Region": ("gtap_region", "aggregation"), "Sector": ("gtap_sector", "aggregation_nace")},
    "Patents_Citation": {"Region": ("citation_region", "aggregation"), "Sector": ("citation_code", "aggregation_nace")},
}


def mapping_file(mapping_dir: Path, base: str, key: str) -> Path:
    name = FILES.get(key) or EXTRA_FILES.get(base, {}).get(key)
    if name is None:
        raise KeyError(f"no mapping file {key!r} for {base}")
    return Path(mapping_dir) / base / name


def load_mapping(path, sheet: str, key_col: str | int = 0, val_col: str | int = 1, dropna: bool = False) -> dict:
    """{source -> target} from one sheet; columns given by name or by position (values read as they are in the file)."""
    df = pd.read_excel(path, sheet_name=sheet, dtype=str)
    k = df.columns[key_col] if isinstance(key_col, int) else key_col
    v = df.columns[val_col] if isinstance(val_col, int) else val_col
    if dropna:
        df = df.dropna(subset=[k, v])
    return dict(zip(df[k], df[v]))


def load_final_mapping(mapping_dir: Path, base: str) -> dict:
    """common_to_final.xlsx, sheet Sector: columns 'Sector' (working classification) -> 'aggregation' (common sector)."""
    return load_mapping(mapping_file(mapping_dir, base, "common_to_final"), "Sector", "Sector", "aggregation")


def _clean(values) -> set[str]:
    return {str(v).strip() for v in values if isinstance(v, str) and v.strip()}


def _targets(path, sheet, base) -> set[str]:
    if base in NON_MRIO_COLUMNS:
        _, val = NON_MRIO_COLUMNS[base][sheet]
        return _clean(load_mapping(path, sheet, 0, val, dropna=True).values())
    return _clean(load_mapping(path, sheet, 0, 1, dropna=True).values())   # mario format: 1st column = source, 2nd = target


def check_mapping(mapping_dir: Path, base: str) -> dict[str, list[str]]:
    """Differences between the targets of base_to_common and rd_to_common.

    Returns {"sectors_base_only": [...], "sectors_rd_only": [...], "regions_base_only": [...], "regions_rd_only": [...]}:
      sectors_base_only : sectors of the database with no R&D (their R&D is set to 0)
      sectors_rd_only   : R&D sectors with no counterpart in the database (their R&D is lost)
      regions_base_only : regions of the database with no R&D (RW when every R&D country is a region of the database)
      regions_rd_only   : R&D regions with no counterpart in the database (their R&D is lost; a country that is not
                          a region of the database must be mapped to RW in rd_to_common)
    For CAPITAL, the sectors of the capital matrices (kbar_to_common) are checked as well."""
    rd = mapping_file(mapping_dir, base, "rd_to_common")
    rd_sec = _clean(load_mapping(rd, "Sector", dropna=True).values())
    rd_reg = _clean(load_mapping(rd, "Region", dropna=True).values())
    out = {}
    files = [("", mapping_file(mapping_dir, base, "base_to_common"))]
    if base == "GTAP":
        files.append(("_pre2007", mapping_file(mapping_dir, base, "base_to_common_pre2007")))
    for tag, f in files:
        b_sec, b_reg = _targets(f, "Sector", base), _targets(f, "Region", base)
        out[f"sectors_base_only{tag}"] = sorted(b_sec - rd_sec)
        out[f"sectors_rd_only{tag}"] = sorted(rd_sec - b_sec)
        out[f"regions_base_only{tag}"] = sorted(b_reg - rd_reg)
        out[f"regions_rd_only{tag}"] = sorted(rd_reg - b_reg)
    if base == "CAPITAL":
        kb = mapping_file(mapping_dir, base, "kbar_to_common")
        k_sec = _clean(load_mapping(kb, "Sector", "Item", "Aggregation", dropna=True).values())
        b_sec = _targets(mapping_file(mapping_dir, base, "base_to_common"), "Sector", base)
        out["sectors_kbar_not_in_base"] = sorted(k_sec - b_sec)
    return out
