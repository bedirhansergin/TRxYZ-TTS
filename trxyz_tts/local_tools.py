"""Explicit local tools and bounded private worker protocol."""
import argparse,json,sys
class Service:
    def __init__(self):self.translator=None;self.bundle=None
    def execute(self,payload):
        action=payload.get("action")
        if action in ("translate","warmup"):
            from .toz_translate import TozTranslator
            bundle=payload["bundle"]
            if self.translator is None or self.bundle!=bundle:
                self.translator=TozTranslator(bundle);self.bundle=bundle
            if action=="warmup":
                self.translator.translate("The settings are ready.")
                return {"ready":True}
            return {"translation":self.translator.translate(payload["text"],payload.get("to","tr"))}
        if action=="ocr":
            from .windows_ocr import read_image
            return read_image(payload["path"],payload.get("language","tr"))
        raise ValueError("Unsupported operation")
def main():
    p=argparse.ArgumentParser(description="TRxYZ-TTS local tools")
    sub=p.add_subparsers(dest="action",required=True)
    t=sub.add_parser("translate");t.add_argument("--bundle",required=True);t.add_argument("text");t.add_argument("--to",choices=["tr","en"],default="tr")
    o=sub.add_parser("ocr");o.add_argument("path");o.add_argument("--language",default="tr")
    w=sub.add_parser("check-audio");w.add_argument("--exe",required=True);w.add_argument("--model",required=True);w.add_argument("--wav",required=True);w.add_argument("--expected",required=True)
    sub.add_parser("worker");sub.add_parser("serve")
    a=p.parse_args();service=Service()
    if a.action=="serve":
        while True:
            line=sys.stdin.readline(65538)
            if not line:return
            if len(line)>65537:return
            payload={}
            try:
                payload=json.loads(line)
                if not isinstance(payload,dict):raise ValueError("Invalid request")
                reply={"id":payload.get("id"),"result":service.execute(payload)}
            except Exception as exc:
                reply={"id":payload.get("id") if isinstance(payload,dict) else None,"error":type(exc).__name__}
            print(json.dumps(reply,ensure_ascii=True),flush=True)
        return
    if a.action=="worker":
        raw=sys.stdin.read(65537)
        if len(raw)>65536:raise ValueError("Local request too large")
        result=service.execute(json.loads(raw))
    elif a.action in ("translate","ocr"):result=service.execute(vars(a))
    else:
        from .local_ai import whisper_check
        result=whisper_check(a.exe,a.model,a.wav,a.expected)
    print(json.dumps(result,ensure_ascii=True))
if __name__=="__main__":main()
