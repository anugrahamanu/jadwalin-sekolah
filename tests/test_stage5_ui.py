"""Pengujian Tahap 5: Verifikasi antarmuka PySide6 (grid, kunci, pratinjau, undo/redo) secara headless."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from core.excel_io import baca_excel
from ui.main_window import MainWindow
from ui.preview_dialog import PreviewDialog

FIXTURE = Path(__file__).parent / "fixtures" / "JADWAL_PELAJARANSMT_TP_2026-2027_FIX.xlsx"


def _get_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_ui_muat_jadwal_tabs_dan_undo_redo() -> None:
    _get_app()
    win = MainWindow()
    jadwal = baca_excel(FIXTURE)
    win.muat_jadwal_objek(jadwal)

    # 3 tab kelas + Per Guru + Rekap Beban Guru + Lab & Olahraga + Perubahan + Bentrok & Masalah = 8 tab
    assert win.tabs_utama.count() == 8
    assert win.tbl_rekap.rowCount() == 41
    assert win.tbl_ruang.rowCount() > 0
    assert win.tbl_perubahan.rowCount() == 0
    assert win.teacher_panel.table.rowCount() == 41
    assert win.list_masalah.count() == 0

    # Uji tukar manual + Undo + Redo
    kode_a = win.jadwal.sel[("VII.A", 7)]
    kode_b = win.jadwal.sel[("VII.A", 9)]
    win._tukar_sel_manual("VII.A", 7, "VII.A", 9)
    assert win.jadwal.sel[("VII.A", 7)] == kode_b
    assert win.jadwal.sel[("VII.A", 9)] == kode_a

    win.aksi_undo()
    assert win.jadwal.sel[("VII.A", 7)] == kode_a
    assert win.jadwal.sel[("VII.A", 9)] == kode_b

    win.aksi_redo()
    assert win.jadwal.sel[("VII.A", 7)] == kode_b
    # Sel yang berubah harus ditandai 🔄 di grid dan tercatat di tab Perubahan
    assert win.tbl_perubahan.rowCount() == 2
    grid7_cek = win._grids["KLS 7 "]
    assert "🔄" in grid7_cek.item(1, 3).text()
    assert "Sebelum:" in grid7_cek.item(1, 3).toolTip()
    win._reset_tanda_perubahan()
    assert win.tbl_perubahan.rowCount() == 0

    # Uji toggle kunci sel & proteksi edit manual pada sel terkunci
    win._toggle_kunci_sel("VII.A", 7)
    assert len(win.jadwal.kunci) == 1
    assert ("VII.A", 7) in win._sel_terkunci_aktif()
    assert "Terkunci: 1 sel" in win.lock_panel.lbl_info.text()
    win._toggle_kunci_sel("VII.A", 7)
    assert len(win.jadwal.kunci) == 0

    # Uji kunci kelas huruf kecil lewat LockPanel
    win.lock_panel.cb_jenis.setCurrentIndex(1)  # Kelas
    win.lock_panel.ed_target.setText("vii.a")
    win.lock_panel._tambah_kunci()
    assert len(win._sel_terkunci_aktif()) == 41
    win.lock_panel._hapus_semua()
    assert len(win._sel_terkunci_aktif()) == 0

    # Uji dialog pratinjau
    dlg = PreviewDialog(jadwal, [("VII.A", 7, kode_a, kode_b)])
    assert dlg.windowTitle() == "Pratinjau Perubahan Jadwal"
    dlg.close()

    # Uji Mode Terang & Mode Gelap: warna teks dan latar harus kontras
    grid7 = win._grids["KLS 7 "]
    win.terapkan_tema(False)  # Mode Terang
    item_terang = grid7.item(1, 3)  # VII.A jam 1
    assert item_terang.foreground().color().name().lower() == "#1a1a1a"
    assert win.act_tema.text() == "Mode Gelap"

    win.aksi_toggle_tema()  # Mode Gelap
    item_gelap = grid7.item(1, 3)
    assert item_gelap.foreground().color().name().lower() == "#f5f5f5"
    assert win.act_tema.text() == "Mode Terang"

    # Uji pencarian di panel Guru & pencarian global di jadwal
    win.teacher_panel.ed_cari.setText("Anugrah")
    visible_rows = [
        r for r in range(win.teacher_panel.table.rowCount())
        if not win.teacher_panel.table.isRowHidden(r)
    ]
    assert len(visible_rows) == 1
    win.teacher_panel.ed_cari.clear()

    win.ed_cari_jadwal.setText("Anugrah")
    assert len(win._hasil_cari) > 0
    win._lompat_hasil_cari_berikutnya()
    win.ed_cari_jadwal.clear()
    assert len(win._hasil_cari) == 0

    win.close()
