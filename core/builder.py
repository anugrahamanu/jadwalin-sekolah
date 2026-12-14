"""Pembuat jadwal baru dari nol (tanpa file Excel awal) dan ekspor ke Excel baru."""
from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from core.models import Jadwal, Kelas, Mapel, SheetMeta, Slot

MAPEL_DEFAULT: list[tuple[str, str]] = [
    ("A", "PAI / PABP"),
    ("B", "PKn"),
    ("C", "Bahasa Indonesia"),
    ("D", "Bahasa Inggris"),
    ("E", "Matematika"),
    ("F", "IPA T"),
    ("G", "IPS T"),
    ("H", "PJOK"),
    ("I", "Seni Budaya"),
    ("J", "Informatika"),
    ("K", "Mulok"),
]

SLOT_DEFAULT: list[tuple[int, str, int | None, str, bool, str]] = [
    (6, "SENIN", None, "07.10 – 08.00", False, "UPACARA"),
    (7, "SENIN", 1, "08.00 – 08.40", True, ""),
    (8, "SENIN", 2, "08.40 – 09.20", True, ""),
    (9, "SENIN", 3, "09.20 – 10.00", True, ""),
    (10, "SENIN", None, "10.00 – 10.20", False, "ISTIRAHAT"),
    (11, "SENIN", 4, "10.20 – 11.00", True, ""),
    (12, "SENIN", None, "11.00 – 11.20", False, "ISTIRAHAT"),
    (13, "SENIN", 5, "11.20 – 12.00", True, ""),
    (14, "SENIN", 6, "12.00 – 12.40", True, ""),
    (15, "SENIN", 7, "12.40 – 13.20", True, ""),
    (16, "SELASA", None, "07.15 - 07.30", False, "PEMBIASAAN"),
    (17, "SELASA", 1, "07.30 – 08.10", True, ""),
    (18, "SELASA", 2, "08.10 – 08.50", True, ""),
    (19, "SELASA", 3, "08.50 – 09.30", True, ""),
    (20, "SELASA", 4, "09.30 – 10.10", True, ""),
    (21, "SELASA", None, "10.10 – 10.30", False, "ISTIRAHAT"),
    (22, "SELASA", 5, "10.30 – 11.10", True, ""),
    (23, "SELASA", None, "11.10 – 11.30", False, "ISTIRAHAT"),
    (24, "SELASA", 6, "11.30 – 12.10", True, ""),
    (25, "SELASA", 7, "12.10 – 12.50", True, ""),
    (26, "SELASA", 8, "12.50 – 13.30", True, ""),
    (27, "RABU", None, "07.15 - 07.30", False, "PEMBIASAAN"),
    (28, "RABU", 1, "07.30 – 08.10", True, ""),
    (29, "RABU", 2, "08.10 – 08.50", True, ""),
    (30, "RABU", 3, "08.50 – 09.30", True, ""),
    (31, "RABU", 4, "09.30 – 10.10", True, ""),
    (32, "RABU", None, "10.10 – 10.30", False, "ISTIRAHAT"),
    (33, "RABU", 5, "10.30 – 11.10", True, ""),
    (34, "RABU", None, "11.10 – 11.30", False, "ISTIRAHAT"),
    (35, "RABU", 6, "11.30 – 12.10", True, ""),
    (36, "RABU", 7, "12.10 – 12.50", True, ""),
    (37, "RABU", 8, "12.50 – 13.30", True, ""),
    (38, "KAMIS", None, "07.15 - 07.30", False, "PEMBIASAAN"),
    (39, "KAMIS", 1, "07.30 – 08.10", True, ""),
    (40, "KAMIS", 2, "08.10 – 08.50", True, ""),
    (41, "KAMIS", 3, "08.50 – 09.30", True, ""),
    (42, "KAMIS", 4, "09.30 – 10.10", True, ""),
    (43, "KAMIS", None, "10.10 – 10.30", False, "ISTIRAHAT"),
    (44, "KAMIS", 5, "10.30 – 11.10", True, ""),
    (45, "KAMIS", None, "11.10 – 11.30", False, "ISTIRAHAT"),
    (46, "KAMIS", 6, "11.30 – 12.10", True, ""),
    (47, "KAMIS", 7, "12.10 – 12.50", True, ""),
    (48, "KAMIS", 8, "12.50 – 13.30", True, ""),
    (49, "JUMAT", None, "07.10 – 07.50", False, "JUM'AT BERZIKIR (ROHIS)"),
    (50, "JUMAT", 1, "07.50 – 08.30", True, ""),
    (51, "JUMAT", 2, "08.30 – 09.10", True, ""),
    (52, "JUMAT", 3, "09.10 – 09.50", True, ""),
    (53, "JUMAT", None, "09.50 - 10.20", False, "ISTIRAHAT"),
    (54, "JUMAT", 4, "10.20 - 11.00", True, ""),
    (55, "JUMAT", 5, "11.00 - 11.40", True, ""),
    (56, "SABTU", None, "07.10 – 07.50", False, "SENAM SEHAT"),
    (57, "SABTU", 1, "07.50 – 08.30", True, ""),
    (58, "SABTU", 2, "08.30 – 09.10", True, ""),
    (59, "SABTU", 3, "09.10 – 09.50", True, ""),
    (60, "SABTU", None, "09.50 - 10.20", False, "ISTIRAHAT"),
    (61, "SABTU", 4, "10.20 - 11.00", True, ""),
    (62, "SABTU", 5, "11.00 - 11.40", True, ""),
]


def buat_jadwal_kosong(
    jumlah_kls7: int = 6,
    jumlah_kls8: int = 6,
    jumlah_kls9: int = 6,
) -> Jadwal:
    """Buat objek Jadwal kosong siap diisi manual dari nol."""
    jadwal = Jadwal(sumber_file=None)
    jadwal.mapel = {h: Mapel(huruf=h, nama=n) for h, n in MAPEL_DEFAULT}
    jadwal.slots = [
        Slot(hari=h, jam_ke=j, baris=b, waktu=w, bisa_diisi=ok, keterangan=ket)
        for (b, h, j, w, ok, ket) in SLOT_DEFAULT
    ]

    for s in jadwal.slots:
        if s.bisa_diisi:
            if s.hari not in jadwal.hari_rentang:
                jadwal.hari_rentang[s.hari] = (s.baris, s.baris)
            else:
                lo, hi = jadwal.hari_rentang[s.hari]
                jadwal.hari_rentang[s.hari] = (min(lo, s.baris), max(hi, s.baris))

    tingkat_cfg = [
        ("KLS 7", "VII", jumlah_kls7),
        ("KLS 8", "VIII", jumlah_kls8),
        ("KLS 9", "IX", jumlah_kls9),
    ]
    huruf_kelas = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for sh, romawi, jml in tingkat_cfg:
        if jml <= 0:
            continue
        jadwal.sheet_meta[sh] = SheetMeta(nama=sh, teacher_start_row=7, teacher_row_count=0)
        for idx in range(jml):
            kode = f"{romawi}.{huruf_kelas[idx]}"
            k = Kelas(kode=kode, sheet=sh, kolom=4 + idx)
            jadwal.kelas.append(k)
            for s in jadwal.slots:
                if s.bisa_diisi:
                    jadwal.sel[(kode, s.baris)] = None

    return jadwal


def ekspor_excel_baru(jadwal: Jadwal, output_path: str | Path) -> Path:
    """Buat file Excel (.xlsx) baru dari objek Jadwal yang dibuat dari nol."""
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    first = True

    sheet_names = list(dict.fromkeys(k.sheet for k in jadwal.kelas))
    header_fill = PatternFill("solid", fgColor="FF99CCFF")
    non_fill = PatternFill("solid", fgColor="FFECEFF1")
    bold = Font(bold=True)
    center = Alignment(horizontal="center", vertical="center")
    sorted_guru = [jadwal.guru[no] for no in sorted(jadwal.guru.keys())]

    for sh in sheet_names:
        ws = wb.active if first else wb.create_sheet(sh)
        ws.title = sh
        first = False

        kelas_sheet = [k for k in jadwal.kelas if k.sheet == sh]
        last_col = 3 + len(kelas_sheet)

        ws["A1"] = f"JADWAL PELAJARAN {sh}"
        ws["A1"].font = Font(bold=True, size=13)
        ws["A4"] = "HARI"
        ws["B4"] = "Jam"
        ws["B5"] = "ke"
        ws["C4"] = "Waktu"
        ws["D4"] = sh
        ws.cell(row=4, column=11, value="Kode Guru Mapel")
        ws.cell(row=6, column=11, value="Nama Guru")
        ws.cell(row=6, column=12, value="Mapel")

        for c in range(1, last_col + 1):
            ws.cell(row=4, column=c).fill = header_fill
            ws.cell(row=4, column=c).font = bold
            ws.cell(row=4, column=c).alignment = center
            ws.cell(row=5, column=c).fill = header_fill
            ws.cell(row=5, column=c).font = bold
            ws.cell(row=5, column=c).alignment = center

        for k in kelas_sheet:
            ws.cell(row=5, column=k.kolom, value=k.kode)

        prev_hari = None
        for s in jadwal.slots:
            if s.hari != prev_hari:
                ws.cell(row=s.baris, column=1, value=s.hari).font = bold
                prev_hari = s.hari
            if s.jam_ke is not None:
                ws.cell(row=s.baris, column=2, value=s.jam_ke).alignment = center
            ws.cell(row=s.baris, column=3, value=s.waktu).alignment = center
            if not s.bisa_diisi:
                ws.cell(row=s.baris, column=4, value=s.keterangan).alignment = center
                ws.cell(row=s.baris, column=4).fill = non_fill
                if last_col > 4:
                    ws.merge_cells(start_row=s.baris, start_column=4, end_row=s.baris, end_column=last_col)
            else:
                for k in kelas_sheet:
                    val = jadwal.sel.get((k.kode, s.baris))
                    cell = ws.cell(row=s.baris, column=k.kolom, value=val)
                    cell.alignment = center

        # Tabel guru di kolom J, K, L mulai baris 7
        for idx, g in enumerate(sorted_guru):
            rr = 7 + idx
            ws.cell(row=rr, column=10, value=g.nomor)
            ws.cell(row=rr, column=11, value=g.nama)
            ws.cell(row=rr, column=12, value=g.mapel_teks)

        # Legenda KODE MAPEL di bawah tabel guru
        leg_start = max(49, 7 + len(sorted_guru) + 2)
        ws.cell(row=leg_start, column=11, value="KODE MAPEL").font = bold
        for offset, m in enumerate(sorted(jadwal.mapel.values(), key=lambda x: x.huruf), start=1):
            ws.cell(row=leg_start + offset, column=11, value=f"{m.huruf}. {m.nama}")

    wb.save(dst)
    wb.close()
    return dst
