"""Optional Turkish morphology hints.

Zeyrek is loaded only when installed. A missing optional dependency keeps the
fast conservative router unchanged. Results are hints, never text rewrites.
"""

from functools import lru_cache


@lru_cache(maxsize=1)
def _analyzer():
    try:
        import zeyrek
    except ImportError:
        return None
    return zeyrek.MorphAnalyzer()


def turkish_hint(text: str) -> bool:
    analyzer = _analyzer()
    if analyzer is None or not text.strip():
        return False
    words = [word for word in text.split() if word.isalpha()]
    if not words:
        return False
    hits = 0
    for word in words[:24]:
        try:
            # Unknown words come back as Unk, foreign ones as an invented proper noun.
            if any(p.lemma != "Unk" and "Prop" not in p.formatted
                   for parses in analyzer.analyze(word) for p in parses):
                hits += 1
        except Exception:
            continue
    return hits >= max(1, min(2, len(words)))
