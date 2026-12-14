"""Pengujian Tahap 2: Kelola guru & penomoran ulang 1..N aman (Uji 3)."""
from __future__ import annotations

from pathlib import Path

import openpyxl

from core.excel_io import baca_excel, tulis_excel
from core.models import JenisKunci, Kunci, parse_kode_pelajaran
from core.teachers import (
    hapus_guru,
    rekap_beban_guru,
    ringkasan_hari_guru,
    tambah_guru,
    ubah_guru,
    ubah_nomor_guru,
    urutkan_ulang_guru,
)
from core.validator import validasi_jadwal

FIXTURE = Path(__file__).parent / "fixtures" / "JADWAL_PELAJARANSMT_TP_2026-2027_FIX.xlsx"


def _peta_sel_ke_nama(jadwal) -> dict[tuple[str, int], str | None]:
    hasil: dict[tuple[str, int], str | None] = {}
    for pos, kode in jadwal.sel.items():
        if kode is None:
            hasil[pos] = None
        else:
            parsed = parse_kode_pelajaran(kode)
            assert parsed is not None
            hasil[pos] = jadwal.guru[parsed[1]].nama
    return hasil


def test_uji3_sisip_guru_di_tengah_dan_verifikasi_nama() -> None:
    """Uji 3a: Sisipkan guru baru di posisi 10 -> nama guru tiap sel tidak berubah."""
    jadwal = baca_excel(FIXTURE)
    sebelum = _peta_sel_ke_nama(jadwal)
    jadwal.kunci.append(Kunci(JenisKunci.GURU, 31))

    baru = tambah_guru(jadwal, "Budi Santoso, S.Pd.", "Matematika", posisi=10)
    assert baru.nomor == 10
    assert sorted(jadwal.guru.keys()) == list(range(1, 43))
    assert jadwal.guru[10].nama == "Budi Santoso, S.Pd."
    # Kunci guru #31 harus ikut bergeser ke #32
    assert jadwal.kunci[0].target == 32

    sesudah = _peta_sel_ke_nama(jadwal)
    assert sesudah == sebelum

    hasil_val = validasi_jadwal(jadwal)
    assert hasil_val.bentrok == []
    assert hasil_val.kode_tidak_valid == []


def test_uji3_hapus_guru_tanpa_jam_dan_penomoran_ulang() -> None:
    """Uji 3b: Hapus guru #19 (BK, 0 jam) -> penomoran rapat 1..40, semua sel tetap sama."""
    jadwal = baca_excel(FIXTURE)
    sebelum = _peta_sel_ke_nama(jadwal)

    butuh = hapus_guru(jadwal, 19, urutkan_ulang=True)
    assert butuh == []
    assert sorted(jadwal.guru.keys()) == list(range(1, 41))
    assert _peta_sel_ke_nama(jadwal) == sebelum

    hasil_val = validasi_jadwal(jadwal)
    assert hasil_val.bentrok == []
    assert hasil_val.kode_tidak_valid == []


def test_uji3_hapus_guru_dengan_jam_masuk_daftar_pengganti(tmp_path: Path) -> None:
    """Uji 3c: Hapus guru #32 (Marlena) -> jamnya jadi None + masuk daftar pengganti, sel lain aman."""
    jadwal = baca_excel(FIXTURE)
    sebelum = _peta_sel_ke_nama(jadwal)

    butuh = hapus_guru(jadwal, 32, urutkan_ulang=True)
    assert len(butuh) > 0
    assert all(item.guru_lama.nama == "Marlena, S.Pd." for item in butuh)
    assert sorted(jadwal.guru.keys()) == list(range(1, 41))

    pos_dihapus = {(item.kelas, item.baris) for item in butuh}
    sesudah = _peta_sel_ke_nama(jadwal)
    for pos, nama_lama in sebelum.items():
        if pos in pos_dihapus:
            assert sesudah[pos] is None
        else:
            assert sesudah[pos] == nama_lama

    # Ekspor ke Excel dengan sorot kuning pada sel butuh pengganti & cek tabel guru 3 sheet identik
    out = tulis_excel(jadwal, output_path=tmp_path / "revisi_hapus.xlsx", sorot_sel=pos_dihapus)
    wb = openpyxl.load_workbook(out)
    # Baris terakhir tabel guru lama (ke-41) harus kosong di ketiga sheet
    assert wb["KLS 7 "].cell(row=6 + 40, column=10).value is None
    assert wb["KLS 8"].cell(row=7 + 40, column=10).value is None
    assert wb["KLS 9"].cell(row=7 + 40, column=10).value is None
    # Nama guru #40 (sebelumnya #41 Pdt. Selvi Biredoko) identik di ketiga sheet
    assert wb["KLS 7 "].cell(row=6 + 39, column=11).value == "Pdt. Selvi Biredoko"
    assert wb["KLS 8"].cell(row=7 + 39, column=11).value == "Pdt. Selvi Biredoko"
    assert wb["KLS 9"].cell(row=7 + 39, column=11).value == "Pdt. Selvi Biredoko"
    wb.close()


def test_ubah_guru_dan_urutkan_ulang_kustom() -> None:
    """Ubah nama/mapel dan tukar urutan 2 guru dengan verifikasi integritas."""
    jadwal = baca_excel(FIXTURE)
    ubah_guru(jadwal, 1, mapel_teks="Bahasa Inggris + Mulok")
    assert jadwal.guru[1].mapel_teks == "Bahasa Inggris + Mulok"

    sebelum = _peta_sel_ke_nama(jadwal)
    urutan_baru = list(reversed(sorted(jadwal.guru.keys())))
    urutkan_ulang_guru(jadwal, urutan_nomor_lama=urutan_baru)
    assert _peta_sel_ke_nama(jadwal) == sebelum


def test_ringkasan_hari_libur_guru() -> None:
    """Pastikan hari libur/kosong guru terdeteksi dengan benar (contoh: #38 Anugrah Amanu P libur RABU)."""
    jadwal = baca_excel(FIXTURE)
    info = ringkasan_hari_guru(jadwal)
    assert 38 in info
    anugrah = info[38]
    assert "Anugrah" in anugrah.guru.nama
    assert "RABU" in anugrah.hari_libur
    assert "RABU" not in anugrah.hari_mengajar
    assert anugrah.total_jp > 0
    # Guru #19 (BK) tidak mengajar -> libur semua 6 hari
    assert info[19].total_jp == 0
    assert len(info[19].hari_libur) == 6


def test_rekap_beban_guru_24jp() -> None:
    """Pastikan rekap beban mengajar guru menghitung total JP, rincian kelas, dan status 24-30 JP dengan benar."""
    jadwal = baca_excel(FIXTURE)
    rekap = rekap_beban_guru(jadwal, target_min_jp=24, target_maks_jp=30)
    assert len(rekap) == 41
    # Total semua JP lintas guru harus sama dengan jumlah sel terisi (738)
    assert sum(r.total_jp for r in rekap) == 738
    rekap_by_no = {r.guru.nomor: r for r in rekap}
    assert rekap_by_no[19].status == "0 JP"
    assert any(r.status.startswith("Ideal") for r in rekap)
    assert any(r.status.startswith("Kurang") for r in rekap)


def test_ubah_nomor_guru_aman() -> None:
    """Pindahkan nomor urut guru #32 (Marlena) ke #5 -> kode di jadwal berubah ke .5 dan nama tiap sel tetap sama."""
    jadwal = baca_excel(FIXTURE)
    sebelum = _peta_sel_ke_nama(jadwal)

    ubah_nomor_guru(jadwal, 32, 5)
    assert sorted(jadwal.guru.keys()) == list(range(1, 42))
    assert "Marlena" in jadwal.guru[5].nama
    assert _peta_sel_ke_nama(jadwal) == sebelum
    assert validasi_jadwal(jadwal).bentrok == []
