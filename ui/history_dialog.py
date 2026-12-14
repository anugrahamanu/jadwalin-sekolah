"""Dialog Riwayat Versi untuk melihat, menyimpan snapshot, dan mengembalikan versi jadwal sebelumnya."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from core.history import RiwayatVersi
from core.models import Jadwal


class HistoryDialog(QDialog):
    """Menampilkan daftar versi tersimpan di folder riwayat dan mendukung restore 1-klik."""

    def __init__(self, riwayat: RiwayatVersi, jadwal_aktif: Jadwal | None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Riwayat Versi Jadwal")
        self.resize(560, 400)
        self._riwayat = riwayat
        self._jadwal_aktif = jadwal_aktif
        self.jadwal_dipilih: Jadwal | None = None

        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel(
                f"Folder riwayat: <code>{riwayat.folder}</code><br>"
                "Pilih salah satu versi di bawah lalu klik <b>Kembalikan (Restore)</b>."
            )
        )

        self.list_versi = QListWidget()
        self.list_versi.itemDoubleClicked.connect(lambda _: self._aksi_restore())
        layout.addWidget(self.list_versi)

        btn_row = QHBoxLayout()
        self.btn_snapshot = QPushButton("💾 Simpan Snapshot Sekarang")
        self.btn_restore = QPushButton("↩ Kembalikan (Restore)")
        self.btn_hapus = QPushButton("🗑 Hapus Terpilih")
        btn_row.addWidget(self.btn_snapshot)
        btn_row.addWidget(self.btn_restore)
        btn_row.addWidget(self.btn_hapus)
        layout.addLayout(btn_row)

        self.btn_snapshot.clicked.connect(self._aksi_simpan_snapshot)
        self.btn_restore.clicked.connect(self._aksi_restore)
        self.btn_hapus.clicked.connect(self._aksi_hapus)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.reject)
        layout.addWidget(buttons)

        self._segarkan_daftar()

    def _segarkan_daftar(self) -> None:
        self.list_versi.clear()
        daftar = list(reversed(self._riwayat.daftar_versi()))
        if not daftar:
            item = QListWidgetItem("(Belum ada riwayat versi tersimpan)")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list_versi.addItem(item)
            self.btn_restore.setEnabled(False)
            self.btn_hapus.setEnabled(False)
            return

        self.btn_restore.setEnabled(True)
        self.btn_hapus.setEnabled(True)
        for p in daftar:
            item = QListWidgetItem(p.name)
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.list_versi.addItem(item)
        self.list_versi.setCurrentRow(0)

    def _path_terpilih(self) -> Path | None:
        item = self.list_versi.currentItem()
        if item is None:
            return None
        p = item.data(Qt.ItemDataRole.UserRole)
        return p if isinstance(p, Path) else None

    def _aksi_simpan_snapshot(self) -> None:
        if self._jadwal_aktif is None:
            QMessageBox.information(self, "Belum Ada Jadwal", "Muat jadwal terlebih dahulu.")
            return
        label, ok = QInputDialog.getText(
            self,
            "Simpan Snapshot",
            "Nama label snapshot (mis. sebelum_revisi):",
            text="manual",
        )
        if not ok:
            return
        self._riwayat.simpan_versi(self._jadwal_aktif, label=label.strip() or "manual")
        self._segarkan_daftar()

    def _aksi_restore(self) -> None:
        p = self._path_terpilih()
        if p is None:
            return
        try:
            self.jadwal_dipilih = self._riwayat.muat_versi(p)
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Memuat Versi", str(exc))

    def _aksi_hapus(self) -> None:
        p = self._path_terpilih()
        if p is None:
            return
        resp = QMessageBox.question(self, "Hapus Versi", f"Hapus berkas riwayat '{p.name}'?")
        if resp == QMessageBox.StandardButton.Yes:
            p.unlink(missing_ok=True)
            self._segarkan_daftar()
