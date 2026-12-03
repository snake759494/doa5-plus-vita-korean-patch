"""Render Korean replacements for Japanese sprite textures (P8 linear GXT)."""
import os, sys, json, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from spr import read_lnk, ttnl, gxt_list, decode

FD = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
HEAVY = os.path.join(FD, 'NanumSquareNeo-eHv.ttf')
REG = os.path.join(FD, 'NanumSquareNeo-cBd.ttf')


def analyze(orig):
    a = np.array(orig)[..., 3]
    ys, xs = np.where(a > 60)
    if len(xs) == 0:
        return None
    rgb = np.array(orig)[..., :3][a > 200]
    bright = rgb.mean() if len(rgb) else 255
    # outline: fraction of dark semi-opaque pixels
    px = np.array(orig)[a > 60]
    dark = (px[:, :3].mean(1) < 90).mean()
    semi = ((a > 15) & (a < 180)).sum() / max(1, (a >= 180).sum())
    sm = (a > 15) & (a < 180)
    semic = tuple(int(v) for v in np.median(np.array(orig)[..., :3][sm], 0)) if sm.sum() > 10 else (0, 0, 0)
    return dict(semic=semic, semi=semi, x0=xs.min(), x1=xs.max(), y0=ys.min(), y1=ys.max(), dark=dark, fill=tuple(int(v) for v in np.median(px[px[:, :3].mean(1) > 150][:, :3], 0)) if (px[:, :3].mean(1) > 150).any() else (255, 255, 255))


def core_bbox(orig):
    a = np.array(orig.convert('RGBA')).astype(int); al = a[..., 3]; lum = a[..., :3].mean(2)
    m = (al > 180) & (lum > 110)
    if m.sum() < 5: m = al > 180
    if m.sum() < 5: return None
    ys, xs = np.where(m)
    return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())


def render(orig, text, italic=True):
    if isinstance(text, dict) and 'bar' in text:
        return bar_text(orig, text['bar'], text.get('bgcol'), text.get('align', 'left'))
    if isinstance(text, dict) and 'caption' in text:
        return caption(orig, text['caption'], tuple(text['box']))
    if isinstance(text, dict):
        FIT[0] = bool(text.get('fit')); BGCOL[0] = text.get('bgcol'); ALIGN[0] = text.get('align'); SHIFT[0] = text.get('shift', 0)
        try:
            return render(orig, text['text'], text.get('italic', True))
        finally:
            FIT[0] = False; BGCOL[0] = None; ALIGN[0] = None; SHIFT[0] = 0
    a = np.array(orig)
    if not isinstance(text, list) and (a[..., 3] > 200).mean() > 0.6 and (a[a.shape[0] // 2, :, 3] > 200).mean() > 0.85:
        # text on an opaque box: refill box with its dominant colour, draw white text
        rgb = a[..., :3].reshape(-1, 3)
        bgc = tuple(int(v) for v in np.median(rgb, 0))
        lum = a[..., :3].mean(2)
        ink = (np.abs(lum - np.mean(bgc)) > 60)
        fake = np.zeros_like(a); fake[..., :3] = 255; fake[..., 3] = ink * 255
        txt = _render(Image.fromarray(fake), text, italic)
        base = Image.new('RGBA', orig.size, bgc + (255,))
        base.putalpha(Image.fromarray(a[..., 3]))
        if BGCOL[0] is not None:  # rebuild a gradient bar from one clean column
            col = orig.crop((BGCOL[0], 0, BGCOL[0] + 1, orig.height))
            base = col.resize(orig.size, Image.NEAREST)
        return Image.alpha_composite(base, txt)
    if isinstance(text, list):
        out = orig.copy()
        for x0, x1, t in text:
            sub = orig.crop((x0, 0, x1 + 1, orig.height))
            r = render(sub, t, italic)
            blank = Image.new('RGBA', sub.size, (0, 0, 0, 0))
            out.paste(blank, (x0, 0)); out.paste(r, (x0, 0))
        return out
    return _render(orig, text, italic)


FIT = [False]
BGCOL = [None]
ALIGN = [None]
SHIFT = [0]


def _render(orig, text, italic=True):
    w, h = orig.size
    an = analyze(orig)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if not text or an is None:
        return out
    ink_h = an['y1'] - an['y0'] + 1
    cb = core_bbox(orig)
    if cb is not None:
        an = dict(an, x0=cb[0], x1=cb[1], y0=cb[2], y1=cb[3])
        ink_h = cb[3] - cb[2] + 1
    small = ink_h < 9
    fontp = REG if small else HEAVY
    italic = italic and not small
    outline = an['dark'] > 0.08
    size = max(8, int(round(ink_h * 1.05)))
    if not small: ink_h = ink_h  # keep
    font = ImageFont.truetype(fontp, size * 4)
    S = 4
    tmp = Image.new('L', (w * S * 3, h * S * 2), 0)
    d = ImageDraw.Draw(tmp)
    d.text((w * S // 2, h * S // 2), text, font=font, fill=255)
    bb = tmp.getbbox()
    if not bb:
        return out
    g = tmp.crop(bb)
    if not small and ink_h >= 12:
        rad = 3
        g = g.filter(ImageFilter.MaxFilter(rad))
    if italic:
        sh = 0.25
        g = g.transform((g.width + int(g.height * sh), g.height), Image.AFFINE,
                        (1, sh, -g.height * sh, 0, 1, 0), Image.BICUBIC)
    th = int(min(h, ink_h))
    tw = max(1, int(g.width * th / g.height))
    maxw = w - 4
    if tw > maxw:
        tw = maxw
    g = g.resize((tw, th), Image.LANCZOS)
    # horizontal placement following original alignment
    cx = (an['x0'] + an['x1']) / 2
    if an['x0'] <= max(6, w * 0.04):
        x = max(0, int(an['x0']))
    elif an['x1'] >= w - 8 and an['x0'] > w * 0.25:
        x = w - 2 - tw
    else:
        x = int(round(cx - tw / 2))
    if FIT[0]:
        tw = min(int(an['x1'] - an['x0'] + 1), int(g.width * 1.3)); g = g.resize((tw, th), Image.LANCZOS); x = int(an['x0'])
    x = max(1, min(x, w - tw - 1))
    y = int(an['y0'])
    mask = Image.new('L', (w, h), 0); mask.paste(g, (x, y))
    # exact alignment: measure the real ink edges of the rendered mask and match the original
    mb = np.where(np.array(mask) > 128)
    if len(mb[1]):
        mx0, mx1 = int(mb[1].min()), int(mb[1].max())
        ox0, ox1 = int(an['x0']), int(an['x1'])
        left = ox0 <= max(6, w * 0.04); right = ox1 >= w - 8 and ox0 > w * 0.25
        if ALIGN[0] == 'center':
            dx = int(round((ox0 + ox1) / 2 - (mx0 + mx1) / 2)) + SHIFT[0]
        elif left and not right and ox1 < w - 8:
            dx = ox0 - mx0
        elif right:
            dx = ox1 - mx1
        else:
            dx = int(round((ox0 + ox1) / 2 - (mx0 + mx1) / 2))
        dx = max(-mx0, min(dx, w - 1 - mx1))
        if dx:
            m2 = Image.new('L', (w, h), 0); m2.paste(mask, (dx, 0)); mask = m2
    if outline:
        sh_ = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
        sa = np.array(sh_).astype(np.float32) * 0.85
        out = Image.fromarray(np.dstack([np.zeros((h, w, 3), np.uint8), sa.clip(0, 255).astype(np.uint8)]), 'RGBA')
    if (not outline) and an['semi'] > 0.15 and ink_h >= 24:
        r_ = float(max(2, int(ink_h) // 10))
        gl = mask.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(r_))
        ga = (np.array(gl).astype(np.float32) * 1.4).clip(0, 255).astype(np.uint8)
        fm = np.array(mask).astype(np.float32)
        for kf in (0.8, 0.6, 0.45, 0.3, 0.2, 0.12):
            ta = np.maximum(ga * kf, fm)
            sr = ((ta > 15) & (ta < 180)).sum() / max(1, (ta >= 180).sum())
            if sr <= an['semi'] * 1.1: break
        glow = Image.fromarray(np.dstack([np.zeros((h, w, 3), np.uint8) + np.array(an['semic'], np.uint8), (ga * kf).astype(np.uint8)]), 'RGBA')
        out = Image.alpha_composite(out, glow)
    fill = Image.new('RGBA', (w, h), an['fill'] + (255,))
    fill.putalpha(mask)
    out = Image.alpha_composite(out, fill)
    return out


def encode_p8_linear(img, size):
    w, h = img.size
    pw = (w + 7) & ~7
    q = img.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
    pal = q.getpalette('RGBA')[:1024]
    pal += [0] * (1024 - len(pal))
    idx = np.array(q, np.uint8)
    buf = np.zeros((h, pw), np.uint8); buf[:, :w] = idx
    data = buf.tobytes()
    data += b'\0' * (size - 1024 - len(data))
    return data + bytes(pal)


def caption(orig, text, box):
    """Draw small caption text inside box=(x0,y0,x1,y1) keeping original pixels."""
    x0, y0, x1, y1 = box
    h = y1 - y0
    font = ImageFont.truetype(os.path.join(FD, 'NanumSquareNeo-dEb.ttf'), h * 4)
    tmp = Image.new('L', ((x1 - x0) * 8, h * 8), 0)
    ImageDraw.Draw(tmp).text((0, 0), text, font=font, fill=255)
    g = tmp.crop(tmp.getbbox())
    th = h - 6
    tw = min(int(g.width * th / g.height), x1 - x0 - 6)
    g = g.resize((tw, th), Image.LANCZOS)
    mask = Image.new('L', orig.size, 0)
    mask.paste(g, (x0 + (x1 - x0 - tw) // 2, y0 + 3))
    sh = np.array(mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32)
    shadow = Image.fromarray(np.dstack([np.zeros(sh.shape + (3,), np.uint8), (sh * 0.9).clip(0, 255).astype(np.uint8)]), 'RGBA')
    fill = Image.new('RGBA', orig.size, (235, 235, 240, 255)); fill.putalpha(mask)
    out = orig.copy()
    out = Image.alpha_composite(out, shadow)
    return Image.alpha_composite(out, fill)


def bar_text(orig, segs, bgcol=None, align='left'):
    """Replace text on an opaque bar: segs=[(x0,x1,text)]. Measures ink colour/height per segment,
    restores the bar from clean columns and redraws Korean at the same box."""
    out = orig.copy()
    a = np.array(orig.convert('RGBA')).astype(np.int32)
    H = orig.height
    W_ = orig.width
    for seg in segs:
        x0, x1, t = seg[:3]
        lc = seg[3] if len(seg) > 3 else max(0, x0 - 1)
        rc = seg[4] if len(seg) > 4 else min(W_ - 1, x1 + 1)
        if bgcol is not None: lc = rc = bgcol
        xs_ = np.arange(x0, x1 + 1)
        wgt = ((xs_ - lc) / max(1, rc - lc)).clip(0, 1)[None, :, None] if rc != lc else np.zeros((1, len(xs_), 1))
        bgarr = a[:, lc:lc + 1, :] * (1 - wgt) + a[:, rc:rc + 1, :] * wgt
        col = bgarr[..., :3]
        sub = a[:, x0:x1 + 1, :3]
        diff = np.abs(sub - col).sum(2)
        ink = diff > 90
        full = ink.mean(1) > 0.85  # rows that are bar borders, not text
        ink[full] = False
        if ink.sum() < 3: continue
        core_ = ink & (sub.min(2) > 200)
        ys, xs = np.where(core_ if core_.sum() > 20 else ink)
        iy0, iy1 = ys.min(), ys.max(); ix0, ix1 = xs.min() + x0, xs.max() + x0
        lum = sub.mean(2)
        pts = sub[ink]
        fill = tuple(int(v) for v in np.median(pts[pts.mean(1) >= np.percentile(pts.mean(1), 60)], 0))
        # restore background
        clean = Image.fromarray(bgarr.round().clip(0, 255).astype(np.uint8), 'RGBA')
        out.paste(clean, (x0, 0))
        lines = t.split('\n'); n = len(lines)
        lh = (iy1 - iy0 + 1 - (n - 1) * 2) / n
        fp = REG if lh < 12 else HEAVY
        for li, line in enumerate(lines):
            font = ImageFont.truetype(fp, int(lh * 4 * 1.3))
            tmp = Image.new('L', (len(line) * int(lh * 6) + 40, int(lh * 8)), 0)
            ImageDraw.Draw(tmp).text((10, 10), line, font=font, fill=255)
            g = tmp.crop(tmp.getbbox())
            th = int(round(lh)); tw = max(1, int(g.width * th / g.height))
            maxw = (x1 - x0 + 1) if align == 'left' else (x1 - x0 + 1)
            tw = min(tw, maxw)
            g = g.resize((tw, th), Image.LANCZOS)
            y = int(round(iy0 + li * (lh + 2)))
            if align == 'left': x = ix0
            else: x = int(round((ix0 + ix1) / 2 - tw / 2))
            x = max(x0, min(x, x1 + 1 - tw))
            m = Image.new('L', orig.size, 0); m.paste(g, (x, y))
            f = Image.new('RGBA', orig.size, fill + (255,)); f.putalpha(m)
            out = Image.alpha_composite(out, f)
    return out
