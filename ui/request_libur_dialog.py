"""Dialog untuk request hari libur / tidak tersedia guru dan mencari saran pemindahan."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGridLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from core.models import Jadwal


class RequestLiburDialog(QDialog):
    """Memilih guru dan hari-hari yang diminta kosong."""

    def __init__(self, jadwal: Jadwal, guru_awal: int | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Request Hari Libur Guru")
        self.resize(460, 260)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.cb_guru = QComboBox()
        for no in sorted(jadwal.guru.keys()):
            g = jadwal.guru[no]
            self.cb_guru.addItem(f"{g.nomor}. {g.nama} ({g.mapel_teks})", g.nomor)
        if guru_awal is not None:
            idx = self.cb_guru.findData(guru_awal)
            if idx >= 0:
                self.cb_guru.setCurrentIndex(idx)
        form.addRow("Pilih Guru:", self.cb_guru)

        urutan_hari = list(dict.fromkeys(s.hari for s in jadwal.slots if s.bisa_diisi))
        hari_widget = QWidget()
        hari_layout = QGridLayout(hari_widget)
        hari_layout.setContentsMargins(0, 4, 0, 4)
        hari_layout.setHorizontalSpacing(14)
        hari_layout.setVerticalSpacing(8)
        self._chk_hari: dict[str, QCheckBox] = {}
        for idx, h in enumerate(urutan_hari):
            chk = QCheckBox(h.title())
            self._chk_hari[h] = chk
            hari_layout.addWidget(chk, idx // 3, idx % 3)
        form.addRow("Hari Kosong:", hari_widget)
        layout.addLayout(form)

        info = QLabel(
            "Aplikasi akan mencarikan saran pemindahan jam mengajar guru tersebut ke hari lain "
            "agar bebas bentrok, lalu menampilkan pratinjau sebelum diterapkan."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        buttons = QDialogButtonBox()
        btn_cari = buttons.addButton("Cari Saran & Susun", QDialogButtonBox.ButtonRole.AcceptRole)
        btn_batal = buttons.addButton("Batal", QDialogButtonBox.ButtonRole.RejectRole)
        btn_cari.clicked.connect(self.accept)
        btn_batal.clicked.connect(self.reject)
        layout.addWidget(buttons)

    def guru_terpilih(self) -> int:
        return int(self.cb_guru.currentData())

    def hari_terpilih(self) -> list[str]:
        return [h for h, chk in self._chk_hari.items() if chk.isChecked()]
