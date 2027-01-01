"""Build a clearly labelled synthetic line list and county-week table.

Public IDSR extracts used here are national weekly aggregates. They do not
contain county, age, or sex. The synthetic products below are calibrated to:
- real national weekly suspected-case totals
- KNBS 2019 county population and age-sex structure
- MAP county malaria burden (malaria only)
- published IFRC/MoH county cholera totals as of 30 October 2023 (cholera only)

They are demonstration records for dashboard filters and age-sex pyramids.
They are not Ministry of Health line lists and must not be interpreted as
observed county surveillance.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from kphs.config import PROCESSED, RANDOM_SEED
from kphs.counties import CANONICAL_COUNTIES

AGE_GROUPS = [
    "0-4",
    "5-9",
    "10-14",
    "15-19",
    "20-24",
    "25-29",
    "30-34",
    "35-39",
    "40-44",
    "45-49",
    "50-54",
    "55-59",
    "60-64",
    "65-69",
    "70-74",
    "75-79",
    "80+",
]

# Relative case weights by age group. These are illustrative surveillance
# priors, not estimated from a Kenyan line list.
DISEASE_AGE_WEIGHT = {
    "Malaria": {
        "0-4": 2.4,
        "5-9": 1.8,
        "10-14": 1.2,
        "15-19": 0.9,
        "20-24": 0.8,
        "25-29": 0.8,
        "30-34": 0.7,
        "35-39": 0.7,
        "40-44": 0.6,
        "45-49": 0.6,
        "50-54": 0.5,
        "55-59": 0.5,
        "60-64": 0.5,
        "65-69": 0.4,
        "70-74": 0.4,
        "75-79": 0.3,
        "80+": 0.3,
    },
    "Cholera": {group: 1.0 for group in AGE_GROUPS} | {"0-4": 1.6, "5-9": 1.3},
    "Measles": {
        "0-4": 3.0,
        "5-9": 2.2,
        "10-14": 1.3,
        "15-19": 0.7,
        "20-24": 0.4,
        "25-29": 0.3,
        "30-34": 0.25,
        "35-39": 0.2,
        "40-44": 0.15,
        "45-49": 0.12,
        "50-54": 0.1,
        "55-59": 0.08,
        "60-64": 0.06,
        "65-69": 0.05,
        "70-74": 0.04,
        "75-79": 0.03,
        "80+": 0.02,
    },
}

MAX_LINE_LIST_ROWS = 40_000


def _county_weights(disease: str, population: pd.DataFrame, malaria_county: pd.DataFrame, cholera_weights: pd.DataFrame) -> pd.Series:
    pop = population.set_index("county")["population_2019"].reindex(CANONICAL_COUNTIES).astype(float)
    if disease == "Malaria":
        latest_year = int(malaria_county["year"].max())
        incidence = (
            malaria_county.loc[malaria_county["year"] == latest_year]
            .set_index("county")["incidence_proportion"]
            .reindex(CANONICAL_COUNTIES)
            .astype(float)
        )
        weights = pop * incidence
    elif disease == "Cholera":
        reported = cholera_weights.set_index("county")["cumulative_cases_as_of_2023_10_30"].reindex(CANONICAL_COUNTIES)
        # Counties absent from the published outbreak list receive a small residual
        # weight so the synthetic allocation is not forced to zero everywhere else.
        residual = pop / pop.sum() * 25
        weights = reported.fillna(0) + residual
    else:
        weights = pop.copy()
    weights = weights.clip(lower=0)
    if float(weights.sum()) <= 0:
        weights = pop
    return weights / weights.sum()


def _age_sex_weights(disease: str, age_sex: pd.DataFrame, county: str | None = None) -> pd.DataFrame:
    frame = age_sex if county is None else age_sex[age_sex["county"] == county]
    national = frame.groupby("age_group", as_index=False)[["male", "female"]].sum()
    national = national.set_index("age_group").reindex(AGE_GROUPS).fillna(0)
    rows = []
    for sex, col in (("Male", "male"), ("Female", "female")):
        for group in AGE_GROUPS:
            base = float(national.loc[group, col])
            weight = base * DISEASE_AGE_WEIGHT[disease][group]
            rows.append({"age_group": group, "sex": sex, "weight": weight})
    out = pd.DataFrame(rows)
    out["weight"] = out["weight"] / out["weight"].sum()
    return out


def build_synthetic_products(
    weekly: pd.DataFrame,
    population: pd.DataFrame,
    age_sex: pd.DataFrame,
    malaria_county: pd.DataFrame,
    cholera_weights: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(RANDOM_SEED)
    county_week_rows = []
    pyramid_rows = []

    cases = weekly[weekly["suspected_cases"].notna()].copy()
    for disease, disease_weeks in cases.groupby("disease"):
        weights = _county_weights(disease, population, malaria_county, cholera_weights)
        counties = list(weights.index)
        probs = weights.to_numpy()
        for row in disease_weeks.itertuples(index=False):
            total = int(round(float(row.suspected_cases)))
            if total < 0:
                raise ValueError("Negative weekly cases cannot be allocated")
            allocated = rng.multinomial(total, probs) if total > 0 else np.zeros(len(counties), dtype=int)
            for county, n_cases in zip(counties, allocated):
                county_week_rows.append(
                    {
                        "disease": disease,
                        "county": county,
                        "epi_year": int(row.epi_year),
                        "epi_week": int(row.epi_week),
                        "epi_week_id": row.epi_week_id,
                        "week_start": pd.Timestamp(row.week_start).date().isoformat(),
                        "synthetic_cases": int(n_cases),
                        "national_observed_cases": total,
                        "data_status": "SYNTHETIC",
                        "calibration": _calibration_note(disease),
                    }
                )

    county_week = pd.DataFrame(county_week_rows)

    # Age-sex pyramid aggregates: allocate each synthetic county-week total.
    # Doing this at aggregate level keeps the file small and exactly labelled.
    age_cache = {
        (disease, county): _age_sex_weights(disease, age_sex, county)
        for disease in cases["disease"].unique()
        for county in CANONICAL_COUNTIES
    }
    for row in county_week.itertuples(index=False):
        total = int(row.synthetic_cases)
        if total <= 0:
            continue
        weights = age_cache[(row.disease, row.county)]
        allocated = rng.multinomial(total, weights["weight"].to_numpy())
        for item, n_cases in zip(weights.itertuples(index=False), allocated):
            if n_cases == 0:
                continue
            pyramid_rows.append(
                {
                    "disease": row.disease,
                    "county": row.county,
                    "epi_year": row.epi_year,
                    "epi_week": row.epi_week,
                    "week_start": row.week_start,
                    "age_group": item.age_group,
                    "sex": item.sex,
                    "synthetic_cases": int(n_cases),
                    "data_status": "SYNTHETIC",
                }
            )
    pyramid = pd.DataFrame(pyramid_rows)

    # Sample line list for demonstration only. Sampling is proportional to the
    # synthetic pyramid so the dashboard can show record-level fields without
    # expanding millions of malaria notifications.
    line_list = _sample_line_list(pyramid, rng)
    return county_week, pyramid, line_list


def _calibration_note(disease: str) -> str:
    if disease == "Malaria":
        return "National IDSR weekly totals allocated by KNBS population x MAP  county Pf incidence"
    if disease == "Cholera":
        return "National IDSR weekly totals allocated by IFRC/MoH county outbreak totals (30 Oct 2023) plus a small population residual"
    return "National IDSR weekly totals allocated by KNBS 2019 county population"


def _sample_line_list(pyramid: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    if pyramid.empty:
        return pyramid
    weights = pyramid["synthetic_cases"].to_numpy(dtype=float)
    weights = weights / weights.sum()
    n = min(MAX_LINE_LIST_ROWS, int(pyramid["synthetic_cases"].sum()))
    chosen = rng.choice(pyramid.index.to_numpy(), size=n, replace=True, p=weights)
    sample = pyramid.loc[chosen].copy().reset_index(drop=True)
    sample.insert(0, "synthetic_case_id", [f"SYN-{i:06d}" for i in range(1, len(sample) + 1)])
    sample["outcome"] = rng.choice(["Recovered", "Died", "Unknown"], size=len(sample), p=[0.96, 0.01, 0.03])
    sample["data_status"] = "SYNTHETIC"
    sample["warning"] = "Synthetic demonstration record. Not an observed patient line list."
    return sample[
        [
            "synthetic_case_id",
            "disease",
            "county",
            "epi_year",
            "epi_week",
            "week_start",
            "age_group",
            "sex",
            "outcome",
            "data_status",
            "warning",
        ]
    ]


def write_synthetic() -> None:
    weekly = pd.read_csv(PROCESSED / "weekly_national.csv", parse_dates=["week_start"])
    population = pd.read_csv(PROCESSED / "county_population.csv")
    age_sex = pd.read_csv(PROCESSED / "county_age_sex.csv")
    malaria_county = pd.read_csv(PROCESSED / "map_malaria_county.csv")
    cholera_weights = pd.read_csv(PROCESSED / "cholera_county_weights.csv")
    county_week, pyramid, line_list = build_synthetic_products(
        weekly, population, age_sex, malaria_county, cholera_weights
    )
    county_week.to_csv(PROCESSED / "synthetic_county_week.csv", index=False)
    pyramid.to_csv(PROCESSED / "synthetic_age_sex_week.csv", index=False)
    line_list.to_csv(PROCESSED / "synthetic_line_list.csv", index=False)
