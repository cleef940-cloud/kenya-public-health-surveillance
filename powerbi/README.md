# Rebuild the dashboard in Power BI Desktop

The cloud build environment cannot create a `.pbix` file. The pipeline therefore exports a small star schema that Power BI Desktop on Windows can import directly.

Run `make pipeline` first. The tables are written to `powerbi/tables/`.

## Tables

| File | Role | Grain |
| --- | --- | --- |
| `dim_county.csv` | County dimension | One row per county |
| `dim_disease.csv` | Disease dimension | Malaria, Cholera, Measles |
| `dim_date.csv` | Week dimension | One row per epidemiological week start |
| `fact_weekly_national.csv` | Observed national IDSR facts | Disease and week |
| `fact_county_malaria_modelled.csv` | MAP modelled county malaria | County and year |
| `fact_synthetic_county_week.csv` | **SYNTHETIC** county-week cases | Disease, county and week |
| `fact_synthetic_age_sex_annual.csv` | **SYNTHETIC** age-sex cases | Disease, county, year, age group and sex |

`data_status` marks modelled and synthetic tables. Do not present synthetic county-week or age-sex counts as Ministry of Health notifications.

## Import steps

1. Open Power BI Desktop.
2. Choose **Get data > Text/CSV** and load every file in `powerbi/tables/`.
3. Open **Model** view and create these relationships, all many-to-one, single direction:
   - `fact_weekly_national[date_key]` to `dim_date[date_key]`
   - `fact_weekly_national[disease_key]` to `dim_disease[disease_key]`
   - `fact_county_malaria_modelled[county_key]` to `dim_county[county_key]`
   - `fact_synthetic_county_week[date_key]` to `dim_date[date_key]`
   - `fact_synthetic_county_week[county_key]` to `dim_county[county_key]`
   - `fact_synthetic_county_week[disease_key]` to `dim_disease[disease_key]`
   - `fact_synthetic_age_sex_annual[county_key]` to `dim_county[county_key]`
   - `fact_synthetic_age_sex_annual[disease_key]` to `dim_disease[disease_key]`
4. Mark `dim_date` as a date table using `week_start`.
5. Set `dim_county[county]` as a geographic data category of County, or use a shape map with the county GeoJSON in `data/processed/kenya_counties.geojson`. Kenya county names in these tables are already harmonised.

## Suggested visuals

- Card visuals for suspected cases, deaths, incidence and case fatality, filtered by `dim_disease`.
- Clustered column chart: `dim_date[week_start]` and `[Suspected cases]` for the national epicurve.
- Filled map or shape map: `dim_county[county]` and `[Modelled malaria incidence per 1000]`.
- Line chart: WHO estimated incidence is not in the Power BI extract; use the national weekly incidence measure for IDSR trends, and note missing weeks.
- Bar chart: synthetic age-sex counts, with a text box stating **SYNTHETIC**.
- Slicers for disease, county and year.

## Suggested DAX measures

```DAX
Suspected cases = SUM(fact_weekly_national[suspected_cases])

Deaths = SUM(fact_weekly_national[deaths])

Case fatality % =
DIVIDE([Deaths], [Suspected cases])

Weeks reported = COUNTROWS(fact_weekly_national)

Census population =
SUM(dim_county[population_2019])

Cases per 100,000 =
DIVIDE([Suspected cases], [Census population]) * 100000

Modelled malaria incidence per 1000 =
AVERAGE(fact_county_malaria_modelled[incidence_per_1000])

Modelled malaria cases =
SUM(fact_county_malaria_modelled[modelled_cases])

Synthetic county cases =
SUM(fact_synthetic_county_week[synthetic_cases])

Synthetic cases per 100,000 =
DIVIDE([Synthetic county cases], [Census population]) * 100000
```

National incidence measures use the 2019 census population as a fixed denominator. That is a limitation: the census is not a 2020-2026 population estimate.

Missing IDSR weeks are absent from `fact_weekly_national`. Do not replace them with zero in Power BI unless you are explicitly analysing reporting gaps.
