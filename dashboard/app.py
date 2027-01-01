"""Interactive Kenya public-health surveillance dashboard.

Run from the repository root:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(
    page_title="Kenya Public Health Surveillance Analytics",
    page_icon=":bar_chart:",
    layout="wide",
)


@st.cache_data
def load_data():
    weekly = pd.read_csv(PROCESSED / "weekly_national.csv", parse_dates=["week_start"])
    completeness = pd.read_csv(PROCESSED / "weekly_completeness.csv")
    population = pd.read_csv(PROCESSED / "county_population.csv")
    age_sex = pd.read_csv(PROCESSED / "county_age_sex.csv")
    malaria = pd.read_csv(PROCESSED / "map_malaria_county.csv")
    synthetic = pd.read_csv(PROCESSED / "synthetic_county_week.csv", parse_dates=["week_start"])
    pyramid = pd.read_csv(PROCESSED / "synthetic_age_sex_week.csv", parse_dates=["week_start"])
    gho = pd.read_csv(PROCESSED / "gho_malaria_estimates.csv")
    geo = json.loads((PROCESSED / "kenya_counties.geojson").read_text(encoding="utf-8"))
    return weekly, completeness, population, age_sex, malaria, synthetic, pyramid, gho, geo


def kpi(label: str, value: str, help_text: str | None = None) -> None:
    st.metric(label, value, help=help_text)


def population_pyramid(age_sex: pd.DataFrame, county: str) -> go.Figure:
    frame = age_sex if county == "All Kenya" else age_sex[age_sex["county"] == county]
    grouped = frame.groupby("age_group", as_index=False)[["male", "female"]].sum()
    order = [
        "0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39",
        "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70-74", "75-79", "80+",
    ]
    grouped["age_group"] = pd.Categorical(grouped["age_group"], order, ordered=True)
    grouped = grouped.sort_values("age_group")
    fig = go.Figure()
    fig.add_bar(y=grouped["age_group"], x=-grouped["male"], name="Male", orientation="h", marker_color="#1f4e79")
    fig.add_bar(y=grouped["age_group"], x=grouped["female"], name="Female", orientation="h", marker_color="#c47b5a")
    fig.update_layout(
        title="Census population pyramid, 2019 (observed)",
        barmode="relative",
        xaxis_title="Population",
        yaxis_title="Age group",
        bargap=0.1,
        height=460,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    fig.update_xaxes(tickvals=[-2_000_000, -1_000_000, 0, 1_000_000, 2_000_000] if county == "All Kenya" else None)
    return fig


def case_pyramid(pyramid: pd.DataFrame) -> go.Figure:
    grouped = pyramid.groupby(["age_group", "sex"], as_index=False)["synthetic_cases"].sum()
    order = [
        "0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39",
        "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70-74", "75-79", "80+",
    ]
    male = grouped[grouped["sex"] == "Male"].set_index("age_group").reindex(order)["synthetic_cases"].fillna(0)
    female = grouped[grouped["sex"] == "Female"].set_index("age_group").reindex(order)["synthetic_cases"].fillna(0)
    fig = go.Figure()
    fig.add_bar(y=order, x=-male, name="Male", orientation="h", marker_color="#1f4e79")
    fig.add_bar(y=order, x=female, name="Female", orientation="h", marker_color="#c47b5a")
    fig.update_layout(
        title="SYNTHETIC case age-sex pyramid",
        barmode="relative",
        xaxis_title="Synthetic cases",
        yaxis_title="Age group",
        bargap=0.1,
        height=460,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig


def main() -> None:
    weekly, completeness, population, age_sex, malaria, synthetic, pyramid, gho, geo = load_data()

    st.title("Kenya Public Health Surveillance Analytics")
    st.caption(
        "Public aggregate surveillance for Kenya. National weekly counts are WHO AFRO IDSR observations. "
        "County malaria rates are Malaria Atlas Project modelled estimates. "
        "County weekly curves and case age-sex pyramids are SYNTHETIC demonstration series, not Ministry of Health line lists."
    )

    counties = ["All Kenya"] + sorted(population["county"].unique())
    diseases = ["Malaria", "Cholera", "Measles"]

    with st.sidebar:
        st.header("Filters")
        disease = st.selectbox("Disease", diseases, index=0)
        county = st.selectbox("County", counties, index=0)
        min_date = weekly["week_start"].min().date()
        max_date = weekly["week_start"].max().date()
        start, end = st.slider(
            "Week starting",
            min_value=min_date,
            max_value=max_date,
            value=(min_date, max_date),
        )
        map_year = st.selectbox(
            "Malaria map year",
            sorted(malaria["year"].unique(), reverse=True),
            index=0,
        )
        st.markdown("---")
        st.markdown(
            "**Data status**\n\n"
            "- National epicurve: observed IDSR\n"
            "- County malaria map: modelled MAP\n"
            "- County weekly series: SYNTHETIC\n"
            "- Case pyramid: SYNTHETIC\n"
            "- Population pyramid: KNBS 2019 census"
        )

    start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end)
    weekly_f = weekly[
        (weekly["disease"] == disease)
        & (weekly["week_start"] >= start_ts)
        & (weekly["week_start"] <= end_ts)
    ].copy()
    synth_f = synthetic[
        (synthetic["disease"] == disease)
        & (synthetic["week_start"] >= start_ts)
        & (synthetic["week_start"] <= end_ts)
    ].copy()
    pyramid_f = pyramid[
        (pyramid["disease"] == disease)
        & (pyramid["week_start"] >= start_ts)
        & (pyramid["week_start"] <= end_ts)
    ].copy()

    if county == "All Kenya":
        curve = weekly_f.rename(columns={"suspected_cases": "cases"})
        curve_status = "Observed national IDSR"
        cases = float(curve["cases"].sum())
        deaths = float(curve["deaths"].sum())
        denom = float(population["population_2019"].sum())
    else:
        curve = synth_f[synth_f["county"] == county].rename(columns={"synthetic_cases": "cases"})
        curve_status = "SYNTHETIC county allocation"
        cases = float(curve["cases"].sum())
        deaths = float("nan")
        denom = float(population.loc[population["county"] == county, "population_2019"].iloc[0])
        pyramid_f = pyramid_f[pyramid_f["county"] == county]
        st.warning(
            f"{county} weekly counts are SYNTHETIC. They allocate the observed national IDSR total "
            "using population and published burden weights. They are not county surveillance notifications."
        )

    weeks_reported = int(weekly_f["epi_week_id"].nunique())
    incidence = cases / denom * 100_000 if denom else float("nan")
    cfr = deaths / cases if cases and pd.notna(deaths) else float("nan")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi("Suspected cases", f"{cases:,.0f}", curve_status)
    with c2:
        kpi("Deaths", "—" if county != "All Kenya" else f"{deaths:,.0f}", "Deaths are available for the national IDSR series only")
    with c3:
        kpi("Period cases / 100k", f"{incidence:,.1f}", "Cumulative cases in the selected window per 100,000. Denominator: KNBS 2019 census population")
    with c4:
        kpi("Case fatality", "—" if pd.isna(cfr) else f"{cfr * 100:.2f}%")
    with c5:
        kpi("Weeks in view", f"{weeks_reported}", "Missing IDSR weeks are omitted, not set to zero")

    left, right = st.columns((1.15, 1))
    with left:
        st.subheader("Epicurve")
        st.caption(curve_status)
        fig = go.Figure()
        fig.add_bar(
            x=curve["week_start"],
            y=curve["cases"],
            marker_color="#1f4e79",
            name="Suspected cases",
        )
        if county == "All Kenya" and curve["deaths"].notna().any():
            fig.add_scatter(
                x=curve["week_start"],
                y=curve["deaths"],
                name="Deaths",
                yaxis="y2",
                mode="lines",
                line=dict(color="#b85c38", width=2),
            )
            fig.update_layout(yaxis2=dict(overlaying="y", side="right", title="Deaths"))
        fig.update_layout(
            height=440,
            margin=dict(l=40, r=40, t=30, b=40),
            xaxis_title="Week starting",
            yaxis_title="Cases",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("County map")
        if disease == "Malaria":
            st.caption(f"MAP modelled P. falciparum incidence per 1,000, {map_year}. Not IDSR notifications.")
            map_df = malaria[malaria["year"] == map_year][["county", "incidence_per_1000", "modelled_cases"]]
            color_col = "incidence_per_1000"
            color_label = "Incidence per 1,000"
        else:
            st.caption("SYNTHETIC county totals for the selected period. Not observed county surveillance.")
            map_df = (
                synth_f.groupby("county", as_index=False)["synthetic_cases"]
                .sum()
                .merge(population[["county", "population_2019"]], on="county", how="left")
            )
            map_df["synthetic_per_100k"] = map_df["synthetic_cases"] / map_df["population_2019"] * 100_000
            color_col = "synthetic_per_100k"
            color_label = "Synthetic cases per 100,000"

        fig_map = px.choropleth(
            map_df,
            geojson=geo,
            locations="county",
            featureidkey="properties.county",
            color=color_col,
            color_continuous_scale="YlOrRd",
            labels={color_col: color_label},
        )
        fig_map.update_geos(fitbounds="locations", visible=False, projection_type="mercator")
        fig_map.update_layout(height=520, margin=dict(l=0, r=0, t=10, b=0))
        if county != "All Kenya":
            fig_map.add_scattergeo(
                geojson=geo,
                locations=[county],
                featureidkey="properties.county",
                marker=dict(size=0.1, color="rgba(0,0,0,0)"),
            )
        st.plotly_chart(fig_map, use_container_width=True)

    p1, p2 = st.columns(2)
    with p1:
        st.plotly_chart(population_pyramid(age_sex, county), use_container_width=True)
    with p2:
        st.plotly_chart(case_pyramid(pyramid_f), use_container_width=True)
        st.caption(
            "SYNTHETIC pyramid. Age and sex were not present in the public IDSR extract. "
            "Counts were allocated from census age-sex structure and illustrative disease age weights."
        )

    st.subheader("Reporting completeness and longer-term malaria trend")
    a, b = st.columns(2)
    with a:
        comp = completeness[completeness["disease"] == disease]
        fig_c = px.bar(
            comp,
            x="epi_year",
            y="completeness",
            labels={"completeness": "Share of weeks reported", "epi_year": "Year"},
            color_discrete_sequence=["#1f4e79"],
        )
        fig_c.update_yaxes(tickformat=".0%", range=[0, 1.05])
        fig_c.update_layout(height=320, margin=dict(l=40, r=20, t=20, b=40))
        st.plotly_chart(fig_c, use_container_width=True)
    with b:
        inc = gho[gho["indicator_code"] == "MALARIA_EST_INCIDENCE"]
        fig_i = go.Figure()
        fig_i.add_scatter(x=inc["year"], y=inc["value_high"], line=dict(width=0), showlegend=False)
        fig_i.add_scatter(
            x=inc["year"],
            y=inc["value_low"],
            fill="tonexty",
            fillcolor="rgba(31,78,121,0.15)",
            line=dict(width=0),
            name="Published interval",
        )
        fig_i.add_scatter(x=inc["year"], y=inc["value"], mode="lines+markers", name="Estimate", line=dict(color="#1f4e79"))
        fig_i.update_layout(
            height=320,
            margin=dict(l=40, r=20, t=20, b=40),
            yaxis_title="Per 1,000 population at risk",
            xaxis_title="Year",
        )
        st.plotly_chart(fig_i, use_container_width=True)

    with st.expander("County ranking for the current map"):
        rank = map_df.sort_values(color_col, ascending=False).reset_index(drop=True)
        rank.insert(0, "rank", rank.index + 1)
        st.dataframe(rank, use_container_width=True, hide_index=True)

    st.caption(
        "Sources: WHO AFRO Regional Health Data Hub IDSR; WHO Global Health Observatory; "
        "Malaria Atlas Project; KNBS 2019 census; geoBoundaries; World Bank. "
        "See data/README.md for URLs, licences and download dates."
    )


if __name__ == "__main__":
    main()
