"""Validation checks for cleaned surveillance tables."""

from __future__ import annotations

import json

import pandas as pd

from kphs.config import PROCESSED
from kphs.counties import CANONICAL_COUNTIES


class ValidationError(RuntimeError):
    pass


def _check(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def validate_processed() -> dict:
    errors: list[str] = []
    population = pd.read_csv(PROCESSED / "county_population.csv")
    age_sex = pd.read_csv(PROCESSED / "county_age_sex.csv")
    weekly = pd.read_csv(PROCESSED / "weekly_national.csv")
    malaria_county = pd.read_csv(PROCESSED / "map_malaria_county.csv")
    synthetic = pd.read_csv(PROCESSED / "synthetic_county_week.csv")
    line_list = pd.read_csv(PROCESSED / "synthetic_line_list.csv")

    _check(len(population) == 47, f"Expected 47 counties in census table, found {len(population)}", errors)
    _check(set(population["county"]) == set(CANONICAL_COUNTIES), "Census county names are not the canonical 47", errors)
    total_pop = float(population["population_2019"].sum())
    _check(abs(total_pop - 47_564_296) < 5, f"Census population total {total_pop} != 47564296", errors)
    _check((population["population_2019"] > 0).all(), "Non-positive county population", errors)
    _check(population["county"].is_unique, "Duplicate census counties", errors)

    _check(set(age_sex["county"]) == set(CANONICAL_COUNTIES), "Age-sex table does not cover all 47 counties", errors)
    _check((age_sex["male"] >= 0).all() and (age_sex["female"] >= 0).all(), "Negative age-sex counts", errors)

    _check(set(weekly["disease"]) >= {"Malaria", "Cholera", "Measles"}, "Weekly table missing a disease", errors)
    _check((weekly["suspected_cases"].dropna() >= 0).all(), "Negative weekly suspected cases", errors)
    _check(weekly["week_start"].notna().all(), "Missing week_start values", errors)

    _check(malaria_county["county"].nunique() == 47, "MAP county table does not cover 47 counties", errors)
    latest = malaria_county[malaria_county["year"] == malaria_county["year"].max()]
    lake = latest.loc[latest["county"].isin(["Kisumu", "Siaya", "Homa Bay", "Busia"]), "incidence_per_1000"].mean()
    highland = latest.loc[latest["county"].isin(["Nyeri", "Nyandarua", "Nairobi"]), "incidence_per_1000"].mean()
    _check(lake > highland, "MAP incidence pattern failed: lake counties should exceed highland/Nairobi", errors)
    national_latest = float(pd.read_csv(PROCESSED / "map_malaria_national.csv").sort_values("year").iloc[-1]["incidence_per_1000"])
    _check(20 < national_latest < 200, f"MAP national incidence {national_latest} per 1000 is outside a plausible Kenya range", errors)

    # Synthetic county-week totals must recover the observed national weekly totals.
    observed = weekly[["disease", "epi_year", "epi_week", "suspected_cases"]].copy()
    rolled = (
        synthetic.groupby(["disease", "epi_year", "epi_week"], as_index=False)["synthetic_cases"]
        .sum()
        .rename(columns={"synthetic_cases": "allocated"})
    )
    merged = observed.merge(rolled, on=["disease", "epi_year", "epi_week"], how="left")
    _check(merged["allocated"].notna().all(), "Synthetic allocation missing some national weeks", errors)
    _check((merged["allocated"] == merged["suspected_cases"].round()).all(), "Synthetic county totals do not match national weekly cases", errors)
    _check((synthetic["data_status"] == "SYNTHETIC").all(), "Synthetic county-week table is not fully labelled SYNTHETIC", errors)
    _check((line_list["data_status"] == "SYNTHETIC").all(), "Synthetic line list is not fully labelled SYNTHETIC", errors)
    _check(line_list["warning"].str.contains("Synthetic").all(), "Synthetic line list warning text missing", errors)

    geo = json.loads((PROCESSED / "kenya_counties.geojson").read_text(encoding="utf-8"))
    geo_counties = {feat["properties"]["county"] for feat in geo["features"]}
    _check(geo_counties == set(CANONICAL_COUNTIES), "Boundary file does not contain the canonical 47 counties", errors)

    report = {
        "status": "pass" if not errors else "fail",
        "n_errors": len(errors),
        "errors": errors,
        "census_population": total_pop,
        "weekly_rows": int(len(weekly)),
        "map_counties": int(malaria_county["county"].nunique()),
        "synthetic_line_list_rows": int(len(line_list)),
    }
    (PROCESSED / "validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if errors:
        raise ValidationError("; ".join(errors))
    return report
