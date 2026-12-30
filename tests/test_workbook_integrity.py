"""Verlorene Formeln und verrutschte Eingabeprüfungen fallen beim Import auf."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table

from data_imports.normalized_masterdata import normalize_codes
from data_imports.workbook_integrity import check_workbook_integrity, formula_pattern


def test_formula_pattern_keeps_absolute_rows_and_ignores_text() -> None:
    assert formula_pattern('=IF($A7="A7","",Kinder!$B$4:$B$9&$C7)', 7) == '=IF($AR[0]="","",Kinder!$B$4:$B$9&$CR[0])'


def test_lost_fixed_and_drifted_formulas_and_validations(tmp_path: Path) -> None:
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Betreuungen"
    sheet.append(["Beschreibung"])
    sheet.append(["Auftrag-Nr", "Kind-Nr", "▸ Indexkind", "▸ Familie"])
    sheet.append(["mandate_id", "person_id", "index_person_id", "family_id"])
    sheet.append(["A1", "C1", '=IF($B4="","",$B4)', '=""&$B4'])
    sheet.append(["A1", "C2", '=IF($B5="","",$B5)', '=""&$B5'])
    sheet.append(["A2", "C3", "C3", None])
    sheet.append(["A3", "C4", '=IF($B6="","",$B6)', '=""&$B8'])
    sheet.add_table(Table(displayName="mandate_person", ref="A3:D7"))
    unique = DataValidation(type="custom", formula1="COUNTIF($A$4:$A$100,$A4)=1")
    unique.add("A4:A7")
    sheet.add_data_validation(unique)
    mandates = workbook.create_sheet("Aufträge")
    mandates.append(["Beschreibung"])
    mandates.append(["Auftrag-Nr"])
    mandates.append(["mandate_id"])
    mandates.append(["A1"])
    mandates.add_table(Table(displayName="mandate", ref="A3:A4"))
    drifted = DataValidation(type="custom", formula1="COUNTIF($A$4:$A$100,$A9)=1")
    drifted.add("A4:A100")
    mandates.add_data_validation(drifted)
    source = tmp_path / "mappe.xlsx"
    workbook.save(source)

    findings = check_workbook_integrity(
        source, {"mandate_person": ["mandate_id", "person_id"], "mandate": ["mandate_id"]}
    )

    assert [(f.table, f.source_row, f.message.split(";")[0]) for f in findings] == [
        ("mandate_person", 6, "▸-Formel durch festen Wert ersetzt: C Indexkind"),
        ("mandate_person", 6, "▸-Formel fehlt: D Familie"),
        ("mandate_person", 7, "▸-Formel weicht von der Spalte ab: C Indexkind, D Familie"),
        (
            "mandate_person",
            4,
            "Eingabeprüfung verlangt eindeutige Werte in «Auftrag-Nr», obwohl sie mehrfach vorkommen dürfen",
        ),
        ("mandate", 4, "Eindeutigkeitsprüfung in «Auftrag-Nr» vergleicht eine andere Zeile ($A9)"),
    ]


def test_codes_and_roles_ignore_case_but_free_text_stays() -> None:
    record = {
        "mandate_id": " a26083",
        "person_id": "c1100",
        "role": "p",
        "family_id": "aeschbach1",
        "service_type_id": "ST01_alt",
        "notes": "a1",
    }
    assert normalize_codes(record) == {
        "mandate_id": "A26083",
        "person_id": "C1100",
        "role": "P",
        "family_id": "aeschbach1",
        "service_type_id": "ST01_alt",
        "notes": "a1",
    }
