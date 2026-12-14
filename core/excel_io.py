"""Parser dan penulis file Excel jadwal pelajaran (berbasis openpyxl)."""
from __future__ import annotations

from pathlib import Path
import re
from typing import Iterable

import openpyxl
from openpyxl.styles import PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from core.models import Guru, Jadwal, Kelas, Mapel, SheetMeta, Slot

LEGEND_ITEM_RE = re.compile(r"^([A-Z]+)\.\s*(.+)$")
HIGHLIGHT_FILL = PatternFill(fill_type="solid", fgColor="FFFFFF00")


def _cell_str(val: object) -> str:
    if val is None:
        return ""
    return str(val).strip()


def _find_header_row(ws: Worksheet) -> int | None:
    """Cari baris header tabel jadwal yang berisi 'HARI' di kolom A."""
    for r in range(1, min(ws.max_row, 20) + 1):
        val = _cell_str(ws.cell(row=r, column=1).value).upper()
        if val == "HARI":
            return r
    return None


def _is_schedule_sheet(ws: Worksheet) -> bool:
    return _find_header_row(ws) is not None


def _merged_span_for_cell(ws: Worksheet, row: int, col: int) -> tuple[int, int, int, int] | None:
    """Kembalikan (min_row, min_col, max_row, max_col) jika sel berada dalam merge."""
    for rng in ws.merged_cells.ranges:
        if rng.min_row <= row <= rng.max_row and rng.min_col <= col <= rng.max_col:
            return (rng.min_row, rng.min_col, rng.max_row, rng.max_col)
    return None


def _detect_classes(ws: Worksheet, header_row: int) -> list[Kelas]:
    """Deteksi kolom kelas dari baris tepat di bawah header 'HARI'."""
    class_row = header_row + 1
    kelas_list: list[Kelas] = []
    # Kelas dimulai dari kolom D (4) sampai bertemu kolom kosong
    for c in range(4, ws.max_column + 1):
        val = _cell_str(ws.cell(row=class_row, column=c).value)
        if not val:
            if kelas_list:
                break
            continue
        kelas_list.append(Kelas(kode=val, sheet=ws.title, kolom=c))
    return kelas_list


def _detect_slots_and_days(
    ws: Worksheet, header_row: int, class_cols: list[int]
) -> tuple[list[Slot], dict[str, tuple[int, int]]]:
    """Deteksi blok hari dan daftar slot secara dinamis dari isi sheet."""
    start_row = header_row + 2
    slots: list[Slot] = []
    hari_rentang: dict[str, tuple[int, int]] = {}
    current_day: str | None = None
    first_class_col = min(class_cols)
    last_class_col = max(class_cols)

    for r in range(start_row, ws.max_row + 1):
        day_cell = _cell_str(ws.cell(row=r, column=1).value)
        jam_val = ws.cell(row=r, column=2).value
        waktu_val = _cell_str(ws.cell(row=r, column=3).value)

        if day_cell:
            current_day = day_cell.upper()

        # Berhenti jika sudah melewati semua baris hari (tidak ada hari, jam, waktu, dan tidak dalam merge kolom A)
        if not day_cell and jam_val is None and not waktu_val:
            if _merged_span_for_cell(ws, r, 1) is None:
                break
            continue

        if current_day is None:
            continue

        # Cek apakah baris ini non-pelajaran (merged across class cols atau jam_ke bukan integer)
        span = _merged_span_for_cell(ws, r, first_class_col)
        is_merged_across = span is not None and span[3] >= last_class_col

        jam_ke: int | None = None
        if isinstance(jam_val, int):
            jam_ke = jam_val
        elif isinstance(jam_val, str) and jam_val.strip().isdigit():
            jam_ke = int(jam_val.strip())

        bisa_diisi = (not is_merged_across) and (jam_ke is not None)
        keterangan = ""
        if not bisa_diisi:
            keterangan = _cell_str(ws.cell(row=r, column=first_class_col).value)

        slot = Slot(
            hari=current_day,
            jam_ke=jam_ke,
            baris=r,
            waktu=waktu_val,
            bisa_diisi=bisa_diisi,
            keterangan=keterangan,
        )
        slots.append(slot)

        if bisa_diisi:
            if current_day not in hari_rentang:
                hari_rentang[current_day] = (r, r)
            else:
                lo, hi = hari_rentang[current_day]
                hari_rentang[current_day] = (min(lo, r), max(hi, r))

    return slots, hari_rentang


def _detect_teachers(ws: Worksheet) -> tuple[dict[int, Guru], int, int]:
    """Deteksi tabel guru di kolom J (nomor), K (nama), L (mapel)."""
    guru_map: dict[int, Guru] = {}
    start_row: int | None = None
    row_count = 0

    for r in range(1, ws.max_row + 1):
        no_val = ws.cell(row=r, column=10).value
        nama_val = _cell_str(ws.cell(row=r, column=11).value)
        mapel_val = _cell_str(ws.cell(row=r, column=12).value)

        no_int: int | None = None
        if isinstance(no_val, int):
            no_int = no_val
        elif isinstance(no_val, str) and no_val.strip().isdigit():
            no_int = int(no_val.strip())

        if no_int is not None and nama_val:
            if start_row is None:
                start_row = r
            guru_map[no_int] = Guru(nomor=no_int, nama=nama_val, mapel_teks=mapel_val)
            row_count += 1
        elif start_row is not None:
            # Selesai setelah blok tabel guru berakhir
            break

    return guru_map, (start_row or 6), row_count


def _detect_legend(ws: Worksheet) -> dict[str, Mapel]:
    """Baca legenda 'KODE MAPEL' dari kolom K (atau kolom kanan) secara dinamis."""
    mapel_map: dict[str, Mapel] = {}
    legend_row: int | None = None
    legend_col: int | None = None

    for r in range(1, ws.max_row + 1):
        for c in range(10, ws.max_column + 1):
            if _cell_str(ws.cell(row=r, column=c).value).upper() == "KODE MAPEL":
                legend_row = r
                legend_col = c
                break
        if legend_row is not None:
            break

    if legend_row is None or legend_col is None:
        return mapel_map

    for r in range(legend_row + 1, ws.max_row + 1):
        text = _cell_str(ws.cell(row=r, column=legend_col).value)
        if not text:
            break
        m = LEGEND_ITEM_RE.match(text)
        if not m:
            break
        huruf, nama = m.group(1), m.group(2).strip()
        mapel_map[huruf] = Mapel(huruf=huruf, nama=nama)

    return mapel_map


def baca_excel(path: str | Path) -> Jadwal:
    """Baca file Excel jadwal pelajaran menjadi objek Jadwal."""
    path = Path(path)
    wb = openpyxl.load_workbook(path, data_only=True)

    jadwal = Jadwal(sumber_file=str(path))
    first_slots_captured = False

    for ws in wb.worksheets:
        if not _is_schedule_sheet(ws):
            continue

        header_row = _find_header_row(ws)
        assert header_row is not None

        kelas_sheet = _detect_classes(ws, header_row)
        if not kelas_sheet:
            continue

        class_cols = [k.kolom for k in kelas_sheet]
        slots, hari_rentang = _detect_slots_and_days(ws, header_row, class_cols)

        if not first_slots_captured:
            jadwal.slots = slots
            jadwal.hari_rentang = hari_rentang
            first_slots_captured = True

        jadwal.kelas.extend(kelas_sheet)

        for k in kelas_sheet:
            for s in slots:
                if not s.bisa_diisi:
                    continue
                raw = _cell_str(ws.cell(row=s.baris, column=k.kolom).value)
                jadwal.sel[(k.kode, s.baris)] = raw if raw else None

        guru_sheet, t_start, t_count = _detect_teachers(ws)
        if not jadwal.guru and guru_sheet:
            jadwal.guru = guru_sheet
        jadwal.sheet_meta[ws.title] = SheetMeta(
            nama=ws.title,
            teacher_start_row=t_start,
            teacher_row_count=t_count,
        )

        if not jadwal.mapel:
            jadwal.mapel = _detect_legend(ws)

    wb.close()
    return jadwal


def default_output_path(sumber_path: str | Path) -> Path:
    """Hasilkan nama file keluaran default: <nama_asli>_REVISI.xlsx."""
    p = Path(sumber_path)
    return p.with_name(f"{p.stem}_REVISI{p.suffix}")


def tulis_excel(
    jadwal: Jadwal,
    output_path: str | Path | None = None,
    sumber_path: str | Path | None = None,
    sorot_sel: Iterable[tuple[str, int]] = (),
) -> Path:
    """Tulis jadwal ke file Excel baru dengan mempertahankan gaya dan struktur asli."""
    src = Path(sumber_path or jadwal.sumber_file or "")
    if not src.exists():
        raise FileNotFoundError(f"File Excel asli tidak ditemukan: {src}")

    dst = Path(output_path) if output_path else default_output_path(src)
    if dst.resolve() == src.resolve():
        raise ValueError("Tidak boleh menimpa file Excel asli. Gunakan nama file tujuan lain.")

    wb = openpyxl.load_workbook(src)
    sorot_set = set(sorot_sel)
    kelas_by_sheet: dict[str, list[Kelas]] = {}
    for k in jadwal.kelas:
        kelas_by_sheet.setdefault(k.sheet, []).append(k)

    bisa_diisi_rows = {s.baris for s in jadwal.slots if s.bisa_diisi}
    sorted_guru = [jadwal.guru[no] for no in sorted(jadwal.guru)]

    for sheet_name, kelas_list in kelas_by_sheet.items():
        if sheet_name not in wb.sheetnames:
            continue
        ws = wb[sheet_name]

        # 1. Tulis nilai sel pelajaran saja (jangan ubah gaya kecuali sorot_sel)
        for k in kelas_list:
            for r in bisa_diisi_rows:
                val = jadwal.sel.get((k.kode, r))
                cell = ws.cell(row=r, column=k.kolom)
                cell.value = val
                if (k.kode, r) in sorot_set:
                    cell.fill = HIGHLIGHT_FILL

        # 2. Tulis ulang tabel guru secara identik di setiap sheet
        meta = jadwal.sheet_meta.get(sheet_name)
        if meta is not None:
            max_rows = max(meta.teacher_row_count, len(sorted_guru))
            for idx in range(max_rows):
                r = meta.teacher_start_row + idx
                if idx < len(sorted_guru):
                    g = sorted_guru[idx]
                    ws.cell(row=r, column=10).value = g.nomor
                    ws.cell(row=r, column=11).value = g.nama
                    ws.cell(row=r, column=12).value = g.mapel_teks
                else:
                    ws.cell(row=r, column=10).value = None
                    ws.cell(row=r, column=11).value = None
                    ws.cell(row=r, column=12).value = None

    dst.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dst)
    wb.close()
    return dst
