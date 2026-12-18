"""RAM-only, allowlisted stock phrases; no screen text or personal recordings."""
from collections import OrderedDict
from threading import RLock
PHRASES=frozenset(("Hazır","Duraklatıldı","Devam ediliyor","Okuma durduruldu","Motor hazır"))
class StockAudioCache:
    def __init__(self,max_bytes=2*1024*1024):
        self.max_bytes=max_bytes;self.size=0;self.items=OrderedDict();self.lock=RLock()
    def get(self,phrase,profile):
        if phrase not in PHRASES:return None
        with self.lock:
            key=(phrase,profile)
            if key not in self.items:return None
            self.items.move_to_end(key);return self.items[key].copy()
    def put(self,phrase,profile,audio):
        if phrase not in PHRASES:return False
        with self.lock:
            size=audio.nbytes
            if size>self.max_bytes:return False
            key=(phrase,profile)
            if key in self.items:self.size-=self.items.pop(key).nbytes
            while self.items and self.size+size>self.max_bytes:self.size-=self.items.popitem(last=False)[1].nbytes
            self.items[key]=audio.copy();self.size+=size;return True
