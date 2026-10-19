"""Bringt eine separate Kopie der Kundenmappe auf den aktuellen Stand aller Nachbesserungen."""

import argparse
from pathlib import Path

from loguru import logger

from data_imports.workbook_assignments import freeze_assignment_end_dates, mark_ended_mandates_not_applicable
from data_imports.workbook_package import WorkbookPackage
from data_imports.workbook_refinements import (
    add_display_columns,
    highlight_missing_responsible,
    mark_inactive_employees,
    refine_report_hints,
    repair_broken_references,
    replace_accordix_external_link,
)
from data_imports.workbook_reporting_scope import exclude_service_types_from_reporting
from data_imports.workbook_upgrade import _inputs
from shared_modules.config import Config


def main() -> None:
    """Alle Schritte sind wiederholbar; Eingaben bleiben gleich, eingefrorene «Gültig bis»-Werte kommen hinzu."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--repair-from", type=Path, help="Intakte frühere Fassung für #REF!-Reparaturen")
    args = parser.parse_args()
    if args.source.resolve() == args.destination.resolve():
        raise ValueError("Zuerst eine separate Ausgabekopie vorbereiten.")
    config = Config()
    package = WorkbookPackage(args.source)
    inputs = _inputs(package, config)
    steps = {}
    if args.repair_from:
        steps["#REF! repariert"] = repair_broken_references(package, WorkbookPackage(args.repair_from))
    steps["n.a. bei beendeten Aufträgen"] = mark_ended_mandates_not_applicable(package)
    steps["Gültig bis eingefroren"] = freeze_assignment_end_dates(package)
    steps["KOB ausgenommen"] = exclude_service_types_from_reporting(
        package, config.reporting.accordix_excluded_service_codes
    )
    steps["inaktive Mitarbeitende"] = mark_inactive_employees(package)
    steps["Berichtshinweise"] = refine_report_hints(package)
    steps["Zuständig hellrot"] = highlight_missing_responsible(package)
    steps["externer Accordix-Link"] = replace_accordix_external_link(package)
    steps["neue Spalten"] = add_display_columns(package)
    after = _inputs(package, config)
    moved = {key.rsplit("/", 1)[0] for key in set(after) ^ set(inputs)}
    assert moved <= {"relation_mandate_emp/valid_to"}, moved
    assert all(after[key] == value for key, value in inputs.items())
    package.write(args.destination)
    logger.info("Eingaben erhalten: {}; Schritte: {}", len(inputs), steps)


if __name__ == "__main__":
    main()
