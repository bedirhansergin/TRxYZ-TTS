"""Compare current thread only, restore original CPU sets after each trial."""
import ctypes,time,json,statistics,sys
from ctypes import wintypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.cpu_sets import topology
from normalizer_tr import Normalizer
k=ctypes.WinDLL("kernel32",use_last_error=True)
k.GetCurrentThread.restype=wintypes.HANDLE
thread=k.GetCurrentThread()
setfn=k.SetThreadSelectedCpuSets
setfn.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG),wintypes.ULONG];setfn.restype=wintypes.BOOL
getfn=k.GetThreadSelectedCpuSets
getfn.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG),wintypes.ULONG,ctypes.POINTER(wintypes.ULONG)];getfn.restype=wintypes.BOOL
size=wintypes.ULONG();getfn(thread,None,0,ctypes.byref(size))
old=(wintypes.ULONG*size.value)()
if size.value and not getfn(thread,old,size.value,ctypes.byref(size)):raise ctypes.WinError(ctypes.get_last_error())
def select(ids):
    a=(wintypes.ULONG*len(ids))(*ids)
    if not setfn(thread,a if ids else None,len(ids)):raise ctypes.WinError(ctypes.get_last_error())
rows=topology();classes=sorted(set(r["efficiency"] for r in rows))
n=Normalizer();texts=["Bugün 11.12.2026 saat 21:30, yüzde 30.","OCR ve TV için yeni ayarlar.","12.5 GB bellek ve 5 dosya."]
def trial():
    t=time.perf_counter()
    for _ in range(80):
        for x in texts:n.normalize(x,ambiguity_policy="fallback")
    return (time.perf_counter()-t)*1000
out=[]
try:
    trial()
    for c in classes:
        ids=[r["id"] for r in rows if r["efficiency"]==c]
        select(ids);times=[trial() for _ in range(3)]
        out.append({"efficiency_class":c,"logical_threads":len(ids),"median_ms":statistics.median(times),"samples_per_trial":240})
finally:select(list(old))
print(json.dumps({"measurements":out,"restored":True,"scope":"current test thread, not system-wide affinity"},indent=2))
