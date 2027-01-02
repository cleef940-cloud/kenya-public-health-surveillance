-- Kenya Public Health Surveillance Analytics
-- DuckDB schema. Tables are loaded from data/processed by kphs.database.

CREATE TABLE IF NOT EXISTS dim_county (
    county VARCHAR PRIMARY KEY,
    population_2019 DOUBLE,
    male_2019 DOUBLE,
    female_2019 DOUBLE,
    households_2019 DOUBLE,
    land_area_km2 DOUBLE,
    density_per_km2 DOUBLE
);

CREATE TABLE IF NOT EXISTS dim_disease (
    disease VARCHAR PRIMARY KEY,
    surveillance_system VARCHAR,
    case_definition VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_weekly_national (
    disease VARCHAR,
    epi_year INTEGER,
    epi_week INTEGER,
    epi_week_id VARCHAR,
    week_start DATE,
    suspected_cases DOUBLE,
    deaths DOUBLE,
    cfr DOUBLE,
    incidence_per_100k DOUBLE,
    population_denominator DOUBLE,
    data_status VARCHAR,
    source VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_weekly_completeness (
    disease VARCHAR,
    epi_year INTEGER,
    weeks_expected INTEGER,
    weeks_reported INTEGER,
    weeks_missing INTEGER,
    completeness DOUBLE
);

CREATE TABLE IF NOT EXISTS fact_map_malaria_county (
    county VARCHAR,
    year INTEGER,
    incidence_per_1000 DOUBLE,
    incidence_per_100k DOUBLE,
    modelled_cases DOUBLE,
    population_2019 DOUBLE,
    data_status VARCHAR,
    source VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_who_malaria_annual (
    indicator_code VARCHAR,
    indicator_name VARCHAR,
    year INTEGER,
    value DOUBLE,
    value_low DOUBLE,
    value_high DOUBLE,
    source VARCHAR
);

CREATE TABLE IF NOT EXISTS fact_synthetic_county_week (
    disease VARCHAR,
    county VARCHAR,
    epi_year INTEGER,
    epi_week INTEGER,
    week_start DATE,
    synthetic_cases INTEGER,
    national_observed_cases INTEGER,
    data_status VARCHAR,
    calibration VARCHAR
);
