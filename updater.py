import json
import urllib.request
import asyncio
import flet as ft

GITHUB_REPO = "TotyM0n/anki-flashcards-python"
APP_VERSION = "1.3.0"

BG_COLOR = "#141416"
CARD_BG = "#1F1F24"
BORDER_COLOR = "#32323A"
ACCENT_YELLOW = "#FDE047"
DARK_TEXT = "#141416"
TEXT_MAIN = "#F4F4F5"
TEXT_MUTED = "#A1A1AA"

ARCH_OPTIONS = {
    "ARM64": {
        "title": "ARM64",
        "desc": "Большинство современных смартфонов",
        "keywords": ["arm64", "v8a"],
        "recommended": True,
    },
    "ARMv7": {
        "title": "ARMv7",
        "desc": "Старые и бюджетные 32-битные Android",
        "armeabi": ["armeabi", "v7a"],
        "keywords": ["armeabi", "v7a", "armv7"],
        "recommended": False,
    },
    "Universal": {
        "title": "Universal",
        "desc": "Универсальный APK для любых устройств",
        "keywords": ["universal", "release", "app"],
        "recommended": False,
    },
}


def parse_version(ver_str: str) -> tuple:
    clean = ver_str.lower().lstrip("v").strip()
    parts = []
    for p in clean.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def fetch_latest_release_sync() -> dict | None:
    url = f"https://github.com{GITHUB_REPO}/releases/latest"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Manki-App-Updater", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            tag = data.get("tag_name", f"v{APP_VERSION}")
            html_url = data.get("html_url", f"https://github.com/{GITHUB_REPO}/releases")
            body = (data.get("body") or "").strip()
            assets = []
            for a in data.get("assets", []):
                name = a.get("name", "")
                if name.endswith(".apk"):
                    assets.append({
                        "name": name,
                        "url": a.get("browser_download_url", html_url),
                        "size_mb": round(a.get("size", 0) / (1024 * 1024), 1),
                    })
            return {
                "tag": tag,
                "version": tag.lstrip("v"),
                "html_url": html_url,
                "body": body or "Улучшена стабильность и производительность приложения.",
                "assets": assets,
            }
    except Exception:
        return None


class UpdateView(ft.Column):
    def __init__(self, page: ft.Page, on_back):
        super().__init__()
        self._page = page
        self.on_back = on_back
        self.url_launcher = ft.UrlLauncher()

        self.selected_arch = "ARM64"
        self.latest_release = None
        self.update_available = False
        self.changelog_expanded = False

        self.expand = True
        self.visible = False
        self.scroll = ft.ScrollMode.AUTO
        self.spacing = 14

        top_bar = ft.Row(
            controls=[
                ft.Row(
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.ARROW_BACK_ROUNDED,
                            icon_color=TEXT_MAIN,
                            on_click=lambda _: self.on_back(),
                        ),
                        ft.Text("Обновление", size=20, weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
                    ],
                    spacing=4,
                ),
                ft.IconButton(
                    icon=ft.Icons.CODE_ROUNDED,
                    icon_color=TEXT_MAIN,
                    tooltip="Репозиторий на GitHub",
                    on_click=self.open_github_repo,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        self.hero_icon = ft.Icon(ft.Icons.SYNC_ROUNDED, size=34, color=ACCENT_YELLOW)
        hero_circle = ft.Container(
            content=self.hero_icon,
            width=68,
            height=68,
            border_radius=34,
            bgcolor=CARD_BG,
            border=ft.Border.all(1.5, ACCENT_YELLOW),
            alignment=ft.Alignment.CENTER,
        )

        self.version_title = ft.Text(
            f"Версия v{APP_VERSION}",
            size=26,
            weight=ft.FontWeight.BOLD,
            color=TEXT_MAIN,
            text_align=ft.TextAlign.CENTER,
        )

        self.status_badge_text = ft.Text(
            "УСТАНОВЛЕНА АКТУАЛЬНАЯ ВЕРСИЯ",
            size=11,
            weight=ft.FontWeight.BOLD,
            color=ACCENT_YELLOW,
        )
        self.status_badge = ft.Container(
            content=self.status_badge_text,
            bgcolor=CARD_BG,
            border=ft.Border.all(1, ACCENT_YELLOW),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=12, vertical=5),
        )

        self.status_desc = ft.Text(
            "У вас установлена последняя официальная версия. Если возникли проблемы или сбои в работе, вы можете переустановить приложение.",
            size=12,
            color=TEXT_MUTED,
            text_align=ft.TextAlign.CENTER,
        )

        hero_section = ft.Column(
            controls=[hero_circle, self.version_title, self.status_badge, self.status_desc],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )

        self.package_section_label = ft.Text(
            "ПАКЕТ ДЛЯ ПЕРЕУСТАНОВКИ",
            size=11,
            weight=ft.FontWeight.BOLD,
            color=TEXT_MUTED,
        )
        self.arch_pill_text = ft.Text("ARM64", size=11, weight=ft.FontWeight.BOLD, color=ACCENT_YELLOW)
        arch_pill = ft.Container(
            content=self.arch_pill_text,
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_COLOR),
            border_radius=8,
            padding=ft.Padding.symmetric(horizontal=8, vertical=3),
        )

        self.arch_title_text = ft.Text("ARM64", size=15, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.arch_desc_text = ft.Text("Большинство современных смартфонов", size=11, color=TEXT_MUTED, max_lines=2)
        self.rec_badge = ft.Container(
            content=ft.Text("РЕКОМЕНДОВАНО", size=9, weight=ft.FontWeight.BOLD, color=ACCENT_YELLOW),
            border=ft.Border.all(1, ACCENT_YELLOW),
            border_radius=6,
            padding=ft.Padding.symmetric(horizontal=6, vertical=2),
        )

        self.arch_dropdown = ft.Dropdown(
            value="ARM64",
            width=125,
            text_size=12,
            content_padding=ft.Padding.symmetric(horizontal=10, vertical=2),
            border_color=ACCENT_YELLOW,
            focused_border_color=ACCENT_YELLOW,
            options=[
                ft.dropdown.Option("ARM64", "ARM64"),
                ft.dropdown.Option("ARMv7", "ARMv7"),
                ft.dropdown.Option("Universal", "Universal"),
            ],
            on_select=self.on_arch_change,
        )

        arch_card = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Container(
                                content=ft.Icon(ft.Icons.VERIFIED_USER_OUTLINED, color=ACCENT_YELLOW, size=22),
                                width=42,
                                height=42,
                                border_radius=12,
                                bgcolor=BG_COLOR,
                                border=ft.Border.all(1, BORDER_COLOR),
                                alignment=ft.Alignment.CENTER,
                            ),
                            ft.Column(
                                controls=[self.arch_title_text, self.arch_desc_text],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                        expand=True,
                    ),
                    ft.Column(
                        controls=[self.rec_badge, self.arch_dropdown],
                        horizontal_alignment=ft.CrossAxisAlignment.END,
                        spacing=4,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, ACCENT_YELLOW),
            border_radius=16,
            padding=14,
        )

        self.action_section_label = ft.Text(
            "ПЕРЕУСТАНОВКА И ВОССТАНОВЛЕНИЕ",
            size=11,
            weight=ft.FontWeight.BOLD,
            color=TEXT_MUTED,
        )

        info_box = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SHIELD_OUTLINED, color=ACCENT_YELLOW, size=20),
                    ft.Text(
                        "Обновление и переустановка позволяют получить новые функции или исправить сбои без потери вашего словаря и прогресса FSRS.",
                        size=11,
                        color=TEXT_MUTED,
                        expand=True,
                    ),
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_COLOR),
            border_radius=14,
            padding=12,
        )

        self.primary_action_text = ft.Text(
            f"Переустановить ARM64 (v{APP_VERSION})",
            size=14,
            weight=ft.FontWeight.BOLD,
            color=DARK_TEXT,
        )
        self.primary_action_btn = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.DOWNLOAD_ROUNDED, size=18, color=DARK_TEXT),
                    self.primary_action_text,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=ACCENT_YELLOW,
            height=48,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=14)),
            on_click=self.on_download_click,
        )

        self.check_btn_text = ft.Text("Проверить обновления", size=14, weight=ft.FontWeight.W_600, color=TEXT_MAIN)
        self.check_btn = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.SYNC_ROUNDED, size=18, color=ACCENT_YELLOW),
                    self.check_btn_text,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=CARD_BG,
            height=46,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=14),
                side=ft.BorderSide(1, BORDER_COLOR),
            ),
            on_click=self.on_manual_check,
        )

        github_release_btn = ft.Button(
            content=ft.Row(
                controls=[
                    ft.Icon(ft.Icons.OPEN_IN_NEW_ROUNDED, size=18, color=TEXT_MUTED),
                    ft.Text("Открыть релиз на GitHub", size=14, weight=ft.FontWeight.W_500, color=TEXT_MAIN),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
            ),
            bgcolor=CARD_BG,
            height=46,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=14),
                side=ft.BorderSide(1, BORDER_COLOR),
            ),
            on_click=self.open_release_page,
        )

        self.changelog_body = ft.Text(
            "• Добавлен интерактивный тренажёр (тест и правописание)\n• Улучшен интерфейс и стабильность FSRS",
            size=12,
            color=TEXT_MUTED,
            visible=False,
        )
        self.changelog_chevron = ft.Icon(ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED, color=TEXT_MUTED)

        changelog_card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Icon(ft.Icons.NEW_RELEASES_OUTLINED, color=ACCENT_YELLOW, size=20),
                                    ft.Text("Что нового в этой версии", size=14, weight=ft.FontWeight.W_600, color=TEXT_MAIN),
                                ],
                                spacing=8,
                            ),
                            self.changelog_chevron,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    self.changelog_body,
                ],
                spacing=8,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_COLOR),
            border_radius=14,
            padding=14,
            on_click=self.toggle_changelog,
        )

        self.controls = [
            top_bar,
            hero_section,
            ft.Container(height=4),
            ft.Row(
                controls=[self.package_section_label, arch_pill],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            arch_card,
            ft.Container(height=4),
            self.action_section_label,
            info_box,
            self.primary_action_btn,
            self.check_btn,
            github_release_btn,
            ft.Container(height=4),
            ft.Text("СПИСОК ИЗМЕНЕНИЙ (CHANGELOG)", size=11, weight=ft.FontWeight.BOLD, color=TEXT_MUTED),
            changelog_card,
            ft.Container(height=16),
        ]

    def toggle_changelog(self, e):
        self.changelog_expanded = not self.changelog_expanded
        self.changelog_body.visible = self.changelog_expanded
        self.changelog_chevron.icon = (
            ft.Icons.KEYBOARD_ARROW_UP_ROUNDED if self.changelog_expanded else ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED
        )
        self._page.update()

    def on_arch_change(self, e):
        self.selected_arch = e.control.value
        info = ARCH_OPTIONS[self.selected_arch]
        self.arch_pill_text.value = info["title"]
        self.arch_title_text.value = info["title"]
        self.arch_desc_text.value = info["desc"]
        self.rec_badge.visible = info["recommended"]
        self.refresh_action_button_label()
        self._page.update()

    def refresh_action_button_label(self):
        target_ver = self.latest_release["version"] if self.latest_release else APP_VERSION
        if self.update_available:
            self.primary_action_text.value = f"Скачать обновление {self.selected_arch} (v{target_ver})"
        else:
            self.primary_action_text.value = f"Переустановить {self.selected_arch} (v{target_ver})"

    def apply_release_data(self, release: dict | None):
        if not release:
            return
        self.latest_release = release
        remote_ver = release["version"]
        self.changelog_body.value = release["body"]

        if parse_version(remote_ver) > parse_version(APP_VERSION):
            self.update_available = True
            self.version_title.value = f"Доступна v{remote_ver}"
            self.status_badge_text.value = f"ДОСТУПНО ОБНОВЛЕНИЕ (ТЕКУЩАЯ v{APP_VERSION})"
            self.status_badge_text.color = "#4ADE80"
            self.status_badge.border = ft.Border.all(1, "#4ADE80")
            self.status_desc.value = "Вышла новая официальная версия Manki. Нажмите кнопку ниже, чтобы скачать и установить обновление."
            self.package_section_label.value = "ПАКЕТ ДЛЯ ОБНОВЛЕНИЯ"
            self.action_section_label.value = "УСТАНОВКА ОБНОВЛЕНИЯ"
        else:
            self.update_available = False
            self.version_title.value = f"Версия v{APP_VERSION}"
            self.status_badge_text.value = "УСТАНОВЛЕНА АКТУАЛЬНАЯ ВЕРСИЯ"
            self.status_badge_text.color = ACCENT_YELLOW
            self.status_badge.border = ft.Border.all(1, ACCENT_YELLOW)
            self.status_desc.value = "У вас установлена последняя официальная версия. Если возникли проблемы или сбои в работе, вы можете переустановить приложение."
            self.package_section_label.value = "ПАКЕТ ДЛЯ ПЕРЕУСТАНОВКИ"
            self.action_section_label.value = "ПЕРЕУСТАНОВКА И ВОССТАНОВЛЕНИЕ"

        self.refresh_action_button_label()

    async def check_updates(self, show_feedback: bool = False):
        if show_feedback:
            self.check_btn.disabled = True
            self.check_btn_text.value = "Проверяю GitHub..."
            self._page.update()

        release = await asyncio.to_thread(fetch_latest_release_sync)
        self.apply_release_data(release)

        if show_feedback:
            self.check_btn.disabled = False
            self.check_btn_text.value = "Проверить обновления"
        self._page.update()
        return self.update_available

    async def on_manual_check(self, e):
        await self.check_updates(show_feedback=True)

    def get_best_download_url(self) -> str:
        if not self.latest_release:
            return f"https://github.com/{GITHUB_REPO}/releases/latest"

        assets = self.latest_release.get("assets", [])
        if not assets:
            return self.latest_release["html_url"]

        keywords = ARCH_OPTIONS[self.selected_arch]["keywords"]
        for asset in assets:
            low_name = asset["name"].lower()
            if any(k in low_name for k in keywords):
                return asset["url"]

        return assets[0]["url"]

    async def on_download_click(self, e):
        url = self.get_best_download_url()
        await self.url_launcher.launch_url(url)

    async def open_release_page(self, e):
        url = self.latest_release["html_url"] if self.latest_release else f"https://github.com/{GITHUB_REPO}/releases/latest"
        await self.url_launcher.launch_url(url)

    async def open_github_repo(self, e):
        await self.url_launcher.launch_url(f"https://github.com/{GITHUB_REPO}")
