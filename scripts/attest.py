#!/usr/bin/env python3
"""Check that live slide witnesses survive into the corresponding delivery PDF and PNG pages."""

import argparse
import json
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path
from zipfile import BadZipFile

from lxml.etree import XMLSyntaxError
from PIL import Image, ImageChops
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from deck import EMU, NS, Package, checked_bindings, sha, slide_tree
from review import rendered_pages
from source_binding import contains_literal


def content(text):
    return ' '.join(unicodedata.normalize('NFC', text).replace('\u00ad', '').split())


def has_phrase(text, expected):
    prefix = r'(?<![A-Za-z0-9])' if re.match(r'[A-Za-z0-9]', expected) else ''
    suffix = r'(?![A-Za-z0-9])' if re.search(r'[A-Za-z0-9]$', expected) else ''
    return re.search(prefix + re.escape(expected) + suffix, text) is not None


def shape_text(slide, shape_id):
    matched = []
    for shape in slide_tree(slide).iterfind('.//p:sp', NS):
        identity = shape.find('p:nvSpPr/p:cNvPr', NS)
        if identity is not None and identity.get('id') == shape_id:
            matched.append(shape)
    if len(matched) != 1:
        return ''
    paragraphs = matched[0].findall('p:txBody/a:p', NS)
    return content(
        ' '.join(''.join(t.text or '' for t in p.iterfind('.//a:t', NS)) for p in paragraphs)
    )


def fingerprint(path):
    return {'path': str(path), 'sha256': sha(path.read_bytes())}


def read_object(path):
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError(f'{path.name} needs a JSON object')
    return data


def checked_sources(evidence, evidence_dir, keys, issues):
    observed = {}
    for key in sorted(keys):
        spec = evidence.get(key)
        if spec is None or not spec.get('locator') or not spec.get('source') or not spec.get('sha256'):
            issues.append(f'evidence {key}: requires source path, locator and source digest')
            continue
        source = evidence_dir / spec['source']
        if not source.is_file():
            issues.append(f'evidence {key}: source file unavailable')
            continue
        item = {**fingerprint(source), 'locator': spec['locator']}
        observed[key] = item
        if item['sha256'] != spec['sha256']:
            issues.append(f'evidence {key}: source file digest differs from content map')
        lines = re.fullmatch(r'lines?\s+(\d+)(?:\s*[-–]\s*(\d+))?', str(spec['locator']), re.IGNORECASE)
        if lines and source.suffix.lower() in {'.txt', '.md'}:
            length = len(source.read_text(encoding='utf-8-sig').splitlines())
            first, last = int(lines[1]), int(lines[2] or lines[1])
            item['line_range_exists'] = 1 <= first <= last <= length
            if not item['line_range_exists']:
                issues.append(f'evidence {key}: line locator lies outside the cited source')
    return observed


def same_png(actual, expected):
    with Image.open(actual) as given, Image.open(expected) as reference:
        if given.format != 'PNG' or given.size != reference.size:
            return False
        return all(channel.getbbox() is None for channel in ImageChops.difference(
            given.convert('RGBA'), reference.convert('RGBA')).split())


def verify(pptx, pdf, map_path, witness_path, pngs, dpi, scratch):
    input_paths = {'pptx': pptx, 'pdf': pdf, 'content_map': map_path, 'witness_plan': witness_path}
    input_paths.update({f'png_{page}': path for page, path in enumerate(pngs, 1)})
    artifacts = {name: fingerprint(path) for name, path in input_paths.items()}
    mapping = read_object(map_path)
    plan = read_object(witness_path)['pages']
    package = Package(pptx)
    pages = PdfReader(pdf).pages
    ordered = package.slides
    mapped = mapping['slides']
    expected_dims = [package.width * 72 / EMU, package.height * 72 / EMU]
    issues = []
    records = []
    used_sources = set()
    if mapping.get('pptx_sha256') != artifacts['pptx']['sha256']:
        issues.append('content map: PPTX digest differs from final deck')
    if not ordered or not (len(plan) == len(pages) == len(ordered) == len(mapped) == len(pngs)):
        issues.append('page counts differ across PPTX, PDF, PNGs, witness plan or content map')

    if len(pngs) != len({path.resolve() for path in pngs}):
        issues.append('each PDF page needs its own PNG file')
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        rasters = rendered_pages(pdf, Path(temp), dpi)
        if len(rasters) != len(pages):
            issues.append('PDF rasterizer produced an unexpected page count')
        for number, ((slide_id, _, part), page, raster, png, slide_map, spec) in enumerate(
            zip(ordered, pages, rasters, pngs, mapped, plan), 1
        ):
            results = []
            native = package.read(part)
            pdf_text = content(page.extract_text() or '')
            dimensions = [float(page.mediabox.width), float(page.mediabox.height)]
            if page.rotation % 360 or any(abs(a - b) > 1 for a, b in zip(dimensions, expected_dims)):
                issues.append(f'page {number}: PDF canvas differs from slide canvas')
            if (str(spec['slide_id']) != slide_id or str(slide_map.get('slide_id')) != slide_id
                    or slide_map.get('slide_part') != part or slide_map.get('position') != number):
                issues.append(f'page {number}: native slide, map and witness-plan order disagree')
            page_evidence = set(slide_map.get('evidence', []))
            shape_evidence = {str(item['shape_id']): set(item['evidence']) for item in slide_map.get('revised_shapes', [])}
            if not spec['witnesses']:
                issues.append(f'page {number}: at least one requested editable text witness is required')
            for witness in spec['witnesses']:
                shape_id = str(witness['shape_id'])
                phrase = content(witness['text'])
                refs = set(witness['evidence'])
                used_sources.update(refs)
                native_text = bool(phrase) and has_phrase(shape_text(native, shape_id), phrase)
                rendered_text = bool(phrase) and has_phrase(pdf_text, phrase)
                mapped_evidence = bool(refs) and refs <= page_evidence and refs <= shape_evidence.get(shape_id, page_evidence)
                if not native_text:
                    issues.append(f'page {number} shape {shape_id}: expected text missing from editable object: {phrase}')
                if not rendered_text:
                    issues.append(f'page {number} shape {shape_id}: expected text missing from rendered PDF page: {phrase}')
                if not mapped_evidence:
                    issues.append(f'page {number} shape {shape_id}: witness evidence is missing from the slide map')
                results.append({'shape_id': shape_id, 'text': phrase, 'source_ids': sorted(refs),
                                'editable_text': native_text, 'pdf_text': rendered_text,
                                'mapped_evidence': mapped_evidence})
            pixels_match = same_png(png, raster)
            if not pixels_match:
                issues.append(f'page {number}: PNG pixels differ from the delivered PDF page at {dpi} DPI')
            record = {'position': number, 'slide_id': slide_id, 'canvas_pt': dimensions,
                      'png_matches_pdf': pixels_match, 'witnesses': results}
            bindings = slide_map.get('source_bindings', [])
            requirements = spec.get('required_bindings', [])
            required = {item if isinstance(item, str) else item['id']: item for item in requirements}
            if len(required) != len(requirements):
                issues.append(f'page {number}: required binding IDs must be distinct')
            if bindings or required:
                notes = package.related(part, 'notesSlide')
                if slide_map.get('notes_part') != notes:
                    issues.append(f'page {number}: actual speaker notes relationship differs from the content map')
                verified, failures = checked_bindings(
                    native, package.read(notes) if notes else None, bindings, mapping['source_evidence'],
                    map_path.parent, page_evidence, {int(key): refs for key, refs in shape_evidence.items()})
                issues.extend(f'page {number}: {failure}' for failure in failures)
                found = {binding['id'] for binding in verified}
                missing = required.keys() - found
                if missing:
                    issues.append(f'page {number}: required bindings failed or absent: {sorted(missing)}')
                for binding in verified:
                    expectation = required.get(binding['id'])
                    if isinstance(expectation, dict) and any(binding.get(key) != value for key, value in expectation.items()):
                        issues.append(f'page {number} binding {binding["id"]}: differs from the independently frozen binding')
                    used_sources.add(binding['source_id'])
                    binding['pdf_text'] = None if binding['target'].get('notes') else contains_literal(pdf_text, binding['literal'])
                    if binding['pdf_text'] is False:
                        issues.append(f'page {number} binding {binding["id"]}: literal absent from visible PDF page')
                record['source_bindings'] = verified
            records.append(record)

    sources = checked_sources(mapping['source_evidence'], map_path.parent, used_sources, issues)
    for name, path in input_paths.items():
        if fingerprint(path)['sha256'] != artifacts[name]['sha256']:
            issues.append(f'{name}: changed during verification')
    return {'accepted': not issues, 'deck_canvas_pt': expected_dims, 'dpi': dpi, 'artifacts': artifacts,
            'sources': sources, 'pages': records, 'issues': issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('pptx', 'pdf', 'content_map', 'witness_plan'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--png', type=Path, action='append', required=True, help='One file per page, in delivery order')
    parser.add_argument('--dpi', type=int, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    paths = [args.pptx, args.pdf, args.content_map, args.witness_plan, *args.png]
    if args.dpi <= 0 or args.out.resolve() in {path.resolve() for path in paths}:
        parser.error('use a positive DPI and a separate report path')
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        result = verify(*paths[:4], args.png, args.dpi, args.out.parent)
        if args.out.resolve() in {Path(row['path']).resolve() for row in result['sources'].values()}:
            raise ValueError('report must not overwrite a cited source')
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, BadZipFile,
            PdfReadError, XMLSyntaxError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'export acceptance could not run: {exc}\n')
    print(f"{'PASS' if result['accepted'] else 'FAIL'}: {len(result['pages'])} paired pages; {len(result['issues'])} issues")
    return 0 if result['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
