"""Zone Utility palette — dark terminal, brass accents."""

from __future__ import annotations

COLORS = {
    "bg": "#0c0b09",
    "bg_raised": "#141210",
    "bg_panel": "#1b1814",
    "bg_input": "#10100d",
    "line": "#3c3224",
    "line_hot": "#c9a227",
    "amber": "#e0b04a",
    "amber_dim": "#9a7a32",
    "text": "#e6d7b8",
    "text_dim": "#8c7d66",
    "danger": "#c4452d",
    "ok": "#8aa356",
    "warn": "#d28a3a",
    "diff_del": "#4a221c",
    "diff_add": "#24351c",
    "diff_chg": "#3a3214",
}

QSS = f"""
QWidget {{
    background-color: {COLORS["bg"]};
    color: {COLORS["text"]};
    font-family: "Segoe UI", "Tahoma", sans-serif;
    font-size: 13px;
    selection-background-color: {COLORS["amber_dim"]};
    selection-color: {COLORS["bg"]};
}}
QMainWindow, QDialog {{
    background-color: {COLORS["bg"]};
}}
QLabel#brand {{
    color: {COLORS["amber"]};
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 4px;
}}
QLabel#tagline {{
    color: {COLORS["text_dim"]};
    font-size: 11px;
    letter-spacing: 2px;
}}
QLabel#kicker {{
    color: {COLORS["amber_dim"]};
    font-size: 10px;
    letter-spacing: 3px;
}}
QFrame#header, QFrame#sidebar, QFrame#stage, QFrame#logdock {{
    background-color: {COLORS["bg_raised"]};
    border: 1px solid {COLORS["line"]};
}}
QFrame#header {{
    border-left: 3px solid {COLORS["line_hot"]};
}}
QPushButton {{
    background-color: {COLORS["bg_panel"]};
    color: {COLORS["amber"]};
    border: 1px solid {COLORS["line"]};
    padding: 8px 14px;
    font-weight: 600;
    letter-spacing: 1px;
}}
QPushButton:hover {{
    border-color: {COLORS["line_hot"]};
    background-color: #241e16;
}}
QPushButton:pressed {{
    background-color: #2e2418;
}}
QPushButton:disabled {{
    color: {COLORS["text_dim"]};
    border-color: {COLORS["line"]};
}}
QPushButton#primary {{
    background-color: #5a3e10;
    border: 1px solid {COLORS["line_hot"]};
    color: {COLORS["text"]};
}}
QPushButton#primary:hover {{
    background-color: #6d4c14;
}}
QPushButton#danger {{
    color: {COLORS["danger"]};
    border-color: #6a3024;
}}
QPushButton#nav {{
    text-align: left;
    padding: 12px 16px;
    border: 1px solid transparent;
    background: transparent;
    color: {COLORS["text_dim"]};
    letter-spacing: 2px;
    font-size: 12px;
}}
QPushButton#nav:hover {{
    color: {COLORS["text"]};
    background-color: {COLORS["bg_panel"]};
}}
QPushButton#nav:checked {{
    color: {COLORS["amber"]};
    border-left: 3px solid {COLORS["line_hot"]};
    background-color: {COLORS["bg_panel"]};
}}
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QListWidget, QTreeWidget, QSpinBox {{
    background-color: {COLORS["bg_input"]};
    color: {COLORS["text"]};
    border: 1px solid {COLORS["line"]};
    padding: 6px;
}}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{
    border: 1px solid {COLORS["line_hot"]};
}}
QComboBox::drop-down {{
    border: 0;
    width: 24px;
}}
QListWidget::item {{
    padding: 6px;
}}
QListWidget::item:selected, QTreeWidget::item:selected {{
    background-color: #2a2318;
    color: {COLORS["amber"]};
}}
QHeaderView::section {{
    background-color: {COLORS["bg_panel"]};
    color: {COLORS["amber_dim"]};
    border: 0;
    padding: 6px;
}}
QProgressBar {{
    background-color: {COLORS["bg_input"]};
    border: 1px solid {COLORS["line"]};
    text-align: center;
    color: {COLORS["text"]};
    height: 12px;
}}
QProgressBar::chunk {{
    background-color: {COLORS["amber"]};
}}
QScrollBar:vertical, QScrollBar:horizontal {{
    background: {COLORS["bg"]};
    border: 0;
    width: 10px;
    height: 10px;
}}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: {COLORS["amber_dim"]};
    min-height: 24px;
}}
QSplitter::handle {{
    background-color: {COLORS["line"]};
}}
QStatusBar {{
    background: {COLORS["bg"]};
    color: {COLORS["text_dim"]};
}}
QToolTip {{
    background-color: {COLORS["bg_panel"]};
    color: {COLORS["text"]};
    border: 1px solid {COLORS["line_hot"]};
}}
QCheckBox, QRadioButton {{
    color: {COLORS["text"]};
    spacing: 8px;
}}
QFrame#chrome {{
    background-color: {COLORS["bg"]};
    border: 1px solid {COLORS["line_hot"]};
}}
QFrame#titlebar {{
    background-color: {COLORS["bg_raised"]};
    border: 0;
    border-bottom: 1px solid {COLORS["line"]};
}}
QLabel#titleBrand {{
    color: {COLORS["amber"]};
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 3px;
}}
QPushButton#winbtn, QPushButton#winclose {{
    min-width: 40px;
    max-width: 40px;
    min-height: 32px;
    padding: 0;
    border: 0;
    background: transparent;
    color: {COLORS["text_dim"]};
    font-size: 14px;
    letter-spacing: 0;
}}
QPushButton#winbtn:hover {{
    background-color: {COLORS["bg_panel"]};
    color: {COLORS["text"]};
}}
QPushButton#winclose:hover {{
    background-color: #6a281c;
    color: #f3ddd4;
}}
QSizeGrip {{
    width: 16px;
    height: 16px;
}}
"""
