"""A synthetic native edit control, direct HWND access, no focus or real user text."""
import sys,time,json,subprocess,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
def fixture(path):
    import win32gui,win32con
    parent=win32gui.CreateWindowEx(0x08000000|win32con.WS_EX_TOOLWINDOW,"Static","TRxYZ test",win32con.WS_POPUP,-12000,-12000,400,100,0,0,0,None)
    edit=win32gui.CreateWindowEx(0,"Edit","TRxYZ synthetic selection",win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.ES_AUTOHSCROLL,0,0,380,45,parent,0,0,None)
    pwd=win32gui.CreateWindowEx(0,"Edit","synthetic-password",win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.ES_PASSWORD,0,45,380,45,parent,0,0,None)
    try:
        win32gui.ShowWindow(parent,win32con.SW_SHOWNOACTIVATE)
        win32gui.SendMessage(edit,win32con.EM_SETSEL,0,5)
        path.write_text(json.dumps({"edit":edit,"password":pwd}))
        end=time.monotonic()+20
        while time.monotonic()<end:
            win32gui.PumpWaitingMessages();time.sleep(.02)
    finally:win32gui.DestroyWindow(parent)
def test():
    from trxyz_tts.selection import read_handle,_uia
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"handles.json"
        proc=subprocess.Popen([sys.executable,"-B",__file__,"--fixture",str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline=time.monotonic()+8
            while not p.exists():
                if proc.poll() is not None or time.monotonic()>deadline:raise RuntimeError("Fixture unavailable")
                time.sleep(.05)
            h=json.loads(p.read_text())
            # Direct element identity; no desktop enumeration.
            el=_uia().ElementFromHandle(h["edit"])
            result=read_handle(h["edit"])
            pwd=read_handle(h["password"])
            if pwd.text:raise RuntimeError("Password protection failed")
            if result.text!="TRxYZ":raise RuntimeError("Exact selection missing; source "+result.source)
            print(json.dumps({"provider":"Win32 Edit","source":result.source,"selection_exact":result.text=="TRxYZ","value_exact":result.text=="TRxYZ synthetic selection","password_blocked":True,"control_type":el.CurrentControlType}))
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=5)
if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--fixture":fixture(Path(sys.argv[2]))
    else:test()
