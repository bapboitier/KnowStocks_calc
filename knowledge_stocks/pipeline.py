"""Step 'metrics': R&D stocks x linkage data -> knowledge matrices for every year of the run."""
from __future__ import annotations

import pandas as pd

from . import capital, citation, fdi, mrio
from .io import save_metrics
from .mapping import NON_MRIO_COLUMNS, load_mapping, mapping_file
from .rd_stock import compute_rd_stock


def _store(output: dict, year: int, label, metrics: dict):
    if label is None:
        output[year] = metrics
    else:
        output.setdefault(year, {})[label] = metrics


def _tag(label) -> str:
    return "" if label is None else f" [{label}]"


def compute_stocks(cfg) -> dict:
    """{technology label (None in c_s): (flows, stocks)} in the working classification of cfg.base."""
    rd_map = mapping_file(cfg.paths["mapping"], cfg.base, "rd_to_common")
    return {label: compute_rd_stock(cfg, rd_map, tech=None if label is None else cfg.techs[label])
            for label in cfg.tech_labels}


def run_metrics(cfg, save: bool = True) -> dict:
    """Computes the metrics of cfg.metrics for cfg.base and cfg.years. Returns {year: {metric: DataFrame}}
    ({year: {technology: {metric: DataFrame}}} in c_s_t) and writes the CSV files if save=True."""
    base, mp = cfg.base, cfg.paths["mapping"]
    for w in cfg.warnings:
        print(f"  [warning] {w}")

    stocks = compute_stocks(cfg)
    available = set.intersection(*[set(s.index) for _, s in stocks.values()])
    years = [y for y in cfg.years if y in available]
    if len(years) < len(cfg.years):
        print(f"  [warning] years without R&D stock (skipped): {sorted(set(cfg.years) - set(years))}")
    print(f"{base} | {cfg.run_root} | years {years[0]}-{years[-1]} | metrics {cfg.metrics}")

    output = {}

    def write(metrics, year, label):
        _store(output, year, label, metrics)
        if save:
            save_metrics(metrics, cfg.year_dir(year, label), base, year, cfg.output_type)

    if base == "FDI":
        cols = NON_MRIO_COLUMNS["FDI"]
        f = mapping_file(mp, base, "base_to_common")
        positions = fdi.load_fdi_positions(cfg.raw("fdi"), load_mapping(f, "Region", *cols["Region"]),
                                           load_mapping(f, "Sector", *cols["Sector"]))
        direction = {"rd_dir_fdips": "outwards", "rd_dir_fdips_inwards": "inwards"}
        wanted = {direction[m] for m in cfg.metrics}
        direction = "both" if len(wanted) == 2 else wanted.pop()
        for year in years:
            for label, (_, stock) in stocks.items():
                write(fdi.metric_fdi_for_year(positions, stock, year, direction, cfg.fdi_exclude_domestic), year, label)
            print(f"  FDI {year}: done")

    elif base == "Patents_Citation":
        cols = NON_MRIO_COLUMNS["Patents_Citation"]
        f = mapping_file(mp, base, "base_to_common")
        dict_sec, dict_reg = load_mapping(f, "Sector", *cols["Sector"]), load_mapping(f, "Region", *cols["Region"])
        raw = citation.read_citations(cfg.raw("citations"))
        static = citation.citation_shares(raw, dict_sec, dict_reg, years[0])   # static weights: computed once
        for year in years:
            shares = static.copy()
            shares.index = shares.index.set_levels([year], level="Year")
            for label, (_, stock) in stocks.items():
                write(citation.metric_citation_for_year(shares, stock, year), year, label)
            print(f"  {base} {year}: done")

    else:   # MRIO bases, CAPITAL included
        agg = mapping_file(mp, base, "base_to_common")
        cap_files = {k: mapping_file(mp, "CAPITAL", k) for k in ("kbar_to_common", "product_to_industry", "iso3_to_iso2")}
        wanted_mrio = [m for m in cfg.metrics if m in mrio.MRIO_METRICS]
        wanted_cap = [m for m in cfg.metrics if m in capital.CAPITAL_METRICS]
        trade = mrio.TradeTables()

        for year in years:
            if base == "GTAP":
                period = mrio.gtap_period(year)
                db = mrio.parse_gtap_for_year(cfg, period, agg, mapping_file(mp, base, "base_to_common_pre2007"))
                print(f"  GTAP {year} (period {period}): parsed")
            else:
                mrio_base = "EXIOBASE" if base == "CAPITAL" else base
                version = cfg.capital_exio_version if base == "CAPITAL" else cfg.exio_version
                db = mrio.parse_mrio_for_year(cfg, mrio_base, year, agg, version=version)
                print(f"  {base} {year}: parsed")

            if save:
                trade.add(mrio.trade_and_production(db), year)
            kbar = capital.load_kbar_for_year(cfg, year, cap_files) if wanted_cap else None
            shared = {}   # matrices independent of the R&D stock (Leontief inverses), reused by every technology
            first = next(iter(stocks))

            for label, (df_rd, stock) in stocks.items():
                rd_ext, units = mrio.build_rd_extensions(stock, df_rd, year, db.E.columns, db.units["Satellite account"])
                ext = db.add_extensions(io=rd_ext, matrix="E", units=units, inplace=False)
                needs_w = {"rd_embod_CI", "rd_imp_CI", "rd_tot_CI"} & set(wanted_mrio) or \
                    "rd_embod_investment_CAPITAL" in wanted_cap
                if needs_w and "w" not in shared:
                    shared["w"] = ext.w
                metrics = mrio.compute_mrio_metrics(ext, wanted_mrio, w=shared.get("w")) if wanted_mrio else {}
                if label != first:
                    metrics.pop("z_CI", None)   # Z does not depend on the technology: written once
                if wanted_cap:
                    metrics.update(capital.compute_capital_metrics(db, ext, kbar, wanted_cap, cache=shared))
                write(metrics, year, label)
                print(f"  {base} {year}{_tag(label)}: {list(metrics)}")

            del db
            if base in ("EXIOBASE", "FIGARO", "CAPITAL"):
                mrio.remove_folder(cfg.raw("download"))
            if save and trade:
                # written after every year (years already in the files are replaced, the others kept): a run stopped
                # by an error keeps the trade / production tables of the years already done
                for label in stocks:   # same tables in every technology folder
                    trade.write(cfg.trade_dir(label), base)

    print("metrics: done")
    return output
