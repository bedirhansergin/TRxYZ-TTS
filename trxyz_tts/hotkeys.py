"""Opt-in Windows RegisterHotKey, no low-level hook or keyboard interception.
Registration is temporary and fails rather than taking over an occupied shortcut.
"""
import ctypes,sys
from ctypes import wintypes
from threading import Thread,Event
from queue import Queue
MOD_ALT=1;MOD_CONTROL=2;MOD_SHIFT=4;MOD_NOREPEAT=0x4000
WM_HOTKEY=0x0312;WM_QUIT=0x0012
class Hotkeys:
    def __init__(self,bindings):
        if sys.platform!="win32":raise RuntimeError("Windows required")
        self.bindings=dict(bindings);self.events=Queue(maxsize=32)
        self.ready=Event();self.error=None;self.thread=None;self.tid=None
    def start(self):
        if self.thread is not None:raise RuntimeError("Already started")
        self.thread=Thread(target=self._run,daemon=True);self.thread.start()
        if not self.ready.wait(3):raise TimeoutError("Hotkey registration timeout")
        if self.error:raise RuntimeError(self.error)
    def _run(self):
        u=ctypes.WinDLL("user32",use_last_error=True);k=ctypes.WinDLL("kernel32")
        u.RegisterHotKey.argtypes=[wintypes.HWND,ctypes.c_int,wintypes.UINT,wintypes.UINT]
        u.RegisterHotKey.restype=wintypes.BOOL
        u.UnregisterHotKey.argtypes=[wintypes.HWND,ctypes.c_int]
        u.GetMessageW.argtypes=[ctypes.POINTER(wintypes.MSG),wintypes.HWND,wintypes.UINT,wintypes.UINT];u.GetMessageW.restype=ctypes.c_int
        self.tid=k.GetCurrentThreadId();msg=wintypes.MSG();u.PeekMessageW(ctypes.byref(msg),None,0,0,0)
        registered=[]
        try:
            for ident,(mod,vk,action) in self.bindings.items():
                if not u.RegisterHotKey(None,ident,mod|MOD_NOREPEAT,vk):
                    raise OSError(ctypes.get_last_error(),"Hotkey already in use or unavailable")
                registered.append(ident)
            self.ready.set()
            while True:
                n=u.GetMessageW(ctypes.byref(msg),None,0,0)
                if n<=0:break
                if msg.message==WM_HOTKEY and msg.wParam in self.bindings:
                    try:self.events.put_nowait(self.bindings[msg.wParam][2])
                    except Exception:pass
        except Exception as exc:self.error=str(exc)
        finally:
            for ident in registered:u.UnregisterHotKey(None,ident)
            self.ready.set()
    def close(self):
        if self.thread and self.thread.is_alive():
            u=ctypes.WinDLL("user32",use_last_error=True)
            if not u.PostThreadMessageW(self.tid,WM_QUIT,0,0):raise ctypes.WinError(ctypes.get_last_error())
            self.thread.join(3)
            if self.thread.is_alive():raise TimeoutError("Hotkey thread did not close")
        self.thread=None
def lab_bindings():
    return {1:(MOD_CONTROL|MOD_ALT|MOD_SHIFT,0x78,"read"),2:(MOD_CONTROL|MOD_ALT|MOD_SHIFT,0x79,"stop")}
