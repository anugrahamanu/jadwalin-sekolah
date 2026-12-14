"""Palet warna dan stylesheet untuk Mode Terang & Mode Gelap."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PaletGrid:
    teks_utama: str
    teks_redup: str
    latar_meta: str
    latar_non_pelajaran: str
    latar_bentrok: str
    teks_bentrok: str
    latar_kosong: str
    teks_kosong: str
    warna_mapel: dict[str, str]


PALET_TERANG = PaletGrid(
    teks_utama="#1A1A1A",
    teks_redup="#424242",
    latar_meta="#F5F7FA",
    latar_non_pelajaran="#ECEFF1",
    latar_bentrok="#FFCDD2",
    teks_bentrok="#B71C1C",
    latar_kosong="#FFF59D",
    teks_kosong="#5D4037",
    warna_mapel={
        "A": "#E8F5E9",
        "B": "#FFF3E0",
        "C": "#E3F2FD",
        "D": "#F3E5F5",
        "E": "#FFEBEE",
        "F": "#E0F7FA",
        "G": "#FFFDE7",
        "H": "#F1F8E9",
        "I": "#FCE4EC",
        "J": "#EDE7F6",
        "K": "#EFEBE9",
    },
)

PALET_GELAP = PaletGrid(
    teks_utama="#F5F5F5",
    teks_redup="#CFD8DC",
    latar_meta="#263238",
    latar_non_pelajaran="#37474F",
    latar_bentrok="#8E2424",
    teks_bentrok="#FFFFFF",
    latar_kosong="#795500",
    teks_kosong="#FFF9C4",
    warna_mapel={
        "A": "#1B4332",
        "B": "#5C3A16",
        "C": "#1A3A5C",
        "D": "#4A235A",
        "E": "#5B1F24",
        "F": "#124559",
        "G": "#544A14",
        "H": "#2D4722",
        "I": "#5A213C",
        "J": "#322659",
        "K": "#3E2F28",
    },
)

QSS_TERANG = """
QMainWindow, QDialog, QWidget {
    background-color: #FFFFFF;
    color: #1A1A1A;
}
QToolBar {
    background-color: #F0F2F5;
    border-bottom: 1px solid #D0D7DE;
    spacing: 4px;
    padding: 4px;
}
QToolButton, QPushButton {
    background-color: #FFFFFF;
    color: #1A1A1A;
    border: 1px solid #C8CFD6;
    border-radius: 4px;
    padding: 4px 8px;
}
QToolButton:hover, QPushButton:hover {
    background-color: #E8EEF5;
}
QTabWidget::pane {
    border: 1px solid #D0D7DE;
}
QTabBar::tab {
    background-color: #F0F2F5;
    color: #1A1A1A;
    padding: 6px 12px;
    border: 1px solid #D0D7DE;
    border-bottom: none;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    font-weight: bold;
}
QHeaderView::section {
    background-color: #E3E8EE;
    color: #1A1A1A;
    padding: 4px;
    border: 1px solid #C8CFD6;
    font-weight: bold;
}
QTableWidget, QListWidget, QLineEdit, QComboBox, QSpinBox {
    background-color: #FFFFFF;
    color: #1A1A1A;
    gridline-color: #D0D7DE;
}
QStatusBar {
    background-color: #F0F2F5;
    color: #1A1A1A;
}
QCheckBox {
    spacing: 6px;
    color: #1A1A1A;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #5A6570;
    border-radius: 3px;
    background-color: #FFFFFF;
}
QCheckBox::indicator:checked {
    background-color: #1976D2;
    border: 2px solid #1976D2;
}
"""

QSS_GELAP = """
QMainWindow, QDialog, QWidget {
    background-color: #1E1E1E;
    color: #F0F0F0;
}
QToolBar {
    background-color: #252526;
    border-bottom: 1px solid #3C3C3C;
    spacing: 4px;
    padding: 4px;
}
QToolButton, QPushButton {
    background-color: #2D2D30;
    color: #F0F0F0;
    border: 1px solid #4A4A4F;
    border-radius: 4px;
    padding: 4px 8px;
}
QToolButton:hover, QPushButton:hover {
    background-color: #3E3E42;
}
QTabWidget::pane {
    border: 1px solid #3C3C3C;
}
QTabBar::tab {
    background-color: #2D2D30;
    color: #D4D4D4;
    padding: 6px 12px;
    border: 1px solid #3C3C3C;
    border-bottom: none;
}
QTabBar::tab:selected {
    background-color: #1E1E1E;
    color: #FFFFFF;
    font-weight: bold;
}
QHeaderView::section {
    background-color: #2D2D30;
    color: #F0F0F0;
    padding: 4px;
    border: 1px solid #3C3C3C;
    font-weight: bold;
}
QTableWidget, QListWidget, QLineEdit, QComboBox, QSpinBox {
    background-color: #252526;
    color: #F0F0F0;
    gridline-color: #3C3C3C;
}
QStatusBar {
    background-color: #252526;
    color: #F0F0F0;
}
QCheckBox {
    spacing: 6px;
    color: #F0F0F0;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #B0BEC5;
    border-radius: 3px;
    background-color: #2D2D30;
}
QCheckBox::indicator:checked {
    background-color: #42A5F5;
    border: 2px solid #90CAF9;
}
"""


def palet_aktif(mode_gelap: bool) -> PaletGrid:
    return PALET_GELAP if mode_gelap else PALET_TERANG


def stylesheet_aktif(mode_gelap: bool) -> str:
    return QSS_GELAP if mode_gelap else QSS_TERANG
