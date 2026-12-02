import ctypes,ctypes.wintypes as W,sys,os
from PIL import ImageGrab
u=ctypes.windll.user32
pid=int(open(os.path.join(os.path.dirname(__file__),'..','emu.pid')).read())
P=ctypes.WINFUNCTYPE(ctypes.c_bool,W.HWND,W.LPARAM); ws=[]
def cb(h,l):
  p=W.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(p))
  if p.value==pid and u.IsWindowVisible(h):
    b=ctypes.create_unicode_buffer(200);u.GetWindowTextW(h,b,200);ws.append((h,b.value))
  return True
u.EnumWindows(P(cb),0)
for h,t in ws:
  if t=='Update Available': u.PostMessageW(h,0x10,0,0)
g=[h for h,t in ws if 'PCSG00167' in t][0]
u.SetWindowPos(g,-1,0,0,0,0,3)
import time; time.sleep(0.3)
pt=W.POINT(0,0); u.ClientToScreen(g,ctypes.byref(pt)); r=W.RECT(); u.GetClientRect(g,ctypes.byref(r))
ImageGrab.grab((pt.x,pt.y,pt.x+r.right,pt.y+r.bottom),all_screens=True).resize((960,544)).save(sys.argv[1])
