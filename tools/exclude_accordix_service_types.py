"""Nimmt in einer separaten Kundenkopie nicht meldepflichtige Leistungsarten aus den Accordix-Hinweisen aus."""

import argparse
from pathlib import Path

from loguru import logger

from data_imports.workbook_package import WorkbookPackage
from data_imports.workbook_reporting_scope import exclude_service_types_from_reporting
from data_imports.workbook_upgrade import _inputs
from shared_modules.config import Config


def main() -> None:
    """Liest die ausgenommenen Leistungsarten aus der Konfiguration; Eingaben bleiben unverändert."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    if args.source.resolve() == args.destination.resolve():
        raise ValueError("Zuerst eine separate Ausgabekopie vorbereiten.")
    config = Config()
    package = WorkbookPackage(args.source)
    inputs = _inputs(package, config)
    codes = config.reporting.accordix_excluded_service_codes
    changed = exclude_service_types_from_reporting(package, codes)
    assert _inputs(package, config) == inputs
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    package.write(args.destination)
    logger.info("Eingaben erhalten: {}; ausgenommen: {}; geänderte Formeln: {}", len(inputs), codes, changed)


if __name__ == "__main__":
    main()
