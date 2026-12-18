import argparse
import json
from pathlib import Path
from .engine import default_registry

def main():
    p=argparse.ArgumentParser(description="TRxYZ-TTS")
    p.add_argument("text",nargs="?")
    p.add_argument("--out")
    p.add_argument("--mode",choices=["tr","en","auto"],default="tr")
    p.add_argument("--device",default="auto")
    p.add_argument("--fast",action="store_true")
    p.add_argument("--gui",action="store_true")
    p.add_argument("--litert-bundle",help="Local verified experimental LiteRT bundle")
    p.add_argument("--benchmark",action="store_true")
    p.add_argument("--litert-cache-limit",type=int,choices=range(1,5),default=4)
    p.add_argument("--graph-mode",choices=["bounded","eager"])
    p.add_argument("--graph-budget-mib",type=int,default=1024)
    p.add_argument("--litert-compact",action="store_true")
    p.add_argument("--persistent-audio",action="store_true")
    p.add_argument("--adaptive",action="store_true")
    p.add_argument("--resource-profile",choices=["balanced","performance","economy","gaming"],help="Opt-in engine selection and graph budget")
    p.add_argument("--supervised",action="store_true")
    p.add_argument("--local-tools-python",help="Explicit local Python with OCR/ONNX dependencies")
    p.add_argument("--toz-bundle",help="Verified local translation model directory")
    args=p.parse_args()
    if args.toz_bundle and not args.local_tools_python:p.error("--toz-bundle requires --local-tools-python")
    if args.local_tools_python and not args.gui:p.error("Local tools integration is GUI-only; use trxyz_tts.local_tools for CLI")
    if args.adaptive and not args.gui:p.error("Adaptive selection is GUI-only in this experiment")
    if args.supervised and args.litert_bundle:p.error("Supervised LiteRT not implemented")
    if args.supervised and not (args.gui and args.persistent_audio):p.error("Supervised mode requires --gui --persistent-audio")
    if args.litert_compact and not args.litert_bundle:p.error("--litert-compact requires --litert-bundle")
    if args.graph_mode and ((args.litert_bundle and not args.adaptive) or args.fast or args.device=="cpu" or args.benchmark):p.error("Graph mode requires native CUDA EMA; use scripts/benchmark-full-engine.py for benchmarks")
    if args.litert_bundle and not args.adaptive and (args.device not in ("auto","cpu") or args.fast):p.error("LiteRT prototype supports CPU only; --fast is EMA-only")
    if args.resource_profile and (args.adaptive or args.supervised or args.device!="auto" or args.fast or args.graph_mode or args.benchmark):
        p.error("Resource profile conflicts with explicit engine options or benchmark")
    if args.benchmark:
        if args.litert_bundle:p.error('Use scripts/benchmark-tts-lab.py for LiteRT benchmarks')
        from .benchmark import benchmark
        print(json.dumps(benchmark(args.device,args.fast),ensure_ascii=False,indent=2));return
    registry=default_registry(args.device,args.fast,args.litert_bundle,args.litert_cache_limit,args.graph_mode,args.graph_budget_mib,args.litert_compact,args.adaptive,args.supervised,resource_profile=args.resource_profile)
    if args.gui:
        from .gui import launch
        assist=None
        if args.local_tools_python:
            from .assist_bridge import LocalAssist
            assist=LocalAssist(args.local_tools_python,args.toz_bundle)
        launch(registry,args.persistent_audio,assist);return
    if not args.text or not args.out:p.error("Text and --out, or --gui/--benchmark required")
    out=Path(args.out)
    if out.exists() or out.suffix.lower()!=".wav":p.error("Choose a new WAV file")
    registry.engine(args.text,args.mode).save(args.text,out)

if __name__=="__main__":main()
