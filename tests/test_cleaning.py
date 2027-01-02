"""Unit tests for cleaning helpers and epidemiological-week dates."""

from datetime import date

import pandas as pd
import pytest

from kphs.clean import parse_number, clean_county_population, clean_idsr_series
from kphs.counties import canonical_county, require_county
from kphs.epiweek import who_week_start, who_weeks_in_year


def test_parse_number_strips_commas_and_spaces():
    assert parse_number(" 666,763 ") == 666763
    assert parse_number(" (158,299)") == -158299
    assert parse_number("") is None
    assert parse_number(None) is None


def test_county_aliases():
    assert canonical_county("Tharaka") == "Tharaka-Nithi"
    assert canonical_county("Nairobi City") == "Nairobi"
    assert canonical_county("Elgeyo/marakwet") == "Elgeyo-Marakwet"
    assert canonical_county("Murang’a") == "Murang'a"
    assert canonical_county("Lake Victoria") is None
    assert require_county("Mombasa") == "Mombasa"
    with pytest.raises(ValueError):
        require_county("Kampala")


def test_who_epiweek_known_starts():
    # WHO 2026 week 1 starts Monday 5 January 2026.
    assert who_week_start(2026, 1) == date(2026, 1, 5)
    # WHO 2025 has a 53rd week starting Monday 29 December 2025.
    assert who_weeks_in_year(2025) == 53
    assert who_week_start(2025, 53) == date(2025, 12, 29)
    assert who_weeks_in_year(2026) == 52


def test_clean_county_population_from_fixture(tmp_path):
    path = tmp_path / "census.csv"
    path.write_text(
        "name,total,male,female,intersex,households_total,households_conventional,group_quarters,land_area_km2,density_per_km2,page\n"
        "MOMBASA,1208333,610257,598046,30,378422,376295,2127,220,5495,22\n",
        encoding="utf-8",
    )
    df = clean_county_population(path)
    assert list(df["county"]) == ["Mombasa"]
    assert df.loc[0, "population_2019"] == 1208333
    assert df.loc[0, "male_2019"] == 610257


def test_clean_idsr_filters_kenya_and_drops_invalid_weeks(tmp_path):
    path = tmp_path / "idsr.csv"
    pd.DataFrame(
        {
            "suspected_cases": [10, 4, 7],
            "EPI_YEAR": [2026, 2026, 2026],
            "EPI_WEEK": [1, 1, 99],
            "ADMIN_0_ISO3_CODE": ["KEN", "UGA", "KEN"],
        }
    ).to_csv(path, index=False)
    df = clean_idsr_series(path, "Cholera", "suspected_cases")
    assert len(df) == 1
    assert df.loc[0, "value"] == 10
    assert df.loc[0, "week_start"] == "2026-01-05"
    assert df.loc[0, "data_status"] == "observed_aggregate"
