"""Meldepflicht in Workbook-Formeln: meldepflichtiger Kostenträger und keine ausgenommene Leistungsart."""

import re
from xml.etree import ElementTree as ET

from data_imports.workbook_package import NS, WorkbookPackage, expand_shared_formulas, set_cell, tag

EXCLUDED_SERVICE_TYPES = "non_reportable_service_types"
_PAYER_SCOPE = re.compile(
    r"COUNTIF\(reportable_payers,IFERROR\(INDEX\(Aufträge!\$E\$4:\$E\$1999,"
    r'MATCH\(([^,]+),Aufträge!\$A\$4:\$A\$1999,0\)\),""\)\)>0'
)


def service_scope(key: str) -> str:
    """Wahr, wenn die Leistungsart des Auftrags nicht von der Meldepflicht ausgenommen ist."""
    return (
        f"COUNTIF({EXCLUDED_SERVICE_TYPES},IFERROR(INDEX(service_types[code],"
        f"MATCH(INDEX(Aufträge!$B$4:$B$1999,MATCH({key},Aufträge!$A$4:$A$1999,0)),"
        'service_types[service_type_id],0)),""))=0'
    )


def restrict_reportable_scope(formula: str) -> str:
    """Ergänzt jede Kostenträger-Bedingung um die Leistungsart; Zählformeln als Faktor, sonst in AND."""
    if EXCLUDED_SERVICE_TYPES in formula:
        return formula

    def extend(match: re.Match[str]) -> str:
        key = match.group(1)
        separator = ")*(" if key.startswith("Betreuungen!") else ","
        return match.group(0) + separator + service_scope(key)

    return _PAYER_SCOPE.sub(extend, formula)


def write_excluded_service_types(package: WorkbookPackage, root: ET.Element, codes: list[str]) -> None:
    """Sichtbare kleine Werteliste im Prüfkatalog, analog zu den meldepflichtigen Kostenträgern."""
    set_cell(root, "P2", "Nicht meldepflichtige Leistungsarten", "21")
    for index, code in enumerate(codes, 4):
        set_cell(root, f"P{index}", code)
    package.define_name(EXCLUDED_SERVICE_TYPES, f"Prüfkatalog!$P$4:$P${max(4, len(codes) + 3)}")


def exclude_service_types_from_reporting(package: WorkbookPackage, codes: list[str]) -> int:
    """Stellt eine vorhandene Mappe um, ohne Eingaben zu berühren; gibt die Zahl geänderter Formeln zurück."""
    catalog = package.read_sheet("Prüfkatalog")
    write_excluded_service_types(package, catalog, codes)
    package.save_sheet("Prüfkatalog", catalog)
    changed = 0
    for title in package.sheets:
        root = package.read_sheet(title)
        if not any("reportable_payers" in (f.text or "") for f in root.iter(tag("f"))):
            continue
        expand_shared_formulas(root)
        for formula in root.iter(tag("f")):
            updated = restrict_reportable_scope(formula.text or "")
            if updated != (formula.text or ""):
                formula.text = updated
                changed += 1
        package.save_sheet(title, root)
    for path in [p for p in package.parts if re.fullmatch(r"xl/tables/table\d+\.xml", p)]:
        table = ET.fromstring(package.parts[path])
        nodes = table.findall("m:tableColumns/m:tableColumn/m:calculatedColumnFormula", NS)
        if any("reportable_payers" in (n.text or "") for n in nodes):
            for node in nodes:
                node.text = restrict_reportable_scope(node.text or "")
            package.put_table(path, table)
    return changed
