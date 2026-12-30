"""Erkennt verlorene oder verrutschte Formeln und Eingabeprüfungen in der Kundenmappe."""

import re
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

import openpyxl
from openpyxl.utils.cell import get_column_letter, range_boundaries
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel

DERIVED_MARK = "▸"
_STRING = re.compile(r'"[^"]*"')
_REFERENCE = re.compile(r"(?<![A-Za-z0-9_])(\$?)([A-Z]{1,3})(\$?)([0-9]+)(?![0-9A-Za-z_(])")
_UNIQUE = re.compile(r"^COUNTIF\(\$?[A-Z]{1,3}\$?[0-9]+:\$?[A-Z]{1,3}\$?[0-9]+,(.+)\)=1$")


class IntegrityFinding(BaseModel):
    """Ein Strukturbefund einer Excel-Tabelle; die Werte selbst sind davon unberührt."""

    table: str
    key: str
    source_row: int | None
    message: str


def formula_pattern(formula: str, row: int) -> str:
    """Formel mit relativen Zeilen als Abstand zur eigenen Zeile, wie beim Herunterkopieren."""

    def relative(match: re.Match[str]) -> str:
        column_mark, column, row_mark, number = match.groups()
        target = number if row_mark else f"R[{int(number) - row}]"
        return f"{column_mark}{column}{row_mark}{target}"

    return _REFERENCE.sub(relative, _STRING.sub('""', formula))


def _formula(value: object) -> str | None:
    text = getattr(value, "text", value)
    return text if isinstance(text, str) and text.startswith("=") else None


def check_workbook_integrity(source: Path, keys: dict[str, list[str]]) -> list[IntegrityFinding]:
    """Prüft ▸-Spalten auf Formeln und Eingabeprüfungen auf Eindeutigkeit, die die Spalte nicht verlangt."""
    workbook = openpyxl.load_workbook(source)
    findings: list[IntegrityFinding] = []
    try:
        for sheet in workbook.worksheets:
            for name, ref in sheet.tables.items():
                if name not in keys:
                    continue
                left, top, right, bottom = range_boundaries(ref)
                assert left and top and right and bottom
                headers = {column: sheet.cell(top, column).value for column in range(left, right + 1)}
                labels = {column: str(sheet.cell(top - 1, column).value or "") if top > 1 else "" for column in headers}
                derived = [column for column, label in labels.items() if label.startswith(DERIVED_MARK)]
                inputs = [column for column in headers if column not in derived]
                rows = [
                    row
                    for row in range(top + 1, bottom + 1)
                    if any(sheet.cell(row, column).value not in (None, "") for column in inputs)
                ]
                findings += _derived_findings(sheet, name, rows, derived, labels, left)
                findings += _validation_findings(sheet, name, headers, labels, keys[name])
    finally:
        workbook.close()
    return findings


def _derived_findings(
    sheet: Worksheet, table: str, rows: list[int], derived: list[int], labels: dict[int, str], key_column: int
) -> list[IntegrityFinding]:
    patterns: dict[int, dict[int, str]] = {}
    for column in derived:
        patterns[column] = {}
        for row in rows:
            formula = _formula(sheet.cell(row, column).value)
            if formula:
                patterns[column][row] = formula_pattern(formula, row)
    usual = {column: Counter(found.values()).most_common(1)[0][0] for column, found in patterns.items() if found}
    findings = []
    for row in rows:
        lost, fixed, drifted = [], [], []
        for column in derived:
            name = f"{get_column_letter(column)} {labels[column].removeprefix(DERIVED_MARK).strip()}"
            pattern = patterns[column].get(row)
            if pattern is None:
                value = sheet.cell(row, column).value
                (lost if value in (None, "") else fixed).append(name)
            elif column in usual and pattern != usual[column]:
                drifted.append(name)
        key = str(sheet.cell(row, key_column).value or "?")
        for names, message in (
            (fixed, "▸-Formel durch festen Wert ersetzt"),
            (lost, "▸-Formel fehlt"),
            (drifted, "▸-Formel weicht von der Spalte ab"),
        ):
            if names:
                findings.append(
                    IntegrityFinding(
                        table=table,
                        key=key,
                        source_row=row,
                        message=f"{message}: {', '.join(names)}; Formel aus einer intakten Zeile kopieren",
                    )
                )
    return findings


def _validation_findings(
    sheet: Worksheet, table: str, headers: Mapping[int, object], labels: dict[int, str], keys: list[str]
) -> list[IntegrityFinding]:
    findings = []
    names = {get_column_letter(column): str(header) for column, header in headers.items()}
    shown = {get_column_letter(column): labels[column] or str(header) for column, header in headers.items()}
    for validation in sheet.data_validations.dataValidation:
        match = _UNIQUE.match((validation.formula1 or "").removeprefix("="))
        ranges = str(validation.sqref).split()
        if validation.type != "custom" or not match or not ranges:
            continue
        first_column, first_row, _, _ = range_boundaries(ranges[0])
        assert first_column and first_row
        letter = get_column_letter(first_column)
        if letter not in names:
            continue
        cells = " ".join(ranges)
        if len(keys) != 1 or names[letter] != keys[0]:
            findings.append(
                IntegrityFinding(
                    table=table,
                    key=cells,
                    source_row=first_row,
                    message=f"Eingabeprüfung verlangt eindeutige Werte in «{shown[letter]}», "
                    "obwohl sie mehrfach vorkommen dürfen; Prüfung entfernen",
                )
            )
        elif formula_pattern(match.group(1), first_row) != f"${letter}R[0]":
            findings.append(
                IntegrityFinding(
                    table=table,
                    key=cells,
                    source_row=first_row,
                    message=f"Eindeutigkeitsprüfung in «{shown[letter]}» vergleicht eine andere Zeile "
                    f"({match.group(1)}); Prüfung neu setzen",
                )
            )
    return findings
