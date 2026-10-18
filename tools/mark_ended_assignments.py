"""Zuordnung MA in einer separaten Kundenkopie: «n.a.» für beendete Aufträge, «Gültig bis» wieder als Eingabe."""

import argparse
from pathlib import Path

from loguru import logger

from data_imports.workbook_assignments import freeze_assignment_end_dates, mark_ended_mandates_not_applicable
from data_imports.workbook_package import WorkbookPackage
from data_imports.workbook_upgrade import _inputs
from shared_modules.config import Config


def main() -> None:
    """Bisherige Eingaben bleiben unverändert; neu hinzu kommen nur die eingefrorenen «Gültig bis»-Werte."""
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
    frozen = freeze_assignment_end_dates(package)
    after = _inputs(package, config)
    assert {key: after[key] for key in inputs} == inputs
    assert all(key.startswith("relation_mandate_emp/valid_to/") for key in set(after) - set(inputs))
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    package.write(args.destination)
    logger.info(
        "Eingaben erhalten: {}; umgestellte Rollenprüfungen: {}; Gültig-bis-Formeln durch Werte ersetzt: {}",
        len(inputs),
        changed,
        frozen,
    )


if __name__ == "__main__":
    main()
