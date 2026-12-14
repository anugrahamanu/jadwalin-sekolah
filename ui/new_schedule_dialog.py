"""Dialog untuk membuat jadwal baru dari nol dan mengedit isi sel secara manual."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
)

from core.models import Jadwal, parse_kode_pelajaran


class NewScheduleDialog(QDialog):
    """Dialog konfigurasi jumlah kelas per tingkat untuk membuat jadwal baru dari nol."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Buat Jadwal Baru (Dari Nol)")
        self.resize(360, 200)
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.sp_kls7 = QSpinBox()
        self.sp_kls7.setRange(0, 12)
        self.sp_kls7.setValue(6)
        form.addRow("Jumlah Kelas VII:", self.sp_kls7)

        self.sp_kls8 = QSpinBox()
        self.sp_kls8.setRange(0, 12)
        self.sp_kls8.setValue(6)
        form.addRow("Jumlah Kelas VIII:", self.sp_kls8)

        self.sp_kls9 = QSpinBox()
        self.sp_kls9.setRange(0, 12)
        self.sp_kls9.setValue(6)
        form.addRow("Jumlah Kelas IX:", self.sp_kls9)
        layout.addLayout(form)

        info = QLabel("Setelah dibuat, tambahkan guru di panel kanan lalu klik 2x pada sel jadwal untuk mengisinya.")
        info.setWordWrap(True)
        layout.addWidget(info)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class EditSelDialog(QDialog):
    """Dialog memilih mapel dan guru untuk mengisi/mengubah satu sel jadwal secara manual."""

    def __init__(self, jadwal: Jadwal, kelas_kode: str, baris: int, parent=None) -> None:
        super().__init__(parent)
        slot = jadwal.slot_by_baris().get(baris)
        slot_str = f"{slot.hari} Jam {slot.jam_ke}" if slot else f"Baris {baris}"
        self.setWindowTitle(f"Isi Sel — {kelas_kode} ({slot_str})")
        self.resize(400, 170)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.cb_mapel = QComboBox()
        for huruf in sorted(jadwal.mapel.keys()):
            m = jadwal.mapel[huruf]
            self.cb_mapel.addItem(f"{m.huruf}. {m.nama}", m.huruf)
        form.addRow("Mata Pelajaran:", self.cb_mapel)

        self.cb_guru = QComboBox()
        self.cb_guru.addItem("(Kosongkan sel)", None)
        for no in sorted(jadwal.guru.keys()):
            g = jadwal.guru[no]
            self.cb_guru.addItem(f"{g.nomor}. {g.nama} ({g.mapel_teks})", g.nomor)
        form.addRow("Guru:", self.cb_guru)

        # Pilih nilai saat ini jika ada
        kode_lama = jadwal.sel.get((kelas_kode, baris))
        parsed = parse_kode_pelajaran(kode_lama)
        if parsed:
            idx_m = self.cb_mapel.findData(parsed[0])
            if idx_m >= 0:
                self.cb_mapel.setCurrentIndex(idx_m)
            idx_g = self.cb_guru.findData(parsed[1])
            if idx_g >= 0:
                self.cb_guru.setCurrentIndex(idx_g)

        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def kode_terpilih(self) -> str | None:
        g_no = self.cb_guru.currentData()
        if g_no is None:
            return None
        huruf = self.cb_mapel.currentData()
        return f"{huruf}.{g_no}"
