"""CLI sederhana untuk membaca dan memvalidasi file jadwal Excel (Tahap 1)."""
from __future__ import annotations

import argparse
import sys

from core.excel_io import baca_excel
from core.validator import validasi_jadwal


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="jadwal-cli",
        description="Pemeriksa jadwal pelajaran Excel (bentrok guru & aturan).",
    )
    parser.add_argument("file", help="Path file jadwal .xlsx")
    args = parser.parse_args(argv)

    jadwal = baca_excel(args.file)
    hasil = validasi_jadwal(jadwal)

    sel_terisi = sum(1 for v in jadwal.sel.values() if v is not None)
    print(f"File      : {args.file}")
    print(f"Guru      : {len(jadwal.guru)}")
    print(f"Mapel     : {len(jadwal.mapel)}")
    print(f"Kelas     : {len(jadwal.kelas)}")
    print(f"Sel terisi: {sel_terisi}/{len(jadwal.sel)}")
    print(f"Bentrok   : {len(hasil.bentrok)}")
    for b in hasil.bentrok:
        print(f"  - {b.ringkas()}")
    if hasil.kode_tidak_valid:
        print(f"Kode tidak valid: {len(hasil.kode_tidak_valid)}")
        for k in hasil.kode_tidak_valid:
            print(f"  - {k.kelas} baris {k.baris}: {k.kode} ({k.alasan})")
    if hasil.mapel_terpecah:
        print(f"Mapel terpecah: {len(hasil.mapel_terpecah)}")
        for m in hasil.mapel_terpecah:
            print(f"  - {m.kelas} {m.hari}: {m.kode} di baris {m.baris_list}")

    return 0 if not hasil.bentrok and not hasil.kode_tidak_valid else 1


if __name__ == "__main__":
    sys.exit(main())
