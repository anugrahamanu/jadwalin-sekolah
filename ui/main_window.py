"""Jendela utama aplikasi Penyusun Jadwal Pelajaran Otomatis (PySide6)."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
import threading

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QAction, QBrush, QColor, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSpinBox,
    QSplitter,
    QStyle,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from core.builder import buat_jadwal_kosong, ekspor_excel_baru
from core.excel_io import baca_excel, default_output_path, tulis_excel
from core.history import RiwayatVersi
from core.models import Jadwal, JenisKunci, Kunci, parse_kode_pelajaran
from core.pdf_export import ekspor_pdf_jadwal_induk, ekspor_pdf_per_guru, ekspor_pdf_per_kelas
from core.project_io import muat_proyek, simpan_proyek
from core.solver import HasilSolver, ModeKunci, OpsiSolver, kumpulkan_sel_terkunci, susun_jadwal
from core.teachers import rekap_beban_guru, ringkasan_hari_guru
from core.validator import saran_atasi_bentrok, validasi_jadwal
from core.whatif import BlokSel, proses_request_libur_guru, uji_tukar
from ui.grid_view import ScheduleGridView
from ui.help_dialog import HelpDialog
from ui.history_dialog import HistoryDialog
from ui.lock_panel import LockPanel
from ui.new_schedule_dialog import EditSelDialog, NewScheduleDialog
from ui.preview_dialog import PreviewDialog
from ui.request_libur_dialog import RequestLiburDialog
from ui.settings_dialog import SettingsDialog
from ui.teacher_panel import TeacherPanel
from ui.theme import stylesheet_aktif


class SolverWorker(QThread):
    """Menjalankan CP-SAT di thread terpisah agar UI tidak membeku."""

    selesai = Signal(object)  # HasilSolver

    def __init__(self, jadwal: Jadwal, opsi: OpsiSolver, parent=None) -> None:
        super().__init__(parent)
        self._jadwal = deepcopy(jadwal)
        self._opsi = opsi
        self._batal_event = threading.Event()

    def batalkan(self) -> None:
        self._batal_event.set()

    def run(self) -> None:
        hasil = susun_jadwal(self._jadwal, self._opsi, cek_batal=self._batal_event.is_set)
        self.selesai.emit(hasil)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Jadwalin Sekolah — Penyusun Jadwal Pelajaran Otomatis")
        self.resize(1320, 800)
        base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        icon_path = base_dir / "packaging" / "jadwal_icon.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.jadwal: Jadwal | None = None
        self.jadwal_awal: Jadwal | None = None
        self._undo_stack: list[Jadwal] = []
        self._redo_stack: list[Jadwal] = []
        self._sel_pengganti: set[tuple[str, int]] = set()
        self._grids: dict[str, ScheduleGridView] = {}
        self._worker: SolverWorker | None = None
        self._progress: QProgressDialog | None = None
        self.opsi_solver = OpsiSolver()
        self.riwayat = RiwayatVersi(Path.cwd() / ".riwayat_jadwal")
        self.mode_gelap = False
        self.tampilkan_detail_sel = True
        self._hasil_cari: list[tuple[str, int]] = []
        self._indeks_cari: int = -1

        self._bangun_toolbar()
        self._bangun_layout()
        lbl_credit = QLabel("v1.0.0  •  Dibuat dengan ❤️ by Anugh Studio  ")
        self.statusBar().addPermanentWidget(lbl_credit)
        self.terapkan_tema(self.mode_gelap)
        self._perbarui_status_bar()

    def _bangun_toolbar(self) -> None:
        tb = QToolBar("Utama")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(tb)
        st = self.style()
        SP = QStyle.StandardPixmap

        self.act_baru = QAction(st.standardIcon(SP.SP_FileIcon), "Jadwal Baru", self)
        self.act_baru.triggered.connect(self.aksi_jadwal_baru)
        tb.addAction(self.act_baru)

        self.act_impor = QAction(st.standardIcon(SP.SP_DialogOpenButton), "Impor Excel", self)
        self.act_impor.triggered.connect(self.aksi_impor_excel)
        tb.addAction(self.act_impor)

        self.act_buka = QAction(st.standardIcon(SP.SP_DirOpenIcon), "Buka Proyek", self)
        self.act_buka.triggered.connect(self.aksi_buka_proyek)
        tb.addAction(self.act_buka)

        self.act_simpan = QAction(st.standardIcon(SP.SP_DialogSaveButton), "Simpan Proyek", self)
        self.act_simpan.triggered.connect(self.aksi_simpan_proyek)
        tb.addAction(self.act_simpan)

        self.act_riwayat = QAction(st.standardIcon(SP.SP_BrowserReload), "Riwayat Versi", self)
        self.act_riwayat.triggered.connect(self.aksi_riwayat_versi)
        tb.addAction(self.act_riwayat)

        self.act_ekspor = QAction(st.standardIcon(SP.SP_DriveHDIcon), "Ekspor Excel", self)
        self.act_ekspor.triggered.connect(self.aksi_ekspor_excel)
        tb.addAction(self.act_ekspor)

        self.act_pdf_induk = QAction(st.standardIcon(SP.SP_FileDialogDetailedView), "PDF Induk", self)
        self.act_pdf_induk.triggered.connect(self.aksi_ekspor_pdf_induk)
        tb.addAction(self.act_pdf_induk)

        self.act_pdf_kelas = QAction(st.standardIcon(SP.SP_FileDialogContentsView), "PDF Kelas", self)
        self.act_pdf_kelas.triggered.connect(self.aksi_ekspor_pdf_kelas)
        tb.addAction(self.act_pdf_kelas)

        self.act_pdf_guru = QAction(st.standardIcon(SP.SP_FileDialogListView), "PDF Guru", self)
        self.act_pdf_guru.triggered.connect(self.aksi_ekspor_pdf_guru)
        tb.addAction(self.act_pdf_guru)

        tb.addSeparator()

        self.act_undo = QAction(st.standardIcon(SP.SP_ArrowBack), "Undo", self)
        self.act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.act_undo.triggered.connect(self.aksi_undo)
        tb.addAction(self.act_undo)

        self.act_redo = QAction(st.standardIcon(SP.SP_ArrowForward), "Redo", self)
        self.act_redo.setShortcut(QKeySequence.StandardKey.Redo)
        self.act_redo.triggered.connect(self.aksi_redo)
        tb.addAction(self.act_redo)

        tb.addSeparator()

        self.act_pengaturan = QAction(st.standardIcon(SP.SP_FileDialogInfoView), "Pengaturan", self)
        self.act_pengaturan.triggered.connect(self.aksi_pengaturan_bobot)
        tb.addAction(self.act_pengaturan)

        self.act_susun = QAction(st.standardIcon(SP.SP_MediaPlay), "Susun Otomatis", self)
        self.act_susun.triggered.connect(self.aksi_susun_otomatis)
        tb.addAction(self.act_susun)

        tb.addSeparator()

        self.act_tema = QAction(st.standardIcon(SP.SP_DesktopIcon), "Mode Gelap", self)
        self.act_tema.triggered.connect(self.aksi_toggle_tema)
        tb.addAction(self.act_tema)

        self.act_detail_sel = QAction(st.standardIcon(SP.SP_FileDialogDetailedView), "Mode Ringkas", self)
        self.act_detail_sel.triggered.connect(self.aksi_toggle_detail_sel)
        tb.addAction(self.act_detail_sel)

        self.act_petunjuk = QAction(st.standardIcon(SP.SP_MessageBoxQuestion), "Petunjuk", self)
        self.act_petunjuk.triggered.connect(self.aksi_petunjuk)
        tb.addAction(self.act_petunjuk)

        tb.addSeparator()

        self.ed_cari_jadwal = QLineEdit()
        self.ed_cari_jadwal.setPlaceholderText("Cari jadwal (kode, guru, mapel, kelas)...")
        self.ed_cari_jadwal.setClearButtonEnabled(True)
        self.ed_cari_jadwal.setMaximumWidth(260)
        self.ed_cari_jadwal.textChanged.connect(self._cari_di_jadwal)
        self.ed_cari_jadwal.returnPressed.connect(self._lompat_hasil_cari_berikutnya)
        tb.addWidget(self.ed_cari_jadwal)

    def _bangun_layout(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Panel kiri/tengah: tab KLS 7 / KLS 8 / KLS 9 / Per Guru / Bentrok
        self.tabs_utama = QTabWidget()
        splitter.addWidget(self.tabs_utama)

        # Tab Per Guru
        self._tab_per_guru = QWidget()
        pg_layout = QVBoxLayout(self._tab_per_guru)
        pg_top = QHBoxLayout()
        pg_top.addWidget(QLabel("Pilih Guru:"))
        self.cb_guru_view = QComboBox()
        self.cb_guru_view.currentIndexChanged.connect(self._segarkan_tab_per_guru)
        pg_top.addWidget(self.cb_guru_view, 1)
        pg_layout.addLayout(pg_top)

        self.lbl_info_guru = QLabel("Pilih guru untuk melihat hari mengajar & hari libur.")
        self.lbl_info_guru.setWordWrap(True)
        pg_layout.addWidget(self.lbl_info_guru)

        self.tbl_per_guru = QTableWidget(0, 4)
        self.tbl_per_guru.setHorizontalHeaderLabels(["Hari", "Jam", "Kelas", "Kode"])
        self.tbl_per_guru.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_per_guru.setWordWrap(True)
        self.tbl_per_guru.verticalHeader().setVisible(False)
        self.tbl_per_guru.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_per_guru.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        pg_layout.addWidget(self.tbl_per_guru)

        # Tab Bentrok & Masalah
        self._tab_bentrok = QWidget()
        bt_layout = QVBoxLayout(self._tab_bentrok)
        self.list_masalah = QListWidget()
        self.list_masalah.setWordWrap(True)
        self.list_masalah.itemClicked.connect(self._lompat_dari_masalah)
        self.list_masalah.itemDoubleClicked.connect(self._terapkan_saran_dari_masalah)
        bt_layout.addWidget(self.list_masalah)

        # Tab Rekap Beban Guru (Cek 24 JP / Sertifikasi)
        self._tab_rekap = QWidget()
        rk_layout = QVBoxLayout(self._tab_rekap)
        rk_top = QHBoxLayout()
        rk_top.addWidget(QLabel("Target Min JP:"))
        self.sp_min_jp = QSpinBox()
        self.sp_min_jp.setRange(1, 50)
        self.sp_min_jp.setValue(24)
        self.sp_min_jp.valueChanged.connect(self._segarkan_tab_rekap)
        rk_top.addWidget(self.sp_min_jp)

        rk_top.addWidget(QLabel("Maks JP:"))
        self.sp_maks_jp = QSpinBox()
        self.sp_maks_jp.setRange(1, 60)
        self.sp_maks_jp.setValue(30)
        self.sp_maks_jp.valueChanged.connect(self._segarkan_tab_rekap)
        rk_top.addWidget(self.sp_maks_jp)

        self.ed_cari_rekap = QLineEdit()
        self.ed_cari_rekap.setPlaceholderText("Filter guru / status / hari libur...")
        self.ed_cari_rekap.setClearButtonEnabled(True)
        self.ed_cari_rekap.textChanged.connect(self._filter_tabel_rekap)
        rk_top.addWidget(self.ed_cari_rekap, 1)
        rk_layout.addLayout(rk_top)

        self.lbl_ringkasan_rekap = QLabel("")
        self.lbl_ringkasan_rekap.setWordWrap(True)
        rk_layout.addWidget(self.lbl_ringkasan_rekap)

        self.tbl_rekap = QTableWidget(0, 7)
        self.tbl_rekap.setHorizontalHeaderLabels(
            ["No", "Nama Guru", "Mapel", "Total JP", "Status", "Rincian Kelas", "Hari Libur"]
        )
        self.tbl_rekap.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_rekap.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_rekap.setWordWrap(True)
        self.tbl_rekap.verticalHeader().setVisible(False)
        self.tbl_rekap.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.tbl_rekap.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_rekap.setColumnWidth(1, 180)
        self.tbl_rekap.setColumnWidth(2, 130)
        self.tbl_rekap.itemDoubleClicked.connect(self._buka_guru_dari_rekap)
        rk_layout.addWidget(self.tbl_rekap)

        # Tab Jadwal Ruang (Lab Komputer & Lapangan Olahraga)
        self._tab_ruang = QWidget()
        rg_layout = QVBoxLayout(self._tab_ruang)
        rg_top = QHBoxLayout()
        rg_top.addWidget(QLabel("Filter Ruang:"))
        self.cb_filter_ruang = QComboBox()
        self.cb_filter_ruang.addItem("Semua (Lab Komputer & Olahraga)", "ALL")
        self.cb_filter_ruang.addItem("Lab Komputer (Informatika / J)", "J")
        self.cb_filter_ruang.addItem("Ruang/Lapangan Olahraga (PJOK / H)", "H")
        self.cb_filter_ruang.currentIndexChanged.connect(self._segarkan_tab_ruang)
        rg_top.addWidget(self.cb_filter_ruang)

        self.ed_cari_ruang = QLineEdit()
        self.ed_cari_ruang.setPlaceholderText("Cari hari, jam, kelas, atau nama guru...")
        self.ed_cari_ruang.setClearButtonEnabled(True)
        self.ed_cari_ruang.textChanged.connect(self._filter_tabel_ruang)
        rg_top.addWidget(self.ed_cari_ruang, 1)
        rg_layout.addLayout(rg_top)

        self.tbl_ruang = QTableWidget(0, 7)
        self.tbl_ruang.setHorizontalHeaderLabels(
            ["Ruang", "Hari", "Jam Ke", "Waktu", "Kelas", "Kode", "Nama Guru"]
        )
        self.tbl_ruang.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_ruang.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_ruang.setWordWrap(True)
        self.tbl_ruang.verticalHeader().setVisible(False)
        self.tbl_ruang.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_ruang.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.tbl_ruang.itemDoubleClicked.connect(self._lompat_dari_ruang)
        rg_layout.addWidget(self.tbl_ruang)

        # Tab Perubahan (Sebelum -> Sesudah)
        self._tab_perubahan = QWidget()
        pb_layout = QVBoxLayout(self._tab_perubahan)
        pb_top = QHBoxLayout()
        self.lbl_info_perubahan = QLabel("Belum ada perubahan jadwal dari kondisi awal.")
        self.lbl_info_perubahan.setWordWrap(True)
        self.btn_reset_tanda = QPushButton("✔ Tandai Sudah Ditinjau (Reset 🔄)")
        self.btn_reset_tanda.clicked.connect(self._reset_tanda_perubahan)
        pb_top.addWidget(self.lbl_info_perubahan, 1)
        pb_top.addWidget(self.btn_reset_tanda)
        pb_layout.addLayout(pb_top)

        self.tbl_perubahan = QTableWidget(0, 5)
        self.tbl_perubahan.setHorizontalHeaderLabels(
            ["Kelas", "Hari", "Jam", "Sebelum (Kode & Guru)", "Sesudah (Kode & Guru)"]
        )
        self.tbl_perubahan.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_perubahan.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_perubahan.setWordWrap(True)
        self.tbl_perubahan.verticalHeader().setVisible(False)
        self.tbl_perubahan.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_perubahan.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_perubahan.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_perubahan.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_perubahan.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tbl_perubahan.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tbl_perubahan.itemDoubleClicked.connect(self._lompat_dari_ruang)
        pb_layout.addWidget(self.tbl_perubahan)

        # Panel kanan: tab Guru / Kunci / Pengganti
        self.tabs_kanan = QTabWidget()
        self.tabs_kanan.setMinimumWidth(310)
        self.teacher_panel = TeacherPanel()
        self.teacher_panel.perubahan_guru.connect(self._setelah_perubahan_guru)
        self.teacher_panel.request_libur_diminta.connect(self.aksi_request_libur_guru)
        self.lock_panel = LockPanel()
        self.lock_panel.kunci_berubah.connect(self.segarkan_tampilan)
        self.list_pengganti = QListWidget()
        self.list_pengganti.setWordWrap(True)
        self.list_pengganti.itemClicked.connect(self._lompat_dari_pengganti)

        self.tabs_kanan.addTab(self.teacher_panel, "Guru")
        self.tabs_kanan.addTab(self.lock_panel, "Kunci")
        self.tabs_kanan.addTab(self.list_pengganti, "Perlu Pengganti")
        splitter.addWidget(self.tabs_kanan)

        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([940, 380])
        self.setCentralWidget(splitter)

    def _simpan_undo(self) -> None:
        if self.jadwal is not None:
            self._undo_stack.append(deepcopy(self.jadwal))
            self._redo_stack.clear()

    def muat_jadwal_objek(self, jadwal: Jadwal, reset_riwayat: bool = True) -> None:
        self.jadwal = jadwal
        if reset_riwayat:
            self.jadwal_awal = deepcopy(jadwal)
            self._undo_stack.clear()
            self._redo_stack.clear()
            self._sel_pengganti.clear()

        # Bangun ulang tab sheet kelas
        self.tabs_utama.clear()
        self._grids.clear()
        sheet_names = list(dict.fromkeys(k.sheet for k in jadwal.kelas))
        for sh in sheet_names:
            grid = ScheduleGridView(sh)
            grid.tukar_sel_diminta.connect(self._tukar_sel_manual)
            grid.toggle_kunci_sel_diminta.connect(self._toggle_kunci_sel)
            grid.uji_tukar_diminta.connect(self._uji_tukar_dari_sel)
            grid.kosongkan_sel_diminta.connect(self._kosongkan_sel)
            grid.edit_sel_diminta.connect(self._edit_sel_manual)
            self._grids[sh] = grid
            self.tabs_utama.addTab(grid, sh.strip())

        self.tabs_utama.addTab(self._tab_per_guru, "Per Guru")
        self.tabs_utama.addTab(self._tab_rekap, "Rekap Beban Guru")
        self.tabs_utama.addTab(self._tab_ruang, "Lab & Olahraga")
        self.tabs_utama.addTab(self._tab_perubahan, "Perubahan (🔄)")
        self.tabs_utama.addTab(self._tab_bentrok, "Bentrok & Masalah")
        self.segarkan_tampilan()

    def segarkan_tampilan(self) -> None:
        if self.jadwal is None:
            self._perbarui_status_bar()
            return

        hasil_val = validasi_jadwal(
            self.jadwal,
            batas_ruang_mapel=self.opsi_solver.batas_ruang_mapel or None,
        )
        sel_bentrok: set[tuple[str, int]] = set()
        for b in hasil_val.bentrok:
            for kls in b.kelas_bentrok:
                sel_bentrok.add((kls, b.baris))

        sel_terkunci = self._sel_terkunci_aktif()

        sel_berubah_peta: dict[tuple[str, int], str | None] = {}
        if self.jadwal_awal is not None:
            for pos, kode_baru in self.jadwal.sel.items():
                kode_lama = self.jadwal_awal.sel.get(pos)
                if kode_lama != kode_baru:
                    sel_berubah_peta[pos] = kode_lama

        sorot_cari = set(self._hasil_cari)
        for grid in self._grids.values():
            grid.muat_jadwal(
                self.jadwal,
                sel_terkunci,
                sel_bentrok,
                self._sel_pengganti,
                mode_gelap=self.mode_gelap,
                sel_cocok_cari=sorot_cari,
                tampilkan_detail=self.tampilkan_detail_sel,
                sel_berubah_peta=sel_berubah_peta,
            )

        self.teacher_panel.muat_jadwal(self.jadwal)
        self.lock_panel.muat_jadwal(self.jadwal)
        self.lock_panel.perbarui_info_terkunci(len(sel_terkunci))

        # Segarkan dropdown Per Guru
        cur_g = self.cb_guru_view.currentData()
        self.cb_guru_view.blockSignals(True)
        self.cb_guru_view.clear()
        for no in sorted(self.jadwal.guru.keys()):
            g = self.jadwal.guru[no]
            self.cb_guru_view.addItem(f"{g.nomor}. {g.nama}", g.nomor)
        if cur_g is not None:
            idx = self.cb_guru_view.findData(cur_g)
            if idx >= 0:
                self.cb_guru_view.setCurrentIndex(idx)
        self.cb_guru_view.blockSignals(False)
        self._segarkan_tab_per_guru()
        self._segarkan_tab_rekap()
        self._segarkan_tab_ruang()
        self._segarkan_tab_perubahan(sel_berubah_peta)

        # Segarkan daftar Bentrok & Masalah (beserta saran pemindahan untuk tiap bentrok)
        self.list_masalah.clear()
        for b in hasil_val.bentrok:
            item = QListWidgetItem(f"[BENTROK] {b.ringkas()}")
            item.setData(Qt.ItemDataRole.UserRole, ("LOMPAT", b.kelas_bentrok[0], b.baris))
            self.list_masalah.addItem(item)
            saran_list = saran_atasi_bentrok(self.jadwal, b, maks_saran=4)
            if saran_list:
                for sr in saran_list:
                    s_item = QListWidgetItem(f"   ↳ Saran (klik 2x untuk terapkan): {sr.ringkas()}")
                    s_item.setData(
                        Qt.ItemDataRole.UserRole,
                        ("SARAN", sr.kelas, sr.baris_asal, sr.baris_tujuan),
                    )
                    self.list_masalah.addItem(s_item)
            else:
                no_item = QListWidgetItem("   ↳ Tidak ada tukar 1-langkah; gunakan 'Susun Otomatis'.")
                self.list_masalah.addItem(no_item)
        for br in hasil_val.bentrok_ruang:
            item = QListWidgetItem(f"[RUANG] {br.ringkas()}")
            item.setData(Qt.ItemDataRole.UserRole, ("LOMPAT", br.kelas_list[0], br.baris))
            self.list_masalah.addItem(item)
        for m in hasil_val.mapel_terpecah:
            item = QListWidgetItem(f"[TERPECAH] {m.kelas} {m.hari}: {m.kode} di baris {m.baris_list}")
            item.setData(Qt.ItemDataRole.UserRole, ("LOMPAT", m.kelas, m.baris_list[0]))
            self.list_masalah.addItem(item)
        for k in hasil_val.kode_tidak_valid:
            item = QListWidgetItem(f"[KODE] {k.kelas} baris {k.baris}: {k.kode} ({k.alasan})")
            item.setData(Qt.ItemDataRole.UserRole, ("LOMPAT", k.kelas, k.baris))
            self.list_masalah.addItem(item)

        # Segarkan daftar perlu pengganti
        self.list_pengganti.clear()
        slot_map = self.jadwal.slot_by_baris()
        for pos, val in sorted(self.jadwal.sel.items()):
            if val is None:
                s = slot_map.get(pos[1])
                teks = f"{pos[0]} — {s.hari if s else ''} jam {s.jam_ke if s else pos[1]}"
                item = QListWidgetItem(teks)
                item.setData(Qt.ItemDataRole.UserRole, pos)
                self.list_pengganti.addItem(item)

        self._perbarui_status_bar(len(hasil_val.bentrok))

    def _segarkan_tab_per_guru(self) -> None:
        self.tbl_per_guru.setRowCount(0)
        if self.jadwal is None:
            self.lbl_info_guru.setText("Belum ada jadwal dimuat.")
            return
        g_no = self.cb_guru_view.currentData()
        if g_no is None:
            return

        info = ringkasan_hari_guru(self.jadwal).get(g_no)
        if info is not None:
            mengajar = ", ".join(info.hari_mengajar) if info.hari_mengajar else "-"
            libur = ", ".join(info.hari_libur) if info.hari_libur else "Tidak ada (mengajar tiap hari)"
            self.lbl_info_guru.setText(
                f"<b>Total:</b> {info.total_jp} JP  |  "
                f"<b>Mengajar:</b> {mengajar}  |  "
                f"<b>Libur/Kosong:</b> {libur}"
            )

        slot_map = self.jadwal.slot_by_baris()
        rows = []
        for (kls, baris), kode in self.jadwal.sel.items():
            parsed = parse_kode_pelajaran(kode)
            if parsed and parsed[1] == g_no:
                s = slot_map.get(baris)
                rows.append((baris, s.hari if s else "", str(s.jam_ke) if s else "", kls, kode))
        rows.sort()
        for _, hari, jam, kls, kode in rows:
            r = self.tbl_per_guru.rowCount()
            self.tbl_per_guru.insertRow(r)
            self.tbl_per_guru.setItem(r, 0, QTableWidgetItem(hari))
            self.tbl_per_guru.setItem(r, 1, QTableWidgetItem(jam))
            self.tbl_per_guru.setItem(r, 2, QTableWidgetItem(kls))
            self.tbl_per_guru.setItem(r, 3, QTableWidgetItem(kode))

    def _segarkan_tab_rekap(self) -> None:
        self.tbl_rekap.setRowCount(0)
        if self.jadwal is None:
            self.lbl_ringkasan_rekap.setText("Belum ada jadwal dimuat.")
            return
        min_jp = self.sp_min_jp.value()
        maks_jp = max(min_jp, self.sp_maks_jp.value())
        daftar = rekap_beban_guru(self.jadwal, target_min_jp=min_jp, target_maks_jp=maks_jp)

        n_ideal = sum(1 for d in daftar if d.status.startswith("Ideal"))
        n_kurang = sum(1 for d in daftar if d.status.startswith("Kurang"))
        n_lebih = sum(1 for d in daftar if d.status.startswith("Berlebih"))
        n_nol = sum(1 for d in daftar if d.total_jp == 0)
        self.lbl_ringkasan_rekap.setText(
            f"<b>Ringkasan:</b> Ideal ({min_jp}-{maks_jp} JP): <b>{n_ideal}</b>  |  "
            f"Kurang: <b>{n_kurang}</b>  |  Berlebih: <b>{n_lebih}</b>  |  "
            f"0 JP: <b>{n_nol}</b>  <i>(klik 2x baris untuk lihat jadwal guru)</i>"
        )

        # Warna status kontras untuk Mode Terang & Mode Gelap
        if self.mode_gelap:
            warna_status = {
                "Ideal": ("#1B4332", "#E8F5E9"),
                "Kurang": ("#5C4300", "#FFF8E1"),
                "Berlebih": ("#6E1B1B", "#FFEBEE"),
                "0 JP": ("#37474F", "#CFD8DC"),
            }
        else:
            warna_status = {
                "Ideal": ("#E8F5E9", "#1B5E20"),
                "Kurang": ("#FFF8E1", "#E65100"),
                "Berlebih": ("#FFEBEE", "#B71C1C"),
                "0 JP": ("#ECEFF1", "#455A64"),
            }

        for d in daftar:
            r = self.tbl_rekap.rowCount()
            self.tbl_rekap.insertRow(r)
            libur_str = "Tidak mengajar" if d.total_jp == 0 else (", ".join(d.hari_libur) if d.hari_libur else "-")
            vals = [
                str(d.guru.nomor),
                d.guru.nama,
                d.guru.mapel_teks,
                str(d.total_jp),
                d.status,
                d.rincian_teks(),
                libur_str,
            ]
            kunci_w = "0 JP" if d.total_jp == 0 else d.status.split()[0]
            bg_hex, fg_hex = warna_status.get(kunci_w, ("#FFFFFF", "#1A1A1A"))
            for c, teks in enumerate(vals):
                item = QTableWidgetItem(teks)
                item.setData(Qt.ItemDataRole.UserRole, d.guru.nomor)
                if c in (0, 3, 4):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if c in (3, 4):
                    item.setBackground(QBrush(QColor(bg_hex)))
                    item.setForeground(QBrush(QColor(fg_hex)))
                self.tbl_rekap.setItem(r, c, item)
        self._filter_tabel_rekap(self.ed_cari_rekap.text())

    def _filter_tabel_rekap(self, teks: str) -> None:
        kata = teks.strip().lower()
        for r in range(self.tbl_rekap.rowCount()):
            if not kata:
                self.tbl_rekap.setRowHidden(r, False)
                continue
            cocok = any(
                (self.tbl_rekap.item(r, c) is not None and kata in self.tbl_rekap.item(r, c).text().lower())
                for c in range(self.tbl_rekap.columnCount())
            )
            self.tbl_rekap.setRowHidden(r, not cocok)

    def _buka_guru_dari_rekap(self, item: QTableWidgetItem) -> None:
        g_no = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(g_no, int):
            idx = self.cb_guru_view.findData(g_no)
            if idx >= 0:
                self.cb_guru_view.setCurrentIndex(idx)
                self.tabs_utama.setCurrentWidget(self._tab_per_guru)

    def _segarkan_tab_ruang(self) -> None:
        self.tbl_ruang.setRowCount(0)
        if self.jadwal is None:
            return
        mode = self.cb_filter_ruang.currentData()
        huruf_target = {"J", "H"} if mode == "ALL" else {str(mode)}
        nama_ruang = {"J": "Lab Komputer", "H": "Olahraga (PJOK)"}
        slot_map = self.jadwal.slot_by_baris()

        baris_data: list[tuple[int, str, str, str, str, str, str, str]] = []
        for (kls, baris), kode in self.jadwal.sel.items():
            parsed = parse_kode_pelajaran(kode)
            if not parsed or parsed[0] not in huruf_target:
                continue
            huruf, g_no = parsed
            s = slot_map.get(baris)
            guru_nama = self.jadwal.guru[g_no].nama if g_no in self.jadwal.guru else f"Guru #{g_no}"
            baris_data.append(
                (
                    baris,
                    nama_ruang.get(huruf, huruf),
                    s.hari if s else "-",
                    str(s.jam_ke) if (s and s.jam_ke is not None) else str(baris),
                    s.waktu if s else "-",
                    kls,
                    kode,
                    guru_nama,
                )
            )
        baris_data.sort(key=lambda x: (x[1], x[0], x[5]))

        for brs, ruang, hari, jam, waktu, kls, kode, guru_nama in baris_data:
            r = self.tbl_ruang.rowCount()
            self.tbl_ruang.insertRow(r)
            for c, teks in enumerate((ruang, hari, jam, waktu, kls, kode, guru_nama)):
                item = QTableWidgetItem(teks)
                item.setData(Qt.ItemDataRole.UserRole, (kls, brs))
                if c in (1, 2, 3, 4, 5):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tbl_ruang.setItem(r, c, item)
        self._filter_tabel_ruang(self.ed_cari_ruang.text())

    def _filter_tabel_ruang(self, teks: str) -> None:
        kata = teks.strip().lower()
        for r in range(self.tbl_ruang.rowCount()):
            if not kata:
                self.tbl_ruang.setRowHidden(r, False)
                continue
            cocok = any(
                (self.tbl_ruang.item(r, c) is not None and kata in self.tbl_ruang.item(r, c).text().lower())
                for c in range(self.tbl_ruang.columnCount())
            )
            self.tbl_ruang.setRowHidden(r, not cocok)

    def _lompat_dari_ruang(self, item: QTableWidgetItem) -> None:
        pos = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(pos, tuple):
            self._lompat_ke_sel(pos[0], pos[1])

    def _format_kode_dan_guru(self, kode: str | None) -> str:
        if not kode:
            return "(kosong)"
        if self.jadwal is None:
            return kode
        parsed = parse_kode_pelajaran(kode)
        if not parsed:
            return kode
        g = self.jadwal.guru.get(parsed[1])
        return f"{kode} — {g.nama}" if g else kode

    def _segarkan_tab_perubahan(self, sel_berubah_peta: dict[tuple[str, int], str | None]) -> None:
        self.tbl_perubahan.setRowCount(0)
        if self.jadwal is None or not sel_berubah_peta:
            self.lbl_info_perubahan.setText("Belum ada perubahan jadwal dari kondisi awal.")
            return
        kelas_set = {kls for (kls, _) in sel_berubah_peta}
        self.lbl_info_perubahan.setText(
            f"<b>{len(sel_berubah_peta)} sel berubah di {len(kelas_set)} kelas</b> "
            "(ditandai ikon 🔄 di grid; klik 2x baris untuk melompat ke sel)."
        )
        slot_map = self.jadwal.slot_by_baris()
        for (kls, baris), kode_lama in sorted(sel_berubah_peta.items()):
            s = slot_map.get(baris)
            hari = s.hari if s else "-"
            jam = str(s.jam_ke) if (s and s.jam_ke is not None) else str(baris)
            kode_baru = self.jadwal.sel.get((kls, baris))
            r = self.tbl_perubahan.rowCount()
            self.tbl_perubahan.insertRow(r)
            vals = [
                kls,
                hari,
                jam,
                self._format_kode_dan_guru(kode_lama),
                self._format_kode_dan_guru(kode_baru),
            ]
            for c, teks in enumerate(vals):
                item = QTableWidgetItem(teks)
                item.setData(Qt.ItemDataRole.UserRole, (kls, baris))
                if c in (0, 1, 2):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tbl_perubahan.setItem(r, c, item)

    def _reset_tanda_perubahan(self) -> None:
        if self.jadwal is None:
            return
        self.jadwal_awal = deepcopy(self.jadwal)
        self.segarkan_tampilan()

    def _perbarui_status_bar(self, jumlah_bentrok: int = 0) -> None:
        if self.jadwal is None:
            self.statusBar().showMessage("Belum ada jadwal dimuat. Klik 'Impor Excel' untuk memulai.")
            return
        berubah = 0
        if self.jadwal_awal is not None:
            berubah = sum(1 for k, v in self.jadwal.sel.items() if self.jadwal_awal.sel.get(k) != v)
        self.statusBar().showMessage(
            f"Guru: {len(self.jadwal.guru)} | Kelas: {len(self.jadwal.kelas)} | "
            f"Bentrok: {jumlah_bentrok} | Sel berubah: {berubah}"
        )

    def _lompat_ke_sel(self, kelas_kode: str, baris: int) -> None:
        if self.jadwal is None:
            return
        kmap = self.jadwal.kelas_by_kode()
        if kelas_kode not in kmap:
            return
        sh = kmap[kelas_kode].sheet
        grid = self._grids.get(sh)
        if grid is not None:
            self.tabs_utama.setCurrentWidget(grid)
            grid.lompat_ke_sel(kelas_kode, baris)

    def _lompat_dari_masalah(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(data, tuple) or not data:
            return
        if data[0] == "LOMPAT":
            self._lompat_ke_sel(data[1], data[2])
        elif data[0] == "SARAN":
            self._lompat_ke_sel(data[1], data[3])

    def _terapkan_saran_dari_masalah(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(data, tuple) or not data or data[0] != "SARAN":
            return
        _, kelas_kode, baris_asal, baris_tujuan = data
        self._tukar_sel_manual(kelas_kode, baris_asal, kelas_kode, baris_tujuan)

    def _lompat_dari_pengganti(self, item: QListWidgetItem) -> None:
        pos = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(pos, tuple):
            self._lompat_ke_sel(pos[0], pos[1])

    def _sel_terkunci_aktif(self) -> set[tuple[str, int]]:
        if self.jadwal is None:
            return set()
        mode = self.lock_panel.mode_kunci()
        if mode == ModeKunci.BEBAS:
            return set()
        if mode == ModeKunci.KUNCI_SEMUA:
            return set(self.jadwal.sel.keys())
        sel_terkunci, _ = kumpulkan_sel_terkunci(self.jadwal, self.jadwal.kunci)
        return sel_terkunci

    def _tukar_sel_manual(self, k1: str, b1: int, k2: str, b2: int) -> None:
        if self.jadwal is None:
            return
        terkunci = self._sel_terkunci_aktif()
        if (k1, b1) in terkunci or (k2, b2) in terkunci:
            QMessageBox.warning(
                self,
                "Sel Terkunci",
                "Sel yang dikunci tidak dapat ditukar. Buka kunci terlebih dahulu jika ingin mengubahnya.",
            )
            return
        self._simpan_undo()
        self.jadwal.sel[(k1, b1)], self.jadwal.sel[(k2, b2)] = (
            self.jadwal.sel[(k2, b2)],
            self.jadwal.sel[(k1, b1)],
        )
        self.segarkan_tampilan()

    def _toggle_kunci_sel(self, kelas_kode: str, baris: int) -> None:
        if self.jadwal is None:
            return
        pos = (kelas_kode, baris)
        for idx, k in enumerate(self.jadwal.kunci):
            if k.jenis == JenisKunci.SEL and tuple(k.target) == pos:
                self.jadwal.kunci.pop(idx)
                self.segarkan_tampilan()
                return
        self.jadwal.kunci.append(Kunci(JenisKunci.SEL, pos, aktif=True))
        self.segarkan_tampilan()

    def _kosongkan_sel(self, kelas_kode: str, baris: int) -> None:
        if self.jadwal is None:
            return
        if (kelas_kode, baris) in self._sel_terkunci_aktif():
            QMessageBox.warning(
                self,
                "Sel Terkunci",
                "Sel yang dikunci tidak dapat dikosongkan. Buka kunci terlebih dahulu.",
            )
            return
        self._simpan_undo()
        self.jadwal.sel[(kelas_kode, baris)] = None
        self._sel_pengganti.add((kelas_kode, baris))
        self.segarkan_tampilan()

    def _edit_sel_manual(self, kelas_kode: str, baris: int) -> None:
        if self.jadwal is None:
            return
        if (kelas_kode, baris) in self._sel_terkunci_aktif():
            QMessageBox.warning(
                self,
                "Sel Terkunci",
                "Sel yang dikunci tidak dapat diubah. Buka kunci terlebih dahulu.",
            )
            return
        if not self.jadwal.guru:
            QMessageBox.information(
                self,
                "Belum Ada Guru",
                "Tambahkan guru terlebih dahulu di panel kanan (tab Guru) sebelum mengisi sel jadwal.",
            )
            return
        dlg = EditSelDialog(self.jadwal, kelas_kode, baris, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._simpan_undo()
            kode_baru = dlg.kode_terpilih()
            self.jadwal.sel[(kelas_kode, baris)] = kode_baru
            if kode_baru is not None:
                self._sel_pengganti.discard((kelas_kode, baris))
            self.segarkan_tampilan()

    def _uji_tukar_dari_sel(self, kelas_kode: str, baris: int) -> None:
        if self.jadwal is None:
            return
        baris_tujuan, ok = QInputDialog.getInt(
            self,
            "Uji Tukar (What-If)",
            f"Tukar sel {kelas_kode} baris {baris} dengan baris berapa di kelas {kelas_kode}?",
            value=baris,
            minValue=1,
            maxValue=100,
        )
        if not ok or (kelas_kode, baris_tujuan) not in self.jadwal.sel:
            return
        hasil = uji_tukar(self.jadwal, BlokSel(kelas_kode, (baris,)), BlokSel(kelas_kode, (baris_tujuan,)))
        if not hasil.berhasil_diselesaikan or hasil.jadwal_hasil is None:
            QMessageBox.warning(self, "Uji Tukar Gagal", "\n".join(hasil.penjelasan))
            return
        sel_berubah = [
            (k, b, self.jadwal.sel[(k, b)], hasil.jadwal_hasil.sel[(k, b)])
            for (k, b) in self.jadwal.sel
            if self.jadwal.sel[(k, b)] != hasil.jadwal_hasil.sel[(k, b)]
        ]
        catatan = "Aman (tukar langsung)." if hasil.aman else "Bentrok diselesaikan dengan tukar tambahan."
        dlg = PreviewDialog(self.jadwal, sel_berubah, catatan=catatan, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._simpan_undo()
            self.jadwal = hasil.jadwal_hasil
            self.segarkan_tampilan()

    def _setelah_perubahan_guru(self, butuh_pengganti: list) -> None:
        for item in butuh_pengganti:
            self._sel_pengganti.add((item.kelas, item.baris))
        self.segarkan_tampilan()

    def aksi_jadwal_baru(self) -> None:
        dlg = NewScheduleDialog(parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        jadwal = buat_jadwal_kosong(
            jumlah_kls7=dlg.sp_kls7.value(),
            jumlah_kls8=dlg.sp_kls8.value(),
            jumlah_kls9=dlg.sp_kls9.value(),
        )
        self.muat_jadwal_objek(jadwal, reset_riwayat=True)
        self.statusBar().showMessage(
            "Jadwal baru dibuat. Tambah guru di panel kanan lalu klik 2x pada sel untuk mengisi."
        )

    def aksi_impor_excel(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Impor File Jadwal Excel", "", "Excel Files (*.xlsx)")
        if not path:
            return
        try:
            jadwal = baca_excel(path)
            self.muat_jadwal_objek(jadwal, reset_riwayat=True)
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Impor Excel", str(exc))

    def aksi_buka_proyek(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Buka Proyek Jadwal", "", "Proyek Jadwal (*.jadwal.json *.json)")
        if not path:
            return
        try:
            jadwal = muat_proyek(path)
            self.muat_jadwal_objek(jadwal, reset_riwayat=True)
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Buka Proyek", str(exc))

    def aksi_simpan_proyek(self) -> None:
        if self.jadwal is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Simpan Proyek Jadwal", "proyek.jadwal.json", "Proyek Jadwal (*.jadwal.json)")
        if not path:
            return
        simpan_proyek(self.jadwal, path)
        self.statusBar().showMessage(f"Proyek disimpan ke {path}")

    def aksi_riwayat_versi(self) -> None:
        dlg = HistoryDialog(self.riwayat, self.jadwal, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.jadwal_dipilih is not None:
            self._simpan_undo()
            self.muat_jadwal_objek(dlg.jadwal_dipilih, reset_riwayat=False)
            self.statusBar().showMessage(f"Berhasil mengembalikan jadwal versi {self.jadwal.versi}.")

    def aksi_ekspor_excel(self) -> None:
        if self.jadwal is None:
            return
        if self.jadwal.sumber_file:
            default_dst = str(default_output_path(self.jadwal.sumber_file))
        else:
            default_dst = "jadwal_baru.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, "Ekspor ke Excel", default_dst, "Excel Files (*.xlsx)")
        if not path:
            return
        try:
            if self.jadwal.sumber_file:
                tulis_excel(self.jadwal, output_path=path, sorot_sel=self._sel_pengganti)
            else:
                ekspor_excel_baru(self.jadwal, output_path=path)
            QMessageBox.information(self, "Ekspor Berhasil", f"Jadwal berhasil diekspor ke:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Ekspor", str(exc))

    def aksi_undo(self) -> None:
        if not self._undo_stack or self.jadwal is None:
            return
        self._redo_stack.append(deepcopy(self.jadwal))
        self.jadwal = self._undo_stack.pop()
        self.segarkan_tampilan()

    def aksi_redo(self) -> None:
        if not self._redo_stack or self.jadwal is None:
            return
        self._undo_stack.append(deepcopy(self.jadwal))
        self.jadwal = self._redo_stack.pop()
        self.segarkan_tampilan()

    def aksi_ekspor_pdf_induk(self) -> None:
        if self.jadwal is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Ekspor PDF Jadwal Induk", "jadwal_induk.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        ekspor_pdf_jadwal_induk(self.jadwal, path)
        QMessageBox.information(self, "Ekspor PDF Berhasil", f"PDF Jadwal Induk disimpan ke:\n{path}")

    def aksi_ekspor_pdf_kelas(self) -> None:
        if self.jadwal is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Ekspor PDF Per Kelas", "jadwal_per_kelas.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        ekspor_pdf_per_kelas(self.jadwal, path)
        QMessageBox.information(self, "Ekspor PDF Berhasil", f"PDF per kelas disimpan ke:\n{path}")

    def aksi_ekspor_pdf_guru(self) -> None:
        if self.jadwal is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Ekspor PDF Per Guru", "jadwal_per_guru.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        ekspor_pdf_per_guru(self.jadwal, path)
        QMessageBox.information(self, "Ekspor PDF Berhasil", f"PDF per guru disimpan ke:\n{path}")

    def terapkan_tema(self, mode_gelap: bool) -> None:
        self.mode_gelap = mode_gelap
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(stylesheet_aktif(mode_gelap))
        self.act_tema.setText("Mode Terang" if mode_gelap else "Mode Gelap")
        self.segarkan_tampilan()

    def _cari_di_jadwal(self, teks: str) -> None:
        kata = teks.strip().lower()
        self._hasil_cari = []
        self._indeks_cari = -1
        if self.jadwal is not None and kata:
            for (kls, baris), kode in sorted(self.jadwal.sel.items()):
                if not kode:
                    continue
                cocok = kata in kode.lower() or kata in kls.lower()
                if not cocok:
                    parsed = parse_kode_pelajaran(kode)
                    if parsed:
                        huruf, g_no = parsed
                        g = self.jadwal.guru.get(g_no)
                        m = self.jadwal.mapel.get(huruf)
                        if g and (kata in g.nama.lower() or kata in g.mapel_teks.lower()):
                            cocok = True
                        elif m and kata in m.nama.lower():
                            cocok = True
                if cocok:
                    self._hasil_cari.append((kls, baris))
        self.segarkan_tampilan()
        if kata:
            self.statusBar().showMessage(f"Pencarian '{teks.strip()}': ditemukan {len(self._hasil_cari)} sel (tekan Enter untuk lompat).")

    def _lompat_hasil_cari_berikutnya(self) -> None:
        if not self._hasil_cari:
            return
        self._indeks_cari = (self._indeks_cari + 1) % len(self._hasil_cari)
        kls, baris = self._hasil_cari[self._indeks_cari]
        self._lompat_ke_sel(kls, baris)
        self.statusBar().showMessage(
            f"Hasil {self._indeks_cari + 1}/{len(self._hasil_cari)}: {kls} (baris {baris})"
        )

    def aksi_toggle_tema(self) -> None:
        self.terapkan_tema(not self.mode_gelap)

    def aksi_toggle_detail_sel(self) -> None:
        self.tampilkan_detail_sel = not self.tampilkan_detail_sel
        self.act_detail_sel.setText("Mode Ringkas" if self.tampilkan_detail_sel else "Mode Detail")
        self.segarkan_tampilan()

    def aksi_petunjuk(self) -> None:
        dlg = HelpDialog(parent=self)
        dlg.exec()

    def aksi_pengaturan_bobot(self) -> None:
        dlg = SettingsDialog(self.opsi_solver, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            dlg.terapkan_ke(self.opsi_solver)
            self.segarkan_tampilan()
            self.statusBar().showMessage(
                f"Pengaturan diperbarui: tetap={self.opsi_solver.bobot_tetap}, "
                f"pindah_hari={self.opsi_solver.bobot_pindah_hari}, "
                f"ruang={self.opsi_solver.batas_ruang_mapel or 'bebas'}"
            )

    def aksi_request_libur_guru(self, guru_no_awal: int = 0) -> None:
        if self.jadwal is None:
            return
        dlg = RequestLiburDialog(self.jadwal, guru_awal=(guru_no_awal or None), parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        guru_no = dlg.guru_terpilih()
        hari_list = dlg.hari_terpilih()
        if not hari_list:
            QMessageBox.information(self, "Pilih Hari", "Centang minimal satu hari yang ingin dikosongkan.")
            return

        opsi = deepcopy(self.opsi_solver)
        opsi.mode_kunci = self.lock_panel.mode_kunci()
        hasil = proses_request_libur_guru(self.jadwal, guru_no, hari_list, opsi_dasar=opsi, batas_waktu=30.0)
        if not hasil.berhasil or hasil.jadwal_baru is None:
            QMessageBox.warning(
                self,
                "Tidak Dapat Mengosongkan Hari",
                "\n".join(hasil.penjelasan) or "Tidak ditemukan solusi bebas bentrok.",
            )
            return

        nama_guru = hasil.guru.nama if hasil.guru else f"Guru #{guru_no}"
        saran_html = "<br>".join(f"• {s}" for s in hasil.saran_hari_tujuan)
        catatan = (
            f"<b>Request Libur:</b> {nama_guru} kosong di hari {', '.join(hasil.hari_libur)}<br>"
            f"<b>Saran pemindahan:</b><br>{saran_html}"
        )
        if not hasil.sel_berubah:
            QMessageBox.information(self, "Sudah Kosong", catatan)
            return

        preview = PreviewDialog(self.jadwal, hasil.sel_berubah, catatan=catatan, parent=self)
        if preview.exec() == QDialog.DialogCode.Accepted:
            self._simpan_undo()
            # Simpan juga aturan hari tidak tersedia agar tetap dipatuhi saat Susun Otomatis nanti
            baris_libur = {
                s.baris for s in self.jadwal.slots if s.bisa_diisi and s.hari.upper() in set(hasil.hari_libur)
            }
            self.opsi_solver.guru_tidak_tersedia.setdefault(guru_no, set()).update(baris_libur)
            self.jadwal = hasil.jadwal_baru
            self.jadwal.versi += 1
            self.riwayat.simpan_versi(self.jadwal, label=f"libur_guru_{guru_no}")
            self.segarkan_tampilan()

    def aksi_susun_otomatis(self) -> None:
        if self.jadwal is None:
            return
        opsi = deepcopy(self.opsi_solver)
        opsi.mode_kunci = self.lock_panel.mode_kunci()
        self._worker = SolverWorker(self.jadwal, opsi, parent=self)
        self._worker.selesai.connect(self._setelah_solver_selesai)

        self._progress = QProgressDialog("Menyusun jadwal otomatis...", "Batal", 0, 0, self)
        self._progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._progress.canceled.connect(self._worker.batalkan)
        self._progress.show()
        self._worker.start()

    def _setelah_solver_selesai(self, hasil: HasilSolver) -> None:
        if self._progress is not None:
            self._progress.close()
            self._progress = None
        if self.jadwal is None:
            return
        if not hasil.berhasil or hasil.jadwal_baru is None:
            QMessageBox.warning(
                self,
                "Tidak Ada Solusi",
                "\n".join(hasil.penjelasan_infeasible) or "Solver tidak menemukan solusi.",
            )
            return
        if not hasil.sel_berubah:
            QMessageBox.information(self, "Tidak Ada Perubahan", f"Status: {hasil.status}. Tidak ada sel yang berubah.")
            return
        catatan = (
            "Peringatan: aturan kontigu dilonggarkan karena terlalu ketat."
            if hasil.kontigu_dilonggarkan
            else f"Status: {hasil.status} ({hasil.durasi_detik:.2f} detik)"
        )
        dlg = PreviewDialog(self.jadwal, hasil.sel_berubah, catatan=catatan, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._simpan_undo()
            self.jadwal = hasil.jadwal_baru
            self.jadwal.versi += 1
            self.riwayat.simpan_versi(self.jadwal, label="susun_otomatis")
            self.segarkan_tampilan()
