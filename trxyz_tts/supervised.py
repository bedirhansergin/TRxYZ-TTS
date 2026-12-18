"""Optional dedicated TTS process, private parent/child pipe, bounded response time.
No server sockets, remote clients or arbitrary code execution.
"""
import multiprocessing as mp
import time
from threading import RLock

def _worker(conn,device,graph_mode):
    try:
        from .engine import EmaEngine
        engine=EmaEngine(device,graph_mode=graph_mode)
        while True:
            cmd,text=conn.recv()
            if cmd=="quit":return
            if cmd!="read":raise ValueError("Unknown worker request")
            try:
                for chunk in engine.stream(text):
                    conn.send(("audio",chunk))
                conn.send(("end",None))
            except Exception as exc:conn.send(("error",type(exc).__name__+": "+str(exc)))
    except (EOFError,BrokenPipeError):pass
    finally:conn.close()

class SupervisedEngine:
    language="tr"
    sample_rate=48000
    def __init__(self,device="cuda",graph_mode="bounded",timeout=40):
        self.device=device;self.graph_mode=graph_mode;self.timeout=timeout
        self.child=None;self.conn=None;self.lock=RLock();self.restarts=0
    def _start(self):
        if self.child and self.child.is_alive():return
        self.close()
        ctx=mp.get_context("spawn");parent,child=ctx.Pipe()
        p=ctx.Process(target=_worker,args=(child,self.device,self.graph_mode),daemon=True)
        p.start();child.close();self.child=p;self.conn=parent
        self.restarts+=1
    def stream(self,text):
        with self.lock:
            self._start();completed=False
            try:
                self.conn.send(("read",text))
                while True:
                    deadline=time.monotonic()+self.timeout
                    while not self.conn.poll(.05):
                        if not self.child.is_alive():raise RuntimeError("Engine process exited")
                        if time.monotonic()>=deadline:raise TimeoutError("Engine response timeout")
                    kind,data=self.conn.recv()
                    if kind=="end":completed=True;return
                    if kind=="error":raise RuntimeError(data)
                    if kind!="audio":raise RuntimeError("Invalid worker response")
                    yield data
            finally:
                # Cancellation drops in-flight work and child-held graph buffers.
                # A later read starts a fresh child; no replay of already played audio.
                if not completed:self.close()
    def close(self):
        with self.lock:
            if self.conn:self.conn.close();self.conn=None
            if self.child:
                self.child.join(.1)
                if self.child.is_alive():self.child.terminate();self.child.join(3)
                if self.child.is_alive():self.child.kill();self.child.join(3)
                self.child.close();self.child=None
