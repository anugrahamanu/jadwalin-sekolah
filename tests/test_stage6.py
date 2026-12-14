"""Pengujian Tahap 6: Ekspor PDF per kelas/guru, riwayat versi, dan pengaturan bobot."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from core.excel_io import baca_excel
from core.history import RiwayatVersi
from core.models import JenisKunci, Kunci
from core.pdf_export import ekspor_pdf_jadwal_induk, ekspor_pdf_per_guru, ekspor_pdf_per_kelas
from core.solver import OpsiSolver
from ui.settings_dialog import SettingsDialog

FIXTURE = Path(__file__).parent / "fixtures" / "JADWAL_PELAJARANSMT_TP_2026-2027_FIX.xlsx"


def test_ekspor_pdf_per_kelas_dan_per_guru(tmp_path: Path) -> None:
    jadwal = baca_excel(FIXTURE)

    pdf_kelas = ekspor_pdf_per_kelas(jadwal, tmp_path / "jadwal_kelas.pdf")
    assert pdf_kelas.exists()
    data_k = pdf_kelas.read_bytes()
    assert data_k.startswith(b"%PDF-")
    assert len(data_k) > 5_000

    pdf_guru = ekspor_pdf_per_guru(jadwal, tmp_path / "jadwal_guru.pdf")
    assert pdf_guru.exists()
    data_g = pdf_guru.read_bytes()
    assert data_g.startswith(b"%PDF-")
    assert len(data_g) > 5_000

    pdf_induk = ekspor_pdf_jadwal_induk(jadwal, tmp_path / "jadwal_induk.pdf")
    assert pdf_induk.exists()
    data_i = pdf_induk.read_bytes()
    assert data_i.startswith(b"%PDF-")
    assert len(data_i) > 5_000


def test_riwayat_versi_simpan_dan_muat(tmp_path: Path) -> None:
    jadwal = baca_excel(FIXTURE)
    jadwal.kunci.append(Kunci(JenisKunci.GURU, [1, 2, 3]))
    riwayat = RiwayatVersi(tmp_path / "riwayat")

    p1 = riwayat.simpan_versi(jadwal, label="awal")
    jadwal.versi += 1
    p2 = riwayat.simpan_versi(jadwal, label="revisi")

    daftar = riwayat.daftar_versi()
    assert len(daftar) == 2
    assert p1 in daftar and p2 in daftar

    loaded = riwayat.muat_versi(p2)
    assert loaded.versi == 2
    assert loaded.sel == jadwal.sel
    assert len(loaded.kunci) == 1
    assert loaded.kunci[0].target == [1, 2, 3]


def test_dialog_pengaturan_bobot() -> None:
    app = QApplication.instance() or QApplication([])
    opsi = OpsiSolver()
    dlg = SettingsDialog(opsi)
    dlg.sp_tetap.setValue(20)
    dlg.sp_pindah.setValue(-12)
    dlg.sp_waktu.setValue(90)
    dlg.sp_maks_jp.setValue(6)
    dlg.sp_lab_j.setValue(2)
    dlg.sp_lap_h.setValue(2)
    dlg.terapkan_ke(opsi)

    assert opsi.bobot_tetap == 20
    assert opsi.bobot_pindah_hari == -12
    assert opsi.batas_waktu == 90.0
    assert opsi.maks_jp_per_hari_default == 6
    assert opsi.batas_ruang_mapel == {"J": 2, "H": 2}
    dlg.close()


def test_batas_ruang_fasilitas_bersama() -> None:
    """Deteksi bentrok ruang Lab Informatika (J) saat batas=1 terlampaui."""
    from core.validator import validasi_jadwal

    jadwal = baca_excel(FIXTURE)
    # Cek dengan batas J=1: jika ada slot dengan >=2 kelas Informatika bersamaan, harus terdeteksi
    val = validasi_jadwal(jadwal, batas_ruang_mapel={"J": 1})
    assert len(val.bentrok_ruang) >= 1
    assert all(br.mapel_huruf == "J" and len(br.kelas_list) > 1 for br in val.bentrok_ruang)


def test_dialog_riwayat_versi_restore(tmp_path: Path) -> None:
    """Pastikan HistoryDialog menampilkan daftar versi dan bisa memilih versi untuk di-restore."""
    from ui.history_dialog import HistoryDialog

    app = QApplication.instance() or QApplication([])
    jadwal = baca_excel(FIXTURE)
    riwayat = RiwayatVersi(tmp_path / "riwayat")
    riwayat.simpan_versi(jadwal, label="awal")

    dlg = HistoryDialog(riwayat, jadwal)
    assert dlg.list_versi.count() == 1
    dlg._aksi_restore()
    assert dlg.jadwal_dipilih is not None
    assert dlg.jadwal_dipilih.sel == jadwal.sel
    dlg.close()
