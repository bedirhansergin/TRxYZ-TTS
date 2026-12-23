"""Opt-in shared WASAPI output with a bounded, generation-aware PCM buffer."""
from collections import deque
from threading import Condition, RLock
from time import monotonic, perf_counter
from dataclasses import dataclass

@dataclass(frozen=True)
class AudioProfile:
    kind:str
    latency:float
    initial_ms:int
    max_ms:int

def profile_for(name):
    name=name.casefold()
    if any(s in name for s in ("bluetooth","momentum","hands-free","a2dp","buds")):
        return AudioProfile("bluetooth",.08,60,300)
    if any(s in name for s in ("headphone","kulaklık","headset","usb")):
        return AudioProfile("headphones",.025,20,180)
    return AudioProfile("speaker",.035,30,200)

def wasapi_device(sd):
    for api in sd.query_hostapis():
        if "wasapi" in api["name"].casefold() and api["default_output_device"]>=0:
            return api["default_output_device"]
    raise RuntimeError("Shared WASAPI output unavailable")

class PersistentAudio:
    def __init__(self,device=None,profile=None):
        import sounddevice as sd
        import numpy as np
        self.sd=sd;self.np=np
        self.device=wasapi_device(sd) if device is None else device
        info=sd.query_devices(self.device,"output")
        self.profile=profile or profile_for(info["name"])
        self.rate=int(info["default_samplerate"])
        self.channels=min(2,int(info["max_output_channels"]))
        self.cv=Condition(RLock());self.buf=deque()
        self.frames=0;self.generation=0;self.paused=False;self.active=False
        self.done=False;self.started=False;self.closed=False
        self.target=int(self.rate*self.profile.initial_ms/1000)
        self.limit=int(self.rate*self.profile.max_ms/1000)
        self.starvations=0;self.underflows=0;self.first_dac=None;self.opens=0
        self.last_dac=None;self.first_callback_ms=None;self.started_at=0.
        self.stream=sd.OutputStream(device=self.device,samplerate=self.rate,channels=self.channels,
            dtype="float32",latency=self.profile.latency,blocksize=0,
            extra_settings=sd.WasapiSettings(exclusive=False),callback=self._callback)
        self.stream.start();self.opens+=1

    def _callback(self,outdata,frames,time_info,status):
        outdata.fill(0)
        with self.cv:
            if status.output_underflow:self.underflows+=1
            if not self.active or self.paused:return
            if not self.started:
                if self.frames<self.target and not self.done:return
                self.started=True
            filled=0
            while filled<frames and self.buf:
                a=self.buf[0];n=min(len(a),frames-filled)
                outdata[filled:filled+n,:]=a[:n,None]
                if self.first_dac is None:
                    self.first_dac=float(time_info.outputBufferDacTime)
                    self.first_callback_ms=(perf_counter()-self.started_at)*1000
                filled+=n;self.frames-=n
                if n==len(a):self.buf.popleft()
                else:self.buf[0]=a[n:]
            if filled:
                self.last_dac=float(time_info.outputBufferDacTime)+filled/self.rate
            if filled<frames and not self.done:
                self.starvations+=1
                self.target=min(self.limit,max(self.target+int(self.rate*.01),frames))
                self.started=False
            if self.done and not self.frames:self.active=False
            self.cv.notify_all()

    def begin(self,started_at=None):
        with self.cv:
            if self.closed:raise RuntimeError("Audio sink closed")
            self.generation+=1;self.buf.clear();self.frames=0
            self.active=True;self.paused=False;self.done=False;self.started=False
            self.first_dac=None;self.last_dac=None;self.first_callback_ms=None
            self.started_at=perf_counter() if started_at is None else started_at
            self.cv.notify_all();return self.generation

    def pause(self,value=True):
        with self.cv:self.paused=value;self.cv.notify_all()

    def cancel(self):
        with self.cv:
            self.generation+=1;self.buf.clear();self.frames=0;self.active=False
            self.done=True;self.paused=False;self.cv.notify_all()

    def push(self,generation,chunk,source_rate,ready=lambda:True):
        a=self.np.asarray(chunk,dtype="float32").reshape(-1)
        if source_rate!=self.rate:
            # Resample entire chunks; experimental linear interpolator, not
            # recommended for production until boundary/quality tests pass.
            n=round(len(a)*self.rate/source_rate)
            if n:a=self.np.interp(self.np.arange(n)*source_rate/self.rate,self.np.arange(len(a)),a).astype("float32")
            else:return True
        offset = 0
        while offset < len(a):
            if not ready():return False
            with self.cv:
                if self.closed or generation!=self.generation:return False
                if not self.stream.active:raise RuntimeError("Audio device stopped")
                # Never wait with unused space: the callback may need a full
                # buffer to restart after repeated starvation.
                free = self.limit - self.frames
                if free <= 0:
                    self.cv.wait(.02)
                    continue
                part = a[offset:offset + free].copy()
                self.buf.append(part)
                self.frames += len(part)
                offset += len(part)
                self.cv.notify_all()
        return True

    def finish(self,generation,ready=lambda:True):
        with self.cv:
            if generation!=self.generation:return False
            self.done=True;self.cv.notify_all()
        while ready():
            with self.cv:
                if generation!=self.generation or self.closed:return False
                if not self.active:
                    # PortAudio clock estimates scheduled DAC completion, not acoustics.
                    if self.last_dac is None or self.stream.time>=self.last_dac:return True
                if not self.stream.active:raise RuntimeError("Audio device stopped")
                self.cv.wait(.01)
        self.cancel();return False

    def close(self):
        self.cancel()
        with self.cv:self.closed=True
        try:self.stream.abort()
        finally:self.stream.close()

    def metrics(self):
        return {"device_rate":self.rate,"profile":self.profile.kind,"opens":self.opens,
            "latency_s":self.stream.latency,"starvations":self.starvations,"underflows":self.underflows,
            "target_buffer_ms":1000*self.target/self.rate,"first_callback_ms":self.first_callback_ms}

class PersistentPlayback:
    def __init__(self,registry):
        from .audio_cache import StockAudioCache
        self.registry=registry;self.sink=None
        self.cache=StockAudioCache()
        self.cache_hits=0
    def __call__(self,job,ready):
        from .audio_cache import StockAudioCache
        from .mixed_language import segments
        plan=segments(job.text,job.mode)
        if not plan or not ready():return
        if self.sink is None:self.sink=PersistentAudio()
        pending = StockAudioCache(self.cache.max_bytes)
        token=self.sink.begin()
        try:
            for lang,text in plan:
                if not ready():return
                engine=self.registry.engine(text,lang)
                if not self._play_segment(engine,text,token,ready,pending):return
            # Publish only after the whole job reached the device.
            if self.sink.finish(token,ready) and ready():
                for (phrase, key), audio in pending.items.items():
                    self.cache.put(phrase, key, audio)
        except Exception:
            self.sink.close();self.sink=None
            raise
        finally:
            if self.sink:self.sink.cancel()
    def _play_segment(self,engine,text,token,ready,pending):
        import numpy as np
        import tempfile,wave
        from pathlib import Path
        from .turkish import profile_setting
        from .audio_cache import PHRASES
        from .pronunciation import user_dictionary
        if hasattr(engine,"stream"):
            # No arbitrary screen text, no disk persistence, no custom dictionary
            # content. Cached entries are bound to this engine instance.
            eligible=text in PHRASES and not user_dictionary().exists()
            key=(engine,engine.sample_rate,profile_setting.get())
            if eligible:
                existing=self.cache.get(text,key)
                if existing is not None:
                    self.cache_hits+=1
                    return self.sink.push(token,existing,engine.sample_rate,ready)
            if not ready():return False
            chunks=engine.stream(text);parts=[];size=0
            try:
                for a in chunks:
                    if not ready():return False
                    if not self.sink.push(token,a,engine.sample_rate,ready):return False
                    if eligible:
                        a=np.asarray(a,dtype="float32").reshape(-1)
                        size+=a.nbytes
                        if size<=self.cache.max_bytes:parts.append(a.copy())
                        else:parts.clear();eligible=False
            finally:chunks.close()
            if not ready():return False
            if eligible and parts:pending.put(text,key,np.concatenate(parts))
        else:
            with tempfile.TemporaryDirectory(prefix="trxyz-") as folder:
                p=Path(folder)/"speech.wav";engine.save(text,p)
                with wave.open(str(p),"rb") as w:
                    if w.getsampwidth()!=2:raise RuntimeError("Expected 16-bit PCM")
                    rate=w.getframerate();channels=w.getnchannels()
                    while (b:=w.readframes(2048)):
                        a=np.frombuffer(b,dtype="<i2").astype("float32").reshape(-1,channels).mean(axis=1)/32768
                        if not self.sink.push(token,a,rate,ready):return False
        return True
    def pause(self,value):
        if self.sink:self.sink.pause(value)
    def stop(self):
        if self.sink:self.sink.cancel()
    def close(self):
        if self.sink:self.sink.close()
