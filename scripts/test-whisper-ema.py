"""Local transcription of a generated synthetic EMA WAV, no microphone."""
import sys,json,time,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.engine import EmaEngine
from trxyz_tts.local_ai import whisper_check
from trxyz_tts.frontend import prepare_ema_text
root=Path("models/local-ai/whisper")
exe=next((root/"bin").rglob("whisper-cli.exe"))
model=root/"ggml-base-q5_1.bin"
e=EmaEngine("cuda",graph_mode="bounded")
rows=[]
for i,text in enumerate(("Merhaba, bugün hava çok güzel.","Bilgisayarınız hazır. Dosyaları açabilirsiniz.","Ses seviyesi yüzde otuz. Yeni ayarlar kaydedildi.")):
    wav=root/f"synthetic-{i}.wav";small=root/f"synthetic-{i}-16k.wav"
    e.save(text,wav)
    subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-i",str(wav),"-ar","16000","-ac","1","-c:a","pcm_s16le",str(small)],check=True,timeout=20)
    start=time.perf_counter();result=whisper_check(exe,model,small,prepare_ema_text(text))
    rows.append({"expected":text,**result,"ms":round((time.perf_counter()-start)*1000,2)})
print(json.dumps(rows,ensure_ascii=True,indent=2),flush=True)
