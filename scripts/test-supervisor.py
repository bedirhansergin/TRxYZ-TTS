import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
def main():
    import numpy as np
    from trxyz_tts.supervised import SupervisedEngine
    e=SupervisedEngine("cuda",timeout=30)
    try:
        a=np.concatenate(list(e.stream("Merhaba.")))
        old=e.child.pid;e.child.terminate();e.child.join(5)
        b=np.concatenate(list(e.stream("Motor yeniden hazır.")))
        if not len(a) or not len(b) or not np.isfinite(b).all() or e.child.pid==old:raise RuntimeError("Recovery failed")
        print(json.dumps({"first_frames":len(a),"recovery_frames":len(b),"restarts":e.restarts,"recovery":True}))
    finally:e.close()
if __name__=="__main__":main()
