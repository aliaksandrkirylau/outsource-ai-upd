#!/usr/bin/env python3
"""Extract readable Markdown from .docx, .pptx and .xlsx files (stdlib only).

Usage: sh .claude/scripts/py.sh <this file> <file>   (prints Markdown to stdout)

docx: headings, paragraphs, bullet items, tables, and review comments with their anchors.
pptx: text per slide, plus speaker notes.
xlsx: every sheet as cell-addressed rows; formulas shown after the value as [=...].
"""
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def _text(el, tag):
    return ''.join(x.text or '' for x in el.iter(tag))


def docx(path):
    z = zipfile.ZipFile(path)
    raw = z.read('word/document.xml').decode('utf-8')
    body = ET.fromstring(raw).find(W + 'body')
    out = []
    for el in body:
        if el.tag == W + 'p':
            t = _text(el, W + 't').strip()
            if not t:
                continue
            style = el.find(f'{W}pPr/{W}pStyle')
            s = style.get(W + 'val') if style is not None else ''
            if s.lower().startswith('heading') and s[-1:].isdigit():
                out.append('\n' + '#' * (int(s[-1]) + 1) + ' ' + t)
            elif el.find(f'{W}pPr/{W}numPr') is not None:
                out.append('- ' + t)
            else:
                out.append(t)
        elif el.tag == W + 'tbl':
            out.append('')
            for i, row in enumerate(el.iter(W + 'tr')):
                cells = []
                for c in row.iter(W + 'tc'):
                    parts = [_text(p, W + 't').strip() for p in c.iter(W + 'p')]
                    cells.append(' / '.join(p for p in parts if p).replace('|', '\\|'))
                out.append('| ' + ' | '.join(cells) + ' |')
                if i == 0:
                    out.append('|' + '---|' * len(cells))
            out.append('')
    if 'word/comments.xml' in z.namelist():
        comments = ET.fromstring(z.read('word/comments.xml'))
        items = list(comments.iter(W + 'comment'))
        if items:
            out.append('\n## Review comments')
            for c in items:
                cid = c.get(W + 'id')
                m = re.search(r'<w:commentRangeStart w:id="%s"/>(.*?)<w:commentRangeEnd w:id="%s"/>' % (cid, cid), raw, re.S)
                anchor = re.sub(r'<[^>]+>', '', m.group(1)).strip()[:200] if m else ''
                text = ' '.join(_text(p, W + 't') for p in c.iter(W + 'p')).strip()
                out.append(f'- [{c.get(W + "author")}, {(c.get(W + "date") or "")[:10]}] on "{anchor}": {text}')
    print('\n'.join(out).strip())


def pptx(path):
    z = zipfile.ZipFile(path)
    names = [n for n in z.namelist() if re.match(r'ppt/slides/slide\d+\.xml$', n)]
    for n in sorted(names, key=lambda n: int(re.findall(r'\d+', n)[0])):
        num = re.findall(r'\d+', n)[0]
        print(f'\n## Slide {num}')
        for p in ET.fromstring(z.read(n)).iter(A + 'p'):
            t = _text(p, A + 't').strip()
            if t:
                print(t)
        notes = n.replace('slides/slide', 'notesSlides/notesSlide')
        if notes in z.namelist():
            nt = ' '.join(_text(p, A + 't') for p in ET.fromstring(z.read(notes)).iter(A + 'p')).strip()
            if nt and nt not in ('‹#›', num):
                print(f'Notes: {nt}')


def xlsx(path):
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(S + 'si'):
            shared.append(_text(si, S + 't'))
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    for sheet in ET.fromstring(z.read('xl/workbook.xml')).iter(S + 'sheet'):
        target = rels[sheet.get(R + 'id')].lstrip('/')
        if not target.startswith('xl/'):
            target = 'xl/' + target
        print(f'\n## Sheet: {sheet.get("name")}')
        for row in ET.fromstring(z.read(target)).iter(S + 'row'):
            vals = []
            for c in row.iter(S + 'c'):
                v, f, inline = c.find(S + 'v'), c.find(S + 'f'), c.find(S + 'is')
                if c.get('t') == 's' and v is not None:
                    val = shared[int(v.text)]
                elif c.get('t') == 'inlineStr' and inline is not None:
                    val = _text(inline, S + 't')
                else:
                    val = v.text if v is not None else ''
                if f is not None and f.text:
                    val = f'{val} [={f.text}]'
                if val != '':
                    vals.append(f'{c.get("r")}: {val}')
            if vals:
                print('- ' + ' | '.join(vals))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace', newline='\n')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    if len(sys.argv) != 2:
        sys.exit('usage: extract.py <file.docx|file.pptx|file.xlsx>')
    ext = sys.argv[1].rsplit('.', 1)[-1].lower()
    handlers = {'docx': docx, 'pptx': pptx, 'xlsx': xlsx}
    if ext not in handlers:
        sys.exit(f'unsupported format: .{ext} (PDF and images: read them with the Read tool)')
    handlers[ext](sys.argv[1])
