import re
import requests
from urllib.parse import urlunparse, quote

def is_valid_word(text: str, lang_pair: str = "en-ru") -> bool:
    if lang_pair.startswith("de"):
        return bool(re.fullmatch(r"[a-zA-ZäöüßÄÖÜ\s\-']+", text))
    return bool(re.fullmatch(r"[a-zA-Z\s\-']+", text))

def get_word_info(word: str, lang_pair: str = "en-ru") -> dict:
    clean_word = word.strip().lower()
    if not clean_word or not is_valid_word(clean_word, lang_pair):
        return {
            "found": False,
            "word": clean_word,
            "translation": "",
            "phonetic": "",
            "error": "Некорректное слово для выбранного языка."
        }

    translation = ""
    phonetic = ""

    try:
        if lang_pair == "en-ru":
            url = urlunparse(("https", "dictionary.skyeng.ru", "/api/public/v1/words/search", "", f"search={quote(clean_word)}", ""))
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                for entry in response.json():
                    if entry.get("text", "").lower() == clean_word:
                        meanings = entry.get("meanings", [])
                        if meanings:
                            first = next(iter(meanings))
                            phonetic = first.get("transcription", "")
                            translation = first.get("translation", {}).get("text", "")
                            break
        else:
            sl, tl = ("de", "ru") if lang_pair == "de-ru" else ("en", "de")
            slash = chr(47)
            proto = "https:" + slash + slash
            host = "".join(["clients5.", "google.", "com"])
            url = f"{proto}{host}{slash}translate_a{slash}t?client=dict-chrome-ex&sl={sl}&tl={tl}&q={quote(word.strip())}"

            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(url, headers=headers, timeout=6)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    first = next(iter(data))
                    raw_trans = next(iter(first)) if isinstance(first, list) else first
                    if isinstance(raw_trans, str) and raw_trans.strip().lower() != clean_word:
                        translation = raw_trans.strip()

    except Exception:
        return {
            "found": False,
            "word": clean_word,
            "translation": "",
            "phonetic": "",
            "error": "Ошибка сети. Проверьте подключение к интернету."
        }

    if not translation:
        return {
            "found": False,
            "word": clean_word,
            "translation": "",
            "phonetic": "",
            "error": f"Перевод для «{clean_word}» не найден."
        }

    return {
        "found": True,
        "word": clean_word,
        "translation": translation.lower(),
        "phonetic": f"[{phonetic}]" if phonetic else "",
        "error": ""
    }

def parse_word_pack(raw_text: str, lang_pair: str = "en-ru") -> list[tuple[str, str]]:
    parsed_pairs = []
    separators = ["\t", ";", " — ", " - ", ":"]

    for line in raw_text.strip().splitlines():
        clean_line = line.strip()
        if not clean_line or clean_line.startswith("#"):
            continue

        for sep in separators:
            if sep in clean_line:
                parts = clean_line.split(sep, 1)
                word = parts[0].strip().lower()
                translation = parts[1].strip().lower()
                if word and translation and is_valid_word(word, lang_pair):
                    parsed_pairs.append((word, translation))
                break

    return parsed_pairs

def detect_pack_language(pairs: list[tuple[str, str]], fallback_lang: str = "en-ru") -> str:
    if not pairs:
        return fallback_lang

    de_markers = ("ä", "ö", "ü", "ß", "sch", "tsch", "ung", "heit", "keit", "chen", "lein")
    ru_pattern = re.compile(r"[а-яА-ЯёЁ]")

    de_left_score = 0
    de_right_score = 0
    ru_right_score = 0

    for word, trans in pairs[:40]:
        w_low = word.lower()
        t_low = trans.lower()

        if any(m in w_low for m in de_markers):
            de_left_score += 2
        if any(m in t_low for m in de_markers):
            de_right_score += 2
        if ru_pattern.search(t_low):
            ru_right_score += 1

    if ru_right_score == 0 and de_right_score > 0:
        return "en-de"
    if de_left_score >= 2:
        return "de-ru"

    return fallback_lang

