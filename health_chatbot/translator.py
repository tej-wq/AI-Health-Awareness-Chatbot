"""Multilingual layer: user language -> English (NLP) -> user language (reply)."""
from functools import lru_cache


@lru_cache(maxsize=512)
def _tr(text, src, dest):
    from deep_translator import GoogleTranslator
    return GoogleTranslator(source=src, target=dest).translate(text)


def translate(text, src, dest):
    if not text or src == dest:
        return text
    try:
        return _tr(text, src, dest) or text
    except Exception:          # offline / quota -> fall back to original text
        return text
