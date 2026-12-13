---
name: academic-presentation-generation-and-editing
description: Build, edit, or adapt editable academic PowerPoint decks from supplied research materials, templates and starting decks. Use for evidence-linked claims, speaker notes, real export previews and verifiable local revisions of a presentation.
---

# Generation and Editing of Academic Presentations

Read `/input/case.json`, `task.md`, `material.json`, `artifacts/slide-workorder.json` and the actual associated files. Record the requested generation, edit or adaptation mode, audience, language, time, exact page count and output filenames. Open the actual source and inventory the supplied PPTX. Preserve the original input files. Work in `/app/work` and save usable outputs under `/app/output` as soon as they exist.

## Establish slide claims and evidence

- Build a page plan around the research question, method, strongest evidence and limitations. Give each slide a role, one central claim, a speaking time and a note that explains how to read the evidence. Keep total speaking time and actual slide count within the work order. In an edit, retain unrelated slide roles and claims.
- Link each factual claim and visible figure or value to the source file version and a locator such as printed page, panel, table row or dataset column. Transcribe units, significant digits, denominators, error definitions and conditions from the actual source. Note ambiguity and missing comparisons. Handle safety-sensitive material at a descriptive, non-operational level.
- Reuse actual visual evidence with a legible caption and citation. For an explicitly required native table or chart, use editable Office objects with verified source values. Keep the source figure and state the evidence available when a figure lacks recoverable numeric data. A figure insertion requires an actual asset and a separate editable slide object.

## Apply the work order to the native presentation

- For generation, start from the actual template. Inspect its slide masters, layouts, effective fonts and placeholder IDs. Fill existing slots and preserve the required theme, branded elements and page geometry. [Academic PowerPoint workbench](references/presentation.md) explains how `deck.py inspect` and `build` fill native text, place supplied PNG evidence, and attach notes and source mappings.
- For editing, use the supplied starting deck as the baseline. Name each intended slide and shape edit, scientific reason, and note or layout changes before editing. Use another native editor when the task requires embedded chart/table operations or changes within a mixed-style run. Preserve the stable ID, actual numeric values and linked resources of retained content. For adaptation to a new template, document the old-to-new slide mapping and the authorized style, layout or order changes. Save a fresh version with the original available for rollback.
- [Scoped revision and export verification](references/revision.md) explains how to use `review.py` to compare real editable objects, linked images and embedded chart data, notes, order, shared template files and paired PDF render pixels. When content moves between authorized slots, record the change, its reason and source. Treat any unexpected differences as items to resolve or report.

## Deliver and verify the actual output

- Reopen the editable PPTX, inspect the slide count and notes, and export a real PDF and PNG previews at the requested size. Use the same renderer and settings for both versions of an edit. Review visible labels, font substitution or overflow, figure crops and template footer; the package comparison checks edit scope and visual differences, and visual review checks layout and legibility.
- Write `result.json` with `case_id` and every actual contract field and type. The public contract uses `status`, `editable_source`, `export_artifact`, `content_map`, `compliance_checks`, and `exceptions`. Resolve paths to existing output files. Include page plans, claim/source/time/change records, an exact artifact inventory, actual render status and renderer version. Record missing materials, unresolved scientific interpretations and software/export failures distinctly, and return the available artifact with its actual coverage when results are partial.

For a retained slide's short text correction inside a single styled run, use a text operation with `shape_id`, `replace_text` and `evidence`. For example, `{"shape_id":12,"replace_text":{"old":"old wording","new":"reviewed wording"},"evidence":["s1"]}`. This keeps all other runs, links, list formatting, and the containing editable object. Compare the old and new scientific content against the actual source and run the scoped diff. Use explicit paragraph replacement for deliberate full-slot rewrites.

## Render and finish

For a deck at `/app/output/presentation.pptx`, run the bundled renderer:

```bash
python scripts/delivery.py render /app/output/presentation.pptx /app/output
```

The command uses LibreOffice, pypdf and pdftoppm. Pass `--count` for the exact requested count. If a version of the deck has been exported by the provided native renderer, pass that same version's PDF via `--native-pdf` and its actual version via `--renderer-version`. The export record identifies supplied versus regenerated files. An optional `--witnesses` JSON such as `{"2":["2.10 mV"]}` verifies exact critical visible text on those PDF pages. Inspect every real preview for figure legibility, logical reading order, clipping and alignment.

Write the original root fields and types from the actual case into `result.json`. Check field presence and deliverable files with `python scripts/delivery.py check-result /input/case.json /app/output/result.json --artifact presentation.pptx --artifact presentation.pdf`. Add the requested artifact paths as needed. When a required export cannot be completed, keep the editable draft and record the actual partial status and reason.
