"""Read/write Vita3K process memory (to inject pad state)."""
import ctypes, ctypes.wintypes as W, struct, re, os, sys
k = ctypes.windll.kernel32
PROCESS_ALL = 0x1F0FFF


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p), ('AllocationProtect', W.DWORD),
                ('PartitionId', W.WORD), ('RegionSize', ctypes.c_size_t), ('State', W.DWORD), ('Protect', W.DWORD), ('Type', W.DWORD)]


def open_proc(pid):
    return k.OpenProcess(PROCESS_ALL, False, pid)


def regions(h):
    addr = 0; m = MBI()
    while k.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.BaseAddress or 0
        if m.State == 0x1000 and m.Protect in (0x04, 0x40) and m.Type in (0x20000, 0x40000):
            yield base, m.RegionSize
        addr = base + m.RegionSize
        if addr >= 0x7FFFFFFFFFFF: break


def read(h, a, n):
    b = ctypes.create_string_buffer(n); r = ctypes.c_size_t()
    if not k.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(r)): return None
    return b.raw[:r.value]


def write(h, a, data):
    r = ctypes.c_size_t()
    return k.WriteProcessMemory(h, ctypes.c_void_p(a), data, len(data), ctypes.byref(r))
