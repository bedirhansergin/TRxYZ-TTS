"""Real native EMA full-pipeline GPU comparison with identical texts/seeds."""
import argparse,json,sys,time,statistics,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import torch
from ema_lightning import EMA
from trxyz_tts.gpu_graphs import configure
from trxyz_tts.frontend import prepare_ema_text
p=argparse.ArgumentParser()
p.add_argument("--trials",type=int,default=2)
p.add_argument("--out",required=True)
p.add_argument("--budget",type=int,default=1024)
p.add_argument("--extended",action="store_true")
a=p.parse_args()
if not torch.cuda.is_available():raise RuntimeError("CUDA required")
torch.set_num_threads(4)
torch.backends.cudnn.benchmark=False
samples=[
"Merhaba.",
"OCR ve TV için yeni ayarlar: yüzde otuz.",
"Mevcut durum: Arkaplan siyah. Bugün 11 Aralık 2026, saat 21:30.",
"Chrome sayfasındaki başlıkları, bağlantıları ve tabloları sırayla seslendiriyorum. Bu metin, uzun cümleleri ve noktalama işaretlerini denemek için hazırlanmıştır.",
"Bu bir uzun metin denemesidir. "*12+"Son cümle tamamlandı."
]
if a.extended:
    samples += ["Dosya 123, tarih 11.12.2026; CPU ve GPU i?in yeni ayarlar.", "Ekrandaki metinleri kesintisiz ve do?ru ?ekilde okuyal?m. "*20+"Son."]
samples=[prepare_ema_text(t) for t in samples]
model=EMA(device="cuda")
configure(model,"eager")
def timed(text,seed):
    start=time.perf_counter()
    stream=model.stream(text,seed=seed)
    try:
        first=next(stream);first_ms=(time.perf_counter()-start)*1000
        audio=np.concatenate([first,*stream])
    finally:stream.close()
    torch.cuda.synchronize()
    if not len(audio) or not np.isfinite(audio).all() or np.max(np.abs(audio))<1e-6:raise RuntimeError("Invalid audio")
    return audio,first_ms,(time.perf_counter()-start)*1000
def score(ref,audio):
    if ref.shape!=audio.shape:raise RuntimeError("Audio length changed")
    e=np.linalg.norm(ref-audio);s=np.linalg.norm(ref)
    snr=float(20*np.log10(max(s,1e-12)/max(e,1e-12)))
    if snr<30:raise RuntimeError("Audio parity below 30 dB: "+str(snr))
    return snr
def mem():
    return {"allocated":torch.cuda.memory_allocated()/1048576,"reserved":torch.cuda.memory_reserved()/1048576,"peak_allocated":torch.cuda.max_memory_allocated()/1048576,"peak_reserved":torch.cuda.max_memory_reserved()/1048576}
torch.cuda.reset_peak_memory_stats()
references=[]
for i,text in enumerate(samples):
    ref,_,_=timed(text,i+20);references.append(ref)
base_rows=[]
for j in range(a.trials):
    for i,text in enumerate(samples):
        audio,first,total=timed(text,i+20);score(references[i],audio)
        base_rows.append([i,first,total])
baseline_mem=mem()
torch.cuda.empty_cache()
torch.cuda.reset_peak_memory_stats()
configure(model,"bounded",budget_mib=a.budget)
bank=model._engine.graphs
start=time.perf_counter()
for i,text in enumerate(samples):
    audio,_,_=timed(text,i+20);score(references[i],audio)
prepare_s=time.perf_counter()-start
rows=[];scores=[]
for j in range(a.trials):
    for i,text in enumerate(samples):
        audio,first,total=timed(text,i+20);scores.append(score(references[i],audio));rows.append([i,first,total])
# Cancellation and recovery with real engine; no audio device required here.
stream=model.stream(samples[-1],seed=33);next(stream)
start=time.perf_counter();stream.close();cancel_ms=(time.perf_counter()-start)*1000
recovered,_,_=timed(samples[0],20);score(references[0],recovered)
report={"samples":len(samples),"trials":a.trials,"audio_seconds":[len(x)/48000 for x in references],"eager_first_ms":statistics.median(x[1] for x in base_rows),"graph_first_ms":statistics.median(x[1] for x in rows),"eager_total_ms":statistics.median(x[2] for x in base_rows),"graph_total_ms":statistics.median(x[2] for x in rows),"per_text":[{"chars":len(text),"eager_first_ms":statistics.median(x[1] for x in base_rows if x[0]==i),"graph_first_ms":statistics.median(x[1] for x in rows if x[0]==i),"eager_total_ms":statistics.median(x[2] for x in base_rows if x[0]==i),"graph_total_ms":statistics.median(x[2] for x in rows if x[0]==i)} for i,text in enumerate(samples)],"min_snr_db":min(scores),"prewarm_s":prepare_s,"baseline_vram_mib":baseline_mem,"graph_vram_mib":mem(),"graph_bank":bank.snapshot(),"cancel_close_ms":cancel_ms,"recovery":True}
Path(a.out).write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report,indent=2),flush=True)
