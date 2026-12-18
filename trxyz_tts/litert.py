"""Opt-in offline adapter for the reviewed, pinned external LiteRT host."""
from pathlib import Path
from threading import RLock
import hashlib
import importlib.util
import sys
import wave
from .frontend import prepare_ema_text

REVISION = "03899defacb27443e922332cc713028a8b8a0c90"
BLOBS = {
    "ema_host.py": "97da7d133aaae912774e5ba3fe6cf3ce731a5bd6",
    "config.json": "5cca793c56bb55f2b0d1f0dba3d2c1cd358ba32f",
}
WEIGHTS = {
    "ema_text_multi_fp32.tflite": "fbef33f9a96b4cd9f2bd68f4615421f0a0fcd99b75e1d7fcf7956665dc2ab8e6",
    "ema_align_multi_fp32.tflite": "c80117ce7fcf38e7f872b80cc35237adaa290342187239e1fee0ca2433f3a6b4",
    "ema_step_multi_fp32.tflite": "71b98f74248127f25f6bd0f236f5c99cac729595a044be7a14701be76c091a5b",
    "ema_decoder_multi_fp16.tflite": "d94569d7b3eebf12cbaebdf4248d3bb8dd10c604ac75e59fdcde56dd6cd902b3",
    "ema_step_table.npz": "eb6f5ee686833e752d0dbf6c4a6eccd57e8d5c03b92c225013e0b37b1c7c3834",
}
def verify_asset(path):
    data=path.read_bytes()
    if path.name in BLOBS:
        digest=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        expected=BLOBS[path.name]
    elif path.name in WEIGHTS:
        digest=hashlib.sha256(data).hexdigest()
        expected=WEIGHTS[path.name]
    else:
        raise ValueError("Unknown asset")
    if digest!=expected:
        raise ValueError("Asset hash mismatch: "+path.name)

def verify_bundle(folder):
    for name in (*BLOBS,*WEIGHTS):
        verify_asset(Path(folder)/name)

class LiteRTEngine:
    language="tr"
    sample_rate=48000
    def __init__(self,folder,threads=4,shared=True,cache_limit=4,compact_windows=False):
        self.folder=Path(folder).resolve()
        self.threads=threads
        self.shared=shared
        self.cache_limit=cache_limit
        self.compact_windows=compact_windows
        self.model=None
        self.module=None
        self._lock=RLock()
    def warmup(self):
        with self._lock:
            if self.model is None:
                verify_bundle(self.folder)
                spec=importlib.util.spec_from_file_location("_trxyz_pinned_ema_host",self.folder/"ema_host.py")
                module=importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                # Keep LiteRT independent of PyTorch even if torch is installed.
                import numpy as np
                module.noise_for=lambda seed,frames:np.random.default_rng(seed).standard_normal((len(module.TIMES),frames,module.LATENT),dtype=np.float32)
                if self.compact_windows:
                    # A 48-frame decoder bucket can carry 32 central frames plus
                    # two 8-frame contexts. Preserve upstream first window length.
                    def compact(frames):
                        context=int(module.W["context"])
                        capacity=min(module.CFG["decoder_buckets"])-2*context
                        if capacity<=0:raise ValueError("Invalid decoder bucket")
                        start=0
                        while start<frames:
                            count=min(capacity,int(module.W["first"])) if start==0 else capacity
                            end=min(frames,start+count)
                            yield max(0,start-context),min(frames,end+context),start,end
                            start=end
                    module.decode_windows=compact
                self.model=module.EmaLiteRT(threads=self.threads)
                if self.shared:
                    self.model.graph=SharedGraphs(self.folder,self.model.files,self.threads,self.cache_limit)
                self.module=module
        return self.model
    def stream(self,text):
        import numpy as np
        with self._lock:
            model=self.warmup()
            module=self.module
            for i,(piece,pause) in enumerate(module.chunk(model.frontend(prepare_ema_text(text)),1.0)):
                # Upstream host returns one complete piece, not the first decoder window.
                audio,_=model.piece(piece,i,1.0)
                yield np.asarray(audio,dtype=np.float32)
                if pause:
                    yield np.zeros(int(pause*self.sample_rate),dtype=np.float32)
    def save(self,text,path):
        import numpy as np
        with wave.open(str(path),"wb") as out:
            out.setparams((1,2,self.sample_rate,0,"NONE","not compressed"))
            for chunk in self.stream(text):
                pcm=(np.clip(chunk,-1,1)*32767).round().astype("<i2")
                out.writeframes(pcm.tobytes())

class SharedGraphs:
    """Bounded LRU of interpreters; all calls serialized by the engine.
    A closure never retains an evicted interpreter or signature runner.
    """
    def __init__(self,folder,files,threads,limit=4):
        from collections import OrderedDict
        if not 1<=limit<=4:raise ValueError("cache_limit must be 1..4")
        self.folder=folder
        self.files=files
        self.threads=threads
        self.limit=limit
        self.interpreters=OrderedDict()
    def __call__(self,kind,signature):
        def run(**kwargs):
            from ai_edge_litert.interpreter import Interpreter
            import numpy as np
            if kind not in self.interpreters:
                if len(self.interpreters)>=self.limit:
                    self.interpreters.popitem(last=False)
                self.interpreters[kind]=Interpreter(model_path=str(self.folder/self.files[kind]),num_threads=self.threads)
            self.interpreters.move_to_end(kind)
            runner=self.interpreters[kind].get_signature_runner(signature)
            details=runner.get_input_details()
            return runner(**{k:np.ascontiguousarray(v,dtype=details[k]["dtype"]) for k,v in kwargs.items()})
        return run
