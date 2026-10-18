"""Zeigt in einer separaten Kundenkopie «n.a.» statt «fehlt» für beendete Aufträge in der Zuordnung MA."""

import argparse
from pathlib import Path

from loguru import logger

from data_imports.workbook_assignments import mark_ended_mandates_not_applicable
from data_imports.workbook_package import WorkbookPackage
from data_imports.workbook_upgrade import _inputs
from shared_modules.config import Config


def main() -> None:
    """Ändert nur berechnete Zellen, bedingte Formate und die Katalogformel; Eingaben bleiben unverändert."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    if args.source.resolve() == args.destination.resolve():
        raise ValueError("Zuerst eine separate Ausgabekopie vorbereiten.")
    config = Config()
    package = WorkbookPackage(args.source)
    inputs = _inputs(package, config)
    changed = mark_ended_mandates_not_applicable(package)
    assert _inputs(package, config) == inputs
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    package.write(args.destination)
    logger.info("Eingaben erhalten: {}; umgestellte Rollenprüfungen: {}", len(inputs), changed)


if __name__ == "__main__":
    main()
