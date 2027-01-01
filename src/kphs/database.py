"""Load processed tables into DuckDB and run the example analytical queries."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from kphs.config import DB_PATH, PROCESSED, SQL_DIR


def build_database(db_path: Path | None = None) -> Path:
    db_path = db_path or DB_PATH
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    con.execute((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))

    population = pd.read_csv(PROCESSED / "county_population.csv")
    con.register("population_df", population)
    con.execute(
        """
        INSERT INTO dim_county
        SELECT county, population_2019, male_2019, female_2019, households_2019, land_area_km2, density_per_km2
        FROM population_df
        """
    )
    con.execute(
        """
        INSERT INTO dim_disease VALUES
        ('Malaria', 'WHO AFRO IDSR', 'Suspected malaria case reported in the epidemiological week'),
        ('Cholera', 'WHO AFRO IDSR', 'Suspected cholera case reported in the epidemiological week'),
        ('Measles', 'WHO AFRO IDSR', 'Suspected measles case reported in the epidemiological week')
        """
    )

    weekly = pd.read_csv(PROCESSED / "weekly_national.csv")
    con.register("weekly_df", weekly)
    con.execute(
        """
        INSERT INTO fact_weekly_national
        SELECT disease, epi_year, epi_week, epi_week_id, CAST(week_start AS DATE),
               suspected_cases, deaths, cfr, incidence_per_100k, population_denominator,
               data_status, source
        FROM weekly_df
        """
    )

    completeness = pd.read_csv(PROCESSED / "weekly_completeness.csv")
    con.register("completeness_df", completeness)
    con.execute("INSERT INTO fact_weekly_completeness SELECT * FROM completeness_df")

    malaria = pd.read_csv(PROCESSED / "map_malaria_county.csv")
    con.register("malaria_df", malaria)
    con.execute(
        """
        INSERT INTO fact_map_malaria_county
        SELECT county, year, incidence_per_1000, incidence_per_100k, modelled_cases,
               population_2019, data_status, source
        FROM malaria_df
        """
    )

    who = pd.read_csv(PROCESSED / "who_malaria_annual.csv")
    con.register("who_df", who)
    con.execute(
        """
        INSERT INTO fact_who_malaria_annual
        SELECT indicator_code, indicator_name, year, value, value_low, value_high, source
        FROM who_df
        """
    )

    synthetic = pd.read_csv(PROCESSED / "synthetic_county_week.csv")
    con.register("synthetic_df", synthetic)
    con.execute(
        """
        INSERT INTO fact_synthetic_county_week
        SELECT disease, county, epi_year, epi_week, CAST(week_start AS DATE),
               synthetic_cases, national_observed_cases, data_status, calibration
        FROM synthetic_df
        """
    )

    query_dir = SQL_DIR / "queries"
    out_dir = PROCESSED / "sql_results"
    out_dir.mkdir(parents=True, exist_ok=True)
    for query_path in sorted(query_dir.glob("*.sql")):
        sql = query_path.read_text(encoding="utf-8")
        result = con.execute(sql).df()
        result.to_csv(out_dir / f"{query_path.stem}.csv", index=False)

    con.close()
    return db_path
