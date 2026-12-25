#!/usr/bin/env python3
"""Extract local PPTX text in presentation order: slide text, table rows, picture descriptions, speaker notes.

A slide with no text at all gets a [LOOK: ...] line, which validate_kit.py refuses until
someone has viewed the slide. Text inside pictures and charts is never extracted.
"""
import argparse
import posixpath
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math',
      'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006'}
A, P, M = ('{' + NS[k] + '}' for k in 'apm')
# Slide furniture that would print as content: page numbers, dates, footers.
FURNITURE = {'sldNum', 'dt', 'ftr', 'hdr'}
AUTO_ALT = 'Description automatically generated'


def paragraph(node: ET.Element) -> str:
    parts, formula = [], False
    for item in node.iter():
        if item.tag in (A + 't', M + 't'):
            parts.append(item.text or '')
            formula = formula or item.tag == M + 't'
        elif item.tag == A + 'br':
            parts.append(' ')
    text = ''.join(parts).strip()
    # An equation loses its fractions and exponents as plain text, so say where to look.
    return f'{text} [formula: check it on the slide]' if formula else text


def shape_lines(node: ET.Element) -> list:
    """One shape's lines, in the order the slide stores its shapes."""
    kind = node.find('.//p:nvPr/p:ph', NS) if node.tag == P + 'sp' else None
    if kind is not None and kind.get('type') in FURNITURE:
        return []
    if node.tag == '{' + NS['mc'] + '}AlternateContent':  # the same content twice, new and old format
        for version in [*node.findall('mc:Choice', NS), *node.findall('mc:Fallback', NS)]:
            lines = [line for child in version for line in shape_lines(child)]
            if lines:
                return lines
        return []
    if node.tag == A + 'tbl':
        return [' | '.join(' '.join(filter(None, map(paragraph, cell.iter(A + 'p')))) for cell in row.findall('a:tc', NS))
                for row in node.findall('a:tr', NS)]
    if node.tag == A + 'p':
        return [paragraph(node)]
    lines = []
    if node.tag in (P + 'pic', P + 'graphicFrame'):
        about = node.find('.//p:cNvPr', NS)
        alt = (about.get('descr') or '').replace(AUTO_ALT, '').strip() if about is not None else ''
        if alt:
            lines.append(f'[picture: {" ".join(alt.split())}]')
    return lines + [line for child in node for line in shape_lines(child)]


def relations(archive: zipfile.ZipFile, member: str) -> dict:
    """Relationship ID -> (kind, archive path) for one part of the package."""
    path = posixpath.join(posixpath.dirname(member), '_rels', posixpath.basename(member) + '.rels')
    if path not in archive.namelist():
        return {}
    found = {}
    for rel in ET.fromstring(archive.read(path)):
        if rel.get('TargetMode') != 'External':
            target = rel.attrib['Target']
            full = target.lstrip('/') if target.startswith('/') else posixpath.normpath(
                posixpath.join(posixpath.dirname(member), target))
            found[rel.attrib['Id']] = (rel.get('Type', '').rsplit('/', 1)[-1], full)
    return found


def lines_of(xml: bytes) -> list:
    return [line for line in shape_lines(ET.fromstring(xml)) if line.strip(' |')]


def extract(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        main = 'ppt/presentation.xml'
        targets = relations(archive, main)
        slides = ET.fromstring(archive.read(main)).findall('p:sldIdLst/p:sldId', NS)
        if not slides:
            raise ValueError('Presentation contains no slides')
        output = [f'### FILE: {path.name} | slides: {len(slides)}',
                  'TEXT ONLY: inspect images and charts separately.']
        found = False
        for number, slide in enumerate(slides, 1):
            member = targets[slide.attrib['{' + NS['r'] + '}id']][1]
            lines = lines_of(archive.read(member))
            notes = [line for kind, part in relations(archive, member).values() if kind == 'notesSlide'
                     for line in lines_of(archive.read(part))]
            output += [f'--- slide {number} ---', *lines]
            if not any(not line.startswith('[picture: ') for line in lines):
                output.append(f'[LOOK: slide {number} has no text; view it, then replace this line '
                              'with what it shows or "decorative"]')
            found = found or bool(lines or notes)
            if notes:
                output += ['[speaker notes]', *notes]
        if not found:
            raise ValueError('no slide has extractable text; export the deck to PDF and use ocr_pdf.swift')
        return '\n'.join(output) + '\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pptx', type=Path)
    args = parser.parse_args()
    try:
        result = extract(args.pptx)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError) as error:
        parser.exit(1, f'Extraction failed: {error}\n')
    unread = result.count('\n[LOOK: ')
    if unread:
        print(f'LOOK at {unread} slide(s) with no text; each is marked [LOOK: ...]', file=sys.stderr)
    print(result, end='')


if __name__ == '__main__':
    main()
