import sys,os,time; sys.path.insert(0,os.path.dirname(__file__)); import pad,emu
out=sys.argv[1]
for k in sys.argv[2:]:
    if k.startswith('w'): time.sleep(float(k[1:]))
    elif '*' in k:
        n,c=k.split('*')
        for _ in range(int(c)): pad.press(n,0.1,0.4)
    else: pad.press(k,0.1,0.8)
emu.shot(out)
