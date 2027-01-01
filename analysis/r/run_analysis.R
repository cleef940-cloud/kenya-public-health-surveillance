# Independent R analysis of the cleaned Kenya surveillance tables.
# Run from the repository root: Rscript analysis/r/run_analysis.R

suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(readr)
  library(sf)
  library(jsonlite)
})

root <- normalizePath(".")
processed <- file.path(root, "data", "processed")
figures <- file.path(root, "outputs", "figures")
results_dir <- file.path(root, "outputs", "results")
dir.create(figures, recursive = TRUE, showWarnings = FALSE)
dir.create(results_dir, recursive = TRUE, showWarnings = FALSE)

weekly <- read_csv(file.path(processed, "weekly_national.csv"), show_col_types = FALSE)
gho <- read_csv(file.path(processed, "gho_malaria_estimates.csv"), show_col_types = FALSE)
county <- read_csv(file.path(processed, "map_malaria_county.csv"), show_col_types = FALSE)
completeness <- read_csv(file.path(processed, "weekly_completeness.csv"), show_col_types = FALSE)

# WHO estimated incidence trend
incidence <- gho %>%
  filter(indicator_code == "MALARIA_EST_INCIDENCE") %>%
  arrange(year)

mk <- cor.test(incidence$year, incidence$value, method = "kendall", exact = FALSE)
fit <- lm(value ~ year, data = incidence)
fit_summary <- summary(fit)

p_trend <- ggplot(incidence, aes(year, value)) +
  geom_ribbon(aes(ymin = value_low, ymax = value_high), fill = "#1f4e79", alpha = 0.15) +
  geom_line(color = "#1f4e79", linewidth = 0.8) +
  geom_point(color = "#1f4e79") +
  labs(
    title = "WHO estimated malaria incidence, Kenya",
    subtitle = "R replication of the annual GHO series",
    x = "Year",
    y = "Cases per 1,000 population at risk"
  ) +
  theme_minimal(base_size = 12)
ggsave(file.path(figures, "r_who_malaria_incidence_trend.png"), p_trend, width = 9, height = 4.8, dpi = 140)

# County choropleth
latest_year <- max(county$year)
latest <- county %>% filter(year == latest_year)
boundaries <- st_read(file.path(processed, "kenya_counties.geojson"), quiet = TRUE)
mapped <- boundaries %>% left_join(latest, by = "county")

p_map <- ggplot(mapped) +
  geom_sf(aes(fill = incidence_per_1000), color = "grey20", linewidth = 0.15) +
  scale_fill_distiller(palette = "YlOrRd", direction = 1, name = "Per 1,000") +
  labs(
    title = paste("Modelled P. falciparum incidence by county,", latest_year),
    subtitle = "Malaria Atlas Project release 202608; modelled estimates, not IDSR counts",
    caption = "Boundaries: geoBoundaries Kenya ADM1"
  ) +
  theme_void(base_size = 12)
ggsave(file.path(figures, "r_county_malaria_choropleth.png"), p_map, width = 8, height = 9, dpi = 140)

# Lake-endemic versus highland comparison
lake <- c("Busia", "Bungoma", "Homa Bay", "Kakamega", "Kisumu", "Migori", "Siaya", "Vihiga")
highland <- c("Kiambu", "Kirinyaga", "Nyandarua", "Nyeri", "Nairobi")
lake_vals <- latest$incidence_per_1000[latest$county %in% lake]
highland_vals <- latest$incidence_per_1000[latest$county %in% highland]
mw <- wilcox.test(lake_vals, highland_vals, alternative = "greater", exact = FALSE)

# Malaria seasonality on reported weeks only
malaria <- weekly %>%
  filter(disease == "Malaria") %>%
  mutate(month = as.integer(format(as.Date(week_start), "%m")))
kw <- kruskal.test(suspected_cases ~ factor(month), data = malaria)

monthly <- malaria %>%
  group_by(month) %>%
  summarise(median_cases = median(suspected_cases), n_weeks = n(), .groups = "drop")

p_season <- ggplot(monthly, aes(month, median_cases)) +
  geom_col(fill = "#1f4e79") +
  scale_x_continuous(breaks = 1:12) +
  labs(
    title = "Median weekly suspected malaria cases by month",
    subtitle = "Reported IDSR weeks only; missing weeks are not treated as zero",
    x = "Month",
    y = "Median suspected cases"
  ) +
  theme_minimal(base_size = 12)
ggsave(file.path(figures, "r_malaria_seasonality.png"), p_season, width = 9, height = 4.5, dpi = 140)

# Negative binomial model for reported cholera weeks
cholera <- weekly %>%
  filter(disease == "Cholera", !is.na(suspected_cases)) %>%
  mutate(
    year_c = epi_year - mean(epi_year),
    sin_week = sin(2 * pi * epi_week / 52),
    cos_week = cos(2 * pi * epi_week / 52)
  )

nb <- tryCatch(
  MASS::glm.nb(suspected_cases ~ year_c + sin_week + cos_week, data = cholera),
  error = function(e) NULL
)

nb_summary <- if (is.null(nb)) {
  list(status = "MASS not available or model failed")
} else {
  coefs <- summary(nb)$coefficients
  list(
    status = "fit",
    coefficients = coefs,
    aic = AIC(nb),
    theta = nb$theta
  )
}

results <- list(
  who_incidence_kendall_tau = unname(mk$estimate),
  who_incidence_kendall_p = mk$p.value,
  who_incidence_lm_slope = unname(coef(fit)[["year"]]),
  who_incidence_lm_p = fit_summary$coefficients["year", "Pr(>|t|)"],
  who_incidence_first = incidence$value[1],
  who_incidence_last = incidence$value[nrow(incidence)],
  lake_median = median(lake_vals),
  highland_median = median(highland_vals),
  mannwhitney_p = mw$p.value,
  seasonality_kruskal_p = kw$p.value,
  cholera_nb = nb_summary,
  completeness_note = "Annual IDSR sums are incomplete after 2019 because many weeks are absent from the public extract."
)

write_json(results, file.path(results_dir, "r_analysis.json"), pretty = TRUE, auto_unbox = TRUE, digits = 6)
print(results)
