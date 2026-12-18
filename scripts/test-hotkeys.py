"""Register real temporary hotkeys; check dispatch using a posted test message.
No keyboard injection, mouse interaction or other application's focus change.
"""
import sys,json,ctypes
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.hotkeys import Hotkeys,lab_bindings,WM_HOTKEY
h=Hotkeys(lab_bindings());h.start()
try:
    u=ctypes.WinDLL("user32",use_last_error=True)
    if not u.PostThreadMessageW(h.tid,WM_HOTKEY,1,0):raise ctypes.WinError(ctypes.get_last_error())
    assert h.events.get(timeout=2)=="read"
    collision=Hotkeys(lab_bindings())
    try:
        try:collision.start()
        except RuntimeError:blocked=True
        else:raise AssertionError("Duplicate registration allowed")
    finally:collision.close()
finally:h.close()
r=Hotkeys(lab_bindings());r.start();r.close()
print(json.dumps({"registered":True,"posted_message_dispatch":True,"duplicate_registration_blocked":blocked,"released_and_reregistered":True,"physical_keypress_tested":False}))
