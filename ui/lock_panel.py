"""Panel kanan untuk memilih mode kunci dan mengelola daftar kunci."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.models import Jadwal, JenisKunci, Kunci
from core.solver import ModeKunci


class LockPanel(QWidget):
    """Pengatur mode kunci (Kunci semua / Kunci sebagian / Bebas) dan daftar kunci aktif."""

    kunci_berubah = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._jadwal: Jadwal | None = None

        layout = QVBoxLayout(self)

        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Mode Kunci:"))
        self.cb_mode = QComboBox()
        self.cb_mode.addItem("Kunci sebagian", ModeKunci.KUNCI_SEBAGIAN)
        self.cb_mode.addItem("Kunci semua (cek saja)", ModeKunci.KUNCI_SEMUA)
        self.cb_mode.addItem("Bebas (susun total)", ModeKunci.BEBAS)
        mode_row.addWidget(self.cb_mode)
        layout.addLayout(mode_row)

        jenis_row = QHBoxLayout()
        jenis_row.addWidget(QLabel("Jenis:"))
        self.cb_jenis = QComboBox()
        self.cb_jenis.addItem("Guru (mis. 1-16 atau 7)", JenisKunci.GURU)
        self.cb_jenis.addItem("Kelas (mis. IX.B)", JenisKunci.KELAS)
        self.cb_jenis.addItem("Hari (mis. SENIN)", JenisKunci.HARI)
        jenis_row.addWidget(self.cb_jenis, 1)
        layout.addLayout(jenis_row)

        add_row = QHBoxLayout()
        self.ed_target = QLineEdit()
        self.ed_target.setPlaceholderText("Ketik target kunci lalu Enter...")
        self.ed_target.returnPressed.connect(self._tambah_kunci)
        self.btn_tambah = QPushButton("🔒 Tambah")
        add_row.addWidget(self.ed_target, 1)
        add_row.addWidget(self.btn_tambah)
        layout.addLayout(add_row)

        self.lbl_info = QLabel("Terkunci: 0 sel")
        layout.addWidget(self.lbl_info)

        self.list_kunci = QListWidget()
        self.list_kunci.setWordWrap(True)
        layout.addWidget(self.list_kunci)

        btn_row = QHBoxLayout()
        self.btn_hapus = QPushButton("🗑 Hapus Terpilih")
        self.btn_bersih = QPushButton("✖ Hapus Semua")
        btn_row.addWidget(self.btn_hapus)
        btn_row.addWidget(self.btn_bersih)
        layout.addLayout(btn_row)

        self.cb_mode.currentIndexChanged.connect(lambda _: self.kunci_berubah.emit())
        self.btn_tambah.clicked.connect(self._tambah_kunci)
        self.btn_hapus.clicked.connect(self._hapus_terpilih)
        self.btn_bersih.clicked.connect(self._hapus_semua)
        self.list_kunci.itemChanged.connect(self._item_diubah)

    def mode_kunci(self) -> ModeKunci:
        return ModeKunci(self.cb_mode.currentData())

    def muat_jadwal(self, jadwal: Jadwal | None) -> None:
        self._jadwal = jadwal
        self.list_kunci.blockSignals(True)
        self.list_kunci.clear()
        if jadwal is not None:
            for idx, k in enumerate(jadwal.kunci):
                item = QListWidgetItem(f"[{k.jenis.value}] {k.target}")
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if k.aktif else Qt.CheckState.Unchecked)
                item.setData(Qt.ItemDataRole.UserRole, idx)
                self.list_kunci.addItem(item)
        self.list_kunci.blockSignals(False)

    def perbarui_info_terkunci(self, jumlah_sel: int) -> None:
        self.lbl_info.setText(f"Terkunci: {jumlah_sel} sel")

    def _tambah_kunci(self) -> None:
        if self._jadwal is None:
            QMessageBox.information(self, "Belum Ada Jadwal", "Impor file jadwal Excel terlebih dahulu sebelum menambah kunci.")
            return
        jenis = JenisKunci(self.cb_jenis.currentData())
        teks = self.ed_target.text().strip()
        if not teks:
            return
        try:
            if jenis == JenisKunci.GURU:
                teks_norm = teks.replace("–", "-").replace("—", "-")
                if "-" in teks_norm:
                    a, b = teks_norm.split("-", 1)
                    target = list(range(int(a.strip()), int(b.strip()) + 1))
                elif "," in teks_norm:
                    target = [int(x.strip()) for x in teks_norm.split(",") if x.strip()]
                else:
                    target = int(teks_norm)
            elif jenis == JenisKunci.HARI:
                if "," in teks:
                    target = [x.strip().upper() for x in teks.split(",") if x.strip()]
                else:
                    target = teks.upper()
            elif jenis == JenisKunci.KELAS:
                if "," in teks:
                    target = [x.strip().upper() for x in teks.split(",") if x.strip()]
                else:
                    target = teks.upper()
            else:
                target = teks
            self._jadwal.kunci.append(Kunci(jenis=jenis, target=target, aktif=True))
            self.ed_target.clear()
            self.muat_jadwal(self._jadwal)
            self.kunci_berubah.emit()
        except ValueError:
            QMessageBox.warning(self, "Format Salah", "Untuk guru, masukkan angka (mis. 7), rentang (1-16), atau daftar (1,2,3).")

    def _item_diubah(self, item: QListWidgetItem) -> None:
        if self._jadwal is None:
            return
        idx = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self._jadwal.kunci):
            self._jadwal.kunci[idx].aktif = item.checkState() == Qt.CheckState.Checked
            self.kunci_berubah.emit()

    def _hapus_terpilih(self) -> None:
        if self._jadwal is None:
            return
        row = self.list_kunci.currentRow()
        if 0 <= row < len(self._jadwal.kunci):
            self._jadwal.kunci.pop(row)
            self.muat_jadwal(self._jadwal)
            self.kunci_berubah.emit()

    def _hapus_semua(self) -> None:
        if self._jadwal is None:
            return
        self._jadwal.kunci.clear()
        self.muat_jadwal(self._jadwal)
        self.kunci_berubah.emit()
