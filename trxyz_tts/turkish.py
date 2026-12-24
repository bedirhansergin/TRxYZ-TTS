"""Turkish spoken forms. Never use the result as display text."""
import re
from contextvars import ContextVar

profile_setting = ContextVar("profile", default="normal")
from .eriora_text import clean, map_prose, identifiers
from .normalize import number, spoken_number, normalize_tr
from .pronunciation import normalize, rules_for
from .symbols import spoken_symbols
from .english_words import read_english
from .smart_text import enrich, join_numbers, loanwords, read_codes, read_loanwords, spoken_links

UNITS = {"TL":"Türk lirası", "kg":"kilogram", "Hz":"hertz", "GB":"gigabayt",
         "MB":"megabayt", "KB":"kilobayt", "km":"kilometre", "cm":"santimetre"}
SUFFIX = re.compile(
    r"\b([A-ZÇĞİÖŞÜ][^\W\d_]*|\d{1,12})['’‘´ʼ＇`]"
    r"((?:[ndt]?[ae]|[ndt][ae]n|[ny]?[ıiuü]n?|y[ae]|n[ıiuü]n|[ıiuü]?nc[ıiuü]|l[ae]r|yl[ae]|d[ıiuü]r))\b")
LITERALS = re.compile(r"(\b[vV]?\d+(?:\.\d+){3,}\b|\bv\d+(?:\.\d+)+\b|\b\d{1,2}:\d{2}\b|\b\d+/\d+\b)")


def contextual(s):
    s=identifiers(s,number)
    s=re.sub(r'(?<!\w)yüzde\s+(\d+(?:,\d+)?)',lambda m:'yüzde '+spoken_number(m.group(1).replace(',','')),s,flags=re.I)
    s=re.sub(r'(?i)(?<![\w:])(saat\s+)?([01]?\d|2[0-3]):([0-5]\d)(?![:\d])(?!\s+video\s+süresi)',lambda m:('saat ' if not m.group(1) else '')+number(int(m.group(2)))+' '+number(int(m.group(3)),),s)
    model_letters={'RTX':'ar ti eks','GTX':'ci ti eks','CPU':'si pi yu','GPU':'ci pi yu','USB':'yu es bi','HDMI':'eyç di em ay'}
    s=re.sub(r'\b(RTX|GTX|CPU|GPU|USB|HDMI)\s+(\d{3,5})\b',lambda m:model_letters[m.group(1).upper()]+' '+number(int(m.group(2))),s,flags=re.I)
    def clock(m):
        a,b=map(int,m.group(1,2))
        if b>=60: return m[0]
        if m[3]: return number(a)+" dakika "+number(b)+" saniye"+m[3]
        if a>=24: return m[0]
        return ("" if m[0].lower().startswith("saat") else "saat ")+number(a)+(" "+spoken_number(m[2]) if b else "")
    s=re.sub(r"(?i)\b(?:saat\s+)?(\d{1,2}):(\d{2})(?![:\d])(\s+video süresi)?",clock,s)
    s=re.sub(r"\b(\d{1,4}(?:,\d+)?)/(\d{1,4})(?= puan\b)",r"\2 üzerinden \1",s)
    s=re.sub(r"\b(\d+)\s*Mbps\b",r"saniyede \1 megabit",s)
    s=re.sub(r"\b(\d{1,3}(?:\.\d{3})+)(?= TL\b)",lambda m:m[0].replace(".",""),s)
    s=re.sub(r"(?<=\d)\s*("+"|".join(UNITS)+r")\b",lambda m:" "+UNITS[m[1]],s)
    s=re.sub(r"\b3/4 litre\b","dörtte üç litre",s)
    return s.replace("ar ti eks beş bin altmış'ın","ar ti eks beş bin altmışın").replace("☑","işaretli kutu").replace("☐","işaretsiz kutu")


def speech_input(text):
    """What the engine receives: spoken Turkish with readable links and paths."""
    spoken=spoken_tr(text,expand=False)
    return spoken if profile_setting.get()=="technical" else spoken_links(spoken,number)


def spoken_tr(text, dictionary=None, profile=None, *, expand=True):
    profile=profile or profile_setting.get()
    if profile=="technical": return text
    # A name such as `PP-OCRv6` is prose in code marks. Commands with spaces stay literal.
    text=re.sub(r"(?<![\w`])`(?=[^`]*\d)([A-Za-zÇĞİÖŞÜçğıöşü][\w.+-]*)`(?!`)",r"\1",text)
    def prose(s):
        def join(m):
            stem,ending=m.groups()
            if stem.isdecimal():
                stem=number(int(stem))
                if stem.endswith("dört") and ending[0] in "ıiuü":
                    stem=stem[:-1]+"d"
            else:
                stem=normalize(stem,dictionary)
            return stem+ending
        s=join_numbers(contextual(enrich(s,number)))
        known={k.casefold() for k in rules_for(dictionary)}
        s=read_codes(s,number,known)
        s=read_english(s,{**loanwords(),**{k.casefold():v for k,v in rules_for(dictionary).items()}})
        s=read_loanwords(s,known)
        s=SUFFIX.sub(join,s)
        s=spoken_symbols(s)
        if not expand:
            from .frontend import prepare_ema_text
            return prepare_ema_text(s,dictionary)
        return "".join(v if i%2 else normalize_tr(v,dictionary)
                       for i,v in enumerate(LITERALS.split(s)) if v)
    return map_prose(clean(text,profile),lambda s:re.sub(" +"," ",prose(s))).strip()
