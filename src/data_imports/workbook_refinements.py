"""Nachbesserungen einer vorhandenen Kundenmappe; alle Schritte lassen Eingaben unverändert und sind wiederholbar."""

import re
from copy import deepcopy
from typing import Callable
from xml.etree import ElementTree as ET

from openpyxl.formula.tokenizer import Tokenizer
from openpyxl.utils.cell import column_index_from_string, get_column_letter, range_boundaries

from data_imports.workbook_layout import apply_column_mappings
from data_imports.workbook_package import (
    NS,
    WorkbookPackage,
    cell_map,
    expand_shared_formulas,
    serialize,
    set_cell,
    tag,
)

X14 = "http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"
XM = "http://schemas.microsoft.com/office/excel/2006/main"
LIGHT_RED = "FFFFC7CE"


def inactive(employee: str) -> str:
    """Wahr für Mitarbeitende mit TS=FALSCH; ein leeres TS gilt wie beim Import als aktiv."""
    return f"COUNTIFS(masterdata_employee[employee_id],{employee},masterdata_employee[TS],FALSE)>0"


def _layout(package: WorkbookPackage, table_name: str) -> tuple[str, ET.Element, list[str], int, int, int, int]:
    path, table = package.table(table_name)
    left, top, right, bottom = range_boundaries(table.get("ref", ""))
    assert left and top and right and bottom
    names = [column.get("name", "") for column in table.findall("m:tableColumns/m:tableColumn", NS)]
    return path, table, names, left, top, right, bottom


def _letters(package: WorkbookPackage, table_name: str) -> dict[str, str]:
    _, _, names, left, *_ = _layout(package, table_name)
    return {name: get_column_letter(left + index) for index, name in enumerate(names)}


def _rewrite_column(
    package: WorkbookPackage, title: str, table_name: str, field: str, rewrite: Callable[[str, int], str]
) -> int:
    """Wendet eine Textänderung auf alle Formeln einer Tabellenspalte und ihre berechnete Spaltenformel an."""
    path, table, names, left, top, _, _ = _layout(package, table_name)
    letter = get_column_letter(left + names.index(field))
    root = package.read_sheet(title)
    expand_shared_formulas(root)
    changed = 0
    for reference, cell in cell_map(root).items():
        formula = cell.find(tag("f"))
        match = re.fullmatch(rf"{letter}(\d+)", reference)
        if match is None or formula is None or not formula.text:
            continue
        updated = rewrite(formula.text, int(match.group(1)))
        if updated != formula.text:
            formula.text = updated
            changed += 1
    package.save_sheet(title, root)
    column = table.findall("m:tableColumns/m:tableColumn", NS)[names.index(field)]
    node = column.find(tag("calculatedColumnFormula"))
    if node is not None and node.text:
        node.text = rewrite(node.text, top + 1)
        package.put_table(path, table)
    return changed


def repair_broken_references(package: WorkbookPackage, reference: WorkbookPackage) -> int:
    """Ersetzt #REF! in Namen und bedingten Formaten durch den Bezug derselben Stelle einer intakten Fassung."""

    def patch(broken: str, intact: str) -> str:
        if "#REF!" not in broken:
            return broken
        old = Tokenizer("=" + broken).items
        new = Tokenizer("=" + intact).items
        if len(old) != len(new):
            raise ValueError(f"Formel lässt sich nicht zuordnen: {broken}")
        for token, source in zip(old, new):
            if "#REF!" in token.value:
                token.value = source.value
        return "".join(token.value for token in old)

    repaired = 0
    intact_names = {
        node.get("name"): node.text or "" for node in reference.workbook.findall("m:definedNames/m:definedName", NS)
    }
    for node in package.workbook.findall("m:definedNames/m:definedName", NS):
        if "#REF!" in (node.text or "") and node.get("name") in intact_names:
            node.text = patch(node.text or "", intact_names[node.get("name")])
            repaired += 1
    for title in package.sheets:
        if title not in reference.sheets or b"#REF!" not in package.parts[package.sheets[title]]:
            continue
        root, intact = package.read_sheet(title), reference.read_sheet(title)

        def rules(sheet: ET.Element) -> dict[tuple[str, int], ET.Element]:
            found = {}
            for block in sheet.findall("m:conditionalFormatting", NS):
                column = re.sub(r"\d", "", block.get("sqref", "").split()[0].split(":")[0])
                for index, formula in enumerate(block.findall("m:cfRule/m:formula", NS)):
                    found[(column, index)] = formula
            for index, formula in enumerate(sheet.iter(f"{{{XM}}}f")):
                found[("x14", index)] = formula
            return found

        intact_rules = rules(intact)
        for key, formula in rules(root).items():
            if "#REF!" in (formula.text or "") and key in intact_rules:
                formula.text = patch(formula.text or "", intact_rules[key].text or "")
                repaired += 1
        package.save_sheet(title, root)
    return repaired


def mark_inactive_employees(package: WorkbookPackage) -> int:
    """TS=FALSCH beendet die Zuständigkeit: offene Zuordnungen werden Fehler und zählen nicht mehr als P."""
    letters = _letters(package, "relation_mandate_emp")
    employee, valid_to, end = letters["employee_id"], letters["valid_to"], letters["mandate_end"]
    message = " · Mitarbeiter inaktiv (TS=FALSCH): Zuordnung mit Gültig bis beenden und neu zuordnen"
    active_filter = "*(COUNTIFS(masterdata_employee[employee_id],relation_mandate_emp[employee_id],masterdata_employee[TS],FALSE)=0)"

    def error(text: str, row: int) -> str:
        if "TS=FALSCH" in text or not text.endswith(",4,900))"):
            return text
        condition = (
            f'AND(${employee}{row}<>"",{inactive(f"${employee}{row}")},'
            f'OR(${valid_to}{row}="",${valid_to}{row}>=TODAY()),NOT(AND(ISNUMBER(${end}{row}),${end}{row}<TODAY())))'
        )
        return text[: -len(",4,900))")] + f'&IF({condition},"{message}",""),4,900))'

    def role_check(text: str, row: int) -> str:
        if "masterdata_employee[TS]" in text:
            return text
        return text.replace('*(relation_mandate_emp[role]="P")', '*(relation_mandate_emp[role]="P")' + active_filter)

    def primary(text: str, row: int) -> str:
        prefix = f'IF(AND($A{row}<>"",$C{row}="P",'
        if "masterdata_employee[TS]" in text or not text.startswith(prefix):
            return text
        return prefix + f"NOT({inactive(f'${employee}{row}')})," + text[len(prefix) :]

    return (
        _rewrite_column(package, "Zuordnung MA", "relation_mandate_emp", "issue_err", error)
        + _rewrite_column(package, "Zuordnung MA", "relation_mandate_emp", "role_check", role_check)
        + _rewrite_column(package, "Zuordnung MA", "relation_mandate_emp", "primary_mandate_id", primary)
    )


def refine_report_hints(package: WorkbookPackage) -> int:
    """Unterscheidet fehlende P-Zuordnung, Fälligkeit nach Auftragsende und P-Zeitraum ohne Fälligkeitstag."""
    letters = _letters(package, "report")
    mandate, due, status, assigned = (
        letters["mandate_id"],
        letters["due_date"],
        letters["status"],
        letters["assigned_employee_id"],
    )

    def rewrite(text: str, row: int) -> str:
        old = (
            f'IF(AND(${mandate}{row}<>"",${assigned}{row}=""),'
            '" · Für diesen Auftrag ist niemand als primäre Betreuungsperson (P) markiert – Zuordnung MA ergänzen","")'
        )
        if old not in text:
            return text
        end = f"INDEX(mandate[end_date],MATCH(${mandate}{row},mandate[mandate_id],0))"
        new = (
            f'IF(AND(${mandate}{row}<>"",${assigned}{row}=""),'
            f'IF(COUNTIFS(relation_mandate_emp[mandate_id],${mandate}{row},relation_mandate_emp[role],"P")=0,'
            '" · Für diesen Auftrag ist niemand als primäre Betreuungsperson (P) erfasst – Zuordnung MA ergänzen",'
            f"IF(AND(ISNUMBER(${due}{row}),ISNUMBER({end}),${due}{row}>{end}),"
            '" · Fällig nach dem Auftragsende – Bericht prüfen, ggf. Status «entfällt»",'
            '" · P ist erfasst, gilt aber am Fälligkeitstag nicht eindeutig – Gültig ab/bis in Zuordnung MA '
            'mit dem Fälligkeitsdatum abgleichen")),"")'
            f'&IF(AND(${assigned}{row}<>"",${status}{row}="offen",ISNUMBER(${due}{row}),${due}{row}>=TODAY(),'
            f"{inactive(f'${assigned}{row}')}),"
            '" · Zuständige Person ist inaktiv (TS=FALSCH) – Zuordnung MA neu definieren","")'
        )
        return text.replace(old, new)

    return _rewrite_column(package, "Berichte", "report", "issue_hint", rewrite)


def highlight_missing_responsible(package: WorkbookPackage) -> bool:
    """Hellroter Hintergrund in «Zuständig», solange einem erfassten Bericht niemand zugeordnet ist."""
    _, _, names, left, top, _, _ = _layout(package, "report")
    column = get_column_letter(left + names.index("assigned_employee_name"))
    report = get_column_letter(left + names.index("report_id"))
    root = package.read_sheet("Berichte")
    blocks = root.findall("m:conditionalFormatting", NS)
    if any(block.get("sqref", "").startswith(f"{column}{top + 1}:") for block in blocks):
        return False
    last = max(
        (int(ref[len(column) :]) for ref in cell_map(root) if re.fullmatch(rf"{column}\d+", ref)), default=top + 1
    )
    styles = ET.fromstring(package.parts["xl/styles.xml"])
    dxfs = styles.find(tag("dxfs"))
    assert dxfs is not None
    dxf = ET.SubElement(dxfs, tag("dxf"))
    fill = ET.SubElement(ET.SubElement(dxf, tag("fill")), tag("patternFill"), {"patternType": "solid"})
    ET.SubElement(fill, tag("bgColor"), {"rgb": LIGHT_RED})
    dxfs.set("count", str(len(dxfs)))
    package.parts["xl/styles.xml"] = serialize(styles, package.parts["xl/styles.xml"])
    priorities = [int(rule.get("priority", "0")) for rule in root.iter() if rule.tag.endswith("}cfRule")]
    block = ET.Element(tag("conditionalFormatting"), {"sqref": f"{column}{top + 1}:{column}{last}"})
    rule = ET.SubElement(
        block,
        tag("cfRule"),
        {"type": "expression", "dxfId": str(len(dxfs) - 1), "priority": str(max(priorities, default=0) + 1)},
    )
    ET.SubElement(rule, tag("formula")).text = f'AND(${report}{top + 1}<>"",${column}{top + 1}="")'
    # CT_Worksheet: conditionalFormatting folgt mergeCells/phoneticPr und steht vor dataValidations.
    anchor = blocks[-1] if blocks else root.find(tag("mergeCells"))
    if anchor is None:
        anchor = root.find(tag("sheetData"))
    assert anchor is not None
    root.insert(list(root).index(anchor) + 1, block)
    package.save_sheet("Berichte", root)
    return True


def replace_accordix_external_link(package: WorkbookPackage) -> int:
    """Ersetzt Auswahllisten aus einer externen Accordix-Datei durch die eigenen Wertelisten und entfernt den Link."""
    replacement = {
        "Gender": "accordix_gender",
        "LanguageCode": "accordix_spoken_language",
        "CantonCode": "accordix_canton_of_residence",
    }
    names = package.workbook.find(tag("definedNames"))
    external = {
        node.get("name", "") for node in (names if names is not None else []) if (node.text or "").startswith("[")
    }
    changed = 0
    for title in package.sheets:
        root = package.read_sheet(title)
        touched = False
        for formula in root.iter(tag("formula1")):
            if formula.text in external and formula.text in replacement:
                formula.text = replacement[formula.text]
                touched = True
                changed += 1
            elif formula.text in external:
                raise ValueError(f"Externe Liste ohne Ersatz: {formula.text} in {title}")
        if touched:
            package.save_sheet(title, root)
    if names is not None:
        for node in list(names):
            if node.get("name") in external:
                names.remove(node)
    references = package.workbook.find(tag("externalReferences"))
    if references is not None:
        package.workbook.remove(references)
    for rel in list(package.rels):
        if rel.get("Type", "").endswith("/externalLink"):
            package.rels.remove(rel)
    removed = [name for name in package.parts if name.startswith("xl/externalLinks/")]
    for name in removed:
        del package.parts[name]
    content = ET.fromstring(package.parts["[Content_Types].xml"])
    for node in list(content):
        if node.get("PartName", "").lstrip("/").startswith("xl/externalLinks/"):
            content.remove(node)
    package.parts["[Content_Types].xml"] = serialize(content, package.parts["[Content_Types].xml"])
    return changed + len(removed)


def insert_calculated_column(
    package: WorkbookPackage,
    title: str,
    table_name: str,
    after: str,
    field: str,
    label: str,
    formula: Callable[[int], str],
    style_from: str,
    cell_style: str | None = None,
) -> bool:
    """Fügt eine berechnete Anzeigespalte direkt rechts von «after» ein und verschiebt alle Bezüge mit."""
    path, table, names, left, top, right, bottom = _layout(package, table_name)
    if field in names:
        return False
    position = left + names.index(after)
    source = get_column_letter(left + names.index(style_from))
    new = right + 1
    letter = get_column_letter(new)
    root = package.read_sheet(title)
    expand_shared_formulas(root)
    cells = cell_map(root)
    last = max(
        (int(ref[len(source) :]) for ref, cell in cells.items() if re.fullmatch(rf"{source}\d+", ref)),
        default=bottom,
    )
    label_cell = cells.get(f"{source}{top - 1}")
    set_cell(root, f"{letter}{top - 1}", label, label_cell.get("s", "0") if label_cell is not None else "0")
    header = cells.get(f"{source}{top}")
    set_cell(root, f"{letter}{top}", field, header.get("s", "0") if header is not None else "0")
    for row in range(top + 1, last + 1):
        template = cells.get(f"{source}{row}")
        cell = set_cell(root, f"{letter}{row}", formula(row), "0", True)
        cell.set("s", cell_style or (template.get("s", "0") if template is not None else "0"))
    cols = root.find(tag("cols"))
    if cols is not None:
        width = next(
            (
                col
                for col in cols
                if int(col.get("min", "0")) <= column_index_from_string(source) <= int(col.get("max", "0"))
            ),
            None,
        )
        col = deepcopy(width) if width is not None else ET.Element(tag("col"), {"width": "13", "customWidth": "1"})
        col.set("min", str(new))
        col.set("max", str(new))
        col.attrib.pop("hidden", None)
        cols.append(col)
    dimension = root.find(tag("dimension"))
    if dimension is not None:
        first, _, end = dimension.get("ref", "A1").partition(":")
        end_row = re.sub(r"[A-Z]", "", end or first)
        dimension.set("ref", f"{first}:{letter}{end_row}")
    package.save_sheet(title, root)
    columns = table.find(tag("tableColumns"))
    assert columns is not None
    column = ET.SubElement(
        columns,
        tag("tableColumn"),
        {"id": str(max(int(c.get("id", "0")) for c in columns) + 1), "name": field},
    )
    ET.SubElement(column, tag("calculatedColumnFormula")).text = formula(top + 1)
    columns.set("count", str(len(columns)))
    reference = f"{get_column_letter(left)}{top}:{letter}{bottom}"
    table.set("ref", reference)
    autofilter = table.find(tag("autoFilter"))
    if autofilter is not None:
        autofilter.set("ref", reference)
    package.put_table(path, table)
    mapping = {index: index for index in range(1, position + 1)}
    mapping.update({index: index + 1 for index in range(position + 1, new)})
    mapping[new] = position + 1
    apply_column_mappings(package, {title: mapping})
    return True


def add_display_columns(package: WorkbookPackage) -> list[str]:
    """Bewilligung ab neben «Bewilligung bis» in Zuordnung MA; Auftragsende in Berichte."""
    added = []

    def lookup(key: str, field: str) -> str:
        value = f"INDEX(mandate[{field}],MATCH({key},mandate[mandate_id],0))"
        return f'IF({key}="","",IFERROR(IF({value}="","",{value}),""))'

    if insert_calculated_column(
        package,
        "Zuordnung MA",
        "relation_mandate_emp",
        "employee_name",
        "mandate_start",
        "▸ Bewilligung ab",
        lambda row: lookup(f"$A{row}", "start_date"),
        "mandate_end",
    ):
        added.append("Zuordnung MA: Bewilligung ab")
    mandate = _letters(package, "report")["mandate_id"]
    assignments = package.read_sheet("Zuordnung MA")
    end = _letters(package, "relation_mandate_emp")["mandate_end"]
    date_style = cell_map(assignments)[f"{end}4"].get("s")
    if insert_calculated_column(
        package,
        "Berichte",
        "report",
        "mandate_id",
        "mandate_end",
        "▸ Auftragsende",
        lambda row: lookup(f"${mandate}{row}", "end_date"),
        "index_person_name",
        date_style,
    ):
        added.append("Berichte: Auftragsende")
    return added
