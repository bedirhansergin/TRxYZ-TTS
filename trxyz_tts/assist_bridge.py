"""Private local JSON-line worker; model retained between requests."""
import json,subprocess,os
from pathlib import Path
from queue import Queue,Empty
from threading import Thread,RLock

class LocalAssist:
    def __init__(self,python,bundle=None,timeout=45,persistent=True):
        self.python=str(Path(python).resolve(strict=True))
        self.bundle=str(Path(bundle).resolve(strict=True)) if bundle else None
        self.timeout=timeout;self.persistent=persistent
        self.lock=RLock();self.proc=None;self.responses=None;self.sequence=0
    def _env(self):
        env=os.environ.copy()
        env.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
        return env
    def _command(self,mode):
        return [self.python,"-B","-m","trxyz_tts.local_tools",mode]
    def _start(self):
        if self.proc and self.proc.poll() is None:return
        self.close()
        self.responses=Queue(maxsize=8)
        p=subprocess.Popen(self._command("serve"),cwd=Path(__file__).resolve().parents[1],
            env=self._env(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            text=True,encoding="utf-8",bufsize=1,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        self.proc=p;responses=self.responses
        def reader():
            try:
                while True:
                    line=p.stdout.readline(262145)
                    if not line:break
                    if len(line)>262144:raise ValueError("Oversized response")
                    responses.put_nowait(json.loads(line))
            except Exception:pass
            finally:
                try:responses.put_nowait(None)
                except Exception:pass
        Thread(target=reader,daemon=True).start()
    def request(self,action,**payload):
        if action not in ("translate","ocr","warmup"):raise ValueError("Unsupported assist operation")
        if action in ("translate","warmup"):
            if not self.bundle:raise RuntimeError("Local translation bundle not configured")
            payload["bundle"]=self.bundle
        payload={"action":action,**payload}
        with self.lock:
            if not self.persistent:
                r=subprocess.run(self._command("worker"),cwd=Path(__file__).resolve().parents[1],
                    env=self._env(),input=json.dumps(payload,ensure_ascii=True),capture_output=True,
                    encoding="utf-8",timeout=self.timeout,check=False,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if r.returncode!=0:raise RuntimeError("Local assist failed")
                return json.loads(r.stdout)
            self.sequence+=1;payload["id"]=self.sequence
            line=json.dumps(payload,ensure_ascii=True)
            if len(line)>65536:raise ValueError("Local request too large")
            try:
                self._start()
                self.proc.stdin.write(line+"\n");self.proc.stdin.flush()
                reply=self.responses.get(timeout=self.timeout)
                if not reply or reply.get("id")!=self.sequence:raise RuntimeError("Invalid worker response")
                if "error" in reply:raise ValueError("Local operation failed: "+reply["error"])
                return reply["result"]
            except (Empty,OSError,RuntimeError):
                self.close()
                raise RuntimeError("Local worker unavailable or timed out") from None
    def close(self):
        with self.lock:
            p=self.proc;self.proc=None
            if p is None:return
            try:
                if p.stdin:p.stdin.close()
                try:p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    p.terminate()
                    try:p.wait(timeout=2)
                    except subprocess.TimeoutExpired:p.kill();p.wait(timeout=2)
            finally:
                if p.stdout:p.stdout.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
