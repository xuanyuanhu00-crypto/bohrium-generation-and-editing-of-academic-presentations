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
