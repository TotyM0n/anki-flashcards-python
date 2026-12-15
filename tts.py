import os
import hashlib
from gtts import gTTS

STORAGE_DIR = os.getenv("FLET_APP_STORAGE_DATA", ".")
AUDIO_CACHE_DIR = os.path.join(STORAGE_DIR, "audio_cache")
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)

def get_audio_file(word: str, lang_pair: str = "en-ru") -> str:
    clean_word = word.strip()
    if not clean_word:
        return ""

    tts_lang = "de" if lang_pair == "de-ru" else "en"
    file_hash = hashlib.md5(f"{tts_lang}_{clean_word.lower()}".encode("utf-8")).hexdigest()
    file_path = os.path.join(AUDIO_CACHE_DIR, f"{file_hash}.mp3")

    if not os.path.exists(file_path):
        tts = gTTS(text=clean_word, lang=tts_lang, slow=False)
        tts.save(file_path)

    return os.path.abspath(file_path)
