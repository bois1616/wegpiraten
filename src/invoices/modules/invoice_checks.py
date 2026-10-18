"""Befunde, die für die Rechnungen eines bestimmten Abrechnungsmonats relevant sind."""

import sqlite3
from collections import defaultdict
from typing import Iterable

from data_imports.masterdata_checks import CheckFinding, kja_number_problem
from shared_modules.accordix import parse_db_date
from shared_modules.month_period import MonthPeriod

KJA_PAYER_ID = "P1000"


def check_invoice_run(
    conn: sqlite3.Connection, period: MonthPeriod, mandate_ids: Iterable[str]
) -> dict[str, list[CheckFinding]]:
    """Prüft nur, was die Rechnung dieses Monats betrifft; Stammdaten-Hinweise ohne Rechnungsbezug bleiben aussen vor."""
    ids = sorted(set(mandate_ids))
    result: dict[str, list[CheckFinding]] = {mandate_id: [] for mandate_id in ids}
    if not ids:
        return result

    def add(key: str, row: int | None, message: str, invariant: int | None = None) -> None:
        result[key].append(CheckFinding(table="mandate", key=key, source_row=row, message=message, invariant=invariant))

    placeholders = ",".join("?" for _ in ids)
    rows = conn.execute(
        "SELECT m.mandate_id,m.source_row,m.payer_id,m.application_number,m.service_requester_id,m.tenant_id,"
        "m.contact_person_id,m.start_date,m.end_date,m.notes,cp.notes "
        "FROM mandate m LEFT JOIN masterdata_contact_person cp ON cp.contact_person_id=m.contact_person_id "
        f"WHERE m.mandate_id IN ({placeholders})",
        ids,
    ).fetchall()
    kja_numbers: dict[str, list[tuple[str, int | None]]] = defaultdict(list)
    for key, row, payer, number, requester, tenant, contact, start, end, notes, contact_notes in rows:
        number = (number or "").strip()
        if not number:
            add(key, row, "Geschäftsnummer fehlt; KJA-FS kann die Rechnung beim Batch-Upload nicht zuordnen", 42)
        elif payer == KJA_PAYER_ID:
            problem = kja_number_problem(number)
            if problem:
                add(key, row, f"{problem[0]}: {number}", problem[1])
            kja_numbers[number].append((key, row))
        if not requester:
            add(key, row, "Pflichtverweis service_requester_id fehlt")
        if not tenant:
            add(key, row, "Pflichtverweis tenant_id fehlt")
        if not contact:
            add(key, row, "Ansprechperson fehlt", 23)
        elif (contact_notes or "").strip():
            add(key, row, f"Bemerkung zur Ansprechperson {contact} prüfen: {contact_notes.strip()}", 13)
        if (notes or "").startswith("ZU PRÜFEN:"):
            add(key, row, f"Übernommene Angabe zum Auftrag prüfen: {notes}", 50)
        first, last = parse_db_date(start), parse_db_date(end)
        outside = conn.execute(
            "SELECT count(*) FROM service_data WHERE mandate_id=? AND date(service_date) BETWEEN date(?) AND date(?) "
            "AND (date(service_date)<date(?) OR date(service_date)>date(?))",
            (
                key,
                period.start.date().isoformat(),
                period.end.date().isoformat(),
                first.isoformat() if first else "0001-01-01",
                last.isoformat() if last else "9999-12-31",
            ),
        ).fetchone()[0]
        if outside:
            span = f"{first:%d.%m.%Y}" if first else "offen"
            span += f" bis {last:%d.%m.%Y}" if last else " bis offen"
            add(key, row, f"{outside} Leistung(en) ausserhalb der Auftragslaufzeit {span}")
    for number, entries in kja_numbers.items():
        if len(entries) > 1:
            for key, row in entries:
                others = ", ".join(other for other, _ in entries if other != key)
                add(key, row, f"KJA-Geschäftsnummer {number} in diesem Rechnungslauf auch bei {others}", 48)
    return result
