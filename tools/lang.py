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
    """Keep every string at its original offset when the new one fits (some game data references
    these strings by byte offset). Strings that do not fit leave the head of the Korean in their old
    slot and go into the free space left in other slots, so the block does not grow (the game
    loads these files into buffers sized for the original; growing them hangs story loading)."""
    offs, lens = children(orig)
    out = bytearray(orig[:max(o + l for o, l in zip(offs, lens))])
    end = a16(len(out)); out += b'\0' * (end - len(out))
    nos = [None] * len(offs); nls = [0] * len(offs); gaps = {}; over = []
    for i, (o, l, s) in enumerate(zip(offs, lens, strings)):
        if s is None or not l:
            nos[i] = o; nls[i] = l; continue
        k = (s + '\0').encode('utf-16le'); nls[i] = len(k)
        if len(k) <= a16(l):
            out[o:o + a16(l)] = k + b'\0' * (a16(l) - len(k)); nos[i] = o
            g0 = o + a16(len(k)); g1 = o + a16(l)
            if g1 > g0: gaps[g0] = g1
        else:  # old slot may still be read by offset: put the head of the Korean that fits there
            cap = a16(l) - 2; head = k[:cap - cap % 2]
            out[o:o + a16(l)] = head + b'\0' * (a16(l) - len(head))
            over.append((i, k))
    # a gap is only free if no other string index points into it (shared slots)
    used = sorted(set(o for o, l in zip(offs, lens) if l))
    gl = sorted([g0, g1] for g0, g1 in gaps.items() if not any(g0 <= u < g1 for u in used))
    for i, k in sorted(over, key=lambda t: -len(t[1])):
        need = a16(len(k)); best = None
        for g in gl:
            if g[1] - g[0] >= need and (best is None or g[1] - g[0] < best[1] - best[0]): best = g
        if best is not None:
            o = best[0]; best[0] += need
        else:
            o = len(out); out += b'\0' * need
        out[o:o + len(k)] = k; nos[i] = o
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
        newc.append(rebuild_container(c, [build_strpack_best(c[a:a + b_], s) for (a, b_), s in zip(zip(co, cl), cat)]))
    return rebuild_container(orig, newc)


def build_strpack_pinned(orig, strings, must=None):
    """Compact layout that keeps a string at its original offset whenever the write cursor has not
    passed it and it fits its slot; otherwise packs it at the cursor."""
    offs, lens = children(orig)
    order = sorted(range(len(offs)), key=lambda i: offs[i])
    nz = [offs[i] for i in order if lens[i]]
    start = min(nz) if nz else a16(len(orig))
    out = bytearray(orig[:start]); c = start
    nos = list(offs); nls = list(lens); seen = {}
    for i in order:
        o, l, s = offs[i], lens[i], strings[i]
        if not l:
            continue
        if s is None:
            k = orig[o:o + l]
        else:
            k = (s + '\0').encode('utf-16le')
        key = (o, k)
        if key in seen:  # shared slot
            nos[i] = seen[key]; nls[i] = len(k); continue
        if c <= o and len(k) <= a16(l) and (must is None or i in must):
            p = o
        else:
            p = c
        if len(out) < p + a16(len(k)):
            out += b'\0' * (p + a16(len(k)) - len(out))
        out[p:p + len(k)] = k
        c = max(c, p + a16(len(k)))
        nos[i] = p; nls[i] = len(k); seen[key] = p
    out = out[:c]
    n = len(offs); ot, lt = struct.unpack_from('<II', orig, 0x20)
    struct.pack_into('<%dI' % n, out, ot, *nos)
    struct.pack_into('<%dI' % n, out, lt, *nls)
    struct.pack_into('<I', out, 0x10, len(out))
    return bytes(out)


STATS = {'fixed': 0, 'pinned': 0, 'compact': 0}


def build_strpack_reserved(orig, strings, must):
    """Keep the `must` strings at their original offsets and pack all others tightly around them."""
    offs, lens = children(orig)
    nz = [offs[i] for i in range(len(offs)) if lens[i]]
    start = min(nz) if nz else a16(len(orig))
    enc = lambda i: orig[offs[i]:offs[i] + lens[i]] if strings[i] is None else (strings[i] + '\0').encode('utf-16le')
    res = sorted((offs[i], offs[i] + a16(len(enc(i)))) for i in must if lens[i])
    for i in must:
        assert len(enc(i)) <= a16(lens[i]), ('pinned string does not fit', i)
    out = bytearray(orig[:start]); nos = list(offs); nls = list(lens); c = start; seen = {}
    def put(p, k):
        nonlocal out
        if len(out) < p + a16(len(k)): out += bytes(p + a16(len(k)) - len(out))
        out[p:p + len(k)] = k
    for i in must:
        if lens[i]: k = enc(i); put(offs[i], k); nos[i] = offs[i]; nls[i] = len(k)
    free = []; c0 = start
    for a, b in res:
        if a > c0: free.append([c0, a])
        c0 = max(c0, b)
    free.append([c0, 1 << 40])
    rest = [i for i in range(len(offs)) if i not in must and lens[i]]
    for i in sorted(rest, key=lambda i: (-len(enc(i)), offs[i])):
        k = enc(i); key = (offs[i], k)
        if key in seen: nos[i] = seen[key]; nls[i] = len(k); continue
        need = a16(len(k))
        f = next(f for f in free if f[1] - f[0] >= need)
        p_ = f[0]; f[0] += need
        put(p_, k); nos[i] = p_; nls[i] = len(k); seen[key] = p_
    c = max([f[0] for f in free[-1:]] + [b for a, b in res])
    out = out[:max(c, max((b for a, b in res), default=0))]
    n = len(offs); ot, lt = struct.unpack_from('<II', orig, 0x20)
    struct.pack_into('<%dI' % n, out, ot, *nos)
    struct.pack_into('<%dI' % n, out, lt, *nls)
    struct.pack_into('<I', out, 0x10, len(out))
    return bytes(out)


COMPACT_ONLY = False  # set by caller: plain packed layout (as v1.1)
MUST = None  # set by caller: indices that must stay at their original offsets


def build_strpack_tight(orig, strings):
    """Last resort: 4-byte string alignment and identical strings stored once."""
    offs, lens = children(orig)
    out = bytearray(orig[:min(o for o, l in zip(offs, lens) if l)])
    nos = list(offs); nls = list(lens); seen = {}
    for i, s in enumerate(strings):
        if not lens[i]: continue
        k = orig[offs[i]:offs[i] + lens[i]] if s is None else (s + chr(0)).encode('utf-16le')
        if k not in seen:
            out += bytes(-len(out) % 4); seen[k] = len(out); out += k
        nos[i] = seen[k]; nls[i] = len(k)
    out += bytes(-len(out) % 16)
    n = len(offs); ot, lt = struct.unpack_from('<II', orig, 0x20)
    struct.pack_into('<%dI' % n, out, ot, *nos)
    struct.pack_into('<%dI' % n, out, lt, *nls)
    struct.pack_into('<I', out, 0x10, len(out))
    return bytes(out)


def build_strpack_best(orig, strings):
    """The game reads only the ORIGINAL byte size of each LANG entry; anything past it is stale memory
    from the previously loaded entry (garbled lines, random freezes). So a pack must never grow."""
    if MUST is not None:
        r = build_strpack_reserved(orig, strings, MUST)
        offs = children(orig)[0]; no = children(r)[0]
        bad = [i for i in MUST if no[i] != offs[i]]
        assert not bad, ('pinned strings moved', bad)
        STATS['must'] = STATS.get('must', 0) + 1
        return r
    fs = (('pinned', build_strpack_pinned), ('fixed', build_strpack_fixed), ('compact', build_strpack), ('tight', build_strpack_tight))
    for name, f in fs[2:] if COMPACT_ONLY else fs:
        r = f(orig, strings)
        if len(r) <= len(orig):
            break
    else:
        GROWN.append((len(r) - len(orig), [t for t in strings if t]))
    STATS[name] = STATS.get(name, 0) + 1
    return r


GROWN = []  # packs that still do not fit: their text must be shortened
