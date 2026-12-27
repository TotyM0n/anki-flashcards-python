import random
import flet as ft
from database import get_all_cards, register_study_activity
from tts import get_audio_file

BG_COLOR = "#141416"
CARD_BG = "#1F1F24"
BORDER_COLOR = "#32323A"
ACCENT_YELLOW = "#FDE047"
DARK_TEXT = "#141416"
TEXT_MAIN = "#F4F4F5"
TEXT_MUTED = "#A1A1AA"


def clean_translation(raw_trans: str) -> str:
    if raw_trans.startswith("[") and " — " in raw_trans:
        return raw_trans.split(" — ", 1)[1].strip()
    return raw_trans.strip()


class TrainerView(ft.Column):
    def __init__(self, page: ft.Page, audio_player, on_streak_update):
        super().__init__()
        self._page = page
        self.audio_player = audio_player
        self.on_streak_update = on_streak_update

        self.current_lang = "en-ru"
        self.all_cards = []
        self.session_cards = []
        self.current_index = 0
        self.correct_count = 0
        self.current_card = None
        self.mode = None

        self.expand = True
        self.visible = False
        self.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        self.spacing = 14

        self.progress_text = ft.Text("Слово 0 из 0", size=13, color=TEXT_MUTED, weight=ft.FontWeight.W_500)
        self.restart_btn = ft.IconButton(
            icon=ft.Icons.REFRESH_ROUNDED,
            icon_color=ACCENT_YELLOW,
            icon_size=20,
            tooltip="Начать заново",
            on_click=lambda _: self.start_session(self.current_lang, force=True),
        )


        self.task_hint = ft.Text("", size=12, color=ACCENT_YELLOW, weight=ft.FontWeight.W_500)
        self.question_text = ft.Text(
            "",
            size=28,
            weight=ft.FontWeight.BOLD,
            color=TEXT_MAIN,
            text_align=ft.TextAlign.CENTER,
        )
        self.speak_btn = ft.IconButton(
            icon=ft.Icons.VOLUME_UP_ROUNDED,
            icon_color=ACCENT_YELLOW,
            icon_size=26,
            tooltip="Прослушать слово",
            on_click=self.on_speak_click,
        )

        self.question_card = ft.Container(
            content=ft.Column(
                controls=[self.task_hint, self.speak_btn, self.question_text],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_COLOR),
            border_radius=20,
            padding=20,
            height=190,
            alignment=ft.Alignment.CENTER,
        )

        self.interaction_area = ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )

        self.feedback_text = ft.Text("", size=15, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER)
        self.next_btn = ft.Button(
            content=ft.Text("Дальше", size=15, weight=ft.FontWeight.BOLD, color=DARK_TEXT),
            bgcolor=ACCENT_YELLOW,
            width=260,
            height=46,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)),
            visible=False,
            on_click=self.next_question,
        )

        self.stats_container = ft.Container(visible=False, expand=True, alignment=ft.Alignment.CENTER)

        self.game_container = ft.Column(
            controls=[
                ft.Row(
                    controls=[self.progress_text, self.restart_btn],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                self.question_card,
                self.interaction_area,
                self.feedback_text,
                self.next_btn,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            expand=True,
        )

        self.controls = [self.game_container, self.stats_container]

    async def on_speak_click(self, e):
        if not self.current_card:
            return
        try:
            mp3_path = get_audio_file(self.current_card["word"], self.current_lang)
            if mp3_path:
                self.audio_player.src = mp3_path
                self.audio_player.update()
                await self.audio_player.play()
        except Exception:
            pass

    def start_session(self, lang: str, force: bool = False):
        if not force and self.current_lang == lang and len(self.session_cards) > 0:
            self._page.update()
            return

        self.current_lang = lang
        self.all_cards = get_all_cards(lang)
        self.stats_container.visible = False
        self.game_container.visible = True

        if len(self.all_cards) < 4:
            self.session_cards = []
            self.progress_text.value = "Недостаточно слов"
            self.task_hint.value = "Внимание"
            self.speak_btn.visible = False
            self.question_text.size = 18
            self.question_text.value = "Добавьте минимум 4 слова в эту колоду, чтобы запустить тренажёр!"
            self.interaction_area.controls.clear()
            self.feedback_text.value = ""
            self.next_btn.visible = False
            self._page.update()
            return

        pool = list(self.all_cards)
        random.shuffle(pool)
        self.session_cards = pool[:10]
        self.current_index = 0
        self.correct_count = 0
        self.load_question()

    def load_question(self):
        if self.current_index >= len(self.session_cards):
            self.show_stats()
            return

        self.current_card = self.session_cards[self.current_index]
        self.progress_text.value = f"Вопрос {self.current_index + 1} из {len(self.session_cards)}"
        self.feedback_text.value = ""
        self.next_btn.visible = False
        self.interaction_area.controls.clear()
        self.question_text.size = 28

        self.mode = random.choice(["choice", "input"])

        if self.mode == "choice":
            self.setup_choice_mode()
        else:
            self.setup_input_mode()

        self._page.update()

    def setup_choice_mode(self):
        self.task_hint.value = "Выберите правильный перевод"
        self.speak_btn.visible = True
        self.question_text.value = self.current_card["word"]

        correct_trans = clean_translation(self.current_card["translation"])
        other_trans = list({
            clean_translation(c["translation"])
            for c in self.all_cards
            if clean_translation(c["translation"]).lower() != correct_trans.lower()
        })

        while len(other_trans) < 3:
            other_trans.append("—")

        options = random.sample(other_trans, 3) + [correct_trans]
        random.shuffle(options)

        for opt in options:
            btn = ft.Button(
                content=ft.Text(opt, size=14, weight=ft.FontWeight.W_500, color=TEXT_MAIN, text_align=ft.TextAlign.CENTER),
                bgcolor=CARD_BG,
                width=320,
                height=44,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=12),
                    side=ft.BorderSide(1, BORDER_COLOR),
                ),
                on_click=lambda e, selected=opt, btn_ref=None: self.check_choice(selected, e.control),
            )
            self.interaction_area.controls.append(btn)

    def setup_input_mode(self):
        self.task_hint.value = "Напишите слово на иностранном языке"
        # Прячем кнопку озвучки до ответа, чтобы не спойлерить правописание на слух
        self.speak_btn.visible = False
        self.question_text.value = clean_translation(self.current_card["translation"])

        self.input_field = ft.TextField(
            hint_text="Введите слово...",
            border_color=BORDER_COLOR,
            focused_border_color=ACCENT_YELLOW,
            cursor_color=ACCENT_YELLOW,
            text_align=ft.TextAlign.CENTER,
            width=320,
            autofocus=True,
            on_submit=lambda _: self.check_input(),
        )
        submit_btn = ft.Button(
            content=ft.Text("Проверить", size=15, weight=ft.FontWeight.BOLD, color=DARK_TEXT),
            bgcolor=ACCENT_YELLOW,
            width=320,
            height=46,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
            on_click=lambda _: self.check_input(),
        )
        self.interaction_area.controls.extend([self.input_field, submit_btn])

    def check_choice(self, selected: str, clicked_btn: ft.Button):
        correct = clean_translation(self.current_card["translation"])

        for btn in self.interaction_area.controls:
            btn.disabled = True
            btn_text = btn.content.value
            if btn_text == correct:
                btn.style.side = ft.BorderSide(2, "#4ADE80")
            elif btn == clicked_btn and selected != correct:
                btn.style.side = ft.BorderSide(2, "#F87171")

        if selected == correct:
            self.correct_count += 1
            self.feedback_text.value = "Верно! 🔥"
            self.feedback_text.color = "#4ADE80"
        else:
            self.feedback_text.value = f"Ошибка! Правильно: {correct}"
            self.feedback_text.color = "#F87171"

        self.next_btn.visible = True
        self._page.update()

    def check_input(self):
        user_val = (self.input_field.value or "").strip().lower()
        if not user_val:
            return

        correct_word = self.current_card["word"].strip()
        self.input_field.disabled = True
        self.interaction_area.controls[1].disabled = True
        self.speak_btn.visible = True

        if user_val == correct_word.lower():
            self.correct_count += 1
            self.feedback_text.value = "Отлично! Написано без ошибок ✅"
            self.feedback_text.color = "#4ADE80"
        else:
            self.feedback_text.value = f"Неверно! Правильно: {correct_word}"
            self.feedback_text.color = "#F87171"

        self.next_btn.visible = True
        self._page.update()

    def next_question(self, e):
        self.current_index += 1
        self.load_question()

    def show_stats(self):
        register_study_activity()
        self.on_streak_update()

        total = len(self.session_cards)
        percent = int((self.correct_count / total) * 100) if total else 0

        self.game_container.visible = False
        self.stats_container.visible = True
        self.stats_container.content = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, size=64, color=ACCENT_YELLOW),
                    ft.Text("Тренировка завершена!", size=24, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                    ft.Text(
                        f"Результат: {self.correct_count} из {total} ({percent}%)",
                        size=18,
                        color=ACCENT_YELLOW,
                        weight=ft.FontWeight.W_500,
                    ),
                    ft.Text("Ударный режим засчитан 🔥", size=13, color=TEXT_MUTED),
                    ft.Container(height=10),
                    ft.Button(
                        content=ft.Text("Сыграть ещё раз", size=15, weight=ft.FontWeight.BOLD, color=DARK_TEXT),
                        bgcolor=ACCENT_YELLOW,
                        width=240,
                        height=48,
                        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)),
                        on_click=lambda _: self.start_session(self.current_lang, force=True),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_COLOR),
            border_radius=20,
            padding=28,
            alignment=ft.Alignment.CENTER,
        )
        self._page.update()
