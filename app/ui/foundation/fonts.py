from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from PyQt6 import QtGui, QtWidgets


def _is_windows() -> bool:
    return sys.platform.startswith("win")


def _is_macos() -> bool:
    return sys.platform == "darwin"


@lru_cache(maxsize=1)
def _available_families() -> set[str]:
    if QtWidgets.QApplication.instance() is None:
        return set()
    return set(QtGui.QFontDatabase.families())


def _pick_first_available_font_family(candidates: Iterable[str]) -> str:
    available_families = _available_families()
    for family in candidates:
        if family in available_families:
            return family

    if QtWidgets.QApplication.instance() is not None:
        return QtWidgets.QApplication.font().family()
    return QtGui.QFont().family()


def _preferred_ui_families() -> list[str]:
    if _is_macos():
        return [
            "SF Pro Text",
            "PingFang SC",
            "Hiragino Sans GB",
            "Heiti SC",
            "STHeiti",
            "Helvetica Neue",
            "Arial",
        ]
    if _is_windows():
        return [
            "Segoe UI Variable",
            "Microsoft YaHei UI",
            "Microsoft YaHei",
            "Segoe UI",
            "HarmonyOS Sans SC",
            "MiSans",
        ]
    return [
        "Noto Sans SC",
        "Noto Sans CJK SC",
        "Noto Sans",
        "DejaVu Sans",
    ]


def _preferred_monospace_families() -> list[str]:
    if _is_macos():
        return [
            "SF Mono",
            "Menlo",
            "Monaco",
        ]
    if _is_windows():
        return [
            "Consolas",
            "Cascadia Mono",
            "Cascadia Code",
            "Courier New",
        ]
    return [
        "Noto Sans Mono",
        "DejaVu Sans Mono",
        "Liberation Mono",
        "Monospace",
    ]


def _preferred_emoji_families() -> list[str]:
    if _is_macos():
        return ["Apple Color Emoji"]
    if _is_windows():
        return ["Segoe UI Emoji"]
    return ["Noto Color Emoji"]


def _display_font_assets_dir() -> Path:
    return Path(__file__).resolve().parent / "theme" / "assets" / "fonts"


def _preferred_display_families() -> list[str]:
    if _is_macos():
        return [
            "SF Pro Display",
            "SF Pro Text",
            "PingFang SC",
            "Helvetica Neue",
            ui_font_family(),
        ]
    if _is_windows():
        return [
            "Segoe UI Variable Display",
            "Segoe UI Variable",
            "Microsoft YaHei UI",
            "HarmonyOS Sans SC",
            "MiSans",
            "Noto Sans SC",
            ui_font_family(),
        ]
    return [
        "Noto Sans Display",
        "Noto Sans SC",
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        ui_font_family(),
    ]


@lru_cache(maxsize=1)
def ui_font_family() -> str:
    return _pick_first_available_font_family(_preferred_ui_families())


@lru_cache(maxsize=1)
def monospace_font_family() -> str:
    return _pick_first_available_font_family(_preferred_monospace_families())


@lru_cache(maxsize=1)
def emoji_font_family() -> str:
    return _pick_first_available_font_family(_preferred_emoji_families())


@lru_cache(maxsize=1)
def display_font_family() -> str:
    install_application_fonts()
    return _pick_first_available_font_family(_preferred_display_families())


def ui_font(point_size: int, *, bold: bool = False, italic: bool = False) -> QtGui.QFont:
    font = QtGui.QFont(ui_font_family(), int(point_size))
    font.setBold(bool(bold))
    font.setItalic(bool(italic))
    return font


def monospace_font(point_size: int, *, bold: bool = False, italic: bool = False) -> QtGui.QFont:
    font = QtGui.QFont(monospace_font_family(), int(point_size))
    font.setStyleHint(QtGui.QFont.StyleHint.Monospace)
    font.setFixedPitch(True)
    font.setBold(bool(bold))
    font.setItalic(bool(italic))
    return font


def emoji_font(point_size: int, *, bold: bool = False, italic: bool = False) -> QtGui.QFont:
    font = QtGui.QFont(emoji_font_family(), int(point_size))
    font.setBold(bool(bold))
    font.setItalic(bool(italic))
    return font


def display_font(point_size: int, *, bold: bool = False, italic: bool = False) -> QtGui.QFont:
    font = QtGui.QFont(display_font_family(), int(point_size))
    font.setBold(bool(bold))
    font.setItalic(bool(italic))
    font.setStyleStrategy(QtGui.QFont.StyleStrategy.PreferAntialias)
    return font


_font_substitutions_installed = False
_application_fonts_installed = False


def reset_font_caches() -> None:
    _available_families.cache_clear()
    ui_font_family.cache_clear()
    monospace_font_family.cache_clear()
    emoji_font_family.cache_clear()
    display_font_family.cache_clear()


def install_application_fonts() -> None:
    global _application_fonts_installed
    if _application_fonts_installed:
        return
    _application_fonts_installed = True

    if QtWidgets.QApplication.instance() is None:
        return

    assets_dir = _display_font_assets_dir()
    if not assets_dir.is_dir():
        return

    font_files = list(sorted(assets_dir.glob("*.ttf")))
    font_files.extend(sorted(assets_dir.glob("*.otf")))
    for font_file in font_files:
        QtGui.QFontDatabase.addApplicationFont(str(font_file))

    reset_font_caches()


def install_platform_font_substitutions() -> None:
    global _font_substitutions_installed
    if _font_substitutions_installed:
        return
    _font_substitutions_installed = True

    install_application_fonts()

    ui_family = ui_font_family()
    mono_family = monospace_font_family()
    emoji_family = emoji_font_family()
    display_family = display_font_family()

    _insert_substitutions("Microsoft YaHei UI", [ui_family])
    _insert_substitutions("Microsoft YaHei", [ui_family])
    _insert_substitutions("Consolas", [mono_family])
    _insert_substitutions("Segoe UI Emoji", [emoji_family])
    _insert_substitutions("Source Han Serif SC", [display_family])
    _insert_substitutions("ZCOOL XiaoWei", [display_family])
    _insert_substitutions("Songti SC", [display_family])


def _insert_substitutions(source_family: str, target_families: list[str]) -> None:
    if not target_families:
        return
    QtGui.QFont.insertSubstitutions(source_family, target_families)
