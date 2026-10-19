"""Nachbesserungen vom 19.10.2026 an einer synthetischen Mappe."""

import sqlite3
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.table import Table

from data_imports.masterdata_checks import check_masterdata
from data_imports.workbook_package import WorkbookPackage
from data_imports.workbook_refinements import insert_calculated_column


def test_inserted_display_column_moves_all_references(tmp_path: Path) -> None:
    source = tmp_path / "source.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Zuordnung MA"
    sheet.append(["Beschreibung"])
    sheet.append(["Auftrag", "Name", "Ende", "Aktiv"])
    sheet.append(["mandate_id", "employee_name", "mandate_end", "mandate_active"])
    sheet.append(["A1", '="x"', "=DATE(2026,9,30)", '=IF($C4<TODAY(),"aus","an")'])
    sheet.add_table(Table(displayName="relation_mandate_emp", ref="A3:D4"))
    sheet.conditional_formatting.add("D4:D20", FormulaRule(formula=['$D4="aus"']))
    workbook.create_sheet("Andere")["A1"] = "='Zuordnung MA'!$D$4"
    workbook.save(source)

    package = WorkbookPackage(source)
    assert insert_calculated_column(
        package,
        "Zuordnung MA",
        "relation_mandate_emp",
        "employee_name",
        "mandate_start",
        "Ab",
        lambda r: f'"{r}"',
        "mandate_end",
    )
    assert not insert_calculated_column(
        package,
        "Zuordnung MA",
        "relation_mandate_emp",
        "employee_name",
        "mandate_start",
        "Ab",
        lambda r: "",
        "mandate_end",
    )
    destination = tmp_path / "result.xlsx"
    package.write(destination)
    result = load_workbook(destination)
    moved = result["Zuordnung MA"]
    assert [moved.cell(3, column).value for column in range(1, 6)] == [
        "mandate_id",
        "employee_name",
        "mandate_start",
        "mandate_end",
        "mandate_active",
    ]
    assert moved["C4"].value == '="4"'
    assert moved["E4"].value == '=IF($D4<TODAY(),"aus","an")'
    assert moved.tables["relation_mandate_emp"].ref == "A3:E4"
    assert [str(rng.sqref) for rng in moved.conditional_formatting] == ["E4:E20"]
    assert result["Andere"]["A1"].value == "='Zuordnung MA'!$E$4"


def test_inactive_employee_is_flagged_only_for_running_or_future_assignments() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE mandate (mandate_id TEXT, source_row INT, end_date TEXT, payer_id TEXT, "
        "service_requester_id TEXT, tenant_id TEXT, service_type_id TEXT, allocation TEXT, start_date TEXT)"
    )
    conn.execute(
        "CREATE TABLE relation_mandate_emp (mandate_id TEXT, employee_id TEXT, role TEXT, valid_from TEXT, "
        "valid_to TEXT, is_active INT, source_row INT)"
    )
    conn.execute("CREATE TABLE employees (emp_id TEXT, ts INT)")
    conn.execute("CREATE TABLE service_types (service_type_id, code)")
    conn.execute(
        "CREATE TABLE report (report_id, source_row, mandate_id, due_date, status, completed_date, report_form)"
    )
    conn.execute(
        "CREATE TABLE mandate_person (mandate_id, person_id, source_row, start_date, end_date, "
        "is_leaving_reason_planned, leaving_reason, custom_leaving_reason, after_leave_situation)"
    )
    conn.execute("CREATE TABLE person (person_id, source_row, gender, uma_umf, spoken_language, canton_of_residence)")
    conn.executemany("INSERT INTO employees VALUES (?,?)", [("M005", 0), ("M003", 1)])
    conn.executemany(
        "INSERT INTO mandate (mandate_id,end_date,payer_id,service_requester_id,tenant_id,service_type_id) "
        "VALUES (?,?,'P','SR','T','ST')",
        [("RUN", None), ("OLD", "2026-06-30")],
    )
    conn.executemany(
        "INSERT INTO relation_mandate_emp (mandate_id,employee_id,role,valid_from,valid_to) VALUES (?,?,?,?,?)",
        [
            ("RUN", "M005", "P", "2026-01-01", None),
            ("RUN", "M005", "S", "2025-01-01", "2025-12-31"),
            ("OLD", "M005", "P", "2026-01-01", None),
            ("RUN", "M003", "S", "2026-01-01", None),
        ],
    )
    findings = check_masterdata(conn, [], date(2026, 10, 19))
    assert [f.key for f in findings if "inaktiv" in f.message] == ["RUN/M005"]
    assert [(f.key, f.message) for f in findings if f.invariant == 41] == [("RUN", "Keine primäre Betreuungsperson")]
