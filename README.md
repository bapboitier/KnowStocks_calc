# KnowStocks_calc

Computes the knowledge stocks received by each country-sector through four channels, from R&D stocks and linkage data:

| Channel | Database(s) | Metrics |
|---|---|---|
| Intermediate consumption | EXIOBASE, FIGARO, OECD ICIO, GTAP | `rd_dir_CI`, `rd_embod_CI`, `rd_imp_CI`, `rd_tot_CI`, `z_CI` |
| Capital | EXIOBASE 3.8.2 + capital flows Kbar (`CAPITAL`) | `rd_dir_CAPITAL`, `rd_embod_CAPITAL`, `rd_embod_investment_CAPITAL` |
| Foreign direct investment | WTO/GTAP trilateral FDI (`FDI`) | `rd_dir_fdips` (outwards), `rd_dir_fdips_inwards` (inwards) |
| Patent citations | fractional citations (`Patents_Citation`) | `rd_dir_cit` |

For each database and year it writes origin × destination matrices and vectors, aggregates them to a common sector
classification, and builds the **knowledge panel** (knowledge received by each country-sector and year, split into four
origin blocks), which is the input of the estimation repository (ENTICE_estimation). The methods are described in
*Knowledge metrics calculations* (ENTICE WP3 T3.4).

## Repository layout

```
KnowStocks_calc/
│  config.yaml            settings of a run (the only file to edit)
│  pyproject.toml         dependencies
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
├─ mapping/<BASE>/        base_to_common.xlsx · rd_to_common.xlsx · common_to_final.xlsx (+ files specific to GTAP, CAPITAL)
├─ input/R&D/             R&D expenditure files (RDQ / RDV, c_s and c_s_t) and the code list
├─ input/raw/             raw databases, not tracked (see "Input data")
├─ output/                results, not tracked
├─ prep/                  building the R&D files from Eurostat PREDICT (run rarely)
├─ notebooks/             exploration and figures (they call the package)
├─ tests/                 automatic checks (pytest)
└─ tools/compare_outputs.py   comparison of two output folders (non-regression)
```

## Installation

Python 3.12 or 3.13. From the repository folder:

```
pip install -e .                 # the package and its dependencies
pip install -e ".[notebooks,dev]"  # optional: matplotlib / Jupyter, pytest
```

`mariopy` (MRIO databases) and `harpy3` (FDI file) are only needed by the step that computes the matrices.

## Configuration

Everything is set in `config.yaml` (comments in the file):

| Setting | Values |
|---|---|
| `base` | `EXIOBASE`, `FIGARO`, `OECD_ICIO`, `GTAP`, `CAPITAL`, `FDI`, `Patents_Citation` (one database per run) |
| `years` | `1995-2022`, `2015`, `[2010, 2015]`; years outside the coverage of the database are skipped with a warning |
| `metrics` | `ALL` or a list; a metric that does not exist for the base is an error |
| `steps` | `metrics`, `aggregate`, `panel` |
| `rd_unit`, `dimension`, `techs` | R&D in volume (SRDQ) or value (SRDV); `c_s` or `c_s_t` with the technologies |
| `exio_version`, `capital_exio_version` | EXIOBASE versions (3.11.2 for intermediate consumption, 3.8.2 with Kbar) |
| `capital_direct` | `flows` (`e_hat Kbar`, default) or `coefficients` (former version, for comparisons only) |
| `fdi_direction`, `fdi_exclude_domestic` | FDI metrics written; domestic positions in the inward metric |
| `output_type` | `matrix`, `vector` or both |
| `paths`, `raw_files` | folders and raw files, relative to `config.yaml` |

Coverage: EXIOBASE 1995–2022, FIGARO 2010–2022, OECD ICIO 1995–2022 (2025 edition), GTAP 1995–2022 (periods 2004, 2007, 2011, 2014,
2017, 2019, 2023), CAPITAL 1995–2020, FDI 1995–2022 (static weights), patent citations 1995–2022 (weights from the citing
cohorts 2012–2017 and 2018–2023 applied to the R&D stocks of every year, as in ENTICE_estimation); c_s_t R&D 2000–2021.

## Running

```
python -m knowledge_stocks                                   # everything as set in config.yaml
python -m knowledge_stocks --base FIGARO --years 2010-2022   # options override config.yaml
python -m knowledge_stocks --base CAPITAL --steps aggregate panel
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

## Input data

| Database | How to get it | Location (`raw_files` in config.yaml) |
|---|---|---|
| EXIOBASE, FIGARO | downloaded automatically by mario | `input/raw/data_<BASE>/` (temporary, deleted after each year) |
| CAPITAL | EXIOBASE (automatic) + Kbar, downloaded from Zenodo record 7073276 when missing | `input/raw/all_kbar/Kbar_exio_v3_8_2_<year>_cfc_pxi.mat` |
| OECD ICIO | manual (free, no registration; the OECD server refuses automated downloads): ICIO 2025 edition, extended version, zips `1995-2000_EXT`, `2001-2005_EXT`, `2006-2010_EXT`, `2011-2015_EXT`, `2016-2022_EXT` from https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html | `input/raw/data_OECD_ICIO/<period>/<year>.csv`, e.g. `1995-2000_EXT/1995.csv` |
| GTAP | proprietary (GTAP licence, not redistributable): the user copies the MRIO files of each period into the folder | `input/raw/V12APOW/V12APOW_MRIO_<period>/` with `<period>` = 2004, 2007, 2011, 2014, 2017, 2019, 2023 |
| FDI | manual: WTO trilateral FDI database, https://www.wto.org/english/res_e/reser_e/fdi_158_65.zip (unzip the `.har` file) | `input/raw/data_FDI/fdi_158_65.har` |
| Patent citations | not public: the data are available on request from the authors | `input/raw/data_Patents_Citation/Fractional_Citations_6_yearlyCohorts_Of_CitingFam_backward_2012-2023.prefiltered.csv` |

R&D files (`input/R&D/`): updated version of the TWINRD R&D data set (Seureco, 2025, Zenodo,
doi:10.5281/zenodo.15776918; the updated version will be available online soon). `RDQ_c_s.csv` (volume, constant
2020 prices) and `RDV_c_s.csv` (value), 1995–2022, built by
`prep/build_rd_files.py` (volumes re-based on 2020 by `prep/rebase_rd_volumes.py`); `RDQ_c_s_t.csv` / `RDV_c_s_t.csv`
by technology, 2000–2021, manufacturing and J62_J63 only.

## Outputs

```
output/matrices/<run>[/<tech>]/<BASE>/
    output_loop_<BASE>_<year>/   <metric>_<BASE>_<year>.csv           matrix, rows = origin, columns = destination
                                 vector_<metric>_<BASE>_<year>.csv    total received by each destination
                                 ..._agg.csv                          same, common sector classification
    output_loop_<BASE>/          exports_, imports_intermediate_, imports_final_demand_, production_<BASE>.csv (+ _agg)
output/know_panels/<run>[/<tech>]/panel_estimation_<BASE>.csv         knowledge panel (input of the estimations)
```

`<run>` is `SRDQ_c_s`, `SRDV_c_s`, `SRDQ_c_s_t`… The matrices follow the layout of ENTICE_estimation, so that the
estimation and trade-shock programs read them unchanged: set their matrix folder to `output/matrices/` and the
knowledge-panel folder to `output/know_panels/<run>/` of this repository. Every metric is oriented origin × destination
except `rd_dir_fdips` (rows = host country-sector, columns = investing country, no sector), which has no destination
sector and is therefore not in the knowledge panel (the FDI panel uses `rd_dir_fdips_inwards`).

## Correspondence tables (`mapping/<BASE>/`)

| File | Role |
|---|---|
| `base_to_common.xlsx` | native classification of the database -> working classification (read by mario: 1st column = source, 2nd = target) |
| `rd_to_common.xlsx` | NACE codes and countries of the R&D files -> the same working classification |
| `common_to_final.xlsx` | working classification -> sectors common to all the databases (`_agg` files) |
| GTAP: `base_to_common_pre2007.xlsx` | classification of the GTAP periods up to 2007 |
| CAPITAL: `kbar_to_common.xlsx`, `product_to_industry.xlsx`, `iso3_to_iso2.xlsx` | capital matrices Kbar |

The target sectors of `base_to_common` and `rd_to_common` must be identical: a target present on one side only sets the
corresponding R&D to zero. `python -m knowledge_stocks --check-mapping` lists the differences, and the tests fail on any
new one. `mapping/schema_mapping.svg` illustrates the process.

## Tests and comparison with former results

```
pytest                     # formulas on a small synthetic economy, settings, correspondence tables, aggregation, panel
python tools/compare_outputs.py <reference output folder> <new output folder>
```

To check that this repository reproduces ENTICE_estimation on a test year, run both on the same raw data and compare,
e.g. `ENTICE_estimation/output/matrices/SRDQ_c_s/EXIOBASE` with `output/matrices/SRDQ_c_s/EXIOBASE`. Expected
differences: `rd_dir_CAPITAL` (set `capital_direct: coefficients` to reproduce the former version) and the CAPITAL
metrics if ENTICE_estimation was run with another EXIOBASE version for CAPITAL (it used `VERSION_EXIO`, 3.11.2 by
default; set `capital_exio_version` accordingly).

## Changes with respect to ENTICE_estimation/code/know_calc_loop.ipynb

* `rd_dir_CAPITAL = e_hat Kbar` (R&D content of the capital flows, as the other metrics); the former version divided by
  the output of the user (`e_hat Kbar x_hat^-1`), which put output on both sides of the unit-cost regressions.
* CAPITAL uses EXIOBASE 3.8.2, the version of the capital matrices (setting `capital_exio_version`).
* Settings in `config.yaml` with checks (unknown metric or base -> error; years outside the coverage -> warning);
  steps 1–2 of `panel_setup.ipynb` (common aggregation, origin blocks) are part of this repository.
* The knowledge panel is written to `output/know_panels/<run>/` (formerly `output/results/<run>/know_panels/`).

## Known points

* Correspondence tables corrected on 30/11/2026 (results differ from ENTICE_estimation for EXIOBASE, FIGARO, CAPITAL,
  OECD ICIO and patent citations): R&D of CL, IL, SG (and TW for FIGARO) mapped to `RW` in EXIOBASE, FIGARO and CAPITAL
  (it was lost); Iceland kept as a region with its R&D in OECD ICIO and the citation data (`IS -> IS` in
  `rd_to_common`); United Kingdom `GB -> UK` in the citation data (British citations were dropped); "Other service
  activities (93)" -> `S+T` in the capital matrices (these flows were dropped). GTAP and FDI are unchanged.
* `--check-mapping` also lists the R&D countries that are not a region of the database (`regions_rd_only`): their
  R&D is lost, they must be mapped to `RW` in `rd_to_common`.
* Patent citations: the file distinguishes two cohorts of citing patent families (`time_cohort_citing_fam`: 2012–2017
  and 2018–2023, without overlap), which are summed: the citation weights are static (as in ENTICE_estimation).
  Weights by cohort were tested and dropped (level break in 2018, estimates identical to the static weights once the
  break is absorbed). The citations are first summed over the technology flags (Green, J-tag, digital), which the metric does not use. The data cover
  manufacturing sectors (and a few codes of F and J62) only.
* The figures notebooks (`notebooks/graphs_*.ipynb`) are copied from ENTICE_know_calc and ENTICE_estimation without
  changes: their paths must be adapted to `output/matrices/`.

## Authors, licence, acknowledgements

* Authors and how to cite: [AUTHORS.md](AUTHORS.md)
* Licence: PolyForm Noncommercial 1.0.0 for the code and the correspondence tables ([LICENSE](LICENSE)): free
  use, modification and sharing for non-commercial purposes (research, teaching, public bodies, non-profit
  organisations); commercial use requires a separate licence. The input data remain subject to the terms of their
  providers
* Funding (Horizon Europe, ENTICE, grant agreement No 101184775), data sources and software:
  [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md)
