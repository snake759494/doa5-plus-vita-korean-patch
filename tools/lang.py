"""DOA5+ Vita LINKDATA (.lnk) and LANG/CTGPACK/STRPACK parser/builder."""
import struct

ALIGN = 0x800


def read_lnk(path):
    d = open(path, 'rb').read()
    n = struct.unpack_from('<I', d, 8)[0]
    ents = []
    for i in range(n):
        o, s, cs, f = struct.unpack_from('<4Q', d, 0x20 + i * 32)
        assert s == cs and f == 0
        ents.append(d[o:o + s])
    return d[:0x20], ents


def write_lnk(path, hdr, ents):
    n = len(ents)
    pos = (0x20 + 32 * n + ALIGN - 1) // ALIGN * ALIGN
    table = bytearray(); body = []
    for e in ents:
        table += struct.pack('<4Q', pos, len(e), len(e), 0)
        body.append((pos, e))
        pos = (pos + len(e) + ALIGN - 1) // ALIGN * ALIGN
    out = bytearray(pos)
    h = bytearray(hdr)
    struct.pack_into('<Q', h, 0x10, pos)
    out[:0x20] = h
    out[0x20:0x20 + len(table)] = table
    for p, e in body:
        out[p:p + len(e)] = e
    open(path, 'wb').write(out)


def a16(x):
    return (x + 15) & ~15


def children(b):
    n = struct.unpack_from('<I', b, 0x14)[0]
    ot, lt = struct.unpack_from('<II', b, 0x20)
    offs = struct.unpack_from('<%dI' % n, b, ot)
    lens = struct.unpack_from('<%dI' % n, b, lt)
    return offs, lens


def parse_strpack(b):
    assert b[:7] == b'STRPACK', b[:8]
    offs, lens = children(b)
    return [b[o:o + l].decode('utf-16le')[:-1] if l else None for o, l in zip(offs, lens)]


def parse_ctg(c):
    assert c[:7] == b'CTGPACK'
    offs, lens = children(c)
    return [parse_strpack(c[o:o + l]) for o, l in zip(offs, lens)]


def parse_lang(b):
    assert b[:4] == b'LANG'
    offs, lens = children(b)
    return [parse_ctg(b[o:o + l]) for o, l in zip(offs, lens)]


def rebuild_container(b, newkids):
    """Replace child blobs of a container keeping its header bytes (up to first child)."""
    offs, lens = children(b)
    n = len(offs)
    hdr_end = min(o for o in offs if o) if any(offs) else len(b)
    out = bytearray(b[:hdr_end])
    ot, lt = struct.unpack_from('<II', b, 0x20)
    newoffs = []; newlens = []
    for k in newkids:
        if k is None or len(k) == 0:
            newoffs.append(0); newlens.append(0); continue
        out += b'\0' * (a16(len(out)) - len(out))
        newoffs.append(len(out)); newlens.append(len(k))
        out += k
    out += b'\0' * (a16(len(out)) - len(out))
    struct.pack_into('<%dI' % n, out, ot, *newoffs)
    struct.pack_into('<%dI' % n, out, lt, *newlens)
    struct.pack_into('<I', out, 0x10, len(out))
    return bytes(out)


def build_strpack(orig, strings):
    kids = [None if s is None else (s + '\0').encode('utf-16le') for s in strings]
    return rebuild_container(orig, kids)


def build_lang(orig, cats):
    offs, lens = children(orig)
    newc = []
    for (o, l), cat in zip(zip(offs, lens), cats):
        c = orig[o:o + l]
        co, cl = children(c)
        sps = [build_strpack(c[a:a + b_], s) for (a, b_), s in zip(zip(co, cl), cat)]
        newc.append(rebuild_container(c, sps))
    return rebuild_container(orig, newc)


def build_strpack_fixed(orig, strings):
    """Like build_strpack but keep every string at its original offset when the new one fits
    (some game data references these strings by byte offset); others are appended at the end."""
    offs, lens = children(orig)
    out = bytearray(orig[:max(o + l for o, l in zip(offs, lens))])
    end = a16(len(out)); out += b'\0' * (end - len(out))
    nos = []; nls = []
    for o, l, s in zip(offs, lens, strings):
        if s is None or not l:
            nos.append(o); nls.append(l); continue
        k = (s + '\0').encode('utf-16le')
        if len(k) <= a16(l):
            out[o:o + a16(l)] = k + b'\0' * (a16(l) - len(k)); nos.append(o)
        else:  # old slot may still be read by offset: put the head of the Korean that fits there
            cap = a16(l) - 2; head = k[:cap - cap % 2]
            out[o:o + a16(l)] = head + b'\0' * (a16(l) - len(head))
            nos.append(len(out)); out += k + b'\0' * (a16(len(k)) - len(k))
        nls.append(len(k))
    n = len(offs); ot, lt = struct.unpack_from('<II', orig, 0x20)
    struct.pack_into('<%dI' % n, out, ot, *nos)
    struct.pack_into('<%dI' % n, out, lt, *nls)
    struct.pack_into('<I', out, 0x10, len(out))
    return bytes(out)


def build_lang_fixed(orig, cats):
    offs, lens = children(orig)
    newc = []
    for (o, l), cat in zip(zip(offs, lens), cats):
        c = orig[o:o + l]
        co, cl = children(c)
        newc.append(rebuild_container(c, [build_strpack_fixed(c[a:a + b_], s) for (a, b_), s in zip(zip(co, cl), cat)]))
    return rebuild_container(orig, newc)
