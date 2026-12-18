"""Feed isolated Chrome selections into real EMA + speech queue and audio device."""
import sys,json,time,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import sounddevice as sd
from trxyz_tts.engine import default_registry
from trxyz_tts.queue import SpeechQueue
from trxyz_tts.playback import playback
import argparse
p=argparse.ArgumentParser();p.add_argument("--fixture",required=True);p.add_argument("--out",required=True);a=p.parse_args()
reads=json.loads(Path(a.fixture).read_text(encoding="utf-8"))["reads"]
registry=default_registry("cuda",graph_mode="bounded")
engine=registry.engine(reads[0])
model=engine.warmup()
# Warm realistic strings without playing them.
for text in reads:
    stream=engine.stream(text)
    try:next(stream)
    finally:stream.close()
sd.check_output_settings(channels=1,dtype="float32",samplerate=48000)
started=threading.Event();lastdone=threading.Event();errors=[];events=[];marks={}
# Instrument real sound writes rather than substitute a fake playback API.
real=sd.OutputStream
class TracedOutput:
    def __init__(self,*args,**kwargs):self.stream=real(*args,**kwargs)
    def __enter__(self):self.stream.__enter__();return self
    def __exit__(self,*args):return self.stream.__exit__(*args)
    def abort(self):
        marks["aborts"]=marks.get("aborts",0)+1
        return self.stream.abort()
    def write(self,audio):
        result=self.stream.write(audio)
        marks["blocks"]=marks.get("blocks",0)+1
        started.set()
        return result
sd.OutputStream=TracedOutput
def play(job,ready):
    events.append({"phase":"start","label":job.text[:32],"time":time.monotonic()})
    try:playback(registry,job,ready)
    finally:
        events.append({"phase":"finish","label":job.text[:32],"time":time.monotonic(),"cancelled":job.cancelled.is_set()})
        if job.text==reads[0]:lastdone.set()
q=SpeechQueue(play,errors.append)
try:
    q.submit(reads[1])
    if not started.wait(10):raise RuntimeError("No real output block")
    q.pause();time.sleep(.15);paused=marks.get("blocks",0);time.sleep(.18)
    pause_holds=marks.get("blocks",0)==paused
    q.resume();time.sleep(.1)
    # Rapid replacement mimics repeated read shortcuts; only the latest job should complete.
    t=time.monotonic()
    for _ in range(12):q.submit(reads[2],replace=True)
    q.submit(reads[0],replace=True)
    if not lastdone.wait(15):raise RuntimeError("Latest read did not finish")
    if errors:raise RuntimeError(str(errors))
    if not pause_holds:raise RuntimeError("Pause did not hold")
    completed=[e for e in events if e["phase"]=="finish" and not e["cancelled"]]
    if len(completed)!=1 or completed[0]["label"]!=reads[0][:32]:raise RuntimeError("Stale request completed")
    report={"actual_audio_device":str(sd.query_devices(kind="output")["name"]),"actual_output_blocks":marks["blocks"],"output_aborts":marks.get("aborts",0),"replacement_to_new_start_ms":1000*(next(e["time"] for e in events if e["phase"]=="start" and e["label"]==reads[0][:32])-t),"pause_holds":pause_holds,"replacement_count":13,"last_completed_only":True,"replacement_to_finish_s":time.monotonic()-t,"events":events,"graph_stats":model._engine.graphs.snapshot()["stats"],"note":"Audio device writes succeeded; subjective listening not measured. Ctrl+Enter tested separately in isolated Chrome; no global hotkey registration."}
    Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)
finally:
    q.close()
    sd.OutputStream=real
