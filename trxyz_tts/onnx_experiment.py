"""Explicit opt-in ONNX experiment; no implicit CPU fallback or TTS claims."""
import time
from statistics import median

def make_session(path,device="cpu",*,threads=None,cuda_dll_dir=None):
    import onnxruntime as ort
    provider={"cpu":"CPUExecutionProvider","cuda":"CUDAExecutionProvider"}[device]
    if provider not in ort.get_available_providers():
        raise RuntimeError(provider+" unavailable")
    options=ort.SessionOptions()
    if threads is not None:
        if type(threads) is not int or threads < 1:
            raise ValueError("Invalid ONNX thread count")
        options.intra_op_num_threads=threads
        options.inter_op_num_threads=1
    if cuda_dll_dir is not None:
        if device!="cuda":
            raise ValueError("CUDA DLL directory requires CUDA")
        from pathlib import Path
        directory=Path(cuda_dll_dir).resolve(strict=True)
        if not directory.is_dir():
            raise ValueError("Expected CUDA DLL directory")
        ort.preload_dlls(directory=str(directory))
    if device=="cuda":
        options.add_session_config_entry("session.disable_cpu_ep_fallback","1")
    session=ort.InferenceSession(str(path),sess_options=options,providers=[provider])
    session.disable_fallback()
    if session.get_providers()[0]!=provider:
        raise RuntimeError("Requested execution provider not active")
    return session

def compare(session,feeds,device="cpu",repeats=30,warmups=5):
    import onnxruntime as ort
    import numpy as np
    if repeats<1 or warmups<0:raise ValueError("Invalid trial counts")
    feeds={k:np.ascontiguousarray(v) for k,v in feeds.items()}
    outputs=[o.name for o in session.get_outputs()]
    # Include binding setup, host->device transfer, and device->host copy each run.
    def ordinary():
        return session.run(outputs,feeds)
    def bound():
        io=session.io_binding()
        keep=[]
        for k,v in feeds.items():
            val=ort.OrtValue.ortvalue_from_numpy(v,device,0)
            keep.append(val);io.bind_ortvalue_input(k,val)
        for name in outputs:io.bind_output(name,device,0)
        io.synchronize_inputs()
        session.run_with_iobinding(io)
        io.synchronize_outputs()
        return io.copy_outputs_to_cpu()
    def check(a,b):
        if len(a)!=len(b):raise ValueError("Output count differs")
        for x,y in zip(a,b):
            np.testing.assert_allclose(x,y,rtol=1e-4,atol=1e-5,equal_nan=False)
    check(ordinary(),bound())
    for _ in range(warmups):ordinary();bound()
    timings=[[],[]]
    for i in range(repeats):
        results=[None,None]
        for j,fn in ((0,ordinary),(1,bound)) if i%2==0 else ((1,bound),(0,ordinary)):
            start=time.perf_counter_ns();results[j]=fn();timings[j].append((time.perf_counter_ns()-start)/1e6)
        check(*results)
    # Fixed-shape workload: bind once and reuse buffers. Host-to-host includes
    # input updates and output copies; device-resident timing excludes transfers.
    io=session.io_binding()
    pinned={}
    for key,value in feeds.items():
        pinned[key]=ort.OrtValue.ortvalue_from_numpy(value,device,0)
        io.bind_ortvalue_input(key,pinned[key])
    for name in outputs:io.bind_output(name,device,0)
    def reuse_host():
        for key,value in feeds.items():pinned[key].update_inplace(value)
        io.synchronize_inputs()
        session.run_with_iobinding(io)
        io.synchronize_outputs()
        return io.copy_outputs_to_cpu()
    check(ordinary(),reuse_host())
    for _ in range(warmups):reuse_host()
    reused=[];resident=[]
    for _ in range(repeats):
        start=time.perf_counter_ns();out=reuse_host();reused.append((time.perf_counter_ns()-start)/1e6)
        check(ordinary(),out)
        start=time.perf_counter_ns()
        session.run_with_iobinding(io);io.synchronize_outputs()
        resident.append((time.perf_counter_ns()-start)/1e6)
        check(out,io.copy_outputs_to_cpu())
    a,b=map(median,timings)
    return {"device":device,"providers":session.get_providers(),"trials":repeats,"ordinary_ms":a,"bound_ms":b,"improvement_pct":100*(a-b)/a,"reused_binding_host_ms":median(reused),"reused_host_improvement_pct":100*(a-median(reused))/a,"resident_run_ms_excluding_transfers":median(resident),"all_outputs_match":True,"scope":"host-to-host synthetic or supplied graph; not TTS unless actual EMA graph"}
