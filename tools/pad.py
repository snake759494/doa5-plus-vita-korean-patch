"""Inject Vita pad buttons by writing into the game's SceCtrlData buffers in Vita3K memory."""
import sys, os, time, struct, re
sys.path.insert(0, os.path.dirname(__file__))
import mem, emu

BTN = {'select': 1, 'start': 8, 'up': 0x10, 'right': 0x20, 'down': 0x40, 'left': 0x80, 'l': 0x100, 'r': 0x200,
       'triangle': 0x1000, 'circle': 0x2000, 'cross': 0x4000, 'square': 0x8000}
CACHE = os.path.join(os.path.dirname(__file__), '..', 'pad.addr')


def find(h):
    def scan():
        res = {}
        for b, s in mem.regions(h):
            d = mem.read(h, b, s)
            if not d: continue
            for m in re.finditer(rb'\x00\x00\x00\x00[\x7f\x80]{4}', d):
                o = m.start()
                if o >= 8: res[b + o - 8] = d[o - 8:o]
        return res
    a = scan(); time.sleep(0.3); b = scan()
    return sorted(x for x in a if x in b and a[x] != b[x])


def addrs(h):
    pid = int(open(emu.PIDFILE).read())
    if os.path.exists(CACHE):
        p, *ad = open(CACHE).read().split()
        if int(p) == pid: return [int(x, 16) for x in ad]
    ad = find(h)
    open(CACHE, 'w').write(' '.join([str(pid)] + [hex(x) for x in ad]))
    return ad


def press(names, dur=0.15, after=0.5):
    pid = int(open(emu.PIDFILE).read()); h = mem.open_proc(pid)
    ad = [0x4818c5d1c]
    v = 0
    for n in names.split('+'): v |= BTN[n]
    data = struct.pack('<I', v)
    for a in ad: mem.write(h, a, data)
    time.sleep(dur)
    for a in ad: mem.write(h, a, struct.pack('<I', 0))
    time.sleep(after)


if __name__ == '__main__':
    for k in sys.argv[1:]:
        if k.startswith('w'): time.sleep(float(k[1:]))
        elif '*' in k: n, c = k.split('*'); [press(n) for _ in range(int(c))]
        else: press(k)
