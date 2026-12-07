# Umsetzungslog: Umstellung auf Kinder, Aufträge und Betreuungen

Begleitet das [Backlog](backlog_umstellung_datenmodell.md). Muster wie
[umsetzungslog.md](../../umsetzungslog.md): neueste Einträge zuerst, ein Abschnitt je Tag.

## Übergabe

Diesen Abschnitt liest jedes Modell zuerst und überschreibt ihn am Ende jeder Sitzung. Er ist der
einzige Ort, der den aktuellen Stand trägt; die Einträge darunter sind die Begründung dafür.

The handover continues in English from 2026-10-10; historical entries below keep their language.

- **No `PRÜFEN` in invoice file names 2026-12-07:** at Stephan's request, invoices with findings keep the plain name `{invoice_id}_{from}_{to}_{application_number}_{payer}`; a missing application number leaves its field empty (`__`). The summary column «Prüfen», the log warning and `invoices_befunde.json` are unchanged. Import finding text 42, runbook step 6 and the DM-12 spec updated; new test `test_flagged_invoice_keeps_plain_file_name`. 77 tests and nox pass.

- **Faker acceptance workbook 2026-10-12:** separate ignored output/faker_test_2026-10/wegpiraten_datenbank_faker.xlsx, based on the current 21-sheet input-grouped/direct-comment template. Seed 20261012, 29 documented domain scenarios, 26 mandates/25 children. Customer rows, legacy data, cached values, shared strings, comments, pictures and document metadata removed; dropdown/formula structure retained. Generator tools/create_fake_masterdata.py, Faker dev/test dependency and two reproducibility/domain tests. Own isolated config/DB only. Customer source and production SQLite unchanged.

- **Branch:** `feature/datamodel-v2`; fallback branch/tag `backup/pre-datamodel-v2` / `pre-datamodel-v2` at `e960512`. No push or merge in this session.
- **Deadline:** workbook handover by late October; October invoices with the new schema in early November.
- **Completed:** common schema and consumer switch DM-10–15, DM-20–23, DM-30–33, DM-40/42/43. `v_mandate`, SA sentinel, per-row legacy mapping, new timesheets, invoices and reports implemented. Specification: `dm12_dm15_dm22_implementierung.md`.
- **September evidence:** DM-34 financial comparison completed, 167 identical service rows, 53 invoices, all 53 archived amounts match, CHF 60,385.93 rounded total. Evidence remains ignored under `output/test_datamodel_2026-09_20261010`. Details: `dm34_september_2026.md`. Nine invoices flagged. Two salutation differences and one budget difference documented.
- **Reports and assignments:** DM-84/86 implemented; Stephan's 2026-10-12 correction merges responsibility history into Zuordnung MA / relation_mandate_emp. Optional valid_from/valid_to now in D:E after input-column grouping; no separate assignment_history source. Reports use due_date, timesheets use month overlap and one header per pair, distinct returning-employee periods survive import. Historical roles/rows stay unchanged; a change closes the old row and adds a new one. Maintenance instructions are in Anleitung rows 91–99 and the runbook. DM-87 records the newly requested complete client report grouped by P, including clients without appointments; it is not implemented yet.
- **Customer-workbook checkpoint:** same delivery path under ignored `output/uebergabe_stammdaten_2026-10-11/wegpiraten_datenbank.xlsx`, now 21 sheets and unified assignments. All 3,981 non-empty input cells, customer-edited sheet order and register colours preserved. Snapshot of the edited pre-consolidation source under backup/kundenstand_reihenfolge_farben_vor_vereinigung.xlsx; - Kopie remains unchanged. LibreOffice recalculation has 0 formula errors, including a disposable three-switch boundary example. General review: 0 technical defects, 13 customer-data findings. Isolated import/report regeneration succeeded: 637 records, 144/146 reports, eleven employee lists, 72 unique monthly timesheet pairs. Original import/live DB unchanged.
- **Input-column grouping 2026-10-12:** Kinder A:Q, Ansprechpersonen A:H, Zuordnung MA A:E, Berichte A:G; displays follow each input block. Report mandate_id moved to H. Reordered cells, table columns, formulas (including dynamic range endpoints), dropdowns, names, conditional formatting/extensions and column properties together. New-sheet descriptions explain their distinct purposes; stale instructions in Anleitung/runbook corrected, Word regenerated. All 15,344 compared table values unchanged after LibreOffice recalculation, 0 formula errors, 0 technical review issues, 13 unchanged data findings, 72 finding-list rows. Style part/comments, sheet order and colours preserved. Backup: backup/kundenstand_vor_spaltengruppierung_20261012.xlsx; evidence: wegpiraten_datenbank.spaltengruppierung.json. All 64 tests and nox pass. Windows check must be repeated for this layout; the 14:52 report applies to the previous layout.
- **Finding-list visibility:** Stephan confirmed the list works in LibreOffice and Excel; the view was scrolled to row 137, below the findings. No selection-logic defect. Saved viewport/selection reset to A5. No data correction or schema simplification applied to family/contact/placement relationships.
- **Input presentation and identifiers 2026-10-12:** corrected inherited gray/date-display styles in Zuordnung MA D:E and inconsistent formatting of blank added inputs. Data-table inputs now have no fill, calculated/read-only information gray, both thin borders; existing number/text formats retained. Conventions for new identifiers: BP0001 (adult), KB0001 (child/adult relation), PL0001 (placement), permanent per-list sequences; existing IDs stay valid, no new mandatory format validation. Prüfungen G is already a calculated mirror of Prüfkatalog G, not an input; H:M legacy helpers now fully hidden. F labels explicitly open the whole unfiltered Fehlerliste. Descriptions and both runbook formats updated. Recalculation/general review: 0 technical issues, unchanged 13 data issues and 72 finding rows. All data/cached values retained apart from intended labels; tab order/colours/comments preserved. Backup: backup/kundenstand_vor_eingabeformaten_20261012.xlsx; evidence: wegpiraten_datenbank.eingabeformate.json. 64 tests and nox pass; Windows acceptance must be repeated.
- **Next independent work:** remaining Windows Excel acceptance for DM-80/82 and customer corrections DM-81. DM-83 and the authorised DM-85 contact/residence/placement fields are implemented in source copy and importer. Before the next customer-workbook import, perform and document a fresh general review of the edited source; unresolved data may still make import fail. Synthetic tests are independent; no fake customer data required. Other open work: DM-16/61, DM-41, DM-50.
- **Current comment workflow, supersedes the preceding catalogue-input description:** Stephan requires direct free text in Prüfungen G. All 59 checks remain visible on fixed ID-linked rows; A:F turns gray/struck through at count 0, G stays readable/editable. Six comments preserved by check ID, technical Prüfkatalog hidden and only mirrors the comments. No moving/compacting rows when counts change. Full-list sort/filter covers the hidden ID column too. Descriptions, both runbook formats and source builders updated. 65 tests and nox pass; recalculation/review: 0 technical / 13 data findings, 72 finding rows. Backup: backup/kundenstand_vor_direkten_pruefungskommentaren_20261012.xlsx. Windows acceptance remains open.
- **Windows automatic check 2026-10-12 at 14:52:** passed for the consolidated 21-sheet workbook after the style correction. Excel opened without repair, found 34 runtime names and no formula errors after full rebuild; five sampled dropdown formulas are present. Diagnostics show five open error checks and 72 records with findings. Evidence: ignored delivery directory, wegpiraten_datenbank.pruefung.txt (replaces the earlier report). Manual insert/delete/sort, new-row autofill and link/comment checks remain outstanding; DM-06 is not fully closed.
- **Excel opening failure at 14:34:** inspection found an orphan shared formula in Fehlerliste M10: the consolidation overwrote its shared anchor M2 when reducing the helper-source list. LibreOffice did not reject it and the former general review missed it. Restored the formula from the preserved source, expanded shared formulas before future finding-list edits, and added a technical orphan check. Two regression tests added (57 total). The defect is corrected locally; Windows reopening is still required to confirm it caused the COM Open failure.
- **Excel repair log at 14:44:** opening still failed after the formula correction. Stephan supplied Excel's repair log: styles.xml was rejected, followed by lost worksheet formatting. The new instruction style (cellXfs index 101) appended alignment after protection, violating CT_Xf child order. Corrected the builder to insert alignment first and patched only this element order in the delivery workbook; every other ZIP part is byte-identical. Backup: backup/vereinigung_vor_excel_formatkorrektur.xlsx. General review now detects invalid cell-format child order; two regression cases pass. Ten package tests and nox lint/typecheck pass; corrected workbook review: 0 technical issues, unchanged 13 data findings. SHA-256: bdcf8359df821cebd24ffbb2cad66da23d4442007a1548a0bc7d383b866595af. Windows reopening passed at 14:52; full manual acceptance remains pending. The earlier orphan was a separate defect, not established as the opening failure's cause.
- **Waiting for Stephan:** DM-06 real Windows Excel, acceptance DM-34, operator rehearsal DM-51, customer test feedback, final customer handover DM-52 and merge DM-53. DM-60 test handover is complete. Stephan’s own tests have no findings so far; their exact scope does not establish formal DM-06/51 completion. Q1–Q4 answered. October test sheets use a test password and must not be distributed.
- **Model attribution:** Codex / GPT-6, exact variant not exposed. No independent Opus/Astra review is claimed. Stephan explicitly authorized implementation.
- **DM-70 validation:** 38 active tests passed; nox lint/typecheck passed with 0 errors and 0 warnings. Includes month/status selection, P versus S assignment, non-blocking missing/ambiguous references, empty employee files, literal free text, reruns and CLI invocation.
- **Validation:** 38 tests passed before retirement of three one-off migration tests; 35 active tests passed after cleanup in `.nox/test`; `nox` lint/typecheck including reports passed (0 errors/warnings). Nox test dependency installation previously failed on network access; direct tests passed. All 94 workbook-derived mandate headers match the view; all 53 SCOR checks valid; PDF layout sampled. Windows-specific validation remains open.
- **Operating scope:** temporary aid until WEGROSE. Customer-maintained XLSX is authoritative; SQLite disposable. Correct findings in XLSX and rebuild. Skip unusable invoices with logged reasons; keep reviewable invoices flagged in the summary column «Prüfen» (no longer in the file name since 2026-12-07). Current Indexkind also for historical runs. Accordix per Betreuung. Manual `Ohne Berechnung` positions visible at CHF 0.

## Eintragsvorlage

```markdown
- **DM-nn Kurztitel** `[Modell]` (Status: erledigt | Teil erledigt | Entwurf, Opus-Review offen | abgebrochen):
  Was geändert wurde, mit Dateien. Entscheidungen und warum. Prüfung: Befehl und Ergebnis
  (z.B. `nox`: 0 Fehler, `pytest`: 14/14). Offen: was der Nächste wissen muss.
```

Regeln:

- Das Modell steht in jedem Eintrag, damit sichtbar ist, welche Stufe eine Entscheidung getroffen hat.
- Spezifikationen aus `[Opus]`-Aufgaben stehen vollständig im Eintrag oder als eigene Datei unter
  `docs/dev/`, auf die der Eintrag verweist. Eine Spezifikation, die nur im Chat stand, gibt es nicht.
- Prüfergebnisse werden zusammengefasst (Anzahl bestanden, Namen der Fehlschläge), keine
  Rohausgaben.
- Keine Personendaten im Log. Aufträge und Kinder mit Nummer nennen, Namen nur, wo das Konzept
  sie schon als Beispiel führt.

## 2026-12-07

- **Log directory and readable masterdata import log** `[Claude Opus]` (Status: done):
  Stephan asked to rename the log directory from `.logs` to `logs` and to log masterdata imports
  again in a form fit for the customer; the JSON findings file was only usable internally.
  `structure.log_path` default and config now `logs`, new `Config.get_log_path()` used by the
  timesheet import and generation reports, `.gitignore` and test fixture follow. Existing log files
  moved. `make import-master` now writes `logs/stammdaten_import_<stamp>.md` and `.xlsx`: source
  file, imported rows per sheet (sheet titles, not table names), every finding with sheet, row, key,
  message and rule number. `output/stammdaten_befunde.json` stays unchanged for internal use.
  Runbook step 3 and 5 name the log files. Check: `nox` lint/typecheck clean, `nox -s test` 76/76.

## 2026-10-12

- **Faker workbook for manual acceptance** `[Codex / GPT-6]`
  (Status: locally verified; Windows acceptance separate): Stephan requested a
  synthetic file matching the current source structure. Added reproducible de_CH
  Faker names/addresses with TEST labels, non-routable contact placeholders and
  example.invalid mail addresses. Twenty-nine scenarios cover normal/sibling,
  parallel/successor mandates, P boundaries/gaps/overlap/return/support, TS off,
  mandate periods, private payers, planned/unplanned exits, explicit reports,
  statuses/dates/duplicates, missing references, shared adults and placements.
  Entirely replaced imported inputs, removed old formula caches/global strings,
  legacy rows, comments/media/doc properties and old cloud-path parameters. Native
  21-sheet/table/formula structure and direct check-comment workflow retained.
  Template TRUE()/FALSE() checkbox formulas required explicit input classification;
  they are replaced by generated booleans, not mistaken for display formulas.
  Imported 195 records, 37/38 reports (intentional duplicate skipped); eight employee
  lists and overview generated, 17 unique monthly timesheet pairs. Verified three
  responsibility boundaries, overlap/gap findings, TS-off exclusion, return-pair
  deduplication and zero interval-generated reports. General review: 0 technical
  defects / 16 intentional data findings; LibreOffice: 0 formula errors. All 21
  sheets rendered in a reduced display-only preview; input presentation normalised.
  Validation: 67 tests and nox pass. Customer template/live DB remain unchanged.

- **Direct comments and visible completed checks** `[Codex / GPT-6]`
  (Status: locally verified; Windows acceptance pending): Stephan rejected the
  mirrored-comment input workflow and requested a single direct free-text column
  in Prüfungen G. He then requested count-zero checks remain visible and struck
  through. Implemented fixed rows linked by hidden check IDs instead of compacting
  open checks by rank. All 59 checks are visible; A:F gray/struck at zero, G normal
  and editable. Six customer comments migrated by ID; the hidden technical
  catalogue now mirrors G without a circular formula dependency. Whole-list
  filtering/sorting includes the ID column. Descriptions and both runbook formats
  updated, builders use the same workflow. Regression verifies direct text remains
  attached after counts/ranks change and repeated application. LibreOffice
  recalculation/review: 0 technical / 13 data findings; master inputs unchanged.
  Validation: 65 tests and nox passed; changed view rendered. Windows acceptance
  remains required. The former catalogue-comment workflow is superseded.

- **Consistent input formatting and permanent supplementary IDs** `[Codex / GPT-6]`
  (Status: locally verified; Windows acceptance pending): Stephan identified gray
  input dates and inconsistent borders in added address fields. Normalised table
  data styles and column defaults: inputs without fill, calculated/read-only cells
  gray, thin borders for both; number/text formats retained. Filled missing blank
  input cells inside tables so column styles do not produce a different appearance.
  Added BP/KB/PL identifier examples and permanent numbering guidance to sheet
  descriptions and runbook, without renaming existing data or adding restrictive
  validation. Prüfungen G already mirrors customer comments from the fixed
  Prüfkatalog; it is not editable. Hidden the whole legacy H:M helper block and
  renamed F links to Fehlerliste öffnen, explicitly unfiltered. All data and
  calculated values unchanged except the intended descriptions/link labels.
  Recalculation and general review: 0 technical / 13 data issues, 72 finding rows.
  Tab order/colours and comment/VML parts retained; changed views rendered and
  reviewed. Backup and evidence beside the delivery workbook. Validation: 64 tests
  and nox lint/typecheck passed. No Windows pass claimed for the revised styles.

- **Group workbook inputs and explain related data** `[Codex / GPT-6]`
  (Status: implemented locally; Windows layout acceptance pending): Stephan
  requested contiguous input blocks followed by calculated information. Added
  workbook_layout and tools/group_workbook_inputs.py for the four interleaved
  sheets. Remapped cells, formulas, table column order, calculated column formulas,
  named ranges, dropdowns, conditional-formatting extensions and column properties.
  A first recalculation exposed unshifted dynamic range endpoints after INDEX;
  corrected the tokenizer handling and added two regression cases. Final
  recalculation: 0 formula errors; all 15,344 table values match the source. All
  3,981 non-empty inputs, styles, comments, tab order and colours retained. General
  review: 0 technical / 13 customer-data findings. Descriptions explain the new
  contact, relationship, placement and catalogue sheets. Anleitung and both
  runbook formats now use the new columns. Rendering reviewed. Stephan clarified
  that the apparently empty finding list was scrolled below its 72 entries;
  restored its opening view to A5 without changing selection logic. DM-87 captures
  the requested complete client report grouped by P; current appointment reports
  are insufficient. No schema merge inferred from the simplification question:
  sibling grouping, adult contact data, child-specific guardianship and placements
  carry different facts. Validation: 64 tests passed, nox lint/typecheck passed.
  The earlier Windows pass is not reused for the changed column layout.

- **Consolidated workbook passes automatic Windows Excel check** `[Codex / GPT-6]`
  (Status: automatic acceptance passed; manual editing checks open): Stephan
  replaced the delivery-directory report with the 14:52 run. Excel opened all
  21 sheets without repair, reported 34 runtime names and no formula errors after
  CalculateFullRebuild. All five sampled dropdown formulas are present. Diagnostics
  show five open error checks and 72 records with findings; these are workbook
  data findings, not Excel formula failures. This confirms reopening after the
  style XML correction. Manual insertion/deletion/sorting, new-row autofill and
  link/comment interaction remain unverified; DM-06/80/82 are not fully accepted.

- **Excel style XML order corrected after repair evidence** `[Codex / GPT-6]`
  (Status: locally corrected; Windows opening confirmation pending): The 14:44
  repeat still failed in Workbooks.Open. Excel's manual recovery log rejected
  styles.xml and then repaired formatting throughout the workbook. The assignment
  consolidation copied a protected style and appended alignment after protection;
  CT_Xf requires alignment, protection, extLst in that order. Fixed the builder
  and changed only the two-child order in the delivery style. All other ZIP parts
  remain byte-identical, preserving inputs, formulas, caches, sheet order and
  colours. Saved the prior file in backup/vereinigung_vor_excel_formatkorrektur.xlsx.
  General review now rejects invalid or duplicate cell-format child order.
  Regression cases cover invalid and valid sequences; ten package tests pass.
  Validation: nox lint/typecheck passed with 0 errors/warnings; workbook general
  review has 0 technical issues and the same 13 customer findings. Windows opening
  remains unverified. The earlier shared-formula fix repaired a separate defect;
  it did not resolve the actual observed opening failure.

- **Orphan Excel shared formula corrected** `[Codex / GPT-6]`
  (Status: locally corrected; Windows opening confirmation pending): Stephan's
  14:34 COM check failed in Workbooks.Open before any inspection. Native package
  comparison found one shared-formula follower in Fehlerliste M10 with no anchor.
  Shrinking the helper-source list overwrote M2:M9, including the M2 anchor, and
  left M10 behind. This is a structural defect introduced by the consolidation;
  LibreOffice's successful recalculation and the previous review did not establish
  Excel validity. Restored M10 = M9+L9 from the saved source. _findings now expands
  shared formulas before partial edits; general review rejects orphan followers.
  Regression tests cover anchor replacement and rejection of an orphan with a
  valid-looking cache. Validation: 57 tests passed; nox lint/typecheck passed;
  native package relationships valid, no missing shared anchors, LibreOffice
  recalculation without formula errors. Customer inputs/order/colours retained.
  COM failure causality is not claimed until the corrected file opens in Windows.

- **One assignment source instead of duplicate history** `[Codex / GPT-6]`
  (Status: implemented; new Windows acceptance required): Stephan identified the
  duplicated mandate/employee/role relationship and authorised merging its periods
  into Zuordnung MA. Added optional valid_from/valid_to; legacy empty bounds are
  unbounded. Import retains distinct periods for a returning employee, identifies
  exact duplicates and uses source_row only as derived SQLite provenance. Reports
  resolve P at due_date without fallback for gaps/overlap/invalid periods. Current
  overview metadata uses the generation date. Timesheet generation and importer
  employee lookup filter month overlap and deduplicate each pair. Current-P data
  warnings use today's date; P interval overlaps are diagnosed separately.
  Native workbook patch removes the empty history sheet, extends Zuordnung MA in
  P:Q, updates report and assignment formulas and stable catalogue checks, and adds
  explicit maintenance rules in Anleitung. Old workflows for deleting support rows
  were corrected in the runbook. Customer-edited sheet order and register colours
  are preserved; original import source and the earlier - Kopie remain untouched.
  Verification: 55 tests passed, nox lint/typecheck passed. Legacy blank secondary
  roles remain warnings and do not hide an otherwise unique P. A stale isolated
  test config initially lacked the date columns; refreshed its entity definitions
  and reran successfully. Final general review: 0 technical issues / 13 customer
  findings. Isolated import: 637 records, 144/146 report rows (known duplicates
  skipped), eleven employee lists and overview regenerated, 72 unique monthly pairs.
  Native formula recalculation has no errors; 31.07./01.08./01.01. boundaries select
  the expected successive employees. Four changed views rendered and inspected.
  Windows full rebuild and manual table editing acceptance remain required for the
  consolidated file; the earlier automatic pass is not reused as final evidence.

- **Windows automatic acceptance check passed** `[Codex / GPT-6]`
  (Status: automatic check complete; manual editing checks open): Stephan supplied
  the 10:36 rerun report. Excel opened all 22 sheets without repair, reported 34
  runtime names, found no formula errors after full rebuild and exposed the five
  expected sampled validation formulas. Diagnostics are populated: five open error
  checks and 71 records with findings. These are customer data findings, not formula
  failures. No manual editing acceptance is inferred from the script. Evidence
  remains ignored alongside the deliverable; no customer workbook was changed.

- **Windows acceptance report rejected as inconclusive** `[Codex / GPT-6]`
  (Status: script corrected; Windows rerun required): Uploaded report says zero
  defined names and empty validations; source and duplicate copy remain identical
  to the final prepared hash and contain 29 defined names. The previous script
  continued after PowerShell errors and used a relative path. Mojibake also shows
  an encoding mismatch. Neither cause is confirmed without the console errors.
  Added fail-fast checks, absolute paths, finally cleanup and BOM; removed deletion
  of unrelated Excel repair logs. No workbook data changes. Windows Excel COM and
  PowerShell are unavailable locally, so no successful script execution is claimed.

- **Checkpoint 3: isolated customer import, delivery guidance and final diagnostics**
  `[Codex / GPT-6]` (Status: locally verified; Windows Excel acceptance open):
  General review before the isolated import, no technical defects. Fixed an overly
  broad gender-code check: contact salutations Frau/Herr are distinct from child
  gender codes. Regression check added. Final general review has 13 data findings;
  an intermediate 62 count included 49 false contact-salutation warnings and was
  replaced. Isolated import: 637 records, 144/146 reports (two known duplicate IDs
  skipped), eleven employee lists and the new employee overview. Production SQLite
  and original source untouched. Rendered ten changed views from a reduced,
  display-only preview because full Artifact Tool import exceeds its heap limit.
  Added text styles for new phone/postcode fields and wrapped catalogue text;
  original style definitions remain intact. Updated German runbook input boundaries,
  fixed-comment workflow and optional child/adult/responsibility source guidance.
  Private delivery notes/evidence stay ignored; no client names entered Git.
  Final verification repeated against the delivered file after presentation changes:
  original input values and existing style definitions preserved; no technical
  review findings; isolated import and both report outputs regenerated successfully.
  Validation: 52 tests passed; nox lint/typecheck passed, 0 errors/warnings.

- **Checkpoint 2: native customer-workbook preparation and general review**
  `[Codex / GPT-6]` (Status: complete; isolated import/visual handover next):
  Added workbook_package and workbook_upgrade plus tools/prepare_masterdata.py.
  Native ZIP/XML patches preserve unknown Excel extensions instead of round-tripping
  the large original through the unavailable Artifact Tool importer. Refilled lost
  report FKs/helper formulas; cumulative counters now anchor to the header through
  INDEX/ROW, never to a deletable predecessor. An initial structured-row counter
  variant failed in LibreOffice and was replaced before delivery. Added blank
  assignment_history, related_person, person_related_person and placement source
  tables, contact/residence/billing-email columns, validations and helper formulas.
  Added stable Prüfkatalog and retained all six customer comments against fixed IDs;
  expanded open checks and Fehlerliste with direct row links. Berichte now derives
  responsibility at due date from source history. General review is independent of
  import and catches broken/missing caches, missing/duplicate keys, unknown FKs,
  dates/codes and input outside table boundaries.
  Evidence: 3,981 existing non-empty input cells preserved; original SHA unchanged.
  After LibreOffice recalculation of a disposable copy, 0 formula errors and
  194,377 formula cache values merged into the native deliverable. All four original
  x14 extension subtrees preserved semantically; styles/shared strings byte-identical.
  General review: 0 technical issues, 13 outstanding customer-data issues in the
  first reviewed pass, including two duplicate report IDs. No customer data corrected.
  Validation: 52 synthetic tests passed, including five native-package/review tests;
  nox lint/typecheck passed. Delivery files and private evidence remain ignored.

## 2026-10-11

- **Checkpoint 1: additive source schema and independent diagnostics** `[Codex / GPT-6]`
  (Status: complete): Added optional related_person, person_related_person and
  placement tables, optional child residence fields and payer billing_email. Shared
  adults have child-specific role/guardianship links; index-child/family grouping is
  unchanged. Existing formats remain importable. Added masterdata_checks independent
  of Excel caches for missing mandate/report references, primary responsibility,
  report deadlines/completion/closing reports, code spelling, intervals, emails,
  relationships and overlapping P periods. Planned exits need no exit reason;
  unplanned exit checks are scoped to configured Accordix payers. Duplicate report
  import findings now carry invariant 37. Validation: 47 synthetic tests passed;
  nox lint/typecheck passed, 0 errors/warnings. Customer source and live DB unchanged.
  Artifact Tool import of the large original exhausted its 4 GB JS heap twice;
  direct native-package patching will preserve existing Excel extensions instead
  of round-tripping the source through a lossy workbook writer. No further full
  Artifact Tool import retry is planned; small addition/preview workbooks remain usable.

- **Customer-master implementation authorised; stable checkpoints** `[Codex / GPT-6]`
  (Status: in progress): Stephan approved the proposed child/contact relationships
  and delivery sequence and will be AFK. No further approval is needed for routine
  technical choices within this scope. Planned independently recoverable checkpoints:
  (1) additive contact/placement schema and importer warnings, synthetic tests;
  (2) lossless source-workbook formula repair and stable diagnostics;
  (3) blank source input tables/dropdowns, handover workbook and instructions;
  (4) general source review, isolated import and output verification, final manifest.
  Each completed checkpoint gets a passing check, this log and a local commit.
  Keep the original import XLSX and live SQLite unchanged. Customer data findings
  remain customer corrections. Windows-specific acceptance is reported separately
  and does not block completing all locally verifiable work.

- **Master-workbook handover and child-specific contact proposal** `[Codex / GPT-6]`
  (Status: proposal recorded, implementation open): Stephan clarified that the
  customer receives a technically expanded copy based on the current import XLSX
  and continues correcting it. Added the proposed delivery sequence and preservation
  checks to the backlog. Refined DM-85's draft into one adult/contact table plus
  child-specific relationships to avoid duplicate contacts and incorrect family-wide
  guardian assumptions. Retaining the existing sibling label is proposed; no family
  table/key migration is approved or implemented. Corrected the data-model document
  to mark the Nipote family grouping as Stephan's demo assumption, not confirmed
  customer data. No source-workbook, code, live DB or customer import changes.

- **Due-date responsibility and employee overview DM-84/86** `[Codex / GPT-6]`
  (Status: implementation complete; customer-workbook rollout/Windows acceptance
  open): Stephan decided report responsibility at due date and requested the
  employee-sheet layout from the old Klientenübersicht without Übersicht, repeated
  name columns or row-1 legend. Added optional `assignment_history` import,
  source-table instructions and a shared P-period resolver. Closed periods remain
  in XLSX; outputs do not write back and no report recurrence is generated. With
  no history, use current P and explicitly label historical responsibility unknown.
  History gaps, overlaps, invalid periods or missing employees remain findings.
  Updated Terminlisten to use the same resolver and expose its assignment basis.
  Added CLI/Make target `klientenuebersicht MONTH`, preceding Legende, employee
  grids for stand year/following year, complete Berichtsdetails and Nicht zugeordnet.
  Current mandate metadata is clearly labelled, budgets in hours/month, one row
  per mandate so parallel/follow-up orders remain distinct. Multiple same-month
  appointments/statuses retained; mixed-form cells use a neutral fill. Added
  optional contact phone/email columns to Config/import and the synthetic fixture;
  old workbooks without them/history remain supported. Payer email and source
  workbook extension are still open. Parent/guardian/placement history remains
  optional and changing guardian responsibility is deferred by Stephan.
  Validation: 45 synthetic tests and nox lint/typecheck passed (0 errors/warnings).
  Includes source history import, boundary days, next-year employee, S support,
  gaps, same-person overlapping periods, invalid dates, missing employee, all
  statuses, no-date/out-of-grid reports, literal formula-like text, repeat output,
  CLI and old-format import. Source XLSX hash is unchanged. No customer import or
  live DB writes; synthetic demo is under ignored `output/report_demo_2026-10-11/`.
  Preview ranges rendered with Artifact Tool; dates also checked in LibreOffice
  PDF export because Artifact Tool displayed imported date formats as serials.
  Windows Excel acceptance is not claimed; no independent Astra review.

- **Implementation order and pre-import review** `[Codex / GPT-6]`
  (Status: operating clarification recorded): Stephan accepts a temporarily failing
  `make import-master` while customer data remains uncorrected. Customer corrections
  happen later and do not block technical implementation. Added a general agent
  review before the next customer-workbook import and moved DM-80/82 ahead of
  DM-81 in the delivery order. Existing model-class requirements for domain
  specifications do not apply to routine formula repair or optional contact fields.
  Confirmed from code that interval values are imported but neither import nor
  reporting creates implicit report appointments. No new import, workbook changes
  or implementation claimed in this planning update.

- **Runbook warnings for workbook formulas** `[Codex / GPT-6]`
  (Status: completed): At Stephan's request, added German customer-facing
  instructions to the data-care runbook: exact editable/calculated column ranges,
  separate copying of Berichte A:B and D:H to preserve C, no whole-row pasting,
  preservation checks for new table rows, and an interim procedure for deleting
  records while DM-80 is open. Explained the broken counters in Aufträge AP,
  Betreuungen AD and Berichte T, the unreliable Fehlerliste on reference errors,
  and drifting notes next to the dynamic check list. Updated renewal and employee
  removal instructions to agree with the warning; corrected the obsolete
  Prüfkatalog-sheet reference and the claim that ended mandates keep generating
  timesheets. Linked the warning from the monthly operating runbook before import.
  Workbook repair is not claimed. Validation: documentation diff/link review and
  `nox` lint/typecheck; no implementation changes or new tests.

- **Customer workbook review and proposal DM-80–86** `[Codex / GPT-6]`
  (Status: review and requested plan completed; implementation open):
  Reviewed formulas, stored values, import-table structure, keys, references,
  dates and customer input changes against the handover copy. Read the original
  Klientenübersicht layout and report-colour legend. Added findings, all six
  column-G comment dispositions, implementation order, risks, acceptance criteria
  and open customer decisions to the data-model backlog; linked from the main
  backlog. Fifteen literal `#REF!` formulas propagate through hidden counters into
  5,623 stored error cells. Missing report helpers leave three FKs blank, and
  R076/R126 each occur twice. A26050 lacks requester/payer/business number.
  The 14 missing-exit-reason warnings concern planned exits and contradict the
  existing Accordix mapping. Other findings and exact cells/IDs are in the plan.
  Recommended additive history/contact/placement tables and a SQLite annual-grid
  export with full report detail; no general history reconstruction or recurrence
  engine. Historical responsibility/date semantics require customer agreement.
  Customer workbooks, their comments, live SQLite and cloud files remain unchanged;
  reference workbook contains customer data and remains untracked, not committed.
  Validation: read-only extraction and input-field comparison; source SHA-256
  retained in the backlog. `nox`: lint/typecheck passed, 0 errors and 0 warnings.
  No new implementation tests, Excel recalculation or financial run were claimed.
  No independent Opus/Astra review; proposal only.

## 2026-10-10

Journal entries continue in English from this date; earlier German entries remain unchanged.

- **Customer test handover and operator feedback** `[Codex / GPT-6]`
  (Status: test handover completed; final acceptance pending):
  Stephan reports that he handed everything over for testing and also tested it
  himself; everything looks good so far. DM-60 is complete as a test handover.
  Customer test results and final acceptance remain pending. The report does not
  specify Windows Excel checks or a full runbook rehearsal; DM-06/51 are not
  closed on that basis. No new defects, code changes or test executions in this
  documentation update. Prior automated validation remains 38 passing tests and
  nox lint/typecheck with 0 errors and 0 warnings.


- **DM-70 monthly report appointments** `[Codex / GPT-6]` (Status: completed):
  Stephan explicitly requested implementation now, overriding the earlier deferral.
  Added `reports/terminliste.py`, CLI `terminliste` and separate Make target:
  `make terminliste MONTH=2026-10`. Read the imported report list from SQLite;
  include deadlines within the selected month except statuses `erledigt` and
  `entfällt`, including empty status. No active-mandate or TS filter, no recurring
  date generation. Exactly one role P determines the responsible employee.
  Missing P, multiple P, missing employees or missing mandates log a warning with
  report/mandate IDs and skip only that appointment. All employees get a file,
  even with no deadlines. Files live in the configured output directory under
  `Terminlisten_YYYY-MM/Terminliste_YYYY-MM_<MA-ID>.xlsx`, sorted by deadline,
  mandate and report ID, with real Excel dates, filters and A4 landscape printing.
  Text is stored literally, including leading formula characters. Repeated runs
  overwrite the same employee/month files. Updated runbook and data model.
  Validation: 38 active tests passed; `nox` lint/typecheck passed with 0 errors
  and 0 warnings. No customer workbook, live DB or cloud files changed.


- **DM-07 lossless sandbox archive and handover staging**
  `[Codex / GPT-6, exact variant not exposed]` (Status: completed; Windows acceptance open):
  Stephan requested cleanup now. Retained all 43 sandbox files (including old workbooks,
  source JSON, build scripts, clarification lists and August Accordix reference) under ignored
  `archiv/umstellung_datenmodell_2026-10-10/sandbox/`; every file hash/size verified against
  the pre-move manifest. Archived the three one-off migration tests with their dependencies.
  Removed retired migration tools from Git and sandbox ignore exceptions; active code has
  no sandbox dependency. Kept the Windows Excel checker in `tools/`, correcting obsolete
  family-sheet validation samples for the final workbook. Prepared a byte-identical final
  workbook as `output/uebergabe_datenmodell_2026-10-10/wegpiraten_datenbank.xlsx`, alongside
  findings and Windows checker. DM-06 and actual customer delivery DM-60/52 remain open;
  no cloud write or new workbook build. Historic sandbox paths remain labelled as history.
  Validation: all 43 archived hashes match, handover hash matches, 35 active tests passed,
  nox lint/typecheck passed. Archive and handover contain customer data and remain ignored.


- **Invoice filename payer suffix** `[Codex / GPT-6, exact variant not exposed]`
  (Status: completed): Added `_{payer_id}` after the application number in the shared
  invoice filename stem. DOCX, individual PDF and their ZIP entries use the suffix.
  Existing generated files remain as they were. Validation: invoice integration test passed;
  nox lint/typecheck passed.

- **Common schema/consumer switch and September reproduction**
  `[Codex / GPT-6, exact variant not exposed]` (Status: implementation completed, acceptance open):
  Completed DM-10–15, DM-20–23, DM-30–33, DM-40/42/43. Added import preflight, typed
  mappings, source row order, structured findings, review flags and `v_mandate` (94-row workbook
  parity). SA has no fictitious care. Frozen identifier-only legacy mapping lives in `resources/`;
  per-date resolution rejects ambiguous files atomically. Current master budgets use minutes.
  Switched timesheets, invoices and reports together; Accordix groups continuous Betreuung
  through renewals; retired `extend-master`. Fixed missing AHV values becoming `nan` and
  actual header defaults F5/F8. Reports now included in nox. Tests cover renewal boundaries,
  overlaps, twins, missing contacts, SA, free positions, tariff rejection, real DOCX rendering
  and generated-sheet roundtrip. September used isolated copies of both versions: 66 sheets,
  167 identical service rows, 53 DOCX/60 PDFs each, all 53 archived invoice amounts reproduced,
  CHF 60,385.93 rounded sum. Contact/budget findings documented; nine invoices marked.
  SCOR validity checked; PDF invoice/payment layout sampled. Added reusable context comparer.
  Evidence: `dm34_september_2026.md`; contracts: `dm12_dm15_dm22_implementierung.md`.
  Updated runbooks, config examples and handover. No customer data or generated documents
  committed; original database and archives unchanged. Validation: 38/38 tests, nox passed.
  Open: DM-16/61 coverage, DM-06 Windows Excel, DM-41 Accordix August, DM-50/51 review and
  rehearsal, acceptance and merge. No push, merge or customer distribution.


- **DM-14 fixture, DM-21 label and DM-10.1 preparation** `[Codex / GPT-6, exact variant not exposed]`
  (Status: completed stable subtasks): Added `tests/fixtures/create_masterdata.py` and its
  README: eleven synthetic import tables, no customer data or sandbox dependency, family,
  parallel/follow-up mandates, substitution, exit and TS=false cases. Calculated foreign
  keys are supplied as fixture values; SA remains importer-generated, its integration test
  awaits DM-15. Added six config entities without removing old client models or switching
  runtime consumers. Verified all new fields against fixture tables and actual map_row:
  0.5 hours becomes 30 minutes once. DM-10.2 and DM-10 overall remain open until the common
  consumer switch. Changed E8 in the timesheet template to «Auftrag-Nr.:» by modifying the
  single XML label; all other ZIP parts remained byte-identical. G8 and layout unchanged.
  Validation: `nox` lint/typecheck passed, 31/31 tests passed in the existing test environment;
  additional ruff checks for new fixture/tests passed. No live database or customer source
  file changed. Next: spec review and common import/consumer migration, Windows Excel DM-06.


- **DM-05 final workbook and DM-63 check** `[Codex / GPT-6, exact variant not exposed]`
  (Status: completed): Updated sandbox migration/build scripts according to approved DM-04:
  frozen original source, separate final destination, no demo families/roles, 153 reports
  and six mandate rows marked `ZU PRÜFEN:`. Corrected predecessor application number for
  C1024; retained current successor number. No historical contact rulings applied to original
  data. Added row and catalogue checks for imported details and closing reports on predecessors
  (two findings), plus invariants 49/50. Preserved 91 issued numbers; C1089=A26047,
  C1091=A26048, C1090=A26049. Final counts: 87 persons, 94 mandates/cares, 101 links,
  49 contacts, 153 reports, zero families. Four known person merges unchanged.
  Verification: field-level source comparison, all report fields, MA pairs and roles passed;
  zero unexplained differences, zero formula errors after LibreOffice recalculation;
  strict Excel validation passed before/after recalculation. Original/testbuild unchanged by
  hash comparison. Added reusable `sandbox/verify_final.py` and three synthetic regression
  tests; full existing suite 27/27 passed. `nox` lint/typecheck passed; `nox -s test` could
  not install build dependencies due to sandbox network restrictions, direct existing test
  environment passed. Output and customer findings remain local, not in Git.
  Next: Windows Excel acceptance DM-06, then customer handover; code migration not yet started.


- **Stephan's answers and workaround scope** `[Codex / GPT-6, exact variant not exposed]`
  (Status: completed documentation update): Recorded Q1–Q4 in the review, DM-02, backlog,
  data model and handover; added the operating scope to AGENTS.md. XLSX remains the shared
  source, customer corrections trigger a complete disposable SQLite rebuild. Skip unusable
  invoices with a warning and continue; use today's index child; report each Betreuung,
  without duplicates solely from follow-up mandates. Introduction is split manually in the
  timesheet. Stephan corrected his initial exclusion instruction: «Ohne Berechnung» remains
  a visible invoice position with amount 0 CHF. Existing invoice code already supports this;
  no automatic ST99/entry-month rule or persistence added. Removed extra hash-register and
  audit-package requirements from the review. Technical Accordix grouping remains a draft,
  not a completed DM-40 implementation. No runtime code or workbook changed.
  Verification: `nox` lint passed, pyright 0 errors/0 warnings; `git diff --check` passed.

- **Plan review and Opus task specification drafts** `[Codex / GPT-6, exact variant not exposed]`
  (Status: draft, Opus review pending): Added `docs/dev/plan_review_2026-10-10.md` and linked it
  from the backlog. Reviewed the handover, DM-02/04, model/concept/runbook and affected source
  modules. Draft contracts cover DM-12, DM-15, DM-22, DM-34/41, DM-40, DM-07/43 and DM-70;
  no existing task closed. Findings: editable-only import omits two calculated foreign keys;
  SQL lacks Excel row order; legacy mapping would disappear with the sandbox; per-row mandate
  resolution requires moving header-level tariff/budget lookups; invoice comparison must allow
  a changed QR reference; ST99 denotes PRIVAT in the model, so the introduction rule needs an
  identification contract. Four questions sent to Stephan, awaiting answers. No workbook,
  customer data or runtime code changed. Verification: `nox` lint passed, pyright 0 errors,
  0 warnings; `git diff --check` passed before commit. Final build, actual invoice/Accordix
  comparison and Windows Excel acceptance remain outstanding.

## 2026-10-09

- **Korrektur: Berichte und Folgeaufträge doch übernehmen** `[Opus 5.5]` (Status: erledigt):
  Stephan: Berichte und Auftragsverkettung übernehmen, aber als «zu prüfen» markieren. DM-04:
  `FOLLOW_UPS` bleibt (mit der Korrektur der Vorgängernummer bei C1024), Berichte über
  `carry_over_handwork` (ohne Familie und Rolle). Markierung: fester Vorsatz `ZU PRÜFEN:` in der
  Bemerkung, neue Hinweis-Prüfung «Übernommene Angabe zu prüfen» (Invariante 50), verschwindet,
  sobald der Vorsatz gelöscht ist. Erwartet: 94 Aufträge, 153 Berichte, 6 markierte Aufträge.
  `import_reports.py` hat damit weiter keinen Zweck (die Berichte stehen schon im Testbuild).

- **Nur Originaldaten** `[Opus 5.5]` (Status: erledigt): Stephan: relevant sind nur die Daten aus
  der originalen Datenbank, alle Ergänzungen im Testbuild sind Demo. DM-04 neu gefasst: keine
  Übernahme aus dem Testbuild (`WEGPIRATEN_HAND` ins Leere, kein Berichts-Seed), `FOLLOW_UPS`
  leer (die drei bestätigten Folgeaufträge legt Wegpiraten als Datenpflege an, Befund B2), Berichte
  und Familien leer, Rolle P nur wo eindeutig. Neue Abnahme: Vollständigkeit gegen das Original
  (Schritt 7) statt Differenz zum Testbuild. Die Nummern A26042, A26045, A26046 bleiben unbenutzt.
  Damit wird `import_reports.py` gegenstandslos (DM-07).

- **Rollen P/S neu setzen** `[Opus 5.5]` (Status: erledigt): Stephan: Die Rollen im Testbuild
  waren ein best guess, Datenpflege. Der finale Build übernimmt sie nicht, sondern setzt P nur, wo
  genau eine Person am Auftrag arbeitet (DM-04 Schritt 4, Befund B10). Aus dem Testbuild kommen
  damit nur noch die Berichte.

- **DM-02 Gruppe B und C beantwortet** `[Opus 5.5]` (Status: erledigt): Stephan: B1 bis B10 sind
  Datenpflege bei Wegpiraten. Die Familie Nipote im Testbuild war ein Demo-Eintrag; Familien
  definiert der Kunde. Folge: Der finale Build übernimmt keine Familien aus dem Testbuild
  (DM-04 Schritt 4, Schalter in `carry_over_handwork`). B4 korrigiert: «ohne Rechnung» war meine
  Annahme, Rechnungen sind nicht Teil der Stammdaten. Gruppe C: Bericht/Zwischenbericht nur Text,
  Abschlussbericht nur am letzten Auftrag einer Kette (neue Prüfung DM-63, P1), Rhythmen
  zurückgestellt, Status vergangener Berichte bleibt leer, Notation anderer Kostenträger wird nicht
  geprüft, Vorgänger-Filter später. Datenmodell, Fragen 10 bis 14, nachgeführt. Rollen P/S: siehe nächster Eintrag.

- **DM-02 A3 entschieden** `[Opus 5.5]` (Status: erledigt): Stephan: kein Kostenträger, auch das
  KJA nicht, muss über den geänderten Nummernkreis der Rechnungen informiert werden. Damit ist
  DM-02 Gruppe A vollständig entschieden.

- **DM-02 A1 und A2 entschieden, DM-03 erledigt** `[Opus 5.5]` (Status: erledigt): Stephan:
  Accordix-Pflicht hängt am Kostenträger, P1000 ja, andere bisher nein; das Einführungsgespräch
  gibt es einmalig, nicht pro Monat. Geprüft an der alten Datei: KOB läuft nur auf einem Auftrag
  eines anderen Kostenträgers, fällt also heraus; 19 SPF/UWB-Aufträge anderer Kostenträger werden
  künftig ebenfalls nicht gemeldet. Eingetragen in `dm02_fachfragen.md`, `dm04_build_spezifikation.md`
  («Entscheide aus DM-02») und im Backlog bei DM-03, DM-40, DM-41. Prüfung: keine Codeänderung.

- **Grundsatz «markieren statt pflegen» eingearbeitet** `[Opus 5.5]` (Status: erledigt): Stephan:
  Datenpflege ist nicht Aufgabe der Umstellung, Inkonsistenzen werden benannt und markiert und
  blockieren nichts. Folgen: DM-02 neu gruppiert (A nur noch drei Regeln für die Programme, die
  bisherigen Datenfragen Nipote, doppelte Nummern, Verlängerungsmuster sind jetzt Befunde B1 bis B3);
  DM-04 übernimmt die Daten unverändert, keine neuen Folgeaufträge, keine Korrektur von Familien oder
  Schreibweisen, einzige Codekorrektur bleibt die Geschäftsnummer des Vorgängers bei C1024 (ein Fehler
  von `apply_follow_ups`, keine Datenpflege); DM-16 hält beim Import nicht mehr an, sondern schreibt
  eine Befundliste und markiert betroffene Rechnungen nach dem Muster `PRÜFEN`; DM-60 ist jetzt die
  Übergabe der Befundliste, nicht die Bereinigung.

- **DM-02 Fachfragen sortiert, DM-04 Build spezifiziert** `[Opus 5.5]` (Status: erledigt):
  `docs/dev/dm02_fachfragen.md` und `docs/dev/dm04_build_spezifikation.md`. Grundlage: Vergleich
  der eingefrorenen alten Datei (09.10.) mit dem Blatt «Klienten (alt)» des Testbuilds (Stand der
  Quelle 24.09.) und Auswertung des Blatts «Prüfungen» im Testbuild. Befunde, die über die bekannten
  offenen Fragen hinausgehen: (1) Im Testbuild ist Nipote als eine Familie erfasst, laut Klärung
  vom 24.09. sind es zwei (A1). (2) Die Folgeaufträge haben die Geschäftsnummer des Vorgängers
  geerbt; bei C1024 hat Wegpiraten inzwischen die neue Nummer eingetragen, und `apply_follow_ups`
  würde sie jetzt auch dem Vorgänger geben (DM-04 Schritt 2). (3) C1000 und C1065 zeigen seit dem
  24.09. das Muster einer überschriebenen Verlängerung (A3). (4) Perren und Burri tragen eine
  Familie mit nur einem Kind (B4). (5) Drei neue Klienten C1089 bis C1091, nächste freie
  Auftragsnummer `A26047`. Prüfung: keine Codeänderung. Offen: Antworten zu Gruppe A.

- **DM-00 abgeschlossen** `[Opus 5.5]` (Status: erledigt): Mit Stephans Freigabe `main` per
  Fast-Forward auf `e960512` (`fix/sa-sentinel-client`) gezogen, `main`, Tag `pre-datamodel-v2`,
  `backup/pre-datamodel-v2` und `feature/datamodel-v2` gepusht. Neue Regel (Stephan): nur beginnen,
  was im laufenden Kontingent fertig wird, stabile Zwischenergebnisse; im Backlog unter
  «Regeln für den Modellwechsel» und in AGENTS.md.

- **Plan nach Stephans Antworten nachgeführt** `[Opus 5.5]` (Status: erledigt):
  (1) Ausnahme von «Betriebsstabilität» bestätigt, in AGENTS.md eingetragen, dort auch der Einstieg
  für Modelle, die CLAUDE.md nicht lesen (DM-01 erledigt). Fallback-Branch
  `backup/pre-datamodel-v2` lokal angelegt.
  (2) Modellklassen: GPT-6 Astra = Opus, GPT-6.1 Sol = Sonnet, GPT-6 Luna = Haiku bestätigt (nach
  OpenAIs eigener Staffelung). Kimi K3 = Sonnet; auf Opus-Aufgaben nur als Entwurf, bis eine
  davon ein Opus-Review bestanden hat. Tabelle im Backlog, Abschnitt «Andere Anbieter».
  (3) Sandbox wird aufgelöst: neue Aufgabe DM-07, DM-62 darin aufgegangen. Keine Migration der
  SQLite-Datenbank, weil sie vor jedem Lauf neu aufgesetzt wird; deshalb entfällt auch die
  Rückwärtskompatibilität mit `clients` (DM-10, DM-53). Test-Workbook ohne `build.py` (DM-14).
  (4) Oktober-Abrechnung mit dem neuen Schema: Die Oktober-Bögen tragen noch `C…` in G8, DM-22/23
  sind damit für diesen Lauf Pflicht. Frist im Abschnitt «Termin und Rahmen».
  (5) DM-50 verlangt jetzt die Schritt-für-Schritt-Anleitung und wird vor der Generalprobe
  geschrieben, damit DM-51 genau danach läuft.

- **Alte Stammdatei eingefroren** `[Opus]` (Status: erledigt): Stephan hat `wegpiraten_datenbank.xlsx`
  aus der Kundenablage verschoben; Wegpiraten bearbeitet sie nicht mehr. Quelle für den finalen
  Build ist damit `sandbox/wegpiraten_datenbank.xlsx` (Stand 09.10.), sie ändert sich nicht mehr.
  Nächste Stammdatenänderung Ende Oktober, bis dahin müssen Unklarheiten und Datenfehler behoben
  sein. Backlog: Abschnitt «Termin» ergänzt, DM-60 nach P0 mit Frist, DM-04 auf die eingefrorene
  Quelle angepasst. Offen: mit welchen Programmen der Oktober-Lauf fakturiert.

- **Plan für die finale Umstellung** `[Opus]` (Status: erledigt): Backlog
  `docs/dev/backlog_umstellung_datenmodell.md` mit 36 Aufgaben in sechs Phasen plus P1/P2 und
  Modellzuordnung angelegt, dieses Log eingerichtet. Grundlage: Konzept, Datenmodell und
  Umstellungs-Runbook (Stand 25.09.2026), Kunde hat das Modell bestätigt.
  Befunde, die in den Plan eingeflossen sind:
  (1) `main` (`50ffaa5`) liegt 16 Commits hinter `fix/sa-sentinel-client`; der Produktivstand ist
  der Branch, nicht `main`.
  (2) Zwei Workbooks mit getrenntem Inhalt: `sandbox/wegpiraten_datenbank.xlsx` (alte Struktur,
  laufend gepflegt, Stand 09.10.) und `sandbox/wegpiraten_datenbank_neu.xlsx` (neue Struktur mit
  Handarbeit, Stand 30.09.). Die Sandbox-Skripte lesen noch `wegpiraten_datenbank(1).xlsx`, die
  nicht mehr existiert (DM-04).
  (3) `service_data` wird bei jedem Bogen-Import neu befüllt (heute nur Juni 2026, 243 Zeilen);
  die eigentliche Altlast sind die archivierten Bögen mit `C…` in G8 (DM-22), nicht die Datenbank.
  (4) 19 Module unter `src/` lesen `clients` oder `client_id`; die Rechnungsvorlage braucht
  keine Änderung, wenn die Kontextfelder ihre Namen behalten (DM-30).
  (5) Die Umstellung widerspricht AGENTS.md «Betriebsstabilität» (keine destruktiven
  Schemaänderungen, alte Importformate bleiben); Ausnahme braucht Stephans Freigabe (DM-01).
  Lokal angelegt: Tag `pre-datamodel-v2` auf `e960512`, Branch `feature/datamodel-v2` davon, Plan dort committet,
  nicht gepusht. Prüfung: keine Codeänderung, `nox` nicht gelaufen.
  Offen: Freigabe DM-00 und DM-01 durch Stephan.
