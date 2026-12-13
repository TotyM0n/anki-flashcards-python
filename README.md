# anki-flashcards-python
# 🐵 Manki — Умные карточки для изучения языков

Минималистичное кроссплатформенное приложение для интервального повторения иностранных слов, построенное на базе современного алгоритма памяти **FSRS (Free Spaced Repetition Scheduler)**.

---

## 🇷🇺 Описание (Русский)

### ✨ Основные возможности
* **Алгоритм FSRS:** научный расчёт интервалов повторения с возможностью настроить целевой процент запоминаемости (`Desired Retention` от 80% до 97%).
* **Мультиязычность и раздельные колоды:** поддержка направлений `EN → RU`, `DE → RU` и `EN → DE` с изолированным прогрессом для каждого языка.
* **Автоимпорт из словарей:** автоматический поиск перевода и транскрипции при добавлении новых слов.
* **Массовая загрузка паков:** быстрая вставка списков слов из буфера обмена или импорт готовых `.txt` / `.csv` файлов с автоматической фильтрацией дубликатов.
* **Гибкие режимы обучения:** обратный режим (`RU → EN` / `RU → DE`), досрочное повторение всей колоды вне расписания (Custom Study) и встроенный менеджер словаря с поиском и удалением карточек.

### 🛠 Технологический стек
* **Язык:** Python 3.12+
* **Интерфейс:** Flet (Flutter for Python)
* **Алгоритм памяти:** `fsrs` (Free Spaced Repetition Scheduler)
* **База данных:** SQLite3
* **Сборка Android:** GitHub Actions (`flet build apk`)

### 📦 Готовые паки слов
В **packages** находятся готовые наборы слов в формате `слово - перевод`. Скачайте любой `.txt` файл и загрузите его в приложении через вкладку **«Добавить» → «Загрузить из файла»**.

### 🚀 Установка и запуск из исходников

1. Клонируйте репозиторий:
   ```bash
   git clone https://github.com
   cd anki-flashcards-python
   ```
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Запустите приложение:
   ```bash
   python main.py
   ```

---

## 🇬🇧 Description (English)

**Manki** is a minimalist cross-platform flashcard application powered by the modern **FSRS (Free Spaced Repetition Scheduler)** algorithm.

### ✨ Key Features
* **FSRS Algorithm:** smart spaced repetition scheduling with customizable target memory retention (`Desired Retention` from 80% to 97%).
* **Multi-language Decks:** isolated decks and progress tracking for `EN → RU`, `DE → RU`, and `EN → DE`.
* **Dictionary Auto-Import:** automatic fetching of translations and phonetic transcriptions when adding new words.
* **Bulk Word Pack Import:** paste word lists directly from the clipboard or import `.txt` / `.csv` files with built-in duplicate filtering.
* **Flexible Study Modes:** reverse translation mode, custom study (cram mode) for reviewing cards ahead of schedule, and a built-in dictionary manager with search and deletion.

### 🛠 Tech Stack
* **Language:** Python 3.12+
* **UI Framework:** Flet (Flutter for Python)
* **Spaced Repetition:** `fsrs`
* **Database:** SQLite3
* **CI/CD & Android Build:** GitHub Actions (`flet build apk`)

### 📦 Ready-to-Use Word Packs
Check out the **packages** directory for pre-made word lists (`word - translation`). Download any `.txt` file and import it via the **Add → Load from file (.txt / .csv)** button inside the app.

### 🚀 Installation & Running from Source

1. Clone the repository:
   ```bash
   git clone https://github.com
   cd anki-flashcards-python
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python main.py
   ```
