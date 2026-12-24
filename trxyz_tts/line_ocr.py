"""Second opinion for doubtful OCR lines: PP-OCR (Apache-2.0) on onnxruntime, merged with the Windows reading.

PP-OCRv5 latin finds and reads the rows. PP-OCRv6 small reads them too when it is installed, and the two vote.
The model files are optional. Without them `ready()` is False and the Windows reading is used as it is.
"""
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
_lock = threading.Lock()
PAD = .15  # rows kept above and below a line, as a share of its height
_loaded = {}
_alphabet = {}


def _session(name, threads=4):
    with _lock:
        if name not in _loaded:
            import onnxruntime as ort
            o = ort.SessionOptions()
            o.intra_op_num_threads = threads
            o.inter_op_num_threads = 1
            o.log_severity_level = 3
            # Spinning threads would keep cores busy between two readings.
            o.add_session_config_entry("session.intra_op.allow_spinning", "0")
            folder = _folder()
            _loaded[name] = ort.InferenceSession(os.path.join(folder, name + ".onnx"), o, providers=["CPUExecutionProvider"])
            if name.startswith("rec"):
                with open(os.path.join(folder, name.replace("rec", "chars") + ".txt"), encoding="utf-8") as f:
                    chars = ["", *f.read().split("\n"), " "]
                # A model for many scripts must not answer with a CJK character on a noisy Latin line.
                _alphabet[name] = chars, [i for i, c in enumerate(chars) if c and ord(c[0]) >= 0x2E80]
        return _loaded[name]


def detect(image, limit=0, thresh=.3, box_thresh=.6, unclip=1.5):
    """Text line boxes (l, t, r, b) of upright text."""
    w, h = image.size
    k = min(1.0, limit / max(w, h)) if limit else 1.0
    nw, nh = max(32, round(w * k / 32) * 32), max(32, round(h * k / 32) * 32)
    a = np.asarray(image.convert("RGB").resize((nw, nh), Image.Resampling.BILINEAR), np.float32)[:, :, ::-1] / 255
    a = (a - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    s = _session("det")
    p = s.run(None, {s.get_inputs()[0].name: a.transpose(2, 0, 1)[None]})[0][0, 0]
    out = []
    for l, t, r, b in _components(p > thresh):
        if r - l < 3 or b - t < 3 or float(p[t:b, l:r][p[t:b, l:r] > thresh].mean()) < box_thresh:
            continue
        grow = (r - l) * (b - t) * unclip / (2 * (r - l + b - t))
        out.append((max(0, (l - grow) * w / nw), max(0, (t - grow) * h / nh), min(w, (r + grow) * w / nw), min(h, (b + grow) * h / nh)))
    return sorted(out, key=lambda q: (q[1], q[0]))


def _components(mask):
    """Bounding boxes of 8-connected regions, from row runs."""
    parent, box, previous = [], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edge = np.diff(np.pad(mask.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    for y in np.flatnonzero(mask.any(1)):
        runs = []
        old = [q for q in previous if q[3] == y - 1]
        for a, b in zip(np.flatnonzero(edge[y] == 1).tolist(), np.flatnonzero(edge[y] == -1).tolist()):
            i = None
            for c, d, j, _ in old:
                if c <= b and d >= a:
                    j = root(j)
                    if i is None:
                        i = j
                    elif i != j:
                        parent[j] = i
                        q, z = box[i], box[j]
                        box[i] = [min(q[0], z[0]), min(q[1], z[1]), max(q[2], z[2]), max(q[3], z[3])]
            if i is None:
                i = len(parent)
                parent.append(i)
                box.append([a, y, b, y + 1])
            else:
                q = box[i]
                box[i] = [min(q[0], a), q[1], max(q[2], b), y + 1]
            runs.append((a, b, i, y))
        previous = runs
    return [tuple(map(int, box[i])) for i in range(len(parent)) if parent[i] == i]


def _read(name, image, boxes, method=Image.Resampling.BICUBIC):
    """One line dictionary for each box, with word boxes taken from the character positions."""
    s = _session(name)
    chars, other = _alphabet[name]
    source = s.get_inputs()[0].name
    out = []
    for box in boxes:
        l, t, r, b = max(0, int(box[0])), max(0, int(box[1])), min(image.width, int(box[2] + .999)), min(image.height, int(box[3] + .999))
        if r - l < 3 or b - t < 3:
            continue
        width = max(16, round((r - l) * 48 / (b - t)))
        part = image.crop((l, t, r, b)).convert("RGB")
        if b - t < 20:
            part = part.resize((part.width * 2, part.height * 2), Image.Resampling.LANCZOS)
        a = np.asarray(part.resize((width, 48), method), np.float32)[:, :, ::-1]
        a = (a / 127.5 - 1).transpose(2, 0, 1)
        full = max(width, 320)
        x = np.zeros((1, 3, 48, full), np.float32)
        x[0, :, :, :width] = a
        p = s.run(None, {source: x})[0][0]
        if other:
            p = p.copy()
            p[:, other] = 0
        best = p.argmax(1)
        step = full / len(best) * (r - l) / width
        words, now, score = [], None, []
        last = 0
        for i, c in enumerate(best.tolist()):
            if c and c != last:
                ch = chars[c]
                score.append(float(p[i, c]))
                if ch.isspace():
                    now = None
                elif now is None:
                    now = {"text": ch, "at": [i, i], "p": [score[-1]]}
                    words.append(now)
                else:
                    now["text"] += ch
                    now["at"][1] = i
                    now["p"].append(score[-1])
            last = c
        if words:
            for w in words:
                i, j = w.pop("at")
                w["rect"] = (l + max(0, i - .5) * step, t, min(r, l + (j + 1.5) * step), b)
            out.append({"text": " ".join(w["text"] for w in words), "rect": (l, t, r, b), "words": words, "p": sum(score) / len(score)})
    return out


FOLD=str.maketrans("çğıöşüâîûÇĞİÖŞÜIl|","cgiosuaiucgiosuiii")
CLEAN=str.maketrans("șȘțȚūŭůűŪōŏőõŌÕīĩĭÎ","şŞtTüüüüÜööööÖÖiiiİ")
I="ıiIİl|1";MARK="çğöşüÇĞÖŞÜ"
BACK,FRONT="aıouâAIOU","eiöüEİÖÜ"
def _fold(c):return c.translate(FOLD).lower()
def _flat(words):
    chars=[];starts=set()
    for w in words:
        starts.add(len(chars));chars+=list(w)
    return chars,starts
def merge(win,pp,sure=None,tau=.4,turkish=True):
    pp=[w.translate(CLEAN) for w in pp] if turkish else list(pp)
    pp=[re.sub(r"(?<=\d[:.,])[oO]{2,3}(?!\w)|(?<=\d)[oO]+(?!\w)|(?<!\w)[oO](?=\d)",lambda m:"0"*len(m[0]),w) for w in pp];b,sb=_flat(pp);a,sa=_flat(win);sure=sure or [1.]*len(b)
    if not a or not b:return ' '.join(''.join(w) for w in (win or pp))
    fa,fb=[_fold(c) for c in a],[_fold(c) for c in b];out=[]   # [character, space before (win), space before (pp), other reading]
    lead=lambda x:(x in sa) if x else None
    def w_(x):out.append([a[x],lead(x),None,None,None])
    def p_(y,s=None):out.append([b[y],s,y in sb,None,y])
    for tag,i,j,k,l in SequenceMatcher(None,fa,fb,autojunk=False).get_opcodes():
        left,right=''.join(a[i:j]),''.join(b[k:l])
        if tag=='equal':
            for x,y in zip(range(i,j),range(k,l)):out.append([_one(a[x],b[y],sure[y],x not in sa and y not in sb),lead(x),y in sb,(a[x],b[y],sure[y]),y])
        elif tag=='insert':
            for y in range(k,l):
                short=l-k<3
                near=(fb[y-1] if y else '',fb[y+1] if y+1<len(fb) else '')
                if short and (fb[y].isalpha() and fb[y] in near or sure[y]<tau):continue      # a letter written twice, or a guess
                p_(y,y in sb)
        elif tag=='delete':
            for x in range(i,j):
                if re.match(r"[\w'’₺–\-%]",a[x]) or re.fullmatch(r"[.,!?;:)]",a[x]) and x+1 in sa|{len(a)}:w_(x)
        elif left=='n' and right in('ri','rı') and turkish:
            # Windows melts "rı" into "n"; the vowel before it tells which i belongs here.
            back=[c for c in a[:i] if c in BACK+FRONT][-1:]
            for n,y in enumerate(range(k,l)):p_(y,None)
            if back:out[-1][0]='ı' if back[0] in BACK else 'i'
        elif left in('rı','ri') and right=='n' or right in '$|¦' and left.isalpha() or re.search(r"[₺–²³]",left) and not re.search(r"\w",right) or min(sure[k:l])<tau and re.search(r"\w",left) or right in "'’" and left in "'’":
            for x in range(i,j):w_(x)
        else:
            for n,y in enumerate(range(k,l)):p_(y,True if n==0 and i and i in sa else None)
    groups=[]
    for n,(c,sw,sp,_,_y) in enumerate(out):
        space=bool(sw) if sp is None else bool(sp) if sw is None else sw and sp or sw!=sp and _space(out,n,sw)
        if space or not groups:groups.append([])
        groups[-1].append(out[n])
    known=set(win)
    text=' '.join(_settle(g,b,sure,known,turkish) for g in groups)
    return re.sub(r" +(?=[.,!?;:)](?:\s|$))","",text)
def _settle(group,b,sure,known,turkish):
    text=[g[0] for g in group]
    # Digits of two readings must never be mixed: 18,5 and 155 are not 18,55.
    if any(c.isdigit() for c in text) and ''.join(text) not in known:
        ys=[g[4] for g in group if g[4] is not None]
        odd=re.search(r"\w[$|¦]\w",''.join(b[ys[0]:ys[-1]+1])) if ys else None
        if ys and not odd and min(sure[ys[0]:ys[-1]+1])>.4 and not re.search(r"[₺–²³]",''.join(text)):return ''.join(b[ys[0]:ys[-1]+1])
    if not turkish:return ''.join(text)
    vowels=[n for n,c in enumerate(text) if c in BACK+FRONT]
    for k,n in enumerate(vowels):
        r=group[n][3]
        if not r or r[0]==r[1] or r[0] not in 'ıiIİ' or r[1] not in 'ıiIİ' or _fold(r[0])!='i':continue
        kind=lambda c:c in FRONT
        if kind(r[0])==kind(r[1]):continue
        if k:front=kind(text[vowels[k-1]])
        elif len(vowels)>1 and kind(text[vowels[1]]):front=True
        elif len(vowels)==1 and r[2]>.9:front=kind(r[1])
        else:continue
        upper=text[n] in 'Iİ' and n==0
        text[n]=('İ' if upper else 'i') if front else ('I' if upper else 'ı')
    return ''.join(text)
def _space(out,n,win):
    """Only one engine sees a space here. Windows is right unless it cuts a number, a unit or a single letter off."""
    if not win:return False
    left,right=[],[]
    for q in range(n-1,-1,-1):
        left.insert(0,out[q][0])
        if out[q][1]:break
    for q in range(n,len(out)):
        if q>n and out[q][1]:break
        right.append(out[q][0])
    left,right=''.join(left),''.join(right)
    if right[0] in "'’:°.,/" or left[-1:] in ":,./" and right[0].isdigit():return False
    if left[-1].isdigit() and right[0].isdigit() and 1 in (len(left),len(right)):return False
    if len(left)==1 and left.isalpha() or len(right)==1 and right.isalpha():return False
    return True
def _one(w,p,q,inside=False):
    if w==p:return w
    if w in I and p in I:
        if w=='1' or p=='1' or w=='|':return p
        # l and ı look alike to Windows; only a capital I at the start of a word fools the other engine
        if inside and q>.8 and 'l' in (w,p):return p
        return w
    if w in MARK or p in MARK:
        m=w if w in MARK else p
        return m
    return p


def vote(first, second):
    """Two readings of one line by different models. Where they differ, the surer one wins; a space seen by either is kept."""
    def flat(line):
        out = []
        for w in line["words"]:
            if out:
                out.append((" ", 1.0))
            out += list(zip(w["text"], w["p"]))
        return out
    a, b = flat(first), flat(second)
    text = []
    sure = lambda part: min((p for c, p in part if c != " "), default=None)
    for tag, i, j, k, l in SequenceMatcher(None, [c for c, _ in a], [c for c, _ in b], autojunk=False).get_opcodes():
        x, y = a[i:j], b[k:l]
        if tag == "equal":
            text += [(c, max(p, q)) for (c, p), (_, q) in zip(x, y)]
            continue
        letters = ["".join(c for c, _ in part if c != " ") for part in (x, y)]
        if letters[0] == letters[1]:
            text += max(x, y, key=len)
            continue
        px, py = sure(x), sure(y)
        # A letter only one model saw: believe it when that model is fairly sure.
        text += (x if (px if px is not None else .7) >= (py if py is not None else .7) else y)
    words = [[]]
    for c, p in text:
        if c == " ":
            words.append([])
        else:
            words[-1].append((c, p))
    words = [w for w in words if w]
    known = [*first["words"], *second["words"]]
    out = []
    for n, w in enumerate(words):
        t = "".join(c for c, _ in w)
        same = [q for q in known if q["text"] == t]
        near = same or [min(known, key=lambda q: abs((q["rect"][0] - first["rect"][0]) / max(1, first["rect"][2] - first["rect"][0]) - n / len(words)))]
        out.append({"text": t, "p": [p for _, p in w], "rect": near[0]["rect"]})
    every = [p for w in out for p in w["p"]]
    return {**first, "words": out, "text": " ".join(w["text"] for w in out), "p": sum(every) / max(1, len(every))}


def _folder():
    return os.environ.get("PPOCR_DIR") or os.path.join(HERE, "models", "ppocr")


_second = ThreadPoolExecutor(4, thread_name_prefix="line-ocr-2")


def read(image, boxes):
    """Read lines with every installed recognizer and let them vote."""
    if not os.path.isfile(os.path.join(_folder(), "rec2.onnx")):
        return _read("rec", image, boxes)
    out = []
    for box in boxes:
        other = _second.submit(_read, "rec2", image, [box])
        first, second = _read("rec", image, [box]), other.result()
        out += [vote(first[0], second[0])] if first and second else first or second
    return out


def ready():
    folder = _folder()
    return all(os.path.isfile(os.path.join(folder, n)) for n in ("rec.onnx", "det.onnx", "chars.txt"))


def warm():
    """Load both models ahead of the first use."""
    if ready():
        _session("rec", 3), _session("det", 6)
        if os.path.isfile(os.path.join(_folder(), "rec2.onnx")):
            _session("rec2", 3)


_pool = ThreadPoolExecutor(4, thread_name_prefix="line-ocr")


def _stretch(image, rect, floor, ceiling):
    """Follow the ink past both ends of a line: Windows sometimes stops early on small text.
    `floor` and `ceiling` are the neighbours on the same row."""
    l, t, r, b = rect
    h = b - t
    top, bottom = max(0, int(t)), min(image.height, int(b + 1))
    band = np.asarray(image.crop((0, top, image.width, bottom)).convert("L"), np.int16)
    inside = band[:, max(0, int(l)):int(r) + 1]
    if not inside.size:
        return rect
    paper = np.median(inside)
    dark = np.abs(inside - paper)
    ink = (np.abs(band - paper) > max(20, .4 * np.percentile(dark, 99))).any(0)
    if ink.mean() > .9:
        return rect
    reach = max(4, int(.9 * h))
    x = int(min(r, image.width - 1))
    while True:
        more = np.flatnonzero(ink[x + 1:x + 1 + reach])
        if not len(more):
            break
        x += int(more[-1]) + 1
    y = int(max(l, 0))
    while y > 0:
        more = np.flatnonzero(ink[max(0, y - reach):y])
        if not len(more):
            break
        y = max(0, y - reach) + int(more[0])
    return max(floor, min(l, y)), t, min(ceiling, max(r, x + 1)), b


def fragmented(image, lines, rects):
    """True when Windows read only pieces: there is ink on these rows, or right above or below, that no line covers."""
    gray = np.asarray(image.convert("L"), np.int16)

    def missing(l, t, r, b, h, clear):
        t, b = max(0, int(t)), min(gray.shape[0], int(b + 1))
        l, r = max(0, int(l)), min(gray.shape[1], int(r + 1))
        band = gray[t:b, l:r]
        if band.size == 0:
            return False
        paper = np.median(band)
        d = np.abs(band - paper)
        ink = (d > max(20, clear)).any(0)
        # Words, not lines: a line box also spans the words that were skipped inside it.
        for o in (w for line in lines for w in line.get("words") or [line]):
            if o["rect"][1] < b and o["rect"][3] > t:
                ink[max(0, int(o["rect"][0] - l - .5 * h)):max(0, int(o["rect"][2] - l + .5 * h))] = False
        return ink.sum() > 2 * h and ink.mean() < .9

    top, bottom = min(r[1] for r in rects), max(r[3] for r in rects)
    for rect in rects:
        l, t, r, b = _stretch(image, rect, 0, image.width)
        h = rect[3] - rect[1]
        inside = gray[int(max(0, t)):int(b + 1), int(max(0, rect[0])):int(rect[2] + 1)]
        clear = .4 * np.percentile(np.abs(inside - np.median(inside)), 99) if inside.size else 0
        if missing(l, t, r, b, h, clear):
            return True
        if t <= top and missing(l, t - 1.1 * h, r, t - .4 * h, h, clear) or b >= bottom and missing(l, b + .4 * h, r, b + 1.1 * h, h, clear):
            return True
    return False


def second_opinion(image, lines, turkish=True):
    """Read the doubtful lines again and merge. `sure` lines are returned untouched."""
    try:
        from .ocr_text import repair
    except ImportError:
        from ocr_text import repair

    def work(line):
        if line.get("sure"):
            return line
        l, t, r, b = line["rect"]
        row = [o["rect"] for o in lines if o is not line and t < (o["rect"][1] + o["rect"][3]) / 2 < b]
        floor = max([o[2] + 1 for o in row if o[2] <= l + 2], default=0)
        ceiling = min([o[0] - 1 for o in row if o[0] >= r - 2], default=image.width)
        l, t, r, b = _stretch(image, line["rect"], floor, ceiling)
        h = b - t
        found = read(image, [(max(floor, l - .4 * h), t - PAD * h, min(ceiling, r + .4 * h), b + PAD * h)])
        if not found or found[0]["p"] < .6:
            return line
        # A squeezed crop makes the recognizer drop letters. Try once more, then trust Windows.
        size = lambda text: len(re.findall(r"\w", text))
        need = .9 * size(line["text"])
        if size(found[0]["text"]) < need:
            found = read(image, [(max(floor, l - .3 * h), t - .03 * h, min(ceiling, r + .3 * h), b + .03 * h)])
            if not found or size(found[0]["text"]) < need:
                return line
        new = found[0]
        text = merge(line["text"].split(), [w["text"] for w in new["words"]], [p for w in new["words"] for p in w["p"]], turkish=turkish)
        return rebuild(line, repair(text), (l, t, r, b), new["words"])
    _session("rec", 3)
    return list(_pool.map(work, lines))


def rebuild(line, text, rect, words):
    """Word boxes for a merged text: both readings know where their words are."""
    known, out, at = [*line["words"], *words], [], 0
    parts = text.split()
    total = max(1, len(text))
    for part in parts:
        x = text.index(part, at)
        at = x + len(part)
        guess = rect[0] + (rect[2] - rect[0]) * (x + len(part) / 2) / total
        same = [w for w in known if w["text"] == part]
        best = min(same or known, key=lambda w: abs((w["rect"][0] + w["rect"][2]) / 2 - guess))
        out.append({"text": part, "rect": tuple(best["rect"]) if same else (rect[0] + (rect[2] - rect[0]) * x / total, rect[1], rect[0] + (rect[2] - rect[0]) * at / total, rect[3])})
    return {**line, "text": text, "rect": rect, "words": out}


def search(image, x, y, turkish=True, reach=(700, 130)):
    """Find and read text around a point that Windows could not read at all."""
    near = np.asarray(image.crop((max(0, int(x) - 60), max(0, int(y) - 30), int(x) + 60, int(y) + 30)).convert("L"), np.float32)
    if near.size == 0 or near.std() < 4:
        return []
    l, t = max(0, int(x - reach[0])), max(0, int(y - reach[1]))
    crop = image.crop((l, t, min(image.width, int(x + reach[0])), min(image.height, int(y + reach[1]))))
    # Empty margins cost as much time as text.
    gray = np.asarray(crop.convert("L"), np.int16)
    ink = np.flatnonzero((np.abs(gray - np.median(gray)) > 20).any(0))
    if len(ink):
        left, right = max(0, int(ink[0]) - 16), min(crop.width, int(ink[-1]) + 17)
        crop, l = crop.crop((left, 0, right, crop.height)), l + left
    big = crop.convert("RGB").resize((crop.width * 2, crop.height * 2), Image.Resampling.LANCZOS)
    boxes = detect(big)
    close = sorted(boxes, key=lambda q: abs((q[1] + q[3]) / 2 - 2 * (y - t)) + max(q[0] - 2 * (x - l), 2 * (x - l) - q[2], 0))[:10]
    _session("rec", 3)
    out = []
    for lines in _pool.map(lambda q: read(big, [q]), close):
        for line in lines:
            if line["p"] < .8 or len(re.findall(r"\w", line["text"])) < 2:
                continue
            place = lambda q: (q[0] / 2 + l, q[1] / 2 + t, q[2] / 2 + l, q[3] / 2 + t)
            fix = lambda s: s.translate(CLEAN) if turkish else s
            out.append({"text": fix(line["text"]), "rect": place(line["rect"]), "words": [{"text": fix(w["text"]), "rect": place(w["rect"])} for w in line["words"]]})
    return sorted(out, key=lambda q: (q["rect"][1], q["rect"][0]))
