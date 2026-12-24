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
              "html": "eyç tii em el", "htm": "eyç tii em", "css": "si es es", "js": "cey es", "ts": "ti es", "py": "pay",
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


# --- Codes: words that mix letters and digits, and capitals that cannot be pronounced ---
# The speech engine's own normalizer spells these sign by sign ("kesme", "tire"), so they never reach it.
LETTERS = dict(zip("abcçdefgğhıijklmnoöpqrsştuüvwxyz",
                   "a be ce çe de e fe ge yumuşak_ge he ı i je ka le me ne o ö pe kü re se şe te u ü ve dabılyu iks ye ze".split()))
MODEL_LETTERS = {"F": "ef", "L": "el", "M": "em", "N": "en", "R": "ar", "S": "es"}
UNITS = {"hz": "hertz", "khz": "kilohertz", "mhz": "megahertz", "ghz": "gigahertz", "kbps": "kilobit", "mbps": "megabit",
         "gbps": "gigabit", "fps": "kare", "mah": "miliamper saat", "kwh": "kilovat saat", "kw": "kilovat", "x": "kat"}
_PLAIN_UNIT = re.compile(r"\d+(?:[.,]\d+)*(?:[KMGT]?B|kg|gr?|mg|m[lm]|[ck]?m|cl|l|lt|km/[hs]a?|TL|USD|EUR|[CFVW]|dk|sn|sa|ms|px|[ap]m)", re.I)
_CODE = re.compile(r"(?<![\w'’@/\\.])(\w+(?:[-_.:/+]\w+)*)(?:" + Q + r"([a-zçğıöşü]{1,8})(?!\w))?")
_BARE_DOMAIN = re.compile(r"(?<![\w@./\\:-])([A-Za-z0-9][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)*)\.(com|net|org|ai|io|dev|app|gg|tv|me|co|edu|gov|tr|info|xyz)"
                          r"(?:" + Q + r"([a-zçğıöşü]{1,8}))?(?![\w@/:-]|\.\w)")
_CAPITALS = re.compile(r"(?<![\w'’.])([A-ZÇĞİÖŞÜ]{2,6})(?:" + Q + r"([a-zçğıöşü]{1,8}))?(?![\w.])")
_NOT_LETTERS = {"TL", "KM", "CM", "MM", "KG", "GR", "ML", "KB", "MB", "GB", "TB"}
# Capitals with a vowel are usually shouted words (ÜST, TÜRK, SPOR); only these are initials.
_INITIALS = set("GPU CPU NPU UTF SHA ABC USB API URL IDE UDP ABD AVM IBM ISO EKG".split())


def _lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def _names(run):
    return " ".join(LETTERS.get(c, c).replace("_", " ") for c in ("i" if x == "I" else _lower(x) for x in run))


def _sayable(run):
    """A Turkish reader would say it as a word: it has a vowel and no awkward cluster."""
    w = _lower(run)
    v = "aeıioöuüâîû"
    if not any(c in v for c in w) or len(w) < 3:
        return False
    if not run.isupper() or len(w) > 4:
        return True
    return not re.match(rf"[^{v}]{{2}}", w) and not re.search(rf"[^{v}]{{2}}$|[^{v}]{{3}}", w)


def domain(m):
    """claude.ai as it is said: the name stays for the dictionary, the ending is spoken."""
    parts = m[1].split(".")
    ends = [DOMAINS.get(p.lower(), p) for p in parts[1:] + [m[2]]]
    return attach(" nokta ".join([parts[0]] + ends), m[3])


def _figures(d, number):
    return " ".join(number(int(c)) for c in d) if len(d) > 6 or len(d) > 1 and d[0] == "0" else number(int(d))


def say_code(core, suffix, number, known=(), said=False):
    """Spoken form of one code. Letter runs in `known` stay as written for the pronunciation dictionary.
    `said`: the word version already stands before it."""
    parts = re.findall(r"[^\W\d_]+|\d+|[^\w]|_", core)
    runs = [p for p in parts if p.isalnum()]
    if len(parts) == len(runs) and len(core) >= 6 and (len(runs) > 4 or len(runs) > 2 and re.fullmatch(r"[0-9a-f]+", core)):
        parts = list(core)  # a hash or serial number
    out = []
    for i, p in enumerate(parts):
        after = parts[i + 1] if i + 1 < len(parts) else ""
        if p.isdigit():
            out.append(_figures(p, number))
        elif p.isalpha():
            version = p[-1] in "vV" and after.isdigit() and (len(p) == 1 or p[:-1].isupper() and p[-1] == "v")
            word = p[:-1] if version else p
            if word:
                before = parts[i - 1] if i else ""
                if len(word) == 1 and word in MODEL_LETTERS and after.isdigit() and not i:
                    out.append(MODEL_LETTERS[word])  # F5, S25, M4
                    continue
                if before.isdigit() and word.lower() in UNITS:
                    out.append(UNITS[word.lower()])
                else:
                    out.append(word if word.lower() in known or _lower(word) in known or _sayable(word) else _names(word))
            if version and not said:
                out.append("versiyon")
        elif p == "." and i and after:
            out.append("nokta")
    if not out:
        return core
    if suffix:
        last = out[-1]
        # A word left for the dictionary keeps its apostrophe; everything else is joined as it is heard.
        out[-1] = last + "'" + suffix if last.lower() in known else attach(last, suffix)
    return " ".join(out)


def read_codes(text, number, known=()):
    """Replace every code in prose. Plain quantities, dates and times are left to the number rules."""
    # A name of several words (VS Code) belongs to the dictionary as a whole.
    phrases = [k for k in known if " " in k]

    def held(m):
        return any(a <= m.start() < b for a, b in spans)

    def names(value):
        low = value.lower()
        return [(m.start(), m.end()) for k in phrases if k in low
                for m in re.finditer(r"(?<!\w)" + re.escape(k) + r"(?!\w)", low)] if len(low) == len(value) else []

    def code(m):
        core, suffix = m[1], m[2]
        if held(m):
            return m[0]
        if core.lower() in known or _PLAIN_UNIT.fullmatch(core) or not re.search(r"\d", core):
            return m[0]
        if re.search(r"[^\W\d_]", core):
            return say_code(core, suffix, number, known, bool(re.search(r"(?i)\b(?:sürüm\w*|versiyon\w*|version)\s*$", m.string[:m.start()])))
        if re.fullmatch(r"\d+(?:\.\d+){2,}", core) and not re.fullmatch(r"\d{1,3}(?:\.\d{3})+|\d{1,2}\.\d{1,2}\.\d{2,4}", core) \
                or suffix and re.fullmatch(r"\d+\.\d{1,2}", core):
            return say_code(core, suffix, number, known)
        return m[0]

    def capitals(m):
        run = m[1]
        if held(m):
            return m[0]
        whole = re.search(r"[\w-]*$", m.string[:m.start()])[0] + re.match(r"[\w-]*", m.string[m.start():])[0]
        if whole.lower() in known or run.lower() in known or _lower(run) in known or run in _NOT_LETTERS \
                or re.search("[AEIİOÖUÜ]", run) and run not in _INITIALS or run != "CD" and re.fullmatch(r"[IVXLCDM]+", run):
            return m[0]
        return attach(_names(run), m[2]) if m[2] else _names(run)
    text = re.sub(r"(?m)^[ \t]*\|?[ \t:|-]*-{3,}[ \t:|-]*$", "", text)  # the ruler of a table
    # Quotes and backticks around a name belong to the eye, not to the ear.
    text = re.sub(r"(?<!\w)[`\"“”]([\w][\w.+/:-]*)[`\"“”](?=" + Q + r"[a-zçğıöşü]+\b)", r"\1", text)
    text = re.sub(r"(?<!`)`([^`\n]{1,80})`(?!`)", r"\1", text)
    text = re.sub(r"(?<=\w) (?=" + Q + r"(?:[ndt]?[ae]n?|[ny]?[ıiuü]n?|y?l[ae]|[ıiuü]nc[ıiuü])\b)", "", text)
    text = re.sub(r"\bChat GPT\b", "ChatGPT", text)
    text = _BARE_DOMAIN.sub(domain, text)
    text = re.sub(r"\b[Vv]er\.\s*(?=\d)", "versiyon ", text)
    # The key: written DEL, or Del next to the word key. The small word is a Turkish verb.
    text = re.sub(r"(?<![\w'’])(?:DEL|Del(?=\s+(?:tuş|key)|" + Q + r"))(?:" + Q + r"([a-zçğıöşü]{1,8}))?(?!\w)", lambda m: attach("dilit", m[1]), text)
    spans = names(text)
    text = _CODE.sub(code, text)
    spans = names(text)
    return _CAPITALS.sub(capitals, text)


_SIGN_NAMES = re.compile(r"\b(?:ters kesme|kesme|tire|alt çizgi|ters eğik çizgi|eğik çizgi|dikey çizgi|çift tırnak|tek tırnak|tırnak|"
                         r"(?:aç|kapat) (?:köşeli |süslü )?parantez|(?:aç|kapat) (?:köşeli|süslü) parantez|yıldız işareti|şapka)\b")


def spoken_result(source, result, number):
    """Text of a normalizer-tr result with nothing spelled sign by sign: the last guard before the voice.
    A sign is named only when it is all there is to read."""
    if not re.search(r"\w", source):
        return result.normalized_text
    raw = source.encode("utf-8")
    out = []
    for s in result.segments:
        text = s.text
        if str(s.kind).endswith("fallback"):
            piece = raw[s.start_byte:s.end_byte].decode("utf-8", "ignore")
            span = re.fullmatch(r"([~≈]?)\s*(\d{1,9})\s*[-–—/]\s*(\d{1,9})", piece)
            if re.search(r"[^\W\d_]", piece):
                m = re.fullmatch(r"(.*?)(?:" + Q + r"([a-zçğıöşü]{1,8}))?", piece, re.S)
                text = say_code(m[1], m[2], number)
            elif span and "/" not in piece and int(span[2]) < int(span[3]):
                text = ("yaklaşık " if span[1] else "") + number(int(span[2])) + " ila " + number(int(span[3]))
            else:
                text = re.sub(r"\btilde\b", "yaklaşık" if re.search(r"~\s*\d", piece) else " ", _SIGN_NAMES.sub(" ", text))
                if "|" in piece:
                    text = ", " + text
        out.append(text)
    return re.sub(r"[ \t]{2,}", " ", re.sub(r"(?:\s*,){2,}", ",", "".join(out))).strip(" ,") or result.normalized_text


def guard_engine():
    """Put `spoken_result` inside EMA's own text stage. Call once, before the model is created."""
    from ema_lightning import frontend
    if getattr(frontend.Frontend, "reads_codes", False):
        return
    plain = frontend.Frontend.spoken

    def spoken(self, text):
        try:
            result = self.normalizer.normalize(text, ambiguity_policy=frontend.POLICY)
            if not result.fallback_used:
                return result.normalized_text
            return spoken_result(text, result, lambda n: self.normalizer.normalize(str(n)).normalized_text)
        except Exception:
            return plain(self, text)
    frontend.Frontend.spoken = spoken
    frontend.Frontend.reads_codes = True
