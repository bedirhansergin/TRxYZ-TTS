"""Offline translation and native OCR test using synthetic text only."""
import sys,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.toz_translate import TozTranslator
from trxyz_tts.windows_ocr import read_image
from PIL import Image,ImageDraw,ImageFont
folder=Path("models/local-ai")
t=TozTranslator(folder/"toz")
rows=[]
for text in ("The settings are ready.","Press the button to open the file.","Your computer is connected to the internet.","Do not close this window."):
    start=time.perf_counter();result=t.translate(text)
    rows.append({"source":text,"translation":result,"ms":round((time.perf_counter()-start)*1000,2)})
    if not result.strip():raise RuntimeError("Translation failed")
p=folder/"ocr-fixture.png"
im=Image.new("RGB",(1800,350),"black");d=ImageDraw.Draw(im)
font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",48)
d.text((40,40),"Mevcut durum: Arka plan siyah.",fill="white",font=font)
d.text((40,130),"Türkçe okuma testi. Ses seviyesi yüzde otuz.",fill="white",font=font)
im.save(p)
ocr=read_image(p)
if "Türkçe" not in ocr["text"] or "siyah" not in ocr["text"]:raise RuntimeError("OCR expected words missing")
print(json.dumps({"translations":rows,"ocr":ocr},ensure_ascii=True,indent=2),flush=True)
