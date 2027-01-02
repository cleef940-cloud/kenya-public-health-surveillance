-- Latest modelled county malaria incidence ranking, with census population.
SELECT
    m.county,
    m.year,
    ROUND(m.incidence_per_1000, 1) AS incidence_per_1000,
    ROUND(m.incidence_per_100k, 1) AS incidence_per_100k,
    ROUND(m.modelled_cases, 0) AS modelled_cases,
    c.population_2019,
    RANK() OVER (ORDER BY m.incidence_per_1000 DESC) AS incidence_rank
FROM fact_map_malaria_county m
JOIN dim_county c USING (county)
WHERE m.year = (SELECT MAX(year) FROM fact_map_malaria_county)
ORDER BY incidence_rank;
