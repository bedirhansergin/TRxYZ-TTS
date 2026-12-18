"""Real translation in local Python, followed by real EMA in its own runtime."""
import sys,json,time,os,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.assist_bridge import LocalAssist
from trxyz_tts.engine import EmaEngine
from trxyz_tts.local_ai import whisper_check
import subprocess
if len(sys.argv)!=2:raise ValueError("Pass system Python path")
root=Path("models/local-ai")
bridge=LocalAssist(sys.argv[1],root/"toz")
start=time.perf_counter()
text=bridge.request("translate",text="Do not close this window.",to="tr")["translation"]
translate_ms=(time.perf_counter()-start)*1000
if "kapatmayın" not in text.lower():raise RuntimeError("Negation lost")
ocr=bridge.request("ocr",path=str((root/"ocr-fixture.png").resolve()))
if "Türkçe" not in ocr["text"]:raise RuntimeError("OCR bridge failed")
e=EmaEngine("cuda",graph_mode="bounded")
wav=root/"chain-tr.wav";small=root/"chain-tr-16k.wav"
e.save(text,wav)
with wave.open(str(wav)) as w:
    frames=w.getnframes()
    if frames<100:raise ValueError("Empty WAV")
subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-i",str(wav),"-ar","16000","-ac","1","-c:a","pcm_s16le",str(small)],check=True,timeout=15)
whisper=root/"whisper"
result=whisper_check(next((whisper/"bin").rglob("whisper-cli.exe")),whisper/"ggml-base-q5_1.bin",small,text)
print(json.dumps({"translation":text,"bridge_translation_ms_including_process_start":round(translate_ms,2),"ocr_bridge":True,"wav_frames":frames,"asr":result},ensure_ascii=True,indent=2),flush=True)
