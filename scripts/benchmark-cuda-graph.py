"""Compare fixed-buffer CUDA Graph replay with ordinary CUDA decoder inference."""
import sys,json,time,argparse
from pathlib import Path
from statistics import median
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import torch
import onnxruntime as ort
from trxyz_tts.onnx_experiment import make_session
p=argparse.ArgumentParser()
p.add_argument("--model",required=True);p.add_argument("--feeds",required=True)
p.add_argument("--trials",type=int,default=20)
a=p.parse_args()
if a.trials<2:p.error('At least two trials required')
if not torch.cuda.is_available():raise RuntimeError("CUDA unavailable")
if hasattr(ort,"preload_dlls"):ort.preload_dlls()
with np.load(a.feeds,allow_pickle=False) as f:feeds={k:np.ascontiguousarray(f[k]) for k in f.files}
normal=make_session(a.model,"cuda")
names=[v.name for v in normal.get_outputs()]
reference=normal.run(names,feeds)
options=ort.SessionOptions()
options.add_session_config_entry("session.disable_cpu_ep_fallback","1")
graph=ort.InferenceSession(a.model,sess_options=options,providers=[("CUDAExecutionProvider",{"enable_cuda_graph":"1"})])
graph.disable_fallback()
if graph.get_providers()[0]!="CUDAExecutionProvider":raise RuntimeError("CUDA graph provider unavailable")
settings=graph.get_provider_options().get("CUDAExecutionProvider",{})
if settings.get("enable_cuda_graph")!="1":raise RuntimeError("CUDA Graph not enabled")
io=graph.io_binding()
inputs={k:ort.OrtValue.ortvalue_from_numpy(v,"cuda",0) for k,v in feeds.items()}
outputs={k:ort.OrtValue.ortvalue_from_shape_and_type(v.shape,v.dtype,"cuda",0) for k,v in zip(names,reference)}
for k,v in inputs.items():io.bind_ortvalue_input(k,v)
for k,v in outputs.items():io.bind_ortvalue_output(k,v)
def regular(data=feeds):return normal.run(names,data)
def replay(data=feeds):
    for k,v in data.items():inputs[k].update_inplace(v)
    io.synchronize_inputs()
    graph.run_with_iobinding(io)
    io.synchronize_outputs()
    return io.copy_outputs_to_cpu()
start=time.perf_counter();captured=replay();capture_ms=(time.perf_counter()-start)*1000
def check(a,b):
    for x,y in zip(a,b):np.testing.assert_allclose(x,y,rtol=1e-4,atol=1e-5)
check(reference,captured)
# Prove replay does not keep stale values: modify actual decoder latents.
alt={k:np.ascontiguousarray(v*np.float32(.85)+np.float32(.01)) for k,v in feeds.items()}
alt_ref=regular(alt)
if not any(np.max(np.abs(x-y))>1e-4 for x,y in zip(reference,alt_ref)):
    raise RuntimeError("Test input failed to change audio")
check(alt_ref,replay(alt))
check(reference,replay(feeds))
for _ in range(5):regular();replay()
timings=[[],[]]
for i in range(a.trials):
    result=[None,None]
    data=feeds if i%2==0 else alt
    for j,fn in ((0,regular),(1,replay)) if i%2==0 else ((1,replay),(0,regular)):
        start=time.perf_counter_ns();result[j]=fn(data);timings[j].append((time.perf_counter_ns()-start)/1e6)
    check(*result)
b,c=map(median,timings)
print(json.dumps({"device":"cuda","cuda_graph_enabled":True,"provider":graph.get_providers(),"scope":"actual EMA decoder fixed-shape only, not full TTS","trials":a.trials,"capture_ms":capture_ms,"ordinary_ms":b,"graph_host_to_host_ms":c,"improvement_pct":100*(b-c)/b,"all_outputs_match":True,"changed_input_parity":True},indent=2),flush=True)
