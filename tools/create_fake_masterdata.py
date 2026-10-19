"""Faker-Testmappe mit aktueller Kundenstruktur, aber ohne übernommene Kundendaten.

Aufruf: PYTHONPATH=src python tools/create_fake_masterdata.py --template ... --output ...
Benötigt Faker aus den Entwicklungsabhängigkeiten; Seed und Bezugsmonat sind festlegbar.
"""

import argparse
import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from faker import Faker
from openpyxl.utils.cell import column_index_from_string, get_column_letter, range_boundaries
from openpyxl.utils.datetime import to_excel

from data_imports.normalized_masterdata import OPTIONAL_TABLES, TABLES
from data_imports.workbook_layout import finish_input_presentation
from data_imports.workbook_package import (
    NS,
    WorkbookPackage,
    cell_map,
    expand_shared_formulas,
    serialize,
    set_cell,
    tag,
)
from shared_modules.config import Config


def fake_records(seed: int = 20261012) -> tuple[dict[str, list[dict]], list[dict]]:
    """Zufällige Stammdaten, deterministische fachliche Situationen und erwartete Effekte."""
    fake = Faker("de_CH")
    fake.seed_instance(seed)
    records = {name: [] for name in TABLES | OPTIONAL_TABLES}
    cases = []
    for i in range(1, 9):
        records["masterdata_employee"].append(
            dict(
                employee_id=f"M9{i:03d}",
                first_name=fake.first_name(),
                last_name="TEST " + fake.last_name(),
                fte=1 if i < 5 else 0.6,
                TS=i != 7,
                notes="Synthetischer Mitarbeiter; M9007 ohne Erfassungsbögen, M9008 ohne Auftrag",
            )
        )
    for i in range(1, 5):
        records["masterdata_payer"].append(
            dict(
                payer_id="P1000" if i == 1 else f"P9{i:03d}",
                name="TEST " + fake.company(),
                street=fake.street_address(),
                zip_code=fake.postcode(),
                city=fake.city(),
                billing_email=f"zahler{i}@example.invalid",
                notes="Synthetisch; P9004 ist Privatkunde",
            )
        )
        records["masterdata_service_requester"].append(
            dict(service_requester_id=f"SR9{i:03d}", name="TEST " + fake.company())
        )
        records["masterdata_contact_person"].append(
            dict(
                contact_person_id=f"AP9{i:03d}",
                service_requester_id=f"SR9{i:03d}",
                gender="Frau" if i % 2 else "Herr",
                first_name=fake.first_name(),
                last_name="TEST " + fake.last_name(),
                phone=f"+41 00 000 00 {i:02d}",
                email=f"kontakt{i}@example.invalid",
                notes="Synthetische Ansprechperson",
            )
        )
    records["masterdata_tenant"] = [
        dict(
            tenant_id="T9001",
            name="TEST Büro",
            tenant_street=fake.street_address(),
            tenant_zip=fake.postcode(),
            tenant_city=fake.city(),
            tenant_iban=fake.iban(),
        )
    ]
    records["service_types"] = [
        dict(
            service_type_id=sid,
            code=code,
            description="TEST " + code,
            hourly_rate=rate,
            km_rate=0.7,
            rundung=1,
            from_date=datetime(2026, 1, 1),
        )
        for sid, code, rate in [
            ("ST01", "SPF", 100),
            ("ST04", "UWB (Begleitung Individuell)", 120),
            ("ST09", "Privat", 90),
            ("ST999", "SONST", 0),
        ]
    ]
    for i in range(1, 26):
        records["person"].append(
            dict(
                person_id=f"C9{i:03d}",
                short_code=f"T{i:03d}",
                last_name="TEST " + fake.last_name(),
                first_name=fake.first_name(),
                date_of_birth=datetime(2010 + i % 10, i % 12 + 1, 10),
                gender=("w", "m", "d")[i % 3],
                uma_umf="Nein",
                spoken_language="DE",
                canton_of_residence="BE",
                residence_legal_guardian=fake.city(),
                residence_street=fake.street_address(),
                residence_zip_code=fake.postcode(),
                residence_city=fake.city(),
                residence_phone=f"+41 00 100 00 {i:02d}",
                notes="Vollständig synthetisches Kind",
            )
        )
    persons = records["person"]
    for i in (0, 1):
        persons[i]["family_id"] = "TEST Geschwistergruppe"
        persons[i]["last_name"] = "TEST Geschwister"
    persons[0]["date_of_birth"] = datetime(2012, 1, 1)
    persons[1]["date_of_birth"] = datetime(2017, 1, 1)
    for i in range(1, 9):
        records["related_person"].append(
            dict(
                related_person_id=f"BP9{i:03d}",
                first_name=fake.first_name(),
                last_name="TEST " + fake.last_name(),
                street=fake.street_address(),
                zip_code=fake.postcode(),
                city=fake.city(),
                phone=f"+41 00 200 00 {i:02d}",
                email=f"bezug{i}@example.invalid",
                notes="Synthetische Bezugsperson",
            )
        )
    records["person_related_person"] = [
        dict(
            relationship_id=f"KB9{i:03d}",
            person_id=child,
            related_person_id=adult,
            role=role,
            is_legal_guardian=guardian,
            notes="TEST: gemeinsame Erwachsene, unterschiedliche Rollen/Sorgeberechtigung",
        )
        for i, (child, adult, role, guardian) in enumerate(
            [
                ("C9001", "BP9001", "Mutter", "Ja"),
                ("C9002", "BP9001", "Mutter", "Ja"),
                ("C9001", "BP9002", "Vater", "Nein"),
                ("C9002", "BP9002", "Vater", "Unbekannt"),
                ("C9003", "BP9003", "Beistand", "Ja"),
                ("C9004", "BP9004", "Pflegeperson", "Nein"),
                ("C9005", "BP9001", "Bezugsperson", "Nein"),
                ("C9006", "BP9005", "Sonstige", "Unbekannt"),
                ("C9999", "BP9999", "falsch", "Vielleicht"),
            ],
            1,
        )
    ]
    records["placement"] = [
        dict(
            placement_id="PL9001",
            person_id="C9004",
            placement_type="Pflegefamilie",
            place_name="TEST Pflegefamilie",
            street=fake.street_address(),
            zip_code=fake.postcode(),
            city=fake.city(),
            phone="+41 00 300 00 01",
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 7, 31),
        ),
        dict(
            placement_id="PL9002",
            person_id="C9004",
            placement_type="Einrichtung",
            place_name="TEST Einrichtung",
            street=fake.street_address(),
            zip_code=fake.postcode(),
            city=fake.city(),
            phone="+41 00 300 00 02",
            start_date=datetime(2026, 8, 1),
        ),
        dict(placement_id="PL9003", person_id="C9005", place_name="TEST Datum unbekannt"),
        dict(
            placement_id="PL9004",
            person_id="C9999",
            start_date=datetime(2026, 12, 1),
            end_date=datetime(2026, 1, 1),
            notes="TEST: unbekanntes Kind und umgekehrter Zeitraum",
        ),
    ]

    def mandate(i: int, title: str, expectation: str, **changes: object) -> dict:
        row = dict(
            mandate_id=f"A269{i:02d}",
            service_type_id="ST01",
            service_requester_id="SR9001",
            contact_person_id="AP9001",
            payer_id="P1000",
            tenant_id="T9001",
            application_number=f"260101{i:03d}",
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2027, 12, 31),
            allowed_travel_time=0.5,
            allowed_direct_effort=10,
            allowed_indirect_effort=5,
            allocation="Einvernehmlich über Sozialdienst",
            notes=f"F{i:02d}: {title}",
        )
        row.update(changes)
        records["mandate"].append(row)
        records["mandate_person"].append(
            dict(mandate_id=row["mandate_id"], person_id=f"C9{min(i, 25):03d}", start_date=row["start_date"])
        )
        records["relation_mandate_emp"].append(dict(mandate_id=row["mandate_id"], employee_id="M9001", role="P"))
        cases.append(dict(case=f"F{i:02d}", title=title, mandate=row["mandate_id"], expected=expectation))
        return row

    definitions = [
        ("Normalfall", "Eindeutig M9001, offene Oktober-Fälligkeit"),
        ("Geschwister", "Gemeinsame Familie und Eltern, jüngstes Kind ist Indexkind"),
        ("Parallelauftrag", "Eigenständiger Auftrag desselben Kindes mit anderer Leistungsart"),
        ("Vorauftrag", "Abgeschlossene Bewilligung, Abschlussbericht mit Nachfolger als Hinweis"),
        ("Folgeauftrag", "Vorgänger A26904, Betreuungseintritt bleibt erhalten"),
        ("Drei Zuständigkeitsphasen", "31.07. M9001, 01.08./Oktober M9002, ab 01.01.2027 M9003"),
        ("Rückkehr und Vertretung", "M9001 kehrt 2027 zurück; je Monat/Paar nur ein Bogen"),
        ("P-Überschneidung", "Keine willkürliche Berichtszuteilung; Befund"),
        ("P-Lücke", "Oktober-Bericht bleibt unzugeordnet"),
        ("Keine P-Rolle", "S erzeugt keinen Berichtszuständigen"),
        ("Keine MA-Zuordnung", "Auftrag ohne Mitarbeiter als Befund"),
        ("Unbekannter Mitarbeiter", "M9999 als unbekannter Verweis, kein zugeordnetes Reporting"),
        ("Ungültige Zeiträume", "Textdatum und Ende vor Beginn als Befunde"),
        ("Privatkunde", "Eigene Kostenträger-Mail, keine KJA-Geschäftsnummer erforderlich"),
        ("Unvollständiger Auftrag", "Kostenträger, Leistungsbesteller, Ansprechperson und Nummer fehlen"),
        ("KJA-Platzhalternummer", "Unzulässige Geschäftsnummer sichtbar"),
        ("Geplanter Austritt", "Geplant Ja braucht keinen Austrittsgrund"),
        ("Ungeplanter Austritt", "Nein ohne Grund ergibt Befund"),
        ("Anderer Austrittsgrund", "Fehlender Freitext ergibt Befund"),
        ("Bewilligung abgelaufen", "Betreuung weiterhin offen; keine Oktober-Bögen"),
        ("Zukünftiger Auftrag", "Kein Oktober-Bogen vor Beginn"),
        ("TS-Schalter aus", "M9007 erhält keine Bögen; kann trotzdem Berichtszuständiger sein"),
        ("Intervall ohne Termine", "Sechs Monate erzeugen keine neuen Berichtszeilen"),
        ("Berichtsstatus und Termine", "Überfällig, erledigt, entfällt, fehlende Fälligkeit/Erledigt-Datum"),
        ("Fehlende Stammdaten", "Unbekannte Leistungsart/Standort; keine brauchbare Ausgabe erzwingen"),
        ("Bericht nach Auftragsende", "Bericht am 15.10. trotzdem zuständig, sofern P gültig"),
    ]
    for i, (title, expectation) in enumerate(definitions, 1):
        mandate(i, title, expectation)
    m = records["mandate"]
    m[2].update(service_type_id="ST04")
    records["mandate_person"][2]["person_id"] = "C9001"
    records["mandate_person"].append(dict(mandate_id="A26902", person_id="C9001", start_date=datetime(2026, 1, 1)))
    m[3]["end_date"] = datetime(2026, 9, 30)
    m[4].update(start_date=datetime(2026, 10, 1), predecessor_choice="A26904")
    records["mandate_person"][4]["start_date"] = datetime(2026, 1, 1)
    records["mandate_person"][4]["person_id"] = "C9004"
    m[13].update(
        payer_id="P9004",
        service_requester_id="SR9004",
        contact_person_id="AP9004",
        service_type_id="ST09",
        application_number="Privatvertrag",
    )
    m[14].update(payer_id=None, service_requester_id=None, contact_person_id=None, application_number=None)
    m[15]["application_number"] = "wird nachgereicht"
    for i in (16, 17, 18):
        records["mandate_person"][i].update(
            end_date=datetime(2026, 9, 30), is_leaving_reason_planned="Ja" if i == 16 else "Nein"
        )
    records["mandate_person"][18]["leaving_reason"] = "Anderer"
    m[19]["end_date"] = datetime(2026, 9, 30)
    m[20]["start_date"] = datetime(2026, 11, 1)
    records["mandate_person"][20]["start_date"] = datetime(2026, 11, 1)
    m[22].update(report_cadence="periodisch", report_interval_months=6)
    m[24].update(service_type_id="ST_UNBEKANNT", tenant_id="T_UNBEKANNT")
    m[25]["end_date"] = datetime(2026, 9, 30)
    assignments = records["relation_mandate_emp"]
    assignments[:] = [
        r for r in assignments if r["mandate_id"] not in {"A26906", "A26907", "A26908", "A26909", "A26911", "A26913"}
    ]
    for i in (6, 7):
        for emp, start, end in [
            ("M9001", datetime(2026, 1, 1), datetime(2026, 7, 31)),
            ("M9002", datetime(2026, 8, 1), datetime(2026, 12, 31)),
            ("M9003" if i == 6 else "M9001", datetime(2027, 1, 1), None),
        ]:
            assignments.append(
                dict(mandate_id=f"A269{i:02d}", employee_id=emp, role="P", valid_from=start, valid_to=end)
            )
    assignments += [
        dict(
            mandate_id="A26907",
            employee_id="M9002",
            role="S",
            valid_from=datetime(2026, 10, 1),
            valid_to=datetime(2026, 10, 31),
        ),
        dict(mandate_id="A26908", employee_id="M9001", role="P", valid_from=datetime(2026, 1, 1)),
        dict(mandate_id="A26908", employee_id="M9002", role="P", valid_from=datetime(2026, 10, 1)),
        dict(mandate_id="A26909", employee_id="M9001", role="P", valid_to=datetime(2026, 9, 30)),
        dict(mandate_id="A26909", employee_id="M9002", role="P", valid_from=datetime(2026, 11, 1)),
        dict(mandate_id="A26913", employee_id="M9001", role="P", valid_from="kein Datum"),
        dict(
            mandate_id="A26913",
            employee_id="M9002",
            role="S",
            valid_from=datetime(2026, 12, 1),
            valid_to=datetime(2026, 1, 1),
        ),
    ]
    for r in assignments:
        if r["mandate_id"] == "A26910":
            r["role"] = "S"
        if r["mandate_id"] == "A26912":
            r["employee_id"] = "M9999"
        if r["mandate_id"] == "A26922":
            r["employee_id"] = "M9007"
    for i in range(1, 27):
        if i == 23:
            continue
        records["report"].append(
            dict(
                report_id=f"R9{i:03d}",
                mandate_choice=f"A269{i:02d}",
                report_form="Abschlussbericht" if i == 4 else "Bericht",
                due_date=datetime(2026, 10, 15),
                status="offen",
                notes=f"F{i:02d}: expliziter Testbericht",
            )
        )
    for i, mid, day, form, status, completed in [
        (101, "A26906", datetime(2026, 7, 31), "Bericht", "offen", None),
        (102, "A26906", datetime(2026, 8, 1), "Bericht", "offen", None),
        (103, "A26906", datetime(2026, 12, 31), "Bericht", "offen", None),
        (104, "A26906", datetime(2027, 1, 1), "Bericht", "offen", None),
        (105, "A26924", datetime(2026, 10, 20), "Zwischenbericht", "offen", None),
        (106, "A26924", datetime(2026, 10, 20), "Abschlussbericht", "offen", None),
        (107, "A26924", datetime(2026, 9, 1), "Bericht", "offen", None),
        (108, "A26924", datetime(2026, 10, 1), "Bericht", "erledigt", datetime(2026, 10, 2)),
        (109, "A26924", datetime(2026, 10, 2), "Bericht", "entfällt", None),
        (110, "A26924", None, "Bericht", "offen", None),
        (111, "A26924", datetime(2026, 10, 3), "Bericht", "erledigt", None),
        (112, "A26999", datetime(2026, 10, 5), "Bericht", "offen", None),
    ]:
        records["report"].append(
            dict(
                report_id=f"R9{i:03d}",
                mandate_choice=mid,
                due_date=day,
                report_form=form,
                status=status,
                completed_date=completed,
                notes="F24: expliziter Sonderfall",
            )
        )
    records["report"].append(
        dict(records["report"][0], notes="ABSICHTLICH DOPPELTE BERICHTNUMMER; zweite Zeile wird ausgelassen")
    )
    persons[23].update(gender="Frau", canton_of_residence="Bern", social_security_number="TEST-AHV-DOPPELT")
    persons[24]["social_security_number"] = "TEST-AHV-DOPPELT"
    records["related_person"][7]["email"] = "ungueltig"
    records["masterdata_contact_person"][3]["email"] = "ungueltig"
    cases += [
        dict(
            case="F27",
            title="Bezugspersonen und Platzierungen",
            mandate="A26904/A26905",
            expected="Gemeinsame Erwachsene erzeugen keine Familie; bekannte und unbekannte Platzierungszeiträume",
        ),
        dict(
            case="F28",
            title="Doppelte IDs und falsche Codes",
            mandate="R9001/C9024/C9025",
            expected="Doppelte Bericht-ID wird ausgelassen; Code- und AHV-Hinweise",
        ),
        dict(
            case="F29",
            title="Kontaktfehler",
            mandate="BP9008/AP9004/KB9009/PL9004",
            expected="Ungültige E-Mail, Rolle, Sorgeberechtigung, Referenzen und Datumsgrenzen als Befunde",
        ),
    ]
    return records, cases


def write_fake(template: Path, output: Path, config: Config, seed: int = 20261012) -> dict:
    """Native Struktur beibehalten, sämtliche bisherigen Datensätze und Caches ersetzen."""
    if template.resolve() == output.resolve():
        raise ValueError("Die Vorlage darf nicht überschrieben werden.")
    package = WorkbookPackage(template)
    records, cases = fake_records(seed)
    table_map = TABLES | OPTIONAL_TABLES
    # Alle alten Shared Strings zunächst inline auflösen; danach entfällt der gesamte Speicher.
    for title in package.sheets:
        root = package.read_sheet(title)
        expand_shared_formulas(root)
        for cell in root.findall(".//m:c", NS):
            formula = cell.find(tag("f"))
            if formula is not None:
                for child in list(cell):
                    if child.tag != tag("f"):
                        cell.remove(child)
                cell.attrib.pop("t", None)
            elif cell.get("t") == "s":
                text = package.value(cell)
                for child in list(cell):
                    cell.remove(child)
                cell.set("t", "inlineStr")
                ET.SubElement(ET.SubElement(cell, tag("is")), tag("t")).text = text
        if title in ("Anleitung", "Klienten (alt)"):
            root.find(tag("sheetData")).clear()
            for node in list(root):
                if node.tag in (tag("mergeCells"), tag("hyperlinks")):
                    root.remove(node)
        if title == "Hilfsdaten":
            set_cell(root, "R4", "TEST: kein Cloudpfad")
            set_cell(root, "R5", "TEST: keine Quelldaten")
        if title == "Prüfungen":
            for row in range(7, 66):
                set_cell(root, f"G{row}", "")
        if title == "Prüfkatalog":
            for row in range(4, 63):
                set_cell(root, f"H{row}", "Synthetischer Prüfkatalog; fachliche Negativfälle absichtlich enthalten")
        for node in list(root):
            if node.tag in (tag("legacyDrawing"), tag("drawing"), tag("hyperlinks")):
                root.remove(node)
        package.save_sheet(title, root)
    for table_name, (_, entity) in table_map.items():
        path, table = package.table(table_name)
        title = next(s for s in package.sheets if table_name in _tables_on_sheet(package, s))
        root = package.read_sheet(title)
        fields = [c.get("name") for c in table.find(tag("tableColumns"))]
        left, top, right, bottom = range_boundaries(table.get("ref"))
        cells = cell_map(root)
        input_fields = {f.excel_column for f in config.models[entity].fields if f.excel_column}
        input_fields |= {"mandate_choice", "predecessor_choice"}
        # Berechnete Fremdschlüssel bleiben Formeln, auch wenn sie importiert werden.
        derived_keys = (
            {"mandate_id"}
            if table_name == "report"
            else {"predecessor_mandate_id"}
            if table_name == "mandate"
            else set()
        )
        # Checkbox-Eingaben können TRUE()/FALSE()-Formeln enthalten und sind trotzdem Eingaben.
        input_fields = {f for f in input_fields if f in fields and f not in derived_keys}
        input_styles = {
            field: (
                cells[f"{get_column_letter(left + fields.index(field))}{top + 1}"].get("s", "25")
                if f"{get_column_letter(left + fields.index(field))}{top + 1}" in cells
                else "25"
            )
            for field in input_fields
        }
        for column in table.find(tag("tableColumns")):
            if column.get("name") in input_fields:
                for node in list(column):
                    if node.tag == tag("calculatedColumnFormula"):
                        column.remove(node)
        for ref, cell in list(cells.items()):
            column, row = re.fullmatch(r"([A-Z]+)(\d+)", ref).groups()
            number = column_index_from_string(column)
            field = fields[number - left] if left <= number <= right else None
            if int(row) > top and left <= number <= right and (cell.find(tag("f")) is None or field in input_fields):
                set_cell(root, ref, "")
        for index, record in enumerate(records[table_name], top + 1):
            for field in input_fields:
                ref = f"{get_column_letter(left + fields.index(field))}{index}"
                value = record.get(field)
                cell = set_cell(root, ref, "" if value is None else str(value), input_styles[field])
                cell.set("s", input_styles[field])
                if isinstance(value, (int, float, bool, datetime)):
                    for child in list(cell):
                        cell.remove(child)
                    cell.attrib.pop("t", None)
                    if isinstance(value, bool):
                        cell.set("t", "b")
                    number = (
                        to_excel(value)
                        if isinstance(value, datetime)
                        else int(value)
                        if isinstance(value, bool)
                        else value
                    )
                    ET.SubElement(cell, tag("v")).text = str(number)
        end = max(top + 1, top + len(records[table_name]))
        reference = f"{get_column_letter(left)}{top}:{get_column_letter(right)}{end}"
        table.set("ref", reference)
        auto = table.find(tag("autoFilter"))
        if auto is not None:
            auto.set("ref", reference)
        package.put_table(path, table)
        package.save_sheet(title, root)
    root = package.read_sheet("Anleitung")
    styles = ET.fromstring(package.parts["xl/styles.xml"])
    formats = styles.find(tag("cellXfs"))
    body_style = deepcopy(formats[25])
    body_style.set("numFmtId", "0")
    body_style.set("applyAlignment", "1")
    alignment = body_style.find(tag("alignment"))
    if alignment is None:
        alignment = ET.Element(tag("alignment"))
        body_style.insert(0, alignment)
    alignment.set("wrapText", "1")
    alignment.set("vertical", "top")
    body_index = str(len(formats))
    formats.append(body_style)
    formats.set("count", str(len(formats)))
    package.parts["xl/styles.xml"] = serialize(styles, package.parts["xl/styles.xml"])
    instructions = [
        (
            "FAKER-TESTDATEI: KEINE KUNDENDATEN",
            f"Seed {seed}; Bezugsmonat 2026-10. Nicht als produktive Stammdatei einsetzen.",
        ),
        (
            "Testumfang",
            "29 dokumentierte Situationen; technische Formeln bleiben intakt, fachliche Fehler sind absichtlich enthalten.",
        ),
        (
            "Zuordnung MA",
            "A:E sind Eingaben. Beim Wechsel alte Zeile beenden, neue anlegen, historische Rollen/Zeilen behalten. Grenzen gelten einschliesslich.",
        ),
        (
            "Berichte",
            "A:G sind Eingaben; H:T berechnet. Nur ausdrücklich eingetragene Termine erscheinen. Das 6-Monats-Intervall erzeugt keine Zeilen.",
        ),
        (
            "Kommentare",
            "Prüfungen G direkt bearbeiten. Feste IDs verhindern das Verrutschen beim Erledigen und Sortieren.",
        ),
        (
            "Nicht hineinkopieren",
            "Nur Eingabefelder pflegen. Graue berechnete Spalten nicht überschreiben. Datei zuerst in Windows Excel neu berechnen und prüfen.",
        ),
        (
            "Noch offener Ausbau",
            "Der vollständige Klientenreport nach P ohne Berichtstermine (DM-87) ist noch nicht umgesetzt. F23 prüft diesen bewusst fehlenden Terminfall.",
        ),
    ]
    for row, (title, text) in enumerate(
        instructions + [(c["case"] + ": " + c["title"], c["mandate"] + " — " + c["expected"]) for c in cases], 1
    ):
        set_cell(root, f"A{row}", title, "22")
        set_cell(root, f"B{row}", text, body_index)
        row_node = next(node for node in root.find(tag("sheetData")) if node.get("r") == str(row))
        row_node.set("ht", "48")
        row_node.set("customHeight", "1")
    merges = ET.Element(tag("mergeCells"))
    for row in range(1, len(instructions) + len(cases) + 1):
        ET.SubElement(merges, tag("mergeCell"), {"ref": f"A{row}:F{row}" if row == 1 else f"B{row}:F{row}"})
    merges.set("count", str(len(merges)))
    root.insert(list(root).index(root.find(tag("sheetData"))) + 1, merges)
    package.save_sheet("Anleitung", root)
    finish_input_presentation(package)
    # Historische Notizen, Bilder, Metadaten und globale Shared Strings gehören nicht in die Fake-Datei.
    removed = {
        p
        for p in package.parts
        if any(
            k in p.lower()
            for k in ("sharedstrings.xml", "comments", "vmldrawing", "/drawings/", "/media/", "docprops/")
        )
    }
    for path in list(package.parts):
        if path.endswith(".rels"):
            relations = ET.fromstring(package.parts[path])
            for relation in list(relations):
                if any(
                    k in relation.get("Type", "").lower()
                    for k in (
                        "sharedstrings",
                        "comments",
                        "vmldrawing",
                        "drawing",
                        "metadata",
                        "custom-properties",
                        "hyperlink",
                    )
                ) or "docProps/" in relation.get("Target", ""):
                    relations.remove(relation)
            package.parts[path] = serialize(relations, package.parts[path])
    for relation in list(package.rels):
        if "sharedStrings" in relation.get("Type", ""):
            package.rels.remove(relation)
    content = ET.fromstring(package.parts["[Content_Types].xml"])
    for node in list(content):
        if node.get("PartName", "").lstrip("/") in removed:
            content.remove(node)
    package.parts["[Content_Types].xml"] = serialize(content, package.parts["[Content_Types].xml"])
    for path in removed:
        package.parts.pop(path, None)
    package.shared = []
    package.write(output)
    manifest = dict(
        seed=seed,
        reference_month="2026-10",
        template_sha256=hashlib.sha256(template.read_bytes()).hexdigest(),
        records={k: len(v) for k, v in records.items()},
        cases=cases,
    )
    output.with_suffix(".faelle.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


def _tables_on_sheet(package: WorkbookPackage, title: str) -> set[str]:
    from data_imports.workbook_upgrade import _sheet_table_names

    return _sheet_table_names(package, title)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--seed", type=int, default=20261012)
    args = parser.parse_args()
    write_fake(args.template, args.output, Config(args.config), args.seed)
