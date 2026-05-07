"""Inline text style helpers."""

from app.ui.foundation import fonts as ui_fonts
from app.ui.foundation.theme.tokens import Colors, Sizes


def heading(level: int = 3) -> str:
    if level == 1:
        size = Sizes.FONT_DISPLAY
        family = ui_fonts.display_font_family()
        letter_spacing = "0.8px"
    elif level == 2:
        size = Sizes.FONT_HEADING
        family = ui_fonts.display_font_family()
        letter_spacing = "0.4px"
    elif level == 3:
        size = Sizes.FONT_TITLE
        family = ui_fonts.display_font_family()
        letter_spacing = "0.2px"
    else:
        size = Sizes.FONT_LARGE
        family = ui_fonts.ui_font_family()
        letter_spacing = "0px"
    return (
        f"font-family: '{family}'; "
        f"font-weight: bold; "
        f"font-size: {size}px; "
        f"letter-spacing: {letter_spacing};"
    )


def semantic_success(font_size: int | None = None) -> str:
    size = font_size if font_size is not None else Sizes.FONT_LARGE
    return f"color: {Colors.SUCCESS}; font-weight: bold; font-size: {size}px;"


def semantic_error(font_size: int | None = None) -> str:
    size = font_size if font_size is not None else Sizes.FONT_LARGE
    return f"color: {Colors.ERROR}; font-weight: bold; font-size: {size}px;"
