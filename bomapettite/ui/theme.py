"""Tema oscuro con acento Arch Azul (identidad de escritorio).

El color de acento de la CARTA MÓVIL es distinto: viene de `Settings.color_primario`
y se aplica vía CSS en el servidor. Este tema solo controla la app de escritorio.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

ACCENT = "#1793d1"
ACCENT_HOVER = "#37a9e4"
ACCENT_PRESSED = "#117bb0"
SUCCESS = "#7fae87"
WARNING = "#d4a574"
DANGER = "#c25a5a"

_QSS_TEMPLATE = """
QWidget {{ background-color: #0c1118; color: #d9e2ec; font-size: {fs}px; }}
QLabel, QCheckBox, QRadioButton {{ background: transparent; }}
QDialog {{ background-color: #0c1118; }}
QToolTip {{ background-color: #14141a; color: #d9e2ec; border: 1px solid #353542; padding: 4px; }}

QFrame#header {{ background-color: #0a0f15; border-bottom: 1px solid #1b2636; }}
QMenuBar {{ background-color: #0a0f15; color: #b4c2d3; }}
QMenuBar::item {{ padding: 6px 12px; background: transparent; border-radius: 4px; }}
QMenuBar::item:selected {{ background-color: #1d2c40; color: #d9e2ec; }}
QPushButton#link {{ background: transparent; border: none; color: {accent_h}; padding: 4px 10px; }}
QPushButton#link:hover {{ color: #6cc3ee; }}
QLabel#brand {{ font-size: {fs_brand}px; font-weight: 700; color: {accent}; }}
QLabel#serverOn {{ color: {success}; font-weight: 600; }}
QLabel#serverOff {{ color: #7b8a9d; font-weight: 600; }}
QLabel#serverError {{ color: {danger}; font-weight: 600; }}

QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; color: #7b8a9d; padding: 10px 22px;
                border: none; border-bottom: 2px solid transparent; font-weight: 600; }}
QTabBar::tab:selected {{ color: #d9e2ec; border-bottom: 2px solid {accent}; }}
QTabBar::tab:hover:!selected {{ color: #b4c2d3; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit, QTextEdit, QDateEdit {{
    background-color: #121a24; border: 1px solid #223044; border-radius: 6px;
    padding: 7px 10px; selection-background-color: {accent}; selection-color: #06121b; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus,
QPlainTextEdit:focus, QTextEdit:focus, QDateEdit:focus {{ border-color: {accent}; }}
QComboBox QAbstractItemView {{ background-color: #121a24; border: 1px solid #223044;
    selection-background-color: #1d2c40; outline: none; }}

QPushButton {{ background-color: #1a2432; border: 1px solid #2a3a50; border-radius: 6px;
               padding: 7px 14px; font-weight: 600; }}
QPushButton:hover {{ background-color: #223146; border-color: #36506f; }}
QPushButton:pressed {{ background-color: #141c28; }}
QPushButton:disabled {{ color: #4a586b; background-color: #121a24; border-color: #1b2636; }}
QPushButton#primary {{ background-color: {accent}; border-color: {accent}; color: #06121b; }}
QPushButton#primary:hover {{ background-color: {accent_h}; border-color: {accent_h}; }}
QPushButton#primary:pressed {{ background-color: {accent_p}; border-color: {accent_p}; }}
QPushButton#danger:hover {{ background-color: #351f25; border-color: {danger}; color: {danger}; }}
QPushButton#big-action {{ padding: 14px 18px; font-size: {fs_lg}px; font-weight: 700;
                          border-radius: 8px; }}

QFrame#card {{ background-color: #14141a; border: 1px solid #26262f; border-radius: 12px; }}
QLabel#title {{ font-size: {fs_lg}px; font-weight: 700; }}
QLabel#section-title {{ font-size: {fs_xl}px; font-weight: 700; color: #ece7df;
                        letter-spacing: .02em; }}
QLabel#muted {{ color: #7b8a9d; }}
QLabel#warning {{ color: {warning}; }}
QLabel#estado[estado="pendiente"] {{ color: {warning}; font-weight: 700; }}
QLabel#estado[estado="preparando"] {{ color: {accent_h}; font-weight: 700; }}
QLabel#estado[estado="listo"] {{ color: {success}; font-weight: 700; }}
QLabel#estado[estado="entregado"] {{ color: #7b8a9d; }}
QLabel#estado[estado="cancelado"] {{ color: {danger}; font-weight: 700; }}

QGroupBox {{ border: 1px solid #223044; border-radius: 8px; margin-top: 14px;
             padding: 16px 12px 10px 12px; font-weight: 600; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 6px;
                    color: {accent}; font-weight: 700; }}

QProgressBar {{ background-color: #1f2b3b; border: none; border-radius: 4px;
               min-height: 8px; max-height: 8px; }}
QProgressBar::chunk {{ background-color: {accent}; border-radius: 4px; }}

QTableWidget {{ background-color: #121a24; border: 1px solid #223044; border-radius: 8px;
                gridline-color: #1b2636; outline: none; }}
QTableWidget::item {{ padding: 8px 10px; }}
QTableWidget::item:selected {{ background-color: #1d2c40; color: #d9e2ec; }}
QHeaderView::section {{ background-color: #0a0f15; color: #7b8a9d; border: none;
                        border-bottom: 1px solid #223044; padding: 10px; font-weight: 700; }}

QListWidget {{ background-color: #121a24; border: 1px solid #223044; border-radius: 8px;
               padding: 4px; outline: none; }}
QListWidget::item {{ padding: 6px 8px; border-radius: 6px; }}
QListWidget::item:selected {{ background-color: #1d2c40; color: #d9e2ec; }}
QListWidget::item:hover:!selected {{ background-color: #172232; }}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #2a3a50; border-radius: 5px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: #36506f; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: #2a3a50; border-radius: 5px; min-width: 28px; }}
QScrollBar::handle:horizontal:hover {{ background: #36506f; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

QMenu {{ background-color: #121a24; border: 1px solid #223044; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background-color: #1d2c40; }}
QMenu::separator {{ height: 1px; background: #223044; margin: 4px 8px; }}

QStatusBar {{ background-color: #0a0f15; color: #7b8a9d; }}
QStatusBar::item {{ border: none; }}
"""


def _palette() -> QPalette:
    role, group = QPalette.ColorRole, QPalette.ColorGroup
    palette = QPalette()
    for r, color in (
        (role.Window, QColor("#0c1118")),
        (role.WindowText, QColor("#d9e2ec")),
        (role.Base, QColor("#121a24")),
        (role.AlternateBase, QColor("#0c1118")),
        (role.ToolTipBase, QColor("#14141a")),
        (role.ToolTipText, QColor("#d9e2ec")),
        (role.Text, QColor("#d9e2ec")),
        (role.Button, QColor("#1a2432")),
        (role.ButtonText, QColor("#d9e2ec")),
        (role.BrightText, QColor(DANGER)),
        (role.Highlight, QColor(ACCENT)),
        (role.HighlightedText, QColor("#06121b")),
        (role.PlaceholderText, QColor("#5d6c80")),
        (role.Link, QColor(ACCENT_HOVER)),
    ):
        palette.setColor(r, color)
    for r in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(group.Disabled, r, QColor("#4a586b"))
    return palette


def _build_qss(font_size: int) -> str:
    fs = max(10, min(20, int(font_size)))
    return _QSS_TEMPLATE.format(
        fs=fs,
        fs_sm=max(9, fs - 2),
        fs_lg=fs + 2,
        fs_xl=fs + 6,
        fs_brand=fs + 5,
        accent=ACCENT,
        accent_h=ACCENT_HOVER,
        accent_p=ACCENT_PRESSED,
        success=SUCCESS,
        warning=WARNING,
        danger=DANGER,
    )


def apply_theme(app: QApplication, font_size: int = 13) -> None:
    app.setStyle("Fusion")
    app.setPalette(_palette())
    app.setStyleSheet(_build_qss(font_size))


def apply_font_size(app: QApplication, font_size: int) -> None:
    app.setStyleSheet(_build_qss(font_size))
