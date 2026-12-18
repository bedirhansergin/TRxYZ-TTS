import sys,json,gc
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from trxyz_tts.litert import LiteRTEngine
bundle=Path(sys.argv[1])
texts=["Merhaba.", "OCR ve TV için yeni ayarlar.", "Chrome sayfasında uzun bir metni okuyoruz. Bugün saat yirmi bir otuz. Metin bitince diğer başlığa geçiyoruz."]
old=LiteRTEngine(bundle,cache_limit=1)
refs=[np.concatenate(list(old.stream(t))) for t in texts]
del old;gc.collect()
new=LiteRTEngine(bundle,cache_limit=1,compact_windows=True)
rows=[]
for t,ref in zip(texts,refs):
    actual=np.concatenate(list(new.stream(t)))
    if actual.shape!=ref.shape or not np.isfinite(actual).all():raise RuntimeError("Invalid audio")
    err=np.linalg.norm(actual-ref)
    snr=float(20*np.log10(max(np.linalg.norm(ref),1e-12)/max(err,1e-12)))
    if snr<35:raise RuntimeError("Compact window parity below 35 dB")
    rows.append({"chars":len(t),"seconds":len(ref)/48000,"snr_db":snr,"max_abs":float(np.max(np.abs(actual-ref)))})
print(json.dumps(rows,indent=2),flush=True)
