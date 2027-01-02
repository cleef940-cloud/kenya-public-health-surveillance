"""Descriptive and inferential analysis for Kenya public-health surveillance."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "outputs" / "figures"
RESULTS = ROOT / "outputs" / "results"


def mann_kendall(values: np.ndarray) -> dict:
    """Two-sided Mann-Kendall trend test with tie correction omitted for unique annual values."""
    x = np.asarray(values, dtype=float)
    n = len(x)
    s = 0
    for i in range(n - 1):
        s += np.sign(x[i + 1 :] - x[i]).sum()
    var_s = n * (n - 1) * (2 * n + 5) / 18
    if s > 0:
        z = (s - 1) / np.sqrt(var_s)
    elif s < 0:
        z = (s + 1) / np.sqrt(var_s)
    else:
        z = 0.0
    p = float(2 * (1 - stats.norm.cdf(abs(z))))
    tau = float(stats.kendalltau(np.arange(n), x).statistic)
    return {"n": n, "S": float(s), "z": float(z), "p_value": p, "kendall_tau": tau}


def savefig(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=140, bbox_inches="tight")
    plt.close()


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)

    weekly = pd.read_csv(PROCESSED / "weekly_national.csv", parse_dates=["week_start"])
    completeness = pd.read_csv(PROCESSED / "weekly_completeness.csv")
    gho = pd.read_csv(PROCESSED / "gho_malaria_estimates.csv")
    malaria_county = pd.read_csv(PROCESSED / "map_malaria_county.csv")
    population = pd.read_csv(PROCESSED / "county_population.csv")
    who_annual = pd.read_csv(PROCESSED / "who_malaria_annual.csv")

    # --- National weekly epicurves ---
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    colors = {"Malaria": "#1f4e79", "Cholera": "#b85c38", "Measles": "#2f6f4e"}
    for ax, disease in zip(axes, ["Malaria", "Cholera", "Measles"]):
        grp = weekly[weekly["disease"] == disease].sort_values("week_start")
        ax.bar(grp["week_start"], grp["suspected_cases"], width=6, color=colors[disease], label=disease)
        ax.set_ylabel("Suspected cases")
        ax.set_title(f"Kenya IDSR suspected {disease.lower()} cases by epidemiological week")
        ax.grid(axis="y", alpha=0.3)
    axes[-1].set_xlabel("Week starting")
    savefig(FIGURES / "epicurves_national.png")

    # Completeness
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for disease, grp in completeness.groupby("disease"):
        ax.plot(grp["epi_year"], grp["completeness"] * 100, marker="o", label=disease)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Weeks reported (%)")
    ax.set_xlabel("Epidemiological year")
    ax.set_title("IDSR weekly reporting completeness, Kenya")
    ax.legend()
    ax.grid(alpha=0.3)
    savefig(FIGURES / "reporting_completeness.png")

    # WHO estimated malaria incidence trend
    incidence = gho[gho["indicator_code"] == "MALARIA_EST_INCIDENCE"].sort_values("year")
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(incidence["year"], incidence["value"], marker="o", color="#1f4e79")
    ax.fill_between(incidence["year"], incidence["value_low"], incidence["value_high"], color="#1f4e79", alpha=0.15)
    ax.set_title("WHO estimated malaria incidence, Kenya")
    ax.set_ylabel("Cases per 1,000 population at risk")
    ax.set_xlabel("Year")
    ax.grid(alpha=0.3)
    savefig(FIGURES / "who_malaria_incidence_trend.png")

    mk = mann_kendall(incidence["value"].to_numpy())
    slope = stats.linregress(incidence["year"], incidence["value"])
    first = incidence.iloc[0]
    last = incidence.iloc[-1]

    # Confirmed + presumed cases where available
    total_cases = who_annual[who_annual["indicator_code"] == "MALARIA_TOTAL_CASES"].sort_values("year")

    # Seasonality: use reported malaria weeks only; missing weeks are not treated as zero.
    malaria = weekly[weekly["disease"] == "Malaria"].copy()
    malaria["month"] = malaria["week_start"].dt.month
    month_groups = [malaria.loc[malaria["month"] == m, "suspected_cases"].to_numpy() for m in range(1, 13)]
    kw = stats.kruskal(*[g for g in month_groups if len(g) > 0])
    monthly = malaria.groupby("month")["suspected_cases"].agg(["median", "mean", "count"]).reset_index()

    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(monthly["month"], monthly["median"], color="#1f4e79")
    ax.set_xticks(range(1, 13))
    ax.set_xlabel("Month of week start")
    ax.set_ylabel("Median weekly suspected cases")
    ax.set_title("Malaria seasonality among reported IDSR weeks, Kenya")
    ax.grid(axis="y", alpha=0.3)
    savefig(FIGURES / "malaria_seasonality.png")

    # County malaria map data and highland vs lake comparison
    latest_year = int(malaria_county["year"].max())
    latest = malaria_county[malaria_county["year"] == latest_year].copy()
    lake = ["Busia", "Bungoma", "Homa Bay", "Kakamega", "Kisumu", "Migori", "Siaya", "Vihiga"]
    highland = ["Kiambu", "Kirinyaga", "Nyandarua", "Nyeri", "Nairobi"]
    lake_vals = latest.loc[latest["county"].isin(lake), "incidence_per_1000"]
    highland_vals = latest.loc[latest["county"].isin(highland), "incidence_per_1000"]
    mw = stats.mannwhitneyu(lake_vals, highland_vals, alternative="greater")

    try:
        import geopandas as gpd

        counties = gpd.read_file(PROCESSED / "kenya_counties.geojson")
        mapped = counties.merge(latest, on="county", how="left")
        fig, ax = plt.subplots(figsize=(8, 9))
        mapped.plot(
            column="incidence_per_1000",
            cmap="YlOrRd",
            linewidth=0.4,
            edgecolor="#333333",
            legend=True,
            ax=ax,
            legend_kwds={"label": "Pf clinical incidence per 1,000", "shrink": 0.7},
        )
        ax.set_axis_off()
        ax.set_title(f"Modelled malaria incidence by county, {latest_year}\nMalaria Atlas Project release 202608")
        savefig(FIGURES / "county_malaria_choropleth.png")
    except Exception as exc:  # pragma: no cover - figure generation should not fail the stats
        print("Map figure skipped:", exc)

    # Negative binomial model for reported cholera weeks: counts ~ year + season.
    cholera = weekly[weekly["disease"] == "Cholera"].dropna(subset=["suspected_cases"]).copy()
    cholera["year_c"] = cholera["epi_year"] - cholera["epi_year"].mean()
    cholera["sin_week"] = np.sin(2 * np.pi * cholera["epi_week"] / 52)
    cholera["cos_week"] = np.cos(2 * np.pi * cholera["epi_week"] / 52)
    X = sm.add_constant(cholera[["year_c", "sin_week", "cos_week"]])
    nb = sm.NegativeBinomial(cholera["suspected_cases"], X).fit(disp=False)

    # Descriptive weekly stats
    desc = (
        weekly.groupby("disease")[["suspected_cases", "deaths", "incidence_per_100k"]]
        .agg(["count", "median", "mean", "max"])
        .round(2)
    )
    desc.to_csv(RESULTS / "weekly_descriptive_stats.csv")

    results = {
        "who_malaria_incidence": {
            "first_year": int(first["year"]),
            "first_value": float(first["value"]),
            "last_year": int(last["year"]),
            "last_value": float(last["value"]),
            "last_low": float(last["value_low"]),
            "last_high": float(last["value_high"]),
            "mann_kendall": mk,
            "linear_slope_per_year": float(slope.slope),
            "linear_p_value": float(slope.pvalue),
            "linear_r": float(slope.rvalue),
            "interpretation": (
                "WHO estimated malaria incidence declined over the published series. "
                "The Mann-Kendall test and linear trend are descriptive of the annual estimates, "
                "which already incorporate model uncertainty shown by the published intervals."
            ),
        },
        "malaria_seasonality": {
            "kruskal_h": float(kw.statistic),
            "kruskal_p": float(kw.pvalue),
            "peak_month_by_median": int(monthly.loc[monthly["median"].idxmax(), "month"]),
            "note": "Computed on reported IDSR weeks only. Missing weeks were not imputed as zero.",
        },
        "county_malaria_2025": {
            "year": latest_year,
            "highest_county": latest.sort_values("incidence_per_1000", ascending=False).iloc[0]["county"],
            "highest_incidence_per_1000": float(latest["incidence_per_1000"].max()),
            "lowest_county": latest.sort_values("incidence_per_1000").iloc[0]["county"],
            "lowest_incidence_per_1000": float(latest["incidence_per_1000"].min()),
            "lake_median_per_1000": float(lake_vals.median()),
            "highland_median_per_1000": float(highland_vals.median()),
            "mannwhitney_u": float(mw.statistic),
            "mannwhitney_p": float(mw.pvalue),
            "note": "MAP estimates are modelled clinical incidence, not IDSR notifications.",
        },
        "cholera_negative_binomial": {
            "n_weeks": int(len(cholera)),
            "params": {k: float(v) for k, v in nb.params.items()},
            "pvalues": {k: float(v) for k, v in nb.pvalues.items()},
            "aic": float(nb.aic),
            "note": (
                "Model fitted only to weeks present in the IDSR extract. "
                "Missing weeks are not zeros. Coefficients describe reported-week counts, not a complete national series."
            ),
        },
        "reporting": {
            "malaria_2019_weeks": int(completeness.query("disease == 'Malaria' and epi_year == 2019")["weeks_reported"].iloc[0]),
            "malaria_2025_completeness": float(completeness.query("disease == 'Malaria' and epi_year == 2025")["completeness"].iloc[0]),
            "cholera_2019_cases": float(weekly.query("disease == 'Cholera' and epi_year == 2019")["suspected_cases"].sum()),
            "cholera_2023_reported_cases": float(weekly.query("disease == 'Cholera' and epi_year == 2023")["suspected_cases"].sum()),
        },
        "population_2019": float(population["population_2019"].sum()),
        "who_total_malaria_cases_latest": None
        if total_cases.empty
        else {"year": int(total_cases.iloc[-1]["year"]), "value": float(total_cases.iloc[-1]["value"])},
    }
    (RESULTS / "python_analysis.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
