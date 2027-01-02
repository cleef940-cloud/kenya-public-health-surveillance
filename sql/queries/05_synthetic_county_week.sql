-- SYNTHETIC county-week allocations. These are not observed county surveillance counts.
SELECT
    disease,
    county,
    epi_year,
    epi_week,
    synthetic_cases,
    national_observed_cases,
    data_status
FROM fact_synthetic_county_week
WHERE data_status = 'SYNTHETIC'
ORDER BY disease, week_start, county;
