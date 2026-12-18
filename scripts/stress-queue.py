"""1000 rapid replacement operations, actual queue threading."""
import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.queue import SpeechQueue
from threading import Event
done=Event();entered=Event();release=Event();played=[];errors=[]
def play(job,ready):
    if job.text=="first":entered.set();release.wait(5)
    if ready():played.append(job.text)
    if job.text=="last":done.set()
q=SpeechQueue(play,errors.append)
try:
    q.submit("first")
    if not entered.wait(2):raise RuntimeError("Queue did not start")
    start=time.perf_counter()
    for i in range(1000):q.submit(str(i),replace=True)
    q.submit("last",replace=True);release.set()
    if not done.wait(5) or errors or played!=["last"]:raise RuntimeError("Queue stress failed")
    print(json.dumps({"replacement_requests":1001,"played":len(played),"elapsed_ms":(time.perf_counter()-start)*1000,"scope":"queue operations only, no 1000 GPU reads"}))
finally:q.close()
