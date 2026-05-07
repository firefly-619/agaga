"""Atomic QSS snippets for reusable widgets."""

from app.ui.foundation.theme.tokens import Colors, Sizes, Gradients


def card_style(border_radius: int | None = None) -> str:
    radius = border_radius if border_radius is not None else Sizes.RADIUS_LARGE
    return f"""
        QWidget {{
            background: {Colors.GLASS_SURFACE_STRONG};
            border-radius: {radius}px;
            border: 1px solid {Colors.GLASS_BORDER};
        }}
    """


def button_style() -> str:
    return f"""
        QPushButton {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {Colors.COMMAND_SURFACE_STRONG},
                stop:1 {Colors.GLASS_SURFACE}
            );
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 18px;
            padding: 8px 18px;
            font-size: {Sizes.FONT_NORMAL}px;
            font-weight: bold;
            min-height: 40px;
        }}
        QPushButton:hover {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            border-color: {Colors.BORDER_DARK};
        }}
        QPushButton:pressed {{
            background-color: {Colors.BG_SELECTED};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
        }}
        QPushButton:focus {{
            border-color: {Colors.BORDER_FOCUS};
        }}
        QPushButton[kind="primary"] {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {Colors.DECK_DARK},
                stop:1 {Colors.DECK_DARK_ALT}
            );
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border: 1px solid {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QPushButton[kind="primary"]:hover {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 rgba(24, 35, 49, 0.98),
                stop:1 rgba(39, 54, 73, 0.98)
            );
            border-color: rgba(232, 239, 246, 0.26);
        }}
        QPushButton[kind="secondary"] {{
            background: {Colors.COMMAND_SURFACE_STRONG};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
        }}
        QPushButton[kind="secondary"]:hover {{
            background-color: {Colors.COMMAND_SURFACE_HOVER};
            border-color: {Colors.BORDER_DARK};
            color: {Colors.TEXT_BRAND};
        }}
        QPushButton[kind="secondary"]:pressed {{
            background-color: {Colors.BG_SELECTED};
        }}
        QPushButton[kind="danger"] {{
            background-color: {Colors.ERROR};
            color: {Colors.TEXT_ON_PRIMARY};
            border: 1px solid {Colors.ERROR};
        }}
        QPushButton[kind="danger"]:hover {{
            background-color: {Colors.ERROR_LIGHT};
            border-color: {Colors.ERROR_LIGHT};
        }}
        QPushButton[kind="danger"]:pressed {{
            background-color: {Colors.ERROR};
        }}
        QPushButton[kind="toolbar"] {{
            background: {Colors.COMMAND_SURFACE};
            color: {Colors.TEXT_SECONDARY};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 16px;
            padding: 6px 14px;
        }}
        QPushButton[kind="toolbar"]:hover {{
            background-color: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_PRIMARY};
            border-color: {Colors.BORDER_DARK};
        }}
        QPushButton[kind="toolbar"]:pressed {{
            background-color: {Colors.BG_SELECTED};
            color: {Colors.TEXT_BRAND};
        }}
        QPushButton[kind="graph_primary"] {{
            background-color: {Colors.DECK_DARK};
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border: 1px solid {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QPushButton[kind="graph_primary"]:hover {{
            background-color: {Colors.DECK_DARK_ALT};
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QPushButton[kind="graph_primary"]:pressed {{
            background-color: rgba(12, 19, 28, 0.98);
        }}
        QPushButton[kind="graph_subtle"] {{
            background-color: rgba(24, 34, 47, 0.92);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border: 1px solid {Colors.DECK_DARK_EDGE};
        }}
        QPushButton[kind="graph_subtle"]:hover {{
            background-color: rgba(31, 44, 61, 0.96);
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QPushButton[kind="graph_subtle"]:pressed {{
            background-color: rgba(19, 27, 37, 0.98);
        }}
        QPushButton[kind="graph_accent"] {{
            background: rgba(253, 249, 241, 0.96);
            color: {Colors.TEXT_BRAND};
            border: 1px solid rgba(209, 177, 112, 0.78);
        }}
        QPushButton[kind="graph_accent"]:hover {{
            background-color: rgba(255, 253, 247, 1.0);
            border-color: {Colors.ACCENT};
        }}
        QPushButton[kind="graph_accent"]:pressed {{
            background-color: rgba(246, 239, 222, 0.98);
        }}
        QPushButton:disabled {{
            background-color: {Colors.BG_DISABLED};
            color: {Colors.TEXT_DISABLED};
            border-color: {Colors.BORDER_LIGHT};
        }}
    """


def input_style() -> str:
    return f"""
        QLineEdit, QTextEdit, QPlainTextEdit {{
            background: {Colors.GLASS_SURFACE_STRONG};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 18px;
            padding: {Sizes.PADDING_SMALL}px {Sizes.PADDING_LARGE}px;
            font-size: {Sizes.FONT_NORMAL}px;
            selection-background-color: {Colors.BG_SELECTED};
            selection-color: {Colors.TEXT_PRIMARY};
        }}
        QLineEdit[searchDecorated="true"] {{
            padding-left: 10px;
        }}
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
            border: 1px solid {Colors.BORDER_FOCUS};
            background-color: {Colors.COMMAND_SURFACE_HOVER};
        }}
        QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled {{
            background-color: {Colors.BG_DISABLED};
            color: {Colors.TEXT_DISABLED};
        }}
    """


def tree_style() -> str:
    return f"""
        QTreeWidget, QTreeView {{
            background: {Colors.GLASS_PANEL};
            color: {Colors.TEXT_PRIMARY};
            alternate-background-color: {Colors.BG_CARD_HOVER};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 24px;
            outline: none;
            padding: 10px;
            font-size: {Sizes.FONT_NORMAL}px;
        }}
        QTreeWidget::item, QTreeView::item {{
            padding: 10px {Sizes.PADDING_MEDIUM}px;
            border-radius: 16px;
            border: 1px solid transparent;
            margin: 3px 0px;
            color: {Colors.TEXT_PRIMARY};
        }}
        QTreeWidget::item:hover, QTreeView::item:hover {{
            background-color: {Colors.COMMAND_SURFACE};
            border-color: {Colors.GLASS_BORDER};
        }}
        QTreeWidget::item:selected, QTreeView::item:selected {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
        }}
        QTreeWidget[surfaceRole="nav"], QTreeView[surfaceRole="nav"] {{
            background: transparent;
            border: none;
            padding: 0px;
        }}
    """


def list_style() -> str:
    return f"""
        QListWidget {{
            background: {Colors.GLASS_PANEL};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 24px;
            outline: none;
            padding: 10px;
            font-size: {Sizes.FONT_NORMAL}px;
        }}
        QListWidget::item {{
            padding: 11px {Sizes.PADDING_MEDIUM}px;
            border-radius: 16px;
            border: 1px solid transparent;
            margin: 4px 0px;
            color: {Colors.TEXT_PRIMARY};
        }}
        QListWidget::item:hover {{
            background-color: {Colors.COMMAND_SURFACE};
            border-color: {Colors.GLASS_BORDER};
        }}
        QListWidget::item:selected {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
        }}
        QListWidget[surfaceRole="results"] {{
            background: transparent;
            border: none;
            padding: 4px 2px;
        }}
        QListWidget[surfaceRole="results"]::item {{
            background: rgba(250, 252, 254, 0.92);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 24px;
            margin: 7px 0px;
            padding: 15px {Sizes.PADDING_LARGE}px;
        }}
        QListWidget[surfaceRole="results"]::item:hover {{
            background: rgba(255, 255, 255, 0.98);
            border-color: {Colors.GLASS_BORDER_STRONG};
        }}
        QListWidget[surfaceRole="results"]::item:selected {{
            background: rgba(255, 255, 255, 1.0);
            border-color: {Colors.BORDER_DARK};
            color: {Colors.TEXT_BRAND};
        }}
    """


def graph_search_overlay_style() -> str:
    return f"""
        QFrame#graphSearchOverlay {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {Colors.DECK_DARK},
                stop:1 {Colors.DECK_DARK_ALT}
            );
            border: 1px solid {Colors.DECK_DARK_EDGE_STRONG};
            border-radius: 22px;
        }}
        QFrame#graphSearchOverlay QLabel {{
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
        }}
        QFrame#graphSearchOverlay QLineEdit {{
            background: rgba(255, 255, 255, 0.08);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border: 1px solid {Colors.DECK_DARK_EDGE};
            border-radius: 16px;
            min-height: 36px;
        }}
        QFrame#graphSearchOverlay QLineEdit:focus {{
            border-color: {Colors.ACCENT};
            background: rgba(255, 255, 255, 0.12);
        }}
        QLabel#graphSearchCount,
        QLabel#graphSearchPageLabel {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
        }}
        QFrame#graphSearchOverlay QToolButton {{
            border: 1px solid {Colors.DECK_DARK_EDGE};
            background: rgba(255, 255, 255, 0.06);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            padding: 6px;
            border-radius: 12px;
        }}
        QFrame#graphSearchOverlay QToolButton:hover {{
            background-color: rgba(255, 255, 255, 0.12);
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QFrame#graphSearchOverlay QToolButton:pressed {{
            background-color: rgba(255, 255, 255, 0.08);
        }}
        QListWidget#graphSearchResults {{
            background-color: rgba(255, 255, 255, 0.04);
            border: 1px solid {Colors.DECK_DARK_EDGE};
            border-radius: 16px;
            outline: none;
            padding: 4px;
        }}
        QListWidget#graphSearchResults::item {{
            padding: 2px;
            margin: 2px 0px;
            border-radius: 12px;
            color: #F3F7FD;
        }}
        QListWidget#graphSearchResults::item:hover {{
            background-color: rgba(255, 255, 255, 0.08);
        }}
        QListWidget#graphSearchResults::item:selected {{
            background: rgba(255, 255, 255, 0.12);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
        }}
    """


def graph_card_widget_style() -> str:
    return f"""
        QLabel#graphCardSharedBadge {{
            background: {Gradients.badge()};
            color: #1F2730;
            border-radius: 9px;
            padding: 2px 8px;
        }}
        QPushButton#graphCardVariablesButton {{
            background-color: {Colors.SECONDARY};
            color: {Colors.TEXT_ON_PRIMARY};
            border: 1px solid {Colors.SECONDARY};
            border-radius: {Sizes.RADIUS_MEDIUM}px;
            padding: 2px 10px;
        }}
        QPushButton#graphCardVariablesButton:hover {{
            background-color: {Colors.SECONDARY_DARK};
        }}
        QPushButton#graphCardEditButton {{
            background: {Gradients.button()};
            color: {Colors.TEXT_ON_PRIMARY};
            border: 1px solid {Colors.ACCENT};
            border-radius: {Sizes.RADIUS_MEDIUM}px;
            padding: 2px 10px;
        }}
        QPushButton#graphCardEditButton:hover {{
            background: {Gradients.primary_vertical()};
        }}
        QPushButton#graphCardRefButton {{
            background-color: {Colors.BG_CARD};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.BORDER_NORMAL};
            border-radius: 10px;
            padding: 2px 10px;
        }}
        QPushButton#graphCardRefButton:hover {{
            background-color: {Colors.BG_CARD_HOVER};
            border-color: {Colors.ACCENT};
        }}
        QLabel#graphCardName[selected="false"] {{
            color: {Colors.TEXT_PRIMARY};
        }}
        QLabel#graphCardTime[selected="false"] {{
            color: {Colors.TEXT_SECONDARY};
        }}
        QLabel#graphCardDescription[selected="false"] {{
            color: {Colors.TEXT_DISABLED};
            font-style: italic;
        }}
        QLabel#graphCardName[selected="true"],
        QLabel#graphCardTime[selected="true"],
        QLabel#graphCardDescription[selected="true"] {{
            color: {Colors.TEXT_ON_PRIMARY};
        }}
    """


def left_panel_style() -> str:
    return f"""
        QTreeWidget#leftPanel, QTreeView#leftPanel, QListWidget#leftPanel {{
            background: transparent;
            color: {Colors.TEXT_PRIMARY};
            border: none;
            outline: none;
            selection-background-color: transparent;
            padding: {Sizes.PADDING_SMALL}px 0px;
        }}
        QTreeWidget#leftPanel::branch,
        QTreeView#leftPanel::branch {{
            background-color: transparent;
        }}
        QTreeWidget#leftPanel::item,
        QTreeView#leftPanel::item,
        QListWidget#leftPanel::item {{
            padding: 10px {Sizes.PADDING_MEDIUM}px;
            margin: 3px {Sizes.PADDING_SMALL}px;
            border: 1px solid transparent;
            border-radius: 16px;
            color: {Colors.TEXT_PRIMARY};
        }}
        QTreeWidget#leftPanel::item:hover,
        QTreeView#leftPanel::item:hover,
        QListWidget#leftPanel::item:hover {{
            background-color: {Colors.COMMAND_SURFACE};
            border-color: {Colors.GLASS_BORDER};
        }}
        QTreeWidget#leftPanel::item:selected,
        QTreeView#leftPanel::item:selected,
        QListWidget#leftPanel::item:selected,
        QTreeWidget#leftPanel::item:selected:!active,
        QTreeView#leftPanel::item:selected:!active,
        QListWidget#leftPanel::item:selected:!active {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
        }}
    """


def table_style() -> str:
    return f"""
        QTableWidget, QTableView {{
            background: {Colors.GLASS_PANEL};
            color: {Colors.TEXT_PRIMARY};
            gridline-color: {Colors.DIVIDER};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 20px;
            selection-background-color: {Colors.BG_SELECTED};
            selection-color: {Colors.TEXT_PRIMARY};
            alternate-background-color: {Colors.BG_CARD_HOVER};
        }}
        QTableWidget::item, QTableView::item {{
            padding: 8px {Sizes.PADDING_SMALL}px;
        }}
        QTableWidget QLineEdit,
        QTableWidget QTextEdit,
        QTableWidget QPlainTextEdit,
        QTableView QLineEdit,
        QTableView QTextEdit,
        QTableView QPlainTextEdit,
        QTableWidget QComboBox,
        QTableView QComboBox,
        QTableWidget QAbstractSpinBox,
        QTableView QAbstractSpinBox {{
            background-color: transparent;
            border: none;
            padding: 0px;
            margin: 0px;
        }}
        QTableWidget::item:hover, QTableView::item:hover {{
            background-color: {Colors.COMMAND_SURFACE};
        }}
        QHeaderView::section {{
            background: {Colors.COMMAND_SURFACE_STRONG};
            color: {Colors.TEXT_BRAND};
            padding: 9px {Sizes.PADDING_SMALL}px;
            border: none;
            border-bottom: 1px solid {Colors.DIVIDER};
            border-right: 1px solid {Colors.DIVIDER};
            font-weight: bold;
        }}
        QTableCornerButton::section {{
            background: {Colors.COMMAND_SURFACE};
            border: none;
            border-right: 1px solid {Colors.DIVIDER};
            border-bottom: 1px solid {Colors.DIVIDER};
        }}
    """


def scrollbar_style() -> str:
    return f"""
        QScrollBar:vertical {{
            background: transparent;
            width: 12px;
            margin: 3px 2px 3px 0px;
            border-radius: {Sizes.RADIUS_SMALL}px;
        }}
        QScrollBar::handle:vertical {{
            background: {Colors.BORDER_NORMAL};
            border-radius: {Sizes.RADIUS_SMALL}px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {Colors.BORDER_DARK};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background: transparent;
            height: 12px;
            margin: 0px 3px 2px 3px;
            border-radius: {Sizes.RADIUS_SMALL}px;
        }}
        QScrollBar::handle:horizontal {{
            background: {Colors.BORDER_NORMAL};
            border-radius: {Sizes.RADIUS_SMALL}px;
            min-width: 30px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background: {Colors.BORDER_DARK};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}
    """


def tab_style() -> str:
    return f"""
        QTabWidget::pane {{
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 24px;
            background: {Colors.GLASS_PANEL};
        }}
        QTabBar::tab {{
            background-color: {Colors.COMMAND_SURFACE};
            color: {Colors.TEXT_SECONDARY};
            padding: 10px {Sizes.PADDING_LARGE}px;
            border: 1px solid {Colors.GLASS_BORDER};
            border-bottom: none;
            border-top-left-radius: 16px;
            border-top-right-radius: 16px;
            margin-right: 6px;
            min-height: 30px;
        }}
        QTabBar::tab:selected {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
            border-top: 2px solid {Colors.PRIMARY};
            font-weight: bold;
        }}
        QTabBar::tab:hover:!selected {{
            background-color: {Colors.COMMAND_SURFACE_STRONG};
        }}
    """


def right_side_tab_style() -> str:
    return f"""
        QWidget#rightPanelContainer {{
            background: rgba(242, 246, 250, 0.74);
            border-left: 1px solid {Colors.GLASS_BORDER};
            padding: 18px 0px 18px 18px;
        }}
        QTabWidget#sideTab::pane {{
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-top: none;
            border-top-left-radius: 0px;
            border-top-right-radius: 0px;
            border-bottom-left-radius: 32px;
            border-bottom-right-radius: 32px;
            background: {Colors.GLASS_SURFACE_STRONG};
        }}
        QTabWidget#sideTab QTabBar {{
            left: 14px;
        }}
        QTabWidget#sideTab QTabBar::tab {{
            background: rgba(241, 245, 249, 0.90);
            color: {Colors.TEXT_LIGHT_SURFACE_MUTED};
            border: 1px solid {Colors.GLASS_BORDER};
            border-bottom: none;
            border-top-left-radius: 18px;
            border-top-right-radius: 18px;
            padding: 11px 18px 9px 18px;
            margin-right: 8px;
            min-height: 30px;
            min-width: 108px;
            font-weight: bold;
        }}
        QTabWidget#sideTab QTabBar::tab:!selected {{
            margin-top: 6px;
        }}
        QTabWidget#sideTab QTabBar::tab:hover {{
            color: {Colors.TEXT_PRIMARY};
            border-color: {Colors.BORDER_DARK};
            background-color: {Colors.COMMAND_SURFACE_STRONG};
        }}
        QTabWidget#sideTab QTabBar::tab:selected {{
            color: {Colors.TEXT_BRAND};
            background: rgba(255, 255, 255, 0.98);
            border-color: {Colors.GLASS_BORDER_STRONG};
            border-top: 2px solid rgba(148, 167, 190, 0.90);
            padding-top: 12px;
            margin-top: 0px;
        }}
        QTabWidget#sideTab > QWidget {{
            background: transparent;
        }}
    """


def splitter_style() -> str:
    return f"""
        QSplitter {{
            background-color: {Colors.BG_MAIN};
        }}
        QSplitter::handle {{
            background-color: transparent;
        }}
        QSplitter::handle:hover {{
            background-color: {Colors.ACCENT_SOFT};
        }}
        QSplitter::handle:horizontal {{
            width: {Sizes.SPLITTER_HANDLE_WIDTH}px;
            margin: 10px 0px;
        }}
        QSplitter::handle:vertical {{
            height: {Sizes.SPLITTER_HANDLE_WIDTH}px;
            margin: 0px 10px;
        }}
    """


def combo_box_style() -> str:
    return f"""
        QComboBox {{
            background: {Colors.GLASS_SURFACE_STRONG};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 16px;
            padding: {Sizes.PADDING_SMALL}px 12px;
            font-size: {Sizes.FONT_NORMAL}px;
            min-height: {Sizes.INPUT_HEIGHT}px;
        }}
        QComboBox:hover, QComboBox:focus {{
            border-color: {Colors.BORDER_FOCUS};
        }}
        QComboBox QAbstractItemView {{
            background-color: {Colors.BG_CARD};
            border: 1px solid {Colors.GLASS_BORDER};
            selection-background-color: {Colors.BG_SELECTED};
            selection-color: {Colors.TEXT_PRIMARY};
            border-radius: 16px;
        }}
        QComboBox QAbstractItemView::item:selected {{
            background: rgba(224, 237, 255, 0.98);
            color: {Colors.TEXT_BRAND};
        }}
    """


def spin_box_style() -> str:
    return f"""
        QSpinBox, QDoubleSpinBox {{
            background: {Colors.GLASS_SURFACE_STRONG};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 16px;
            padding: {Sizes.PADDING_SMALL}px 12px;
            font-size: {Sizes.FONT_NORMAL}px;
            min-height: {Sizes.INPUT_HEIGHT}px;
        }}
        QSpinBox:focus, QDoubleSpinBox:focus {{
            border-color: {Colors.BORDER_FOCUS};
        }}
    """


def group_box_style() -> str:
    return f"""
        QGroupBox {{
            background: {Colors.GLASS_PANEL};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 22px;
            margin-top: {Sizes.PADDING_LARGE}px;
            padding: {Sizes.PADDING_LARGE}px;
            font-weight: bold;
            color: {Colors.TEXT_PRIMARY};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: {Sizes.PADDING_SMALL}px;
            padding: 0px {Sizes.PADDING_SMALL}px;
            color: {Colors.TEXT_BRAND};
            background-color: {Colors.BG_MAIN};
        }}
    """


def dialog_style() -> str:
    return f"""
        QDialog {{
            background-color: {Colors.BG_MAIN};
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: {Sizes.RADIUS_LARGE}px;
        }}
    """


def conflict_resolution_dialog_style() -> str:
    return f"""
        QLabel#conflictDialogTitle {{
            color: {Colors.WARNING};
        }}
        QLabel#conflictDialogDescription {{
            font-size: 13px;
            color: {Colors.TEXT_PRIMARY};
        }}
        QWidget#conflictTimeInfoBox {{
            background-color: {Colors.BG_HEADER};
            border-radius: 5px;
        }}
        QLabel#conflictTimeLabel {{
            font-size: 12px;
            color: {Colors.TEXT_SECONDARY};
        }}
        QLabel#conflictDialogHint {{
            font-size: 11px;
            color: {Colors.TEXT_HINT};
            margin-top: 5px;
        }}
    """


def context_menu_style() -> str:
    return f"""
        QMenu {{
            background: {Colors.GLASS_SURFACE_STRONG};
            color: {Colors.TEXT_PRIMARY};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 18px;
            padding: 6px 0px;
        }}
        QMenu::item {{
            padding: 8px 14px;
            background: transparent;
            margin: 0px 6px;
            border-radius: {Sizes.RADIUS_MEDIUM}px;
        }}
        QMenu::item:selected {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
        }}
        QMenu::separator {{
            height: 1px;
            margin: 6px 10px;
            background: {Colors.DIVIDER};
        }}
    """


def info_label_style() -> str:
    return (
        f"color: {Colors.TEXT_SECONDARY};"
        f"padding: 8px 10px;"
        f"background-color: {Colors.COMMAND_SURFACE};"
        f"border: 1px solid {Colors.GLASS_BORDER};"
        f"border-radius: {Sizes.RADIUS_MEDIUM}px;"
    )


def info_label_simple_style() -> str:
    return f"color: {Colors.TEXT_SECONDARY}; padding: 10px;"


def info_label_dark_style() -> str:
    return (
        f"color: {Colors.TEXT_DARK_SURFACE_SECONDARY};"
        f"padding: 10px;"
        f"background-color: {Colors.DECK_DARK};"
        f"border: 1px solid {Colors.DECK_DARK_EDGE};"
        f"border-radius: {Sizes.RADIUS_MEDIUM}px;"
    )


def readonly_input_style() -> str:
    return (
        f"background-color: {Colors.BG_DISABLED};"
        f"color: {Colors.TEXT_SECONDARY};"
    )


def hint_text_style() -> str:
    return f"color: {Colors.TEXT_SECONDARY}; font-size: 9pt; padding: 5px;"


def subtle_info_style() -> str:
    return f"color: {Colors.TEXT_SECONDARY}; padding: 5px;"


def status_badge_style(*, object_name: str, background_color: str, text_color: str) -> str:
    return f"""
        QLabel#{object_name} {{
            background-color: {background_color};
            color: {text_color};
            border-radius: {Sizes.RADIUS_ROUND}px;
            border: 1px solid {Colors.BORDER_NORMAL};
            font-weight: bold;
            padding: {Sizes.PADDING_SMALL}px {Sizes.PADDING_LARGE}px;
        }}
    """


def navigation_button_style() -> str:
    return f"""
        QToolButton#navigationButton {{
            border: 1px solid rgba(255, 255, 255, 0.02);
            background: {Colors.RAIL_CARD};
            outline: none;
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
            font-size: {Sizes.FONT_SMALL}px;
            padding: 13px 16px;
            text-align: left;
            border-radius: 24px;
        }}
        QToolButton#navigationButton:hover:!checked {{
            background: {Colors.RAIL_CARD_HOVER};
            border-color: {Colors.RAIL_STROKE};
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
        }}
        QToolButton#navigationButton:checked {{
            background: rgba(248, 251, 254, 0.96);
            border-color: rgba(255, 255, 255, 0.22);
            color: {Colors.TEXT_BRAND};
            font-weight: bold;
        }}
        QToolButton#navigationButton[navKind="extension"] {{
            background: rgba(255, 255, 255, 0.035);
        }}
    """


def toast_content_style() -> str:
    return f"""
        #toastContent {{
            background-color: {Colors.BG_CARD};
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: {Sizes.RADIUS_MEDIUM}px;
        }}
        QWidget#toastBorder {{
            border-radius: 2px;
        }}
        QWidget#toastBorder[toastType="info"] {{ background: {Colors.INFO}; }}
        QWidget#toastBorder[toastType="warning"] {{ background: {Colors.WARNING}; }}
        QWidget#toastBorder[toastType="error"] {{ background: {Colors.ERROR}; }}
        QWidget#toastBorder[toastType="success"] {{ background: {Colors.SUCCESS}; }}
        QLabel#toastIcon {{
            font-size: {Sizes.FONT_LARGE}px;
        }}
        QLabel#toastIcon[toastType="info"] {{ color: {Colors.INFO}; }}
        QLabel#toastIcon[toastType="warning"] {{ color: {Colors.WARNING}; }}
        QLabel#toastIcon[toastType="error"] {{ color: {Colors.ERROR}; }}
        QLabel#toastIcon[toastType="success"] {{ color: {Colors.SUCCESS}; }}
        QLabel#toastMessage {{
            font-size: {Sizes.FONT_NORMAL}px;
            color: {Colors.TEXT_PRIMARY};
        }}
    """


def navigation_bar_style() -> str:
    return f"""
        QWidget#navigationBar {{
            background: {Gradients.nav_shell()};
            border-right: 1px solid {Colors.RAIL_STROKE};
        }}
        QScrollArea#navigationButtonScrollArea,
        QScrollArea#navigationButtonScrollArea > QWidget,
        QWidget#navigationButtonScrollContent {{
            background: transparent;
            border: none;
        }}
        QFrame#navigationBrandCard {{
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 30px;
        }}
        QLabel#navigationBrandIcon {{
            margin-bottom: 2px;
            padding: 12px;
            border-radius: 20px;
            background-color: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.10);
        }}
        QLabel#navigationBrandTitle {{
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
        }}
        QLabel#navigationBrandSubtitle {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
            letter-spacing: 1px;
        }}
        QLabel#navigationUtilityLabel {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
            font-size: {Sizes.FONT_SMALL}px;
            font-weight: bold;
            padding: 10px 8px 4px 8px;
            letter-spacing: 1px;
        }}
    """


def main_window_chrome_style() -> str:
    return f"""
        QMainWindow#mainWindowShell,
        QWidget#mainWindowCentral {{
            background: qradialgradient(
                cx:0.10, cy:0.06, radius:1.28, fx:0.10, fy:0.08,
                stop:0 {Colors.SHELL_ATMOSPHERE_TOP},
                stop:0.38 {Colors.SHELL_ATMOSPHERE_MID},
                stop:1 {Colors.SHELL_ATMOSPHERE_BOTTOM}
            );
        }}
        QSplitter#mainWindowSplitter {{
            background-color: transparent;
        }}
        QToolBar#mainWindowToolbar {{
            background: rgba(249, 251, 254, 0.72);
            border: 1px solid {Colors.GLASS_BORDER};
            border-left: none;
            border-right: none;
            border-top: none;
            border-bottom: 1px solid {Colors.GLASS_BORDER_STRONG};
            spacing: 10px;
            padding: 14px 18px;
        }}
        QToolBar#mainWindowToolbar::separator {{
            width: 1px;
            margin: 6px 8px;
            background-color: {Colors.DIVIDER};
        }}
        QToolBar#mainWindowToolbar QToolButton,
        QToolBar#mainWindowToolbar QPushButton {{
            background-color: rgba(255, 255, 255, 0.62);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 18px;
            padding: 8px 14px;
            font-weight: bold;
        }}
        QToolBar#mainWindowToolbar QToolButton:hover,
        QToolBar#mainWindowToolbar QPushButton:hover {{
            background-color: {Colors.COMMAND_SURFACE_HOVER};
            border-color: {Colors.BORDER_DARK};
        }}
        QToolBar#mainWindowToolbar QToolButton:checked {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
        }}
        QToolBar#mainWindowToolbar QLabel {{
            color: {Colors.TEXT_SECONDARY};
            font-weight: bold;
        }}
        QLabel#saveStatusLabel {{
            padding: 5px 12px;
            border-radius: {Sizes.RADIUS_ROUND}px;
            border: 1px solid transparent;
            font-weight: bold;
            font-size: {Sizes.FONT_SMALL}px;
        }}
        QLabel#saveStatusLabel[status="saved"] {{
            background-color: {Colors.SUCCESS_BG};
            color: {Colors.SUCCESS};
            border-color: {Colors.SUCCESS_LIGHT};
        }}
        QLabel#saveStatusLabel[status="unsaved"] {{
            background-color: {Colors.WARNING_BG};
            color: {Colors.WARNING};
            border-color: {Colors.WARNING_LIGHT};
        }}
        QLabel#saveStatusLabel[status="saving"] {{
            background-color: {Colors.INFO_BG};
            color: {Colors.INFO};
            border-color: {Colors.INFO_LIGHT};
        }}
        QLabel#saveStatusLabel[status="readonly"] {{
            background-color: {Colors.BG_DISABLED};
            color: {Colors.TEXT_SECONDARY};
            border-color: {Colors.BORDER_LIGHT};
        }}
        QWidget#graphEditorCanvasHost {{
            background: rgba(248, 251, 254, 0.76);
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 38px;
        }}
    """


def graph_overlay_controls_style() -> str:
    return f"""
        QFrame#graphTopRightBand {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {Colors.DECK_DARK},
                stop:1 {Colors.DECK_DARK_ALT}
            );
            border: 1px solid {Colors.DECK_DARK_EDGE_STRONG};
            border-radius: 28px;
        }}
        QPushButton#graphEditorCompileInjectButton,
        QPushButton#graphEditorTodoButton,
        QPushButton#graphAutoLayoutButton,
        QPushButton#graphSearchButton {{
            min-height: 46px;
            padding: 10px 18px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
            border-width: 1px;
            text-align: left;
        }}
        QPushButton#graphEditorCompileInjectButton {{
            background: rgba(250, 252, 255, 0.98);
            color: {Colors.TEXT_BRAND};
            border-color: rgba(188, 202, 220, 0.55);
            min-width: 184px;
        }}
        QPushButton#graphEditorCompileInjectButton:hover {{
            background: rgba(255, 255, 255, 1.0);
            border-color: rgba(228, 236, 245, 0.72);
        }}
        QPushButton#graphEditorTodoButton {{
            background-color: rgba(24, 34, 47, 0.90);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border-color: {Colors.DECK_DARK_EDGE};
            min-width: 132px;
        }}
        QPushButton#graphEditorTodoButton:hover {{
            background-color: rgba(31, 44, 61, 0.96);
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QPushButton#graphAutoLayoutButton,
        QPushButton#graphSearchButton {{
            background-color: rgba(21, 31, 42, 0.88);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border-color: {Colors.DECK_DARK_EDGE};
        }}
        QPushButton#graphAutoLayoutButton:hover,
        QPushButton#graphSearchButton:hover {{
            background-color: rgba(30, 42, 58, 0.95);
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QPushButton#graphSearchButton {{
            min-width: 98px;
        }}
    """


def graph_loading_overlay_style() -> str:
    return f"""
        QWidget#graphLoadingOverlay {{
            background: transparent;
        }}
        QFrame#graphLoadingBackdrop {{
            background-color: rgba(9, 14, 21, 0.46);
        }}
        QFrame#graphLoadingCard {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 {Colors.DECK_DARK},
                stop:1 {Colors.DECK_DARK_ALT}
            );
            border: 1px solid {Colors.DECK_DARK_EDGE_STRONG};
            border-radius: 24px;
        }}
        QFrame#graphLoadingIconFrame {{
            background: rgba(255, 255, 255, 0.08);
            border: 1px solid {Colors.DECK_DARK_EDGE};
            border-radius: 18px;
            min-width: 54px;
            max-width: 54px;
            min-height: 54px;
            max-height: 54px;
        }}
        QLabel#graphLoadingEyebrow {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
            font-size: {Sizes.FONT_TINY}px;
            font-weight: bold;
            letter-spacing: 2px;
        }}
        QLabel#graphLoadingTitle {{
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            font-size: {Sizes.FONT_LARGE}px;
            font-weight: bold;
        }}
        QLabel#graphLoadingMeta {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
            background-color: rgba(255, 255, 255, 0.05);
            border: 1px solid {Colors.DECK_DARK_EDGE};
            border-radius: {Sizes.RADIUS_ROUND}px;
            padding: 4px 10px;
            font-size: {Sizes.FONT_TINY}px;
            font-weight: bold;
        }}
        QLabel#graphLoadingDetail {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
            font-size: {Sizes.FONT_SMALL}px;
        }}
        QProgressBar#graphLoadingProgress {{
            border: 1px solid {Colors.DECK_DARK_EDGE_STRONG};
            border-radius: 7px;
            background-color: rgba(255, 255, 255, 0.08);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            text-align: center;
            min-height: 18px;
        }}
        QProgressBar#graphLoadingProgress::chunk {{
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0 {Colors.PRIMARY_LIGHT},
                stop:1 {Colors.PRIMARY}
            );
            border-radius: 6px;
        }}
        QFrame#graphLoadingCard QPushButton {{
            background: rgba(255, 255, 255, 0.08);
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            border: 1px solid {Colors.DECK_DARK_EDGE};
            border-radius: 14px;
            min-height: 34px;
        }}
        QFrame#graphLoadingCard QPushButton:hover {{
            background: rgba(255, 255, 255, 0.14);
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
    """


def graph_perf_overlay_style() -> str:
    return f"""
        QFrame#graphPerfOverlay {{
            background-color: {Colors.DECK_DARK};
            border: 1px solid {Colors.DECK_DARK_EDGE};
            border-radius: 18px;
        }}
        QLabel#graphPerfTitle {{
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            font-size: {Sizes.FONT_NORMAL}px;
            font-weight: bold;
        }}
        QLabel#graphPerfText {{
            color: {Colors.TEXT_DARK_SURFACE_SECONDARY};
        }}
        QFrame#graphPerfOverlay QToolButton {{
            border: 1px solid {Colors.DECK_DARK_EDGE};
            padding: 4px 10px;
            border-radius: {Sizes.RADIUS_MEDIUM}px;
            color: {Colors.TEXT_DARK_SURFACE_PRIMARY};
            background-color: rgba(255, 255, 255, 0.06);
        }}
        QFrame#graphPerfOverlay QToolButton:hover {{
            background-color: rgba(255, 255, 255, 0.12);
            border-color: {Colors.DECK_DARK_EDGE_STRONG};
        }}
        QFrame#graphPerfOverlay QToolButton:pressed {{
            background-color: rgba(24, 32, 40, 0.98);
        }}
    """


def export_center_style() -> str:
    return f"""
        QDialog#ugcFileToolsExportCenterDialog,
        QDialog#ugcFileToolsImportExportCenterDialog {{
            background-color: {Colors.BG_MAIN};
        }}
        QLabel#exportCenterTitleLabel {{
            color: {Colors.TEXT_BRAND};
            font-size: {Sizes.FONT_HEADING}px;
            font-weight: bold;
        }}
        QPushButton#exportCenterCompileInjectButton {{
            min-width: 154px;
        }}
        QFrame#importExportCenterSurface {{
            background: {Colors.GLASS_SURFACE_STRONG};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_XLARGE}px;
        }}
        QLabel#importExportCenterTitle {{
            color: {Colors.TEXT_BRAND};
            font-size: {Sizes.FONT_LARGE}px;
            font-weight: bold;
        }}
        QTabWidget#exportCenterWizardTabs::pane {{
            border-radius: {Sizes.RADIUS_XLARGE}px;
        }}
    """


def panel_scaffold_style() -> str:
    return f"""
        QWidget#PanelScaffold,
        QWidget#PanelScaffoldBody {{
            background: transparent;
        }}
        QFrame#LibraryWorkbenchShell {{
            background: rgba(247, 250, 253, 0.74);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 36px;
        }}
        QFrame#PanelScaffoldHeader {{
            background: {Colors.GLASS_SURFACE_STRONG};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 32px;
        }}
        QFrame#PanelScaffoldIconFrame {{
            background: rgba(244, 247, 251, 0.96);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 24px;
            min-width: 64px;
            max-width: 64px;
            min-height: 64px;
            max-height: 64px;
        }}
        QFrame#PanelScaffoldTextColumn,
        QFrame#PanelScaffoldActionsFrame {{
            background: transparent;
        }}
        QLabel#PanelScaffoldEyebrow {{
            color: {Colors.TEXT_LIGHT_SURFACE_MUTED};
            font-size: {Sizes.FONT_TINY}px;
            font-weight: bold;
            letter-spacing: 1px;
        }}
        QLabel#PanelScaffoldTitle {{
            color: {Colors.TEXT_BRAND};
        }}
        QLabel#PanelScaffoldDescription {{
            color: {Colors.TEXT_LIGHT_SURFACE_SECONDARY};
            font-size: {Sizes.FONT_NORMAL}px;
        }}
        QFrame#PanelScaffoldSummaryFrame {{
            background: rgba(240, 244, 248, 0.92);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_ROUND}px;
        }}
        QLabel#PanelScaffoldSummary {{
            color: {Colors.TEXT_BRAND};
            background: transparent;
            border: none;
            padding: 6px 14px;
        }}
        QFrame#PanelScaffoldActionsFrame {{
            background: transparent;
            border: none;
        }}
        QFrame#PanelSearchDeck {{
            background: rgba(246, 249, 252, 0.94);
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 20px;
        }}
        QLabel#PanelSearchDeckLabel {{
            color: {Colors.TEXT_LIGHT_SURFACE_MUTED};
            letter-spacing: 1px;
        }}
        QLabel#PanelSearchDeckIcon {{
            color: {Colors.TEXT_LIGHT_SURFACE_MUTED};
            min-width: 16px;
            max-width: 16px;
        }}
        QFrame#PanelSearchDeck QLineEdit#librarySearchInput {{
            min-width: 300px;
            min-height: 38px;
            background: transparent;
            border: none;
            border-radius: 0px;
            padding: 0px;
            font-size: {Sizes.FONT_MEDIUM}px;
        }}
        QFrame#PanelSearchDeck QLineEdit#librarySearchInput:focus {{
            background: transparent;
            border: none;
        }}
        QFrame#PanelScaffoldDivider {{
            background-color: {Colors.DIVIDER};
            color: {Colors.DIVIDER};
        }}
        QFrame#PanelScaffoldActionSurface {{
            background: rgba(245, 248, 252, 0.88);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 26px;
        }}
        QWidget#libraryToolbarSurface {{
            background: transparent;
            border: none;
            border-radius: 24px;
        }}
        QWidget#libraryResultsContainer {{
            background: transparent;
        }}
        QWidget#libraryResultsContainer[surfaceRole="resultsDeck"] {{
            background: transparent;
        }}
        QLineEdit#librarySearchInput {{
            min-width: 280px;
            min-height: 40px;
            background: rgba(250, 252, 254, 0.96);
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 22px;
            padding: 8px 12px;
            font-size: {Sizes.FONT_MEDIUM}px;
        }}
        QFrame#SectionCard {{
            background: {Colors.GLASS_PANEL};
            border-radius: 30px;
            border: 1px solid {Colors.GLASS_BORDER};
        }}
        QFrame#SectionCardAccent {{
            background: rgba(84, 103, 132, 0.16);
            border-radius: 3px;
        }}
        QFrame#SectionCardHeader {{
            background-color: transparent;
            border-bottom: 1px solid {Colors.DIVIDER};
            border-top-left-radius: 20px;
            border-top-right-radius: 20px;
        }}
        QFrame#SectionCardContent {{
            background: transparent;
        }}
        QFrame#SectionCard[paneRole="navigation"] {{
            background: rgba(244, 247, 251, 0.86);
        }}
        QFrame#SectionCard[paneRole="workspace"] {{
            background: rgba(252, 254, 255, 0.94);
            border-color: {Colors.GLASS_BORDER_STRONG};
        }}
        QSplitter#LibraryDualPaneSplitter::handle {{
            background: transparent;
            width: 14px;
        }}
        QSplitter#LibraryDualPaneSplitter::handle:hover {{
            background: rgba(84, 103, 132, 0.12);
            border-radius: 7px;
        }}
        QLabel#SectionCardTitle {{
            color: {Colors.TEXT_BRAND};
        }}
        QLabel#SectionCardDescription {{
            color: {Colors.TEXT_SECONDARY};
            font-size: {Sizes.FONT_NORMAL}px;
        }}
        QLabel#packageLibraryHeaderLabel {{
            color: {Colors.TEXT_BRAND};
            padding: 4px 4px 10px 4px;
        }}
        QTreeWidget#packageLibraryDetailTree {{
            border-radius: {Sizes.RADIUS_LARGE}px;
        }}
    """


def ui_control_hub_style() -> str:
    return f"""
        QWidget#uiControlHub {{
            background: transparent;
        }}
        QWidget#uiPagesActionRow {{
            background: rgba(245, 248, 252, 0.92);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_XLARGE}px;
        }}
        QFrame#uiControlHubHero {{
            background: {Colors.GLASS_SURFACE_STRONG};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: {Sizes.RADIUS_XLARGE}px;
        }}
        QLabel#uiControlHubEyebrow,
        QLabel#uiControlHubCardEyebrow {{
            color: {Colors.TEXT_SECONDARY};
            font-size: {Sizes.FONT_SMALL}px;
            font-weight: bold;
            letter-spacing: 1px;
        }}
        QLabel#uiControlHubTitle {{
            color: {Colors.TEXT_BRAND};
            font-size: {Sizes.FONT_HEADING}px;
            font-weight: bold;
        }}
        QLabel#uiControlHubDescription,
        QLabel#uiControlHubCardDescription,
        QLabel#uiControlHubHintText {{
            color: {Colors.TEXT_SECONDARY};
            font-size: {Sizes.FONT_NORMAL}px;
        }}
        QLabel#uiControlHubContextBadge {{
            color: {Colors.TEXT_BRAND};
            background: {Colors.COMMAND_SURFACE};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_ROUND}px;
            padding: 6px 12px;
            font-weight: bold;
        }}
        QFrame#uiControlHubActionCard,
        QFrame#uiControlHubHintCard {{
            background: {Colors.GLASS_PANEL};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_XLARGE}px;
        }}
        QFrame#uiControlHubActionCard:hover {{
            border-color: {Colors.BORDER_DARK};
        }}
        QLabel#uiControlHubCardTitle,
        QLabel#uiControlHubHintTitle {{
            color: {Colors.TEXT_BRAND};
            font-size: {Sizes.FONT_LARGE}px;
            font-weight: bold;
        }}
        QLabel#uiControlHubCardMeta {{
            color: {Colors.TEXT_HINT};
            font-size: {Sizes.FONT_SMALL}px;
        }}
    """


def todo_detail_style() -> str:
    return f"""
        QWidget#detailControlSection {{
            background: {Colors.GLASS_PANEL};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_LARGE}px;
        }}
        QScrollArea#detailScrollArea {{
            background: transparent;
            border: none;
        }}
        QLabel#detailPanelTitle,
        QLabel#detailControlTitle,
        QLabel#detailContentTitle,
        QLabel#detailSectionTitle {{
            color: {Colors.TEXT_PRIMARY};
        }}
        QLabel#detailContentDesc,
        QLabel#detailGenerationLoadingLabel,
        QLabel[detailTone="secondary"],
        QLabel[detailTone="hint"] {{
            color: {Colors.TEXT_SECONDARY};
        }}
        QLabel[detailTone="hint"] {{
            color: {Colors.TEXT_HINT};
        }}
        QLabel[detailRole="bullet"] {{
            padding-left: {Sizes.PADDING_SMALL}px;
        }}
        QLabel#detailPreformattedBlock {{
            color: {Colors.TEXT_PRIMARY};
            background-color: {Colors.COMMAND_SURFACE};
            border: 1px solid {Colors.GLASS_BORDER};
            padding: {Sizes.PADDING_SMALL}px;
            border-radius: {Sizes.RADIUS_MEDIUM}px;
        }}
        QToolButton#detailCollapsibleHeader {{
            color: {Colors.TEXT_PRIMARY};
            background: transparent;
            border: none;
            padding: 4px 0px;
            font-weight: bold;
        }}
        QToolButton#detailCollapsibleHeader:hover {{
            color: {Colors.PRIMARY};
        }}
    """


def composite_pin_widgets_style() -> str:
    return f"""
        QWidget#pinCard {{
            background-color: {Colors.BG_CARD};
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: {Sizes.RADIUS_MEDIUM}px;
        }}
        QWidget#pinCard:hover {{
            border-color: {Colors.PRIMARY};
            background-color: {Colors.BG_CARD_HOVER};
        }}
        QLabel#pinTypeIcon {{
            font-size: 16px;
            color: {Colors.TEXT_SECONDARY};
        }}
        QLabel#pinNameLabel {{
            font-size: 13px;
            color: {Colors.TEXT_PRIMARY};
            font-weight: bold;
        }}
        QLabel#pinMappingLabel {{
            color: {Colors.TEXT_SECONDARY};
            font-size: 11px;
        }}
        QLabel#pinNumberBadge {{
            background: {Gradients.badge()};
            color: #1F2730;
            font-weight: bold;
            font-size: 11px;
            border: 2px solid {Colors.ACCENT};
        }}
        QLabel#pinNumberBadge[pinKind="flow"] {{
            border-radius: 3px;
        }}
        QLabel#pinNumberBadge[pinKind="data"] {{
            border-radius: 14px;
        }}
        QToolButton#pinCopyButton {{
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: 6px;
            background-color: {Colors.BG_HEADER};
            color: {Colors.TEXT_SECONDARY};
            padding: 0px;
        }}
        QToolButton#pinCopyButton:hover {{
            border-color: {Colors.PRIMARY};
            background-color: {Colors.BG_CARD_HOVER};
            color: {Colors.TEXT_PRIMARY};
        }}
        QLabel#pinTypeTag {{
            background-color: {Colors.BG_HEADER};
            color: {Colors.TEXT_SECONDARY};
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 10px;
            border: 1px solid {Colors.BORDER_LIGHT};
        }}
        QLabel#pinTypeTag[isUnset="true"] {{
            border: 1px solid {Colors.WARNING};
            color: {Colors.WARNING};
        }}
        QComboBox#pinTypeCombo {{
            background-color: {Colors.BG_HEADER};
            color: {Colors.TEXT_SECONDARY};
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 10px;
            border: 1px solid {Colors.BORDER_LIGHT};
        }}
        QComboBox#pinTypeCombo:focus {{
            border-color: {Colors.PRIMARY};
        }}
        QComboBox#pinTypeCombo QAbstractItemView {{
            background-color: {Colors.BG_CARD};
            color: {Colors.TEXT_PRIMARY};
            selection-background-color: {Colors.BG_CARD_HOVER};
        }}
        QLineEdit#pinNameEdit {{
            font-size: 13px;
            color: {Colors.TEXT_PRIMARY};
            font-weight: bold;
            border: 1px solid {Colors.PRIMARY};
            background-color: {Colors.BG_INPUT};
            padding: 2px 4px;
        }}
        QWidget#pinListPanel {{
            background-color: {Colors.BG_CARD};
        }}
        QLabel#pinListTitle {{
            font-size: 12px;
            font-weight: bold;
            padding: 5px;
            color: {Colors.TEXT_PRIMARY};
        }}
        QScrollArea#pinListScrollArea {{
            background-color: transparent;
            border: none;
        }}
        QLabel#pinListHeaderPrefix {{
            color: {Colors.TEXT_SECONDARY};
            font-size: 11px;
        }}
        QLabel#pinListHeaderName {{
            color: {Colors.TEXT_PRIMARY};
            font-size: 12px;
            font-weight: bold;
        }}
        QLabel#pinListGroupLabel {{
            font-size: 11px;
            font-weight: bold;
            color: {Colors.TEXT_SECONDARY};
            padding: 8px 4px 4px 4px;
        }}
    """


def execution_monitor_style() -> str:
    return f"""
        QWidget#executionMonitorPanel {{
            background: transparent;
        }}
        QFrame#monitorSummaryCard {{
            background: {Colors.GLASS_SURFACE_STRONG};
            border: 1px solid {Colors.GLASS_BORDER_STRONG};
            border-radius: 28px;
        }}
        QFrame#monitorSummaryIconFrame {{
            background: rgba(244, 247, 251, 0.96);
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 22px;
            min-width: 58px;
            max-width: 58px;
            min-height: 58px;
            max-height: 58px;
        }}
        QLabel#monitorEyebrow {{
            color: {Colors.TEXT_SECONDARY};
            font-size: {Sizes.FONT_TINY}px;
            font-weight: bold;
            letter-spacing: 2px;
        }}
        QLabel#monitorTitle {{
            color: {Colors.TEXT_BRAND};
            font-size: {Sizes.FONT_TITLE}px;
            font-weight: bold;
        }}
        QLabel#monitorSummaryHint {{
            color: {Colors.TEXT_SECONDARY};
            font-size: {Sizes.FONT_NORMAL}px;
        }}
        QLabel#monitorStatusChip,
        QLabel#monitorProgressChip {{
            padding: 5px 12px;
            border-radius: {Sizes.RADIUS_ROUND}px;
            font-size: {Sizes.FONT_SMALL}px;
            font-weight: bold;
        }}
        QLabel#monitorStatusChip {{
            background-color: {Colors.COMMAND_SURFACE};
            color: {Colors.TEXT_BRAND};
            border: 1px solid {Colors.GLASS_BORDER};
        }}
        QLabel#monitorProgressChip {{
            background: rgba(253, 249, 241, 0.96);
            color: {Colors.TEXT_BRAND};
            border: 1px solid rgba(209, 177, 112, 0.78);
        }}
        QPushButton#monitorCompactButton {{
            min-width: 72px;
        }}
        QWidget#executionMonitorPanel QPushButton {{
            padding: 6px 12px;
            font-size: 11px;
            min-height: 32px;
        }}
        QWidget#executionMonitorPanel QCheckBox {{
            font-size: 11px;
            padding: 0px 4px;
            margin-left: 4px;
        }}
        QWidget#executionMonitorPanel QToolButton {{
            border: 1px solid {Colors.GLASS_BORDER};
            background-color: {Colors.COMMAND_SURFACE};
            color: {Colors.TEXT_PRIMARY};
            border-radius: 8px;
            padding: 4px 10px;
            font-size: 11px;
            font-weight: bold;
        }}
        QWidget#executionMonitorPanel QToolButton:hover {{
            background-color: {Colors.COMMAND_SURFACE_HOVER};
            border-color: {Colors.BORDER_DARK};
        }}
        ExecutionMonitorPanel QLabel[muted="true"],
        QLabel#monitorStepContext,
        QLabel#monitorEventFilterLabel {{
            color: {Colors.TEXT_SECONDARY};
        }}
        QLabel#monitorScreenshot {{
            border: 1px solid {Colors.GLASS_BORDER};
            background-color: #101823;
            border-radius: {Sizes.RADIUS_XLARGE}px;
            color: #98A8B6;
        }}
        QScrollArea#monitorScrollArea {{
            background: transparent;
            border: none;
        }}
        QTabWidget#monitorInfoTabs::pane {{
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_XLARGE}px;
            background: {Colors.GLASS_PANEL};
        }}
        QTabWidget#monitorInfoTabs QTabBar::tab {{
            padding: 10px 16px;
            margin-right: 6px;
            border-top-left-radius: {Sizes.RADIUS_LARGE}px;
            border-top-right-radius: {Sizes.RADIUS_LARGE}px;
            border: 1px solid {Colors.GLASS_BORDER};
            border-bottom: none;
            background-color: {Colors.COMMAND_SURFACE};
            color: {Colors.TEXT_SECONDARY};
            font-weight: bold;
        }}
        QTabWidget#monitorInfoTabs QTabBar::tab:selected {{
            background: {Colors.COMMAND_SURFACE_HOVER};
            color: {Colors.TEXT_BRAND};
            border-color: {Colors.BORDER_DARK};
        }}
        QTabWidget#monitorInfoTabs QTabBar::tab:hover {{
            color: {Colors.TEXT_PRIMARY};
        }}
        QWidget#monitorScrollContent {{
            background: transparent;
        }}
        QGroupBox#monitorControlsGroup,
        QGroupBox#monitorTestsGroup,
        QGroupBox#monitorDragTestsGroup {{
            background: {Colors.GLASS_PANEL};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: 22px;
            margin-top: 12px;
            padding-top: 12px;
        }}
        QGroupBox#monitorControlsGroup::title,
        QGroupBox#monitorTestsGroup::title,
        QGroupBox#monitorDragTestsGroup::title {{
            subcontrol-origin: margin;
            left: 14px;
            padding: 0px 8px;
            color: {Colors.TEXT_BRAND};
            font-weight: bold;
            background: {Colors.BG_MAIN};
        }}
        QWidget#monitorLogFilters,
        QWidget#monitorEventFilters {{
            background: {Colors.COMMAND_SURFACE};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_LARGE}px;
            padding: {Sizes.PADDING_SMALL}px;
        }}
        QTableView#monitorEventsTable,
        QTextBrowser#monitorLogText {{
            background-color: {Colors.BG_CARD};
            border: 1px solid {Colors.GLASS_BORDER};
            border-radius: {Sizes.RADIUS_LARGE}px;
        }}
        QTextBrowser#monitorLogText {{
            padding: 6px;
        }}
    """
