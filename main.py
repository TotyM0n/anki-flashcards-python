import flet as ft
import asyncio
from scheduler import get_next_intervals
from database import (
    init_db, add_word, add_words_bulk,
    get_due_cards, get_all_cards, get_stats,
    review_word, delete_word, delete_all_words_in_lang,
    get_streak_info, register_study_activity)
from importer import get_word_info, parse_word_pack, detect_pack_language
from tts import get_audio_file
import flet_audio as fta
from trainer import TrainerView
from updater import UpdateView, APP_VERSION
import random





BG_COLOR = "#141416"
CARD_BG = "#1F1F24"
BORDER_COLOR = "#32323A"
ACCENT_YELLOW = "#FDE047"
DARK_TEXT = "#141416"
TEXT_MAIN = "#F4F4F5"
TEXT_MUTED = "#A1A1AA"

def main(page: ft.Page):
    page.title = "Manki — Умные карточки"
    page.window.icon = "icon.png"
    page.window.width = 390
    page.window.height = 840
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BG_COLOR
    page.padding = 20

    page.theme = ft.Theme(color_scheme_seed=ACCENT_YELLOW)

    init_db()

    due_cards = []
    current_card = None
    is_translation_shown = False
    target_retention = 0.90
    reverse_mode = False
    cram_mode = False
    current_lang = "en-ru"

    counter_text = ft.Text("", size=13, color=TEXT_MUTED, weight=ft.FontWeight.W_500)

    audio_player = fta.Audio(autoplay=False)

    async def on_speak_click(e):
        if not current_card:
            return
        foreign_word = current_card["word"]
        speak_lang = current_lang
        if current_lang == "en-de" and is_translation_shown:
            foreign_word = current_card["translation"]
            speak_lang = "de-ru"

        try:
            mp3_path = get_audio_file(foreign_word, speak_lang)
            if mp3_path:
                audio_player.src = mp3_path
                audio_player.update()
                await audio_player.play()
        except Exception:
            pass

    speak_btn = ft.IconButton(
        icon=ft.Icons.VOLUME_UP_ROUNDED,
        icon_color=ACCENT_YELLOW,
        icon_size=28,
        tooltip="Прослушать произношение",
        on_click=on_speak_click,
    )

    victory_fire = ft.Icon(
        ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED,
        size=56,
        color="#FF9600",
        visible=False,
    )

    word_text = ft.Text(
        "Загрузка...",
        size=34,
        weight=ft.FontWeight.BOLD,
        color=TEXT_MAIN,
        text_align=ft.TextAlign.CENTER,
    )
    translation_text = ft.Text(
        "",
        size=22,
        color=ACCENT_YELLOW,
        weight=ft.FontWeight.W_500,
        text_align=ft.TextAlign.CENTER,
    )
    def toggle_cram_mode(enabled: bool, go_to_study: bool = False):
        nonlocal cram_mode
        cram_mode = enabled
        cram_switch.value = enabled
        exit_cram_btn.visible = enabled
        if go_to_study and enabled:
            page.navigation_bar.selected_index = 0
            study_view.visible = True
            trainer_view.visible = False
            add_view.visible = False
            settings_view.visible = False
            dict_view.visible = False
        load_next_card()

    exit_cram_btn = ft.TextButton(
        content=ft.Text("Выйти", size=12, color=ACCENT_YELLOW),
        visible=False,
        on_click=lambda e: toggle_cram_mode(False),
    )

    def load_next_card():
        nonlocal due_cards, current_card, is_translation_shown, cram_mode
        due_cards = get_all_cards(current_lang) if cram_mode else get_due_cards(current_lang)
        is_translation_shown = False
        translation_text.value = ""
        rating_row.visible = False

        if due_cards:
            current_card = next(iter(due_cards))
            word_text.value = current_card["translation"] if reverse_mode else current_card["word"]
            mode_label = " (досрочно)" if cram_mode else ""
            counter_text.value = f"В очереди{mode_label}: {len(due_cards)}"
            show_btn.visible = True
            speak_btn.visible = True
            victory_fire.visible = False
        else:
            current_card = None
            cram_mode = False
            cram_switch.value = False
            exit_cram_btn.visible = False
            victory_fire.visible = True
            word_text.value = "Цель дня выполнена!"
            translation_text.value = f"Ударный режим: {get_streak_info()['days']} дн. подряд 🔥"
            counter_text.value = "0 карточек"
            show_btn.visible = False
            speak_btn.visible = False
        page.update()

    def on_show_translation(e):
        nonlocal is_translation_shown
        if current_card and not is_translation_shown:
            translation_text.value = current_card["word"] if reverse_mode else current_card["translation"]
            intervals = get_next_intervals(current_card["fsrs_data"], target_retention)
            for r_val in (1, 2, 3, 4):
                btn_texts[r_val].value = intervals[r_val]
            is_translation_shown = True
            show_btn.visible = False
            rating_row.visible = True
            page.update()

    def on_rate(rating_value: int):
        if current_card:
            review_word(current_card["id"], rating_value, target_retention)
            register_study_activity()
            refresh_streak_ui()
            load_next_card()

    show_btn = ft.Button(
        content=ft.Text("Показать перевод", size = 16, weight=ft.FontWeight.BOLD, color=DARK_TEXT),
        bgcolor=ACCENT_YELLOW,
        width=260,
        height=50,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)),
        on_click=on_show_translation,
    )

    btn_texts = {
        1: ft.Text("1м", size=11, color=TEXT_MUTED, no_wrap=True),
        2: ft.Text("6м", size=11, color=TEXT_MUTED, no_wrap=True),
        3: ft.Text("10м", size=11, color=DARK_TEXT, no_wrap=True),
        4: ft.Text("4д", size=11, color=TEXT_MUTED, no_wrap=True),
    }

    def make_rating_btn(label: str, rating_val: int, is_primary: bool = False):
        return ft.Button(
            content=ft.Column(
                controls=[
                    ft.Text(
                        label,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=DARK_TEXT if is_primary else TEXT_MAIN,
                        max_lines=1,
                        no_wrap=True,
                    ),
                    btn_texts[rating_val],
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=1,
            ),
            bgcolor=ACCENT_YELLOW if is_primary else CARD_BG,
            height=50,
            expand=True,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=10),
                side=ft.BorderSide(1, ACCENT_YELLOW if is_primary else BORDER_COLOR),
                padding=ft.Padding.symmetric(horizontal=4),
            ),
            on_click=lambda e: on_rate(rating_val),
        )

    rating_row = ft.Row(
        controls=[
            make_rating_btn("Снова", 1),
            make_rating_btn("Трудно", 2),
            make_rating_btn("Хорошо", 3, is_primary=True),
            make_rating_btn("Легко", 4),
        ],
        spacing=6,
        visible=False,
    )

    study_view = ft.Column(
        controls=[
            ft.Row(
                controls=[counter_text, exit_cram_btn],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),

            ft.Container(
                content=ft.Column(
                    controls=[
                        speak_btn,
                        victory_fire,
                        word_text,
                        ft.Divider(height=1, color=BORDER_COLOR),
                        translation_text,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=16,
                ),
                bgcolor=CARD_BG,
                border=ft.Border.all(1, BORDER_COLOR),
                border_radius=20,
                padding=28,
                expand = True,
                height=300,
                alignment=ft.Alignment.CENTER,
            ),
            ft.Container(height=10),
            show_btn,
            rating_row,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=16,
    )

    word_input = ft.TextField(
        label="Одно иностранное слово",
        hint_text="Например: serendipity",
        border_color=BORDER_COLOR,
        focused_border_color=ACCENT_YELLOW,
        cursor_color=ACCENT_YELLOW,
        width=360,
    )
    status_text = ft.Text("", size=13, text_align=ft.TextAlign.CENTER)

    def on_import_click(e):
        raw = word_input.value.strip()
        if not raw:
            status_text.value = "Сначала введите слово."
            status_text.color = "#F87171"
            page.update()
            return

        add_btn.disabled = True
        status_text.value = "Ищу слово в словаре..."
        status_text.color = ACCENT_YELLOW
        page.update()

        info = get_word_info(raw, current_lang)
        if not info["found"]:
            status_text.value = info["error"]
            status_text.color = "#F87171"
            add_btn.disabled = False
            page.update()
            return

        full_translation = f"{info['phonetic']} — {info['translation']}" if info["phonetic"] else info["translation"]
        if add_word(info["word"], full_translation, current_lang):
            status_text.value = f"Добавлено: {info['word']}\n{full_translation}"
            status_text.color = "#4ADE80"
            word_input.value = ""
        else:
            status_text.value = f"Слово «{info['word']}» уже есть в базе!"
            status_text.color = ACCENT_YELLOW

        add_btn.disabled = False
        page.update()

    add_btn = ft.Button(
        content=ft.Text("Найти и добавить", size=15, weight=ft.FontWeight.BOLD, color=DARK_TEXT),
        bgcolor=ACCENT_YELLOW,
        width=260,
        height=44,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
        on_click=on_import_click,
    )

    pack_input = ft.TextField(
        label="Вставить пак слов (слово - перевод)",
        hint_text="apple - яблоко\nresilience - устойчивость\neloquent - красноречивый",
        multiline=True,
        min_lines=4,
        max_lines=6,
        border_color=BORDER_COLOR,
        focused_border_color=ACCENT_YELLOW,
        cursor_color=ACCENT_YELLOW,
        width=360,
    )

    def on_pack_import_click(e):
        raw_pack = pack_input.value.strip()
        if not raw_pack:
            status_text.value = "Вставьте список слов в формате: слово - перевод"
            status_text.color = "#F87171"
            page.update()
            return

        pairs = parse_word_pack(raw_pack, current_lang)
        if not pairs:
            status_text.value = "Не удалось распознать пары. Используйте разделитель '-' или ';'"
            status_text.color = "#F87171"
            page.update()
            return

        added, skipped = add_words_bulk(pairs, current_lang)
        status_text.value = f"Загружено новых слов: {added} (пропущено дубликатов: {skipped})"
        status_text.color = "#4ADE80" if added > 0 else ACCENT_YELLOW
        if added > 0:
            pack_input.value = ""
        page.update()

    pack_btn = ft.Button(
        content=ft.Text("Импортировать пак", size=15, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
        bgcolor=CARD_BG,
        width=260,
        height=44,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=12),
            side=ft.BorderSide(1, ACCENT_YELLOW),
        ),
        on_click=on_pack_import_click,
    )

    async def on_pick_file_click(e):
        nonlocal current_lang
        files = await file_picker.pick_files(
            allowed_extensions=["txt", "csv"],
            dialog_title="Выберите файл со словами"
        )
        if not files:
            return

        file_info = next(iter(files))
        file_path = file_info.path

        if not file_path:
            status_text.value = "Не удалось получить путь к файлу."
            status_text.color = "#F87171"
            page.update()
            return

        try:
            try:
                with open(file_path, "r", encoding="utf-8-sig") as f:
                    content = f.read()
            except UnicodeDecodeError:
                with open(file_path, "r", encoding="cp1251") as f:
                    content = f.read()

            raw_pairs = parse_word_pack(content, "de-ru")
            if not raw_pairs:
                status_text.value = "В файле не найдено подходящих пар (формат: слово - перевод)."
                status_text.color = "#F87171"
                page.update()
                return

            detected_lang = detect_pack_language(raw_pairs, current_lang)
            if detected_lang != current_lang:
                current_lang = detected_lang
                lang_dropdown.value = detected_lang

            added, skipped = add_words_bulk(raw_pairs, current_lang)
            status_text.value = f"[{current_lang.upper()}] Файл «{file_info.name}»: добавлено {added} (дублей: {skipped})"
            status_text.color = "#4ADE80" if added > 0 else ACCENT_YELLOW
            page.update()

        except Exception as ex:
            status_text.value = f"Ошибка чтения файла: {ex}"
            status_text.color = "#F87171"
            page.update()

    file_btn = ft.Button(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.UPLOAD_FILE, size=18, color=ACCENT_YELLOW),
                ft.Text("Из файла (.txt / .csv)", size=13, weight=ft.FontWeight.W_500, color=TEXT_MAIN),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=6,
        ),
        bgcolor=CARD_BG,
        width=260,
        height=44,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=12),
            side=ft.BorderSide(1, BORDER_COLOR),
        ),
        on_click=on_pick_file_click,
    )

    file_picker = ft.FilePicker()
    add_view = ft.Column(
        controls=[
            ft.Text("Добавить слова", size=20, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
            word_input,
            add_btn,
            ft.Divider(height=16, color=BORDER_COLOR),
            pack_input,
            pack_btn,
            file_btn,
            status_text,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
        visible=False,
    )

    trainer_view = TrainerView(
        page=page,
        audio_player=audio_player,
        on_streak_update=lambda: refresh_streak_ui(),
    )

    def on_nav_change(e):
        index = e.control.selected_index
        study_view.visible = (index == 0)
        trainer_view.visible = (index == 1)
        add_view.visible = (index == 2)
        dict_view.visible = (index == 3)
        settings_view.visible = (index == 4)
        if index == 0:
            load_next_card()
        elif index == 1:
            trainer_view.start_session(current_lang)
        elif index == 3:
            refresh_dictionary()
        elif index == 4:
            refresh_stats()
        page.update()

    page.navigation_bar = ft.NavigationBar(
        bgcolor=CARD_BG,
        indicator_color=ACCENT_YELLOW,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.SCHOOL_OUTLINED, selected_icon=ft.Icons.SCHOOL, label="Учить"),
            ft.NavigationBarDestination(icon=ft.Icons.SPORTS_ESPORTS_OUTLINED, selected_icon=ft.Icons.SPORTS_ESPORTS,
                                        label="Практика"),
            ft.NavigationBarDestination(icon=ft.Icons.ADD_CIRCLE_OUTLINE, selected_icon=ft.Icons.ADD_CIRCLE,
                                        label="Добавить"),
            ft.NavigationBarDestination(icon=ft.Icons.LIST_ALT_OUTLINED, selected_icon=ft.Icons.LIST_ALT,
                                        label="Словарь"),
            ft.NavigationBarDestination(icon=ft.Icons.TUNE, selected_icon=ft.Icons.TUNE, label="Настройки"),
        ],
        on_change=on_nav_change,
    )

    def on_lang_change(e):
        nonlocal current_lang
        current_lang = e.control.value
        load_next_card()
        refresh_stats()
        if trainer_view.visible:
            trainer_view.start_session(current_lang)
        page.update()
        refresh_dictionary()

    lang_dropdown = ft.Dropdown(
        value="en-ru",
        width=148,
        text_size=12,
        content_padding=ft.Padding.symmetric(horizontal=8, vertical=2),
        border_color=BORDER_COLOR,
        focused_border_color=ACCENT_YELLOW,
        options=[
            ft.dropdown.Option("en-ru", "EN → RU"),
            ft.dropdown.Option("de-ru", "DE → RU"),
            ft.dropdown.Option("en-de", "EN → DE"),
        ],
        on_select=on_lang_change,
    )

    streak_icon = ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, size=20, color=TEXT_MUTED)
    streak_count_text = ft.Text("0", size=14, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)

    streak_badge = ft.Container(
        content=ft.Row(
            controls=[streak_icon, streak_count_text],
            spacing=3,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=CARD_BG,
        border=ft.Border.all(1, BORDER_COLOR),
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
        tooltip="Ударный режим (дней подряд)",
    )

    def refresh_streak_ui():
        info = get_streak_info()
        streak_count_text.value = str(info["days"])
        if info["active_today"]:
            streak_icon.color = "#FF9600"
            streak_count_text.color = "#FF9600"
            streak_badge.border = ft.Border.all(1, "#FF9600")
        else:
            streak_icon.color = TEXT_MUTED
            streak_count_text.color = TEXT_MUTED
            streak_badge.border = ft.Border.all(1, BORDER_COLOR)


    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.Container(
                            content=ft.Image(src="icon.png", width=38, height=38, fit=ft.BoxFit.COVER),
                            border_radius=19,
                            border=ft.Border.all(2, ACCENT_YELLOW),
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                        ),
                        ft.Text("Manki", size=24, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                    ],
                    spacing=10,
                ),
                ft.Row(
                    controls=[streak_badge, lang_dropdown],
                    spacing=6,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        padding=ft.Padding.only(top=4, bottom=8),
    )

    stat_total_text = ft.Text("0", size=24, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
    stat_due_text = ft.Text("0", size=24, weight=ft.FontWeight.BOLD, color=ACCENT_YELLOW)
    retention_label = ft.Text("Целевая запоминаемость FSRS: 90%", size=14, color=TEXT_MAIN)

    def refresh_stats():
        stats = get_stats(current_lang)
        stat_total_text.value = str(stats["total"])
        stat_due_text.value = str(stats["due"])

    def on_retention_change(e):
        nonlocal target_retention
        val = int(e.control.value)
        target_retention = round(val / 100, 2)
        retention_label.value = f"Целевая запоминаемость FSRS: {val}%"
        page.update()

    def on_reverse_toggle(e):
        nonlocal reverse_mode
        reverse_mode = e.control.value
        load_next_card()

    cram_switch = ft.Switch(
        value=False,
        active_color=ACCENT_YELLOW,
        on_change=lambda e: toggle_cram_mode(e.control.value, go_to_study=e.control.value),
    )

    search_input = ft.TextField(
        hint_text="Поиск слова или перевода...",
        prefix_icon=ft.Icons.SEARCH,
        border_color=BORDER_COLOR,
        focused_border_color=ACCENT_YELLOW,
        cursor_color=ACCENT_YELLOW,
        on_change=lambda e: refresh_dictionary(),
    )

    words_list_col = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, expand=True)
    dict_count_text = ft.Text("Слов в колоде: 0", size=12, color=TEXT_MUTED)

    def on_delete_single(card_id: int):
        delete_word(card_id)
        refresh_dictionary()
        refresh_stats()

    def on_clear_deck(e):
        delete_all_words_in_lang(current_lang)
        refresh_dictionary()
        refresh_stats()

    def refresh_dictionary():
        all_cards = get_all_cards(current_lang)
        query = (search_input.value or "").strip().lower()
        if query:
            all_cards = [
                c for c in all_cards
                if query in c["word"].lower() or query in c["translation"].lower()
            ]

        dict_count_text.value = f"Найдено слов: {len(all_cards)}"
        words_list_col.controls.clear()

        if not all_cards:
            words_list_col.controls.append(
                ft.Container(
                    content=ft.Text("Список пуст", color=TEXT_MUTED, size=14),
                    alignment=ft.Alignment.CENTER,
                    padding=20,
                )
            )
        else:
            for card in all_cards:
                cid = card["id"]
                words_list_col.controls.append(
                    ft.Container(
                        content=ft.Row(
                            controls=[
                                ft.Column(
                                    controls=[
                                        ft.Text(card["word"], size=15, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                                        ft.Text(card["translation"], size=12, color=TEXT_MUTED, max_lines=2),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color="#F87171",
                                    tooltip="Удалить слово",
                                    on_click=lambda e, card_id=cid: on_delete_single(card_id),
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        bgcolor=CARD_BG,
                        border=ft.Border.all(1, BORDER_COLOR),
                        border_radius=12,
                        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    )
                )
        page.update()

    dict_view = ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text("Словарь колоды", size=20, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                    ft.TextButton(
                        content=ft.Text("Очистить всё", size=12, color="#F87171"),
                        on_click=on_clear_deck,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            search_input,
            dict_count_text,
            words_list_col,
        ],
        spacing=10,
        expand=True,
        visible=False,
    )

    settings_view = ft.Column(
        controls=[
            ft.Text("Статистика и FSRS", size=20, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
            ft.Row(
                controls=[
                    ft.Container(
                        content=ft.Column([stat_total_text, ft.Text("Всего слов", size=12, color=TEXT_MUTED)],
                                          horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=CARD_BG, border=ft.Border.all(1, BORDER_COLOR), border_radius=14, padding=16,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Column([stat_due_text, ft.Text("На сегодня", size=12, color=TEXT_MUTED)],
                                          horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=CARD_BG, border=ft.Border.all(1, BORDER_COLOR), border_radius=14, padding=16,
                        expand=True,
                    ),
                ],
                spacing=10,
            ),
            ft.Container(
                content=ft.Column(
                    controls=[
                        retention_label,
                        ft.Slider(min=80, max=97, divisions=17, value=90, active_color=ACCENT_YELLOW,
                                  on_change=on_retention_change),
                        ft.Text("Выше процент — чаще повторения и крепче память.", size=11, color=TEXT_MUTED),
                    ],
                    spacing=4,
                ),
                bgcolor=CARD_BG, border=ft.Border.all(1, BORDER_COLOR), border_radius=14, padding=16,
            ),
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Text("Обратный режим (RU → EN)", size=14, color=TEXT_MAIN),
                        ft.Switch(value=False, active_color=ACCENT_YELLOW, on_change=on_reverse_toggle),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=CARD_BG, border=ft.Border.all(1, BORDER_COLOR), border_radius=14, padding=14,
            ),
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Text("Досрочное повторение (все слова)", size=14, color=TEXT_MAIN),
                        cram_switch,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=CARD_BG, border=ft.Border.all(1, BORDER_COLOR), border_radius=14, padding=14,
            ),
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.SYSTEM_UPDATE_ROUNDED, color=ACCENT_YELLOW, size=20),
                                ft.Text(f"Обновление приложения (v{APP_VERSION})", size=14, color=TEXT_MAIN),
                            ],
                            spacing=10,
                        ),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, color=TEXT_MUTED),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor=CARD_BG,
                border=ft.Border.all(1, BORDER_COLOR),
                border_radius=14,
                padding=14,
                on_click=lambda e: open_update_screen(),
            ),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=12,
        visible=False,
    )

    def open_update_screen(e=None):
        header.visible = False
        study_view.visible = False
        trainer_view.visible = False
        add_view.visible = False
        dict_view.visible = False
        settings_view.visible = False
        update_view.visible = True
        page.navigation_bar.visible = False
        page.update()

    def close_update_screen():
        update_view.visible = False
        header.visible = True
        page.navigation_bar.visible = True
        idx = page.navigation_bar.selected_index or 0
        study_view.visible = (idx == 0)
        trainer_view.visible = (idx == 1)
        add_view.visible = (idx == 2)
        dict_view.visible = (idx == 3)
        settings_view.visible = (idx == 4)
        page.update()

    update_view = UpdateView(page=page, on_back=close_update_screen)

    garland_colors = ["#F87171", "#FDE047", "#4ADE80", "#60A5FA", "#F472B6"]
    garland_bulbs = [
        ft.Container(
            width=10,
            height=10,
            border_radius=5,
            bgcolor=garland_colors[i % len(garland_colors)],
            shadow=ft.BoxShadow(blur_radius=8, color=garland_colors[i % len(garland_colors)]),
            animate_opacity=400,
        )
        for i in range(14)
    ]

    garland_bar = ft.Row(
        controls=garland_bulbs,
        alignment=ft.MainAxisAlignment.SPACE_AROUND,
    )

    async def animate_garland():
        step = 0
        while True:
            for idx, bulb in enumerate(garland_bulbs):
                bulb.opacity = 1.0 if (idx + step) % 2 == 0 else 0.25
            step += 1
            try:
                page.update()
            except Exception:
                break
            await asyncio.sleep(0.6)

    snowflakes = []
    for _ in range(22):
        flake = ft.Container(
            content=ft.Text(
                random.choice(["❄", "❅", "•"]),
                size=random.randint(10, 18),
                color=ft.Colors.with_opacity(random.uniform(0.25, 0.6), "#FFFFFF"),
            ),
            left=random.randint(10, 370),
            top=random.randint(-40, 820),
            animate_position=ft.Animation(850, ft.AnimationCurve.LINEAR),
            data=random.randint(35, 65),
        )
        snowflakes.append(flake)

    snow_layer = ft.Stack(
        controls=snowflakes,
        expand=True,
    )

    async def animate_snow():
        while True:
            for flake in snowflakes:
                if flake.top > 840:
                    flake.animate_position = 0
                    flake.top = -25
                    flake.left = random.randint(10, 370)
                else:
                    # Включаем плавное скольжение вниз на 60/120 FPS
                    flake.animate_position = ft.Animation(850, ft.AnimationCurve.LINEAR)
                    flake.top += flake.data
                    flake.left += random.randint(-12, 12)
            try:
                snow_layer.update()
            except Exception:
                break
            await asyncio.sleep(0.8)

    main_screen = ft.SafeArea(
        content=ft.Column(
            controls=[garland_bar, header, study_view, trainer_view, add_view, dict_view, settings_view, update_view],
            expand=True,
        ),
        expand=True,
    )

    monkey_avatar = ft.Container(
        content=ft.Image(src="icon.png", width=120, height=120, fit=ft.BoxFit.COVER),
        border_radius=60,
        border=ft.Border.all(3, ACCENT_YELLOW),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        scale=0.5,
        animate_scale=ft.Animation(500, ft.AnimationCurve.EASE_OUT_BACK),
    )

    splash_overlay = ft.Container(
        content=ft.Column(
            controls=[
                monkey_avatar,
                ft.Text("Manki", size=34, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                ft.Text("С Новым годом! Учим слова 🎄✨", size=14, color=ACCENT_YELLOW),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        ),
        alignment=ft.Alignment.CENTER,
        bgcolor=BG_COLOR,
        expand=True,
        opacity=1.0,
        animate_opacity=400,
    )

    page.navigation_bar.visible = False
    page.padding = 0
    page.add(ft.Stack([snow_layer, main_screen, splash_overlay], expand=True))

    async def play_intro_animation():
        await asyncio.sleep(0.05)
        monkey_avatar.scale = 1.0
        page.update()
        await asyncio.sleep(0.9)
        splash_overlay.opacity = 0.0
        page.navigation_bar.visible = True
        page.update()
        await asyncio.sleep(0.4)
        splash_overlay.visible = False
        page.update()
        has_update = await update_view.check_updates(show_feedback=False)
        if has_update and update_view.latest_release:
            rel = update_view.latest_release

            def go_to_update(e):
                update_dialog.open = False
                open_update_screen()

            def close_dialog(e):
                update_dialog.open = False
                page.update()

            update_dialog = ft.AlertDialog(
                modal=True,
                bgcolor=CARD_BG,
                title=ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.NEW_RELEASES_ROUNDED, color=ACCENT_YELLOW),
                        ft.Text(f"Доступна v{rel['version']}!", size=18, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                    ],
                    spacing=8,
                ),
                content=ft.Text(
                    f"Вышло обновление Manki:\n\n{rel['body'][:220]}",
                    size=13,
                    color=TEXT_MUTED,
                ),
                actions=[
                    ft.TextButton(content=ft.Text("Позже", color=TEXT_MUTED), on_click=close_dialog),
                    ft.Button(
                        content=ft.Text("Обновить", weight=ft.FontWeight.BOLD, color=DARK_TEXT),
                        bgcolor=ACCENT_YELLOW,
                        on_click=go_to_update,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.overlay.append(update_dialog)
            update_dialog.open = True
            page.update()

    load_next_card()
    refresh_streak_ui()
    page.run_task(play_intro_animation)
    page.run_task(animate_garland)
    page.run_task(animate_snow)

ft.run(main, assets_dir="assets")
