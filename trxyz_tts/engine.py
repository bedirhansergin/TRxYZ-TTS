from threading import RLock
from .frontend import prepare_ema_text
from .language import route

class EmaEngine:
    language="tr"
    def __init__(self,device="auto",fast=False,graph_mode=None,graph_budget_mib=1024):
        self.device=device
        self.fast=fast
        self.graph_mode=graph_mode
        self.graph_budget_mib=graph_budget_mib
        self.model=None
        self._sample_rate=48000
        self._lock=RLock()
    def warmup(self):
        with self._lock:
            if self.model is None:
                from ema_lightning import EMA
                model=EMA(device=self.device)
                if self.graph_mode:
                    from .gpu_graphs import configure
                    model=configure(model,self.graph_mode,budget_mib=self.graph_budget_mib)
                elif self.fast:
                    model=model.lightning()
                self.model=model
        return self.model
    def prewarm(self):
        """Explicit preparation; same model instance is retained for later reads."""
        with self._lock:
            model=self.warmup()
            if self.graph_mode=="bounded":
                for sample in ("Merhaba.","OCR ve TV için yeni ayarlar.","Bugün saat yirmi bir otuz, bilgisayardaki metin okunuyor. Erişilebilirlik denemesi.","Bu bir uzun okuma hazırlığıdır. "*12):
                    chunks=model.stream(prepare_ema_text(sample),seed=0,sample_rate=self._sample_rate)
                    try:
                        for _ in chunks:pass
                    finally:chunks.close()
                return model._engine.graphs.snapshot()
            return {"ready":True}
    def save(self,text,path):
        return self.warmup().say(prepare_ema_text(text),sample_rate=self._sample_rate,path=str(path))
    def stream(self,text):
        yield from self.warmup().stream(prepare_ema_text(text),sample_rate=self._sample_rate)
    @property
    def sample_rate(self):
        return self._sample_rate

class SapiEngine:
    language="en"
    def save(self,text,path):
        import win32com.client
        import pythoncom
        pythoncom.CoInitialize()
        try:
            voice=win32com.client.Dispatch("SAPI.SpVoice")
            tokens=voice.GetVoices("Language=409")
            if tokens.Count==0:
                raise RuntimeError("Windows İngilizce SAPI sesi bulunamadı")
            voice.Voice=tokens.Item(0)
            stream=win32com.client.Dispatch("SAPI.SpFileStream")
            stream.Open(str(path),3,False)
            try:
                voice.AudioOutputStream=stream
                voice.Speak(text)
            finally:
                stream.Close()
        finally:
            pythoncom.CoUninitialize()

class Registry:
    def __init__(self):
        self._factories={}
        self._engines={}
        self._lock=RLock()
    def register(self,language,factory):
        with self._lock:
            self._factories[language]=factory
            self._engines.pop(language,None)
    def engine(self,text,mode="tr"):
        language=route(text,mode)
        with self._lock:
            if language not in self._factories:
                raise RuntimeError("Bu dil için ses motoru kurulmadı: "+language)
            if language not in self._engines:
                self._engines[language]=self._factories[language]()
            return self._engines[language]

def default_registry(device="auto",fast=False,litert_bundle=None,litert_cache_limit=4,graph_mode=None,graph_budget_mib=1024,litert_compact=False,adaptive=False,supervised=False,resource_profile=None):
    r=Registry()
    litert_threads=4
    if resource_profile is not None:
        if adaptive or supervised or device != "auto" or fast or graph_mode:
            raise ValueError("Resource profile conflicts with explicit engine options")
        from .resources import probe,plan_resources
        import os
        plan=plan_resources(probe(),resource_profile,litert_available=litert_bundle is not None,logical_cpus=os.cpu_count() or 1)
        device="cpu" if plan.engine=="litert" else plan.engine
        if plan.engine!="litert":litert_bundle=None
        graph_budget_mib=plan.graph_budget_mib
        graph_mode="bounded" if device=="cuda" and graph_budget_mib>0 else None
        r.resource_plan=plan
        litert_threads=plan.cpu_threads
    if adaptive:
        from .resources import probe,choose_engine
        selected=choose_engine(probe(),litert_bundle is not None)
        if selected=="litert":
            device="cpu"
        else:
            device=selected;litert_bundle=None
            if device=="cpu":graph_mode=None;fast=False
    if supervised:
        if litert_bundle is not None:raise ValueError("Supervised LiteRT not implemented")
        from .supervised import SupervisedEngine
        r.register("tr",lambda:SupervisedEngine(device,graph_mode))
    elif litert_bundle is not None:
        from .litert import LiteRTEngine
        r.register("tr",lambda:LiteRTEngine(litert_bundle,threads=litert_threads,cache_limit=litert_cache_limit,compact_windows=litert_compact))
    else:
        r.register("tr",lambda:EmaEngine(device,fast,graph_mode,graph_budget_mib))
    r.register("en",SapiEngine)
    return r
