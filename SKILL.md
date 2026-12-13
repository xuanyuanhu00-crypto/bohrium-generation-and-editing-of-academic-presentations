---
name: academic-presentation-generation-and-editing
description: Build, edit, or adapt editable academic PowerPoint decks from supplied research materials, templates and starting decks. Use for evidence-linked claims, speaker notes, real export previews and verifiable local revisions of a presentation.
---

# Generation and Editing of Academic Presentations

Read `/input/case.json`, `task.md`, `material.json`, `artifacts/slide-workorder.json` and the actual associated files. Record the requested generation, edit or adaptation mode, audience, language, time, exact page count and output filenames. Open the actual source and inventory the supplied PPTX. Preserve the original input files. Work in `/app/work` and save usable outputs under `/app/output` as soon as they exist.

## Establish slide claims and evidence

- Build a page plan around the research question, method, strongest evidence and limitations. Give each slide a role, one central claim, a speaking time and a note that explains how to read the evidence. Keep total speaking time and actual slide count within the work order. In an edit, retain unrelated slide roles and claims.
- Link each factual claim and visible figure or value to the source file version and a locator such as printed page, panel, table row or dataset column. Transcribe units, significant digits, denominators, error definitions and conditions from the actual source. Note ambiguity and missing comparisons. Handle safety-sensitive material at a descriptive, non-operational level.
- For critical literal values and caveats in supported text or table sources, define a [source binding](references/delivery.md#binding-a-source-passage-to-an-editable-object). Reuse the same verified excerpt in the shape or actual speaker notes and in the acceptance check. For scoped edits, include the changed conditions and affected notes in the binding and review plan. Record any paraphrase, calculation, PDF or figure locator that requires separate source review.
- Reuse actual visual evidence with a legible caption and citation. For an explicitly required native table or chart, use editable Office objects with verified source values. Keep the source figure and state the evidence available when a figure lacks recoverable numeric data. A figure insertion requires an actual asset and a separate editable slide object.

## Apply the work order to the native presentation

- For generation, start from the actual template. Inspect its slide masters, layouts, effective fonts and placeholder IDs. Fill existing slots and preserve the required theme, branded elements and page geometry. [Academic PowerPoint workbench](references/presentation.md) explains how `deck.py inspect` and `build` fill native text, place supplied PNG evidence, and attach notes and source mappings.
- For editing, use the supplied starting deck as the baseline. Name each intended slide and shape edit, scientific reason, and note or layout changes before editing. Use another native editor when the task requires embedded chart/table operations or changes within a mixed-style run. Preserve the stable ID, actual numeric values and linked resources of retained content. For adaptation to a new template, document the old-to-new slide mapping and the authorized style, layout or order changes. Save a fresh version with the original available for rollback.
- [Scoped revision and export verification](references/revision.md) explains how to use `review.py` to compare real editable objects, linked images and embedded chart data, notes, order, shared template files and paired PDF render pixels. When content moves between authorized slots, record the change, its reason and source. Treat any unexpected differences as items to resolve or report.

## Deliver and verify the actual output

- Reopen the editable PPTX, inspect the slide count and notes, and export a real PDF and PNG previews at the requested size. Use the same renderer and settings for both versions of an edit. Review visible labels, font substitution or overflow, figure crops and template footer; the package comparison checks edit scope and visual differences, and visual review checks layout and legibility.
- Before reporting a complete full-slide PDF and PNG delivery, use [delivery acceptance](references/delivery.md) to check that critical editable text survives on the intended PDF page and that each PNG is a raster of that PDF page. Tie the final deck, content map, witness plan, exports and source files to their digests. For frozen binding IDs, recheck the actual source passage and target and verify visible text in the PDF. Re-export when an expected change is absent from a delivered page.
- Write `result.json` with `case_id` and every actual contract field and type. The public contract uses `status`, `editable_source`, `export_artifact`, `content_map`, `compliance_checks`, and `exceptions`. Resolve paths to existing output files. Include page plans, claim/source/time/change records, an exact artifact inventory, actual render status and renderer version. Record missing materials, unresolved scientific interpretations and software/export failures distinctly, and return the available artifact with its actual coverage when results are partial.
