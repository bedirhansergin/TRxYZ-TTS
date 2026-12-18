import sys,time,json,threading,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import argparse,os
try:
    import psutil
except ImportError:
    psutil=None
from statistics import median
from trxyz_tts.quality import check_wav
p=argparse.ArgumentParser()
p.add_argument("--engine",choices=["ema","litert"],required=True)
p.add_argument("--bundle")
p.add_argument("--device",default="cpu")
p.add_argument("--trials",type=int,default=3)
p.add_argument("--threads",type=int,default=4)
p.add_argument("--legacy-cache",action="store_true")
p.add_argument("--cache-limit",type=int,choices=range(1,5),default=4)
p.add_argument("--compact-windows",action="store_true")
a=p.parse_args()
if a.trials<1:p.error("Positive trials required")
samples=["Merhaba, bu ses bilgisayarınızda üretiliyor.","OCR ve TV için yeni ayarlar. Bugün 11 Aralık 2026.","Mevcut durum: Arkaplan siyah. Ses seviyesi yüzde otuz."]
def rss():
    if os.name=="nt":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[("cb",wintypes.DWORD),("PageFaultCount",wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ("PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage","QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
        c=Counters();c.cb=ctypes.sizeof(c)
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi=ctypes.WinDLL("psapi",use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(c),c.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return c.WorkingSetSize,c.PeakWorkingSetSize
    if psutil is None:raise RuntimeError("Install psutil for non-Windows measurements")
    return psutil.Process().memory_info().rss,0
base,_=rss();peak=[base];stop=threading.Event()
def monitor():
    while not stop.wait(.01):peak[0]=max(peak[0],rss()[0])
t=threading.Thread(target=monitor,daemon=True);t.start()
try:
    start=time.perf_counter()
    if a.engine=="ema":
        from trxyz_tts.engine import EmaEngine
        import torch
        torch.set_num_threads(a.threads)
        engine=EmaEngine(a.device)
    else:
        if not a.bundle:p.error("Provide --bundle")
        from trxyz_tts.litert import LiteRTEngine
        engine=LiteRTEngine(a.bundle,threads=a.threads,shared=not a.legacy_cache,cache_limit=a.cache_limit,compact_windows=a.compact_windows)
    engine.warmup()
    load=time.perf_counter()-start
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"out.wav"
        cold=time.perf_counter();engine.save(samples[0],path);cold=time.perf_counter()-cold;check_wav(path)
        timings=[];first=[];duration=[]
        for _ in range(a.trials):
            for text in samples:
                start=time.perf_counter();engine.save(text,path);timings.append(time.perf_counter()-start)
                duration.append(check_wav(path)["seconds"])
                stream=engine.stream(text);start=time.perf_counter()
                try:next(stream);first.append(time.perf_counter()-start)
                finally:stream.close()
    report={"engine":a.engine,"device":a.device,"samples":len(timings),"threads":a.threads,"compact_windows":a.compact_windows,"cache":("legacy" if a.legacy_cache else f"shared-{a.cache_limit}") if a.engine=="litert" else "not applicable","load_s":load,"first_wav_s":cold,"median_wav_ms":median(timings)*1000,"median_first_yield_ms":median(first)*1000,"median_audio_seconds":median(duration),"base_rss_mib":base/1048576,"peak_rss_mib":max(peak[0],rss()[1])/1048576,"end_rss_mib":rss()[0]/1048576,"torch_loaded":any(k=="torch" or k.startswith("torch.") for k in sys.modules),"note":"First yield is actual adapter output, not upstream first decoder window; no listening or ASR quality claim."}
    print(json.dumps(report,indent=2),flush=True)
finally:
    stop.set();t.join()
