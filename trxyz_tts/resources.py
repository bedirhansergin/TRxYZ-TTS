"""Conservative, testable policy. Never changes another process or GPU setting."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Resources:
    free_vram_mib:int|None
    free_ram_mib:int|None
    gpu_available:bool
def choose_engine(r,litert_available=False):
    if r.gpu_available and r.free_vram_mib is not None and r.free_vram_mib>=2048:
        return "cuda"
    if litert_available:return "litert"
    return "cpu"
def probe():
    import subprocess
    try:
        import psutil
        ram=int(psutil.virtual_memory().available/1048576)
    except ImportError:ram=None
    try:
        v=subprocess.run(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=3,check=True)
        free=int(v.stdout.splitlines()[0].strip())
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):free=None
    return Resources(free,ram,free is not None)
