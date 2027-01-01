# Kenya Public Health Surveillance Analytics

Portfolio analysis of malaria, cholera and measles surveillance in Kenya using public aggregate data. The repository contains a reproducible cleaning pipeline, a SQL layer, Python and R analysis, county maps, an interactive dashboard, an analytical report, and Power BI-ready tables.

This project does **not** use confidential Ministry of Health line lists.

![Dashboard overview](docs/screenshots/dashboard_overview.png)

## What the project demonstrates

- Public-health dataset cleaning and validation
- Disease trend analysis, including incomplete weekly reporting
- Descriptive and inferential statistics
- County-level geographical visualisation
- Interactive dashboard development
- Reproducible research documentation

## Key findings

- WHO estimated malaria incidence in Kenya fell from 220.6 per 1,000 population at risk in 2000 to 74.7 in 2025. A Mann-Kendall test on that annual series is statistically significant (Kendall's tau -0.60, p < 0.001). The 2025 published interval remains wide (39.7 to 128.7).
- In the 2025 Malaria Atlas Project estimates, modelled *P. falciparum* incidence is highest in Busia (187 per 1,000) and lowest in Nyandarua (0.5 per 1,000). Lake-endemic counties have a much higher median incidence than highland and Nairobi counties (Mann-Whitney p < 0.001).
- The public IDSR weekly extract is complete for 2019 and substantially incomplete afterwards. Missing weeks are left missing. Annual IDSR totals after 2019 are not full-year burden.
- Reported malaria weeks do not show a statistically significant month effect in a Kruskal-Wallis test (p = 0.09). Seasonality in this extract is inconclusive.
- Cholera appears as outbreak waves in the national weekly series. A negative binomial model on reported weeks is not, by itself, evidence that cholera risk fell, because reporting completeness also changed.

Full methods, interpretation, limitations and recommendations are in [report/surveillance_report.html](report/surveillance_report.html).

## Dashboard

The dashboard has filters for disease, county and time, plus an epicurve, county map, KPIs, a census population pyramid and a case age-sex pyramid.

![County malaria map and epicurve](docs/screenshots/dashboard_overview.png)

![Pyramids, reporting completeness and WHO incidence trend](docs/screenshots/dashboard_pyramids.png)

![County filter with synthetic weekly warning](docs/screenshots/dashboard_kisumu_synthetic.png)

National weekly curves are observed IDSR counts. The malaria county map shows modelled MAP incidence. County weekly curves and the case pyramid are **synthetic**, calibrated to the national totals, and labelled in the interface.

### Run locally

```bash
python3 -m pip install -r requirements.txt
make pipeline
make dashboard
```

Then open http://localhost:8501.

Equivalent dashboard command:

```bash
streamlit run dashboard/app.py
```

Hosted start command, which reads `PORT` when the platform sets it:

```bash
bash scripts/start_dashboard.sh
```

The dashboard reads the committed files in `data/processed/`. It does not download source data at startup.

## How to reproduce the analysis

System requirements: Python 3.12, and R 4.3 or later with `ggplot2`, `dplyr`, `readr`, `sf`, `jsonlite` and `MASS` for the R analysis. Quarto is needed only to re-render the report. The rendered HTML report is already committed.

```bash
python3 -m pip install -r requirements.txt
make pipeline
make test
make analysis
make report
```

`make pipeline` downloads the public sources, cleans them, builds the synthetic demonstration tables, validates the outputs, loads DuckDB and exports Power BI tables.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/kphs/` | Download, cleaning, validation, synthetic calibration, database and export code |
| `data/raw/` | Downloaded source files and the provenance manifest |
| `data/processed/` | Cleaned tables, county GeoJSON, SQL outputs |
| `data/dictionary/data_dictionary.csv` | Column definitions |
| `data/README.md` | Sources, URLs, licences, download notes and exclusions |
| `sql/` | DuckDB schema and example analytical queries |
| `analysis/python/` | Trends, seasonality, maps and statistical tests |
| `analysis/r/` | Independent R replication and county choropleth |
| `dashboard/app.py` | Streamlit dashboard |
| `report/` | Quarto source and rendered HTML report |
| `powerbi/` | Star-schema CSVs and the Power BI rebuild guide |
| `tests/` | Cleaning tests and pipeline smoke tests |
| `outputs/figures/` | Analysis charts |

## Data sources

All sources are public. URLs, licences and download dates are recorded in [data/README.md](data/README.md) and `data/raw/download_manifest.json`.

- WHO AFRO Regional Health Data Hub IDSR weekly national cases and deaths
- WHO Global Health Observatory malaria estimates
- WHO malaria indicators republished on HDX
- Malaria Atlas Project county modelled incidence, release 202608
- KNBS 2019 census population and age-sex structure
- geoBoundaries Kenya county boundaries
- World Bank population and WASH indicators
- IFRC public cholera situation-report county totals, used only to weight the synthetic cholera allocation

A Zenodo county malaria panel was evaluated and excluded because its county climate and elevation values do not match Kenyan geography.

## SQL examples

After `make pipeline`, query `data/processed/surveillance.duckdb` or read the exported results in `data/processed/sql_results/`.

- `sql/queries/01_weekly_incidence.sql` — weekly incidence per 100,000
- `sql/queries/02_county_malaria_ranking.sql` — county malaria ranking
- `sql/queries/03_annual_national_summary.sql` — annual reported totals
- `sql/queries/04_reporting_completeness.sql` — weekly reporting completeness
- `sql/queries/05_synthetic_county_week.sql` — synthetic county-week table

## Power BI

Power BI Desktop files cannot be built in this environment. Import the CSVs in `powerbi/tables/` and follow [powerbi/README.md](powerbi/README.md), including the suggested DAX measures.

## Limitations

- No public county line list with age and sex was available. Synthetic files are demonstration data only.
- IDSR suspected cases are not the same as confirmed or WHO-estimated burden.
- Weekly reporting after 2019 is incomplete in the public extract.
- Rates use the 2019 census population as the denominator.
- MAP county values are modelled estimates.

## Skills

Python, R, SQL/DuckDB, pandas, statistical testing, geospatial joins, Streamlit, Quarto, data validation, and reproducible project structure.
