"""Context-sensitive reading of selected symbols; no generic Unicode names."""
import re,unicodedata
OPERATORS={"≤":"küçük veya eşit","≥":"büyük veya eşit","≠":"eşit değil","≈":"yaklaşık","±":"artı eksi","×":"çarpı","÷":"bölü","→":"sağ ok","←":"sol ok","✓":"onay işareti","✔":"onay işareti","✗":"çarpı işareti","⚠":"uyarı","©":"telif hakkı","®":"tescilli marka"}
def _symbols(text):
    text=unicodedata.normalize("NFC",text)
    text=re.sub(r"[\uFE0E\uFE0F\u200B\u200E\u200F\u202A-\u202E\u2066-\u2069]","",text)
    text=re.sub(r"(?<=\d)\s*([+*=<>])\s*(?=\d)",lambda m:" "+{"+":"artı","*":"çarpı","=":"eşittir","<":"küçüktür",">":"büyüktür"}[m[1]]+" ",text)
    text=re.sub(r"(?<=\d)°(?=[CF])"," derece ",text)
    text=text.replace("€"," euro ").replace("₺"," Türk lirası ").replace("£"," sterlin ")
    return "".join(" "+OPERATORS[c]+" " if c in OPERATORS else c for c in text)

def spoken_symbols(text):
    # Keep web addresses and email text intact for downstream normalization.
    protected=r"((?i:https?://[^\s]+|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}))"
    return "".join(part if i%2 else _symbols(part) for i,part in enumerate(re.split(protected,text)))
