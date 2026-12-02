"""Add Hangul glyphs to DOA5+ Vita TNF fonts (common.lnk) and their DXT5 textures."""
import struct, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from dxt import decode_dxt5, encode_dxt5_alpha_white

FONTDIR = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'fonts'))
CELL = 17
PER_ROW = 60
PER_TEX = 3600

# TNF entry index -> (texture entry index, ttf file)
FONTS = {
    357: (859, 'NanumSquareNeo-bRg.ttf'),
    630: (253, 'NanumSquareNeo-aLt.ttf'),
    793: (577, 'NanumSquareNeo-dEb.ttf'),
    868: (437, 'NanumSquareNeo-bRg.ttf'),
}


def unswizzle_rect(data, w, h):
    """Decode a (possibly rectangular) vita-swizzled DXT5 texture."""
    if w == h:
        return decode_dxt5(data, w, h)
    bw, bh = w // 4, h // 4
    m = min(bw, bh)
    out = np.zeros((h, w, 4), np.uint8)
    tile = m * m * 16
    ntile = (bw * bh) // (m * m)
    for t in range(ntile):
        sub = decode_dxt5(data[t * tile:(t + 1) * tile], m * 4, m * 4)
        if bw > bh:
            out[:, t * m * 4:(t + 1) * m * 4] = sub
        else:
            out[t * m * 4:(t + 1) * m * 4, :] = sub
    return out


def ks_hangul():
    s = []
    for hi in range(0xB0, 0xC9):
        for lo in range(0xA1, 0xFF):
            try:
                s.append(bytes([hi, lo]).decode('euc-kr'))
            except UnicodeDecodeError:
                pass
    return s


def render_glyph(font, ch, yoff):
    img = Image.new('L', (CELL, CELL), 0)
    dr = ImageDraw.Draw(img)
    bb = dr.textbbox((0, 0), ch, font=font)
    w = bb[2] - bb[0]
    x = (15 - w) // 2 + 1 - bb[0]
    dr.text((x, yoff), ch, fill=255, font=font)
    return np.array(img)


def build_tnf(tnf, tex, chars, ttf, size=14, yoff=0):
    tnf = bytearray(tnf)
    offs = list(struct.unpack_from('<4I', tnf, 0x30))
    sizes = list(struct.unpack_from('<4I', tnf, 0x40))
    cm = list(struct.unpack_from('<65536H', tnf, offs[1]))
    gtab = bytearray(tnf[offs[2]:offs[2] + sizes[2]])
    ttnm = bytearray(tnf[offs[3]:offs[3] + sizes[3]])
    count = sizes[2] // 8
    # textures
    gx = [0x90 + 0x50 * i for i in range(3)]
    planes = []
    texoffs = struct.unpack_from('<3I', ttnm, 0x1c0)
    for i in range(3):
        g = gx[i]
        dsz = struct.unpack_from('<I', ttnm, g + 0x10)[0]
        w, h = struct.unpack_from('<HH', ttnm, g + 0x38)
        a = unswizzle_rect(tex[texoffs[i]:texoffs[i] + dsz], w, h)[..., 3]
        p = np.zeros((1024, 1024), np.uint8); p[:h, :w] = a
        planes.append(p)
    font = ImageFont.truetype(os.path.join(FONTDIR, ttf), size)
    added = 0
    for ch in chars:
        if cm[ord(ch)] != 0xFFFF:
            continue
        gi = count
        t, rem = divmod(gi, PER_TEX); r, c = divmod(rem, PER_ROW)
        assert t < 3, 'font full'
        planes[t][r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = render_glyph(font, ch, yoff)
        gtab += bytes([t, c, r, 15, 15, 15, 0, 0])
        cm[ord(ch)] = gi
        count += 1; added += 1
    # rebuild texture blob
    newtex = bytearray(struct.pack('<IIII', 3, 0x300040, struct.unpack_from('<I', tex, 8)[0], 0)) + bytes(0x30)
    for i in range(3):
        newtex += encode_dxt5_alpha_white(planes[i])
    for i in range(3):
        g = gx[i]
        struct.pack_into('<I', ttnm, g + 0x10, 0x100000)
        struct.pack_into('<I', ttnm, g + 0x24, 0x100000)
        struct.pack_into('<HH', ttnm, g + 0x38, 1024, 1024)
    struct.pack_into('<I', ttnm, 0x1b4, 0x300040)
    # rebuild tnf
    out = bytearray(tnf[:offs[2]])
    struct.pack_into('<65536H', out, offs[1], *cm)
    out += gtab
    gsz = len(gtab)
    while len(out) % 0x40: out += b'\0'
    o3 = len(out)
    out += ttnm
    struct.pack_into('<4I', out, 0x30, offs[0], offs[1], offs[2], o3)
    struct.pack_into('<4I', out, 0x40, sizes[0], sizes[1], gsz, sizes[3])
    struct.pack_into('<I', out, 0x10, len(out))
    struct.pack_into('<I', out, 0x80, 3 * 65536 + count)
    return bytes(out), bytes(newtex), added, planes


def build_tnf_inplace(tnf, tex, chars, ttf, size=14, yoff=0):
    """Overwrite kanji glyph cells (tex0/tex1 only) with Hangul; sizes unchanged."""
    tnf = bytearray(tnf); tex = bytearray(tex)
    offs = list(struct.unpack_from('<4I', tnf, 0x30))
    sizes = list(struct.unpack_from('<4I', tnf, 0x40))
    cm = list(struct.unpack_from('<65536H', tnf, offs[1]))
    g0 = offs[2]
    ttnm = tnf[offs[3]:offs[3] + sizes[3]]
    texoffs = struct.unpack_from('<3I', ttnm, 0x1c0)
    planes = [decode_dxt5(bytes(tex[texoffs[i]:texoffs[i] + 0x100000]), 1024, 1024)[..., 3].copy() for i in range(2)]
    # candidate glyph slots: kanji codepoints in tex0/1
    slots = []
    for cp in range(0x4E00, 0xA000):
        gi = cm[cp]
        if gi == 0xFFFF: continue
        t = tnf[g0 + gi * 8]
        if t < 2: slots.append((cp, gi))
    font = ImageFont.truetype(os.path.join(FONTDIR, ttf), size)
    need = [c for c in chars if cm[ord(c)] == 0xFFFF]
    if cm[0x20] == 0xFFFF:
        need = [' '] + need
    assert len(need) <= len(slots), (len(need), len(slots))
    for ch, (cp, gi) in zip(need, slots):
        t, c, r = tnf[g0 + gi * 8], tnf[g0 + gi * 8 + 1], tnf[g0 + gi * 8 + 2]
        if ch == ' ':
            planes[t][r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = 0
            tnf[g0 + gi * 8 + 3] = 5
        else:
            planes[t][r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = np.roll(render_glyph(font, ch, yoff), -1, axis=1)
            tnf[g0 + gi * 8 + 3] = 14
        cm[ord(ch)] = gi
        cm[cp] = 0xFFFF
    struct.pack_into('<65536H', tnf, offs[1], *cm)
    for i in range(2):
        tex[texoffs[i]:texoffs[i] + 0x100000] = encode_dxt5_alpha_white(planes[i])
    return bytes(tnf), bytes(tex), len(need), planes
