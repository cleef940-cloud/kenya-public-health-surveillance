"""Download public source files into data/raw and write a provenance manifest."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

from kphs.config import MAP_RELEASE, RAW, SOURCES, USER_AGENT


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_url(session: requests.Session, url: str, dest: Path, timeout: int = 120) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with session.get(url, timeout=timeout, stream=True, allow_redirects=True) as response:
        response.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with tmp.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 64):
                if chunk:
                    handle.write(chunk)
        tmp.replace(dest)


def resolve_geoboundaries_url(session: requests.Session, api_url: str) -> str:
    response = session.get(api_url, timeout=60)
    response.raise_for_status()
    payload = response.json()
    url = payload.get("simplifiedGeometryGeoJSON") or payload.get("gjDownloadURL")
    if not url:
        raise RuntimeError("geoBoundaries API response did not include a GeoJSON download URL")
    return url


def download_all(force: bool = False) -> dict:
    RAW.mkdir(parents=True, exist_ok=True)
    session = _session()
    downloaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {
        "downloaded_at_utc": downloaded_at,
        "map_release": MAP_RELEASE,
        "sources": {},
    }

    for key, meta in SOURCES.items():
        dest = RAW / meta["filename"]
        url = meta["url"]
        resolved_url = url
        if key == "geoboundaries_adm1":
            resolved_url = resolve_geoboundaries_url(session, url)
        cached = dest.exists() and dest.stat().st_size > 0 and not force
        if not cached:
            print(f"Downloading {key} -> {dest.name}")
            download_url(session, resolved_url, dest)
        else:
            print(f"Using cached {dest.name}")
        manifest["sources"][key] = {
            **meta,
            "resolved_url": resolved_url,
            "local_path": f"data/raw/{dest.name}",
            "bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "downloaded_at_utc": downloaded_at,
            "from_cache": cached,
        }

    manifest_path = RAW / "download_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {manifest_path}")
    return manifest


def main() -> None:
    download_all(force=False)


if __name__ == "__main__":
    main()
