"""Gemeinsame datierte Zuordnung MA in einer nativen Kundenmappe."""

from xml.etree import ElementTree as ET

from openpyxl.utils.cell import get_column_letter, range_boundaries

from data_imports.workbook_package import NS, WorkbookPackage, cell_map, expand_shared_formulas, set_cell, tag

RELATION = "relation_mandate_emp"
NOT_APPLICABLE = "n.a."
PRIMARY_CHECK_TITLE = "Auftrag ohne primäre Betreuungsperson"


def ended_condition(end: str) -> str:
    """Ein beendeter Auftrag braucht heute keine primäre Betreuungsperson."""
    return f"AND(ISNUMBER({end}),{end}<TODAY())"


def future_condition(start: str) -> str:
    """Ein erst künftig beginnender Auftrag braucht heute noch keine primäre Betreuungsperson."""
    return f"AND(ISNUMBER({start}),{start}>TODAY())"


def open_mandates_factor(end_range: str) -> str:
    """SUMPRODUCT-Faktor, der Aufträge mit vergangenem Ende ausschliesst."""
    return f"(1-ISNUMBER({end_range})*({end_range}<TODAY()))"


def started_mandates_factor(start_range: str) -> str:
    """SUMPRODUCT-Faktor, der Aufträge mit künftigem Beginn ausschliesst."""
    return f"(1-ISNUMBER({start_range})*({start_range}>TODAY()))"


def primary_check_formula(end_range: str, primary_range: str, start_range: str | None = None) -> str:
    """Zählt laufende Aufträge ohne heute gültige primäre Betreuungsperson."""
    started = f"*{started_mandates_factor(start_range)}" if start_range else ""
    return (
        f'SUMPRODUCT((Aufträge!$A$4:$A$1999<>"")*{open_mandates_factor(end_range)}{started}'
        f"*(COUNTIF({primary_range},Aufträge!$A$4:$A$1999)=0))"
    )


def primary_mask(mandate: str, day: str) -> str:
    """P-Zeilen mit offenen oder den Stichtag einschliessenden Datumsgrenzen."""
    return (
        f'({RELATION}[mandate_id]={mandate})*({RELATION}[role]="P")'
        f'*(({RELATION}[valid_from]="")+ISNUMBER({RELATION}[valid_from])*({RELATION}[valid_from]<={day}))'
        f'*(({RELATION}[valid_to]="")+ISNUMBER({RELATION}[valid_to])*({RELATION}[valid_to]>={day}))'
    )


def primary_formula(mandate: str, day: str) -> str:
    """Keine willkürliche Auswahl bei mehreren P oder ungültigen Zeiträumen."""
    mask = primary_mask(mandate, day)
    invalid = (
        f"SUMPRODUCT(({RELATION}[mandate_id]={mandate})*("
        f'({RELATION}[valid_from]<>"")*(1-ISNUMBER({RELATION}[valid_from]))'
        f'+({RELATION}[valid_to]<>"")*(1-ISNUMBER({RELATION}[valid_to]))'
        f'+({RELATION}[valid_from]<>"")*({RELATION}[valid_to]<>"")*({RELATION}[valid_from]>{RELATION}[valid_to])'
        f'+({RELATION}[role]<>"")*({RELATION}[role]<>"P")*({RELATION}[role]<>"S")))'
    )
    return (
        f'IF({mandate}="","",IF(AND(ISNUMBER({day}),({invalid})=0,SUMPRODUCT({mask})=1),'
        f'IFERROR(INDEX({RELATION}[employee_id],MATCH(1,INDEX({mask},0),0))&"",""),""))'
    )


def patch_assignment_formulas(package: WorkbookPackage) -> None:
    """Ersetzt alte Paarzählungen durch Zeitraumprüfungen; Eingaben bleiben erhalten."""
    root = package.read_sheet("Zuordnung MA")
    for row in range(4, 2001):
        count = f"SUMPRODUCT({primary_mask(f'$A{row}', 'TODAY()')})"
        formulas = {
            "F": f'IF($A{row}="","",IF(OR(AND($E{row}<>"",$E{row}<TODAY()),AND($Q{row}<>"",$Q{row}<TODAY())),"ausgelaufen",IF(AND($P{row}<>"",$P{row}>TODAY()),"zukünftig","aktiv")))',
            "I": f'IF($A{row}="","",IF({ended_condition(f"$E{row}")},"{NOT_APPLICABLE}",IF({count}=0,"fehlt",IF({count}>1,"doppelt","ok"))))',
            "J": f'IF(AND($A{row}<>"",$C{row}="P",OR($P{row}="",$P{row}<=TODAY()),OR($Q{row}="",$Q{row}>=TODAY())),$A{row},"")',
            "L": f'IF($A{row}="","",MID(""&IF($F{row}="ausgelaufen"," · Auftrag oder Zuordnung beendet; historische Zeile behalten","")&IF($I{row}="fehlt"," · Heute keine primäre Betreuungsperson (P)","")&IF($I{row}="doppelt"," · Heute mehrere primäre Betreuungspersonen (P)","")&IF($C{row}=""," · Rolle nicht gesetzt; Berichtszuständigkeit erfordert P",""),4,900))',
        }
        errors = [
            f'IF(COUNTIF(mandate[mandate_id],$A{row})=0," · Auftrag-Nr gibt es nicht","")',
            f'IF(OR($B{row}="",COUNTIF(masterdata_employee[employee_id],$B{row})=0)," · Mitarbeiter-Nr fehlt oder gibt es nicht","")',
            f'IF(AND($C{row}<>"",NOT(OR($C{row}="P",$C{row}="S")))," · Rolle muss P/S sein","")',
            f'IF(OR(AND($P{row}<>"",NOT(ISNUMBER($P{row}))),AND($Q{row}<>"",NOT(ISNUMBER($Q{row}))))," · Zuordnungsdatum ungültig","")',
            f'IF(AND(ISNUMBER($P{row}),ISNUMBER($Q{row}),$P{row}>$Q{row})," · Ende vor Beginn","")',
            f'IF(COUNTIFS({RELATION}[mandate_id],$A{row},{RELATION}[employee_id],$B{row},{RELATION}[role],$C{row},{RELATION}[valid_from],$P{row},{RELATION}[valid_to],$Q{row})>1," · Gleicher Zeitraum doppelt erfasst","")',
            f'IF(AND($C{row}="P",SUMPRODUCT(({RELATION}[mandate_id]=$A{row})*({RELATION}[role]="P")'
            f'*(({RELATION}[valid_from]="")+ISNUMBER({RELATION}[valid_from])*({RELATION}[valid_from]<=IF($Q{row}="",DATE(9999,12,31),$Q{row})))'
            f'*(({RELATION}[valid_to]="")+ISNUMBER({RELATION}[valid_to])*({RELATION}[valid_to]>=IF($P{row}="",0,$P{row}))))>1)," · P-Zeiträume überschneiden sich","")',
        ]
        formulas["K"] = f'IF($A{row}="","",MID(""&' + "&".join(errors) + ",4,900))"
        for column, formula in formulas.items():
            set_cell(root, f"{column}{row}", formula, "26", True)
    path, table = package.table(RELATION)
    columns = table.findall("m:tableColumns/m:tableColumn", NS)
    cells = cell_map(root)
    for number, column in enumerate(columns, 1):
        formula = cells.get(f"{get_column_letter(number)}4")
        if formula is not None and formula.find(tag("f")) is not None:
            node = column.find(tag("calculatedColumnFormula"))
            if node is None:
                node = ET.SubElement(column, tag("calculatedColumnFormula"))
            node.text = formula.findtext(tag("f"), "")
    package.put_table(path, table)
    package.save_sheet("Zuordnung MA", root)


def patch_report_formulas(package: WorkbookPackage) -> None:
    """Bericht-Zuständigkeit kommt ausschliesslich aus der gemeinsamen Tabelle."""
    root = package.read_sheet("Berichte")
    for row in range(4, 1991):
        set_cell(root, f"M{row}", primary_formula(f"$C{row}", f"$E{row}"), "26", True)
    path, table = package.table("report")
    column = table.findall("m:tableColumns/m:tableColumn", NS)[12]
    node = column.find(tag("calculatedColumnFormula"))
    if node is None:
        node = ET.SubElement(column, tag("calculatedColumnFormula"))
    node.text = cell_map(root)["M4"].findtext(tag("f"), "")
    package.put_table(path, table)
    package.save_sheet("Berichte", root)


def mark_ended_mandates_not_applicable(package: WorkbookPackage) -> int:
    """Stellt eine vorhandene Mappe um: beendete Aufträge zeigen «n.a.» statt «fehlt», ohne Warnfarbe."""
    path, table = package.table(RELATION)
    left, top, _, bottom = range_boundaries(table.get("ref", ""))
    assert left and top and bottom
    names = [column.get("name", "") for column in table.findall("m:tableColumns/m:tableColumn", NS)]
    letter = {name: get_column_letter(left + index) for index, name in enumerate(names)}
    check, end = letter["role_check"], letter["mandate_end"]
    root = package.read_sheet("Zuordnung MA")
    expand_shared_formulas(root)
    cells = cell_map(root)
    changed = 0
    for row in range(top + 1, 2001):
        formula = cells[f"{check}{row}"].find(tag("f")) if f"{check}{row}" in cells else None
        prefix = f'IF($A{row}="","",'
        text = formula.text or "" if formula is not None else ""
        if formula is None or NOT_APPLICABLE in text or not text.startswith(prefix):
            continue
        formula.text = f'{prefix}IF({ended_condition(f"${end}{row}")},"{NOT_APPLICABLE}",{text[len(prefix) :]})'
        changed += 1
    for rule in root.findall("m:conditionalFormatting/m:cfRule/m:formula", NS):
        rule.text = (rule.text or "").replace(
            f'${check}{top + 1}<>"ok")', f'${check}{top + 1}<>"ok",${check}{top + 1}<>"{NOT_APPLICABLE}")'
        )
    column = table.findall("m:tableColumns/m:tableColumn", NS)[names.index("role_check")]
    node = column.find(tag("calculatedColumnFormula"))
    first = cells[f"{check}{top + 1}"].find(tag("f"))
    if node is not None and first is not None:
        node.text = first.text
    package.put_table(path, table)
    package.save_sheet("Zuordnung MA", root)

    _, mandate = package.table("mandate")
    mandate_left = range_boundaries(mandate.get("ref", ""))[0]
    assert mandate_left
    mandate_names = [column.get("name", "") for column in mandate.findall("m:tableColumns/m:tableColumn", NS)]
    end_column = get_column_letter(mandate_left + mandate_names.index("end_date"))
    primary = letter["primary_mandate_id"]
    catalog = package.read_sheet("Prüfkatalog")
    for cell_ref, cell in cell_map(catalog).items():
        if cell_ref.startswith("D") and package.value(cell) == PRIMARY_CHECK_TITLE:
            set_cell(
                catalog,
                f"F{cell_ref[1:]}",
                primary_check_formula(
                    f"Aufträge!${end_column}$4:${end_column}$1999", f"'Zuordnung MA'!${primary}$4:${primary}$2000"
                ),
                cell_map(catalog)[f"F{cell_ref[1:]}"].get("s", "26"),
                True,
            )
    package.save_sheet("Prüfkatalog", catalog)
    return changed


def mark_future_mandates_not_applicable(package: WorkbookPackage) -> int:
    """Stellt eine vorhandene Mappe um: künftige Aufträge zeigen «n.a.» statt «fehlt»."""
    path, table = package.table(RELATION)
    left, top, _, _ = range_boundaries(table.get("ref", ""))
    assert left and top
    names = [column.get("name", "") for column in table.findall("m:tableColumns/m:tableColumn", NS)]
    letter = {name: get_column_letter(left + index) for index, name in enumerate(names)}
    check, start, end = letter["role_check"], letter["mandate_start"], letter["mandate_end"]
    root = package.read_sheet("Zuordnung MA")
    expand_shared_formulas(root)
    cells = cell_map(root)
    changed = 0
    for row in range(top + 1, 2001):
        formula = cells[f"{check}{row}"].find(tag("f")) if f"{check}{row}" in cells else None
        ended = ended_condition(f"${end}{row}")
        future = future_condition(f"${start}{row}")
        text = formula.text or "" if formula is not None else ""
        if formula is None or future in text or f"IF({ended}," not in text:
            continue
        formula.text = text.replace(f"IF({ended},", f"IF(OR({ended},{future}),", 1)
        changed += 1
    column = table.findall("m:tableColumns/m:tableColumn", NS)[names.index("role_check")]
    node = column.find(tag("calculatedColumnFormula"))
    first = cells[f"{check}{top + 1}"].find(tag("f")) if f"{check}{top + 1}" in cells else None
    if node is not None and first is not None:
        node.text = first.text
    package.put_table(path, table)
    package.save_sheet("Zuordnung MA", root)

    _, mandate = package.table("mandate")
    mandate_left = range_boundaries(mandate.get("ref", ""))[0]
    assert mandate_left
    mandate_names = [column.get("name", "") for column in mandate.findall("m:tableColumns/m:tableColumn", NS)]
    end_column = get_column_letter(mandate_left + mandate_names.index("end_date"))
    start_column = get_column_letter(mandate_left + mandate_names.index("start_date"))
    primary = letter["primary_mandate_id"]
    catalog = package.read_sheet("Prüfkatalog")
    for cell_ref, cell in cell_map(catalog).items():
        if cell_ref.startswith("D") and package.value(cell) == PRIMARY_CHECK_TITLE:
            set_cell(
                catalog,
                f"F{cell_ref[1:]}",
                primary_check_formula(
                    f"Aufträge!${end_column}$4:${end_column}$1999",
                    f"'Zuordnung MA'!${primary}$4:${primary}$2000",
                    f"Aufträge!${start_column}$4:${start_column}$1999",
                ),
                cell_map(catalog)[f"F{cell_ref[1:]}"].get("s", "26"),
                True,
            )
    package.save_sheet("Prüfkatalog", catalog)
    return changed


def freeze_assignment_end_dates(package: WorkbookPackage) -> int:
    """Ersetzt eine nachträglich eingefügte Formel in «Gültig bis» durch ihre gespeicherten Werte."""
    path, table = package.table(RELATION)
    left, top, _, bottom = range_boundaries(table.get("ref", ""))
    assert left and top and bottom
    columns = table.findall("m:tableColumns/m:tableColumn", NS)
    names = [column.get("name", "") for column in columns]
    valid_from = get_column_letter(left + names.index("valid_from"))
    valid_to = get_column_letter(left + names.index("valid_to"))
    root = package.read_sheet("Zuordnung MA")
    expand_shared_formulas(root)
    cells = cell_map(root)
    frozen = 0
    for row in range(top + 1, bottom + 1):
        cell = cells.get(f"{valid_to}{row}")
        formula = cell.find(tag("f")) if cell is not None else None
        if cell is None or formula is None:
            continue
        cell.remove(formula)
        value = cell.find(tag("v"))
        if cell.get("t") in ("str", "s") or value is None or not (value.text or "").strip():
            if value is not None:
                cell.remove(value)
            cell.attrib.pop("t", None)
        input_cell = cells.get(f"{valid_from}{row}")
        if input_cell is not None and input_cell.get("s"):
            cell.set("s", input_cell.get("s", ""))
        frozen += 1
    node = columns[names.index("valid_to")].find(tag("calculatedColumnFormula"))
    if node is not None:
        columns[names.index("valid_to")].remove(node)
    package.put_table(path, table)
    package.save_sheet("Zuordnung MA", root)
    return frozen
