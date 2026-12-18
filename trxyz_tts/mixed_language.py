"""Conservative sentence-level routing. Unknown or Turkish evidence wins."""
import re
from .language import route
from .symbols import spoken_symbols
from .frontend import prepare_ema_text
def segments(text,mode="auto"):
    if mode in ("tr","en"):return [(mode,text)] if text.strip() else []
    out=[]
    # Retain punctuation and spacing; do not split decimal numbers or URLs.
    for part in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])|\n+",text):
        if not part.strip():continue
        lang=route(part,"auto")
        if out and out[-1][0]==lang:out[-1]=(lang,out[-1][1]+" "+part)
        else:out.append((lang,part))
    return out
def spoken_plan(text,mode="auto"):
    return [(lang,spoken_symbols(piece) if lang=="tr" else piece) for lang,piece in segments(text,mode)]
