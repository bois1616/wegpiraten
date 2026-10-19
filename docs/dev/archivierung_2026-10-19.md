# Archive of the V1 → V2 intermediate states, 2026-10-19

Stephan asked to archive every intermediate state and every helper tool of the move from V1
to V2. The customer workbook in `import/wegpiraten_datenbank.xlsx` is the new baseline.

## Baseline

Stephan moved the working copy from `output/zuordnung_na_2026-10-18/`, saved in Excel at
13:14, into `import/`. That copy still carried the external Accordix link and 16 `#REF!`
references left by deleting rows in LibreOffice (order dropdowns, conditional formats in
Aufträge and Berichte). It also lacked the corrections of 2026-10-19. The baseline was
therefore regenerated from exactly this file with the last run of
`tools/update_customer_workbook.py`. The `#REF!` references were repaired from
`done/wegpiraten_datenbank.xlsx` (11:49).

- All 4,636 input values are identical to the Excel-saved source.
- No external link and no `#REF!` remain.
- After a LibreOffice recalculation there are no formula errors.
- The general review reports 3 technical issues: the Betreuungen row 100 entry A26052/C1000 lies
  outside the table. It was already present before and is still open.
- The Excel-saved source is archived as `import/wegpiraten_datenbank_vor_baseline_excel_1314.xlsx`.

## Archived

Archive directory: `archiv/umstellung_datenmodell_2026-10-19/`, which is local and ignored by
Git. `manifest.json` lists all 213 files with original path, SHA-256 and size. Every moved
file was verified after the move.

| Content | Origin |
| --- | --- |
| All intermediate workbooks, handovers, test runs and findings | `output/` (now empty) |
| Old source workbook and test import directory | `import/wegpiraten_datenbank_alt.xlsx`, `import/test_umstellung_datenmodell/` |
| Previously imported workbook versions | `done/wegpiraten_datenbank.xlsx` |
| SQLite snapshots taken before each import | `data/wegpiraten_vor_import_*.sqlite3` |
| One-off migration tools | `tools/consolidate_assignments.py`, `group_workbook_inputs.py`, `prepare_masterdata.py`, `mark_ended_assignments.py`, `exclude_accordix_service_types.py`, `update_customer_workbook.py`, `compare_invoice_contexts.py` |
| Module and test used only by `update_customer_workbook.py` | `src/data_imports/workbook_refinements.py`, `tests/test_workbook_refinements.py` |

Git history keeps the tools as well. Imported timesheets under `done/2026-*` and the live
database `data/wegpiraten.sqlite3` are operational data and stay in place.

## Kept on purpose

- `tools/excel_pruefung.ps1`: checks any workbook in real Excel and is still needed before
  handing a workbook back.
- `tools/create_fake_masterdata.py` with its test: synthetic acceptance data. It depends on
  `workbook_package`, `workbook_upgrade` and `workbook_layout`, so these modules remain.
  Their remaining dependencies, `workbook_assignments`, `workbook_reporting_scope`,
  `workbook_check_comments` and `workbook_review`, remain as well.
- Rules that run in normal operation remain active:
  - KOB is excluded from Accordix.
  - Employees with TS=FALSE are inactive.
  - Ended mandates need no primary caregiver.
  - Invoice-run findings.

Validation: `nox` lint/typecheck pass; 72 tests pass after removing the archived test.

## Addendum: reports after the mandate end

Stephan found interim reports booked on ended mandates that have a successor (R096: A23005 ended
30.09.2026, report due 15.02.2027, successor A26052). The baseline then had Betreuungen extended to
row 1000 (Excel, 13:31; archived as `import/wegpiraten_datenbank_vor_folgeauftrag_hinweis_1331.xlsx`).
A one-off patch changed only the Berichte hint formulas: an interim report due after the mandate end
now names the successor ("Bericht auf den Folgeauftrag umhängen") or asks for status «entfällt».
Final reports after the end only get the responsibility hint. Inputs are unchanged and the
recalculated workbook has no formula errors. The import reports the same finding for interim reports.

## Addendum: responsibility after the mandate end

Stephan decided that a report due after the mandate end belongs to the person with role P on the
last day of the mandate. Workbook: the Berichte column Zuständig (Nr) uses that day instead of the
due date, applied by a one-off patch, and the descriptions in Berichte and Anleitung were updated.
All 17 reports due after the mandate end now have a responsible person; 13 reports remain without
one because no unique P applies on their due date. The previous baseline is archived as
`import/wegpiraten_datenbank_vor_letzter_auftragstag.xlsx`. Python: `reports/report_data.py`
applies the same rule to Terminlisten and the client overview.
