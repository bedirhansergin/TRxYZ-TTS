"""Pictures on the screen: where one begins and ends, what is written on it, and what it shows.

The description comes from a local vision model (Qwen3-VL through llama.cpp) that listens on this computer only.
Nothing is written to disk and nothing leaves the computer. Without the model files everything else still works."""
import atexit
import base64
import ctypes
import hashlib
import http.client
import io
import json
import logging
import os
import re
import secrets
import socket
import subprocess
import threading
import time
from collections import OrderedDict
from ctypes import wintypes
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

# ---- where is the picture ------------------------------------------------------------------------------------------


def _dominant(a):
    """The most common colour and its share."""
    q = (a >> 3).astype(np.int32)
    code = (q[..., 0] << 10 | q[..., 1] << 5 | q[..., 2]).ravel()
    best = int(np.bincount(code, minlength=1).argmax())
    pick = code == best
    return np.median(a.reshape(-1, 3)[pick], 0), float(pick.mean())


def _grow(mask, n):
    """Dilate by n cells in every direction."""
    for axis in (0, 1):
        m = mask
        for _ in range(n):
            up, down = np.zeros_like(m), np.zeros_like(m)
            if axis == 0:
                up[1:], down[:-1] = m[:-1], m[1:]
            else:
                up[:, 1:], down[:, :-1] = m[:, :-1], m[:, 1:]
            m = m | up | down
        mask = m
    return mask


def _part(mask, x, y):
    """Bounding box and cell count of the connected part that covers (x, y), or the smallest one around it."""
    h, w = mask.shape
    label = {}
    boxes = []
    parent = []

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edge = np.diff(np.pad(mask.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    previous = []
    hit = None
    for row in range(h):
        runs = []
        for a, b in zip(np.flatnonzero(edge[row] == 1).tolist(), np.flatnonzero(edge[row] == -1).tolist()):
            mine = None
            for c, d, i in previous:
                if c <= b and d >= a:
                    r = root(i)
                    if mine is None:
                        mine = r
                    elif r != mine:
                        parent[r] = mine
                        p, q = boxes[mine], boxes[r]
                        boxes[mine] = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3]), p[4] + q[4]]
            if mine is None:
                mine = len(parent)
                parent.append(mine)
                boxes.append([a, row, b, row + 1, 0])
            box = boxes[mine]
            box[0], box[2], box[3], box[4] = min(box[0], a), max(box[2], b), row + 1, box[4] + b - a
            runs.append((a, b, mine))
            if row == y and a <= x < b:
                hit = mine
        previous = runs
    if hit is not None:
        return tuple(boxes[root(hit)])
    around = [boxes[i] for i in range(len(parent)) if parent[i] == i and boxes[i][0] <= x < boxes[i][2] and boxes[i][1] <= y < boxes[i][3]]
    return tuple(min(around, key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))) if around else None


def region(image, x, y, smallest=20):
    """Box of the picture around a point, found from the pixels alone, or None on an empty background."""
    k = max(1, round(max(image.size) / 640))
    small = np.asarray(image.convert("RGB").reduce(k), np.int16)
    px, py = min(int(x / k), small.shape[1] - 1), min(int(y / k), small.shape[0] - 1)
    l, t, r, b = 0, 0, small.shape[1], small.shape[0]
    found = False
    for _ in range(5):
        view = small[t:b, l:r]
        colour, share = _dominant(view)
        if share < .22:
            found = True
            break
        mask = np.abs(view - colour).max(-1) > 12
        best = None
        for reach in (0, max(1, round(12 / k))):
            part = _part(_grow(mask, reach) if reach else mask, px - l, py - t)
            if part is None:
                continue
            q = (max(0, part[0] + reach), max(0, part[1] + reach), min(r - l, part[2] - reach), min(b - t, part[3] - reach))
            size = (q[2] - q[0]) * k, (q[3] - q[1]) * k
            solid = part[4] / max(1, (part[2] - part[0]) * (part[3] - part[1]))
            # A loose cloud of letters and lines across the page is not one picture.
            loose = reach and (solid < .45 or not found and part[4] > .5 * mask.size)
            if min(size) >= smallest and not loose and (reach or solid > .8):
                # Only a filled rectangle can be a frame with a smaller picture inside.
                best, frame = q, not reach and solid > .93
                if reach:
                    # Leave room for the outer edge of thin letters.
                    best = (max(0, q[0] - 2), max(0, q[1] - 2), min(r - l, q[2] + 2), min(b - t, q[3] + 2))
                break
        if best is None:
            break
        area, whole = (best[2] - best[0]) * (best[3] - best[1]), (r - l) * (b - t)
        if found and area < .3 * whole:
            break
        if area > .97 * whole:
            found = True
            break
        l, t, r, b = l + best[0], t + best[1], l + best[2], t + best[3]
        found = True
        if not frame:
            break
    if not found:
        return None
    return max(0, l * k), max(0, t * k), min(image.width, r * k), min(image.height, b * k)


def busy(image):
    """True for photographs and patterns, where letters have no even background."""
    return _dominant(np.asarray(image.convert("RGB").resize((160, 160)), np.int16))[1] < .3


def hide(image, boxes):
    """The picture with its words blurred. A model that can read "after the rain, a rainbow" tends to see the rainbow too."""
    out = image.copy()
    for l, t, r, b in boxes:
        box = max(0, int(l) - 3), max(0, int(t) - 3), min(image.width, int(r) + 4), min(image.height, int(b) + 4)
        if box[2] > box[0] and box[3] > box[1]:
            out.paste(image.crop(box).filter(ImageFilter.GaussianBlur(max(4, (b - t) * .6))), box[:2])
    return out


def blank(image):
    """'siyah', 'beyaz' or 'tek renk' when there is nothing to describe, else ''."""
    a = np.asarray(image.convert("RGB").resize((64, 64)), np.float32)
    if a.reshape(-1, 3).std(0).max() > 3:
        return ""
    m = a.mean()
    return "siyah" if m < 12 else "beyaz" if m > 246 else "tek renk"


# ---- what is written on it -----------------------------------------------------------------------------------------

def _overlap(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h) / max(1e-6, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))


def layout(lines):
    """Recognised lines as text in reading order: row by row for tables, column by column for articles."""
    words = []
    for line in lines:
        for w in line.get("words") or [line]:
            text = w["text"].strip()
            if not text:
                continue
            twin = next((v for v in words if _overlap(v["rect"], w["rect"]) > .5), None)
            if twin is None:
                words.append({"text": text, "rect": tuple(w["rect"])})
            elif len(re.sub(r"\W", "", text)) > len(re.sub(r"\W", "", twin["text"])):
                twin.update(text=text, rect=tuple(w["rect"]))
    if not words:
        return ""
    rows = []
    for w in sorted(words, key=lambda w: w["rect"][1] + w["rect"][3]):
        c, h = (w["rect"][1] + w["rect"][3]) / 2, w["rect"][3] - w["rect"][1]
        row = next((r for r in reversed(rows[-3:]) if abs(c - r["c"]) < .5 * min(max(h, .6 * r["h"]), r["h"] * 1.6)), None)
        if row:
            row["w"].append(w)
            n = len(row["w"])
            row["c"], row["h"] = row["c"] + (c - row["c"]) / n, max(row["h"], h)
        else:
            rows.append({"c": c, "h": h, "w": [w]})
    table = []
    for row in rows:
        cells = []
        for w in sorted(row["w"], key=lambda w: w["rect"][0]):
            if cells and w["rect"][0] - cells[-1]["r"] < 1.6 * row["h"]:
                cells[-1]["t"] += " " + w["text"]
                cells[-1]["r"] = max(cells[-1]["r"], w["rect"][2])
            else:
                cells.append({"t": w["text"], "l": w["rect"][0], "r": w["rect"][2]})
        table.append(cells)
    split = [c for c in table if len(c) == 2]
    if len(split) >= 4 and len(split) >= .6 * len(table) and sum(len(c["t"].split()) for r in split for c in r) >= 7 * len(split):
        gutter = float(np.median([(r[0]["r"] + r[1]["l"]) / 2 for r in split]))
        table = [[c for c in r if (c["l"] + c["r"]) / 2 < gutter] for r in table] + [[c for c in r if (c["l"] + c["r"]) / 2 >= gutter] for r in table]
    out = ""
    for cells in table:
        text = ", ".join(re.sub(r"\s*[.·_-]{3,}\s*", ", ", c["t"]).strip(" ,") for c in cells)
        text = re.sub(r"(?:, ){2,}", ", ", text).strip(" ,")
        if not re.search(r"\w", text):
            continue
        if not out:
            out = text
        elif len(cells) == 1 and text[0].islower() and out[-1] not in ".!?:":
            out = (out[:-1] if out[-1] == "-" and out[-2:-1].isalpha() else out + " ") + text
        else:
            out += (" " if out[-1] in ".!?:;,…" else ". ") + text
    return out


def _tokens(text):
    return re.findall(r"\w+", (text or "").replace("İ", "i").replace("I", "ı").lower())


def repeats(text, description):
    """True when the description already says everything that is written."""
    said, seen = set(_tokens(description)), _tokens(text)
    return bool(seen) and all(t in said for t in seen)


def choose(read, seen):
    """`read` by ordinary recognition, `seen` by the picture model. The first knows letters better, but only on calm backgrounds:
    it is trusted when the model saw nearly the same words."""
    a, b = _tokens(read), _tokens(seen)
    if not a or not b:
        return read if not b and len(a) > 3 else seen
    return read if len(a) >= .95 * len(b) and sum(t in b for t in a) >= .75 * len(a) else seen


def chart(text):
    """Numbers standing alone on their rows belong to bars and axes; only the model can connect them to their labels."""
    return sum(bool(re.fullmatch(r"[\d.,%\s-]*\d[\d.,%\s-]*", r)) for r in re.split(r"\. ", text)) >= 3


# ---- what does it show ---------------------------------------------------------------------------------------------

SYSTEM = ("Görme engelli bir kullanıcıya ekrandaki resimleri anlatıyorsun. Doğal, akıcı ve doğru Türkçe kullan. "
          "En önemli şeyi en başta söyle. Yalnızca gördüğünü anlat; emin olmadığın şeyi ekleme, yorum yapma. "
          "Kişilerin kim olduğunu tahmin etme. ")
ASK = {"short": (SYSTEM + "En fazla iki kısa cümle kur.", "Bu resmi anlat.", 140),
       "detail": (SYSTEM + "Dört ya da beş kısa cümle kur: önce ne olduğunu, sonra öne çıkanları, renkleri, nesnelerin yerlerini ve arka planı anlat.",
                  "Bu resmi ayrıntılı anlat.", 320),
       "text": ("Görseldeki yazıları harfi harfine aktarırsın.", "Görseldeki bütün yazıları, yukarıdan aşağıya ve soldan sağa, harfi harfine yaz. "
                "Başka hiçbir şey yazma. Yazı yoksa yalnızca YOK yaz.", 600),
       "written": (SYSTEM + "Tek kısa cümle kur.", "Bu resmin türünü ve arka planını tek cümleyle söyle.", 90),
       "icon": ("Ekrandaki küçük simgeleri görme engelli bir kullanıcıya söylüyorsun. Yalnızca simgenin ne çizdiğini en fazla dört Türkçe sözcükle yaz. Örnek: çöp kutusu",
                "Bu simge ne?", 24)}
INTRO = re.compile(r"(?i)^(?:sesli|ayrıntılı|kısa)\s+\w+[^:.]{0,30}:\s*|^\d+\s*[x×]\s*\d+ piksel\w*(?: boyutunda\w*)?,?\s*")
START = re.compile(r"(?i)^(?:bu,\s+|(?:bu|şu)?\s*(?:ekranda|görselde|resimde|görüntüde|fotoğrafta|görsel|resim)\s*[,:]?\s+)(?=\w)")


def clean(text, cut=False):
    """The answer of the model as one spoken paragraph. Empty when it is not Turkish text."""
    text = re.sub(r"[*#`_>|]+", "", text or "")
    text = re.sub(r"(?m)^\s*(?:[-•]|\d+[.)])\s+", "", text)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", text)
    text = re.sub(r"\s*\n+\s*", lambda m: " " if m.start() and text[m.start() - 1] in ".!?:;," or text[m.end():m.end() + 1].islower() else ". ", text.strip())
    text = re.sub(r"\s+", " ", START.sub("", INTRO.sub("", text))).strip()
    if re.search(r"[\u0400-\u04FF\u0600-\u06FF\u3040-\u30FF\u4E00-\u9FFF]", text):
        return ""
    if cut:
        end = max(text.rfind(m) for m in ".!?")
        text = text[:end + 1] if end > 20 else text
    # The same sentence twice is the usual way a small model gets stuck.
    out = []
    for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ“\"])", text):
        if s and _tokens(s) not in [_tokens(o) for o in out]:
            out.append(s)
    text = " ".join(out)
    return text and ("İ" if text[0] == "i" else text[0].upper()) + text[1:]


def prepare(image):
    """A size the model reads well: small icons enlarged, large screens reduced."""
    image = image.convert("RGB")
    side = max(image.size)
    if side < 256:
        k = 256 / side
    elif side > 1280:
        k = 1280 / side
    else:
        return image
    return image.resize((max(32, round(image.width * k)), max(32, round(image.height * k))), Image.Resampling.LANCZOS)


def _folder():
    return Path(os.environ.get("VISION_DIR") or Path(__file__).resolve().parent / "models" / "gorsel")


def ready():
    d = _folder()
    return all((d / f).is_file() for f in ("model.gguf", "mmproj.gguf", "llama/llama-server.exe"))


class _Basic(ctypes.Structure):
    _fields_ = [("a", ctypes.c_longlong), ("b", ctypes.c_longlong), ("flags", wintypes.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                ("e", wintypes.DWORD), ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]


class _Limits(ctypes.Structure):
    _fields_ = [("basic", _Basic), ("io", ctypes.c_ulonglong * 6), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t)]


def _tie(process):
    """The model must never outlive the reader, not even after a crash."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    job = k.CreateJobObjectW(None, None)
    limits = _Limits()
    limits.basic.flags = 0x2000
    if not job or not k.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)) or not k.AssignProcessToJobObject(job, int(process._handle)):
        raise OSError(ctypes.get_last_error(), "Job object unavailable")
    return job


_NVML = None


def free_memory():
    """Free graphics memory in megabytes, or None where it cannot be read."""
    global _NVML
    if _NVML is None:
        try:
            lib, card = ctypes.WinDLL("nvml.dll"), ctypes.c_void_p()
            failed = lib.nvmlInit_v2() or lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(card))
            _NVML = () if failed else (lib, card)
        except (OSError, AttributeError):
            _NVML = ()
    if not _NVML:
        return None
    memory = (ctypes.c_ulonglong * 3)()
    return None if _NVML[0].nvmlDeviceGetMemoryInfo(_NVML[1], ctypes.byref(memory)) else int(memory[1] >> 20)


class Model:
    """Starts the model on first use and keeps it ready, however long nobody asks.
    It steps aside only when another program needs the graphics memory, and comes back once there is room again."""

    def __init__(self, free=None, every=30, low=350, room=5200):
        self.free, self.every, self.low, self.room = free or free_memory, every, low, room
        self.lock, self.answers = threading.Lock(), OrderedDict()
        self.process = self.job = self.timer = None
        self.wanted, self.count, self.closed = False, 0, False
        self.port, self.key, self.used = 0, "", 0.0

    def running(self):
        return self.process is not None and self.process.poll() is None

    def stop(self):
        p, self.process, self.job = self.process, None, None
        if p is not None and p.poll() is None:
            p.kill()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                pass

    def close(self):
        self.closed = True
        self.stop()

    def look(self):
        """Two checks in a row decide, so a short peak in another program changes nothing."""
        free = self.free()
        if free is None or not self.wanted or self.closed or not self.lock.acquire(blocking=False):
            return
        try:
            alive = self.running()
            needed = alive and free < self.low and time.monotonic() - self.used > self.every
            self.count = self.count + 1 if needed or not alive and free > self.room else 0
            if self.count >= 2:
                self.count = 0
                if alive:
                    self.stop()
                    logging.info("Vision model made room for another program; free=%d MB", free)
                else:
                    self._start(lambda: False)
        finally:
            self.lock.release()

    def _turn(self):
        try:
            self.look()
        except Exception as exc:
            logging.info("Vision model check skipped: %s", type(exc).__name__)
        self._watch()

    def _watch(self):
        if self.closed:
            return
        self.timer = threading.Timer(self.every, self._turn)
        self.timer.daemon = True
        self.timer.start()

    def _start(self, cancelled):
        d, begin = _folder(), time.perf_counter()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.key = secrets.token_hex(24)
        # The number of layers on the graphics card is left to llama.cpp, so a busy card slows it down instead of failing.
        self.process = subprocess.Popen(
            [str(d / "llama" / "llama-server.exe"), "-m", str(d / "model.gguf"), "--mmproj", str(d / "mmproj.gguf"), "--host", "127.0.0.1",
             "--port", str(self.port), "-c", "4096", "-np", "1", "--cache-ram", "0", "--no-webui", "--offline"],
            env={**os.environ, "LLAMA_API_KEY": self.key}, cwd=str(d / "llama"), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=0x08000000)
        try:
            self.job = _tie(self.process)
        except OSError:
            self.stop()
            raise
        while time.perf_counter() - begin < 45 and self.running():
            # A cancelled question still lets the model finish loading: the next one will want it.
            try:
                c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
                c.request("GET", "/health")
                ok = c.getresponse().status == 200
                c.close()
                if ok:
                    logging.info("Vision model ready in %.1f seconds", time.perf_counter() - begin)
                    self.used = time.monotonic()
                    if not self.wanted:
                        self.wanted = True
                        self._watch()
                    return True
            except OSError:
                pass
            time.sleep(.08)
        self.stop()
        logging.info("Vision model did not start")
        return False

    def ask(self, image, kind="short", cancelled=lambda: False, timeout=40):
        """A description in Turkish, or '' when cancelled or unavailable."""
        if not ready():
            return ""
        system, question, limit = ASK[kind]
        shot = io.BytesIO()
        prepare(image).save(shot, "PNG", compress_level=1)
        name = (kind, hashlib.sha256(shot.getvalue()).digest())
        with self.lock:
            if name in self.answers:
                self.answers.move_to_end(name)
                return self.answers[name]
            if cancelled() or not (self.running() or self._start(cancelled)) or cancelled():
                return ""
            self.used = time.monotonic()
            body = json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(shot.getvalue()).decode()}},
                {"type": "text", "text": question}]}], "max_tokens": limit, "temperature": 0, "stream": True})
            c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
            text, cut, begin = "", False, time.perf_counter()
            try:
                c.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
                r = c.getresponse()
                if r.status != 200:
                    logging.info("Vision model answered with status %d", r.status)
                    return ""
                for raw in r:
                    # Closing the connection makes the server stop, so Escape frees the graphics card at once.
                    if cancelled() or time.perf_counter() - begin > timeout:
                        return ""
                    if not raw.startswith(b"data: {"):
                        continue
                    choice = (json.loads(raw[6:]).get("choices") or [{}])[0]
                    text += (choice.get("delta") or {}).get("content") or ""
                    cut = cut or choice.get("finish_reason") == "length"
            except (OSError, ValueError, http.client.HTTPException) as exc:
                logging.info("Vision model failed: %s", type(exc).__name__)
                if not self.running():
                    self.stop()
                return ""
            finally:
                c.close()
                self.used = time.monotonic()
            logging.info("Vision model kind=%s; seconds=%.2f", kind, time.perf_counter() - begin)
            answer = clean(text, cut)
            if re.fullmatch(r"(?i)yok\W*", answer):
                answer = ""
            answer = re.sub(r"\W+yok\W*$", ".", answer, flags=re.I) if kind == "text" else answer
            if answer:
                self.answers[name] = answer
                while len(self.answers) > 32:
                    self.answers.popitem(last=False)
            return answer


model = Model()
atexit.register(model.close)
