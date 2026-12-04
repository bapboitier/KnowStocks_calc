# Method

This page summarises what KnowStocks_calc computes. The methods are described in full in *Knowledge metrics
calculations* (ENTICE, WP3, task 3.4); the formulas below are those of the code (docstrings of `knowledge_stocks/`).

## 1. Principle

A country-sector benefits from the R&D done elsewhere through its links with the places where that R&D was done. For
every channel, the knowledge received by a destination is the R&D stock of each origin weighted by the intensity of
the link between the two:

    knowledge received by d = sum over origins o of  S(o) x weight(o -> d)

where `S(o)` is the R&D stock of the origin country-sector `o`. The result of each metric is a matrix with one row
per origin and one column per destination (country x sector). Its column totals are the knowledge received by each
destination. All metrics are in the unit of the R&D stock: millions of euros, at constant 2020 prices (`rd_unit: volume`,
runs `SRDQ_...`) or at current prices (`rd_unit: value`, runs `SRDV_...`).

## 2. R&D stocks

R&D expenditure flows `F` (files `input/R&D/`, by country and NACE sector, optionally by technology) are turned into
stocks by the perpetual inventory method, with a depreciation rate `dep` = 15 %:

    S(y0) = F(y0) / (dep + g)        g = average growth rate of F between y0 and yn, bounded to [0, 10 %]
    S(t)  = (1 - dep) S(t-1) + F(t)

The stocks are then mapped to the working classification of each database (`mapping/<BASE>/rd_to_common.xlsx`). The
R&D intensity of a producer is `e = S / x`, its R&D stock per unit of output `x`.

## 3. Channels and metrics

Notation: `Z` intermediate flows (rows = supplier, columns = user), `x` output, `A = Z x_hat^-1` technical
coefficients, `L = (I - A)^-1` Leontief inverse, `e_hat` diagonal matrix of R&D intensities.

### Intermediate consumption (EXIOBASE, FIGARO, OECD ICIO, GTAP)

| Metric | Formula | Meaning |
|---|---|---|
| `rd_dir_CI` | `e_hat Z` | R&D contained in the intermediate inputs bought from each supplier (direct) |
| `rd_embod_CI` | `e_hat L Z` | R&D of the whole upstream supply chain of the inputs; rows = country-sector where the R&D was done |
| `rd_imp_CI` | `e_hat L Z_imp` | same, imported inputs only (flows within a country set to zero) |
| `rd_tot_CI` | `diag(e L) Z` | same totals as `rd_embod_CI`, with rows = direct supplier of the flow (for trade-shock calculations) |
| `z_CI` | `Z` | intermediate flows themselves |

### Capital (EXIOBASE 3.8.2 and capital flow matrices Kbar)

`Kbar` gives the capital goods produced by sector `i` and used up (consumption of fixed capital) by sector `j`;
`K = Kbar x_hat^-1` are the capital coefficients.

| Metric | Formula | Meaning |
|---|---|---|
| `rd_dir_CAPITAL` | `e_hat Kbar` | R&D contained in the capital goods used up (direct) |
| `rd_embod_CAPITAL` | `e_hat (I - A - K)^-1 Kbar` | capital treated as an input: R&D of the intermediate and capital supply chains |
| `rd_embod_investment_CAPITAL` | `e_hat (I - A)^-1 Kbar` | R&D of the intermediate supply chains of the capital goods only |

### Foreign direct investment (WTO trilateral FDI database)

Bilateral FDI positions by investing country `c`, host country `h` and host sector `s` (one cross-section: the
weights are static, only the R&D stocks change over time).

| Metric | Formula | Meaning |
|---|---|---|
| `rd_dir_fdips_inwards` | `S(c, s) x FDI(c -> h, s) / sum_h' FDI(c -> h', s)` | inward: the investor transfers the R&D of the same sector `s` to its affiliates; rows = investor (c, s), columns = host (h, s) |
| `rd_dir_fdips` | `S(h, s) x FDI(c -> h, s) / sum_(h', s') FDI(c -> h', s')` | outward: the investor receives the R&D of the places where it invests; rows = host (h, s), columns = investing country (no sector) |

Domestic positions (`c = h`) are excluded from the inward metric (`fdi_exclude_domestic: true`). As the outward metric
has no destination sector, it is not in the knowledge panel.

### Patent citations

Fractional citations between patent families of country-sectors (manufacturing only), summed over the citing
cohorts 2012–2017 and 2018–2023 (static weights):

| Metric | Formula | Meaning |
|---|---|---|
| `rd_dir_cit` | `S(cited) x Cit(citing -> cited) / sum Cit(citing -> .)` | the citing country-sector receives the R&D of the country-sectors it cites, in proportion to its citations |

## 4. From matrices to the knowledge panel

1. **metrics**: one matrix (and one vector of column totals) per metric and year, in the working classification of
   the database.
2. **aggregate**: the matrices and vectors are mapped to the 33 common sectors of all the databases
   (`mapping/<BASE>/common_to_final.xlsx`, files `_agg`). See [codes.md](codes.md).
3. **panel**: the knowledge received by each destination (country, sector, year) is split into four origin blocks,
   which add up to the total received:

| Column | Origin of the knowledge |
|---|---|
| `rd_same_sector_same_country_<metric>` | same sector, same country |
| `rd_same_sector_diff_country_<metric>` | same sector, other countries |
| `rd_diff_sector_same_country_<metric>` | other sectors, same country |
| `rd_diff_sector_diff_country_<metric>` | other sectors, other countries |

The panel covers `rd_dir_CI` and `rd_embod_CI` (MRIO bases), the three CAPITAL metrics, `rd_dir_fdips_inwards` and
`rd_dir_cit`. For the MRIO bases it also contains exports, intermediate imports, final-demand imports (by country)
and production.

## 5. Choices worth knowing

* **Correspondence tables.** The sectors and countries of the R&D data and of each database are mapped to the same
  working classification. A target present on one side only would set the corresponding R&D to zero:
  `python -m knowledge_stocks --check-mapping` lists such differences, and the R&D countries that are not a region of
  the database (they must be mapped to `RW`, see [codes.md](codes.md)).
* **GTAP periods.** GTAP is available for 2004, 2007, 2011, 2014, 2017, 2019 and 2023; every year uses the nearest
  period (the earlier one in case of a tie), with the R&D stocks of the year itself.
* **OECD ICIO.** 2025 edition, extended version, 1995–2022 (five period files).
* **CAPITAL.** The capital flow matrices Kbar are only published for EXIOBASE 3.8.2 (1995–2020); the CAPITAL metrics
  therefore use that version of EXIOBASE, and the intermediate-consumption metrics the more recent 3.11.2.
* **Technologies.** With `dimension: c_s_t`, the R&D stocks of one technology (or group of technologies) replace the
  total R&D stocks; the files by technology cover manufacturing and J62_J63, 2000–2021.
