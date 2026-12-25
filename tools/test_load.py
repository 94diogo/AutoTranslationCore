"""Onda 0, item 2: does Windows give one instance when two mods load TranslationCore.dll from the same path?

Modes:
  python test_load.py same        -> two loads of the same path in ONE process (what the game does: all mods run in SKSE)
  python test_load.py child <tag> -> one process: load the DLL, load the en-pt model, hold it, report private memory
  python test_load.py procs       -> start two child processes at the same time and compare their private memory

Uses a copy of the shipped engine (scratchpad\\onda0\\engine), never the game's Data folder.
"""
import ctypes, json, os, subprocess, sys, time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
DLL = os.path.join(HERE, "engine", "mcmat_translator.dll")
MODEL = os.path.join(HERE, "engine", "models", "en-pt")
PATH = DLL

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.FreeLibrary.argtypes = [wintypes.HMODULE]
kernel32.GetCurrentProcess.restype = wintypes.HANDLE
psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
psapi.GetProcessMemoryInfo.restype = wintypes.BOOL


class PMC_EX(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t)]


def mem():
    c = PMC_EX()
    c.cb = ctypes.sizeof(c)
    psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return {"working_set_mb": round(c.WorkingSetSize / 2**20, 1), "private_mb": round(c.PrivateUsage / 2**20, 1)}


def api(lib):
    lib.mcmat_load.restype = ctypes.c_void_p
    lib.mcmat_load.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                               ctypes.c_char_p, ctypes.c_int]
    lib.mcmat_unload.argtypes = [ctypes.c_void_p]
    lib.mcmat_version.restype = ctypes.c_char_p
    return lib


def load_model(lib):
    err = ctypes.create_string_buffer(512)
    m = lib.mcmat_load(os.path.join(MODEL, "model.bin").encode(), os.path.join(MODEL, "vocab.src.spm").encode(),
                       os.path.join(MODEL, "vocab.trg.spm").encode(), None, err, 512)
    if not m:
        raise SystemExit("mcmat_load failed: " + err.value.decode(errors="replace"))
    return m


def same_process():
    out = {}
    out["start"] = mem()
    a = api(ctypes.WinDLL(PATH))
    out["after_load_dll_1"] = mem()
    b = api(ctypes.WinDLL(PATH))
    out["after_load_dll_2"] = mem()
    out["same_module_handle"] = (a._handle == b._handle)
    out["module_handle"] = hex(a._handle)
    out["GetModuleHandle_path"] = hex(kernel32.GetModuleHandleW(PATH) or 0)
    m1 = load_model(a)
    out["after_model_1"] = mem()
    m2 = load_model(b)
    out["after_model_2_same_dll_other_handle"] = mem()
    out["model_pointers_differ"] = (m1 != m2)
    # Reference count: one FreeLibrary must leave the DLL loaded (the other handle still holds it).
    kernel32.FreeLibrary(wintypes.HMODULE(a._handle))
    out["still_loaded_after_one_FreeLibrary"] = bool(kernel32.GetModuleHandleW(PATH))
    a.mcmat_unload(ctypes.c_void_p(m1))
    b.mcmat_unload(ctypes.c_void_p(m2))
    out["after_unload_both"] = mem()
    print(json.dumps(out, indent=2))


def child(tag):
    lib = api(ctypes.WinDLL(PATH))
    m = load_model(lib)
    time.sleep(1.0)  # give the other child time to load too
    info = {"tag": tag, "dll_version": lib.mcmat_version().decode(), "loaded": mem()}
    print(json.dumps(info))
    sys.stdout.flush()
    time.sleep(3.0)  # hold the model while the parent reads the numbers
    lib.mcmat_unload(ctypes.c_void_p(m))


def procs():
    cmd = [sys.executable, os.path.abspath(__file__)]
    p1 = subprocess.Popen(cmd + ["child", "A"], stdout=subprocess.PIPE, text=True)
    p2 = subprocess.Popen(cmd + ["child", "B"], stdout=subprocess.PIPE, text=True)
    o1, _ = p1.communicate()
    o2, _ = p2.communicate()
    print(o1.strip())
    print(o2.strip())


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "same"
    if mode == "same":
        same_process()
    elif mode == "child":
        child(sys.argv[2])
    elif mode == "procs":
        procs()


