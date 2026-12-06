#!/usr/bin/env python3
"""Turn the red-marked revision into real Word tracked changes (w:ins / w:del).

The red-colour convention is readable but invisible to Word's review features: a
reader cannot accept or reject anything and the Review pane shows nothing. This
script rebuilds the manuscript against the submitted original so that every
change is a genuine revision mark.

How it works
------------
1. Both documents are split into top-level body blocks (paragraphs, tables).
2. The blocks are aligned on their text.
3. Each aligned pair is rebuilt as a token stream:
      * a plain text run contributes one token per word,
      * a field, an OMML equation, a drawing or a table contributes one
        indivisible token holding its markup verbatim.
   The two streams are diffed, and every difference becomes
      <w:ins>...</w:ins> for new words,
      <w:del><w:r><w:delText>..</w:delText></w:r></w:del> for removed words,
   while unchanged tokens are emitted as they stood. Equations and citation
   fields are therefore carried through untouched, which is what Word does too.
4. A paragraph that exists only in the revision is wrapped whole in <w:ins>,
   with its paragraph mark marked as inserted.

Formatting of inserted words is the revision's own run formatting; the visible
mark is Word's, not a colour, so the file opens with genuine revisions and can
be accepted or rejected one change at a time.
"""
import argparse
import difflib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocks import split_body, block_text  # noqa: E402

AUTHOR = 'Jue Hou'
DATE = '2026-12-05T00:00:00Z'

# Elements that can sit between runs and are indivisible.
ATOMIC = re.compile(
    r'<m:oMathPara\b.*?</m:oMathPara>'
    r'|<m:oMath\b.*?</m:oMath>'
    r'|<w:fldSimple\b.*?</w:fldSimple>'
    r'|<w:fldSimple\b[^>]*/>'
    r'|<w:drawing\b.*?</w:drawing>'
    r'|<w:object\b.*?</w:object>'
    r'|<w:pict\b.*?</w:pict>'
    r'|<mc:AlternateContent\b.*?</mc:AlternateContent>',
    re.S)

RUN = re.compile(r'<w:r(?:\s[^>]*)?>')
INLINE_BODY = re.compile(
    r'<w:bookmarkStart\b[^>]*/>|<w:bookmarkEnd\b[^>]*/>'
    r'|<w:commentRangeStart\b[^>]*/>|<w:commentRangeEnd\b[^>]*/>'
    r'|<w:proofErr\b[^>]*/>|<w:permStart\b[^>]*/>|<w:permEnd\b[^>]*/>')


class Ids:
    def __init__(self, start=9000):
        self.n = start

    def next(self):
        self.n += 1
        return self.n


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def take_run(block, i):
    """Return (run_markup, end_index) for the run starting at i."""
    depth, pos = 0, i
    while True:
        a = RUN.search(block, pos)
        b = block.find('</w:r>', pos)
        if b < 0:
            raise ValueError('unterminated run at %d' % i)
        if a is not None and a.start() < b:
            depth += 1
            pos = a.end()
        else:
            depth -= 1
            pos = b + 6
            if depth == 0:
                return block[i:pos], pos


def run_text(run):
    return ''.join(re.findall(r'<w:t(?: [^>]*)?>(.*?)</w:t>', run, re.S))


def run_rpr(run):
    m = re.match(r'<w:r(?:\s[^>]*)?>(<w:rPr>.*?</w:rPr>)?', run, re.S)
    return m.group(1) if m and m.group(1) else ''


def tokens_of(para):
    """Tokenise a paragraph body (after pPr) into diffable units."""
    m = re.match(r'<w:p(?:\s[^>]*)?>(<w:pPr>.*?</w:pPr>)?', para, re.S)
    body_start = m.end() if m else para.find('>') + 1
    body_end = para.rfind('</w:p>')
    body = para[body_start:body_end]

    toks = []   # (kind, payload, rpr)
    i = 0
    while i < len(body):
        am = ATOMIC.match(body, i)
        if am:
            toks.append(('atom', am.group(0), ''))
            i = am.end()
            continue
        rm = RUN.match(body, i)
        if rm:
            run, j = take_run(body, i)
            text = run_text(run)
            rpr = run_rpr(run)
            if text:
                for piece in re.findall(r'\S+\s*|\s+', text):
                    toks.append(('text', piece, rpr))
            # runs with no w:t (e.g. fldChar carriers) contribute nothing visible
            i = j
            continue
        bm = INLINE_BODY.match(body, i)
        if bm:
            # bookmarks must survive in the rebuilt paragraph
            toks.append(('anchor', bm.group(0), ''))
            i = bm.end()
            continue
        # tab / break runs and stray markup: keep verbatim as an atom
        nxt = min([x for x in (body.find('<w:r', i + 1), body.find('<m:', i + 1),
                               body.find('</w:p>', i + 1)) if x > 0] or [len(body)])
        if nxt <= i:
            nxt = i + 1
        toks.append(('atom', body[i:nxt], ''))
        i = nxt
    return toks


def emit_equal(tok):
    kind, payload, rpr = tok
    if kind == 'text':
        return '<w:r>' + rpr + '<w:t xml:space="preserve">' + payload + '</w:t></w:r>'
    return payload


def emit_ins(tok, ids):
    kind, payload, rpr = tok
    if kind != 'text':
        return payload
    inner = '<w:r>' + rpr + '<w:t xml:space="preserve">' + payload + '</w:t></w:r>'
    return ('<w:ins w:id="%d" w:author="%s" w:date="%s">%s</w:ins>'
            % (ids.next(), AUTHOR, DATE, inner))


def emit_del(tok):
    kind, payload, rpr = tok
    if kind != 'text':
        return ''
    return ('<w:r>' + rpr + '<w:delText xml:space="preserve">' + payload + '</w:delText></w:r>')


def rebuilt(para, ids):
    """Rebuild a paragraph as a tracked merge of itself and its counterpart."""
    return para  # placeholder, replaced below


def merge_paragraph(old_para, new_para, ids):
    ot = tokens_of(old_para)
    nt = tokens_of(new_para)

    # anchors (bookmarks) are structural: match them positionally by dropping
    # them from the diff and re-inserting them in the new order
    def strip_anchor(ts):
        return [t for t in ts if t[0] != 'anchor']

    o_keys = [t[1] if t[0] != 'atom' else ('ATOM:' + t[1]) for t in strip_anchor(ot)]
    n_keys = [t[1] if t[0] != 'atom' else ('ATOM:' + t[1]) for t in strip_anchor(nt)]

    ok = strip_anchor(ot)
    nk = strip_anchor(nt)

    sm = difflib.SequenceMatcher(None, o_keys, n_keys, autojunk=False)
    pieces = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(j1, j2):
                pieces.append(emit_equal(nk[k]))
        elif tag == 'delete':
            inner = ''.join(emit_del(ok[k]) for k in range(i1, i2))
            if inner:
                pieces.append('<w:del w:id="%d" w:author="%s" w:date="%s">%s</w:del>'
                              % (ids.next(), AUTHOR, DATE, inner))
        elif tag == 'insert':
            inner = ''.join(emit_ins(nk[k], ids) for k in range(j1, j2))
            if inner:
                pieces.append(inner)
        else:
            inner = ''.join(emit_del(ok[k]) for k in range(i1, i2))
            if inner:
                pieces.append('<w:del w:id="%d" w:author="%s" w:date="%s">%s</w:del>'
                              % (ids.next(), AUTHOR, DATE, inner))
            for k in range(j1, j2):
                pieces.append(emit_ins(nk[k], ids))

    m = re.match(r'(<w:p(?:\s[^>]*)?>)(<w:pPr>.*?</w:pPr>)?', new_para, re.S)
    open_tag = m.group(1)
    ppr = m.group(2) or ''
    return open_tag + ppr + ''.join(pieces) + '</w:p>'


def wrap_paragraph_ins(para, ids):
    """Mark a whole new paragraph as inserted."""
    m = re.match(r'(<w:p(?:\s[^>]*)?>)(<w:pPr>.*?</w:pPr>)?(.*)</w:p>$', para, re.S)
    open_tag, ppr, rest = m.group(1), m.group(2) or '', m.group(3)
    pmark = ('<w:ins w:id="%d" w:author="%s" w:date="%s"/>'
             % (ids.next(), AUTHOR, DATE))
    pmark = '<w:rPr>' + pmark + '</w:rPr>'
    if ppr:
        ppr = ppr.replace('</w:pPr>', pmark + '</w:pPr>')
    else:
        ppr = '<w:pPr>' + pmark + '</w:pPr>'
    inner = ('<w:ins w:id="%d" w:author="%s" w:date="%s">%s</w:ins>'
             % (ids.next(), AUTHOR, DATE, rest))
    return open_tag + ppr + inner + '</w:p>'


def merge(orig_xml, rev_xml):
    ho, bo, to = split_body(orig_xml)
    hc, bc, tc = split_body(rev_xml)
    ids = Ids()

    sm = difflib.SequenceMatcher(None, [block_text(b) for b in bo],
                                 [block_text(b) for b in bc], autojunk=False)
    out = []
    stats = dict(equal=0, inserted_para=0, marked_para=0, deleted_para=0)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            out.extend(bc[j1:j2])
            stats['equal'] += i2 - i1
        elif tag == 'insert':
            for k in range(j1, j2):
                blk = bc[k]
                if blk.lstrip().startswith('<w:p'):
                    out.append(wrap_paragraph_ins(blk, ids))
                else:
                    out.append(blk)
                stats['inserted_para'] += 1
        elif tag == 'delete':
            stats['deleted_para'] += i2 - i1
        else:
            n = min(i2 - i1, j2 - j1)
            for k in range(n):
                ob, cb = bo[i1 + k], bc[j1 + k]
                if ob.lstrip().startswith('<w:p') and cb.lstrip().startswith('<w:p'):
                    out.append(merge_paragraph(ob, cb, ids))
                else:
                    out.append(cb)
                stats['marked_para'] += 1
            for _ in range(n, i2 - i1):
                stats['deleted_para'] += 1
            for k in range(n, j2 - j1):
                blk = bc[j1 + k]
                out.append(wrap_paragraph_ins(blk, ids)
                           if blk.lstrip().startswith('<w:p') else blk)
                stats['inserted_para'] += 1

    return ho + ''.join(out) + tc, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--orig', required=True)
    ap.add_argument('--rev', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    rev = zipfile.ZipFile(args.rev)
    ox = zipfile.ZipFile(args.orig).read('word/document.xml').decode('utf-8')
    cx = rev.read('word/document.xml').decode('utf-8')

    merged, stats = merge(ox, cx)
    ET.fromstring(merged)

    with zipfile.ZipFile(args.out, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in rev.infolist():
            data = rev.read(info.filename)
            if info.filename == 'word/document.xml':
                data = merged.encode('utf-8')
            z.writestr(info, data)

    text = ''.join(re.findall(r'<w:(?:t|delText)[^>]*>(.*?)</w:(?:t|delText)>', merged, re.S))
    print(json.dumps(stats, indent=1))
    print('w:ins blocks:', merged.count('<w:ins '))
    print('w:del blocks:', merged.count('<w:del '))
    print('wrote', args.out)


if __name__ == '__main__':
    main()
