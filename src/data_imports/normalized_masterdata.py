"""Importiert das neue Workbook in die wegwerfbare Arbeitsdatenbank."""

import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd
from loguru import logger
from openpyxl.utils.cell import range_boundaries
from pydantic import BaseModel, ValidationError, create_model

from data_imports.mandate_schema import create_mandate_view
from data_imports.masterdata_checks import kja_number_problem
from shared_modules.config import Config
from shared_modules.internal_client import (
    INTERNAL_ALLOWED_DIRECT_EFFORT,
    INTERNAL_ALLOWED_INDIRECT_EFFORT,
    INTERNAL_ALLOWED_TRAVEL_TIME,
)

# Physische Namen der bereits vorhandenen Kostenträger-/Bestellertabellen bleiben.
TABLES: dict[str, tuple[str, str]] = {
    "masterdata_employee": ("employees", "employee"),
    "masterdata_payer": ("payer", "payer"),
    "masterdata_service_requester": ("service_requester", "service_requester"),
    "masterdata_tenant": ("masterdata_tenant", "tenant"),
    "service_types": ("service_types", "service_type"),
    "masterdata_contact_person": ("masterdata_contact_person", "contact_person"),
    "person": ("person", "person"),
    "mandate": ("mandate", "mandate"),
    "mandate_person": ("mandate_person", "mandate_person"),
    "relation_mandate_emp": ("relation_mandate_emp", "mandate_employee_relation"),
    "report": ("report", "report"),
}

# Neue Zusatzdaten sind in bisherigen Kundenmappen noch nicht vorhanden.
OPTIONAL_TABLES: dict[str, tuple[str, str]] = {
    "related_person": ("related_person", "related_person"),
    "person_related_person": ("person_related_person", "person_related_person"),
    "placement": ("placement", "placement"),
}
OPTIONAL_NEW_COLUMNS = {
    "phone",
    "email",
    "billing_email",
    "residence_street",
    "residence_zip_code",
    "residence_city",
    "residence_phone",
    "valid_from",
    "valid_to",
}

# Fremdverweise werden diagnostiziert, nicht durch DB-Constraints verworfen.
FOREIGN_KEYS: dict[str, list[tuple[str, str, str, int | None]]] = {
    "masterdata_contact_person": [("service_requester_id", "service_requester", "service_requester_id", 13)],
    "mandate": [
        ("service_type_id", "service_types", "service_type_id", 29),
        ("service_requester_id", "service_requester", "service_requester_id", 13),
        ("payer_id", "payer", "payer_id", None),
        ("tenant_id", "masterdata_tenant", "tenant_id", None),
        ("contact_person_id", "masterdata_contact_person", "contact_person_id", 13),
        ("predecessor_mandate_id", "mandate", "mandate_id", 9),
    ],
    "mandate_person": [("mandate_id", "mandate", "mandate_id", 4), ("person_id", "person", "person_id", 5)],
    "relation_mandate_emp": [("mandate_id", "mandate", "mandate_id", 12), ("employee_id", "employees", "emp_id", 12)],
    "report": [("mandate_id", "mandate", "mandate_id", 38)],
    "person_related_person": [
        ("person_id", "person", "person_id", None),
        ("related_person_id", "related_person", "related_person_id", None),
    ],
    "placement": [("person_id", "person", "person_id", None)],
}


# Kennungen wie A26083/C1100 und die Rolle P/S vergleicht Excel ohne Gross-/Kleinschreibung.
_CODE = re.compile(r"[A-Za-z]{1,3}[0-9]+")
_ROLES = {"p": "P", "s": "S"}


def normalize_codes(record: dict[str, Any]) -> dict[str, Any]:
    """Vereinheitlicht Kennungen und Rolle so, wie Excel sie vergleicht."""
    for name, value in record.items():
        if not isinstance(value, str):
            continue
        text = value.strip()
        if name == "role" and text.casefold() in _ROLES:
            record[name] = _ROLES[text.casefold()]
        elif name.endswith("_id") and name != "family_id" and _CODE.fullmatch(text):
            record[name] = text.upper()
    return record


class MasterdataFinding(BaseModel):
    """Ein nachbearbeitbarer Datenbefund mit Tabellen- und Zeilenbezug."""

    invariant: int | None = None
    table: str
    key: str
    source_row: int | None = None
    message: str


def import_normalized(config: Config, source: Path) -> int:
    """Liest alle Tabellen vor dem Schreiben und erhält fachliche Datenbefunde."""
    from data_imports.import_masterdata import get_type_from_str, map_row, sql_type

    workbook = openpyxl.load_workbook(source, data_only=True)
    frames: dict[str, tuple[pd.DataFrame, int]] = {}
    sheet_titles: dict[str, str] = {}
    tables = TABLES | {key: value for key, value in OPTIONAL_TABLES.items() if value[1] in config.models}
    try:
        for excel, (_, entity) in tables.items():
            fields = config.models[entity].fields
            sheet = next((ws for ws in workbook if excel in ws.tables), None)
            if sheet is None:
                if excel in OPTIONAL_TABLES:
                    frames[excel] = (pd.DataFrame(columns=[f.excel_column for f in fields]), 1)
                    continue
                raise ValueError(f"Erforderliche Excel-Tabelle fehlt: {excel}")
            left, top, right, bottom = range_boundaries(sheet.tables[excel].ref)
            if left is None or top is None or right is None or bottom is None:
                raise ValueError(f"{excel}: Tabellenbereich ist ungültig")
            values = list(sheet.iter_rows(min_row=top, max_row=bottom, min_col=left, max_col=right, values_only=True))
            frame = pd.DataFrame(values[1:], columns=values[0])
            missing = [
                f.excel_column
                for f in fields
                if f.excel_column not in frame.columns and not (f.optional and f.excel_column in OPTIONAL_NEW_COLUMNS)
            ]
            if missing:
                raise ValueError(f"{excel}: erforderliche Spalten fehlen: {missing}")
            frames[excel] = (frame, top + 1)
            sheet_titles[tables[excel][0]] = sheet.title
    finally:
        workbook.close()

    db = config.get_db_path()
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        with (
            sqlite3.connect(db) as original,
            sqlite3.connect(db.with_name(f"{db.stem}_vor_import_{stamp}.sqlite3")) as backup,
        ):
            original.backup(backup)
    findings: list[MasterdataFinding] = []

    def finding(table: str, key: str, message: str, row: int | None = None, invariant: int | None = None) -> None:
        findings.append(MasterdataFinding(table=table, key=key, message=message, source_row=row, invariant=invariant))
        logger.warning("{} {} Zeile {}: {}", table, key, row, message)

    from data_imports.workbook_integrity import check_workbook_integrity

    table_keys = {
        excel: [str(f.excel_column) for f in config.models[entity].fields if f.primary_key]
        for excel, (_, entity) in tables.items()
    }
    for issue in check_workbook_integrity(source, table_keys):
        finding(tables[issue.table][0], issue.key, issue.message, issue.source_row)

    total = 0
    counts: dict[str, int] = {}
    with sqlite3.connect(db) as conn:
        # Der Monatslauf beginnt mit einer gelöschten DB. Ein versehentlicher Wiederimport
        # in eine bestehende DB darf keine alten Leistungsdaten an neue Stammdaten hängen.
        existing = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if existing:
            raise ValueError("Arbeitsdatenbank ist nicht leer. Nach Sicherung löschen und den Lauf neu beginnen.")
        for excel, (target, entity) in tables.items():
            fields = config.models[entity].fields
            keys = [f.name for f in fields if f.primary_key]
            columns = [f"{f.name} {sql_type(f.type)}" for f in fields]
            columns += ["source_row INTEGER", "is_active INTEGER NOT NULL DEFAULT 1"]
            if target == "person":
                columns.append("family_key TEXT")
            if target == "mandate":
                columns.append("needs_review INTEGER NOT NULL DEFAULT 0")
            # Wiederkehrende Paare behalten getrennte Zeiträume; source_row ist nur DB-Herkunft.
            db_keys = keys + ["source_row"] if target == "relation_mandate_emp" else keys
            conn.execute(f"CREATE TABLE {target} ({', '.join(columns)}, PRIMARY KEY ({', '.join(db_keys)}))")
            definitions: dict[str, Any] = {f.name: (get_type_from_str(f.type) | None, None) for f in fields}
            row_model = create_model(f"Imported_{entity}", **definitions)
            frame, first_row = frames[excel]
            seen: set[tuple[Any, ...]] = set()
            for number, (_, raw) in enumerate(frame.iterrows(), first_row):
                mapped = map_row(raw, {f.excel_column: f for f in fields if f.excel_column}, [f.name for f in fields])
                if not any(value not in (None, "") for value in mapped.values()):
                    continue
                try:
                    record = normalize_codes(row_model.model_validate(mapped).model_dump())
                except ValidationError as exc:
                    finding(target, "?", f"Typfehler, Zeile ausgelassen: {exc.error_count()} Felder", number)
                    continue
                key = tuple(record[k] for k in keys)
                if not all(key):
                    finding(target, str(key), "Schlüssel fehlt; Zeile ausgelassen", number)
                    continue
                duplicate_key = key
                if target == "relation_mandate_emp":
                    duplicate_key += tuple(record.get(field) or "" for field in ("role", "valid_from", "valid_to"))
                if duplicate_key in seen:
                    finding(
                        target,
                        str(key),
                        "Schlüssel doppelt; erste Zeile bleibt erhalten",
                        number,
                        {"person": 1, "mandate": 2, "mandate_person": 3, "report": 37}.get(target),
                    )
                    continue
                seen.add(duplicate_key)
                if record.get("mandate_id") == "SA":
                    finding(
                        target, "SA", "Technischer SA-Auftrag darf nicht im Workbook stehen; Zeile ausgelassen", number
                    )
                    continue
                record.update(source_row=number, is_active=1)
                if target == "person":
                    record["family_key"] = str(record.get("family_id") or "").casefold()
                names = list(record)
                conn.execute(
                    f"INSERT INTO {target} ({','.join(names)}) VALUES ({','.join('?' for _ in names)})",
                    tuple(record.values()),
                )
                total += 1
                counts[target] = counts.get(target, 0) + 1
        conn.execute(
            """INSERT INTO mandate (mandate_id, service_type_id, allowed_travel_time,
                     allowed_direct_effort, allowed_indirect_effort, source_row)
                     VALUES ('SA','ST999',?,?,?,0)""",
            (INTERNAL_ALLOWED_TRAVEL_TIME, INTERNAL_ALLOWED_DIRECT_EFFORT, INTERNAL_ALLOWED_INDIRECT_EFFORT),
        )
        if not conn.execute("SELECT 1 FROM service_types WHERE service_type_id='ST999'").fetchone():
            conn.execute(
                "INSERT INTO service_types (service_type_id,code,hourly_rate,rundung,source_row) VALUES ('ST999','SONST',0,1,0)"
            )
        create_mandate_view(conn)
        for table, refs in FOREIGN_KEYS.items():
            if table in OPTIONAL_TABLES and table not in tables:
                continue
            for column, ref_table, ref_column, invariant in refs:
                for key, row, value in conn.execute(
                    f"SELECT t.rowid,t.source_row,t.{column} FROM {table} t LEFT JOIN {ref_table} r ON t.{column}=r.{ref_column} WHERE t.{column} IS NOT NULL AND t.{column}<>'' AND r.{ref_column} IS NULL"
                ):
                    finding(table, str(key), f"{column}={value}: Verweis nicht in {ref_table}", row, invariant)
                    if table == "mandate":
                        conn.execute("UPDATE mandate SET needs_review=1 WHERE rowid=?", (key,))
        for key, row in conn.execute(
            "SELECT mandate_id,source_row FROM v_mandate WHERE mandate_id<>'SA' AND index_person_id IS NULL"
        ):
            finding("mandate", key, "Kein Indexkind bestimmbar; Rechnung kann nicht erstellt werden", row, 8)
        for key, row in conn.execute(
            "SELECT mandate_id,source_row FROM mandate WHERE mandate_id<>'SA' AND COALESCE(application_number,'')=''"
        ):
            finding("mandate", key, "Geschäftsnummer fehlt; Rechnung wird in der Übersicht zur Prüfung markiert", row, 42)
        for key, row in conn.execute(
            "SELECT mandate_id,source_row FROM mandate WHERE predecessor_mandate_id=mandate_id"
        ):
            finding("mandate", key, "Auftrag ist sein eigener Vorgänger", row, 10)
            conn.execute("UPDATE mandate SET needs_review=1 WHERE mandate_id=?", (key,))
        for (predecessor,) in conn.execute(
            "SELECT predecessor_mandate_id FROM mandate WHERE predecessor_mandate_id IS NOT NULL GROUP BY predecessor_mandate_id HAVING count(*)>1"
        ):
            finding("mandate", predecessor, "Vorgänger hat mehrere Folgeaufträge", invariant=11)
            conn.execute(
                "UPDATE mandate SET needs_review=1 WHERE predecessor_mandate_id=? OR mandate_id=?",
                (predecessor, predecessor),
            )
        for contact, row in conn.execute(
            "SELECT contact_person_id,source_row FROM masterdata_contact_person WHERE COALESCE(notes,'')<>''"
        ):
            finding(
                "masterdata_contact_person",
                contact,
                "Übernommene Ansprechpersonen-Bemerkung prüfen (etwa widersprüchliche Anrede)",
                row,
                13,
            )
            conn.execute("UPDATE mandate SET needs_review=1 WHERE contact_person_id=?", (contact,))
        for key, row, payer, number in conn.execute(
            "SELECT mandate_id,source_row,payer_id,application_number FROM mandate WHERE mandate_id<>'SA'"
        ):
            if payer != "P1000" or not number:
                continue
            problem = kja_number_problem(number)
            if problem:
                finding("mandate", key, problem[0], row, problem[1])
                conn.execute("UPDATE mandate SET needs_review=1 WHERE mandate_id=?", (key,))
            if not problem or problem[1] == 44:
                if (
                    conn.execute(
                        "SELECT count(*) FROM mandate WHERE payer_id='P1000' AND application_number=?", (number,)
                    ).fetchone()[0]
                    > 1
                ):
                    finding("mandate", key, "KJA-Geschäftsnummer mehrfach verwendet", row, 48)
                    conn.execute("UPDATE mandate SET needs_review=1 WHERE mandate_id=?", (key,))
        for key, row in conn.execute(
            "SELECT person_id,source_row FROM person WHERE family_key<>'' AND date_of_birth IS NULL"
        ):
            finding("person", key, "Kind einer Familie ohne Geburtsdatum", row, 45)
            conn.execute(
                "UPDATE mandate SET needs_review=1 WHERE mandate_id IN (SELECT mandate_id FROM mandate_person WHERE person_id IN (SELECT p.person_id FROM person p JOIN person affected ON p.family_key=affected.family_key WHERE affected.person_id=?))",
                (key,),
            )
        for key, row in conn.execute(
            "SELECT mandate_id,source_row FROM mandate WHERE mandate_id<>'SA' AND contact_person_id IS NULL"
        ):
            finding("mandate", key, "Ansprechperson fehlt", row, 23)
        conn.execute(
            "UPDATE mandate SET needs_review=1 WHERE mandate_id<>'SA' AND (COALESCE(application_number,'')='' OR mandate_id IN (SELECT mandate_id FROM v_mandate WHERE index_person_id IS NULL))"
        )
        for table in ("mandate", "report"):
            for key, row in conn.execute(f"SELECT rowid,source_row FROM {table} WHERE notes LIKE 'ZU PRÜFEN:%'"):
                finding(table, str(key), "Übernommene Angabe zu prüfen", row, 50)
                if table == "mandate":
                    conn.execute("UPDATE mandate SET needs_review=1 WHERE rowid=?", (key,))
        from data_imports.masterdata_checks import check_masterdata

        for issue in check_masterdata(
            conn,
            config.reporting.accordix_payer_ids,
            excluded_service_codes=config.reporting.accordix_excluded_service_codes,
        ):
            finding(issue.table, issue.key, issue.message, issue.source_row, issue.invariant)
            if issue.table == "mandate":
                conn.execute("UPDATE mandate SET needs_review=1 WHERE mandate_id=?", (issue.key,))
    out = config.get_output_path()
    out.mkdir(parents=True, exist_ok=True)
    report = out / "stammdaten_befunde.json"
    report.write_text("[" + ",\n".join(f.model_dump_json() for f in findings) + "]", encoding="utf-8")
    log_path = write_import_log(config, source, counts, sheet_titles, findings)
    logger.info("Stammdaten importiert: {} Zeilen, {} Befunde ({}, {})", total + 1, len(findings), report, log_path)
    if source.parent.resolve() == config.get_imports_path().resolve():
        done = config.get_done_path()
        done.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(done / source.name))
    return total + 1


def write_import_log(
    config: Config,
    source: Path,
    counts: dict[str, int],
    sheet_titles: dict[str, str],
    findings: list[MasterdataFinding],
) -> Path:
    """Schreibt ein lesbares Importprotokoll (Markdown und Excel) ins Log-Verzeichnis."""
    log_dir = config.get_log_path()
    log_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    stamp = now.strftime("%Y-%m-%d_%H-%M-%S")
    md_path = log_dir / f"stammdaten_import_{stamp}.md"
    xlsx_path = log_dir / f"stammdaten_import_{stamp}.xlsx"
    rows = [
        {
            "blatt": sheet_titles.get(f.table, f.table),
            "zeile": f.source_row,
            "schluessel": f.key,
            "befund": f.message,
            "regel": f.invariant,
        }
        for f in findings
    ]
    lines = [
        "# Protokoll Stammdaten-Import",
        "",
        f"- Zeitpunkt: {now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- Quelldatei: {source.name}",
        f"- Übernommene Zeilen: {sum(counts.values())}",
        f"- Befunde: {len(findings)}",
        "",
        "## Übernommene Zeilen je Blatt",
        "",
        "| Blatt | Zeilen |",
        "|---|---:|",
        *(f"| {sheet_titles.get(table, table)} | {count} |" for table, count in counts.items()),
        "",
        "## Befunde",
        "",
    ]
    if rows:
        lines += ["| Blatt | Zeile | Schlüssel | Befund | Regel |", "|---|---:|---|---|---:|"]
        for row in rows:
            cells = [row["blatt"], row["zeile"], row["schluessel"], row["befund"], row["regel"]]
            lines.append("| " + " | ".join("-" if c is None else str(c).replace("|", "/") for c in cells) + " |")
    else:
        lines.append("Keine Befunde.")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    summary = pd.DataFrame(
        [{"blatt": sheet_titles.get(table, table), "zeilen": count} for table, count in counts.items()]
    )
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        pd.DataFrame(rows, columns=["blatt", "zeile", "schluessel", "befund", "regel"]).to_excel(
            writer, sheet_name="befunde", index=False
        )
        summary.to_excel(writer, sheet_name="zeilen_je_blatt", index=False)
    return md_path
