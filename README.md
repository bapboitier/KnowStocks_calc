# KnowStocks_calc

KnowStocks_calc computes the **knowledge stocks received by each country and sector** from the R&D done in other
countries and sectors, through four channels of international linkages: intermediate trade, capital goods, foreign
direct investment (FDI) and patent citations. It was developed in the Horizon Europe project ENTICE (task 3.4) to
measure knowledge spillovers and estimate their effect on productivity.

For every channel, the knowledge received by a destination is the R&D stock of each origin weighted by the intensity
of the link between them (share of the inputs bought, of the capital goods used, of the FDI positions or of the patent
citations). The program writes origin × destination matrices for each database and year, maps them to a common
sector classification and builds a **knowledge panel**: knowledge received by each country-sector and year, split
into four origin blocks (same / other sector × same / other country).

| Channel | Database(s) | Metrics |
|---|---|---|
| Intermediate consumption | EXIOBASE 3.11.2, FIGARO, OECD ICIO (2025 edition), GTAP | `rd_dir_CI`, `rd_embod_CI`, `rd_imp_CI`, `rd_tot_CI`, `z_CI` |
| Capital | EXIOBASE 3.8.2 + capital flow matrices Kbar (`CAPITAL`) | `rd_dir_CAPITAL`, `rd_embod_CAPITAL`, `rd_embod_investment_CAPITAL` |
| Foreign direct investment | WTO trilateral FDI database (`FDI`) | `rd_dir_fdips_inwards` (inward), `rd_dir_fdips` (outward) |
| Patent citations | fractional citations between patent families (`Patents_Citation`) | `rd_dir_cit` |

Documentation:

* [docs/method.md](docs/method.md): R&D stocks, formulas of every metric, origin blocks, main choices;
* [docs/codes.md](docs/codes.md): codes and labels of the **technologies**, sectors (R&D files and common sectors of
  the outputs) and countries;
* *Knowledge metrics calculations* (ENTICE, WP3, task 3.4): full description of the methods.

## Repository layout

```
KnowStocks_calc/
│  config.yaml            settings of a run (the only file to edit)
│  pyproject.toml         package and dependencies
├─ knowledge_stocks/      the code (Python package)
│     config.py           reading and checking the settings
│     rd_stock.py         R&D flows -> stocks (perpetual inventory method)
│     mrio.py             intermediate-consumption metrics, trade and production tables
│     capital.py          capital metrics (Kbar)
│     fdi.py              FDI metrics
│     citation.py         patent-citation metric
│     mapping.py          correspondence tables and their consistency check
│     pipeline.py         step "metrics": loop over the years
│     aggregate.py        step "aggregate": common sector classification (_agg files)
│     blocks.py           step "panel": four origin blocks, knowledge panel
│     io.py               writing / reading the matrices
│     __main__.py         command line
├─ mapping/<BASE>/        correspondence tables of each database (see below)
├─ input/R&D/             R&D expenditure files and the definitions of their codes
├─ input/raw/             raw databases, not tracked by git (see "Input data")
├─ output/                results, not tracked by git
├─ docs/                  method and code lists
├─ prep_RD_files/         scripts used to build the R&D files (kept for documentation, see "Input data")
├─ notebooks/             step-by-step example and figures
├─ tests/                 automatic checks (pytest)
└─ tools/compare_outputs.py   comparison of two output folders
```

## Installation

Python 3.12 or 3.13. From the repository folder:

```
pip install -e .                   # the package and its dependencies
pip install -e ".[notebooks,dev]"  # optional: matplotlib / Jupyter, pytest
```

`mariopy` (reading the MRIO databases) and `harpy3` (reading the FDI file) are only used by the step that computes the
matrices.

## Input data

The R&D files and the correspondence tables are in the repository. The linkage databases are not (size, licences):
put them in `input/raw/` as follows (paths set by `raw_files` in `config.yaml`).

| Database | How to get it | Location |
|---|---|---|
| EXIOBASE, FIGARO | downloaded automatically by mario | `input/raw/data_<BASE>/` (temporary, deleted after each year) |
| CAPITAL | EXIOBASE 3.8.2 (automatic) + Kbar, downloaded automatically from Zenodo record 7073276 when missing | `input/raw/all_kbar/Kbar_exio_v3_8_2_<year>_cfc_pxi.mat` |
| OECD ICIO | manual (free; the OECD server refuses automated downloads): 2025 edition, extended version, zips `1995-2000_EXT`, `2001-2005_EXT`, `2006-2010_EXT`, `2011-2015_EXT`, `2016-2022_EXT` from https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html, each unzipped in its own folder | `input/raw/data_OECD_ICIO/<period>/<year>.csv`, e.g. `1995-2000_EXT/1995.csv` |
| GTAP | proprietary (GTAP licence, not redistributable): copy the GTAP-Power MRIO files of each period (`GSDF.csv`, `GSDFEMI.csv`, `GSDFNRG.csv`, `GSDFSRCxDST.csv`, `GSDFXTAX.csv`) | `input/raw/data_GTAP/V12APOW_MRIO_<period>/`, `<period>` = 2004, 2007, 2011, 2014, 2017, 2019, 2023 |
| FDI | manual: WTO trilateral FDI database, https://www.wto.org/english/res_e/reser_e/fdi_158_65.zip (unzip the `.har` file) | `input/raw/data_FDI/fdi_158_65.har` |
| Patent citations | TWINRD D2.1 knowledge-flow indicators (UNU-MERIT, 2025, CC BY 4.0), file `Fractional_Citations_6_yearlyCohorts_Of_CitingFam.zip`, downloaded automatically from Zenodo record 15796025 when missing (https://zenodo.org/records/15796025); read directly from the zip and filtered by the program (see below) | `input/raw/data_Patents_Citation/Fractional_Citations_6_yearlyCohorts_Of_CitingFam.zip` |

Patent citations: when reading the zip, `knowledge_stocks/citation.py` keeps the cohorts of citing patent families
2012–2017 and 2018–2023, and drops the records with an invalid country code (`97`) or at least one `NtAv` (not
available) value; the citations are then summed over the technology flags and the two cohorts.

R&D files (`input/R&D/`), from an updated version of the TWINRD R&D data set (Seureco, 2025, Zenodo,
doi:10.5281/zenodo.15776918; the updated version will be available online soon):

| File | Content |
|---|---|
| `RDQ_c_s.csv`, `RDV_c_s.csv` | R&D expenditure by country and NACE sector, 1995–2022, in volume (constant 2020 prices) and value (current prices), M€ |
| `RDQ_c_s_t.csv`, `RDV_c_s_t.csv` | same by technology, 2000–2021, manufacturing sectors and J62_J63 |
| `RD_codes_definitions.xlsx` | definitions of the country, sector and technology codes (listed in [docs/codes.md](docs/codes.md)) |

`RDV_c_s.csv` is the 56-sector BERD file of the TWINRD data (Eurostat PREDICT, completed), December 2026 version
(corrected and extended; "non-additive" completion, the closest to the raw data), `BERD_56S_non_additive_TWINRD_dec2026.csv`, with its sector
codes recoded (`C10TC12` -> `C10_C12`). The previous version (November 2026) is kept locally in `input/R&D_nov26/`
(not tracked by git). `prep_RD_files/build_rd_files.py` makes `RDV_c_s.csv`, `RDQ_c_s.csv` and `RDQ_c_s_t.csv` (volumes = values
divided by the price index below); run it from the repository folder with `python prep_RD_files/build_rd_files.py`
(comparison with the existing files) or `... write`. The BERD files are not redistributed (they are ignored by git):
put them in `prep_RD_files/` to run the script.

Price index of the volumes: GDP deflator of each country, in national currency, re-based to 2020 = 1, from
`prep_RD_files/WorldBank_GDPDeflator_1995-2025.csv` (columns `country_code, year, gdp_deflator, source`; values as published, base
year varying by country). Sources:

* `WB_WDI`: World Bank, World Development Indicators, *GDP deflator (base year varies by country)*, indicator
  `NY.GDP.DEFL.ZS`, last updated 11 November 2026, https://data.worldbank.org/indicator/NY.GDP.DEFL.ZS (CC BY 4.0):
  the 44 countries of the R&D data except Taiwan, 1995–2025;
* `IMF_WEO`: International Monetary Fund, World Economic Outlook database (dataset IMF.RES:WEO, version 9.0.0),
  *Gross domestic product (GDP), Price deflator, Index*, series `TWN.NGDP_D.A`, extracted on 4 December 2026,
  https://data.imf.org: Taiwan (not covered by the World Bank), 1995–2025 (base 2021 = 100; the latest years may be
  IMF estimates).

Coverage of the databases: EXIOBASE 1995–2022, FIGARO 2010–2022, OECD ICIO 1995–2022, GTAP 1995–2022 (nearest of the
seven periods), CAPITAL 1995–2020, FDI and patent citations 1995–2022 (static weights applied to the R&D stocks of
each year).

## Configuration

Everything is set in `config.yaml` (comments in the file). Main settings:

| Setting | Values |
|---|---|
| `base` | `EXIOBASE`, `FIGARO`, `OECD_ICIO`, `GTAP`, `CAPITAL`, `FDI`, `Patents_Citation` (one database per run) |
| `years` | `1995-2022`, `2015` or `[2010, 2015]`; years outside the coverage of the database are skipped with a warning |
| `metrics` | `ALL` or a list; a metric that does not exist for the database is an error |
| `steps` | `metrics`, `aggregate`, `panel` |
| `rd_unit` | `volume` (constant 2020 prices, runs `SRDQ_...`) or `value` (current prices, runs `SRDV_...`) |
| `dimension`, `techs` | `c_s` (total R&D) or `c_s_t` (R&D of the technologies listed in `techs`, codes in [docs/codes.md](docs/codes.md)) |
| `exio_version`, `capital_exio_version` | EXIOBASE versions: 3.11.2 for intermediate consumption, 3.8.2 with Kbar |
| `fdi_direction`, `fdi_exclude_domestic` | FDI metrics computed; domestic positions in the inward metric |
| `output_type` | `matrix`, `vector` or both |
| `paths`, `raw_files` | folders and raw files, relative to `config.yaml` |

## Running

```
python -m knowledge_stocks                                   # everything as set in config.yaml
python -m knowledge_stocks --base FIGARO --years 2010-2022   # options override config.yaml
python -m knowledge_stocks --base CAPITAL --steps aggregate panel
python -m knowledge_stocks --base EXIOBASE --dimension c_s_t --techs TJ11 "TG*"
python -m knowledge_stocks --base OECD_ICIO --years 2019 --output output_test   # write to another folder
python -m knowledge_stocks --check-mapping                   # consistency of the correspondence tables
python -m knowledge_stocks --help
```

From Python or a notebook:

```python
from knowledge_stocks import load_config, run
cfg = load_config(base="EXIOBASE", years=2015)
results = run(cfg)        # {"metrics": {year: {metric: DataFrame}}, "aggregate": n_files, "panel": {...}}
```

`notebooks/run_example.ipynb` goes through one year step by step.

## Outputs

```
output/matrices/<run>[/<tech>]/<BASE>/
    output_loop_<BASE>_<year>/   <metric>_<BASE>_<year>.csv           matrix, rows = origin, columns = destination
                                 vector_<metric>_<BASE>_<year>.csv    total received by each destination
                                 ..._agg.csv                          same, in the common sectors
    output_loop_<BASE>/          exports_, imports_intermediate_, imports_final_demand_, production_<BASE>.csv (+ _agg)
output/know_panels/<run>[/<tech>]/panel_estimation_<BASE>.csv         knowledge panel
```

`<run>` is `SRDQ_c_s`, `SRDV_c_s`, `SRDQ_c_s_t`… (R&D unit and dimension) and `<tech>` the technology entry. The CSV
files use `;` as separator; the matrices have (Region, Level, Item) or (Region, Sector) on both axes. Every metric is
oriented origin × destination, except `rd_dir_fdips` (rows = host country-sector, columns = investing country), which
has no destination sector and is therefore not in the knowledge panel.

The knowledge panel has one row per (Region, Sector, year) in the common sectors, with the four origin blocks of each
metric (`rd_same_sector_same_country_<metric>`, …, see [docs/method.md](docs/method.md)) and, for the MRIO
databases, exports, imports and production.

## Correspondence tables (`mapping/<BASE>/`)

| File | Role |
|---|---|
| `base_to_common.xlsx` | native classification of the database -> working classification (for the MRIO databases, read by mario: 1st column = source, 2nd = target) |
| `rd_to_common.xlsx` | sectors and countries of the R&D files -> the same working classification |
| `common_to_final.xlsx` | working classification -> sectors common to all the databases (`_agg` files) |
| GTAP: `base_to_common_pre2007.xlsx` | classification of the GTAP periods 2004 and 2007 |
| CAPITAL: `kbar_to_common.xlsx`, `product_to_industry.xlsx`, `iso3_to_iso2.xlsx` | capital matrices Kbar |

The target sectors and regions of `base_to_common` and `rd_to_common` must be identical: a target present on one
side only sets the corresponding R&D to zero. `python -m knowledge_stocks --check-mapping` lists the differences and
the R&D countries that are not a region of the database (to be mapped to `RW`); the tests fail on any new difference.
`mapping/schema_mapping.svg` illustrates the process.

## Tests

```
pytest                                                   # formulas on a small synthetic economy, settings,
                                                         # correspondence tables, aggregation, panel
python tools/compare_outputs.py <folder A> <folder B>    # largest differences between two output folders
```

`compare_outputs.py` is useful to check that a change in the code or the settings gives the expected results, e.g.
by comparing a saved copy of `output/matrices/SRDQ_c_s/EXIOBASE` with a new run written with `--output`.

## Notebooks

| Notebook | Content |
|---|---|
| `run_example.ipynb` | one database and one year, step by step |
| `graphs_output_general.ipynb` | origins of the knowledge received by a country-sector, compared across databases, channels and runs (flow diagrams, stacked shares) |
| `graphs_mrio_decomposition.ipynb` | same figures for one run, saved in `output/graphs/` |

The figure notebooks read the matrices of `output/matrices/` (run the `metrics` step first).

## Authors, licence, acknowledgements

* Authors and how to cite: [AUTHORS.md](AUTHORS.md)
* Licence: PolyForm Noncommercial 1.0.0 for the code and the correspondence tables ([LICENSE](LICENSE)): free
  use, modification and sharing for non-commercial purposes (research, teaching, public bodies, non-profit
  organisations); commercial use requires a separate licence. The input data remain subject to the terms of their
  providers.
* Funding (Horizon Europe, ENTICE, grant agreement No 101184775), data sources and software:
  [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md)
