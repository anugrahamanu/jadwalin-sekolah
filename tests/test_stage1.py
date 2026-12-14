"""Pengujian Tahap 1: Parser, Penulis Excel (round-trip), dan Pengecek Bentrok."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import openpyxl
import pytest

from core.cli import main as cli_main
from core.excel_io import baca_excel, default_output_path, tulis_excel
from core.validator import saran_atasi_bentrok, validasi_jadwal

FIXTURE = Path(__file__).parent / "fixtures" / "JADWAL_PELAJARANSMT_TP_2026-2027_FIX.xlsx"


def test_uji1_parser_dan_roundtrip_identik(tmp_path: Path) -> None:
    """Uji 1: Baca -> tulis ulang tanpa perubahan -> isi sel, merge, dan gaya tetap identik."""
    jadwal = baca_excel(FIXTURE)

    # Verifikasi metadata dasar terdeteksi dinamis
    assert len(jadwal.guru) == 41
    assert len(jadwal.mapel) == 11
    assert len(jadwal.kelas) == 18
    assert set(jadwal.sheet_meta.keys()) == {"KLS 7 ", "KLS 8", "KLS 9"}
    assert set(jadwal.hari_rentang.keys()) == {"SENIN", "SELASA", "RABU", "KAMIS", "JUMAT", "SABTU"}
    assert len(jadwal.sel) == 738
    assert all(v is not None for v in jadwal.sel.values())

    # Tulis ulang ke file baru
    out_path = tmp_path / "out_roundtrip.xlsx"
    written = tulis_excel(jadwal, output_path=out_path)
    assert written == out_path

    # Bandingkan workbook asli dan hasil tulis ulang
    wb_orig = openpyxl.load_workbook(FIXTURE)
    wb_new = openpyxl.load_workbook(out_path)
    assert wb_orig.sheetnames == wb_new.sheetnames

    for name in wb_orig.sheetnames:
        ws_o = wb_orig[name]
        ws_n = wb_new[name]

        # Merged cells harus identik
        merges_o = {str(r) for r in ws_o.merged_cells.ranges}
        merges_n = {str(r) for r in ws_n.merged_cells.ranges}
        assert merges_o == merges_n, f"Merged cells berubah di sheet {name}"

        # Semua nilai sel dan fill color harus identik
        for r in range(1, ws_o.max_row + 1):
            for c in range(1, ws_o.max_column + 1):
                co = ws_o.cell(r, c)
                cn = ws_n.cell(r, c)
                assert co.value == cn.value, f"Nilai berbeda di {name}!R{r}C{c}: {co.value!r} != {cn.value!r}"
                assert co.fill.fgColor.rgb == cn.fill.fgColor.rgb, f"Fill berubah di {name}!R{r}C{c}"

    wb_orig.close()
    wb_new.close()


def test_tulis_excel_tidak_menimpa_asli() -> None:
    """Pastikan tulis_excel menolak menimpa file sumber."""
    jadwal = baca_excel(FIXTURE)
    assert default_output_path(FIXTURE).name == "JADWAL_PELAJARANSMT_TP_2026-2027_FIX_REVISI.xlsx"
    with pytest.raises(ValueError, match="Tidak boleh menimpa"):
        tulis_excel(jadwal, output_path=FIXTURE)


def test_uji2_pengecek_bentrok_dan_kasus_marlena() -> None:
    """Uji 2: Cek validasi pada file fixture dan deteksi 1 bentrok Ibu Marlena (#32) Rabu jam 7."""
    jadwal = baca_excel(FIXTURE)
    hasil_awal = validasi_jadwal(jadwal)
    assert hasil_awal.kode_tidak_valid == []
    assert hasil_awal.mapel_terpecah == []
    assert hasil_awal.bentrok == []

    # Simulasikan kasus bentrok spesifik dari SPEC bagian 11:
    # Ibu Marlena (kode 32), Rabu jam 7 (baris 36), VII.A dan VIII.B
    jadwal_bentrok = deepcopy(jadwal)
    jadwal_bentrok.sel[("VII.A", 36)] = "J.32"
    jadwal_bentrok.sel[("VII.B", 36)] = "F.34"  # pindahkan J.32 lama dari VII.B
    jadwal_bentrok.sel[("VIII.B", 36)] = "J.32"

    hasil = validasi_jadwal(jadwal_bentrok)
    assert len(hasil.bentrok) == 1
    b = hasil.bentrok[0]
    assert b.guru_no == 32
    assert "Marlena" in b.guru_nama
    assert b.hari == "RABU"
    assert b.jam_ke == 7
    assert b.baris == 36
    assert b.kelas_bentrok == ("VII.A", "VIII.B")

    # Cek saran pemindahan untuk mengatasi bentrok tersebut
    saran = saran_atasi_bentrok(jadwal_bentrok, b, maks_saran=5)
    assert len(saran) >= 1
    # Terapkan saran pertama -> bentrok harus langsung hilang (0 bentrok)
    sr = saran[0]
    jadwal_bentrok.sel[(sr.kelas, sr.baris_asal)], jadwal_bentrok.sel[(sr.kelas, sr.baris_tujuan)] = (
        jadwal_bentrok.sel[(sr.kelas, sr.baris_tujuan)],
        jadwal_bentrok.sel[(sr.kelas, sr.baris_asal)],
    )
    assert validasi_jadwal(jadwal_bentrok).bentrok == []


def test_validator_mapel_terpecah_dan_kode_tidak_valid() -> None:
    """Pastikan validator mendeteksi mapel terpecah dalam sehari dan nomor guru tidak terdaftar."""
    jadwal = baca_excel(FIXTURE)
    # Pecah mapel di VII.A hari Senin (baris 7 dan 9 sama, baris 8 berbeda)
    jadwal.sel[("VII.A", 7)] = "C.11"
    jadwal.sel[("VII.A", 8)] = "D.26"
    jadwal.sel[("VII.A", 9)] = "C.11"
    # Nomor guru tidak ada
    jadwal.sel[("VII.A", 11)] = "I.99"

    hasil = validasi_jadwal(jadwal)
    assert any(m.kelas == "VII.A" and m.hari == "SENIN" and m.kode == "C.11" for m in hasil.mapel_terpecah)
    assert any(k.kelas == "VII.A" and k.baris == 11 and k.kode == "I.99" for k in hasil.kode_tidak_valid)


def test_cli_jalan_sukses(capsys: pytest.CaptureFixture[str]) -> None:
    """CLI mengembalikan exit code 0 untuk jadwal bebas bentrok."""
    rc = cli_main([str(FIXTURE)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Guru      : 41" in out
    assert "Kelas     : 18" in out
    assert "Bentrok   : 0" in out
