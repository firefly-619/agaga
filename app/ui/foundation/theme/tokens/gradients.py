"""Gradient helpers represented as qlineargradient strings."""

from app.ui.foundation.theme.tokens.colors import Colors


class Gradients:
    """Reusable gradients for the workshop theme."""

    @staticmethod
    def primary_horizontal() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:1, y2:0, "
            f"stop:0 {Colors.PRIMARY_LIGHT}, stop:0.54 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK}"
            ")"
        )

    @staticmethod
    def primary_vertical() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {Colors.PRIMARY_LIGHT}, stop:0.42 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK}"
            ")"
        )

    @staticmethod
    def card() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {Colors.BG_CARD}, stop:0.58 {Colors.BG_ELEVATED}, stop:1 {Colors.BG_CARD_HOVER}"
            ")"
        )

    @staticmethod
    def badge() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:1, y2:0, "
            f"stop:0 {Colors.ACCENT_SOFT}, stop:1 {Colors.ACCENT}"
            ")"
        )

    @staticmethod
    def button() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {Colors.PRIMARY}, stop:1 {Colors.PRIMARY_DARK}"
            ")"
        )

    @staticmethod
    def hero() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {Colors.BG_CARD}, stop:0.58 {Colors.BG_HEADER}, stop:1 {Colors.BG_PANEL_ALT}"
            ")"
        )

    @staticmethod
    def nav_shell() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {Colors.RAIL_SURFACE}, "
            f"stop:0.56 {Colors.RAIL_SURFACE_ALT}, "
            "stop:1 rgba(14, 21, 31, 0.98)"
            ")"
        )

    @staticmethod
    def panel_wash() -> str:
        return (
            "qlineargradient("
            "x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {Colors.BG_PANEL}, stop:0.54 {Colors.BG_ELEVATED}, stop:1 {Colors.BG_CARD_HOVER}"
            ")"
        )
