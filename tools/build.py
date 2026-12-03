"""Build Korean DOA5+ files into work/build/PCSG00167."""
import sys, os, json, glob, re, struct
sys.path.insert(0, os.path.dirname(__file__))
from lang import read_lnk, write_lnk, parse_lang, build_lang_fixed as build_lang  # keep string offsets (game refers to some by offset)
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
ko['187'] = '한국어/일본어'  # must fit the 日本語 slot (game reads it by offset)
jp2ko = {}
for o in allj:
    k = ko.get(str(o['id']))
    if k is not None:
        jp2ko[o['jp']] = k
print('translations', len(jp2ko), '/', len(allj))
import en2ko as _e2k
en2ko, ENS = _e2k.build(jp2ko.get)
en2ko.update(json.load(open(os.path.join(W, 'text', 'en_fix.json'), encoding='utf-8')))
ENV = set()
for _fn, _l in ENS.items():
    _e = read_lnk(os.path.join(SRC, _fn + '.lnk'))[1]
    for _i in _l: ENV.update(s for c in parse_lang(_e[_i]) for sp in c for s in sp if s)
ENV |= set(en2ko)
print('en2ko', len(en2ko))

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
        f = {'pc': 'patch_02_catalog', 'sc': 'sprite_common', 'si': 'sprite_ingame', 'coX': 'common', 'rtX': 'rtm_common', 'pcp': 'patch_cross_play'}[pre]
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


import lang as _L
# story speaker names (index 158-181 of the story strings) are referenced by byte offset from scene data
NAMEPIN = {(f, i): set(range(158, 182)) for f, l in (('message', (0, 89, 95, 704, 720, 940, 1287)),
           ('patch_02_title_update', (3, 8, 9, 10, 20, 23, 33))) for i in l}
jfiles = json.load(open(os.path.join(W, 'text', 'jfiles.json')))
missing = set(); used = set()
for fn in ('message', 'patch_02_title_update', 'patch_02_catalog'):
    _L.COMPACT_ONLY = fn == 'patch_02_catalog'  # keeps it below the original size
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
        _L.MUST = NAMEPIN.get((fn, i))
        ents[i] = build_lang(ents[i], new)
        _L.MUST = None
    # English language blocks -> Korean too (game uses them when the language resolves to English)
    jset = {i for f, i in jfiles if f == fn}; nen = 0
    for i, x in enumerate(ents):
        if x[:4] != b'LANG' or i in jset: continue
        cats = parse_lang(x)
        flat = [s for c in cats for sp in c for s in sp if s]
        if not flat: continue
        if i not in ENS[fn] and sum(s in ENV for s in flat) / len(flat) < 0.95: continue
        _L.MUST = NAMEPIN.get((fn, i))
        ents[i] = build_lang(x, [[[en2ko.get(s, s) if s else s for s in sp] for sp in c] for c in cats]); nen += 1
        _L.MUST = None
    print(' en blocks', fn, nen)
    apply_images(fn, ents)
    write_lnk(os.path.join(OUT, fn + '.lnk'), hdr, ents)
    print('wrote', fn)
for fn in ('sprite_common', 'sprite_ingame', 'rtm_common'):
    hdr, ents = read_lnk(os.path.join(SRC, fn + '.lnk'))
    apply_images(fn, ents)
    write_lnk(os.path.join(OUT, fn + '.lnk'), hdr, ents)
_L.COMPACT_ONLY = False
# v1.01 update file (patch_cross_play.lnk): new cross-play/catalog strings + images
if os.path.exists(os.path.join(SRC, 'patch_cross_play.lnk')):
    from en2ko import isen
    p101 = json.load(open(os.path.join(W, 'text', 'p101.json'), encoding='utf-8'))
    hdr, ents = read_lnk(os.path.join(SRC, 'patch_cross_play.lnk'))
    flat = lambda x: [t for c in parse_lang(x) for sp in c for t in sp]
    shape = lambda x: [[len(sp) for sp in c] for c in parse_lang(x)]
    L = [i for i, x in enumerate(ents) if x[:4] == b'LANG']
    import en2ko as _E
    PN = _E.names('patch_cross_play')
    isenname = lambda k: re.match(r'^/D.._[A-Z]1', PN[k])
    JL = [j for j in L if re.search('[぀-ヿ]', ''.join(t for t in flat(ents[j]) if t)) and not isenname(j)]
    for j in JL:
        fj = flat(ents[j])
        kos = []
        for t in fj:
            k = p101.get(t, jp2ko.get(t)) if t else t
            if t and k is None and re.search('[぀-ヿ一-鿿]', t): missing.add(t)
            kos.append(t if k is None else k)
        used.update(''.join(t for t in kos if t))
        tgt = [j] + [k for k in L if k != j and shape(ents[k]) == shape(ents[j]) and isenname(k)]
        for k in tgt:
            it = iter(kos); cats = parse_lang(ents[k])
            ents[k] = build_lang(ents[k], [[[next(it) for _ in sp] for sp in c] for c in cats])
        print(' p101 block', j, '->', tgt)
    apply_images('patch_cross_play', ents)
    write_lnk(os.path.join(OUT, 'patch_cross_play.lnk'), hdr, ents)
print('untranslated JP strings:', len(missing), sorted(missing)[:10])

# fonts
chars = sorted(set(ks_hangul()) | {c for c in used if 0xAC00 <= ord(c) <= 0xD7A3 or 0x3131 <= ord(c) <= 0x318E})
hdr, ents = read_lnk(os.path.join(SRC, 'common.lnk'))
for tn, (tx, ttf) in FONTS.items():
    a, b, n, _ = build_tnf_inplace(ents[tn], ents[tx], chars, ttf)
    ents[tn] = a; ents[tx] = b
    print('font', tn, 'added', n)
apply_images('common', ents)
write_lnk(os.path.join(OUT, 'common.lnk'), hdr, ents)
print("strpack layout", _L.STATS)
for g, t in _L.GROWN: print("TOO BIG", g, t)
for fn in ('message', 'patch_02_title_update', 'patch_02_catalog', 'patch_cross_play', 'common', 'sprite_common', 'sprite_ingame', 'rtm_common'):
    a, b = (read_lnk(os.path.join(d, fn + '.lnk'))[1] for d in (SRC, OUT))
    bad = [i for i, (x, y) in enumerate(zip(a, b)) if len(y) > len(x)]
    assert not bad, ('entries larger than the original', fn, bad)
print('done')
