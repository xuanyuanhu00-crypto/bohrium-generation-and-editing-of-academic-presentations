# Scoped revision and export verification

Keep the input PPTX or the previous delivered version as a rollback file. For a targeted edit, the slide number locates a slide for the reader and the numeric OOXML slide ID identifies it even after an authorized reordering. Use `deck.py inspect` to find real slide IDs, layout parts, editable shape IDs and placeholder indices. Compare the native objects before reviewing the rendering.

1. Save a short scope file from the requested changes before editing. Keep note changes explicit. For a wholly authorized slide rewrite, omit `shape_ids`. For a targeted slot change, list the actual shape IDs as strings. A group is verified as its top-level editable object. When adapting to a different template with changed IDs, map the actual baseline slide IDs to revised slide IDs and list any authorized structural changes. The available structure keys are `shared_style_parts`, `size_changed`, `removed`, `added`, and `order_changed`. Use `allow_chrome` for a permitted layout, background or existing-object order change.
2. Edit in a fresh copy and retain the previous version. For unchanged notes in plans using `deck.py`, set `keep_notes` on the retained slide. Supply the reviewed existing speaker text and evidence in the plan. Leave text and `figures` operations empty to preserve the source slide bytes. For a wording correction in a single text run, use the optional edit described below. Use a native editor for a change across runs, or a precise existing-picture, chart or table edit. For a chart change, verify both the editable data and any chart labels or values cached in the presentation.
3. Export both from the same available office renderer. For example, `soffice -env:UserInstallation=file:///app/work/office-profile --headless --convert-to pdf --outdir /app/work/exports /app/work/baseline.pptx /app/output/presentation.pptx` produces both files in the named directory. Confirm the actual baseline and revised PDF filenames, copy the final PDF to the required output path and render all pages, for example with `pdftoppm -png -r 120 presentation.pdf slide`. Record the tool and version. Open the renders and inspect crop, font, overflow, charts, notes and footer using the actual template. Only report renderer checks that ran.
4. Run the scope review with the two editable files and, when available, the two real PDF exports. Keep the scope, report, hashes, evidence map and previous version needed for rollback. If a tool re-serializes package content, review the reported differences and retain the evidence for each accepted change. A scope comparison permits approved changes and cannot certify that those changes satisfy the wording or scientific requirements. Verify those separately against the work order and source.

## Minimal synthetic edit

Suppose a two-slide instrument comparison has slide ID `258` on page 2. Source line 2 gives `2.10 mV` and `2.70 mV` at 12 h. The work order asks to shorten the existing result title in native shape `2` to `12-hour endpoint response`. Keep figures, numbers, notes and all other objects. A scope file for this example is:

```json
{"allowed":{"258":{"shape_ids":["2"],"reason":"Shorten the title while retaining the 12-hour condition and all data."}}}
```

Build a revision plan using the original working PPTX as the template, specify both source slide positions and change only that placeholder or shape. Keep the prior wording and source locator in the edit record. Export each version and run:

```sh
python3 /skills/weekly-skill/scripts/review.py baseline.pptx presentation.pptx scope.json \
  --baseline-pdf baseline.pdf --revised-pdf presentation.pdf --out change-review.json
```

An example successful report has `scope_passed: true`, slide `258` with `changed_shape_ids: ["2"]` and a visible change bounding box, and the other page with an empty list and no changed pixels. The paired preview check needs Poppler `pdftoppm` and Pillow. Package-only review can run without them and reports `paired_render_checked: false`. Both scripts require Python 3.9+ and `lxml` 4.9+. Code 1 indicates a completed review with scope violations and code 2 indicates that review could not run. Input files remain available for rollback.
### Small wording corrections inside one text run

For a retained slide, use a text operation such as `{"shape_id":2,"replace_text":{"old":"at 12 hours","new":"after 12 hours"},"evidence":["result"]}` when the old wording occurs exactly once in the object and is in one PowerPoint text run. The edit preserves other runs, inline styling, and the shape ID. Keep the existing `paragraphs` operation for a requested full rewrite. If the wording crosses inline styles or occurs more than once, inspect the native object and edit the intended range in a native editor. Compare the new wording with the approved evidence before delivering the result.

## Final file verification

For a retained slide spanning complete styled runs, set `replace_text` to `{"old":"Peak at 12 h","new":"Peak at 14 h","segments":[["Peak ","Peak "],["at 12 h","at 14 h"]]}`. Inspect the actual `a:r` boundaries first. Match each full run exactly and preserve its style. Ambiguous occurrences, partial boundary guesses and field crossings need native editing. Use the work order as evidence for any changed value.

Run `python scripts/slide_proof.py presentation.pptx presentation.pdf build.json --base /app/work --out /app/work/export-review.json`. Use the actual file paths. Set `--base` to the original plan directory for relative evidence paths. For an existing PDF, use the exact export of this revision. Add `--render` only for a new PDF path with LibreOffice available. Requires Python 3.9+, lxml and either pypdf or Poppler pdftotext. Only the pypdf route measures page dimensions.

Example output for a checked two-page synthetic deck is `{"status":"checked","pages":2,"issues":0}`. Review the per-page source hashes, native notes, picture bindings and extracted text. Exit 2 indicates a review item or missing input. Text extraction can reorder columns or miss glyphs. Compare actual previews with the native pages and record any unresolved issues. If needed use `pdftoppm -png -r 120 presentation.pdf /app/work/slide`. Keep evidence in the ledger. Map the checked artifacts and uncertainties to the case's exact result fields.
