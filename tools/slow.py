import sys,os,time; sys.path.insert(0,os.path.dirname(__file__)); import pad,emu
out=sys.argv[1]
for k in sys.argv[2:]:
    if k.startswith('w'): time.sleep(float(k[1:]))
    elif '*' in k:
        n,c=k.split('*')
        for _ in range(int(c)): pad.press(n,1.2,3.0)
    else: pad.press(k,1.2,3.0)
for i in range(3):
    if emu.shot(out): break
    time.sleep(3)
