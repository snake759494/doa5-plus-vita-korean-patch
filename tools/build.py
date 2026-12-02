"""Build Korean DOA5+ files into work/build/PCSG00167."""
import sys, os, json, glob, re, struct
sys.path.insert(0, os.path.dirname(__file__))
from lang import read_lnk, write_lnk, parse_lang, build_lang
from font import FONTS, build_tnf_inplace, ks_hangul
from img import render, encode_p8_linear
from spr import ttnl, gxt_list, decode
from PIL import Image

W = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(W, 'orig')
OUT = os.path.join(W, 'work', 'build', 'PCSG00167')
os.makedirs(OUT, exist_ok=True)

allj = json.load(open(os.path.join(W, 'work', 'all.json'), encoding='utf-8'))
ko = {}
for f in glob.glob(os.path.join(W, 'text', 'tr', '*.json')):
    ko.update(json.load(open(f, encoding='utf-8')))
for f in sorted(glob.glob(os.path.join(W, 'text', 'fix', '*.json'))):  # manual fixes override
    ko.update(json.load(open(f, encoding='utf-8')))
REPL = [('굽료 서기', '굽혀서기'), ('굽료서기', '굽혀서기'), ('·', '・')]
for k in list(ko):
    for a, b in REPL:
        ko[k] = ko[k].replace(a, b)
import re as _re
for k in list(ko):
    ko[k] = _re.sub(r'레슨\s*(\d+-\d+)\s*[:：]\s*', r'레슨 \1: ', ko[k])
ko['187'] = '한국어/일본어 음성'
jp2ko = {}
for o in allj:
    k = ko.get(str(o['id']))
    if k is not None:
        jp2ko[o['jp']] = k
print('translations', len(jp2ko), '/', len(allj))

IMG = json.load(open(os.path.join(W, 'tex', 'images.json'), encoding='utf-8'))
INGAME = {50, 63, 97, 135, 181}


import hashlib


def _texmap(ents):
    tm = {}
    for i, e in enumerate(ents):
        if len(e) > 16 and e[:7] not in (b'sprpack', b'tdpack' + bytes(1)) and e[:4] != b'TNF' + bytes(1):
            tm.setdefault(e[8:12], i)
    return tm


def _prepare_images():
    from collections import defaultdict
    import numpy as np
    from PIL import ImageFilter
    rep = {}
    cache = {}
    items = []
    for key, text in IMG.items():
        pre, i, k = key.split('_'); i = int(i); k = int(k)
        f = {'pc': 'patch_02_catalog', 'sc': 'sprite_common', 'si': 'sprite_ingame', 'coX': 'common', 'rtX': 'rtm_common'}[pre]
        if f not in cache:
            cache[f] = read_lnk(os.path.join(SRC, f + '.lnk'))[1]
        ents = cache[f]
        e = ents[i]; tid, offs = ttnl(e); g = gxt_list(e)[k]
        tidb = struct.pack('<I', tid); seen = set()
        for x in ents:
            if len(x) <= 16 or x[8:12] != tidb or x[:7] in (b'sprpack', b'tdpack' + bytes(1)) or x[:4] == b'TNF' + bytes(1): continue
            data = x[offs[k]:offs[k] + g['size']]
            if len(data) < g['size']: continue
            hs = hashlib.md5(data).hexdigest()
            if hs in seen: continue
            seen.add(hs)
            try:
                orig = decode(g, data).convert('RGBA')
            except Exception:
                continue
            a = np.array(orig)[..., 3]
            semi = ((a > 15) & (a < 180)).sum() / max(1, (a >= 180).sum())
            items.append(dict(key=key, f=f, i=i, text=json.dumps(text, ensure_ascii=False), g=g, data=data, orig=orig, semi=semi, hs=hs))
    groups = defaultdict(list)
    for it in items:
        groups[(it['f'], it['i'], it['text'], it['g']['w'], it['g']['h'], it['hs'] if it['g']['h'] < 40 else '')].append(it)
    for grp in groups.values():
        grp.sort(key=lambda it: it['semi'])
        base = render(grp[0]['orig'], json.loads(grp[0]['text']))
        for n, it in enumerate(grp):
            img = base
            if n > 0 and it['semi'] > grp[0]['semi'] * 1.5 and it['g']['h'] >= 40:
                r = max(2.0, it['g']['h'] / 12.0)
                al = base.getchannel('A').filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(r))
                img = base.copy(); img.putalpha(al)
            rep[(hashlib.md5(it['data']).hexdigest(), it['g']['w'], it['g']['h'])] = encode_p8_linear(img, it['g']['size'])
    return rep


REP = None


def apply_images(fn, ents):
    global REP
    if REP is None:
        REP = _prepare_images()
    from collections import defaultdict
    tl = defaultdict(list)
    for j, x in enumerate(ents):
        if len(x) > 16 and x[:7] not in (b'sprpack', b'tdpack' + bytes(1)) and x[:4] != b'TNF' + bytes(1):
            tl[x[8:12]].append(j)
    n = 0
    for i, e in enumerate(ents):
        if e[:7] != b'sprpack': continue
        t = ttnl(e)
        if not t: continue
        tid, offs = t
        for ti in tl.get(struct.pack('<I', tid), []):
            tex = bytearray(ents[ti]); ch = False
            for k, g in enumerate(gxt_list(e)[:len(offs)]):
                if offs[k] + g['size'] > len(tex): continue
                d = bytes(tex[offs[k]:offs[k] + g['size']])
                r = REP.get((hashlib.md5(d).hexdigest(), g['w'], g['h']))
                if r is not None and len(r) == len(d):
                    tex[offs[k]:offs[k] + g['size']] = r; ch = True; n += 1
            if ch: ents[ti] = bytes(tex)
    print(' images', fn, n)


jfiles = json.load(open(os.path.join(W, 'text', 'jfiles.json')))
missing = set(); used = set()
for fn in ('message', 'patch_02_title_update', 'patch_02_catalog'):
    hdr, ents = read_lnk(os.path.join(SRC, fn + '.lnk'))
    for f, i in jfiles:
        if f != fn:
            continue
        cats = parse_lang(ents[i])
        new = []
        for cat in cats:
            nc = []
            for sp in cat:
                ns = []
                for s in sp:
                    if s and s in jp2ko:
                        ns.append(jp2ko[s]); used.update(jp2ko[s])
                    else:
                        if s and re.search('[぀-ヿ一-鿿]', s):
                            missing.add(s)
                        ns.append(s)
                nc.append(ns)
            new.append(nc)
        ents[i] = build_lang(ents[i], new)
    apply_images(fn, ents)
    write_lnk(os.path.join(OUT, fn + '.lnk'), hdr, ents)
    print('wrote', fn)
for fn in ('sprite_common', 'sprite_ingame', 'rtm_common'):
    hdr, ents = read_lnk(os.path.join(SRC, fn + '.lnk'))
    apply_images(fn, ents)
    write_lnk(os.path.join(OUT, fn + '.lnk'), hdr, ents)
print('untranslated JP strings:', len(missing))

# fonts
chars = sorted(set(ks_hangul()) | {c for c in used if 0xAC00 <= ord(c) <= 0xD7A3 or 0x3131 <= ord(c) <= 0x318E})
hdr, ents = read_lnk(os.path.join(SRC, 'common.lnk'))
for tn, (tx, ttf) in FONTS.items():
    a, b, n, _ = build_tnf_inplace(ents[tn], ents[tx], chars, ttf)
    ents[tn] = a; ents[tx] = b
    print('font', tn, 'added', n)
apply_images('common', ents)
write_lnk(os.path.join(OUT, 'common.lnk'), hdr, ents)
print('done')
