"""Dialog pratinjau perubahan sebelum diterapkan ke jadwal utama."""
from __future__ import annotations

from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.models import Jadwal


class PreviewDialog(QDialog):
    """Menampilkan daftar sel yang berubah dengan ringkasan 'N sel berubah di M kelas'."""

    def __init__(
        self,
        jadwal_lama: Jadwal,
        sel_berubah: list[tuple[str, int, str | None, str | None]],
        catatan: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pratinjau Perubahan Jadwal")
        self.resize(640, 420)

        layout = QVBoxLayout(self)
        kelas_terdampak = {kls for (kls, _, _, _) in sel_berubah}
        ringkas = f"<b>{len(sel_berubah)} sel berubah di {len(kelas_terdampak)} kelas</b>"
        if catatan:
            ringkas += f"<br>{catatan}"
        layout.addWidget(QLabel(ringkas))

        table = QTableWidget(len(sel_berubah), 5)
        table.setHorizontalHeaderLabels(["Kelas", "Hari", "Jam", "Sebelum", "Sesudah"])
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.setWordWrap(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        slot_map = jadwal_lama.slot_by_baris()
        highlight = QBrush(QColor("#FFF9C4"))
        highlight_fg = QBrush(QColor("#1A1A1A"))

        for row_idx, (kls, baris, lama, baru) in enumerate(sorted(sel_berubah)):
            s = slot_map.get(baris)
            hari = s.hari if s else "-"
            jam = str(s.jam_ke) if (s and s.jam_ke is not None) else str(baris)
            vals = [kls, hari, jam, lama or "(kosong)", baru or "(kosong)"]
            for col_idx, text in enumerate(vals):
                item = QTableWidgetItem(text)
                if col_idx in (3, 4):
                    item.setBackground(highlight)
                    item.setForeground(highlight_fg)
                table.setItem(row_idx, col_idx, item)

        layout.addWidget(table)

        buttons = QDialogButtonBox()
        btn_terapkan = buttons.addButton("Terapkan", QDialogButtonBox.ButtonRole.AcceptRole)
        btn_batal = buttons.addButton("Batal", QDialogButtonBox.ButtonRole.RejectRole)
        btn_terapkan.clicked.connect(self.accept)
        btn_batal.clicked.connect(self.reject)
        layout.addWidget(buttons)
