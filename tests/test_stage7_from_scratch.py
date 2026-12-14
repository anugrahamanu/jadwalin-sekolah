"""Pengujian membuat jadwal baru dari nol + ekspor ke Excel baru + baca kembali."""
from __future__ import annotations

from pathlib import Path

from core.builder import buat_jadwal_kosong, ekspor_excel_baru
from core.excel_io import baca_excel
from core.teachers import tambah_guru
from core.validator import validasi_jadwal


def test_buat_jadwal_dari_nol_dan_ekspor_excel_baru(tmp_path: Path) -> None:
    jadwal = buat_jadwal_kosong(jumlah_kls7=2, jumlah_kls8=2, jumlah_kls9=1)
    assert len(jadwal.kelas) == 5
    assert len(jadwal.mapel) == 11
    assert all(v is None for v in jadwal.sel.values())

    # Tambah guru manual & isi beberapa sel
    g1 = tambah_guru(jadwal, "Budi Santoso, S.Pd", "Matematika")
    g2 = tambah_guru(jadwal, "Siti Aminah, S.Pd", "Bahasa Indonesia")
    jadwal.sel[("VII.A", 7)] = f"E.{g1.nomor}"
    jadwal.sel[("VII.A", 8)] = f"E.{g1.nomor}"
    jadwal.sel[("VIII.A", 7)] = f"C.{g2.nomor}"

    assert validasi_jadwal(jadwal).bentrok == []

    out = ekspor_excel_baru(jadwal, tmp_path / "jadwal_baru.xlsx")
    assert out.exists()

    # Baca kembali dengan parser utama -> harus cocok!
    loaded = baca_excel(out)
    assert len(loaded.kelas) == 5
    assert len(loaded.guru) == 2
    assert loaded.sel[("VII.A", 7)] == "E.1"
    assert loaded.sel[("VII.A", 8)] == "E.1"
    assert loaded.sel[("VIII.A", 7)] == "C.2"
