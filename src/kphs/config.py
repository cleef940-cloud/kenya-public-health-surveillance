"""Project paths and public data-source catalogue."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
DICTIONARY = DATA / "dictionary"
REFERENCE = DATA / "reference"
OUTPUTS = ROOT / "outputs"
FIGURES = OUTPUTS / "figures"
SQL_DIR = ROOT / "sql"
POWERBI = ROOT / "powerbi" / "tables"
DB_PATH = PROCESSED / "surveillance.duckdb"

USER_AGENT = "kenya-public-health-surveillance/1.0 (portfolio research; public data only)"

# Each source is downloaded by scripts in kphs.download. URLs are the stable
# public endpoints used on the recorded download date.
SOURCES = {
    "idsr_malaria_cases": {
        "filename": "idsr_malaria_suspected_cases_admin0.csv",
        "url": "https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_CASES_SUSP_MALARIA_A0.csv",
        "publisher": "WHO Regional Office for Africa, Regional Health Data Hub",
        "licence": "Creative Commons Attribution (CC BY)",
        "description": "Weekly IDSR suspected malaria cases, national level, WHO African Region.",
    },
    "idsr_malaria_deaths": {
        "filename": "idsr_malaria_deaths_admin0.csv",
        "url": "https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_DEATHS_MALARIA_A0.csv",
        "publisher": "WHO Regional Office for Africa, Regional Health Data Hub",
        "licence": "Creative Commons Attribution (CC BY)",
        "description": "Weekly IDSR malaria deaths, national level, WHO African Region.",
    },
    "idsr_cholera_cases": {
        "filename": "idsr_cholera_suspected_cases_admin0.csv",
        "url": "https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_CASES_SUSP_CHOLERA_A0.csv",
        "publisher": "WHO Regional Office for Africa, Regional Health Data Hub",
        "licence": "Creative Commons Attribution (CC BY)",
        "description": "Weekly IDSR suspected cholera cases, national level, WHO African Region.",
    },
    "idsr_cholera_deaths": {
        "filename": "idsr_cholera_deaths_admin0.csv",
        "url": "https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_DEATHS_CHOLERA_A0.csv",
        "publisher": "WHO Regional Office for Africa, Regional Health Data Hub",
        "licence": "Creative Commons Attribution (CC BY)",
        "description": "Weekly IDSR cholera deaths, national level, WHO African Region.",
    },
    "idsr_measles_cases": {
        "filename": "idsr_measles_suspected_cases_admin0.csv",
        "url": "https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_CASES_SUSP_MEASLES_A0.csv",
        "publisher": "WHO Regional Office for Africa, Regional Health Data Hub",
        "licence": "Creative Commons Attribution (CC BY)",
        "description": "Weekly IDSR suspected measles cases, national level, WHO African Region.",
    },
    "idsr_measles_deaths": {
        "filename": "idsr_measles_deaths_admin0.csv",
        "url": "https://data.afro.who.int/api/data/ic/idsr_admin0/IDSR_DEATHS_MEASLES_A0.csv",
        "publisher": "WHO Regional Office for Africa, Regional Health Data Hub",
        "licence": "Creative Commons Attribution (CC BY)",
        "description": "Weekly IDSR measles deaths, national level, WHO African Region.",
    },
    "hdx_malaria_indicators": {
        "filename": "hdx_malaria_indicators_ken.csv",
        "url": "https://data.humdata.org/dataset/b239ef6c-910d-4347-ba87-2d21a23f03fa/resource/8c7932cf-f5ab-4fb9-9ec9-5bf7dcb50dcd/download/malaria_indicators_ken.csv",
        "publisher": "World Health Organization, republished on the Humanitarian Data Exchange",
        "licence": "WHO data terms; HDX dataset page for Kenya health indicators",
        "description": "Annual WHO malaria indicators for Kenya, including confirmed and presumed cases.",
    },
    "gho_malaria_est_cases": {
        "filename": "gho_MALARIA_EST_CASES_KEN.json",
        "url": "https://ghoapi.azureedge.net/api/MALARIA_EST_CASES?$filter=SpatialDim%20eq%20%27KEN%27",
        "publisher": "World Health Organization Global Health Observatory",
        "licence": "WHO GHO open data; attribution required",
        "description": "Estimated annual malaria cases, Kenya.",
    },
    "gho_malaria_est_incidence": {
        "filename": "gho_MALARIA_EST_INCIDENCE_KEN.json",
        "url": "https://ghoapi.azureedge.net/api/MALARIA_EST_INCIDENCE?$filter=SpatialDim%20eq%20%27KEN%27",
        "publisher": "World Health Organization Global Health Observatory",
        "licence": "WHO GHO open data; attribution required",
        "description": "Estimated annual malaria incidence per 1,000 population at risk, Kenya.",
    },
    "gho_malaria_est_deaths": {
        "filename": "gho_MALARIA_EST_DEATHS_KEN.json",
        "url": "https://ghoapi.azureedge.net/api/MALARIA_EST_DEATHS?$filter=SpatialDim%20eq%20%27KEN%27",
        "publisher": "World Health Organization Global Health Observatory",
        "licence": "WHO GHO open data; attribution required",
        "description": "Estimated annual malaria deaths, Kenya.",
    },
    "who_cholera_annual": {
        "filename": "who_cholera_annual_country.csv",
        "url": "https://who.maps.arcgis.com/sharing/rest/content/items/3aa7bfec5da047a7ba7d4f9bcebd0061/data",
        "publisher": "World Health Organization Global Cholera and AWD dashboard, listed on HDX",
        "licence": "Creative Commons Attribution for Intergovernmental Organisations (CC BY 3.0 IGO)",
        "description": "Current-year cumulative cholera cases and deaths by country.",
    },
    "worldbank_population": {
        "filename": "worldbank_SP_POP_TOTL_KEN.json",
        "url": "https://api.worldbank.org/v2/country/KEN/indicator/SP.POP.TOTL?format=json&per_page=100",
        "publisher": "World Bank World Development Indicators",
        "licence": "Creative Commons Attribution 4.0 (CC BY 4.0)",
        "description": "Kenya total population by year.",
    },
    "worldbank_malaria_incidence": {
        "filename": "worldbank_SH_MLR_INCD_P3_KEN.json",
        "url": "https://api.worldbank.org/v2/country/KEN/indicator/SH.MLR.INCD.P3?format=json&per_page=100",
        "publisher": "World Bank World Development Indicators, source WHO GHO",
        "licence": "Creative Commons Attribution 4.0 (CC BY 4.0)",
        "description": "Malaria incidence per 1,000 population at risk, Kenya.",
    },
    "worldbank_water": {
        "filename": "worldbank_SH_H2O_BASW_ZS_KEN.json",
        "url": "https://api.worldbank.org/v2/country/KEN/indicator/SH.H2O.BASW.ZS?format=json&per_page=100",
        "publisher": "World Bank World Development Indicators",
        "licence": "Creative Commons Attribution 4.0 (CC BY 4.0)",
        "description": "People using at least basic drinking water services (% of population), Kenya.",
    },
    "worldbank_sanitation": {
        "filename": "worldbank_SH_STA_BASS_ZS_KEN.json",
        "url": "https://api.worldbank.org/v2/country/KEN/indicator/SH.STA.BASS.ZS?format=json&per_page=100",
        "publisher": "World Bank World Development Indicators",
        "licence": "Creative Commons Attribution 4.0 (CC BY 4.0)",
        "description": "People using at least basic sanitation services (% of population), Kenya.",
    },
    "knbs_county_population": {
        "filename": "knbs_2019_population_by_county.csv",
        "url": "https://raw.githubusercontent.com/Kinjuriu/kenya-2019-census-csv/main/data/csv/kenya_2019_census_population_by_county.csv",
        "publisher": "KNBS 2019 census Volume II, machine-readable extract by Kinjuriu/kenya-2019-census-csv",
        "licence": "KNBS census extracts may be published with acknowledgement; extraction code MIT",
        "description": "2019 census population, households, land area and density by county. Checked against the KNBS PDF; national total 47,564,296.",
    },
    "hdx_county_population_crosscheck": {
        "filename": "hdx_2019_population_by_county.csv",
        "url": "https://data.humdata.org/dataset/fa58ed8d-1daa-48b6-bae1-19746c32c85f/resource/82f909ce-7358-48da-9639-8fe9c3318251/download/2019-population_census-report-per-county.csv",
        "publisher": "Kenya National Bureau of Statistics, republished on HDX",
        "licence": "Public Domain / CC0 as listed on HDX; cite KNBS 2019 census",
        "description": "HDX county census CSV used only as a cross-check. Cleaning found two internal inconsistencies versus the KNBS PDF extract (Kericho male count and Laikipia total).",
    },
    "knbs_age_sex": {
        "filename": "knbs_2019_population_by_age_sex_county.csv",
        "url": "https://raw.githubusercontent.com/Kinjuriu/kenya-2019-census-csv/main/data/csv/kenya_2019_census_population_by_age_sex_county_subcounty.csv",
        "publisher": "KNBS 2019 census Volume III, machine-readable extract by Kinjuriu/kenya-2019-census-csv",
        "licence": "KNBS census extracts may be published with acknowledgement; extraction code MIT",
        "description": "2019 census population by single year of age, sex, county and sub-county.",
    },
    "geoboundaries_adm1": {
        "filename": "geoboundaries_KEN_ADM1_simplified.geojson",
        "url": "https://www.geoboundaries.org/api/current/gbOpen/KEN/ADM1/",
        "publisher": "geoBoundaries / RCMRD GeoPortal",
        "licence": "Public Domain source boundaries; geoBoundaries asks for citation (CC BY 4.0 compatible)",
        "description": "Kenya county (ADM1) boundaries. The pipeline resolves the current simplified GeoJSON URL from the API.",
    },
    "map_metadata": {
        "filename": "map_trends_metadata.json",
        "url": "https://data.malariaatlas.org/map-platform-app-backend/api/v1/trends/metadata",
        "publisher": "Malaria Atlas Project",
        "licence": "MAP maps CC BY 3.0; cite MAP and the release used",
        "description": "MAP Trends release metadata used to pin the malaria surface release.",
    },
    "map_admin1_names": {
        "filename": "map_admin1_names.json",
        "url": "https://data.malariaatlas.org/admin-unit-metadata/admin-units/ADMIN1?mapAdmin=2023_mg_5k",
        "publisher": "Malaria Atlas Project",
        "licence": "MAP open data; cite MAP",
        "description": "MAP admin-1 unit identifiers and names.",
    },
    "map_pf_incidence_rate": {
        "filename": "map_ken_admin1_pf_incidence_rate_mean.json",
        "url": "https://data.malariaatlas.org/map-platform-app-backend/api/v1/trends/malaria/Pf_incidence-rate/admin1/mean?version=202608&iso3=KEN",
        "publisher": "Malaria Atlas Project",
        "licence": "MAP maps CC BY 3.0; modelled estimates, cite MAP release 202608",
        "description": "Modelled P. falciparum clinical incidence rate by Kenya county, release 202608.",
    },
    "map_pf_incidence_count": {
        "filename": "map_ken_admin1_pf_incidence_count_mean.json",
        "url": "https://data.malariaatlas.org/map-platform-app-backend/api/v1/trends/malaria/Pf_incidence-count/admin1/mean?version=202608&iso3=KEN",
        "publisher": "Malaria Atlas Project",
        "licence": "MAP maps CC BY 3.0; modelled estimates, cite MAP release 202608",
        "description": "Modelled P. falciparum clinical case counts by Kenya county, release 202608.",
    },
    "map_pf_incidence_rate_national": {
        "filename": "map_ken_admin0_pf_incidence_rate_mean.json",
        "url": "https://data.malariaatlas.org/map-platform-app-backend/api/v1/trends/malaria/Pf_incidence-rate/admin0/mean?version=202608&iso3=KEN",
        "publisher": "Malaria Atlas Project",
        "licence": "MAP maps CC BY 3.0; modelled estimates, cite MAP release 202608",
        "description": "Modelled national P. falciparum clinical incidence rate, Kenya, release 202608.",
    },
}

MAP_RELEASE = "202608"
RANDOM_SEED = 20270101
