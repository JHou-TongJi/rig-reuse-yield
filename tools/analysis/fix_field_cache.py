#!/usr/bin/env python3
"""Repair field caches in the manuscript: the REF targets are right but the
displayed numbers are stale, so Word would show the wrong figure numbers until
the fields are refreshed.

For every fldChar field whose instruction is REF <bookmark>, the correct value
is read from the caption that carries that bookmark; if the cached result
differs, only the cached digits are rewritten.  Nothing else is touched.
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET
import zipfile


def caption_map(x):
    """bookmark name -> displayed number, from captions like 'Figure 12.'"""
    out = {}
    for p in re.findall(r'<w:p\b[^>]*>.*?</w:p>', x, re.S):
        txt = ''.join(re.findall(r'<w:t(?: [^>]*)?>(.*?)</w:t>', p, re.S)).strip()
        bm = re.findall(r'<w:bookmarkStart[^>]*w:name="(_Ref_[^"]+)"', p)
        m = re.match(r'(?:Figure|Table)\s+(\d+[a-z]?)\.', txt)
        if bm and m:
            out[bm[0]] = m.group(1)
    return out


def fix(x):
    caps = caption_map(x)
    changes = []

    # Walk fldChar begin ... end spans
    pos = 0
    out = []
    pattern = re.compile(r'<w:r\b[^>]*>\s*<w:fldChar w:fldCharType="begin"/>\s*</w:r>')
    while True:
        m = pattern.search(x, pos)
        if not m:
            out.append(x[pos:])
            break
        end = re.compile(r'<w:r\b[^>]*>\s*<w:fldChar w:fldCharType="end"/>\s*</w:r>')
        e = end.search(x, m.end())
        if not e:
            out.append(x[pos:])
            break
        span = x[m.start():e.end()]
        target = re.search(r'<w:instrText[^>]*>\s*REF\s+(_Ref_[A-Za-z0-9_]+)', span)
        correct = caps.get(target.group(1)) if target else None
        if correct:
            sep = span.find('fldCharType="separate"')
            if sep > 0:
                head, tail = span[:sep], span[sep:]
                dm = list(re.finditer(r'<w:t[^>]*>(\d+[a-z]?)</w:t>', tail))
                if dm:
                    last = dm[-1]
                    cached = last.group(1)
                    if cached != correct:
                        new_tail = tail[:last.start(1)] + correct + tail[last.end(1):]
                        changes.append((target.group(1), cached, correct))
                        span = head + new_tail
        out.append(x[pos:m.start()])
        out.append(span)
        pos = e.end()
    return ''.join(out), changes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    z = zipfile.ZipFile(a.src)
    x = z.read('word/document.xml').decode('utf-8')
    fixed, changes = fix(x)
    ET.fromstring(fixed)

    with zipfile.ZipFile(a.out, 'w', zipfile.ZIP_DEFLATED) as o:
        for info in z.infolist():
            data = z.read(info.filename)
            if info.filename == 'word/document.xml':
                data = fixed.encode('utf-8')
            o.writestr(info, data)

    if changes:
        print('repaired %d field caches:' % len(changes))
        for t, c, k in changes:
            print('  %-18s %r -> %r' % (t, c, k))
    else:
        print('no stale field caches found')


if __name__ == '__main__':
    main()
