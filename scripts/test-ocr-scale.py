"""Actual native Turkish OCR at synthetic screenshot scales and contrast."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.windows_ocr import read_image
from trxyz_tts.quality import word_error_rate
from PIL import Image,ImageDraw,ImageFont
root=Path("models/local-ai")
text="Mevcut durum: Arka plan siyah. Türkçe ayarlar hazır."
rows=[]
for scale in (1,1.25,1.5,2):
    for dark in (True,False):
        im=Image.new("RGB",(round(1000*scale),round(130*scale)),"black" if dark else "white")
        font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",round(24*scale))
        ImageDraw.Draw(im).text((15,15),text,font=font,fill="white" if dark else "black")
        f=root/f"ocr-scale-{scale}-{dark}.png";im.save(f)
        t=time.perf_counter();out=read_image(f);ms=(time.perf_counter()-t)*1000
        rows.append({"scale":scale,"dark":dark,"wer":word_error_rate(text,out["text"]),"ms":round(ms,2)})
print(json.dumps(rows,indent=2))
if any(r["wer"] for r in rows):raise RuntimeError("OCR mismatch")
