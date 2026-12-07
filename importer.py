import re
import requests
from urllib.parse import urlunparse

def is_valid_english_word(text: str) -> bool:
    """Проверяет, что строка состоит из английских букв (допускаются дефис, апостроф и пробел)."""
    return bool(re.fullmatch(r"[a-zA-Z\s\-']+", text))

def get_word_info(word: str) -> dict:
    """
    Ищет перевод и транскрипцию в Skyeng API.
    Возвращает словарь с флагом found (True — найдено, False — мусор или нет в словаре).
    """
    clean_word = word.strip().lower()
    if not clean_word or not is_valid_english_word(clean_word):
        return {
            "found": False,
            "word": clean_word,
            "translation": "",
            "phonetic": "",
            "error": "Введите корректное английское слово (только латиница)."
        }

    translation = ""
    phonetic = ""

    try:
        url = urlunparse(("https", "dictionary.skyeng.ru", "/api/public/v1/words/search", "", f"search={clean_word}", ""))
        response = requests.get(url, timeout=6)

        if response.status_code == 200:
            data = response.json()
            for entry in data:
                if entry.get("text", "").lower() == clean_word:
                    meanings = entry.get("meanings", [])
                    if meanings:
                        first_meaning = next(iter(meanings))
                        phonetic = first_meaning.get("transcription", "")
                        trans_obj = first_meaning.get("translation", {})
                        translation = trans_obj.get("text", "")
                        break
        else:
            return {
                "found": False,
                "word": clean_word,
                "translation": "",
                "phonetic": "",
                "error": f"Сервер словаря недоступен (код {response.status_code})."
            }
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
            "error": f"Слово «{clean_word}» не найдено в словаре."
        }

    return {
        "found": True,
        "word": clean_word,
        "translation": translation.lower(),
        "phonetic": f"[{phonetic}]" if phonetic else "",
        "error": ""
    }

def parse_word_pack(raw_text: str) -> list[tuple[str, str]]:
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
                if word and translation and is_valid_english_word(word):
                    parsed_pairs.append((word, translation))
                break

    return parsed_pairs
