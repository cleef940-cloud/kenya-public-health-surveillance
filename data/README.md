# Data sources and provenance

This project uses only public, openly documented data. It does not use confidential Ministry of Health line lists or facility registers.

Download date for the committed raw snapshot: see `data/raw/download_manifest.json` (`downloaded_at_utc`). Re-running `make pipeline` refreshes that manifest.

## Sources used

| Source | What we use | URL | Licence | Notes |
| --- | --- | --- | --- | --- |
| WHO AFRO Regional Health Data Hub, IDSR | Weekly national suspected cases and deaths for malaria, cholera and measles, Kenya | https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_CASES_SUSP_MALARIA_A0.csv and the matching cholera, measles and deaths endpoints | Creative Commons Attribution | Observed national aggregates. Many weeks after 2019 are absent from the public extract. Missing weeks are left missing. |
| WHO Global Health Observatory API | Estimated malaria cases, incidence and deaths, Kenya | https://ghoapi.azureedge.net/api/MALARIA_EST_INCIDENCE?$filter=SpatialDim eq 'KEN' | WHO GHO open data, attribution required | Annual modelled/estimated series with published uncertainty intervals. |
| HDX, WHO malaria indicators for Kenya | Annual reported malaria indicators, including confirmed, presumed and total cases | https://data.humdata.org/dataset/who-data-for-ken | As listed on the HDX dataset page; cite WHO | Used for annual reported burden, separate from weekly IDSR suspected cases. |
| WHO Global Cholera and AWD dashboard, listed on HDX | Current-year cumulative cholera cases and deaths | https://data.humdata.org/dataset/world-health-organization-who-cholera-data | CC BY 3.0 IGO | Country-year snapshot used as a cross-check, not as the weekly series. |
| Malaria Atlas Project Trends, release 202608 | County and national modelled *P. falciparum* clinical incidence and case counts, 2000-2025 | https://data.malariaatlas.org/map-platform-app-backend/api/v1/trends/malaria/Pf_incidence-rate/admin1/mean?version=202608&iso3=KEN | MAP maps CC BY 3.0; cite MAP and the release | Modelled estimates, not notifications. The API returns incidence as cases per person; the pipeline converts to per 1,000 and per 100,000. Lake Turkana and Lake Victoria units are dropped. |
| KNBS 2019 census, PDF-checked extract | County population, sex, households, area, density; age-sex by county | https://github.com/Kinjuriu/kenya-2019-census-csv | KNBS allows published extracts with acknowledgement; extraction repository code is MIT | Original publisher: Kenya National Bureau of Statistics, 2019 Kenya Population and Housing Census Volumes II and III. National total 47,564,296. |
| HDX KNBS county census CSV | Cross-check only | https://data.humdata.org/dataset/kenya-population-per-county-from-census-report-2019 | Public Domain / CC0 as listed on HDX | Cleaning found two disagreements with the PDF-checked extract: Kericho male population differs by 10, and the Laikipia total differs by 20. Rates use the PDF-checked extract. |
| geoBoundaries gbOpen Kenya ADM1 | County boundaries | https://www.geoboundaries.org/api/current/gbOpen/KEN/ADM1/ | Public domain source boundaries; cite geoBoundaries and RCMRD | Simplified GeoJSON. The source label `Tharaka` is harmonised to `Tharaka-Nithi`. |
| World Bank World Development Indicators | Population, malaria incidence, basic water and sanitation | https://api.worldbank.org/v2/country/KEN/indicator/SP.POP.TOTL?format=json | CC BY 4.0 | Contextual national indicators. |
| IFRC DREF final report MDRKE054 | County cholera totals as of 30 October 2023, transcribed in `data/reference/cholera_county_weights_ifrc_2023.csv` | https://go-api.ifrc.org/api/DownloadFile/84225/MDRKE054dfr | Public situation report | Used only to weight the **SYNTHETIC** county allocation of national cholera weeks. The 27 published county counts sum to 12,123. |

## Sources evaluated and not used as surveillance inputs

| Source | Why it was not used |
| --- | --- |
| Zenodo, "Monthly malaria surveillance data for 47 counties in Kenya, 2015-2025" (doi:10.5281/zenodo.20051237) | The file is openly licensed, but county elevation, climate and incidence do not match known Kenya geography. Coastal and highland counties have nearly identical temperature and rainfall, and lake-endemic counties are not distinguished from arid counties. It is not used. |
| Institute for Disease Modeling cholera weekly reconstruction | Most Kenya county-weeks are Fourier-disaggregated or assumed zeros rather than observed county reports. It is not used as county surveillance. |
| Ministry of Health KHIS / confidential line lists | Out of scope. Not public. |

## Synthetic data

No public county-week line list with age and sex was available. The pipeline therefore creates:

- `data/processed/synthetic_county_week.csv`
- `data/processed/synthetic_age_sex_week.csv`
- `data/processed/synthetic_line_list.csv`

These files are labelled `SYNTHETIC` on every row. County-week totals are constrained to equal the observed national IDSR weekly total. They are calibrated to census population and, for malaria, MAP county incidence; for cholera, to the published 2023 county outbreak totals. They are demonstration data for dashboard filters and age-sex pyramids.

## Raw and processed layout

- `data/raw/` holds downloaded source files and `download_manifest.json` with URL, licence, byte size, SHA-256 and download time.
- `data/processed/` holds cleaned tables, the county GeoJSON, validation report, SQL query outputs and the DuckDB database.
- `data/dictionary/data_dictionary.csv` describes the processed columns.

## Citation

Please cite the original publishers listed above. Suggested MAP citation: Malaria Atlas Project, *P. falciparum* incidence, Trends release 202608, https://data.malariaatlas.org/. Suggested boundary citation: geoBoundaries, Runfola et al. (2020), Kenya ADM1, source RCMRD.
