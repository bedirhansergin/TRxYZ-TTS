import re
from datetime import date
from .pronunciation import normalize

ONES="sıfır bir iki üç dört beş altı yedi sekiz dokuz".split()
TENS=" sıfır on yirmi otuz kırk elli altmış yetmiş seksen doksan".split()[1:]
TENS=[""]+TENS
MONTHS="ocak şubat mart nisan mayıs haziran temmuz ağustos eylül ekim kasım aralık".split()

def number(n):
    if n<0: return "eksi "+number(-n)
    if n<10: return ONES[n]
    if n>=10**12: return " ".join(ONES[int(c)] for c in str(n))
    for scale,word in [(10**9,"milyar"),(10**6,"milyon"),(1000,"bin"),(100,"yüz")]:
        if n>=scale:
            q,r=divmod(n,scale)
            prefix="" if q==1 and scale in (100,1000) else number(q)+" "
            return prefix+word+(" "+number(r) if r else "")
    q,r=divmod(n,10)
    return TENS[q]+(" "+ONES[r] if r else "")

def spoken_number(s):
    sign="eksi " if s.startswith("-") else ""
    s=s.lstrip("-")
    if len(s)>1 and s.startswith("0"): return sign+" ".join(ONES[int(c)] for c in s)
    return sign+number(int(s))

def normalize_tr(text,dictionary=None):
    def fmt_date(m):
        d,mo,y=map(int,m.groups())
        try: date(y,mo,d)
        except ValueError: return m.group()
        return number(d)+" "+MONTHS[mo-1]+" "+number(y)
    text=re.sub(r"(?<![\w.])(\d{1,2})[./](\d{1,2})[./](\d{4})(?![\w.])",fmt_date,text)
    text=re.sub(r"(?<!\w)%\s*(\d+)(?!\w)",lambda m:"yüzde "+number(int(m[1])),text)
    text=re.sub(r"(?<![\w.])(-?\d+),(\d+)(?![\w.])",lambda m:spoken_number(m[1])+" virgül "+" ".join(ONES[int(c)] for c in m[2]),text)
    # Protect versions, URLs, dotted identifiers and invalid dates from numeric replacement.
    text=re.sub(r"(?<![\w./:@-])-?\d+(?![\w./:@-])",lambda m:spoken_number(m[0]),text)
    return normalize(text,dictionary)
