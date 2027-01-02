-- Annual national IDSR totals and mean weekly incidence.
SELECT
    disease,
    epi_year,
    SUM(suspected_cases) AS suspected_cases,
    SUM(deaths) AS deaths,
    ROUND(SUM(deaths) / NULLIF(SUM(suspected_cases), 0) * 100, 2) AS cfr_percent,
    ROUND(AVG(incidence_per_100k), 2) AS mean_weekly_incidence_per_100k,
    COUNT(*) AS weeks_reported
FROM fact_weekly_national
GROUP BY disease, epi_year
ORDER BY disease, epi_year;
