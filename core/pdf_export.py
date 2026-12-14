"""Ekspor jadwal pelajaran ke PDF (per kelas dan per guru) menggunakan ReportLab."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.models import Jadwal, parse_kode_pelajaran


def _table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
        ]
    )


def ekspor_pdf_per_kelas(
    jadwal: Jadwal,
    output_path: str | Path,
    kelas_filter: Iterable[str] | None = None,
) -> Path:
    """Buat dokumen PDF berisi jadwal pelajaran per kelas (1 halaman per kelas)."""
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    filter_set = set(kelas_filter) if kelas_filter is not None else None

    doc = SimpleDocTemplate(str(dst), pagesize=A4, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    elements = []

    kelas_list = [k for k in jadwal.kelas if filter_set is None or k.kode in filter_set]
    for idx, kelas in enumerate(kelas_list):
        if idx > 0:
            elements.append(PageBreak())
        elements.append(Paragraph(f"<b>Jadwal Pelajaran — Kelas {kelas.kode}</b>", styles["Heading2"]))
        elements.append(Spacer(1, 6))

        rows = [["Hari", "Jam", "Waktu", "Kode", "Mata Pelajaran", "Guru"]]
        for s in jadwal.slots:
            if not s.bisa_diisi:
                continue
            kode = jadwal.sel.get((kelas.kode, s.baris)) or "-"
            mapel_nama = "-"
            guru_nama = "-"
            parsed = parse_kode_pelajaran(kode)
            if parsed:
                huruf, g_no = parsed
                if huruf in jadwal.mapel:
                    mapel_nama = jadwal.mapel[huruf].nama
                if g_no in jadwal.guru:
                    guru_nama = jadwal.guru[g_no].nama
            rows.append([s.hari, str(s.jam_ke or ""), s.waktu, kode, mapel_nama, guru_nama])

        tbl = Table(rows, repeatRows=1, colWidths=[55, 28, 72, 42, 145, 195])
        tbl.setStyle(_table_style())
        elements.append(tbl)

    if not elements:
        elements.append(Paragraph("Tidak ada data kelas untuk diekspor.", styles["Normal"]))

    doc.build(elements)
    return dst


def ekspor_pdf_per_guru(
    jadwal: Jadwal,
    output_path: str | Path,
    guru_filter: Iterable[int] | None = None,
) -> Path:
    """Buat dokumen PDF berisi jadwal mengajar per guru (1 halaman per guru)."""
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    filter_set = set(guru_filter) if guru_filter is not None else None

    doc = SimpleDocTemplate(str(dst), pagesize=A4, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    slot_map = jadwal.slot_by_baris()
    elements = []

    # Kelompokkan jam mengajar per guru
    jam_per_guru: dict[int, list[tuple[int, str, str, str, str, str]]] = {}
    for (kls, baris), kode in jadwal.sel.items():
        parsed = parse_kode_pelajaran(kode)
        if not parsed:
            continue
        huruf, g_no = parsed
        if filter_set is not None and g_no not in filter_set:
            continue
        s = slot_map.get(baris)
        mapel_nama = jadwal.mapel[huruf].nama if huruf in jadwal.mapel else huruf
        jam_per_guru.setdefault(g_no, []).append(
            (baris, s.hari if s else "", str(s.jam_ke or "") if s else "", s.waktu if s else "", kls, f"{kode} ({mapel_nama})")
        )

    for idx, g_no in enumerate(sorted(jam_per_guru.keys())):
        if idx > 0:
            elements.append(PageBreak())
        g = jadwal.guru.get(g_no)
        judul = f"Guru #{g_no} — {g.nama} ({g.mapel_teks})" if g else f"Guru #{g_no}"
        elements.append(Paragraph(f"<b>Jadwal Mengajar — {judul}</b>", styles["Heading2"]))
        elements.append(Spacer(1, 6))

        rows = [["Hari", "Jam", "Waktu", "Kelas", "Mapel"]]
        for _, hari, jam, waktu, kls, mapel_str in sorted(jam_per_guru[g_no]):
            rows.append([hari, jam, waktu, kls, mapel_str])

        tbl = Table(rows, repeatRows=1, colWidths=[65, 35, 85, 65, 280])
        tbl.setStyle(_table_style())
        elements.append(tbl)

    if not elements:
        elements.append(Paragraph("Tidak ada data guru untuk diekspor.", styles["Normal"]))

    doc.build(elements)
    return dst


def ekspor_pdf_jadwal_induk(
    jadwal: Jadwal,
    output_path: str | Path,
) -> Path:
    """Buat dokumen PDF Jadwal Induk (A4 Landscape, 1 lembar per tingkat KLS 7 / KLS 8 / KLS 9)."""
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(dst),
        pagesize=landscape(A4),
        leftMargin=20,
        rightMargin=20,
        topMargin=18,
        bottomMargin=18,
    )
    styles = getSampleStyleSheet()
    elements = []

    sheet_names = list(dict.fromkeys(k.sheet for k in jadwal.kelas))
    for s_idx, sh in enumerate(sheet_names):
        if s_idx > 0:
            elements.append(PageBreak())
        kelas_sheet = [k for k in jadwal.kelas if k.sheet == sh]
        elements.append(Paragraph(f"<b>JADWAL PELAJARAN INDUK — {sh.strip()}</b>", styles["Heading3"]))
        elements.append(Spacer(1, 4))

        header = ["Hari", "Jam", "Waktu"] + [k.kode for k in kelas_sheet]
        rows = [header]
        style_cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 6.5),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ]

        prev_hari = None
        for r_offset, slot in enumerate(jadwal.slots, start=1):
            hari_teks = slot.hari if slot.hari != prev_hari else ""
            prev_hari = slot.hari
            jam_teks = "" if slot.jam_ke is None else str(slot.jam_ke)
            if not slot.bisa_diisi:
                row = [hari_teks, jam_teks, slot.waktu, slot.keterangan] + [""] * (len(kelas_sheet) - 1)
                rows.append(row)
                if len(kelas_sheet) > 1:
                    style_cmds.append(("SPAN", (3, r_offset), (2 + len(kelas_sheet), r_offset)))
                style_cmds.append(("BACKGROUND", (3, r_offset), (2 + len(kelas_sheet), r_offset), colors.HexColor("#ECEFF1")))
                style_cmds.append(("FONTNAME", (3, r_offset), (3, r_offset), "Helvetica-Bold"))
            else:
                row = [hari_teks, jam_teks, slot.waktu] + [
                    jadwal.sel.get((k.kode, slot.baris)) or "-" for k in kelas_sheet
                ]
                rows.append(row)

        col_widths = [52, 24, 68] + [108] * len(kelas_sheet)
        tbl = Table(rows, repeatRows=1, colWidths=col_widths)
        tbl.setStyle(TableStyle(style_cmds))
        elements.append(tbl)

    if not elements:
        elements.append(Paragraph("Tidak ada data jadwal untuk diekspor.", styles["Normal"]))

    doc.build(elements)
    return dst
