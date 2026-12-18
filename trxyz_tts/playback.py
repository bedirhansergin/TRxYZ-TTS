import tempfile
from pathlib import Path
import wave

def playback(registry,job,ready):
    import sounddevice as sd
    import numpy as np
    engine=registry.engine(job.text,job.mode)
    if hasattr(engine,"stream"):
        chunks=engine.stream(job.text)
        try:
            if not ready():return
            with sd.OutputStream(samplerate=engine.sample_rate,channels=1,dtype="float32",blocksize=0) as out:
                for chunk in chunks:
                    audio=np.asarray(chunk,dtype="float32").reshape(-1,1)
                    for i in range(0,len(audio),1024):
                        if not ready():
                            out.abort()
                            return
                        out.write(audio[i:i+1024])
        finally:
            chunks.close()
    else:
        with tempfile.TemporaryDirectory(prefix="trxyz-") as folder:
            path=Path(folder)/"speech.wav"
            engine.save(job.text,path)
            if not ready():return
            with wave.open(str(path),"rb") as w:
                dtype={1:"uint8",2:"int16",4:"int32"}.get(w.getsampwidth())
                if dtype is None:raise RuntimeError("Unsupported WAV")
                with sd.RawOutputStream(samplerate=w.getframerate(),channels=w.getnchannels(),dtype=dtype) as out:
                    while True:
                        if not ready():
                            out.abort()
                            return
                        data=w.readframes(1024)
                        if not data:break
                        out.write(data)
