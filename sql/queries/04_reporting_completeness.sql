-- IDSR weekly reporting completeness by disease and year.
SELECT
    disease,
    epi_year,
    weeks_reported,
    weeks_expected,
    weeks_missing,
    ROUND(completeness * 100, 1) AS completeness_percent
FROM fact_weekly_completeness
ORDER BY disease, epi_year;
