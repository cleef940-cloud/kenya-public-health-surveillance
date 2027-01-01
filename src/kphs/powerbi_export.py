"""Export a Power BI-ready star schema as tidy CSV tables."""

from __future__ import annotations

import pandas as pd

from kphs.config import POWERBI, PROCESSED


def export_powerbi_tables() -> None:
    POWERBI.mkdir(parents=True, exist_ok=True)
    population = pd.read_csv(PROCESSED / "county_population.csv")
    weekly = pd.read_csv(PROCESSED / "weekly_national.csv")
    malaria = pd.read_csv(PROCESSED / "map_malaria_county.csv")
    synthetic = pd.read_csv(PROCESSED / "synthetic_county_week.csv")
    pyramid = pd.read_csv(PROCESSED / "synthetic_age_sex_week.csv")

    dim_county = population[
        ["county", "population_2019", "male_2019", "female_2019", "land_area_km2", "density_per_km2"]
    ].copy()
    dim_county.insert(0, "county_key", range(1, len(dim_county) + 1))

    dim_disease = pd.DataFrame(
        {
            "disease_key": [1, 2, 3],
            "disease": ["Malaria", "Cholera", "Measles"],
            "case_definition": [
                "IDSR suspected malaria",
                "IDSR suspected cholera",
                "IDSR suspected measles",
            ],
        }
    )

    weekly = weekly.copy()
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    dim_date = (
        weekly[["week_start", "epi_year", "epi_week", "epi_week_id", "month"]]
        .drop_duplicates()
        .sort_values("week_start")
        .reset_index(drop=True)
    )
    dim_date.insert(0, "date_key", dim_date["week_start"].dt.strftime("%Y%m%d").astype(int))
    dim_date["year"] = dim_date["week_start"].dt.year
    dim_date["month_name"] = dim_date["week_start"].dt.strftime("%b")

    fact_weekly = weekly.merge(dim_disease[["disease_key", "disease"]], on="disease", how="left")
    fact_weekly["date_key"] = pd.to_datetime(fact_weekly["week_start"]).dt.strftime("%Y%m%d").astype(int)
    fact_weekly = fact_weekly[
        [
            "date_key",
            "disease_key",
            "suspected_cases",
            "deaths",
            "cfr",
            "incidence_per_100k",
            "data_status",
        ]
    ]

    fact_county_malaria = malaria.merge(dim_county[["county_key", "county"]], on="county", how="left")
    fact_county_malaria = fact_county_malaria[
        [
            "county_key",
            "year",
            "incidence_per_1000",
            "incidence_per_100k",
            "modelled_cases",
            "population_2019",
            "data_status",
        ]
    ]

    fact_synth = synthetic.merge(dim_county[["county_key", "county"]], on="county", how="left")
    fact_synth = fact_synth.merge(dim_disease[["disease_key", "disease"]], on="disease", how="left")
    fact_synth["date_key"] = pd.to_datetime(fact_synth["week_start"]).dt.strftime("%Y%m%d").astype(int)
    fact_synth = fact_synth[
        ["date_key", "county_key", "disease_key", "synthetic_cases", "national_observed_cases", "data_status"]
    ]

    # Age-sex pyramid is large at week level; export an annual synthetic summary for Power BI.
    pyramid = pyramid.copy()
    annual_pyramid = (
        pyramid.groupby(["disease", "county", "epi_year", "age_group", "sex"], as_index=False)["synthetic_cases"]
        .sum()
    )
    annual_pyramid["data_status"] = "SYNTHETIC"
    annual_pyramid = annual_pyramid.merge(dim_county[["county_key", "county"]], on="county", how="left")
    annual_pyramid = annual_pyramid.merge(dim_disease[["disease_key", "disease"]], on="disease", how="left")

    dim_county.to_csv(POWERBI / "dim_county.csv", index=False)
    dim_disease.to_csv(POWERBI / "dim_disease.csv", index=False)
    dim_date.to_csv(POWERBI / "dim_date.csv", index=False)
    fact_weekly.to_csv(POWERBI / "fact_weekly_national.csv", index=False)
    fact_county_malaria.to_csv(POWERBI / "fact_county_malaria_modelled.csv", index=False)
    fact_synth.to_csv(POWERBI / "fact_synthetic_county_week.csv", index=False)
    annual_pyramid.to_csv(POWERBI / "fact_synthetic_age_sex_annual.csv", index=False)
