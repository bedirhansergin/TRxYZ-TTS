import sys,json,time,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.assist_bridge import LocalAssist
texts=["The settings are ready.","Do not delete this file.","There are 12 rooms available.","The device is offline."]
root=Path("models/local-ai/toz")
def run(bridge):
    start=time.perf_counter()
    value=bridge.request("translate",text=texts[0])
    return value,(time.perf_counter()-start)*1000
with LocalAssist(sys.executable,root,persistent=False) as b:
    cold,one=run(b)
with LocalAssist(sys.executable,root) as b:
    first,cold_p=run(b);pid=b.proc.pid
    rows=[]
    for _ in range(3):
        for text in texts:
            start=time.perf_counter();out=b.request("translate",text=text)["translation"]
            rows.append({"ms":(time.perf_counter()-start)*1000,"output":out})
    assert b.proc.pid==pid and first==cold
    # OCR shares the worker without unloading the translator.
    assert "siyah" in b.request("ocr",path=str(Path("models/local-ai/ocr-fixture.png").resolve()))["text"]
    assert b.proc.pid==pid
    old=b.proc;old.terminate();old.wait(timeout=5)
    recovered,_=run(b);assert recovered==cold and b.proc.pid!=pid
    child=b.proc
assert child.poll() is not None
print(json.dumps({"one_shot_ms":one,"cold_persistent_ms":cold_p,"warm_median_ms":statistics.median(r["ms"] for r in rows),"warm_max_ms":max(r["ms"] for r in rows),"warm_requests":len(rows),"same_worker":True,"recovered":True,"closed":True,"outputs":[r["output"] for r in rows[:4]]},ensure_ascii=True,indent=2))
