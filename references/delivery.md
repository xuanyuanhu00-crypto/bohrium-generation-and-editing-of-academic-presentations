# Delivery acceptance for full-slide exports

An edit is complete when the requested text is present in the editable object and the revised text survives in the corresponding exported page. Check the exact final files after completing the usual editable-package and slide review.

Write a small witness plan from the requested edit and source evidence before looking at the final PDF. Use ascending presentation order. Include a distinguishing, visible text witness on every page and include the exact critical title, observed values and scientific terms on edited pages. Use actual native slide and shape IDs from `deck.py inspect`. A text witness refers to a live PowerPoint text object, including ordinary text inside a group. Use the existing `deck.py` content map, which records `pptx_sha256` and ordered `slides` with `position`, `slide_id`, `slide_part` and page `evidence`. Any entries for revised shapes also bind their own evidence IDs. `source_evidence` resolves each ID to a file, locator and SHA-256. If a different native editor authored the deck, assemble that same map from the final package and the reviewed source files.

For example, a two-page synthesis starts with a frozen plan like this. The two scientific values are independently recorded in the synthetic source, `e2`.

```json
{
  "pages": [
    {"slide_id":"256","witnesses":[{"shape_id":"3","text":"Paired instrument measurements","evidence":["e1"]}]},
    {"slide_id":"258","witnesses":[
      {"shape_id":"2","text":"12-hour endpoint response","evidence":["e2"]},
      {"shape_id":"3","text":"2.70 mV","evidence":["e2"]}
    ]}
  ]
}
```

Use Python 3.9+, lxml 4.9+, pypdf 4+, Pillow 9+ and Poppler `pdftoppm`. Export a real full-slide PDF with the available office renderer. Render the previews with the same `pdftoppm` settings used to validate them, at the work order's requested DPI. Pass the exported PNG names explicitly, in page order.

```sh
pdftoppm -png -r 96 /app/output/presentation.pdf /app/output/preview
python3 /skills/weekly-skill/scripts/attest.py \
  /app/output/presentation.pptx /app/output/presentation.pdf /app/output/slide-evidence.json /app/work/witnesses.json \
  --dpi 96 --png /app/output/preview-1.png --png /app/output/preview-2.png --out /app/output/export-acceptance.json
```

Exit 0 verifies the recorded checks and stores hashes of the final files. Exit 1 lists checks that failed. Exit 2 indicates that the checker could not complete. An old PDF can still agree with PNGs freshly rasterized from it. The editable-text and PDF-page witnesses catch that mistake in the example. If full-slide dimensions or text extraction produce a mismatch, inspect and fix the actual export. Use a real visual review for intentional handout layouts, text converted to paths, and figures or other visual elements outside the witness set. Record the scope of manual or partial checks when automatic acceptance is unavailable. A source hash identifies the cited file revision. Numeric line locators for UTF-8 text and Markdown also receive a range check. Scientific meaning and other locators still require source review. Changes that preserve every tested text witness, such as an image-only revision, require the paired render and scope checks in [revision verification](revision.md).

## Binding a source passage to an editable object

On a slide in the build plan, add a `source_bindings` entry for each critical literal. Use the existing source ID and cite a line or line range in UTF-8 text or Markdown. For UTF-8 CSV and TSV, cite the one-based physical start `row N` including the header and give the exact `column`. Include the unit or qualifier as part of the literal where it matters to interpretation.

```json
"source_bindings": [
  {"id":"reading","source_id":"e2","literal":"2.70 mV","target":{"shape_id":3}},
  {"id":"caveat","source_id":"e2","literal":"The sample is illustrative only.","target":{"notes":true}}
]
```

Use `{{reading}}` in the approved slot's text and `{{caveat}}` in the speaker notes. For a new slide, select a target by its template `placeholder` integer and retain the resolved native shape ID in the map. For an existing slide, select its stable `shape_id`. Keep `keep_notes` when the actual original notes already contain the identified evidence. If the scientific condition changes, authorize that notes edit in the scope and set `keep_notes` to false. Include the appropriate evidence on both the slide and any revised shape.

Add the entries above to `required_bindings` on the matching page of the separately frozen witness plan. Use the resolved native shape ID in this witness plan. The build checks the actual stated passage and editable target before creating the deck. The final acceptance reopens that deck, checks the binding against the frozen expectation, then repeats source and native-target checks. Visible literals also need to appear in the actual PDF page. The speaker-note literal is checked in the native notes body. Keep valid legacy witness plans for other work orders and label checks outside the recorded bindings accordingly.

The checker verifies literal fidelity and location. Calculations, paraphrases, figure interpretation and claims supported across files require their own evidence method. In those cases, preserve the original sources, explicit logic or manual reviewer decision and record the coverage in the case result.
