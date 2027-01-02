"""End-to-end pipeline: download, clean, synthesise, validate, load SQL, export."""

from __future__ import annotations

import argparse

from kphs.database import build_database
from kphs.download import download_all
from kphs.clean import write_processed
from kphs.powerbi_export import export_powerbi_tables
from kphs.synthetic import write_synthetic
from kphs.validate import validate_processed


def run(force_download: bool = False) -> None:
    download_all(force=force_download)
    write_processed()
    write_synthetic()
    report = validate_processed()
    print("Validation:", report["status"])
    build_database()
    export_powerbi_tables()
    print("Pipeline complete.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Kenya surveillance data pipeline")
    parser.add_argument("--refresh", action="store_true", help="Re-download source files even if cached")
    args = parser.parse_args()
    run(force_download=args.refresh)


if __name__ == "__main__":
    main()
