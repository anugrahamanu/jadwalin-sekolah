"""Pengujian Tahap 3: Solver CP-SAT, Mode Kunci, Kontigu, Performa, dan Penjelasan INFEASIBLE (Uji 4, 5, 7, 8)."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from core.excel_io import baca_excel
from core.models import JenisKunci, Kunci, parse_kode_pelajaran
from core.solver import ModeKunci, OpsiSolver, susun_jadwal

FIXTURE = Path(__file__).parent / "fixtures" / "JADWAL_PELAJARANSMT_TP_2026-2027_FIX.xlsx"


def test_uji4_mode_kunci_semua_identik() -> None:
    """Uji 4: Solver mode kunci semua -> hasil identik dengan masukan."""
    jadwal = baca_excel(FIXTURE)
    hasil = susun_jadwal(jadwal, OpsiSolver(mode_kunci=ModeKunci.KUNCI_SEMUA))
    assert hasil.berhasil
    assert hasil.status == "KUNCI_SEMUA"
    assert hasil.sel_berubah == []
    assert hasil.jadwal_baru is not None
    assert hasil.jadwal_baru.sel == jadwal.sel


def test_uji5_dan_uji7_kunci_guru_tertentu_selesaikan_bentrok_dan_kontigu() -> None:
    """Uji 5 & 7: Kunci guru 1..16 tidak berubah, bentrok terselesaikan, dan tidak ada mapel terpecah."""
    jadwal = baca_excel(FIXTURE)
    # Suntikkan bentrok Ibu Marlena (#32) di Rabu jam 7 (baris 36) pada VII.A dan VIII.B
    # (tukar VII.A baris 36 dengan VII.B baris 36, lalu pasang J.32 di VIII.B baris 36)
    jadwal.sel[("VII.A", 36)] = "J.32"
    jadwal.sel[("VII.B", 36)] = "F.34"
    # Buat bentrok di VIII.B baris 36 (tukar dengan VIII.B baris 35 yang semula J.32)
    jadwal.sel[("VIII.B", 35)] = "E.30"
    jadwal.sel[("VIII.B", 36)] = "J.32"

    # Kunci guru nomor 1..16
    jadwal.kunci = [Kunci(JenisKunci.GURU, list(range(1, 17)))]
    sel_guru_terkunci = {
        pos: kode
        for pos, kode in jadwal.sel.items()
        if kode and parse_kode_pelajaran(kode)[1] in range(1, 17)
    }

    hasil = susun_jadwal(jadwal, OpsiSolver(mode_kunci=ModeKunci.KUNCI_SEBAGIAN, batas_waktu=30.0))
    assert hasil.berhasil, f"Solver gagal: {hasil.penjelasan_infeasible}"
    assert hasil.jadwal_baru is not None
    assert hasil.validasi is not None
    # Tanpa bentrok
    assert hasil.validasi.bentrok == []
    # JP tidak berubah
    assert hasil.validasi.selisih_jp == []
    # Uji 7: tidak ada mapel terpecah dalam satu hari
    assert not hasil.kontigu_dilonggarkan
    assert hasil.validasi.mapel_terpecah == []

    # Sel guru terkunci 1..16 tidak berubah
    for pos, kode_awal in sel_guru_terkunci.items():
        assert hasil.jadwal_baru.sel[pos] == kode_awal


def test_uji8_waktu_solver_seluruh_sekolah_dibawah_60_detik() -> None:
    """Uji 8: Solver untuk seluruh sekolah (18 kelas, mode bebas) selesai < 60 detik."""
    jadwal = baca_excel(FIXTURE)
    # Suntikkan 1 bentrok agar solver benar-benar bekerja mencari solusi
    jadwal.sel[("VII.A", 36)] = "J.32"
    jadwal.sel[("VII.B", 36)] = "F.34"
    jadwal.sel[("VIII.B", 35)] = "E.30"
    jadwal.sel[("VIII.B", 36)] = "J.32"

    hasil = susun_jadwal(jadwal, OpsiSolver(mode_kunci=ModeKunci.BEBAS, batas_waktu=60.0))
    assert hasil.berhasil
    assert hasil.durasi_detik < 60.0
    assert hasil.validasi is not None
    assert hasil.validasi.bentrok == []
    assert hasil.validasi.mapel_terpecah == []


def test_penjelasan_infeasible_dengan_assumptions() -> None:
    """Jika dua kunci saling bertentangan (bentrok guru yang sama dikunci di dua kelas), jelaskan kuncinya."""
    jadwal = baca_excel(FIXTURE)
    # Buat bentrok guru #32 pada baris 36 di VII.A dan VIII.B, lalu kunci kedua sel tersebut
    jadwal.sel[("VII.A", 36)] = "J.32"
    jadwal.sel[("VII.B", 36)] = "F.34"
    jadwal.sel[("VIII.B", 35)] = "E.30"
    jadwal.sel[("VIII.B", 36)] = "J.32"

    jadwal.kunci = [
        Kunci(JenisKunci.SEL, ("VII.A", 36)),
        Kunci(JenisKunci.SEL, ("VIII.B", 36)),
    ]

    hasil = susun_jadwal(jadwal, OpsiSolver(mode_kunci=ModeKunci.KUNCI_SEBAGIAN, batas_waktu=15.0))
    assert not hasil.berhasil
    assert hasil.status == "INFEASIBLE"
    assert len(hasil.penjelasan_infeasible) >= 1
    teks = " ".join(hasil.penjelasan_infeasible)
    assert "VII.A" in teks and "VIII.B" in teks
