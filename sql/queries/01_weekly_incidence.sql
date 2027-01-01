-- Weekly national suspected-case incidence per 100,000, using the 2019 census denominator.
SELECT
    disease,
    epi_year,
    epi_week,
    week_start,
    suspected_cases,
    deaths,
    ROUND(incidence_per_100k, 2) AS incidence_per_100k,
    ROUND(cfr * 100, 2) AS cfr_percent
FROM fact_weekly_national
WHERE suspected_cases IS NOT NULL
ORDER BY disease, week_start;
