from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PyQt6 import QtCore, QtGui


def theme_assets_root() -> Path:
    return Path(__file__).resolve().parent / "assets"


def icon_path(name: str) -> Path:
    normalized = str(name or "").strip().replace("\\", "/").strip("/")
    if not normalized:
        raise ValueError("icon name cannot be empty")
    candidate = theme_assets_root() / "icons" / f"{normalized}.svg"
    return candidate.resolve()


@lru_cache(maxsize=64)
def load_icon(name: str) -> QtGui.QIcon:
    path = icon_path(name)
    if not path.is_file():
        return QtGui.QIcon()
    return QtGui.QIcon(str(path))


@lru_cache(maxsize=64)
def load_pixmap(name: str, width: int, height: int) -> QtGui.QPixmap:
    icon = load_icon(name)
    if icon.isNull():
        return QtGui.QPixmap()
    return icon.pixmap(QtCore.QSize(int(width), int(height)))
