"""Smoke tests against pipeline outputs. Skipped until the pipeline has been run."""

from pathlib import Path

import pandas as pd
import pytest

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"

pytestmark = pytest.mark.skipif(
    not (PROCESSED / "weekly_national.csv").exists(),
    reason="pipeline outputs not built yet",
)


def test_validation_report_passed():
    import json

    report = json.loads((PROCESSED / "validation_report.json").read_text(encoding="utf-8"))
    assert report["status"] == "pass"
    assert report["census_population"] == 47564296


def test_synthetic_outputs_are_labelled():
    line_list = pd.read_csv(PROCESSED / "synthetic_line_list.csv")
    county_week = pd.read_csv(PROCESSED / "synthetic_county_week.csv")
    assert set(line_list["data_status"]) == {"SYNTHETIC"}
    assert set(county_week["data_status"]) == {"SYNTHETIC"}
    assert line_list["warning"].str.contains("Synthetic").all()


def test_sql_query_outputs_exist():
    results = PROCESSED / "sql_results"
    expected = [
        "01_weekly_incidence.csv",
        "02_county_malaria_ranking.csv",
        "03_annual_national_summary.csv",
        "04_reporting_completeness.csv",
        "05_synthetic_county_week.csv",
    ]
    for name in expected:
        assert (results / name).exists()
    ranking = pd.read_csv(results / "02_county_malaria_ranking.csv")
    assert len(ranking) == 47
    assert ranking.iloc[0]["incidence_rank"] == 1
