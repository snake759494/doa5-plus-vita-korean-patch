"""Decode GXT textures referenced by sprpack entries in DOA5+ .lnk files."""
import struct, sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from lang import read_lnk
from dxt import morton_order, decode_dxt5


def swz_index(w, h):
    """storage index -> (x,y) pixel for vita swizzle (pow2 dims)."""
    m = min(w, h)
    n = w * h
    idx = np.arange(n)
    tile = m * m
    t = idx // tile; r = idx % tile
    x, y = morton_order(m, m)
    x = x[r]; y = y[r]
    if w > h: x = x + t * m
    else: y = y + t * m
    return x, y


def p2(v):
    p = 1
    while p < v: p <<= 1
    return p


def gxt_list(sp):
    out = []
    p = 0
    while True:
        p = sp.find(b'GXT\0', p + 1)
        if p < 0: break
        off, size, pal, flags, typ, fmt = struct.unpack_from('<IIiIII', sp, p + 0x20)
        w, h = struct.unpack_from('<HH', sp, p + 0x38)
        tot = struct.unpack_from('<I', sp, p + 0x10)[0]
        out.append(dict(pos=p, size=tot, type=typ, fmt=fmt, w=w, h=h))
    return out


def ttnl(sp):
    p = sp.find(b'TTNL')
    if p < 0: return None
    cnt, tot, tid = struct.unpack_from('<III', sp, p + 0x40)
    offs = struct.unpack_from('<%dI' % cnt, sp, p + 0x50)
    return tid, offs


def decode(g, data):
    w, h, fmt, typ = g['w'], g['h'], g['fmt'], g['type']
    base = fmt & 0xFF000000
    swz = typ == 0
    if base == 0x95000000:  # P8
        pw = p2(w) if swz else (w + 7) & ~7
        ph = p2(h) if swz else h
        px = np.frombuffer(data, np.uint8, pw * ph)
        pal = np.frombuffer(data[len(data) - 1024:], np.uint8).reshape(256, 4)
        if (fmt & 0xF000) == 0x1000: pal = pal  # RGBA bytes
        rgba = pal[px]
    elif base == 0x0C000000:
        pw = p2(w) if swz else (w + 7) & ~7
        ph = p2(h) if swz else h
        rgba = np.frombuffer(data, np.uint8, pw * ph * 4).reshape(-1, 4)
    elif base == 0x87000000:
        im = decode_dxt5(data, p2(w), p2(h), swizzled=swz)
        return Image.fromarray(im[:h, :w])
    else:
        return None
    if (fmt & 0xF000) == 0x0000:  # ABGR? treat as BGRA -> RGBA
        rgba = rgba[:, [2, 1, 0, 3]]
    img = np.zeros((ph, pw, 4), np.uint8)
    if swz:
        x, y = swz_index(pw, ph)
        img[y, x] = rgba
    else:
        img = rgba.reshape(ph, pw, 4)
    return Image.fromarray(img[:h, :w])


def iter_lnk(path):
    hdr, ents = read_lnk(path)
    texmap = {}
    for i, e in enumerate(ents):
        if len(e) > 16 and e[:7] not in (b'sprpack', b'tdpack\0') and e[:4] != b'TNF\0':
            texmap.setdefault(e[8:12], i)
    for i, e in enumerate(ents):
        if e[:7] != b'sprpack': continue
        t = ttnl(e)
        if not t: continue
        tid, offs = t
        ti = texmap.get(struct.pack('<I', tid))
        if ti is None: continue
        tex = ents[ti]
        gl = gxt_list(e)
        for k, g in enumerate(gl[:len(offs)]):
            yield i, ti, k, g, tex[offs[k]:offs[k] + g['size']]
