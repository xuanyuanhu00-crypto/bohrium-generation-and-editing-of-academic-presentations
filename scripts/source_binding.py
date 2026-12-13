"""Read literal evidence from an addressed source line or table cell."""

import csv
import hashlib
import io
import re
import unicodedata


def normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).replace('\u00ad', '').split())


def contains_literal(text, literal):
    expected = normalized(literal)
    if not expected:
        return False
    prefix = (r'(?<![A-Za-z0-9+.\-−,])' if expected[0].isdigit()
              else r'(?<![A-Za-z0-9])' if re.match(r'[A-Za-z0-9]', expected) else '')
    suffix = r'(?![\w/⁄·^])' if re.search(r'[A-Za-z0-9]$', expected) else ''
    return re.search(prefix + re.escape(expected) + suffix, normalized(text)) is not None


def addressed_text(source, locator, raw, column):
    text = raw.decode('utf-8-sig')
    lines = re.fullmatch(r'lines?\s+(\d+)(?:\s*[-–]\s*(\d+))?', locator, re.IGNORECASE)
    if lines and source.suffix.lower() in ('.txt', '.md') and column is None:
        first, last = int(lines[1]), int(lines[2] or lines[1])
        values = text.splitlines()
        if not 1 <= first <= last <= len(values):
            raise ValueError('source line range is outside the file')
        return '\n'.join(values[first - 1:last])
    row = re.fullmatch(r'row\s+(\d+)', locator, re.IGNORECASE)
    if row and source.suffix.lower() in ('.csv', '.tsv') and isinstance(column, str) and column:
        reader = csv.reader(io.StringIO(text, newline=''), delimiter='\t' if source.suffix.lower() == '.tsv' else ',',
                            strict=True)
        columns = next(reader, [])
        if columns.count(column) != 1:
            raise ValueError('source table needs exactly one column with the specified header')
        physical = reader.line_num + 1
        for cells in reader:
            if physical == int(row[1]):
                if len(cells) != len(columns):
                    raise ValueError('cited row has different fields from the header')
                return cells[columns.index(column)]
            physical = reader.line_num + 1
        raise ValueError('cited table record does not start at that physical source row')
    raise ValueError('literal binding requires line(s) in UTF-8 text or a row and header column in CSV/TSV')


def source_record(directory, source, literal, column=None):
    file = directory / source['source']
    raw = file.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if source.get('sha256') != digest:
        raise ValueError('source digest differs from its map')
    try:
        passage = addressed_text(file, source['locator'], raw, column)
    except csv.Error as error:
        raise ValueError(f'source table could not be parsed: {error}') from error
    if not contains_literal(passage, literal):
        raise ValueError(f'literal {literal!r} is absent from {source["source"]} {source["locator"]}')
    return {'source': source['source'], 'locator': source['locator'], 'sha256': digest,
            'addressed_text_sha256': hashlib.sha256(passage.encode('utf-8')).hexdigest()}
