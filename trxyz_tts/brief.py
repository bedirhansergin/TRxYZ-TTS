"""Short spoken answers for two questions: what is this (target) and where am I, what is next (situation).
Pure text building from facts that the caller read from the screen. Nothing is guessed."""
import re
from urllib.parse import unquote, urlsplit

DOMAIN = re.compile(r"(?i)^(?:https?://)?(?:www\.)?([a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,10})(?:/\S*)?$")
SECOND = {"com", "org", "net", "gov", "edu", "gen", "bel", "co", "ac", "k12", "web", "info"}
FILES = {"pdf": "PDF dosyası", "zip": "sıkıştırılmış dosya", "rar": "sıkıştırılmış dosya", "7z": "sıkıştırılmış dosya", "exe": "program dosyası",
         "msi": "program dosyası", "apk": "program dosyası", "docx": "Word belgesi", "doc": "Word belgesi", "xlsx": "Excel dosyası",
         "pptx": "sunu dosyası", "mp3": "ses dosyası", "mp4": "video dosyası", "csv": "tablo dosyası"}
KEYS = (("control", "Kontrol"), ("ctrl", "Kontrol"), ("strg", "Kontrol"), ("shift", "Şift"), ("alt", "Alt"), ("meta", "Windows"),
        ("enter", "Enter"), ("delete", "Delete"), ("del", "Delete"), ("escape", "Eskeyp"), ("esc", "Eskeyp"))


def same(a, b):
    f = lambda t: re.sub(r"\W+", "", (t or "").replace("İ", "i").replace("I", "ı").lower())
    return f(a) == f(b)


def sentence(t):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t if not t or t[-1] in ".?!…" else t.rstrip(",;:") + "."


def clip(t, n):
    t = re.sub(r"\s+", " ", t or "").strip()
    if len(t) <= n:
        return t
    end = max(t.rfind(m, 0, n) for m in (". ", "? ", "! "))
    if end > n * .4:
        return t[:end + 1]
    return t[:max(t.rfind(" ", 0, n - 1), 1)] + "…"


def owner(host):
    """The part of a host name that somebody registered."""
    p = (host or "").lower().rstrip(".").split(".")
    return ".".join(p[-3:] if len(p) > 2 and len(p[-1]) == 2 and p[-2] in SECOND else p[-2:])


def link(text, url, page=""):
    """(where it goes, warning) for a link."""
    try:
        u = urlsplit(url)
        host = (u.hostname or "").removeprefix("www.")
    except ValueError:
        return "", ""
    if u.scheme == "mailto":
        return "E-posta yazma penceresi açar: " + unquote(u.path), ""
    if u.scheme == "tel":
        return "Telefon araması başlatır: " + unquote(u.path), ""
    if u.scheme not in ("http", "https") or not host:
        return "", ""
    try:
        here = (urlsplit(page).hostname or "").removeprefix("www.")
    except ValueError:
        here = ""
    warning = ""
    shown = DOMAIN.match((text or "").strip())
    if shown and owner(shown[1]) != owner(host):
        warning = f"Dikkat, yazıda {shown[1]} görünüyor ama bağlantı {host} adresine gidiyor"
    kind = FILES.get(u.path.rsplit(".", 1)[-1].lower()) if "." in u.path.rsplit("/", 1)[-1] else None
    if kind:
        where = f"{kind} açar" + ("" if owner(host) == owner(here) else f", {host} sitesinden")
    elif here and url.split("#")[0] == page.split("#")[0] and u.fragment:
        where = "Aynı sayfada başka bir yere götürür"
    elif here and owner(host) == owner(here):
        where = "Aynı sitede kalır"
    else:
        where = f"{host} sitesine gider"
    return where, warning


def shortcut(keys):
    """Ctrl+S or Control+KeyS as a reader would say it."""
    if not keys:
        return ""
    out = []
    for k in re.split(r"\s*\+\s*", keys.split(",")[0].strip()):
        out.append(next((v for n, v in KEYS if k.lower() == n), k.removeprefix("Key").upper() if len(k) < 5 else k))
    return "Kısayolu: " + " ".join(out)


def target(f, more=False):
    """What is under the pointer. The first answer is the label and the one or two facts that change what you would do."""
    label = sentence(re.sub(r"\bwww\.(?=\w)", "", f.get("label") or ""))
    first, rest = [], []
    if f.get("warning"):
        first.append(f["warning"])
    if f.get("invalid"):
        first.append("Buradaki bilgi geçerli değil" + (": " + f["error"] if f.get("error") else ""))
    if f.get("empty"):
        first.append("Boş" + (", doldurulması zorunlu" if f.get("required") else ""))
    elif f.get("required"):
        rest.append("Zorunlu alan")
    for key in ("where", "picture", "facts"):
        # A warning about the address already says where the link goes.
        if f.get(key) and not (key == "where" and f.get("warning")):
            first.append(f[key])
    help_ = f.get("help")
    if help_ and help_.lower().strip(". ") not in label.lower():
        first.append(clip(help_, 220))
    if f.get("keys"):
        (rest if len(first) > 1 else first).append(shortcut(f["keys"]))
    if f.get("section") and not same(f["section"], f.get("label")):
        rest.append(f"{f['section']} bölümünde")
    if f.get("near"):
        rest.append("Yanında: " + ", ".join(f["near"][:3]))
    if f.get("full"):
        rest.append(f["full"])
    if f.get("url"):
        rest.append("Tam adres: " + re.sub(r"^https?://(?:www\.)?", "", f["url"]).rstrip("/"))
    limit = 2 if not first or not f.get("warning") else 3
    if not more:
        # An unnamed thing is only understood by its surroundings.
        return " ".join(map(sentence, [label, *first[:limit], *(rest[:1] if f.get("unnamed") else [])])).strip()
    extra = first[limit:] + rest
    return " ".join(map(sentence, extra)) if extra else "Başka bilgi yok. " + label


FILE_NAME = re.compile(r"(?i)^(?:\S+\.(?:jpe?g|png|gif|webp|svg|bmp|avif|heic)|https?://\S+|(?:image|photo|picture|img|icon|logo|resim|görsel|fotoğraf|simge)?[\W\d_]*)$")


def picture_label(kind, name="", link="", waiting=False):
    """Said at once, while the description is still being made."""
    name = "" if FILE_NAME.match((name or "").strip()) else name
    out = [kind + (": " + name if name and not same(name, kind) else "")]
    if link and not same(link, name):
        out.append(link + ("" if re.search(r"(?i)\bbağlantı(?:sı)?$", link) else " bağlantısı"))
    if waiting:
        out.append("Bakıyorum, birkaç saniye sürecek")
    return " ".join(map(sentence, out))


def icon(name):
    """What the drawing on a nameless button looks like."""
    name = re.sub(r"(?i)\s*(?:simgesi|ikonu|işareti|sembolü)?\W*$", "", name or "")
    return f"Üzerinde {name[0].lower() if name[0] != 'I' else 'ı'}{name[1:]} simgesi var." if name else ""


def _sentences(text):
    return re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", text or "")


def first_sentence(text):
    return _sentences(text)[0]


def without_blur(text):
    """The words were blurred before the question was asked; that blur is not part of the picture."""
    return " ".join(p for p in _sentences(text) if not re.search(r"(?i)bulanık|okunmuyor|okunam|yazı", p))


def picture_answer(description, text, chart=False, said=False):
    """What it shows, then every word written on it. `said`: the description already contains the text."""
    if text and re.search(r"(?i)yazı(?:lar)?(?:dan|nın)? (?:dışında|başka) (?:hiçbir|başka|bir şey|görsel)", description or ""):
        description = ""
    out = [sentence(description)] if description else []
    if text and not said and not (chart and description):
        out.append(("Üzerindeki yazı: " if description else "Yazılı bir resim: ") + sentence(text))
    return " ".join(out)


def title(text, heading=""):
    """Window title without the program name, and without repeating the page heading."""
    text = re.sub(r"\s*[-–—]\s*(?:Google Chrome|Microsoft\W* Edge|Mozilla Firefox|Brave|Chromium|Opera)\s*$", "", text or "").strip()
    if heading and same(text.split(" - ")[0].split(" | ")[0], heading):
        return text
    return text


def _join(names, n):
    return ", ".join(names[:n]) + (f" ve {len(names) - n} tane daha" if len(names) > n else "")


def situation(f, more=False):
    """Where am I and what is next, as a list of sentences. None when no pattern fits."""
    kind, head = f.get("kind"), title(f.get("title"), f.get("heading"))
    if f.get("heading") and not f["heading"].lower() in head.lower():
        head = f["heading"]
    out, extra = [], []
    alerts = [clip(a, 260) for a in f.get("alerts", [])[:2]]
    progress = [f"{n}, yüzde {p}" for n, p in f.get("progress", [])[:2]]
    if kind == "folder":
        out.append(f"{f['name']} klasörü, " + (f["count"] if f.get("count") else f"ekranda {len(f.get('items', []))} öğe"))
        if f.get("selected"):
            out.append("Seçili: " + _join(f["selected"], 3))
        elif f.get("items"):
            out.append("İlk sırada: " + _join(f["items"][:3], 3))
        if not f.get("items") and not f.get("count"):
            out = [f"{f['name']} klasörü, boş görünüyor"]
        types = {}
        for n in f.get("items", []):
            t = n.rsplit(".", 1)[-1].lower() if "." in n else "uzantısız"
            types[t] = types.get(t, 0) + 1
        if types:
            extra.append("Görünen türler: " + ", ".join(f"{c} {t}" for t, c in sorted(types.items(), key=lambda q: -q[1])[:5]))
            extra.append("Görünen öğeler: " + _join(f["items"], 12))
    elif kind == "form":
        fields = f["fields"]
        wrong = [x["name"] for x in fields if x.get("invalid")]
        missing = [x["name"] for x in fields if x.get("empty") and x.get("required")]
        blank = [x["name"] for x in fields if x.get("empty") and not x.get("required")]
        out += [head, *alerts]
        if wrong:
            out.append("Düzeltilecek: " + _join(wrong, 3))
        if missing:
            out.append("Zorunlu ama boş: " + _join(missing, 4))
        if not wrong and not missing:
            out.append(f"{len(fields)} alanın " + (f"{len(blank)} tanesi boş: " + _join(blank, 3) if blank else "hepsi dolu"))
            if f.get("actions"):
                out.append("Sıradaki işlem: " + f["actions"][0])
        extra.append("Alanlar: " + "; ".join(x["name"] + (", hatalı" if x.get("invalid") else ", boş" if x.get("empty") else ", gizli alan" if x.get("hidden") else ", dolu") for x in fields[:12]))
        if f.get("actions"):
            extra.append("Düğmeler: " + _join(f["actions"], 5))
    elif kind == "results":
        out.append(head)
        out.append(f["count"] if f.get("count") else f"Ekranda {len(f['results'])} sonuç")
        out.append("İlk sonuçlar: " + "; ".join(clip(r, 90) for r in f["results"][:3]))
        if len(f["results"]) > 3:
            extra.append("Sonrakiler: " + "; ".join(clip(r, 90) for r in f["results"][3:9]))
    elif kind == "article":
        minutes = max(1, round(f.get("words", 0) / 170))
        out.append(head + (f", okuması yaklaşık {minutes} dakika" if f.get("words", 0) >= 120 else ""))
        out += alerts
        if f.get("paragraphs"):
            out.append(clip(f["paragraphs"][0], 260))
        if f.get("sections"):
            extra.append("Bölümler: " + "; ".join(clip(s, 70) for s in f["sections"][:8]))
        if len(f.get("paragraphs", [])) > 1:
            extra.append(clip(f["paragraphs"][1], 260))
        if f.get("actions"):
            extra.append("İşlemler: " + _join(f["actions"], 4))
    elif kind == "panel":
        out += [head, *alerts, *progress]
        on, off = f.get("on", []), f.get("off", [])
        if not alerts and not progress and on + off:
            out.append(("Açık: " + _join(on, 4)) if on else "Seçeneklerin hepsi kapalı")
        out += [clip(p, 200) for p in f.get("paragraphs", [])[:0 if on + off and not progress else 1] if p not in f.get("alerts", [])]
        if f.get("actions"):
            (out if alerts or not on + off else extra).append("Yapabileceklerin: " + _join(f["actions"], 4))
        if on or off:
            extra.append("; ".join(q for q in ("Açık: " + ", ".join(on) if on else "", "Kapalı: " + ", ".join(off) if off else "") if q))
        extra += [clip(p, 200) for p in f.get("paragraphs", [])[1:3]]
    else:
        return None
    if more:
        out = extra or ["Başka bilgi yok", *out[:1]]
    seen, result = set(), []
    for s in map(sentence, out):
        if s and s.lower() not in seen:
            seen.add(s.lower())
            result.append(s)
    return result


def changes(old, new):
    """What is different since the last time this window was summed up."""
    out = []
    before, now = dict(old.get("progress", [])), new.get("progress", [])
    for name, p in now:
        if name in before and before[name] != p:
            out.append(f"{name} yüzde {before[name]} iken şimdi yüzde {p}")
    done = [n for n in before if n not in dict(now) and before[n] < 100]
    if done and not now:
        out.append(f"{done[0]} çubuğu artık görünmüyor, son değeri yüzde {before[done[0]]} idi")
    fresh = [a for a in new.get("alerts", []) if a not in old.get("alerts", [])]
    out += ["Yeni uyarı: " + clip(a, 220) for a in fresh[:2]]
    if old.get("alerts") and not new.get("alerts"):
        out.append("Önceki uyarı kalktı")
    was = {f["name"]: f for f in old.get("fields", [])}
    filled = [f["name"] for f in new.get("fields", []) if f["name"] in was and was[f["name"]].get("empty") and not f.get("empty")]
    emptied = [f["name"] for f in new.get("fields", []) if f["name"] in was and f.get("empty") and not was[f["name"]].get("empty")]
    fixed = [f["name"] for f in new.get("fields", []) if f["name"] in was and was[f["name"]].get("invalid") and not f.get("invalid")]
    left = [f["name"] for f in new.get("fields", []) if f.get("invalid") or f.get("empty") and f.get("required")]
    if filled:
        out.append("Doldurulan: " + _join(filled, 3))
    if fixed:
        out.append("Düzelen: " + _join(fixed, 3))
    if emptied:
        out.append("Boşalan: " + _join(emptied, 3))
    if (filled or fixed or emptied) and new.get("fields"):
        out.append("Kalan: " + _join(left, 3) if left else "Eksik kalmadı")
    turned_on = [n for n in new.get("on", []) if n in old.get("off", [])]
    turned_off = [n for n in new.get("off", []) if n in old.get("on", [])]
    if turned_on:
        out.append("Açılan: " + _join(turned_on, 3))
    if turned_off:
        out.append("Kapanan: " + _join(turned_off, 3))
    if new.get("kind") == "folder" and new.get("count") != old.get("count"):
        added = [n for n in new.get("items", []) if n not in old.get("items", [])]
        gone = [n for n in old.get("items", []) if n not in new.get("items", [])]
        out.append(f"Klasörde {old.get('count') or 'öğe yok'} vardı, şimdi {new.get('count') or 'öğe yok'}".replace("öğe yok vardı", "öğe yoktu"))
        if added:
            out.append("Yeni: " + _join(added, 3))
        if gone:
            out.append("Artık yok: " + _join(gone, 3))
    if new.get("kind") == "folder" and new.get("selected") != old.get("selected") and new.get("selected"):
        out.append("Seçili: " + _join(new["selected"], 3))
    return [sentence(s) for s in out]


def next_index(marks, current, back=False):
    """The next wanted position after `current` in document order, going round at the end."""
    wanted = [i for i, m in enumerate(marks) if m]
    if not wanted:
        return None
    if back:
        return next((i for i in reversed(wanted) if i < current), wanted[-1])
    return next((i for i in wanted if i > current), wanted[0])


ORDER = "birinci ikinci üçüncü dördüncü beşinci altıncı yedinci sekizinci dokuzuncu onuncu".split()


def place(n, total):
    """'ikinci eksik, toplam 3'"""
    if total < 2:
        return "Tek eksik bu"
    return (ORDER[n - 1].capitalize() if n <= len(ORDER) else f"{n} numaralı").replace("Ikinci", "İkinci") + f" eksik, toplam {total}"
