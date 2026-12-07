# Acknowledgements

## Funding

This work has received funding from the European Union's Horizon Europe research and innovation programme under
grant agreement No 101184775 (ENTICE — ENhanced understanding of Trade Impacts on Climate, industries, and the
Environment). Views and opinions expressed are those of the author(s) only and do not necessarily reflect those of the
European Union or of the European Climate, Infrastructure and Environment Executive Agency (CINEA). Neither the
European Union nor the granting authority can be held responsible for them.

We thank the ENTICE partners for their comments.

## Data

The programs read the following data, which are not distributed with this repository (except the R&D files of
`input/R&D/`, distributed under CC BY 4.0 as the TWINRD data set they update) and remain subject to the terms of
their providers:

| Data | Use | Reference |
|---|---|---|
| EXIOBASE 3 (3.11.2; 3.8.2 with the capital matrices) | intermediate-consumption and capital metrics | Stadler, K. et al. (2018). EXIOBASE 3: Developing a time series of detailed environmentally extended multi-regional input-output tables. *Journal of Industrial Ecology*, 22(3), 502–515. |
| Capital use matrices Kbar, EXIOBASE 3.8.2 | capital metrics | Wood, R. and Södersten, C.-J. (2021). Capital use matrices, version 3.8.2. Zenodo, doi:10.5281/zenodo.7073276; Södersten, C.-J. H., Wood, R. and Hertwich, E. G. (2018). Endogenizing capital in MRIO models: the implications for consumption-based accounting. *Environmental Science & Technology*, 52(22), 13250–13259; Södersten, C.-J., Wood, R. and Wiedmann, T. (2020). The capital load of global material footprints. *Resources, Conservation and Recycling*, 158, 104811. |
| FIGARO inter-country input-output tables | intermediate-consumption metrics | Eurostat, FIGARO — Full international and global accounts for research in input-output analysis. |
| OECD Inter-Country Input-Output tables, 2025 edition (extended version) | intermediate-consumption metrics | OECD (2025), Inter-Country Input-Output (ICIO) tables, https://www.oecd.org/en/data/datasets/inter-country-input-output-tables.html |
| GTAP Data Base, version 12 (MRIO) | intermediate-consumption metrics | Center for Global Trade Analysis, Purdue University, GTAP Data Base (licence required). |
| Trilateral FDI database (fdi_158_65) | FDI metrics | World Trade Organization, https://www.wto.org/english/res_e/reser_e/fdi_158_65.zip |
| Fractional patent citations, cohorts of citing families 2012–2017 and 2018–2023 | patent-citation metric | UNU-MERIT (2025). TWINRD D2.1 Third dataset (knowledge flow indicators), version v1 [data set]. Zenodo, doi:10.5281/zenodo.15796025 (CC BY 4.0; TWINRD project, Horizon Europe grant agreement No 101132170); file Fractional_Citations_6_yearlyCohorts_Of_CitingFam (cohorts 2012–2017 and 2018–2023; invalid country codes and records with missing values removed by the program). |
| R&D expenditure by country and NACE sector, 1995–2022 (total) and by technology, 2000–2021 | R&D stocks (`input/R&D/`) | Updated version of: Seureco (2025). TWINRD D2.2 – R&D Data by NACE Sector for 37 Digital and Green Technologies (version 1.0) [data set]. Zenodo, doi:10.5281/zenodo.15776918 (CC BY 4.0; TWINRD project, Horizon Europe grant agreement No 101132170; sources Eurostat, PREDICT, OECD and OECD STAN, completed by Seureco). The updated version used here will be available online soon. |

## Software

The input-output tables are read and aggregated with **MARIO**: Tahavori, M. A., Golinucci, N., Rinaldi, L.,
Rocco, M. V. and Colombo, E. (2023). MARIO: A Versatile and User-Friendly Software for Building Input-Output Models.
*Journal of Open Research Software*, 11(1), 14, doi:10.5334/jors.473. The FDI file (GEMPACK HAR format) is read with
**harpy3**. Computations use pandas, NumPy and SciPy.
