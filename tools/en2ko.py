"""Build tr/en2ko.json: English string -> Korean, from JP/EN language-block pairs (names in .bin) + translations."""
import sys, os, re, json, struct, collections
sys.path.insert(0, os.path.dirname(__file__))
from lang import read_lnk, parse_lang
W = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
MANUAL = {'message': {4: 1016, 500: 1059, 557: 1152, 593: 84, 969: 435, 1242: 1027, 1290: 11, 1055: 815}}

def names(fn):
    d = open(os.path.join(W, 'orig', fn + '.bin'), 'rb').read()
    n = struct.unpack_from('<I', d, 8)[0]; r = {}
    for i in range(1, n + 1):
        idx, o, _ = struct.unpack_from('<3I', d, 0x20 + i * 12)
        r[idx] = d[o:d.index(b'\0', o)].decode('latin1')
    return r

def pairs(fn, e, js, sig, txt):
    N = names(fn); byp = collections.defaultdict(list)
    for i in sig: byp[N[i].split('{')[0]].append(i)
    res = dict(MANUAL.get(fn, {}))
    for j in js:
        if j in res: continue
        m = re.match(r'^/D(.)(.)(.*)(.)_(.*)$', N[j].split('{')[0]); c = set()
        if m:
            a, d, mid, L, rest = m.groups()
            for X in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ':
                for Y in (rest + '21', rest + '2', '10' + rest, '1' + rest + '0', rest + '1', rest + '10', '1' + rest):
                    for k in byp.get('/D' + a + X + mid + '_' + chr(ord(L) + 1) + Y, []):
                        if sig[k] == sig[j] and k != j: c.add(k)
        if len(c) == 1: res[j] = c.pop(); continue
        # fallback: every same-shape English-looking block has identical text -> any of them
        cs = [k for k in sig if k not in js and sig[k] == sig[j] and txt[k] and isen(txt[k])]
        if cs and all(txt[k] == txt[cs[0]] for k in cs): res[j] = cs[0]
    return res

def isen(t):
    s = ' '.join(x for x in t if x)
    return bool(re.search('[A-Za-z]', s)) and not re.search('[぀-ヿ一-鿿À-ÿ¿¡]', s) and not re.search(r'Provoca|Spott|Burla|Pas de|Paso|SIEG|VICTO|VITTO', s)

def build(ko_of):
    """ko_of(jp_string)->korean or None. Returns (en2ko dict, {fn:[en entry idx]})."""
    J = json.load(open(os.path.join(W, 'text', 'jfiles.json')))
    votes = collections.defaultdict(collections.Counter); ens = {}
    for fn in ('message', 'patch_02_title_update', 'patch_02_catalog'):
        _, e = read_lnk(os.path.join(W, 'orig', fn + '.lnk'))
        txt = {}; sig = {}
        for i, x in enumerate(e):
            if x[:4] != b'LANG': continue
            c = parse_lang(x); sig[i] = tuple(tuple(len(sp) for sp in cat) for cat in c)
            txt[i] = [t for cat in c for sp in cat for t in sp]
        js = [i for f, i in J if f == fn]
        P = pairs(fn, e, js, sig, txt); ens[fn] = sorted(set(P.values()))
        for j, k in P.items():
            for a, b in zip(txt[j], txt[k]):
                if not a or not b: continue
                kk = ko_of(a)
                if kk is not None and not re.search('[぀-ヿ一-鿿]', b): votes[b][kk] += 1
    return {b: c.most_common(1)[0][0] for b, c in votes.items()}, ens

