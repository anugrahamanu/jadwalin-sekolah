"""Pengujian Tahap 4: Uji tukar / what-if (Uji 6)."""
from __future__ import annotations

from pathlib import Path

from core.excel_io import baca_excel
from core.validator import validasi_jadwal
from core.whatif import BlokSel, proses_request_libur_guru, uji_tukar

FIXTURE = Path(__file__).parent / "fixtures" / "JADWAL_PELAJARANSMT_TP_2026-2027_FIX.xlsx"


def test_uji6_tukar_aman_langsung() -> None:
    """Tukar Rabu jam 7-8 IX.B (E.31) dengan Rabu jam 1-2 IX.B (C.14) pada fixture bersih -> aman."""
    jadwal = baca_excel(FIXTURE)
    blok_a = BlokSel("IX.B", (36, 37))  # Rabu jam 7-8 (E.31)
    blok_b = BlokSel("IX.B", (28, 29))  # Rabu jam 1-2 (C.14)

    hasil = uji_tukar(jadwal, blok_a, blok_b)
    assert hasil.aman is True
    assert hasil.berhasil_diselesaikan is True
    assert hasil.bentrok_awal == []
    assert hasil.langkah_tambahan == []
    assert hasil.jadwal_hasil is not None
    assert hasil.jadwal_hasil.sel[("IX.B", 36)] == "C.14"
    assert hasil.jadwal_hasil.sel[("IX.B", 37)] == "C.14"
    assert hasil.jadwal_hasil.sel[("IX.B", 28)] == "E.31"
    assert hasil.jadwal_hasil.sel[("IX.B", 29)] == "E.31"


def test_uji6_tukar_bentrok_rabu_jam8_ixd_dan_solusi_minimal() -> None:
    """
    Uji 6: Tukar Rabu jam 7-8 IX.B (E.31) dengan Rabu jam 1-2 IX.B (C.14) ketika
    guru #14 (Satrio) juga mengajar IX.D di Rabu jam 8 (baris 37).
    Harus terdeteksi bentrok di Rabu jam 8 (IX.B & IX.D), lalu solver menemukan solusi valid
    dengan kedua blok tetap di posisi baru dan sedikit sel berubah.
    """
    jadwal = baca_excel(FIXTURE)
    # Tempatkan C.14 di IX.D Rabu jam 8 (baris 37) agar tukar memicu bentrok persis seperti Uji 6
    jadwal.sel[("IX.D", 37)] = "C.14"

    blok_a = BlokSel("IX.B", (36, 37))  # Rabu jam 7-8 (E.31)
    blok_b = BlokSel("IX.B", (28, 29))  # Rabu jam 1-2 (C.14)

    hasil = uji_tukar(jadwal, blok_a, blok_b, batas_waktu=30.0)
    assert hasil.aman is False
    assert len(hasil.bentrok_awal) == 1
    b = hasil.bentrok_awal[0]
    assert b.guru_no == 14
    assert b.hari == "RABU"
    assert b.jam_ke == 8
    assert b.baris == 37
    assert set(b.kelas_bentrok) == {"IX.B", "IX.D"}

    assert hasil.berhasil_diselesaikan is True
    assert hasil.jadwal_hasil is not None
    assert len(hasil.langkah_tambahan) >= 1
    # Sedikit sel berubah (bukan acak-acakan seluruh sekolah)
    assert len(hasil.langkah_tambahan) <= 10

    # Kedua blok yang ditukar harus tetap pada posisi barunya
    assert hasil.jadwal_hasil.sel[("IX.B", 36)] == "C.14"
    assert hasil.jadwal_hasil.sel[("IX.B", 37)] == "C.14"
    assert hasil.jadwal_hasil.sel[("IX.B", 28)] == "E.31"
    assert hasil.jadwal_hasil.sel[("IX.B", 29)] == "E.31"

    # Hasil akhir harus valid: 0 bentrok dan 0 mapel terpecah
    val_akhir = validasi_jadwal(hasil.jadwal_hasil, penugasan_acuan=jadwal.hitung_penugasan())
    assert val_akhir.bentrok == []
    assert val_akhir.mapel_terpecah == []
    assert val_akhir.selisih_jp == []


def test_request_libur_guru_dan_saran_hari_tujuan() -> None:
    """Request guru #38 (Anugrah) kosong di hari SENIN -> dipindah ke hari lain tanpa bentrok."""
    jadwal = baca_excel(FIXTURE)
    hasil = proses_request_libur_guru(jadwal, guru_no=38, hari_diminta_libur=["SENIN"], batas_waktu=30.0)
    assert hasil.berhasil is True
    assert hasil.jadwal_baru is not None
    assert len(hasil.saran_hari_tujuan) >= 1

    # Pastikan guru #38 benar-benar 0 jam di hari SENIN
    slot_map = hasil.jadwal_baru.slot_by_baris()
    for (_kls, brs), kode in hasil.jadwal_baru.sel.items():
        if kode and kode.endswith(".38"):
            assert slot_map[brs].hari != "SENIN"

    val = validasi_jadwal(hasil.jadwal_baru, penugasan_acuan=jadwal.hitung_penugasan())
    assert val.bentrok == []
    assert val.mapel_terpecah == []
    assert val.selisih_jp == []
