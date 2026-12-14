"""Panel kanan untuk mengelola daftar guru (tambah, sisip, ubah, hapus, urutkan ulang)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import Jadwal, parse_kode_pelajaran
from core.teachers import (
    hapus_guru,
    ringkasan_hari_guru,
    tambah_guru,
    ubah_guru,
    ubah_nomor_guru,
    urutkan_ulang_guru,
)


class _GuruDialog(QDialog):
    def __init__(self, judul: str, nama: str = "", mapel: str = "", posisi: int | None = None, maks_pos: int = 1, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(judul)
        layout = QFormLayout(self)

        self.ed_nama = QLineEdit(nama)
        self.ed_mapel = QLineEdit(mapel)
        layout.addRow("Nama Guru:", self.ed_nama)
        layout.addRow("Mapel:", self.ed_mapel)

        self.sp_posisi: QSpinBox | None = None
        if posisi is not None:
            self.sp_posisi = QSpinBox()
            self.sp_posisi.setRange(1, max(1, maks_pos))
            self.sp_posisi.setValue(posisi)
            layout.addRow("Posisi Nomor:", self.sp_posisi)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


class TeacherPanel(QWidget):
    """Panel daftar guru dengan operasi CRUD + penomoran ulang 1..N aman."""

    perubahan_guru = Signal(list)  # list[SelButuhPengganti]
    request_libur_diminta = Signal(int)  # nomor guru terpilih (atau 0 jika belum pilih)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._jadwal: Jadwal | None = None

        layout = QVBoxLayout(self)

        self.ed_cari = QLineEdit()
        self.ed_cari.setPlaceholderText("Cari nomor, nama guru, mapel, atau hari libur...")
        self.ed_cari.setClearButtonEnabled(True)
        self.ed_cari.textChanged.connect(self._filter_tabel)
        layout.addWidget(self.ed_cari)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["No", "Kode", "Nama Guru", "Mapel", "Hari Libur"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.setWordWrap(True)
        self.table.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(2, 135)
        self.table.setColumnWidth(3, 95)
        layout.addWidget(self.table)

        btn_row1 = QHBoxLayout()
        self.btn_tambah = QPushButton("➕ Tambah")
        self.btn_sisip = QPushButton("↳ Sisip")
        self.btn_ubah = QPushButton("✎ Ubah")
        btn_row1.addWidget(self.btn_tambah)
        btn_row1.addWidget(self.btn_sisip)
        btn_row1.addWidget(self.btn_ubah)
        layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        self.btn_hapus = QPushButton("🗑 Hapus")
        self.btn_urut = QPushButton("↕ Urutkan 1..N")
        self.btn_libur = QPushButton("📅 Request Libur")
        btn_row2.addWidget(self.btn_hapus)
        btn_row2.addWidget(self.btn_urut)
        btn_row2.addWidget(self.btn_libur)
        layout.addLayout(btn_row2)

        self.btn_tambah.clicked.connect(self._aksi_tambah)
        self.btn_sisip.clicked.connect(self._aksi_sisip)
        self.btn_ubah.clicked.connect(self._aksi_ubah)
        self.btn_hapus.clicked.connect(self._aksi_hapus)
        self.btn_urut.clicked.connect(self._aksi_urutkan)
        self.btn_libur.clicked.connect(self._aksi_request_libur)

    def muat_jadwal(self, jadwal: Jadwal | None) -> None:
        self._jadwal = jadwal
        self.table.setRowCount(0)
        if jadwal is None:
            return
        info_hari = ringkasan_hari_guru(jadwal)
        kode_per_guru: dict[int, set[str]] = {no: set() for no in jadwal.guru}
        for kode in jadwal.sel.values():
            parsed = parse_kode_pelajaran(kode)
            if parsed and parsed[1] in kode_per_guru:
                kode_per_guru[parsed[1]].add(kode)

        for no in sorted(jadwal.guru.keys()):
            g = jadwal.guru[no]
            info = info_hari[no]
            kode_str = ", ".join(sorted(kode_per_guru[no])) if kode_per_guru[no] else "-"
            if info.total_jp == 0:
                libur_teks = "Tidak mengajar (0 JP)"
            elif info.hari_libur:
                libur_teks = ", ".join(info.hari_libur)
            else:
                libur_teks = "-"

            row = self.table.rowCount()
            self.table.insertRow(row)
            it_no = QTableWidgetItem(str(g.nomor))
            it_kode = QTableWidgetItem(kode_str)
            it_nama = QTableWidgetItem(g.nama)
            it_mapel = QTableWidgetItem(g.mapel_teks)
            it_libur = QTableWidgetItem(libur_teks)
            mengajar_teks = ", ".join(info.hari_mengajar) if info.hari_mengajar else "-"
            tip = (
                f"#{g.nomor} {g.nama}\n"
                f"Kode Jadwal: {kode_str}\n"
                f"Mapel: {g.mapel_teks}\n"
                f"Total: {info.total_jp} JP\n"
                f"Mengajar: {mengajar_teks}\n"
                f"Libur/Kosong: {libur_teks}"
            )
            for it in (it_no, it_kode, it_nama, it_mapel, it_libur):
                it.setToolTip(tip)
            self.table.setItem(row, 0, it_no)
            self.table.setItem(row, 1, it_kode)
            self.table.setItem(row, 2, it_nama)
            self.table.setItem(row, 3, it_mapel)
            self.table.setItem(row, 4, it_libur)
        self._filter_tabel(self.ed_cari.text())

    def _filter_tabel(self, teks: str) -> None:
        kata = teks.strip().lower()
        for r in range(self.table.rowCount()):
            if not kata:
                self.table.setRowHidden(r, False)
                continue
            cocok = any(
                (self.table.item(r, c) is not None and kata in self.table.item(r, c).text().lower())
                for c in range(self.table.columnCount())
            )
            self.table.setRowHidden(r, not cocok)

    def _nomor_terpilih(self) -> int | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return int(item.text()) if item and item.text().isdigit() else None

    def _aksi_tambah(self) -> None:
        if self._jadwal is None:
            return
        dlg = _GuruDialog("Tambah Guru", parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                tambah_guru(self._jadwal, dlg.ed_nama.text(), dlg.ed_mapel.text())
                self.perubahan_guru.emit([])
            except Exception as exc:
                QMessageBox.warning(self, "Gagal Tambah Guru", str(exc))

    def _aksi_sisip(self) -> None:
        if self._jadwal is None:
            return
        pos_default = self._nomor_terpilih() or 1
        dlg = _GuruDialog("Sisipkan Guru", posisi=pos_default, maks_pos=len(self._jadwal.guru) + 1, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.sp_posisi is not None:
            try:
                tambah_guru(self._jadwal, dlg.ed_nama.text(), dlg.ed_mapel.text(), posisi=dlg.sp_posisi.value())
                self.perubahan_guru.emit([])
            except Exception as exc:
                QMessageBox.warning(self, "Gagal Sisip Guru", str(exc))

    def _aksi_ubah(self) -> None:
        if self._jadwal is None:
            return
        no = self._nomor_terpilih()
        if no is None:
            QMessageBox.information(self, "Pilih Guru", "Pilih guru yang ingin diubah terlebih dahulu.")
            return
        g = self._jadwal.guru[no]
        dlg = _GuruDialog(
            "Ubah Guru & Nomor Urut",
            nama=g.nama,
            mapel=g.mapel_teks,
            posisi=g.nomor,
            maks_pos=len(self._jadwal.guru),
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                ubah_guru(self._jadwal, no, nama=dlg.ed_nama.text(), mapel_teks=dlg.ed_mapel.text())
                if dlg.sp_posisi is not None and dlg.sp_posisi.value() != no:
                    ubah_nomor_guru(self._jadwal, no, dlg.sp_posisi.value())
                self.perubahan_guru.emit([])
            except Exception as exc:
                QMessageBox.warning(self, "Gagal Ubah Guru", str(exc))

    def _aksi_hapus(self) -> None:
        if self._jadwal is None:
            return
        no = self._nomor_terpilih()
        if no is None:
            QMessageBox.information(self, "Pilih Guru", "Pilih guru yang ingin dihapus terlebih dahulu.")
            return
        g = self._jadwal.guru[no]
        resp = QMessageBox.question(
            self,
            "Hapus Guru",
            f"Hapus guru #{g.nomor} ({g.nama})?\nJam yang masih diajar guru ini akan dikosongkan dan masuk daftar perlu pengganti.",
        )
        if resp == QMessageBox.StandardButton.Yes:
            try:
                butuh = hapus_guru(self._jadwal, no, urutkan_ulang=True)
                self.perubahan_guru.emit(butuh)
            except Exception as exc:
                QMessageBox.warning(self, "Gagal Hapus Guru", str(exc))

    def _aksi_urutkan(self) -> None:
        if self._jadwal is None:
            return
        try:
            urutkan_ulang_guru(self._jadwal)
            self.perubahan_guru.emit([])
        except Exception as exc:
            QMessageBox.warning(self, "Gagal Urutkan Ulang", str(exc))

    def _aksi_request_libur(self) -> None:
        if self._jadwal is None:
            return
        no = self._nomor_terpilih() or 0
        self.request_libur_diminta.emit(no)
