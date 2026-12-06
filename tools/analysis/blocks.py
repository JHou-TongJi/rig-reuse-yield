import re

INLINE_BODY = re.compile(
    r'<w:bookmarkStart\b[^>]*/>|<w:bookmarkEnd\b[^>]*/>'
    r'|<w:commentRangeStart\b[^>]*/>|<w:commentRangeEnd\b[^>]*/>'
    r'|<w:proofErr\b[^>]*/>|<w:permStart\b[^>]*/>|<w:permEnd\b[^>]*/>'
)

# <w:tbl ...> and </w:tbl>, but not <w:tblPr>, <w:tblGrid>, <w:tblW>, ...
TBL_OPEN = re.compile(r'<w:tbl(?:\s[^>]*)?>')
TBL_CLOSE = re.compile(r'</w:tbl>')


def split_body(x):
    m = re.search(r'<w:body>(.*)</w:body>', x, re.S)
    body = m.group(1)
    head, tail = x[:m.start(1)], x[m.end(1):]
    blocks, i, n = [], 0, len(body)
    while i < n:
        if body.startswith('<w:p ', i) or body.startswith('<w:p>', i):
            j = body.find('</w:p>', i)
            if j < 0:
                raise ValueError('unterminated paragraph at %d' % i)
            j += 6
        elif TBL_OPEN.match(body, i):
            depth = 0
            pos = i
            while True:
                a = TBL_OPEN.search(body, pos)
                b = TBL_CLOSE.search(body, pos)
                if b is None:
                    raise ValueError('unbalanced table at %d' % i)
                if a is not None and a.start() < b.start():
                    depth += 1
                    pos = a.end()
                else:
                    depth -= 1
                    pos = b.end()
                    if depth == 0:
                        j = pos
                        break
        else:
            mm = INLINE_BODY.match(body, i)
            j = mm.end() if mm else n
        blocks.append(body[i:j])
        i = j
    return head, blocks, tail


def block_text(b):
    return ' '.join(re.findall(r'<w:t(?: [^>]*)?>(.*?)</w:t>', b, re.S)).strip()
