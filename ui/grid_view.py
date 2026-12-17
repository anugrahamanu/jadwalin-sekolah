"""Widget grid jadwal mirip Excel dengan pewarnaan mapel, ikon gembok, bentrok, dan seret-lepas."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QBrush, QColor, QFont
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QMenu, QTableWidget, QTableWidgetItem

from core.models import Jadwal, Kelas, parse_kode_pelajaran
from ui.theme import palet_aktif


class ScheduleGridView(QTableWidget):
    """Tabel grid jadwal untuk satu sheet kelas (mis. KLS 7 / KLS 8 / KLS 9)."""

    tukar_sel_diminta = Signal(str, int, str, int)  # kelas1, baris1, kelas2, baris2
    toggle_kunci_sel_diminta = Signal(str, int)  # kelas, baris
    uji_tukar_diminta = Signal(str, int)  # kelas, baris
    kosongkan_sel_diminta = Signal(str, int)  # kelas, baris
    edit_sel_diminta = Signal(str, int)  # kelas, baris (klik 2x)

    def __init__(self, sheet_name: str, parent=None) -> None:
        super().__init__(parent)
        self.sheet_name = sheet_name
        self._kelas_list: list[Kelas] = []
        self._baris_list: list[int] = []
        self._drag_origin: tuple[str, int] | None = None

        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setWordWrap(True)
        self.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._tampilkan_menu_konteks)
        self.itemDoubleClicked.connect(self._on_double_click)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.verticalHeader().setMinimumSectionSize(26)
        self.horizontalHeader().setMinimumSectionSize(68)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def muat_jadwal(
        self,
        jadwal: Jadwal,
        sel_terkunci: set[tuple[str, int]],
        sel_bentrok: set[tuple[str, int]],
        sel_kosong_sorot: set[tuple[str, int]] | None = None,
        mode_gelap: bool = False,
        sel_cocok_cari: set[tuple[str, int]] | None = None,
        tampilkan_detail: bool = True,
        sel_berubah_peta: dict[tuple[str, int], str | None] | None = None,
    ) -> None:
        """Isi ulang tampilan grid dari objek Jadwal dengan warna teks & latar sesuai tema."""
        self._kelas_list = [k for k in jadwal.kelas if k.sheet == self.sheet_name]
        self._baris_list = [s.baris for s in jadwal.slots]
        sorot_kosong = sel_kosong_sorot or set()
        sorot_cari = sel_cocok_cari or set()
        berubah_peta = sel_berubah_peta or {}
        palet = palet_aktif(mode_gelap)

        headers = ["Hari", "Jam", "Waktu"] + [k.kode for k in self._kelas_list]
        self.clearSpans()
        self.clear()
        self.setColumnCount(len(headers))
        self.setRowCount(len(jadwal.slots))
        self.setHorizontalHeaderLabels(headers)

        bold_font = QFont()
        bold_font.setBold(True)
        fg_utama = QBrush(QColor(palet.teks_utama))
        fg_redup = QBrush(QColor(palet.teks_redup))
        bg_meta = QBrush(QColor(palet.latar_meta))

        prev_hari = None
        for row_idx, slot in enumerate(jadwal.slots):
            hari_teks = slot.hari if slot.hari != prev_hari else ""
            prev_hari = slot.hari

            item_hari = QTableWidgetItem(hari_teks)
            item_hari.setFont(bold_font)
            item_hari.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_hari.setBackground(bg_meta)
            item_hari.setForeground(fg_utama)
            self.setItem(row_idx, 0, item_hari)

            jam_teks = "" if slot.jam_ke is None else str(slot.jam_ke)
            item_jam = QTableWidgetItem(jam_teks)
            item_jam.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_jam.setBackground(bg_meta)
            item_jam.setForeground(fg_utama)
            self.setItem(row_idx, 1, item_jam)

            item_waktu = QTableWidgetItem(slot.waktu)
            item_waktu.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_waktu.setBackground(bg_meta)
            item_waktu.setForeground(fg_redup)
            self.setItem(row_idx, 2, item_waktu)

            for col_offset, kelas in enumerate(self._kelas_list):
                col_idx = 3 + col_offset
                if not slot.bisa_diisi:
                    if col_offset == 0:
                        item = QTableWidgetItem(slot.keterangan)
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                        item.setFont(bold_font)
                        item.setBackground(QBrush(QColor(palet.latar_non_pelajaran)))
                        item.setForeground(fg_redup)
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled & ~Qt.ItemFlag.ItemIsDropEnabled)
                        self.setItem(row_idx, col_idx, item)
                        if len(self._kelas_list) > 1:
                            self.setSpan(row_idx, 3, 1, len(self._kelas_list))
                    continue

                pos = (kelas.kode, slot.baris)
                kode = jadwal.sel.get(pos)
                locked = pos in sel_terkunci
                conflict = pos in sel_bentrok
                berubah = pos in berubah_peta

                label = kode or "(kosong)"
                if kode and tampilkan_detail:
                    parsed_lbl = parse_kode_pelajaran(kode)
                    if parsed_lbl:
                        huruf_l, g_no_l = parsed_lbl
                        g_obj = jadwal.guru.get(g_no_l)
                        m_obj = jadwal.mapel.get(huruf_l)
                        nama_singkat = g_obj.nama.split(",")[0].strip() if g_obj else f"Guru #{g_no_l}"
                        mapel_singkat = m_obj.nama if m_obj else huruf_l
                        label = f"{kode} • {mapel_singkat}\n{nama_singkat}"
                if berubah:
                    label = f"🔄 {label}"
                if locked:
                    label = f"🔒 {label}"

                item = QTableWidgetItem(label)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setData(Qt.ItemDataRole.UserRole, pos)

                # Tooltip informatif (termasuk perbandingan Sebelum -> Sesudah jika berubah)
                if kode:
                    parsed = parse_kode_pelajaran(kode)
                    if parsed:
                        huruf, g_no = parsed
                        mapel_nama = jadwal.mapel[huruf].nama if huruf in jadwal.mapel else huruf
                        guru_nama = jadwal.guru[g_no].nama if g_no in jadwal.guru else f"Guru #{g_no}"
                        tip = f"{kelas.kode} | {slot.hari} Jam {slot.jam_ke}\n{kode}: {mapel_nama} — {guru_nama}"
                    else:
                        tip = f"{kelas.kode} | {slot.hari} Jam {slot.jam_ke}\n{kode}"
                else:
                    tip = f"{kelas.kode} | {slot.hari} Jam {slot.jam_ke}\nKosong (perlu guru pengganti)"

                if berubah:
                    kode_lama = berubah_peta[pos]
                    if kode_lama:
                        p_lama = parse_kode_pelajaran(kode_lama)
                        g_lama_nama = (
                            jadwal.guru[p_lama[1]].nama
                            if (p_lama and p_lama[1] in jadwal.guru)
                            else ""
                        )
                        lama_str = f"{kode_lama} ({g_lama_nama})" if g_lama_nama else kode_lama
                    else:
                        lama_str = "(kosong)"
                    tip += f"\n\n🔄 PERGANTIAN JADWAL:\nSebelum: {lama_str}\nSesudah: {kode or '(kosong)'}"
                item.setToolTip(tip)

                if conflict:
                    item.setBackground(QBrush(QColor(palet.latar_bentrok)))
                    item.setForeground(QBrush(QColor(palet.teks_bentrok)))
                    item.setFont(bold_font)
                elif pos in sorot_cari:
                    item.setBackground(QBrush(QColor("#FFB300" if not mode_gelap else "#E65100")))
                    item.setForeground(QBrush(QColor("#000000" if not mode_gelap else "#FFFFFF")))
                    item.setFont(bold_font)
                elif berubah:
                    item.setBackground(QBrush(QColor("#C8E6C9" if not mode_gelap else "#1E4620")))
                    item.setForeground(QBrush(QColor("#1B5E20" if not mode_gelap else "#C8E6C9")))
                    item.setFont(bold_font)
                elif kode is None or pos in sorot_kosong:
                    item.setBackground(QBrush(QColor(palet.latar_kosong)))
                    item.setForeground(QBrush(QColor(palet.teks_kosong)))
                else:
                    parsed = parse_kode_pelajaran(kode)
                    warna = palet.warna_mapel.get(parsed[0], palet.latar_meta) if parsed else palet.latar_meta
                    item.setBackground(QBrush(QColor(warna)))
                    item.setForeground(fg_utama)

                self.setItem(row_idx, col_idx, item)

        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)

    def lompat_ke_sel(self, kelas_kode: str, baris: int) -> bool:
        """Sorot dan gulir ke sel (kelas_kode, baris) jika ada di sheet ini."""
        col_idx = None
        for idx, k in enumerate(self._kelas_list):
            if k.kode == kelas_kode:
                col_idx = 3 + idx
                break
        if col_idx is None or baris not in self._baris_list:
            return False
        row_idx = self._baris_list.index(baris)
        self.setCurrentCell(row_idx, col_idx)
        self.scrollToItem(self.item(row_idx, col_idx))
        return True

    def startDrag(self, supportedActions) -> None:
        item = self.currentItem()
        if item is not None:
            pos = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(pos, tuple):
                self._drag_origin = pos
                super().startDrag(supportedActions)
                return
        self._drag_origin = None

    def dropEvent(self, event) -> None:
        if self._drag_origin is None:
            event.ignore()
            return
        target_item = self.itemAt(event.position().toPoint())
        if target_item is None:
            event.ignore()
            return
        target_pos = target_item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(target_pos, tuple) or target_pos == self._drag_origin:
            event.ignore()
            return

        k1, b1 = self._drag_origin
        k2, b2 = target_pos
        self._drag_origin = None
        event.accept()
        self.tukar_sel_diminta.emit(k1, b1, k2, b2)

    def _on_double_click(self, item: QTableWidgetItem) -> None:
        pos = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(pos, tuple):
            self.edit_sel_diminta.emit(pos[0], pos[1])

    def _tampilkan_menu_konteks(self, point) -> None:
        item = self.itemAt(point)
        if item is None:
            return
        pos = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(pos, tuple):
            return
        kelas_kode, baris = pos

        menu = QMenu(self)
        act_kunci = QAction("Kunci / Buka Kunci Sel", self)
        act_kunci.triggered.connect(lambda: self.toggle_kunci_sel_diminta.emit(kelas_kode, baris))
        menu.addAction(act_kunci)

        act_tukar = QAction("Uji Tukar (What-If) dari Sel Ini...", self)
        act_tukar.triggered.connect(lambda: self.uji_tukar_diminta.emit(kelas_kode, baris))
        menu.addAction(act_tukar)

        act_kosong = QAction("Kosongkan Sel", self)
        act_kosong.triggered.connect(lambda: self.kosongkan_sel_diminta.emit(kelas_kode, baris))
        menu.addAction(act_kosong)

        menu.exec(self.viewport().mapToGlobal(point))
