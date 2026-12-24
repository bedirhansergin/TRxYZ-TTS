"""Everyday Turkish notation and loanwords, shared by the reader and the standalone frontend."""
import datetime
import json
import re
from pathlib import Path
from urllib.parse import unquote

try:
    from .eriora_text import map_prose
except ImportError:
    from eriora_text import map_prose

MONTHS = ("", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
          "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
Q = "['’‘ʼ]"
END = r"(?:" + Q + r"([a-zçğıöşü]+))?"
STOP = r"(?![\w])"
HIGH = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}
ORDINALS = {"sıfır": "sıfırıncı", "bir": "birinci", "iki": "ikinci", "üç": "üçüncü", "dört": "dördüncü",
            "beş": "beşinci", "altı": "altıncı", "yedi": "yedinci", "sekiz": "sekizinci", "dokuz": "dokuzuncu",
            "on": "onuncu", "yirmi": "yirminci", "otuz": "otuzuncu", "kırk": "kırkıncı", "elli": "ellinci",
            "altmış": "altmışıncı", "yetmiş": "yetmişinci", "seksen": "sekseninci", "doksan": "doksanıncı",
            "yüz": "yüzüncü", "bin": "bininci"}
CASES = (
    (("ın", "in", "un", "ün", "nın", "nin", "nun", "nün"), "genitive"),
    (("ı", "i", "u", "ü", "yı", "yi", "yu", "yü"), "accusative"),
    (("a", "e", "ya", "ye"), "dative"),
    (("da", "de", "ta", "te"), "locative"),
    (("dan", "den", "tan", "ten"), "ablative"),
    (("la", "le", "yla", "yle"), "with"),
    (("sı", "si", "su", "sü"), "possessive"),
    (("dır", "dir", "dur", "dür", "tır", "tir", "tur", "tür"), "copula"),
)
CASE = {suffix: name for group, name in CASES for suffix in group}


def attach(word, suffix, possessed=False):
    """Join a written suffix to the word as it is heard. `possessed` marks compounds such as gece yarısı."""
    if not suffix:
        return word
    last = word.split()[-1].lower()
    v = next((c for c in reversed(last) if c in HIGH), "e")
    hi, lo = HIGH[v], "a" if v in "aıou" else "e"
    open_end, hard = last[-1] in HIGH, "t" if last[-1] in "fstkçşhp" else "d"
    kind = CASE.get(suffix)
    if possessed and kind in ("accusative", "dative", "locative", "ablative"):
        return word + "n" + {"accusative": hi, "dative": lo, "locative": "d" + lo, "ablative": "d" + lo + "n"}[kind]
    end = {"genitive": ("n" if open_end else "") + hi + "n", "accusative": ("y" if open_end else "") + hi,
           "dative": ("y" if open_end else "") + lo, "locative": hard + lo, "ablative": hard + lo + "n",
           "with": ("y" if open_end else "") + "l" + lo, "possessive": ("s" if open_end else "") + hi,
           "copula": hard + hi + "r"}.get(kind, suffix)
    if last == "dört" and end[0] in HIGH:
        word = word[:-1] + "d"
    return word + end


def ordinal(n, number):
    words = number(n).split()
    return " ".join(words[:-1] + [ORDINALS.get(words[-1], words[-1] + "ıncı")])


def _decimal(raw, number):
    whole, _, part = raw.replace(".", ",").partition(",")
    return number(int(whole)) + (" virgül " + " ".join(number(int(c)) for c in part) if part else "")


ROMAN = {"I": 1, "V": 5, "X": 10}
RULERS = (r"(?:Abd[üu]l\w*|Murat|Murad|Mehmet|Mehmed|Selim|S[üu]leyman|Mustafa|Ahmet|Ahmed|Mahmut|Mahmud|Osman|"
          r"Bayezid|Beyazıt|Beyaz[ıi]d|[İI]brahim|Louis|Charles|William|Henry|Elizabeth|George|Edward|Richard|"
          r"Napolyon|Nikolay|Petro|Katerina|Wilhelm|Friedrich|Karl|James|Jean|John|Paul|Pius|Ramses)")
ERAS = r"(?:Dünya Savaşı|Meşrutiyet|Viyana|Balkan|Haçlı|Körfez|Cumhuriyet|Uluslararası|Ulusal|Olağan|Bölge|Ordu|Kolordu)"
NUMBERED = (r"(?:Dünya Savaşı|Lig|Cadde|Cad\.|Sokak|Sok\.|Bölge|Noter|Asliye|İcra|Ağır Ceza|Sulh|Levent|Ordu|Kolordu|"
            r"Uluslararası|Ulusal|Olağan|Etap|Balkan|Viyana|"
            r"(?:kişi|lig|dünya|cadde|sokak|sezon|çeyrek|yarı|dönem|yıl|bölge|dakika|saniye|set|maç|etap|grup|nesil|"
            r"kuşak|sürüm|baskı|ünite|soru|paragraf|satır|sütun|derece|boyut|el|kalite|kısım|perde|yüzyıl|ay|bölüm|"
            r"bölümü|sezonu|oyuncu|takım|sırada|kere|defa|parti|ders|konu|örnek|şube|köprü|gözlem|deneme)\w*)")
COUNTED = (r"(?:izlen\w*|görüntüle\w*|takip\w*|abone\w*|beğen\w*|yorum\w*|üye\w*|kullanıcı\w*|indirme\w*|oynat\w*|"
           r"paylaşım\w*|yanıt\w*|satış\w*|dinle\w*|tıklama\w*|oy\b|kişi\w*)")
SPORT = re.compile(r"\b(?:maç\w*|skor\w*|gol\w*|galip\w*|galibiyet\w*|yen(?:di|ildi|erek|ip)\w*|mağlup\w*|berabere\w*|"
                   r"devre\w*|deplasman\w*|lig\w*|tur atla\w*|şampiyon\w*|set\w*)\b", re.I)
MONTH_NAMES = {m.lower() for m in MONTHS[1:]}
SCALE = {"K": "bin", "k": "bin", "B": "bin", "M": "milyon", "Mn": "milyon", "mn": "milyon", "Mr": "milyar", "mr": "milyar"}
ABBREVIATIONS = (
    (r"Arş\.\s*Gör\.", "Araştırma Görevlisi"), (r"Öğr\.\s*Gör\.", "Öğretim Görevlisi"),
    (r"Öğr\.\s*Üyesi", "Öğretim Üyesi"), (r"Yrd\.\s*Doç\.", "Yardımcı Doçent"), (r"Doç\.", "Doçent"),
    (r"(?<!\d )Sn\.(?=\s*[A-ZÇĞİÖŞÜ])", "Sayın"), (r"Av\.(?=\s*[A-ZÇĞİÖŞÜ])", "Avukat"),
    (r"Uzm\.(?=\s*[A-ZÇĞİÖŞÜ])", "Uzman"), (r"(?<!\d )(?<!\d)Hz\.(?=\s*[A-ZÇĞİÖŞÜ])", "Hazreti"),
    (r"M\.\s?Ö\.", "milattan önce"), (r"M\.\s?S\.", "milattan sonra"), (r"(?<=\w )vd\.", "ve diğerleri"),
    (r"yy\.", "yüzyıl"), (r"A\.\s?Ş\.", "anonim şirketi"),
)
EMOTICONS = {":)": "gülümseme", ":-)": "gülümseme", "=)": "gülümseme", ";)": "göz kırpma", ";-)": "göz kırpma",
             ":D": "kahkaha", ":-D": "kahkaha", "xD": "kahkaha", "XD": "kahkaha", ":(": "üzgün yüz", ":-(": "üzgün yüz",
             ":'(": "ağlayan yüz", ":P": "dil çıkaran yüz", ":-P": "dil çıkaran yüz", ":p": "dil çıkaran yüz",
             ":O": "şaşkın yüz", "<3": "kalp", "¯\\_(ツ)_/¯": "omuz silkme"}
_EMOTICON = re.compile(r"(?<!\S)(" + "|".join(re.escape(k) for k in sorted(EMOTICONS, key=len, reverse=True)) + r")(?=\s|[.,!?]|$)")
EXTENSIONS = {"pdf": "pe de fe", "txt": "te iks te", "docx": "dok iks", "doc": "dok", "xlsx": "eksel", "xls": "eksel",
              "pptx": "pe pe te iks", "csv": "si es vi", "json": "ceysın", "xml": "eks em el", "yaml": "yemıl", "yml": "yemıl",
              "html": "eyç ti em el", "htm": "eyç ti em", "css": "si es es", "js": "cey es", "ts": "ti es", "py": "pay",
              "pyw": "pay dabılyu", "ps1": "pe es bir", "bat": "bat", "cmd": "ce me de", "exe": "ekse", "msi": "em es ay",
              "dll": "di el el", "zip": "zip", "rar": "rar", "7z": "yedi zet", "jpg": "jeypeg", "jpeg": "jeypeg",
              "png": "pe en ge", "gif": "gif", "webp": "veb pi", "svg": "es vi ci", "mp3": "em pe üç", "mp4": "em pe dört",
              "mkv": "em ka ve", "wav": "veyv", "flac": "flak", "md": "em di", "log": "log", "ini": "ini", "apk": "a pe ke",
              "ipa": "i pe a", "iso": "iso", "srt": "es ar ti", "lnk": "kısayol"}
_FILE = re.compile(r"(?<![\w.@/\\])([\w][\w-]*(?:\.[\w-]+)*?)\.(" + "|".join(sorted(EXTENSIONS, key=len, reverse=True)) + r")" + END + r"(?![\w/\\])")
PICTURE = "[\U0001F300-\U0001F3FA\U0001F400-\U0001FAFF\u2600-\u27BF\u2B50\u2B55]\ufe0f?"


def _file(m, number):
    stem = re.sub(r"[_\-.]+", " ", m[1])
    stem = re.sub(r"(?<=[a-zçğıöşü])(?=[A-ZÇĞİÖŞÜ])|(?<=[^\W\d])(?=\d)|(?<=\d)(?=[^\W\d])", " ", stem)
    words = []
    for w in stem.split():
        if w.isdecimal():
            words.append(number(int(w)) if len(w) < 5 and (w == "0" or w[0] != "0") else " ".join(number(int(c)) for c in w))
        elif w == "README":
            words.append("ridmi")
        else:
            words.append(w.replace("I", "ı").replace("İ", "i").lower() if w.isupper() and len(w) > 4 else w)
    return attach(" ".join(words) + " nokta " + EXTENSIONS[m[2]], m[3])


def _clock(h, m, suffix, number):
    h, m = int(h), int(m)
    if h == 0 and m == 0:
        return attach("gece yarısı", suffix, possessed=True)
    return attach(number(h) + ("" if m == 0 else (" sıfır " if m < 10 else " ") + number(m)), suffix)


def _digits(p, number):
    def pair(value):
        return " ".join(["sıfır"] * (len(value) - len(value.lstrip("0"))) + ([number(int(value))] if value.strip("0") else []))

    def lead(m, midnight=False):
        return "" if midnight or re.search(r"(?i)\bsaat\w*\s*:?\s*$", p[:m.start()]) else "saat "

    def hours(m):
        a = number(int(m[1])) + ("" if m[2] == "00" else (" sıfır " if m[2][0] == "0" else " ") + number(int(m[2])))
        b = number(int(m[3])) + ("" if m[4] == "00" else (" sıfır " if m[4][0] == "0" else " ") + number(int(m[4])))
        near = re.match(r"\s*aras", p[m.end():])
        return lead(m) + a + (" ile " if near else " ila ") + b

    p = re.sub(r"(?<![\w:./-])([01]?\d|2[0-3]):([0-5]\d)\s*[-–—]\s*([01]?\d|2[0-4]):([0-5]\d)(?![\w:./-])", hours, p)
    p = re.sub(r"(?<![\w:./-])([01]?\d|2[0-3]):([0-5]\d)" + Q + r"([a-zçğıöşü]+)" + STOP,
               lambda m: lead(m, int(m[1] + m[2]) == 0) + _clock(m[1], m[2], m[3], number), p)

    def money(m):
        whole, part, suffix = int(m[1].replace(".", "")), int(m[2]), m[3]
        value = number(whole) + " Türk lirası"
        return attach(value + " " + number(part) + " kuruş", suffix) if part else attach(value, suffix, possessed=True)
    p = re.sub(r"(?<![\w.,])(\d{1,3}(?:\.\d{3})+|\d{1,9}),(\d{2})\s*(?:TL|₺)" + Q + r"([a-zçğıöşü]+)" + STOP, money, p)

    def date(m):
        d, mo, y = int(m[1]), int(m[2]), int(m[3])
        try:
            datetime.date(y, mo, d)
        except ValueError:
            return m[0]
        return attach(number(d) + " " + MONTHS[mo] + " " + number(y), m[4])
    p = re.sub(r"(?<![\w./-])(\d{1,2})[./](\d{1,2})[./](\d{4})" + Q + r"([a-zçğıöşü]+)" + STOP, date, p)

    p = re.sub(r"(?<![\w./-])((?:19|20)\d\d)\s*[-–]\s*((?:19|20)\d\d)(?=\s+(yıl|dönem|sezon|eğitim|öğretim|aras))",
               lambda m: number(int(m[1])) + (" ile " if re.match(r"\s+(?:yıl\w*\s+)?aras", p[m.end():]) else " ila ")
               + number(int(m[2])) if int(m[1]) < int(m[2]) else m[0], p)
    p = re.sub(r"(?<![\w.,/-])(\d{1,6})\s*[-–]\s*(\d{1,6})(?=\s+(?:\w+\s+)?aras[ıi])",
               lambda m: number(int(m[1])) + " ile " + number(int(m[2])), p)

    def landline(m):
        groups = ["sıfır " + number(int(m[1])), pair(m[2]), pair(m[3]), pair(m[4])]
        return ("artı doksan " if m[0].startswith("+") else "") + ", ".join(groups if not m[0].startswith("+") else [number(int(m[1]))] + groups[1:])
    p = re.sub(r"(?<![\w+(.,/-])(?:0\s?\(|\(0|\+90\s?\()([2-58]\d{2})\)\s?(\d{3})[ -]?(\d{2})[ -]?(\d{2})(?![\w./-])", landline, p)
    p = re.sub(r"(?<![\w+(.,/-])0([2-48]\d{2})[ -](\d{3})[ -](\d{2})[ -](\d{2})(?![\w./-])", landline, p)

    p = re.sub(r"(?<![\w.+-])(45|90|105|120)\s?\+\s?(\d{1,2})" + END + r"(?![\w=+])",
               lambda m: attach(number(int(m[1])) + " artı " + number(int(m[2])), m[3]), p)

    def score(m):
        a, b = int(m[1]), int(m[2])
        left = re.findall(r"[^\W\d_]+$", p[:m.start()].rstrip())
        right = re.match(r"\s+([^\W\d_]+)", p[m.end():])
        teams = left and right and left[0][0].isupper() and right[1][0].isupper() and not (
            {left[0].lower(), right[1].lower()} & MONTH_NAMES)
        clause = re.split(r"[.!?;\n]", p[:m.start()])[-1][-80:] + " " + re.split(r"[.!?;\n]", p[m.end():])[0][:80]
        unit = right and re.match(r"(?:saat|gün|hafta|ay|yıl|dakika|saniye|kişi|yaş|adet|metre|kilo|puan|lira)", right[1])
        if max(a, b) > 30 or unit or not (teams or SPORT.search(clause)):
            return m[0]
        return attach(number(a) + " " + number(b), m[3])
    p = re.sub(r"(?<![\w.,/:+-])(\d{1,2})\s?[-–]\s?(\d{1,2})" + END + r"(?![\w./:-]\w|\w)", score, p)

    p = re.sub(r"(?<![\w.,/-])(\d{1,4}(?:[.,]\d{1,2})?)\s?(Mn|Mr|mn|mr|K|k|M|B)\+?(?=\s+" + COUNTED + ")",
               lambda m: _decimal(m[1], number) + " " + SCALE[m[2]], p)

    supers = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
    p = re.sub(r"(?<![\w.,])(\d{1,9}|[xyzn])([⁰¹²³⁴⁵⁶⁷⁸⁹]{1,3})(?!\w)(?:\s*=\s*(\d{1,9})(?![\w.,]))?",
               lambda m: (number(int(m[1])) if m[1].isdecimal() else {"x": "iks", "y": "ye", "z": "ze", "n": "ne"}[m[1]])
               + " üzeri " + number(int(m[2].translate(supers))) + (" eşittir " + number(int(m[3])) if m[3] else ""), p)
    names = {"+": "artı", "-": "eksi", "−": "eksi", "x": "çarpı", "X": "çarpı", "×": "çarpı", "*": "çarpı",
             "/": "bölü", "÷": "bölü", ":": "bölü", "=": "eşittir"}

    def equation(m):
        return " ".join(number(int(t)) if t.isdecimal() else names[t] for t in re.findall(r"\d+|[^\s\d]", m[0]))
    p = re.sub(r"(?<![\w.,/:+-])\d{1,9}(?:\s*[+\-−xX×*/÷:]\s*\d{1,9}){1,6}\s*=\s*\d{1,9}(?![\w/:]|[.,]\d)", equation, p)

    p = re.sub(r"(?<![\w./,:-])(\d{1,4})\.(?=\s+" + NUMBERED + r"\b)", lambda m: ordinal(int(m[1]), number), p)
    p = re.sub(r"(?<!\w)([Ww]indows\s+1[01]\s+)(2\d)H([12])(?!\w)", lambda m: m[1] + number(int(m[2])) + " he " + number(int(m[3])), p)
    return p


def _roman(p, number):
    def convert(m):
        values = [ROMAN[c] for c in m[1]]
        n = sum(-v if any(v < w for w in values[i + 1:i + 2]) else v for i, v in enumerate(values))
        return ordinal(n, number)
    p = re.sub(r"(?<![\w.])([IVX]{2,6})\.(?=\s+(?:" + RULERS + "|" + ERAS + r"))", convert, p)
    return re.sub(r"(?<![\w.])([IVX])\.(?=\s+(?:" + RULERS + "|" + ERAS + r"))", convert, p)


def enrich(p, number, emoji=True):
    """Resolve notation before the older numeric rules see it. Ambiguous text is returned unchanged."""
    if emoji:
        p = _EMOTICON.sub(lambda m: EMOTICONS[m[1]], p)
        p = re.sub(r"(?<!\S)(★{1,5})(☆{1,4})(?![★☆])", lambda m: (number(len(m[1] + m[2])) + " üzerinden " + number(len(m[1])) + " yıldız")
                   if len(m[1] + m[2]) in (5, 10) else m[0], p)
        p = re.sub(r"(?:⭐\ufe0f?){2,10}|★{2,10}", lambda m: " " + number(len(m[0].replace("\ufe0f", ""))) + " yıldız ", p)
        p = re.sub("(" + PICTURE + r")\1{1,}(?!\u200d|[\U0001F3FB-\U0001F3FF])",
                   lambda m: m[1] + " " + number(len(m[0]) // len(m[1])) + " kez ", p)
    # Separators and breadcrumbs: Ayarlar > Gizlilik is a pause, 5 > 3 stays a comparison.
    p = re.sub(r"(?<=\S)[ \t]+[•·|»›][ \t]+(?=\S)|(?<=[^\W\d_]{2})[ \t]+>[ \t]+(?=[^\W\d_]{2})", ", ", p)
    # The engine names a parenthesis next to a number; in a sentence it is only a pause.
    p = re.sub(r"[ \t]+\((?=[^()\n]*\d)(?=[^()\n]*[^\W\d_]{3})([^()\n]{4,120})\)(\s*[.,;:!?]|\s*$)?",
               lambda m: ", " + m[1].strip() + (m[2] if m[2] is not None else ","), p)
    for pattern, spoken in ABBREVIATIONS:
        p = re.sub(r"(?<![\w.])" + pattern + END,
                   lambda m, spoken=spoken: attach(spoken, m[1], possessed=spoken.endswith("şirketi")), p)
    p = _roman(p, number)
    p = _FILE.sub(lambda m: _file(m, number), p)
    p = re.sub(r"(?<![\w@.])@([A-Za-z_][\w.]{1,29})(?<!\.)", lambda m: "et " + re.sub(r"[_.]+", " ", m[1]), p)
    p = re.sub(r"([abcçdefgğhıijklmnoöprsştuüvyz])\1{2,}", r"\1\1", p)
    return _digits(p, number) if re.search(r"\d", p) else p


_NUMBER_WORDS = (r"(?:sıfır|bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan|"
                 r"yüz|bin|milyon|milyar|trilyon|kuruş)")


def join_numbers(text):
    """Numbers expanded by any earlier rule still need the suffix that was written after the digits."""
    return re.sub(r"(?<!\w)(" + _NUMBER_WORDS + ")" + Q + r"([a-zçğıöşü]{1,8})" + STOP, lambda m: attach(m[1], m[2]), text)


def loanwords():
    return json.loads(Path(__file__).with_name("loanwords.json").read_text(encoding="utf-8"))


def mark_plurals(text, words):
    """updateler and update'ler are the same word; give the dictionary step a visible stem."""
    return re.sub(r"(?<![\w'’])([A-Za-z]{4,})(l[ae]r[a-zçğıöşü]{0,8})(?!\w)",
                  lambda m: m[1] + "'" + m[2] if m[1].casefold() in words else m[0], text)


def read_loanwords(text, skip=()):
    """For frontends without the reader's own dictionary pass. `skip` holds casefolded user entries."""
    words = {k: v for k, v in loanwords().items() if k not in skip}
    pattern = r"(?<![\w'’])(" + "|".join(re.escape(k) for k in sorted(words, key=len, reverse=True)) + ")" + END + STOP
    return re.sub(pattern, lambda m: attach(words[m[1].casefold()], m[2]), mark_plurals(text, words), flags=re.I)


DOMAINS = {"com": "kom", "tr": "te re", "io": "ay o", "ai": "ey ay", "dev": "dev"}
_LINK = re.compile(r"(?:https?://|www\.)[^\s<>\"“”]+", re.I)


_PATH = re.compile(r"(?<!\w)([A-Za-z]):\\([^\s<>\"|?*]+)")


def spoken_links(text, number, limit=3):
    """Say where a link goes instead of spelling its scheme and tracking parameters."""
    def say(m):
        raw = m[0]
        tail = re.search(r"[.,;:!?)\]}'’]+$", raw)
        tail = tail[0] if tail else ""
        body = re.sub(r"(?i)^(?:https?://)?(?:www\.)?", "", raw[:len(raw) - len(tail)] if tail else raw)
        body, extra = re.match(r"([^?#]*)(.*)", body).groups()
        host, *path = [s for s in body.split("/") if s] or [""]
        if not host:
            return raw
        host, _, port = host.partition(":")
        out = " nokta ".join(DOMAINS.get(s.lower(), s) for s in host.split(".")) + (" port " + port if port else "")
        parts = [re.sub(r"[-_.+]+", " ", unquote(s)).strip() for s in path]
        shown = [s for s in parts[:limit] if s and len(s) <= 60]
        if shown:
            out += " bölü " + " bölü ".join(shown)
        if len(shown) < len(parts) or extra:
            out += ", bağlantının devamı var"
        return out + tail
    def path(m):
        parts = [s for s in m[2].split("\\") if s]
        parts = [_FILE.sub(lambda f: _file(f, number), s) for s in parts]
        return " ters bölü ".join([m[1].upper() + " sürücüsü"] + parts)
    return _PATH.sub(path, _LINK.sub(say, text))


def smart_prose(text, number, emoji=True):
    return map_prose(text, lambda p: enrich(p, number, emoji))
