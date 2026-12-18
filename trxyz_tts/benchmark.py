import time
import tempfile
from pathlib import Path
from .engine import EmaEngine
from .quality import check_wav

def benchmark(device="auto",fast=False):
    engine=EmaEngine(device,fast)
    t=time.perf_counter();engine.warmup();cold=time.perf_counter()-t
    samples=["Mevcut Durum: Arkaplan: Siyah.","Bugün 10 Aralık. OCR ve TV için yeni ayarlar."]
    report={"device_requested":device,"warmup_s":cold,"samples":[]}
    try:
        import torch
        report["cuda_available"]=torch.cuda.is_available()
        if torch.cuda.is_available():
            report["gpu"]=torch.cuda.get_device_name()
    except ImportError:pass
    with tempfile.TemporaryDirectory() as folder:
        for i,text in enumerate(samples):
            path=Path(folder)/f"{i}.wav"
            t=time.perf_counter();engine.save(text,path);elapsed=time.perf_counter()-t
            wav=check_wav(path)
            stream=engine.stream(text)
            t=time.perf_counter()
            try:next(stream);first=time.perf_counter()-t
            finally:stream.close()
            report["samples"].append({**wav,"synthesis_s":elapsed,"first_chunk_s":first})
    try:
        import psutil,os
        report["rss_bytes"]=psutil.Process(os.getpid()).memory_info().rss
    except ImportError:pass
    return report
