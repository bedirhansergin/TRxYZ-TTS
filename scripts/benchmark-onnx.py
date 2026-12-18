import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.onnx_experiment import make_session,compare
import argparse,numpy as np
p=argparse.ArgumentParser()
p.add_argument("--model");p.add_argument("--feeds")
p.add_argument("--device",choices=["cpu","cuda"],default="cpu")
p.add_argument("--repeats",type=int,default=30)
p.add_argument("--threads",type=int)
p.add_argument("--cuda-dll-dir")
a=p.parse_args()
if bool(a.model)!=bool(a.feeds):p.error("Provide both --model and --feeds")
if a.model:
    model=a.model
    with np.load(a.feeds,allow_pickle=False) as data:feeds=dict(data)
else:
    from onnxruntime.datasets import get_example
    model=get_example("mul_1.onnx")
    s=make_session(model,a.device,threads=a.threads,cuda_dll_dir=a.cuda_dll_dir)
    feeds={x.name:np.ones(tuple(n if isinstance(n,int) and n>0 else 1 for n in x.shape),dtype=np.float32) for x in s.get_inputs()}
s=make_session(model,a.device,threads=a.threads,cuda_dll_dir=a.cuda_dll_dir)
r=compare(s,feeds,a.device,a.repeats)
r["fixture"]="supplied graph" if a.model else "ORT mul_1.onnx (synthetic)"
print(json.dumps(r,indent=2))
