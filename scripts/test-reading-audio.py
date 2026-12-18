"""Verify the actual DOM-extracted fixture text through EMA and offline ASR."""
import sys,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.engine import EmaEngine
from trxyz_tts.local_ai import whisper_check
from trxyz_tts.quality import check_wav
root=Path("models/local-ai")
fixture=json.loads((root/"word-reading-fixture.json").read_text(encoding="utf-8"))
text=fixture["tail"]
assert text=="bugün yeni ayarlar hazır."
e=EmaEngine("cuda",graph_mode="bounded")
out=root/"word-reading.wav";small=root/"word-reading-16k.wav"
e.save(text,out)
subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-i",str(out),"-ar","16000","-ac","1","-c:a","pcm_s16le",str(small)],check=True,timeout=15)
w=root/"whisper"
r=whisper_check(next((w/"bin").rglob("whisper-cli.exe")),w/"ggml-base-q5_1.bin",small,text)
print(json.dumps({"extracted":text,"wav":check_wav(out),"recognition":r},ensure_ascii=True,indent=2))
if r["wer"]>0:raise RuntimeError("Fixture transcript mismatch")
