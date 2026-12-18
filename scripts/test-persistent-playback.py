"""Actual app playback adapter and queue with three synthetic utterances."""
import sys,time,json,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.audio_sink import PersistentPlayback
from trxyz_tts.engine import default_registry
from trxyz_tts.queue import SpeechQueue
registry=default_registry("cuda",graph_mode="bounded")
player=PersistentPlayback(registry)
finished=threading.Event();errors=[];done=[]
def play(job,ready):
    try:player(job,ready)
    finally:done.append(job.text);finished.set()
q=SpeechQueue(play,errors.append)
try:
    for text in ("Merhaba.","OCR ve TV için yeni ayarlar.","2+3 eşittir 5."):
        finished.clear();q.submit(text,"tr")
        if not finished.wait(20):raise TimeoutError("Playback completion")
        if errors:raise RuntimeError(str(errors))
    result=player.sink.metrics()
    if len(done)!=3 or result["opens"]!=1:raise RuntimeError("Persistent output failed")
    print(json.dumps({"completed":len(done),**result},indent=2),flush=True)
finally:
    q.close();player.close()
