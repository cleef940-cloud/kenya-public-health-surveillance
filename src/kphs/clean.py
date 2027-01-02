"""Clean public source files into analysis-ready tables."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from kphs.config import PROCESSED, RAW, REFERENCE
from kphs.counties import CANONICAL_COUNTIES, canonical_county, require_county
from kphs.epiweek import who_week_start, who_weeks_in_year


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def parse_number(value) -> float | None:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    text = str(value).strip().replace(",", "").replace(" ", "")
    if text == "" or text.lower() in {"nan", "none", "null", "-"}:
        return None
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1]
    number = float(text)
    return -number if negative else number


def clean_county_population(path: Path | None = None) -> pd.DataFrame:
    """Clean the KNBS Volume II county extract.

    The HDX republication of the same census table is retained as a cross-check.
    It contains two internal inconsistencies against the KNBS PDF extract:
    Kericho male population and the Laikipia county total. Rates therefore use
    the PDF-checked extract, whose county totals sum to 47,564,296.
    """
    path = path or (RAW / "knbs_2019_population_by_county.csv")
    raw = pd.read_csv(path)
    required = ["name", "total", "male", "female", "intersex", "households_total", "land_area_km2", "density_per_km2"]
    missing = [col for col in required if col not in raw.columns]
    if missing:
        raise ValueError(f"Census county file missing columns: {missing}")
    df = pd.DataFrame(
        {
            "county": raw["name"].map(require_county),
            "population_2019": raw["total"].map(parse_number),
            "male_2019": raw["male"].map(parse_number),
            "female_2019": raw["female"].map(parse_number),
            "intersex_2019": raw["intersex"].map(parse_number),
            "households_2019": raw["households_total"].map(parse_number),
            "land_area_km2": raw["land_area_km2"].map(parse_number),
            "density_per_km2": raw["density_per_km2"].map(parse_number),
        }
    )
    df["source"] = "KNBS 2019 Kenya Population and Housing Census Volume II"
    df["data_status"] = "observed_census"
    return df.sort_values("county").reset_index(drop=True)


def crosscheck_hdx_county_population(path: Path | None = None) -> pd.DataFrame:
    path = path or (RAW / "hdx_2019_population_by_county.csv")
    if not path.exists():
        return pd.DataFrame()
    raw = pd.read_csv(path)
    hdx = pd.DataFrame(
        {
            "county": raw["County"].map(require_county),
            "hdx_population_2019": raw["Total_Population19"].map(parse_number),
            "hdx_male_2019": raw["Male populatio 2019"].map(parse_number),
            "hdx_female_2019": raw["Female population 2019"].map(parse_number),
            "hdx_intersex_2019": raw["Intersex population 2019"].map(parse_number),
        }
    )
    verified = clean_county_population()
    merged = verified.merge(hdx, on="county", how="outer")
    merged["total_difference"] = merged["hdx_population_2019"] - merged["population_2019"]
    merged["male_difference"] = merged["hdx_male_2019"] - merged["male_2019"]
    merged["component_sum_hdx"] = merged["hdx_male_2019"] + merged["hdx_female_2019"] + merged["hdx_intersex_2019"]
    merged["hdx_internal_difference"] = merged["hdx_population_2019"] - merged["component_sum_hdx"]
    return merged


def _age_group(age_label: str) -> str | None:
    text = str(age_label).strip()
    if text.lower() in {"total", "not stated", "ns", "age not stated"}:
        return None
    if text.endswith("+"):
        age = int(text.replace("+", ""))
    else:
        try:
            age = int(float(text))
        except ValueError:
            return None
    if age >= 80:
        return "80+"
    lower = (age // 5) * 5
    return f"{lower}-{lower + 4}"


def clean_age_sex(path: Path | None = None) -> pd.DataFrame:
    path = path or (RAW / "knbs_2019_population_by_age_sex_county.csv")
    raw = pd.read_csv(path)
    county_rows = raw[raw["level"].str.lower() == "county"].copy()
    county_rows = county_rows[county_rows["age_kind"].str.lower() == "single"].copy()
    county_rows["county"] = county_rows["county"].map(require_county)
    county_rows["age_group"] = county_rows["age"].map(_age_group)
    county_rows = county_rows[county_rows["age_group"].notna()]
    grouped = (
        county_rows.groupby(["county", "age_group"], as_index=False)[["male", "female", "total"]]
        .sum()
        .sort_values(["county", "age_group"])
    )
    grouped["source"] = "KNBS 2019 census Volume III, county single-year ages aggregated to 5-year groups"
    grouped["data_status"] = "observed_census"
    return grouped.reset_index(drop=True)


def _idsr_value_column(df: pd.DataFrame) -> str:
    for candidate in ("suspected_cases", "deaths", "NumericValue"):
        if candidate in df.columns:
            return candidate
    numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and c not in {"EPI_YEAR", "EPI_WEEK"}]
    if not numeric:
        raise ValueError(f"No value column in IDSR file: {list(df.columns)}")
    return numeric[0]


def clean_idsr_series(path: Path, disease: str, metric: str) -> pd.DataFrame:
    raw = pd.read_csv(path)
    if "ADMIN_0_ISO3_CODE" not in raw.columns:
        raise ValueError(f"{path.name} is missing ADMIN_0_ISO3_CODE")
    kenya = raw[raw["ADMIN_0_ISO3_CODE"].astype(str).str.upper() == "KEN"].copy()
    value_col = _idsr_value_column(kenya)
    kenya["cases_or_deaths"] = pd.to_numeric(kenya[value_col], errors="coerce")
    kenya["epi_year"] = pd.to_numeric(kenya["EPI_YEAR"], errors="coerce").astype("Int64")
    kenya["epi_week"] = pd.to_numeric(kenya["EPI_WEEK"], errors="coerce").astype("Int64")
    kenya = kenya.dropna(subset=["epi_year", "epi_week", "cases_or_deaths"])
    kenya["epi_year"] = kenya["epi_year"].astype(int)
    kenya["epi_week"] = kenya["epi_week"].astype(int)
    kenya = kenya[kenya["epi_week"].between(1, 53)]
    records = []
    for row in kenya.itertuples(index=False):
        try:
            start = who_week_start(int(row.epi_year), int(row.epi_week))
        except ValueError:
            continue
        records.append(
            {
                "disease": disease,
                "metric": metric,
                "epi_year": int(row.epi_year),
                "epi_week": int(row.epi_week),
                "epi_week_id": f"{int(row.epi_year)}W{int(row.epi_week):02d}",
                "week_start": start.isoformat(),
                "value": float(row.cases_or_deaths),
                "geography": "Kenya",
                "admin_level": "national",
                "source": "WHO AFRO Regional Health Data Hub IDSR",
                "data_status": "observed_aggregate",
            }
        )
    out = pd.DataFrame.from_records(records)
    if out.empty:
        raise ValueError(f"No Kenya rows found in {path.name}")
    out = (
        out.groupby(
            [
                "disease",
                "metric",
                "epi_year",
                "epi_week",
                "epi_week_id",
                "week_start",
                "geography",
                "admin_level",
                "source",
                "data_status",
            ],
            as_index=False,
        )["value"]
        .sum()
        .sort_values(["disease", "metric", "epi_year", "epi_week"])
        .reset_index(drop=True)
    )
    return out


def build_weekly_national(population: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    series = [
        clean_idsr_series(RAW / "idsr_malaria_suspected_cases_admin0.csv", "Malaria", "suspected_cases"),
        clean_idsr_series(RAW / "idsr_malaria_deaths_admin0.csv", "Malaria", "deaths"),
        clean_idsr_series(RAW / "idsr_cholera_suspected_cases_admin0.csv", "Cholera", "suspected_cases"),
        clean_idsr_series(RAW / "idsr_cholera_deaths_admin0.csv", "Cholera", "deaths"),
        clean_idsr_series(RAW / "idsr_measles_suspected_cases_admin0.csv", "Measles", "suspected_cases"),
        clean_idsr_series(RAW / "idsr_measles_deaths_admin0.csv", "Measles", "deaths"),
    ]
    long = pd.concat(series, ignore_index=True)
    wide = long.pivot_table(
        index=["disease", "epi_year", "epi_week", "epi_week_id", "week_start"],
        columns="metric",
        values="value",
        aggfunc="sum",
    ).reset_index()
    wide.columns.name = None
    for col in ("suspected_cases", "deaths"):
        if col not in wide.columns:
            wide[col] = np.nan
    wide["cfr"] = np.where(wide["suspected_cases"] > 0, wide["deaths"] / wide["suspected_cases"], np.nan)
    national_pop_2019 = float(population["population_2019"].sum())
    wide["population_denominator"] = national_pop_2019
    wide["incidence_per_100k"] = wide["suspected_cases"] / national_pop_2019 * 100_000
    wide["week_start"] = pd.to_datetime(wide["week_start"])
    wide["month"] = wide["week_start"].dt.month
    wide["data_status"] = "observed_aggregate"
    wide["source"] = "WHO AFRO IDSR"
    wide = wide.sort_values(["disease", "week_start"]).reset_index(drop=True)

    completeness_rows = []
    for disease, grp in wide.groupby("disease"):
        years = range(int(grp["epi_year"].min()), int(grp["epi_year"].max()) + 1)
        for year in years:
            expected = who_weeks_in_year(year)
            observed = set(grp.loc[grp["epi_year"] == year, "epi_week"].astype(int))
            completeness_rows.append(
                {
                    "disease": disease,
                    "epi_year": year,
                    "weeks_expected": expected,
                    "weeks_reported": len(observed),
                    "weeks_missing": expected - len(observed),
                    "completeness": len(observed) / expected if expected else np.nan,
                }
            )
    completeness = pd.DataFrame(completeness_rows)
    return wide, completeness


def clean_hdx_malaria(path: Path | None = None) -> pd.DataFrame:
    path = path or (RAW / "hdx_malaria_indicators_ken.csv")
    raw = pd.read_csv(path)
    df = pd.DataFrame(
        {
            "indicator_code": raw["GHO (CODE)"],
            "indicator_name": raw["GHO (DISPLAY)"].astype(str).str.replace("\xa0", " ", regex=False),
            "year": pd.to_numeric(raw["STARTYEAR"], errors="coerce").astype("Int64"),
            "value": pd.to_numeric(raw["Numeric"], errors="coerce"),
            "value_low": pd.to_numeric(raw["Low"], errors="coerce"),
            "value_high": pd.to_numeric(raw["High"], errors="coerce"),
            "source": "WHO GHO via HDX Kenya malaria indicators",
            "data_status": "observed_or_estimated_as_published",
        }
    )
    return df.dropna(subset=["year"]).sort_values(["indicator_code", "year"]).reset_index(drop=True)


def clean_gho_indicator(path: Path, indicator_code: str) -> pd.DataFrame:
    payload = _read_json(path)
    rows = []
    for item in payload.get("value", []):
        if item.get("SpatialDim") != "KEN":
            continue
        rows.append(
            {
                "indicator_code": indicator_code,
                "year": int(item["TimeDim"]),
                "value": item.get("NumericValue"),
                "value_low": item.get("Low"),
                "value_high": item.get("High"),
                "display": item.get("Value"),
                "source": "WHO Global Health Observatory API",
                "data_status": "estimated_or_reported_as_published",
            }
        )
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)


def clean_world_bank(path: Path, indicator_code: str, indicator_name: str) -> pd.DataFrame:
    payload = _read_json(path)
    rows = []
    for item in payload[1]:
        rows.append(
            {
                "indicator_code": indicator_code,
                "indicator_name": indicator_name,
                "year": int(item["date"]),
                "value": item.get("value"),
                "source": "World Bank World Development Indicators",
                "data_status": "published_indicator",
            }
        )
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)


def _jsonstat_admin_year(payload: dict) -> pd.DataFrame:
    ids = payload["dimension"]["ID"]["category"]["index"]
    years = payload["dimension"]["Year"]["category"]["index"]
    values = payload["value"]
    if isinstance(values, dict):
        sequence = [values[str(i)] for i in range(len(ids) * len(years))]
    else:
        sequence = list(values)
    records = []
    n_years = len(years)
    for pos, unit_id in enumerate(ids):
        for y_pos, year in enumerate(years):
            records.append(
                {
                    "map_unit_id": str(unit_id),
                    "year": int(year),
                    "value": sequence[pos * n_years + y_pos],
                }
            )
    return pd.DataFrame(records)


def clean_map_county(names_path: Path | None = None) -> pd.DataFrame:
    names_path = names_path or (RAW / "map_admin1_names.json")
    names = _read_json(names_path)
    kenya_names = {
        str(item["id"]): item["name"]
        for item in names
        if str(item.get("iso3", "")).upper() == "KEN"
    }
    rate = _jsonstat_admin_year(_read_json(RAW / "map_ken_admin1_pf_incidence_rate_mean.json"))
    count = _jsonstat_admin_year(_read_json(RAW / "map_ken_admin1_pf_incidence_count_mean.json"))
    rate = rate.rename(columns={"value": "incidence_proportion"})
    count = count.rename(columns={"value": "modelled_cases"})
    df = rate.merge(count, on=["map_unit_id", "year"], how="outer")
    df["county_raw"] = df["map_unit_id"].map(kenya_names)
    df["county"] = df["county_raw"].map(canonical_county)
    df = df[df["county"].notna()].copy()
    # MAP Trends returns incidence as cases per person. Convert to standard rates.
    df["incidence_per_1000"] = df["incidence_proportion"] * 1000
    df["incidence_per_100k"] = df["incidence_proportion"] * 100_000
    df["source"] = "Malaria Atlas Project Trends release 202608"
    df["data_status"] = "modelled_estimate"
    df["measure"] = "Plasmodium falciparum clinical incidence"
    return df[
        [
            "county",
            "year",
            "incidence_proportion",
            "incidence_per_1000",
            "incidence_per_100k",
            "modelled_cases",
            "map_unit_id",
            "source",
            "data_status",
            "measure",
        ]
    ].sort_values(["county", "year"]).reset_index(drop=True)


def clean_map_national() -> pd.DataFrame:
    payload = _read_json(RAW / "map_ken_admin0_pf_incidence_rate_mean.json")
    years = payload["dimension"]["Year"]["category"]["index"]
    values = payload["value"]
    sequence = [values[str(i)] for i in range(len(years))] if isinstance(values, dict) else list(values)
    df = pd.DataFrame(
        {
            "year": [int(y) for y in years],
            "incidence_proportion": sequence,
        }
    )
    df["incidence_per_1000"] = df["incidence_proportion"] * 1000
    df["incidence_per_100k"] = df["incidence_proportion"] * 100_000
    df["source"] = "Malaria Atlas Project Trends release 202608"
    df["data_status"] = "modelled_estimate"
    return df


def clean_who_cholera_annual() -> pd.DataFrame:
    raw = pd.read_csv(RAW / "who_cholera_annual_country.csv")
    kenya = raw[raw["iso_3_code"].astype(str).str.upper() == "KEN"].copy()
    kenya["source"] = "WHO Global Cholera and AWD dashboard"
    kenya["data_status"] = "observed_aggregate"
    return kenya.reset_index(drop=True)


def clean_boundaries() -> None:
    import geopandas as gpd

    gdf = gpd.read_file(RAW / "geoboundaries_KEN_ADM1_simplified.geojson")
    name_col = "shapeName" if "shapeName" in gdf.columns else "NAME_1"
    gdf["county"] = gdf[name_col].map(require_county)
    gdf = gdf[["county", "geometry"]].dissolve(by="county", as_index=False)
    if gdf.crs is None:
        gdf = gdf.set_crs(4326)
    else:
        gdf = gdf.to_crs(4326)
    # Plotly's geo choropleth treats counter-clockwise exterior rings as inverted
    # fills. Clockwise exterior rings (sign=-1) render as county polygons.
    gdf["geometry"] = gdf.geometry.apply(_orient_geometry)
    out = PROCESSED / "kenya_counties.geojson"
    gdf.to_file(out, driver="GeoJSON")


def _orient_geometry(geom):
    from shapely.geometry import MultiPolygon, Polygon
    from shapely.geometry.polygon import orient

    if geom is None or geom.is_empty:
        return geom
    if isinstance(geom, Polygon):
        return orient(geom, sign=-1.0)
    if isinstance(geom, MultiPolygon):
        return MultiPolygon([orient(part, sign=-1.0) for part in geom.geoms])
    return geom


def write_processed() -> dict[str, Path]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    population = clean_county_population()
    hdx_crosscheck = crosscheck_hdx_county_population()
    age_sex = clean_age_sex()
    weekly, completeness = build_weekly_national(population)
    hdx = clean_hdx_malaria()
    gho = pd.concat(
        [
            clean_gho_indicator(RAW / "gho_MALARIA_EST_CASES_KEN.json", "MALARIA_EST_CASES"),
            clean_gho_indicator(RAW / "gho_MALARIA_EST_INCIDENCE_KEN.json", "MALARIA_EST_INCIDENCE"),
            clean_gho_indicator(RAW / "gho_MALARIA_EST_DEATHS_KEN.json", "MALARIA_EST_DEATHS"),
        ],
        ignore_index=True,
    )
    wb = pd.concat(
        [
            clean_world_bank(RAW / "worldbank_SP_POP_TOTL_KEN.json", "SP.POP.TOTL", "Total population"),
            clean_world_bank(RAW / "worldbank_SH_MLR_INCD_P3_KEN.json", "SH.MLR.INCD.P3", "Malaria incidence per 1,000 population at risk"),
            clean_world_bank(RAW / "worldbank_SH_H2O_BASW_ZS_KEN.json", "SH.H2O.BASW.ZS", "Basic drinking water services (%)"),
            clean_world_bank(RAW / "worldbank_SH_STA_BASS_ZS_KEN.json", "SH.STA.BASS.ZS", "Basic sanitation services (%)"),
        ],
        ignore_index=True,
    )
    malaria_county = clean_map_county()
    malaria_national = clean_map_national()
    cholera_annual = clean_who_cholera_annual()
    cholera_weights = pd.read_csv(REFERENCE / "cholera_county_weights_ifrc_2023.csv")
    cholera_weights["county"] = cholera_weights["county"].map(require_county)

    # County malaria rates using KNBS 2019 population and MAP modelled cases.
    malaria_county = malaria_county.merge(
        population[["county", "population_2019"]],
        on="county",
        how="left",
    )
    malaria_county["modelled_incidence_per_100k_census_pop"] = (
        malaria_county["modelled_cases"] / malaria_county["population_2019"] * 100_000
    )

    outputs = {
        "county_population": population,
        "hdx_census_crosscheck": hdx_crosscheck,
        "county_age_sex": age_sex,
        "weekly_national": weekly,
        "weekly_completeness": completeness,
        "who_malaria_annual": hdx,
        "gho_malaria_estimates": gho,
        "worldbank_indicators": wb,
        "map_malaria_county": malaria_county,
        "map_malaria_national": malaria_national,
        "who_cholera_annual": cholera_annual,
        "cholera_county_weights": cholera_weights,
    }
    paths = {}
    for name, frame in outputs.items():
        path = PROCESSED / f"{name}.csv"
        frame.to_csv(path, index=False)
        paths[name] = path
    clean_boundaries()
    paths["boundaries"] = PROCESSED / "kenya_counties.geojson"
    county_ref = pd.DataFrame({"county": CANONICAL_COUNTIES})
    county_ref.to_csv(PROCESSED / "dim_county.csv", index=False)
    return paths
