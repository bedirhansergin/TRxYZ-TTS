"""Small semantic regression; checks important meaning, not exact translation."""
import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trxyz_tts.toz_translate import TozTranslator
from trxyz_tts.quality import words
t=TozTranslator("models/local-ai/toz")
cases=[
("Do not delete this file.",("silme","silmeyin","silmemeli","silinmesin","silmemelisiniz")),
("The battery is at 30 percent.",("30","otuz")),
("The file was not saved.",("kaydedilmedi","kaydedilmemiş","kaydedilmediği")),
("Click the OK button.",("tamam","ok")),
("Your password is incorrect.",("yanlış","hatalı","doğru değil")),
("There are 12 rooms available.",("12","on iki")),
("The device is offline.",("çevrimdışı","çevrim dışı","bağlı değil","bağlantısı yok")),
("The update has finished.",("tamamlandı","bitti","sona erdi","tamamlanmış"))
]
rows=[]
for src,acceptable in cases:
    start=time.perf_counter();out=t.translate(src)
    rows.append({"source":src,"translation":out,"keyword_check":any(k in out.lower() for k in acceptable),"ms":round((time.perf_counter()-start)*1000,2)})
print(json.dumps({"rows":rows,"keyword_checks_passed":sum(r["keyword_check"] for r in rows),"total":len(rows),"note":"Heuristic only; negation/numbers require human review."},ensure_ascii=True,indent=2))
