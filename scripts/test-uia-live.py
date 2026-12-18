"""Real WPF provider on a separate process; no focus or user text access."""
import sys,time,subprocess,ctypes,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.selection import _uia,read_element
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/"handle"
    p=subprocess.Popen(["powershell.exe","-NoProfile","-STA","-File",str(Path("scripts/test-uia-wpf.ps1").resolve()),"-Ready",str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline=time.monotonic()+8
        while not path.exists():
            if p.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Fixture not ready")
            time.sleep(.05)
        handle=int(path.read_text())
        u=_uia();window=u.ElementFromHandle(handle)
        walker=u.ControlViewWalker;el=walker.GetFirstChildElement(window)
        found=None
        for _ in range(20):
            if not el:break
            if el.CurrentControlType==50004:found=el;break
            child=walker.GetFirstChildElement(el)
            el=child if child else walker.GetNextSiblingElement(el)
        if not found:raise RuntimeError("WPF edit provider missing")
        reading=read_element(found,True)
        if reading.text not in ("TRxYZ","TRxYZ synthetic selection"):raise RuntimeError("Unexpected text source "+reading.source)
        print(json.dumps({"real_provider":True,"source":reading.source,"selection_exact":reading.text=="TRxYZ","value_exact":reading.text=="TRxYZ synthetic selection","user_text_read":False}))
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=5)
