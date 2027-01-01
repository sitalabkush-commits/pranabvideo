from common import config

# Language registry: code -> {name, tts_voice, tts_lang, font, script_regex}
LANGUAGES = {
    "bn": {
        "name": "Bengali",
        "voices": {"female": "bn-IN-Chirp3-HD-Achernar", "male": "bn-IN-Chirp3-HD-Puck"},
        "tts_lang": "bn-IN",
        "font": "Noto Sans Bengali",
        "font_file": "NotoSansBengali-Bold.ttf",
        "script": "bengali",
    },
    "hi": {
        "name": "Hindi",
        "voices": {"female": "hi-IN-Chirp3-HD-Achernar", "male": "hi-IN-Chirp3-HD-Puck"},
        "tts_lang": "hi-IN",
        "font": "Noto Sans Devanagari",
        "font_file": "NotoSansDevanagari-Bold.ttf",
        "script": "devanagari",
    },
    "en": {
        "name": "English",
        "voices": {"female": "en-IN-Chirp3-HD-Achernar", "male": "en-IN-Chirp3-HD-Puck"},
        "tts_lang": "en-IN",
        "font": "Inter",
        "font_file": "Inter-Bold.ttf",
        "script": "latin",
    },
}

SUPPORTED = set(LANGUAGES.keys())


def detect_language(text: str) -> str | None:
    """Detect language from unicode block."""
    if not text:
        return None
    bengali = sum(1 for c in text if "\u0980" <= c <= "\u09FF")
    devanagari = sum(1 for c in text if "\u0900" <= c <= "\u097F")
    latin = sum(1 for c in text if ("A" <= c <= "Z") or ("a" <= c <= "z"))
    counts = {"bn": bengali, "hi": devanagari, "en": latin}
    best = max(counts, key=counts.get)
    if counts[best] == 0:
        return None
    return best


def resolve_language(selected: str | None, text: str) -> str | None:
    """Return language code or None if unsupported. Follows dropdown if set."""
    if selected:
        if selected in SUPPORTED:
            return selected
        return None
    detected = detect_language(text)
    if detected and detected in SUPPORTED:
        return detected
    return None


def get_lang_config(lang: str) -> dict:
    return LANGUAGES[lang]
