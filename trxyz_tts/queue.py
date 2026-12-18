from dataclasses import dataclass
from queue import PriorityQueue,Empty
from threading import Event,Thread,Condition
from itertools import count

@dataclass
class Job:
    text:str
    mode:str
    cancelled:Event

class SpeechQueue:
    """Single worker; cancellation cooperative, pause before next chunk."""
    def __init__(self,play,on_error=lambda exc:None):
        self.play=play
        self.on_error=on_error
        self._q=PriorityQueue()
        self._sequence=count()
        self._cv=Condition()
        self._paused=False
        self._current=None
        self._jobs=[]
        self._closed=False
        self._worker=Thread(target=self._run,daemon=True)
        self._worker.start()
    def submit(self,text,mode="tr",replace=False,*,priority=0):
        if not text.strip(): return
        if not isinstance(priority,int): raise TypeError("priority must be an integer")
        with self._cv:
            if self._closed: raise RuntimeError("Queue closed")
            if replace:
                self.stop()
            job=Job(text,mode,Event())
            self._jobs.append(job)
            self._q.put((-priority,next(self._sequence),job))
    def pause(self):
        with self._cv: self._paused=True
    def resume(self):
        with self._cv:
            self._paused=False
            self._cv.notify_all()
    def wait_ready(self,job):
        with self._cv:
            self._cv.wait_for(lambda:not self._paused or job.cancelled.is_set() or self._closed)
            return not job.cancelled.is_set() and not self._closed
    def stop(self):
        with self._cv:
            for job in self._jobs: job.cancelled.set()
            # Drop pending cancelled entries immediately, rather than make the
            # worker traverse thousands of obsolete requests.
            while True:
                try:entry=self._q.get_nowait();pending=entry[2]
                except Empty:break
                if pending is None:
                    self._q.task_done();self._q.put(entry);break
                if pending in self._jobs:self._jobs.remove(pending)
                self._q.task_done()
            self._paused=False
            self._cv.notify_all()
    def close(self):
        with self._cv:
            if self._closed:return
            self._closed=True
            self.stop()
            self._q.put((0,next(self._sequence),None))
    def _run(self):
        while True:
            job=self._q.get()[2]
            try:
                if job is None:return
                with self._cv:self._current=job
                if self.wait_ready(job):
                    try:self.play(job,lambda:self.wait_ready(job))
                    except Exception as exc:
                        try:self.on_error(exc)
                        except Exception:pass
            finally:
                with self._cv:
                    if job in self._jobs:self._jobs.remove(job)
                    self._current=None
                self._q.task_done()
