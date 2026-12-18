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

@dataclass(frozen=True)
class ResourcePlan:
    engine: str
    graph_budget_mib: int
    cpu_threads: int
    preload_optional: bool

def plan_resources(r, profile="balanced", *, litert_available=False, logical_cpus=4):
    """Opt-in advisory policy; no process or system settings are modified."""
    if profile not in ("balanced", "performance", "economy", "gaming"):
        raise ValueError("Unknown resource profile")
    threads = max(1, int(logical_cpus))
    low_ram = r.free_ram_mib is None or r.free_ram_mib < 2048
    if profile in ("economy", "gaming") or low_ram:
        return ResourcePlan("litert" if litert_available else "cpu", 0,
                            min(threads, 2), False)
    engine = choose_engine(r, litert_available)
    if engine != "cuda":
        return ResourcePlan(engine, 0, min(threads, 4), False)
    cap = 1024 if profile == "performance" else 256
    budget = min(cap, max(0, r.free_vram_mib - 2048))
    return ResourcePlan(engine, budget, min(threads, 4), False)