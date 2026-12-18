"""Capture a decoder input from a fixed, non-personal test sentence."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from trxyz_tts.litert import LiteRTEngine
folder=Path(sys.argv[1]); output=Path(sys.argv[2])
if output.exists():raise FileExistsError(output)
engine=LiteRTEngine(folder,cache_limit=1)
model=engine.warmup()
original=model.graph
capture={}
def graph(kind,signature):
    fn=original(kind,signature)
    def run(**kwargs):
        if kind=="decoder" and not capture:
            n=int(np.sum(kwargs["m0"]))
            capture["z"]=np.ascontiguousarray(kwargs["z"][:,:,:n],dtype=np.float32)
        return fn(**kwargs)
    return run
model.graph=graph
text="Merhaba, bugun yeni ses motorunu test ediyoruz.".replace("bugun","bug\u00fcn")
a=np.concatenate(list(engine.stream(text)))
if not capture or not len(a) or not np.isfinite(a).all() or np.max(np.abs(a))<=0:
    raise RuntimeError("Invalid capture or audio")
# Independent baseline using the original, pinned host graph cache.
del model,engine,original
import gc;gc.collect()
baseline=LiteRTEngine(folder,shared=False)
b=np.concatenate(list(baseline.stream(text)))
np.testing.assert_allclose(a,b,rtol=1e-5,atol=1e-6)
output.parent.mkdir(parents=True,exist_ok=True)
np.savez(output,**capture)
print({"frames":capture["z"].shape[-1],"audio_samples":len(a),"peak":float(np.max(np.abs(a))),"cache_parity_max_abs":float(np.max(np.abs(a-b))),"finite":True})
