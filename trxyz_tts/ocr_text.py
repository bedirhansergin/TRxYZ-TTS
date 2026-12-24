"""Combine several OCR passes of one image and repair misreadings that change what is spoken."""
import re
import unicodedata
from collections import Counter

FOLD = str.maketrans("çğıöşüâîûÇĞİÖŞÜI", "cgiosuaiucgiosui")
MARKS = frozenset("çğöşüÇĞÖŞÜİ")
TURKISH = re.compile(r"[çğışöüÇĞİŞÖÜ]")
# Everyday words that start with Ö; the dots of a capital are the first detail a small font loses.
LOST_DOTS = re.compile(r"\b([Oo])(?=lç|ğr[er]|ğle|ğün|de[dmny]|dül|ne[mr]|nce|nle|zel|zet|zgü|rne|rgü|lüm|tek|yle|mür|ksür|vg)")


def fold(word):
    return unicodedata.normalize("NFC", word).translate(FOLD).lower()


def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return w * h / small if small > 0 else 0.0


def _score(word):
    """Fewer impossible shapes is better; a mark is evidence, because passes lose marks far more than they add them."""
    odd = len(re.findall(r"[•|¦“”\"]|VV|\w[^\w\s'’.,:/@%+\-–]\w", word))
    odd += len(re.findall(r"[^\W\d_]\d[^\W\d_]|(?<=\d)[ŞSOolI](?=\b|\d)", word))
    odd += len(re.findall(r"(?<=[a-zçğıöşü])[A-ZÇĞİÖŞÜ]", word))
    return -odd, sum(c in MARKS for c in word)


def choose(readings):
    """Pick one reading. The first is the reference pass and wins unless others give better evidence."""
    readings = [r for r in readings if r]
    if len(set(readings)) < 2:
        return readings[0] if readings else ""
    if any(c.isdigit() for r in readings for c in r):
        count = Counter(readings)
        return max(readings, key=lambda r: (_score(r)[0], count[r], -readings.index(r)))
    groups = Counter(fold(r) for r in readings)
    clean = {g: max(_score(r)[0] for r in readings if fold(r) == g) for g in groups}
    best = max(groups, key=lambda g: (clean[g], groups[g], -min(i for i, r in enumerate(readings) if fold(r) == g)))
    same = [r for r in readings if fold(r) == best]
    count = Counter(same)
    return max(same, key=lambda r: (*_score(r), count[r], -same.index(r)))


def _restore(line, words, others):
    """Bring back a word that the reference pass skipped inside a line; a silent gap is worse than a rough word."""
    l, t, r, b = line["rect"]
    for pool in others:
        for w in pool:
            wl, wt, wr, wb = w["rect"]
            middle = (wt + wb) / 2
            if not (t < middle < b and wl >= l - (b - t) and wr <= r + 8 * (b - t)) or (wb - wt) > 1.6 * (b - t):
                continue
            if len(re.findall(r"[^\W_]", w["text"])) < 2 or any(_overlap(w["rect"], x["rect"]) > .15 for x in words):
                continue
            near = min(max(x["rect"][0] - wr, wl - x["rect"][2], 0) for x in words)
            if near < 1.5 * (b - t):
                words.append(w)
    return sorted(words, key=lambda x: x["rect"][0])


def fuse(passes, seen=()):
    """`passes` hold recognizer lines in shared coordinates. Line layout always comes from the first pass.
    `seen` is a rougher reading: it never outvotes a word, it only fills holes."""
    passes = [p for p in passes if p]
    if not passes:
        return []
    rough = [[w for line in seen for w in line["words"]]]
    others = [[w for line in p for w in line["words"]] for p in passes[1:]]
    out = []
    everyone = [[l for l in p] for p in (*passes[1:], seen)]
    for line in passes[0]:
        words = []
        for word in line["words"]:
            readings = [word["text"]]
            for pool in others:
                hits = [w for w in pool if _overlap(word["rect"], w["rect"]) > .6]
                # A one-to-one match only: split or merged words are not comparable readings.
                if len(hits) == 1:
                    a, b = word["rect"], hits[0]["rect"]
                    if .7 < (b[2] - b[0]) / max(1, a[2] - a[0]) < 1.4:
                        readings.append(hits[0]["text"])
            words.append({**word, "text": choose(readings)})
        words = _restore(line, words, others + rough)
        text = repair(" ".join(w["text"] for w in words))
        out.append({**line, "words": words, "text": text, "sure": not re.search(r"\d", text) and not _hole(line, words) and all(_heard(_row(line, p)) == _heard(text) for p in everyone)})
    return out


def _hole(line, words):
    """A gap wide enough to hide a word that every pass skipped."""
    tall = line["rect"][3] - line["rect"][1]
    return any(b["rect"][0] - a["rect"][2] > 1.1 * tall for a, b in zip(words, words[1:]))


def _row(line, lines):
    """What another pass read in the same place."""
    l, t, r, b = line["rect"]
    return repair(" ".join(w["text"] for o in lines if t < (o["rect"][1] + o["rect"][3]) / 2 < b and o["rect"][0] < r and o["rect"][2] > l for w in o["words"]))


def _heard(text):
    return re.sub(r"[\s–—-]+", " ", text.replace("I", "ı").replace("İ", "i").lower()).strip()


def repair(text):
    """Fix misreadings that have only one sensible source."""
    text = re.sub(r"(?<![\w.,])(?:96|9/0|0/0|°/0|°/o|0/o)(?=\d{1,2},\d{1,2}(?!\d))", "%", text)
    text = re.sub(r"(?<=[a-zçğıöşü])•(?=[a-zçğıöşü])", "", text)
    text = re.sub(r"\bVV(?=[a-zçğıöşü])", "W", text)
    text = re.sub(r"(?<=\d)[Oo](?=\d)|(?<=\d[.,:])[Oo](?=\d)", "0", text)
    text = re.sub(r"(?<=\d)[Oo](?=\s?(?:TL|₺|USD|EUR|€|\$|kg|km|MB|GB)\b)|(?<=\d,\d)[Oo]\b", "0", text)
    text = re.sub(r"(?<=\d)[lI](?=\d)", "1", text)
    text = re.sub(r"(?<=\d['’])1(?!\d)", "i", text)
    text = re.sub(r"(?<=\d)[ \t]*:[ \t]*(?=[0-5]\d\b)", ":", text)
    text = re.sub(r"(?<=\w) (?=['’](?:[dt][ae]n?|[yn]?[ae]|[yn]?[ıiuü]n?|l[ae]r\w*)\b)", "", text)
    text = re.sub(r"(?<=\d), (?=\d\d ?(?:TL|₺))", ",", text)
    if TURKISH.search(text):
        # "rı" melts into "n" in small print; these clusters do not exist in Turkish.
        text = re.sub(r"(?<=[ıa])nm\b", "rım", text)
        text = re.sub(r"(?<=[aı])nld(?=ı)", "rıld", text)
        text = LOST_DOTS.sub(lambda m: "Ö" if m[1] == "O" else "ö", text)
        text = re.sub(r"(?<=[a-zçğıöşü][dşçğnkz])l(?!\w)|(?<=\b[a-zçğıöşü][dşçğnkz])l(?!\w)", "ı", text)
    return text


def _median_height(lines):
    heights = sorted(l["rect"][3] - l["rect"][1] for l in lines)
    return heights[len(heights) // 2] if heights else 0


async def reread(image, rects, height, recognize, seen=(), expert=None):
    """Read one paragraph again, enlarged, with two different preparations. Returns lines in image coordinates.
    `expert(image, lines)` may read the lines again on which the passes disagree."""
    from PIL import Image, ImageOps
    pad = int(max(12, height))
    left, top = max(0, int(min(r[0] for r in rects)) - 2 * pad), max(0, int(min(r[1] for r in rects)) - pad)
    right, bottom = min(image.width, int(max(r[2] for r in rects)) + 2 * pad), min(image.height, int(max(r[3] for r in rects)) + pad)
    crop = image.crop((left, top, right, bottom))
    # Large letters are already clear; enlarging them makes the recognizer worse.
    first = 2 if height < 22 else 1
    passes = []
    for scale, gray in ((first, False), (first + 1, True)):
        if max(crop.size) * scale > 9000:
            continue
        sample = ImageOps.autocontrast(ImageOps.grayscale(crop)).convert("RGB") if gray else crop
        if scale > 1:
            sample = sample.resize((crop.width * scale, crop.height * scale), Image.Resampling.LANCZOS)

        def place(rect, k=scale):
            return rect[0] / k + left, rect[1] / k + top, rect[2] / k + left, rect[3] / k + top
        passes.append([{**l, "rect": place(l["rect"]), "words": [{**w, "rect": place(w["rect"])} for w in l["words"]]}
                       for l in await recognize(sample)])
    lines = fuse(passes, seen)
    if expert and not all(l["sure"] for l in lines):
        import asyncio
        try:
            return await asyncio.to_thread(expert, image, lines)
        except Exception:
            pass
    return [await _fill_gaps(image, line, recognize) for line in lines]


async def _fill_gaps(image, line, recognize):
    """Ask again about a wide hole that contains ink. Numbers such as %72,4 are the usual victims."""
    from PIL import Image, ImageOps, ImageStat
    words, found = line["words"], []
    tall = line["rect"][3] - line["rect"][1]
    for a, b in zip(words, words[1:]):
        gap = b["rect"][0] - a["rect"][2]
        if gap < 1.5 * tall:
            continue
        box = (int(a["rect"][2] + .15 * tall), int(line["rect"][1] - .3 * tall), int(b["rect"][0] - .1 * tall), int(line["rect"][3] + .3 * tall))
        crop = ImageOps.grayscale(image.crop(box))
        if ImageStat.Stat(crop).stddev[0] < 8:
            continue
        crop = ImageOps.autocontrast(crop)
        # The recognizer needs margins and some size around a single word.
        paper = crop.getpixel((0, 0))
        sample = Image.new("L", (crop.width + 60, crop.height + 40), paper)
        sample.paste(crop, (30, 20))
        for scale, method in ((3, Image.Resampling.LANCZOS), (4, Image.Resampling.BICUBIC), (2, Image.Resampling.LANCZOS)):
            enlarged = sample.resize((sample.width * scale, sample.height * scale), method).convert("RGB")
            text = " ".join(l["text"] for l in await recognize(enlarged)).strip()
            if len(re.findall(r"[^\W_]", text)) >= 2 and len(text) <= 40:
                found.append({"text": text, "rect": (a["rect"][2] + 1, a["rect"][1], b["rect"][0] - 1, a["rect"][3])})
                break
    if not found:
        return line
    words = sorted(words + found, key=lambda w: w["rect"][0])
    return {**line, "words": words, "text": repair(" ".join(w["text"] for w in words))}


def better(old, new):
    """Accept a second reading only when it covers the same text."""
    a, b = re.sub(r"\W", "", fold(old)), re.sub(r"\W", "", fold(new))
    return bool(b) and len(b) >= .85 * len(a) and len(b) <= 1.4 * len(a) + 12
