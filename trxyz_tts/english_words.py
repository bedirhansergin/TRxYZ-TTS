"""English words inside Turkish text: how a Turkish reader would spell their sound.

`english_words.json` holds three groups. `clear` words are English wherever they stand. `mixed` words are also
Turkish words or suffix-like fragments (in, size, on), so they are read as English only between clear English words.
`keep` lists forms such as pasta or kasede that look like an English word with a Turkish ending but are Turkish.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

try:
    from .smart_text import CASE, HIGH, Q, attach
except ImportError:
    from smart_text import CASE, HIGH, Q, attach

TOKEN = re.compile(r"tʃ|dʒ|juː|eɪ|aɪ|ɔɪ|aʊ|oʊ|əʊ|iː|uː|ɔː|ɑː|ɜː|n̩|l̩|əl|[a-zæðŋθɐɑɒɔəɚɛɡɪɹɾʃʊʌʒʔᵻ]")
CONS = {"b": "b", "d": "d", "f": "f", "ɡ": "g", "g": "g", "h": "h", "k": "k", "l": "l", "m": "m", "n": "n", "p": "p", "ɹ": "r", "r": "r",
        "s": "s", "t": "t", "v": "v", "z": "z", "ʃ": "ş", "ʒ": "j", "θ": "t", "ð": "d", "tʃ": "ç", "dʒ": "c", "ŋ": "n", "w": "v",
        "ɾ": "t", "ʔ": "t", "x": "h", "j": "y"}
VOWELS = {"eɪ": "ey", "aɪ": "ay", "ɔɪ": "oy", "aʊ": "au", "oʊ": "o", "əʊ": "o", "iː": "i", "i": "i", "ɪ": "i", "ᵻ": "i", "uː": "u", "u": "u",
          "ʊ": "u", "ʌ": "a", "ɛ": "e", "e": "e", "ɔː": "o", "ɔ": "o", "o": "o", "ɑː": "a", "ɑ": "a", "a": "a", "ɒ": "o", "æ": "e", "ɜː": "ör",
          "ɚ": "ır", "ə": "ı", "ɐ": "ı", "juː": "yu", "əl": "ıl", "n̩": "ın", "l̩": "ıl"}
LETTER = {"b": "b", "d": "d", "f": "f gh ph", "ɡ": "g", "h": "h", "k": "c k q x", "l": "l", "m": "m", "n": "n k g", "p": "p", "ɹ": "r w", "s": "s c z x",
          "t": "t d", "v": "v f", "z": "z s x", "ʃ": "s c t x", "ʒ": "s z g", "θ": "t", "ð": "t", "tʃ": "c t", "dʒ": "j g d", "ŋ": "n",
          "w": "w u o", "ɾ": "t d", "ʔ": "t", "j": "y i u e"}


def align(word, phones):
    """For every phoneme the run of letters it most probably comes from."""
    n, m = len(phones), len(word)
    best = [[(1e9, 0)] * (m + 1) for _ in range(n + 1)]
    best[0][0] = (0, 0)
    for i in range(1, n + 1):
        p = phones[i - 1]
        vowel = p in VOWELS
        for j in range(m + 1):
            for k in range(0, 5):
                if j - k < 0 or best[i - 1][j - k][0] >= 1e9:
                    continue
                part = word[j - k:j]
                if not part:
                    c = 1.6
                elif vowel:
                    c = (0 if part[0] in "aeiouy" else 1.5) + .35 * (k - 1) + .6 * sum(x not in "aeiouywrgh" for x in part[1:])
                    if p == "əl":
                        c = 0 if part in ("le", "el", "al", "il", "ol", "ul") else c + .5
                    elif p in ("ɚ", "ɜː"):
                        c = c if "r" in part else c + .8
                else:
                    c = (0 if any(part[0] == x or part.startswith(x) for x in LETTER.get(p, p).split()) else 1.5) + .4 * (k - 1)
                    if k > 1 and part[1:] not in ("h", "k", "gh", "ch", part[0], "u", "e", "t", "g", "s", "c", "ci", "ti", "si"):
                        c += .8
                c += best[i - 1][j - k][0]
                if c < best[i][j][0]:
                    best[i][j] = (c, k)
    # letters left over at the end are silent
    j = min(range(m + 1), key=lambda j: best[n][j][0] + .5 * (m - j))
    out = []
    for i in range(n, 0, -1):
        k = best[i][j][1]
        out.append((word[j - k:j], j - k, j))
        j -= k
    return out[::-1]


def respell(word, us, gb):
    word = re.sub(r"[^a-z]", "", word.lower())
    marked = re.findall("([ˈˌ]?)(" + TOKEN.pattern + ")", us)
    stressed, phones = [bool(m) for m, _ in marked], [p for _, p in marked]
    gb = re.sub("[ˈˌ]", "", gb)
    td = [x for x in TOKEN.findall(gb) if x in ("t", "d")]
    flaps = [i for i, p in enumerate(phones) if p in ("t", "d", "ɾ", "ʔ")]
    if len(td) == len(flaps):
        for i, x in zip(flaps, td):
            phones[i] = x
    spelt = align(word, phones)
    round_a = gb.count("ɒ")
    out = []
    for i, p in enumerate(phones):
        part, a, b = spelt[i]
        last = i == len(phones) - 1
        nxt = phones[i + 1] if not last else ""
        closing = not any(q in VOWELS for q in phones[i + 1:])  # the vowel of the last syllable
        if p in ("ɪ", "ᵻ") and closing and not last and i and part[:1] in ("a", "e", "o", "u") and not stressed[i]:
            s = "ı"
        elif p in ("ə", "ɐ", "ᵻ"):
            v = part[:1]
            if v == "a":
                s = "a" if last else "e" if i == 0 else "ı"
            elif v == "o" or part[:2] == "io":
                s = "ı" if closing or part[:2] in ("ou", "io") else "o"
            elif v == "u":
                s = "ı" if closing else "a"
            elif v in ("i", "y"):
                s = "i"
            elif p == "ᵻ":
                s = "i"
            else:
                s = "ı"
        elif p == "ɑː" and part[:1] in ("o", "w", "a") and round_a:
            s, round_a = "o", round_a - 1
        elif p == "ɑː" and part[:1] == "o":
            s = "o"
        elif p == "oʊ":
            s = "ov" if part.endswith("w") and (last or phones[i + 1:] in (["z"], ["d"])) else "o"
        elif p == "ɚ" and not closing and "or" in part + word[b:b + 1]:
            s = "or"
        elif p == "ŋ":
            s = "ng" if last or nxt not in ("k", "ɡ") and nxt not in VOWELS else "n" if nxt in ("k", "ɡ") else "ng"
        elif p == "w" and i and phones[i - 1] == "k":
            s = "u"
        elif p == "ɚ" and i and phones[i - 1] == "aʊ":
            out[-1], s = "av", "ır"
        elif p == "ɚ" and i and phones[i - 1] == "aɪ":
            s = "ır"
        elif p in VOWELS:
            s = VOWELS[p]
        else:
            s = CONS.get(p, "")
        if s and out and out[-1] and s[0] in "aeıioöuü" and out[-1][-1] == "i":
            s = "y" + s
        out.append(s)
    text = "".join(out)
    text = re.sub(r"([bcçdfgğhjklmnprsştvyz])\1", r"\1", text)
    text = re.sub("(ş|j|c)in(z?)$", r"\1ın\2", text) if re.search("[sct]ions?$|gions?$", word) else text
    return text.replace("ıır", "ır").replace("yyu", "yu")


ENDINGS = ("lar ler ları leri ların lerin lara lere larda lerde lardan lerden larla lerle larım lerim larımız lerimiz larınız leriniz "
           "larını lerini larına lerine larında lerinde larından lerinden larının lerinin larındaki lerindeki lardaki lerdeki larıyla leriyle "
           "ı i u ü yı yi yu yü a e ya ye da de ta te dan den tan ten ın in un ün nın nin nun nün la le yla yle "
           "ım im um üm ımız imiz umuz ümüz ınız iniz unuz ünüz ını ini unu ünü ına ine una üne ında inde unda ünde ından inden undan ünden "
           "lı li lu lü lık lik luk lük sız siz suz süz cı ci cu cü çı çi çu çü daki deki taki teki ki").split()
_ENDINGS = tuple(sorted(ENDINGS, key=len, reverse=True))
# deployladım, resetlemek, mergeleyip: an English word made into a Turkish verb.
_VERB = re.compile(r"(\w{4,}?)(l[ae](?:m[ae][a-zçğıöşü]*|d[ıi][a-zçğıöşü]*|y[ıiae][a-zçğıöşü]*|n[a-zçğıöşü]+|t[a-zçğıöşü]*|r(?:[ıi]m|s[ae][a-zçğıöşü]*)?|m[ıi]ş[a-zçğıöşü]*|s[ae][a-zçğıöşü]*)|l[ıi]yor[a-zçğıöşü]*)")
_WORD = re.compile(r"(?<![\w'’@#./\\-])([A-Za-z][A-Za-zçğıöşü]*)(?:" + Q + r"([A-Za-zçğıöşüÇĞİÖŞÜ]{1,10}))?(?![\w@\\]|[./]\w)|(?<=[A-Za-z]-)([A-Za-z]+)(?![\w@\\'’]|[./]\w)")
# Spellings Turkish never uses. The second set also occurs in names from other languages, so there only small letters count.
_ENGLISH = re.compile(r"ck|ght|[st]ion|wh|tch|dge|ould|^th|[bcdfgklmnprstvz]y$|(?:ness|ous|[aeiou]ble)$")
_ENGLISH_SMALL = re.compile(r"[aeiou]w|w[aeiou]|x[aeiou]|qu")


@lru_cache(maxsize=1)
def table():
    data = json.loads(Path(__file__).with_name("english_words.json").read_text(encoding="utf-8"))
    return data["clear"], data["mixed"], frozenset(data["keep"])


def join(spoken, ending):
    """A Turkish ending as it is heard after the English word: file'ı -> faylı, update'e -> apdeyte."""
    ending = ending.replace("I", "ı").replace("İ", "i").lower()
    if len(ending) > 3 and _VERB.fullmatch("aaaa" + ending) and ending not in ENDINGS:
        return spoken + ending
    if ending in ("s", "z"):
        return spoken + "s"
    plural = re.match(r"l[ae]r", ending)
    if plural:
        vowel = next((c for c in reversed(spoken) if c in "aeıioöuü"), "e")
        rest = ending[3:].translate(str.maketrans("aeıi", "aaıı" if vowel in "aıou" else "eeii"))
        return spoken + ("lar" if vowel in "aıou" else "ler") + rest
    if ending in CASE:
        return attach(spoken, ending)
    vowel = next((c for c in reversed(spoken) if c in "aeıioöuü"), "e")
    if spoken[-1] in "aeıioöuü" and ending[0] in "ıiuü":  # demosu, demomuz
        ending = ending[1:] if ending[1:2] in ("m", "n") else ending
    high = HIGH[vowel]
    low = "a" if vowel in "aıou" else "e"
    out, hold = [], ending.endswith("ki")
    for c in ending[:-2] if hold else ending:
        out.append(high if c in "ıiuü" else low if c in "ae" else c)
        if c in "aeıiuü":
            high = "ı" if out[-1] in "aıou" and out[-1] in "aı" else high if out[-1] == high else "i"
    text = "".join(out)
    if text[:1] in ("d", "t"):
        text = ("t" if spoken[-1] in "fstkçşhp" else "d") + text[1:]
    if text[:1] in ("c", "ç"):
        text = ("ç" if spoken[-1] in "fstkçşhp" else "c") + text[1:]
    return spoken + text + ("ki" if hold else "")


def stem(word, clear, keep):
    """updateler, mailini, serverda: an English word with a Turkish ending written straight onto it."""
    if word in keep:
        return None
    for ending in _ENDINGS:
        base = word[:-len(ending)]
        if len(base) >= 4 and word.endswith(ending) and base in clear:
            # The ending must be one a Turkish writer could have chosen, by the sound or by the letters.
            vowels = {next((c for c in reversed(s) if c in "aeıioöuü"), "e") for s in (clear[base], base.replace("y", "i"))}
            first = next((c for c in ending if c in "aeıioöuü"), "")
            if any((first in "aıou") == (v in "aıou") for v in vowels):
                return base, ending
    verb = _VERB.fullmatch(word)
    if verb and verb[1] in clear:
        return verb[1], verb[2]
    return None


def read_english(text, own=None, sound=None):
    """Respell English words. `own` is the reader's dictionary: its words are left to it, except where a Turkish
    ending is written straight onto one (streamerlar), which that dictionary cannot see.
    `sound(word)` may return American and British IPA for words the list does not have."""
    clear, mixed, keep = table()
    own = own or {}
    stems = {**clear, **own} if own else clear
    phrases = [k for k in own if " " in k or "-" in k]
    held = [m.span() for m in _phrases(tuple(sorted(phrases))).finditer(text)] if phrases else []
    found = []
    for m in _WORD.finditer(text):
        word, ending = m[1] or m[3], m[2]
        low = word.replace("I", "i").lower()
        kind, spoken = "", None
        if any(a <= m.start() < b for a, b in held) or low in own:
            kind = "own"
        elif ending and low + "'" + ending.lower() in clear:
            kind, spoken, ending = "clear", clear[low + "'" + ending.lower()], None
        elif low in clear:
            kind, spoken = "clear", clear[low]
        elif low in mixed and not ending:
            kind, spoken = "mixed", mixed[low]
        elif not ending and (cut := stem(low, stems, keep)):
            kind, spoken, ending = "clear", stems[cut[0]], cut[1]
        elif sound and len(low) > 3 and word[1:].islower() and low not in keep:
            if not ending and (cut := re.fullmatch(r"(\w{4,}?)(l[ae]r[ıi]?\w*)", low)) and cut[2] in ENDINGS:
                low, ending = cut[1], cut[2]
            if low.isascii() and _ENGLISH.search(low) or low.isascii() and word.islower() and _ENGLISH_SMALL.search(low):
                spoken = _by_sound(low, sound)
            kind = "clear" if spoken else ""
        found.append((m.start(1) if m[1] else m.start(3), m.end(), kind, spoken, ending))
    out, pos = [], 0
    for i, (a, b, kind, spoken, ending) in enumerate(found):
        if kind == "mixed":
            # Up to three small words in a row, with English on both sides and nothing but spaces between.
            left, right = _reach(text, found, i, -1), _reach(text, found, i, 1)
            if not (left and right):
                continue
        if spoken is None:
            continue
        out.append(text[pos:a])
        out.append(join(spoken, ending) if ending else spoken)
        pos = b
    return "".join(out) + text[pos:]


def _reach(text, found, i, step):
    for _ in range(4):
        j = i + step
        if not 0 <= j < len(found):
            return False
        a, b = (found[i], found[j]) if step > 0 else (found[j], found[i])
        if text[a[1]:b[0]] not in (" ", "-"):
            return False
        if found[j][2] in ("clear", "own"):
            return True
        if found[j][2] != "mixed":
            return False
        i = j
    return False


@lru_cache(maxsize=4)
def _phrases(keys):
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(k) for k in sorted(keys, key=len, reverse=True)) + r")(?!\w)", re.I)


_HEARD = {}


def _by_sound(word, sound):
    if word not in _HEARD:
        if len(_HEARD) > 5000:
            _HEARD.clear()
        try:
            _HEARD[word] = respell(word, *sound(word))
        except Exception:
            _HEARD[word] = None
    return _HEARD[word]
