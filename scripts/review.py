#!/usr/bin/env python3
"""Compare editable PowerPoint revisions and optionally the real rendered pages."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from lxml import etree as E

from deck import NS, Package, sha, slide_tree, tag, target


STYLE_ROOTS = ('ppt/slideMasters/', 'ppt/slideLayouts/', 'ppt/theme/')
REL_ATTR = '{' + NS['r'] + '}'


def linked_part(owner, relationship):
    kind = relationship.get('Type').rsplit('/', 1)[-1]
    destination = relationship.get('Target')
    if relationship.get('TargetMode') == 'External' or kind in ('slide', 'notesSlide'):
        return kind, destination
    return kind, target(owner, destination)


def dependency_graph(package, root):
    pending = [root]
    parts = {}
    while pending:
        name = pending.pop()
        if name in parts:
            continue
        edges = {}
        for rid, relation in package.relations(name).items():
            kind, location = linked_part(name, relation)
            edges[rid] = [kind, location, relation.get('TargetMode')]
            if kind not in ('slide', 'notesSlide') and relation.get('TargetMode') != 'External':
                pending.append(location)
        parts[name] = {'sha256': sha(package.parts[name]), 'relationships': edges}
    return parts


def content_fingerprint(package, part, node):
    relationships = package.relations(part)
    ids = {value for child in node.iter() for name, value in child.attrib.items() if name.startswith(REL_ATTR)}
    dependencies = {}
    for rid in sorted(ids):
        relation = relationships[rid]
        kind, location = linked_part(part, relation)
        dependencies[rid] = [kind, location]
        if relation.get('TargetMode') != 'External' and kind not in ('slide', 'notesSlide'):
            dependencies[rid].append(dependency_graph(package, location))
    return sha(E.tostring(node, method='c14n')), dependencies


def slide_snapshot(package, row):
    slide_id, _, part = row
    doc = package.read(part)
    tree = slide_tree(doc)
    if tree is None:
        raise ValueError(f'{part} does not have an editable slide tree')
    shapes = {}
    structure = deepcopy(doc)
    shell_tree = slide_tree(structure)
    for shape, shell_shape in zip(tree, shell_tree):
        identity = next((element for element in shape.iter(tag('p:cNvPr'))), None)
        if identity is not None:
            shape_id = identity.get('id')
            if shape_id in shapes:
                raise ValueError(f'{part} has a repeated shape ID {shape_id}')
            shapes[shape_id] = content_fingerprint(package, part, shape)
            shell_tree.remove(shell_shape)
    notes = package.related(part, 'notesSlide')
    return {'id': slide_id, 'layout': package.related(part, 'slideLayout'), 'shapes': shapes,
            'order': list(shapes), 'chrome': content_fingerprint(package, part, structure),
            'notes': dependency_graph(package, notes) if notes else None}


def rendered_pages(pdf, directory, dpi=96):
    subprocess.run(['pdftoppm', '-png', '-r', str(dpi), str(pdf), str(directory / 'slide')], check=True)
    return sorted(directory.glob('slide-*.png'), key=lambda path: int(path.stem.rsplit('-', 1)[1]))


def compare_pixels(before, after, old_count, new_count, positions, scratch):
    from PIL import Image, ImageChops

    with TemporaryDirectory(dir=scratch) as name:
        first, second = Path(name) / 'old', Path(name) / 'new'
        first.mkdir()
        second.mkdir()
        old, new = rendered_pages(before, first), rendered_pages(after, second)
        if len(old) != old_count or len(new) != new_count:
            raise ValueError('baseline or revised PDF page count differs from its editable source')
        compare = []
        for a, b in positions:
            with Image.open(old[a - 1]) as left, Image.open(new[b - 1]) as right:
                size_match = left.size == right.size
                box = ImageChops.difference(left.convert('RGB'), right.convert('RGB')).getbbox() if size_match else None
                compare.append({'before_size_px': left.size, 'after_size_px': right.size, 'changed_bbox_px': box,
                                'pixels_changed': bool(box) or not size_match})
        return compare


def review(before, after, scope, before_pdf=None, after_pdf=None, scratch=None):
    old, new = Package(before), Package(after)
    base = {row[0]: (pos, slide_snapshot(old, row)) for pos, row in enumerate(old.slides, 1)}
    revised = {row[0]: (pos, slide_snapshot(new, row)) for pos, row in enumerate(new.slides, 1)}
    mapping = scope.get('slide_id_map', {})
    if (not set(mapping) <= base.keys() or not set(mapping.values()) <= revised.keys()
            or len({mapping.get(old_id, old_id) for old_id in base}) != len(base)):
        raise ValueError('slide_id_map must match the actual baseline and revised slides one-to-one')
    rules = scope['allowed']
    if not set(rules) <= base.keys() or any(not rule.get('reason', '').strip() for rule in rules.values()):
        raise ValueError('scope must state the reason and actual baseline slide ID for each edit')
    styles = sorted(name for name in old.parts.keys() | new.parts.keys()
                    if name.startswith(STYLE_ROOTS) and old.parts.get(name) != new.parts.get(name))
    size_changed = (old.width, old.height) != (new.width, new.height)
    removed = [old_id for old_id in base if mapping.get(old_id, old_id) not in revised]
    mapped = {mapping.get(old_id, old_id) for old_id in base}
    added = [new_id for new_id in revised if new_id not in mapped]
    structural_changes = {'shared_style_parts': styles, 'size_changed': size_changed, 'removed': removed, 'added': added,
                          'order_changed': [mapping.get(key, key) for key in base if key not in removed] !=
                                           [key for key in revised if key in mapped]}
    violations = [key for key, value in structural_changes.items() if value and key not in scope.get('allow_structure', [])]
    comparison = []
    for old_id, (old_position, old_slide) in base.items():
        if old_id in removed:
            continue
        new_position, new_slide = revised[mapping.get(old_id, old_id)]
        old_shapes, new_shapes = old_slide['shapes'], new_slide['shapes']
        shape_ids = sorted(key for key in old_shapes.keys() | new_shapes.keys() if old_shapes.get(key) != new_shapes.get(key))
        retained = old_shapes.keys() & new_shapes.keys()
        object_order = [key for key in old_slide['order'] if key in retained] != [key for key in new_slide['order'] if key in retained]
        chrome = old_slide['chrome'] != new_slide['chrome'] or old_slide['layout'] != new_slide['layout'] or object_order
        notes = old_slide['notes'] != new_slide['notes']
        rule = rules.get(old_id, {})
        unexpected = (not rule and (shape_ids or chrome or notes) or
                      'shape_ids' in rule and not set(shape_ids) <= set(rule['shape_ids']) or
                      chrome and not rule.get('allow_chrome') or notes and not rule.get('allow_notes'))
        if unexpected:
            violations.append(f'slide {old_id} package changed outside its scope')
        comparison.append({'baseline_slide_id': old_id, 'before': old_position, 'after': new_position,
                           'changed_shape_ids': shape_ids, 'chrome_changed': chrome, 'notes_changed': notes,
                           'requested_reason': rule.get('reason')})
    if before_pdf and after_pdf:
        screen = compare_pixels(before_pdf, after_pdf, len(old.slides), len(new.slides),
                                [(row['before'], row['after']) for row in comparison], scratch)
        for row, result in zip(comparison, screen):
            row['render'] = result
            if result['pixels_changed'] and not row['requested_reason']:
                violations.append(f"slide {row['baseline_slide_id']} rendered differently outside its scope")
    return {'baseline_sha256': sha(before.read_bytes()), 'revised_sha256': sha(after.read_bytes()),
            'baseline_pdf_sha256': sha(before_pdf.read_bytes()) if before_pdf else None,
            'revised_pdf_sha256': sha(after_pdf.read_bytes()) if after_pdf else None,
            'structural_changes': structural_changes, 'slides': comparison, 'violations': violations,
            'scope_passed': not violations, 'paired_render_checked': before_pdf is not None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'revised', 'scope'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--baseline-pdf', type=Path)
    parser.add_argument('--revised-pdf', type=Path)
    args = parser.parse_args()
    if bool(args.baseline_pdf) != bool(args.revised_pdf):
        parser.error('provide both render PDFs or neither')
    inputs = (args.baseline, args.revised, args.scope, args.baseline_pdf, args.revised_pdf)
    if args.out.resolve() in {path.resolve() for path in inputs if path is not None}:
        parser.error('review must use a separate output file')
    try:
        scope = json.loads(args.scope.read_text(encoding='utf-8-sig'))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        result = review(args.baseline, args.revised, scope, args.baseline_pdf, args.revised_pdf, args.out.parent)
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    except (OSError, BadZipFile, E.XMLSyntaxError, ValueError, KeyError, TypeError, ImportError,
            subprocess.CalledProcessError) as error:
        parser.exit(2, f'review: {error}\n')
    print(json.dumps({'scope_passed': result['scope_passed'], 'violations': result['violations']}))
    return 0 if result['scope_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
