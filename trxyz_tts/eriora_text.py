"""Shared between the Windows reader and the standalone speech frontend."""
import re
import unicodedata

LITERAL = re.compile(
    r"(```[\s\S]*?(?:```|\Z)|(?<!\w)`[^`\n]*`|(?:https?://|www\.|[A-Za-z]:[\\/]|\\\\)\S+"
    r"|[\w.+-]+@[\w.-]+\.\w+|(?m:^[ \t]*(?:(?:def|class|import|from|SELECT|git|pip|python|function)\s|"
    r"[A-Za-z_]\w*\s*=|[^\W\d]\w*\(|\$|PS>).*?$))", re.I)
MARK = re.compile(r"(?m)^[ \t]*(?:#{1,6}|[•◦●○▪▫■□◆◇‣⁃→➜➡✨🔹🔸★*+-])\ufe0f?[ \t]+(?=\S)")
EMPHASIS = re.compile(r"(?<!\w)(\*\*|__|\*)(?=\S)([^*\n]+?)(?<!\s)\1(?!\w)")


def map_prose(text, operation):
    return "".join(piece if i % 2 else operation(piece)
                   for i, piece in enumerate(LITERAL.split(text)))


def clean(text, profile="normal"):
    if profile == "technical":
        return text
    def prose(s):
        s = unicodedata.normalize("NFC", s)
        s = re.sub(r"[\u200b\u200e\u200f\ufeff\u00ad\u2060]", "", s)
        s = re.sub(r"(?<=[\w])[´ʼ＇‘`](?=(?:[ndt]?[ae]n?|[ny]?[ıiuü]n?|y[ae]|n[ıiuü]n|[ıiuü]?nc[ıiuü])\b)", "'", s)
        if profile == "detail":
            return s
        s = re.sub(r"(?m)^[ \t]*(?:-{3,}|_{3,}|\*{3,})[ \t]*$", "", s)
        s = MARK.sub(lambda m: m[0] if m[0].strip()=="□" or (m[0].strip() in "+-*" and s[m.end()].isdigit()) else "", s)
        s = EMPHASIS.sub(r"\2", s)
        return re.sub(r"([!?])\1+", r"\1", s)
    return map_prose(text, prose)


def identifiers(s, number):
    if not re.search(r"\d",s): return s
    def spoken_number(x):
        if len(x)>1 and x.startswith("0"):
            return " ".join(number(int(c)) for c in x)
        return number(int(x))
    def digits(m):
        return " ".join(number(int(c)) for c in m[0] if c.isdecimal())
    s=re.sub(r"(?<![\w+])(?:0|\+90)[ ]?5\d{2}[ ]?\d{3}[ ]?\d{2}[ ]?\d{2}(?!\w)",
             lambda m: ("artı " if m[0].startswith("+") else "") + digits(m),s)
    s=re.sub(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])",
             lambda m: " nokta ".join(spoken_number(x) for x in m[0].split(".")) if all(int(x)<256 for x in m[0].split(".")) else m[0],s)
    s=re.sub(r"\bv(\d{1,9}(?:\.\d{1,9}){1,4})\b",
             lambda m:("" if re.search(r"(?i)\b(?:sürüm\w*|versiyon\w*|version)\s*$",s[:m.start()]) else "versiyon ")+" nokta ".join(spoken_number(x) for x in m[1].split(".")),s)
    s=re.sub(r"\b(\d{1,9})-(\d{1,9})(?= maç skoru\b)",lambda m:number(int(m[1]))+" "+number(int(m[2])),s)
    s=re.sub(r"(?i)\bsayfa\s+(\d{1,4})/(\d{1,4})\b",
             lambda m:"toplam "+number(int(m[2]))+" sayfa, sayfa "+number(int(m[1])) if 0<int(m[1])<=int(m[2]) else m[0],s)
    s=re.sub(r"\b(\d{1,9})–(\d{1,9})\b",lambda m:number(int(m[1]))+" ila "+number(int(m[2])),s)
    return s
