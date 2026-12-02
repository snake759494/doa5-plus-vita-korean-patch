"""Rebuild tr/all.json (id -> Japanese source string) and tr/jfiles.json from the original .lnk files.
The repository ships only Korean text keyed by these ids; run this once against your own decrypted dump."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from lang import read_lnk, parse_lang

W = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(W, 'orig')

jf = json.load(open(os.path.join(W, 'text', 'jfiles.json')))  # (file, entry) of the Japanese LANG blocks (shipped, no text)
out = []; seen = set(); cache = {}
for f, i in jf:
    if f not in cache: cache[f] = read_lnk(os.path.join(SRC, f + '.lnk'))[1]
    for sp in parse_lang(cache[f][i])[0]:
        for s in sp:
            if s and s not in seen:
                seen.add(s); out.append({'id': len(out), 'f': f[:3] + ':' + str(i), 'jp': s})
os.makedirs(os.path.join(W, 'work'), exist_ok=True)
json.dump(out, open(os.path.join(W, 'work', 'all.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('strings', len(out))
