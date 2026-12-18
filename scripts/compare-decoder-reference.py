import argparse,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from trxyz_tts.onnx_experiment import make_session,compare
p=argparse.ArgumentParser()
p.add_argument("--model",required=True);p.add_argument("--feeds",required=True);p.add_argument("--reference",required=True)
p.add_argument("--device",choices=["cpu","cuda"],default="cpu")
a=p.parse_args()
if a.device=="cuda":
    # Load CUDA 13/cuDNN libraries from the existing compatible torch runtime.
    import torch
    if not torch.cuda.is_available():raise RuntimeError("CUDA unavailable")
    import onnxruntime as ort
    if hasattr(ort,"preload_dlls"):ort.preload_dlls()
with np.load(a.feeds,allow_pickle=False) as f:feeds=dict(f)
with np.load(a.reference,allow_pickle=False) as f:ref=f["audio"]
s=make_session(a.model,a.device)
actual=s.run(["audio"],feeds)[0]
if actual.shape!=ref.shape or not np.isfinite(actual).all():raise ValueError("Invalid output")
error=float(np.linalg.norm(actual-ref))
signal=float(np.linalg.norm(ref))
snr=float(20*np.log10(max(signal,1e-20)/max(error,1e-20)))
if snr<30:raise ValueError("Decoder parity below 30 dB")
r=compare(s,feeds,a.device,30,5)
r.update({"scope":"actual EMA decoder only, real text-derived latent; not complete TTS","snr_db_vs_pytorch":snr,"max_abs_vs_pytorch":float(np.max(np.abs(actual-ref))),"output_shape":list(actual.shape)})
print(json.dumps(r,indent=2))
