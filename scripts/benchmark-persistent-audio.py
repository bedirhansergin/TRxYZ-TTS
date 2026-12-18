"""Compare actual device reuse on harmless synthetic EMA utterances."""
import sys,time,json,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.audio_sink import PersistentAudio
from trxyz_tts.engine import EmaEngine
import numpy as np
e=EmaEngine("cuda",graph_mode="bounded");e.warmup()
text="Ses motoru hazır."
for a in e.stream(text):pass
s=PersistentAudio()
rows=[]
try:
    for _ in range(5):
        start=time.perf_counter();g=s.begin(start)
        for a in e.stream(text):
            if not s.push(g,a,e.sample_rate):raise RuntimeError("push cancelled")
        if not s.finish(g):raise RuntimeError("finish cancelled")
        rows.append(s.metrics()["first_callback_ms"])
    if s.opens!=1:raise RuntimeError("device reopened")
    r=s.metrics()
    r.update({"reads":len(rows),"first_callback_ms_all":rows,"p50_ms":float(np.percentile(rows,50)),"p95_ms":float(np.percentile(rows,95)),"p99_ms":float(np.percentile(rows,99)),"scope":"request to callback containing first PCM; not physical sound or global keyboard hook"})
    print(json.dumps(r,indent=2),flush=True)
finally:s.close()
