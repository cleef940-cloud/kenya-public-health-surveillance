"""Canonical Kenya county names and source-specific aliases."""

from __future__ import annotations

import re
import unicodedata

CANONICAL_COUNTIES = [
    "Baringo",
    "Bomet",
    "Bungoma",
    "Busia",
    "Elgeyo-Marakwet",
    "Embu",
    "Garissa",
    "Homa Bay",
    "Isiolo",
    "Kajiado",
    "Kakamega",
    "Kericho",
    "Kiambu",
    "Kilifi",
    "Kirinyaga",
    "Kisii",
    "Kisumu",
    "Kitui",
    "Kwale",
    "Laikipia",
    "Lamu",
    "Machakos",
    "Makueni",
    "Mandera",
    "Marsabit",
    "Meru",
    "Migori",
    "Mombasa",
    "Murang'a",
    "Nairobi",
    "Nakuru",
    "Nandi",
    "Narok",
    "Nyamira",
    "Nyandarua",
    "Nyeri",
    "Samburu",
    "Siaya",
    "Taita Taveta",
    "Tana River",
    "Tharaka-Nithi",
    "Trans Nzoia",
    "Turkana",
    "Uasin Gishu",
    "Vihiga",
    "Wajir",
    "West Pokot",
]

# Lake-endemic counties commonly used in Kenya malaria stratification.
LAKE_ENDEMIC = ["Busia", "Bungoma", "Homa Bay", "Kakamega", "Kisumu", "Migori", "Siaya", "Vihiga"]
HIGHLAND = ["Kiambu", "Kirinyaga", "Nyandarua", "Nyeri", "Nairobi"]

_ALIASES = {
    "tharaka": "Tharaka-Nithi",
    "tharaka nithi": "Tharaka-Nithi",
    "tharaka-nithi": "Tharaka-Nithi",
    "nairobi city": "Nairobi",
    "nairobi": "Nairobi",
    "elgeyo marakwet": "Elgeyo-Marakwet",
    "elgeyo-marakwet": "Elgeyo-Marakwet",
    "elgeyo/marakwet": "Elgeyo-Marakwet",
    "taita taveta": "Taita Taveta",
    "taita-taveta": "Taita Taveta",
    "taita/taveta": "Taita Taveta",
    "muranga": "Murang'a",
    "murang'a": "Murang'a",
    "trans nzoia": "Trans Nzoia",
    "trans-nzoia": "Trans Nzoia",
    "homabay": "Homa Bay",
    "homa bay": "Homa Bay",
    "uasin gishu": "Uasin Gishu",
    "west pokot": "West Pokot",
    "tana river": "Tana River",
}


def _fold(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("’", "'").replace("`", "'").replace("‘", "'")
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9/' -]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


_CANONICAL_BY_FOLD = {_fold(name): name for name in CANONICAL_COUNTIES}
_CANONICAL_BY_FOLD.update({_fold(alias): canon for alias, canon in _ALIASES.items()})


def canonical_county(name: str) -> str | None:
    """Return the canonical county name, or None if the label is not a county."""
    if name is None:
        return None
    folded = _fold(name)
    if folded in {"lake turkana", "lake victoria"}:
        return None
    return _CANONICAL_BY_FOLD.get(folded)


def require_county(name: str) -> str:
    canon = canonical_county(name)
    if canon is None:
        raise ValueError(f"Unrecognised Kenya county name: {name!r}")
    return canon
