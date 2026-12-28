import ctypes, os, shutil

def system_status() -> dict:
    disk = shutil.disk_usage(os.path.abspath(os.sep))
    out = {"disk_free_gb": round(disk.free / 1e9, 1), "ram_used_percent": None}
    if os.name == "nt":
        class Mem(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong),
                        *[(f"f{i}", ctypes.c_ulonglong) for i in range(7)]]
        m = Mem(length=ctypes.sizeof(Mem))
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            out["ram_used_percent"] = m.load
    return out
