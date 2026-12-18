"""Decoder-only comparison, actual EMA weights and text-derived latent."""
import sys,json,time,statistics,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import torch,numpy as np
from ema_lightning.decoder import load_decoder
p=argparse.ArgumentParser();p.add_argument("--weights",required=True);p.add_argument("--feeds",required=True);p.add_argument("--trials",type=int,default=20);a=p.parse_args()
with np.load(a.feeds,allow_pickle=False) as f:z=torch.from_numpy(f["z"]).to("cuda")
m=load_decoder(a.weights,"cuda")
def call(dtype):
    with torch.inference_mode(),torch.autocast("cuda",dtype=dtype or torch.float16,enabled=dtype is not None):
        return m(z).float()
ref=call(None);torch.cuda.synchronize()
rows=[]
for name,dtype in [("fp32",None),("fp16",torch.float16),("bf16",torch.bfloat16)]:
    try:
        y=call(dtype);torch.cuda.synchronize()
        if not torch.isfinite(y).all() or y.shape!=ref.shape:raise ValueError("Invalid audio")
        snr=20*torch.log10(ref.norm().clamp(min=1e-12)/(ref-y).norm().clamp(min=1e-12))
        for _ in range(3):call(dtype)
        torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
        times=[]
        for _ in range(a.trials):
            t=time.perf_counter();call(dtype);torch.cuda.synchronize();times.append((time.perf_counter()-t)*1000)
        rows.append({"mode":name,"median_ms":statistics.median(times),"snr_db":float(snr),"peak_mib":torch.cuda.max_memory_allocated()/1048576,"pass_35db":float(snr)>=35})
    except Exception as exc:rows.append({"mode":name,"error":type(exc).__name__+": "+str(exc)})
print(json.dumps({"scope":"actual decoder only; eager PyTorch autocast, not full CUDA graph", "rows":rows},indent=2),flush=True)
