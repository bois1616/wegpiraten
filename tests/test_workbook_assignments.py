"""Beendete Aufträge brauchen in der Zuordnung MA keine primäre Betreuungsperson."""

import sqlite3
from datetime import date, datetime
from xml.etree import ElementTree as ET
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.table import Table

from data_imports.masterdata_checks import check_masterdata
from data_imports.workbook_assignments import (
    PRIMARY_CHECK_TITLE,
    freeze_assignment_end_dates,
    mark_ended_mandates_not_applicable,
    mark_future_mandates_not_applicable,
)
from data_imports.workbook_package import WorkbookPackage, tag


def test_ended_mandates_show_not_applicable_without_warning(tmp_path: Path) -> None:
    source = tmp_path / "source.xlsx"
    workbook = Workbook()
    assignments = workbook.active
    assert assignments is not None
    assignments.title = "Zuordnung MA"
    assignments.append(["Beschreibung"])
    assignments.append(["Auftrag", "Mitarbeiter", "Rolle", "Ende", "Prüfung", "Primär"])
    assignments.append(["mandate_id", "employee_id", "role", "mandate_end", "role_check", "primary_mandate_id"])
    assignments.append(["A1", "M1", "P", None, '=IF($A4="","",IF(1=0,"fehlt","ok"))', ""])
    assignments.add_table(Table(displayName="relation_mandate_emp", ref="A3:F4"))
    assignments.conditional_formatting.add("E4:E2000", FormulaRule(formula=['AND($E4<>"",$E4<>"ok")']))
    mandates = workbook.create_sheet("Aufträge")
    mandates.append(["Beschreibung"])
    mandates.append(["Auftrag", "Beginn", "Ende"])
    mandates.append(["mandate_id", "start_date", "end_date"])
    mandates.append(["A1", None, None])
    mandates.add_table(Table(displayName="mandate", ref="A3:C4"))
    catalog = workbook.create_sheet("Prüfkatalog")
    catalog["D5"] = PRIMARY_CHECK_TITLE
    catalog["F5"] = "=0"
    workbook.save(source)

    package = WorkbookPackage(source)
    assert mark_ended_mandates_not_applicable(package) == 1
    assert mark_ended_mandates_not_applicable(package) == 0
    destination = tmp_path / "patched.xlsx"
    package.write(destination)

    result = load_workbook(destination)
    formula = result["Zuordnung MA"]["E4"].value
    assert formula == '=IF($A4="","",IF(AND(ISNUMBER($D4),$D4<TODAY()),"n.a.",IF(1=0,"fehlt","ok")))'
    rules = [rule.formula[0] for rng in result["Zuordnung MA"].conditional_formatting for rule in rng.rules]
    assert rules == ['AND($E4<>"",$E4<>"ok",$E4<>"n.a.")']
    assert "ISNUMBER(Aufträge!$C$4:$C$1999)" in result["Prüfkatalog"]["F5"].value
    assert "'Zuordnung MA'!$F$4:$F$2000" in result["Prüfkatalog"]["F5"].value


def test_import_does_not_require_primary_caregiver_for_ended_mandate() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE mandate (mandate_id TEXT, source_row INT, end_date TEXT, payer_id TEXT, "
        "service_requester_id TEXT, tenant_id TEXT, service_type_id TEXT, allocation TEXT, start_date TEXT, "
        "predecessor_mandate_id TEXT)"
    )
    conn.execute(
        "CREATE TABLE relation_mandate_emp (mandate_id TEXT, employee_id TEXT, role TEXT, valid_from TEXT, "
        "valid_to TEXT, is_active INT, source_row INT)"
    )
    conn.execute(
        "CREATE TABLE report (report_id, source_row, mandate_id, due_date, status, completed_date, report_form)"
    )
    conn.execute(
        "CREATE TABLE mandate_person (mandate_id, person_id, source_row, start_date, end_date, is_leaving_reason_planned, leaving_reason, custom_leaving_reason, after_leave_situation)"
    )
    conn.execute("CREATE TABLE person (person_id, source_row, gender, uma_umf, spoken_language, canton_of_residence)")
    conn.execute("CREATE TABLE service_types (service_type_id, code)")
    conn.executemany(
        "INSERT INTO mandate (mandate_id,source_row,end_date,payer_id,service_requester_id,tenant_id,service_type_id) "
        "VALUES (?,?,?,'P','SR','T','ST')",
        [("ENDED", 1, "2026-09-30"), ("OPEN", 2, None)],
    )
    findings = check_masterdata(conn, [], today=date(2026, 10, 18))
    assert [(f.key, f.invariant) for f in findings if f.invariant == 41] == [("OPEN", 41)]


def test_assignment_end_formula_becomes_input_values(tmp_path: Path) -> None:
    """Eine in «Gültig bis» eingefügte Formel wird zur Eingabe mit ihrem gespeicherten Wert."""
    source = tmp_path / "source.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    assert sheet is not None
    sheet.title = "Zuordnung MA"
    sheet.append(["Beschreibung"])
    sheet.append(["Auftrag", "Ab", "Bis"])
    sheet.append(["mandate_id", "valid_from", "valid_to"])
    sheet.append(["A1", date(2026, 1, 1), "=DATE(2026,9,30)"])
    sheet.append(["A2", date(2026, 2, 1), '=""'])
    sheet.add_table(Table(displayName="relation_mandate_emp", ref="A3:C5"))
    workbook.save(source)
    package = WorkbookPackage(source)
    root = package.read_sheet("Zuordnung MA")
    for cell in root.iter():
        if cell.get("r") == "C4":
            ET.SubElement(cell, tag("v")).text = "46295"
    package.save_sheet("Zuordnung MA", root)

    assert freeze_assignment_end_dates(package) == 2
    destination = tmp_path / "frozen.xlsx"
    package.write(destination)
    result = load_workbook(destination)["Zuordnung MA"]
    assert result["C4"].value == datetime(2026, 9, 30)
    assert result["C5"].value is None


def test_kob_is_not_reportable_even_for_reportable_payer() -> None:
    from data_imports.workbook_reporting_scope import EXCLUDED_SERVICE_TYPES, restrict_reportable_scope

    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE mandate (mandate_id TEXT, source_row INT, end_date TEXT, payer_id TEXT, "
        "service_requester_id TEXT, tenant_id TEXT, service_type_id TEXT, allocation TEXT, start_date TEXT, "
        "predecessor_mandate_id TEXT)"
    )
    conn.execute(
        "CREATE TABLE mandate_person (mandate_id, person_id, source_row, start_date, end_date, "
        "is_leaving_reason_planned, leaving_reason, custom_leaving_reason, after_leave_situation)"
    )
    conn.execute("CREATE TABLE service_types (service_type_id, code)")
    conn.execute(
        "CREATE TABLE report (report_id, source_row, mandate_id, due_date, status, completed_date, report_form)"
    )
    conn.execute("CREATE TABLE person (person_id, source_row, gender, uma_umf, spoken_language, canton_of_residence)")
    conn.execute(
        "CREATE TABLE relation_mandate_emp (mandate_id TEXT, employee_id TEXT, role TEXT, valid_from TEXT, "
        "valid_to TEXT, is_active INT, source_row INT)"
    )
    conn.executemany("INSERT INTO service_types VALUES (?,?)", [("ST01", "SPF"), ("ST09", "KOB")])
    conn.executemany(
        "INSERT INTO mandate (mandate_id,payer_id,service_type_id,service_requester_id,tenant_id) VALUES (?,'P1000',?,'SR','T')",
        [("SPF1", "ST01"), ("KOB1", "ST09")],
    )
    conn.executemany(
        "INSERT INTO mandate_person (mandate_id,person_id,end_date) VALUES (?,'C1','2026-09-30')",
        [("SPF1",), ("KOB1",)],
    )
    findings = check_masterdata(conn, ["P1000"], date(2026, 10, 18), ["KOB"])
    assert [f.key for f in findings if f.table == "mandate_person"] == ["SPF1/C1"]

    scalar = 'IF(AND($D4<>"",COUNTIF(reportable_payers,IFERROR(INDEX(Aufträge!$E$4:$E$1999,MATCH($A4,Aufträge!$A$4:$A$1999,0)),""))>0),"x","")'
    restricted = restrict_reportable_scope(scalar)
    assert restricted.count(EXCLUDED_SERVICE_TYPES) == 1 and "0,COUNTIF(non_reportable" in restricted
    assert restrict_reportable_scope(restricted) == restricted
    counted = 'SUMPRODUCT((COUNTIF(reportable_payers,IFERROR(INDEX(Aufträge!$E$4:$E$1999,MATCH(Betreuungen!$A$4:$A$1998,Aufträge!$A$4:$A$1999,0)),""))>0))'
    assert ">0)*(COUNTIF(non_reportable_service_types" in restrict_reportable_scope(counted)


def test_interim_report_after_mandate_end_points_to_successor() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE mandate (mandate_id TEXT, source_row INT, end_date TEXT, payer_id TEXT, "
        "service_requester_id TEXT, tenant_id TEXT, service_type_id TEXT, allocation TEXT, start_date TEXT, "
        "predecessor_mandate_id TEXT)"
    )
    for ddl in (
        "relation_mandate_emp (mandate_id, employee_id, role, valid_from, valid_to, is_active, source_row)",
        "service_types (service_type_id, code)",
        "report (report_id, source_row, mandate_id, due_date, status, completed_date, report_form)",
        "mandate_person (mandate_id, person_id, source_row, start_date, end_date, is_leaving_reason_planned, "
        "leaving_reason, custom_leaving_reason, after_leave_situation)",
        "person (person_id, source_row, gender, uma_umf, spoken_language, canton_of_residence)",
    ):
        conn.execute(f"CREATE TABLE {ddl}")
    conn.executemany(
        "INSERT INTO mandate (mandate_id,end_date,predecessor_mandate_id,payer_id,service_requester_id,tenant_id,"
        "service_type_id) VALUES (?,?,?,'P','SR','T','ST')",
        [("OLD", "2026-09-30", None), ("NEW", "2027-09-30", "OLD"), ("END", "2026-09-30", None)],
    )
    conn.executemany(
        "INSERT INTO report (report_id,mandate_id,due_date,status,report_form) VALUES (?,?,?,'offen',?)",
        [
            ("R1", "OLD", "2027-02-15", "Zwischenbericht"),
            ("R2", "END", "2027-02-15", "Zwischenbericht"),
            ("R3", "END", "2026-10-31", "Abschlussbericht"),
        ],
    )
    messages = {f.key: f.message for f in check_masterdata(conn, [], date(2026, 10, 19)) if "Fällig nach" in f.message}
    assert messages == {
        "R1": "Fällig nach dem Ende von OLD; Bericht auf Folgeauftrag NEW umhängen",
        "R2": "Fällig nach dem Ende von END, kein Folgeauftrag: Status «entfällt» oder Folgeauftrag erfassen",
    }


def test_report_after_mandate_end_belongs_to_primary_on_last_day() -> None:
    from reports.report_data import AssignmentPeriod, ReportAppointment, _assign

    fields = dict.fromkeys(ReportAppointment.model_fields)
    fields.update(
        report_id="R1",
        mandate_id="A1",
        due_date=date(2026, 10, 31),
        end_date=date(2026, 9, 30),
        existing_mandate="A1",
    )
    for key in ("primary_count", "assignment_basis", "employee_id", "assignment_error"):
        fields.pop(key)
    report = ReportAppointment.model_validate(fields)
    periods = [
        AssignmentPeriod(
            assignment_id="1",
            mandate_id="A1",
            employee_id="M1",
            role="P",
            valid_from="2026-01-01",
            valid_to="2026-09-30",
        ),
        AssignmentPeriod(
            assignment_id="2", mandate_id="A1", employee_id="M2", role="P", valid_from="2026-10-01", valid_to=None
        ),
    ]
    _assign(report, periods)
    assert (report.employee_id, report.assignment_basis) == ("M1", "Zuordnung MA am letzten Auftragstag")


def test_renewal_without_care_row_or_with_other_entry_is_flagged() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE mandate (mandate_id TEXT, source_row INT, end_date TEXT, payer_id TEXT, "
        "service_requester_id TEXT, tenant_id TEXT, service_type_id TEXT, allocation TEXT, start_date TEXT, "
        "predecessor_mandate_id TEXT)"
    )
    conn.execute(
        "CREATE TABLE relation_mandate_emp (mandate_id TEXT, employee_id TEXT, role TEXT, valid_from TEXT, "
        "valid_to TEXT, is_active INT, source_row INT)"
    )
    conn.execute(
        "CREATE TABLE report (report_id, source_row, mandate_id, due_date, status, completed_date, report_form)"
    )
    conn.execute(
        "CREATE TABLE mandate_person (mandate_id, person_id, source_row, start_date, end_date, is_leaving_reason_planned, leaving_reason, custom_leaving_reason, after_leave_situation)"
    )
    conn.execute("CREATE TABLE person (person_id, source_row, gender, uma_umf, spoken_language, canton_of_residence)")
    conn.execute("CREATE TABLE service_types (service_type_id, code)")
    conn.executemany(
        "INSERT INTO mandate (mandate_id,source_row,start_date,end_date,predecessor_mandate_id,payer_id,"
        "service_requester_id,tenant_id,service_type_id) VALUES (?,?,?,?,?,'P','SR','T','ST')",
        [("A1", 1, "2026-01-01", "2026-06-30", None), ("A2", 2, "2026-07-01", None, "A1")],
    )
    conn.executemany(
        "INSERT INTO mandate_person (mandate_id,person_id,source_row,start_date,end_date) VALUES (?,?,?,?,?)",
        [
            ("A1", "C1", 1, "2026-01-01", None),
            ("A1", "C2", 2, "2026-01-01", None),
            ("A1", "C3", 3, "2026-01-01", "2026-03-31"),
            ("A2", "C1", 4, "2026-07-01", None),
        ],
    )
    findings = check_masterdata(conn, [], today=date(2026, 10, 18))
    assert [(f.table, f.key, f.invariant) for f in findings if f.invariant in (21, 51)] == [
        ("mandate_person", "A2/C1", 21),
        ("mandate", "A2", 51),
    ]


def test_primary_caregiver_check_respects_future_mandate_start() -> None:
    """Künftige Aufträge brauchen heute keine P; eine spätere P wird mit Datum benannt."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE mandate (mandate_id TEXT, source_row INT, end_date TEXT, payer_id TEXT, "
        "service_requester_id TEXT, tenant_id TEXT, service_type_id TEXT, allocation TEXT, start_date TEXT, "
        "predecessor_mandate_id TEXT)"
    )
    conn.execute(
        "CREATE TABLE relation_mandate_emp (mandate_id TEXT, employee_id TEXT, role TEXT, valid_from TEXT, "
        "valid_to TEXT, is_active INT, source_row INT)"
    )
    conn.execute(
        "CREATE TABLE report (report_id, source_row, mandate_id, due_date, status, completed_date, report_form)"
    )
    conn.execute(
        "CREATE TABLE mandate_person (mandate_id, person_id, source_row, start_date, end_date, is_leaving_reason_planned, leaving_reason, custom_leaving_reason, after_leave_situation)"
    )
    conn.execute("CREATE TABLE person (person_id, source_row, gender, uma_umf, spoken_language, canton_of_residence)")
    conn.execute("CREATE TABLE service_types (service_type_id, code)")
    conn.executemany(
        "INSERT INTO mandate (mandate_id,source_row,start_date,end_date,payer_id,service_requester_id,tenant_id,"
        "service_type_id) VALUES (?,?,?,'2027-12-31','P','SR','T','ST')",
        [("FUTURE", 1, "2027-01-01"), ("GAP", 2, "2026-12-01"), ("NONE", 3, "2026-12-01")],
    )
    conn.executemany(
        "INSERT INTO relation_mandate_emp VALUES (?,'M1','P','2027-01-01','2027-12-31',1,?)",
        [("FUTURE", 1), ("GAP", 2)],
    )
    findings = check_masterdata(conn, [], today=date(2026, 12, 30))
    assert [(f.key, f.message) for f in findings if f.invariant == 41] == [
        ("GAP", "Auftrag läuft seit 01.12.2026, primäre Betreuungsperson erst ab 01.01.2027"),
        ("NONE", "Keine primäre Betreuungsperson"),
    ]


def test_future_mandates_show_not_applicable(tmp_path: Path) -> None:
    source = tmp_path / "source.xlsx"
    workbook = Workbook()
    assignments = workbook.active
    assert assignments is not None
    assignments.title = "Zuordnung MA"
    assignments.append(["Beschreibung"])
    assignments.append(["Auftrag", "Mitarbeiter", "Rolle", "Beginn", "Ende", "Prüfung", "Primär"])
    assignments.append(
        ["mandate_id", "employee_id", "role", "mandate_start", "mandate_end", "role_check", "primary_mandate_id"]
    )
    assignments.append(
        [
            "A1",
            "M1",
            "P",
            None,
            None,
            '=IF($A4="","",IF(AND(ISNUMBER($E4),$E4<TODAY()),"n.a.",IF(1=0,"fehlt","ok")))',
            "",
        ]
    )
    assignments.add_table(Table(displayName="relation_mandate_emp", ref="A3:G4"))
    mandates = workbook.create_sheet("Aufträge")
    mandates.append(["Beschreibung"])
    mandates.append(["Auftrag", "Beginn", "Ende"])
    mandates.append(["mandate_id", "start_date", "end_date"])
    mandates.append(["A1", None, None])
    mandates.add_table(Table(displayName="mandate", ref="A3:C4"))
    catalog = workbook.create_sheet("Prüfkatalog")
    catalog["D5"] = PRIMARY_CHECK_TITLE
    catalog["F5"] = "=0"
    workbook.save(source)

    package = WorkbookPackage(source)
    assert mark_future_mandates_not_applicable(package) == 1
    assert mark_future_mandates_not_applicable(package) == 0
    destination = tmp_path / "patched.xlsx"
    package.write(destination)

    result = load_workbook(destination)
    assert result["Zuordnung MA"]["F4"].value == (
        '=IF($A4="","",IF(OR(AND(ISNUMBER($E4),$E4<TODAY()),AND(ISNUMBER($D4),$D4>TODAY())),"n.a.",'
        'IF(1=0,"fehlt","ok")))'
    )
    assert "(1-ISNUMBER(Aufträge!$B$4:$B$1999)*(Aufträge!$B$4:$B$1999>TODAY()))" in result["Prüfkatalog"]["F5"].value
