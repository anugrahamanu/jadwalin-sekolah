"""Simpan dan muat berkas proyek .jadwal.json (jadwal + kunci + metadata)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.models import Guru, Jadwal, JenisKunci, Kelas, Kunci, Mapel, SheetMeta, Slot


def jadwal_ke_dict(jadwal: Jadwal) -> dict[str, Any]:
    return {
        "versi": jadwal.versi,
        "waktu_simpan": jadwal.waktu_simpan,
        "sumber_file": jadwal.sumber_file,
        "guru": [
            {"nomor": g.nomor, "nama": g.nama, "mapel_teks": g.mapel_teks}
            for g in sorted(jadwal.guru.values(), key=lambda x: x.nomor)
        ],
        "mapel": [
            {"huruf": m.huruf, "nama": m.nama}
            for m in sorted(jadwal.mapel.values(), key=lambda x: x.huruf)
        ],
        "kelas": [
            {"kode": k.kode, "sheet": k.sheet, "kolom": k.kolom}
            for k in jadwal.kelas
        ],
        "slots": [
            {
                "hari": s.hari,
                "jam_ke": s.jam_ke,
                "baris": s.baris,
                "waktu": s.waktu,
                "bisa_diisi": s.bisa_diisi,
                "keterangan": s.keterangan,
            }
            for s in jadwal.slots
        ],
        "hari_rentang": {h: list(r) for h, r in jadwal.hari_rentang.items()},
        "sheet_meta": {
            nama: {
                "nama": meta.nama,
                "teacher_start_row": meta.teacher_start_row,
                "teacher_row_count": meta.teacher_row_count,
            }
            for nama, meta in jadwal.sheet_meta.items()
        },
        "sel": [
            {"kelas": k, "baris": b, "kode": v}
            for (k, b), v in sorted(jadwal.sel.items())
        ],
        "kunci": [
            {
                "jenis": k.jenis.value,
                "target": list(k.target) if isinstance(k.target, (tuple, set)) else k.target,
                "aktif": k.aktif,
            }
            for k in jadwal.kunci
        ],
    }


def jadwal_dari_dict(data: dict[str, Any]) -> Jadwal:
    jadwal = Jadwal(
        versi=int(data.get("versi", 1)),
        waktu_simpan=str(data.get("waktu_simpan", "")),
        sumber_file=data.get("sumber_file"),
    )
    jadwal.guru = {
        int(g["nomor"]): Guru(nomor=int(g["nomor"]), nama=g["nama"], mapel_teks=g["mapel_teks"])
        for g in data.get("guru", [])
    }
    jadwal.mapel = {
        m["huruf"]: Mapel(huruf=m["huruf"], nama=m["nama"])
        for m in data.get("mapel", [])
    }
    jadwal.kelas = [
        Kelas(kode=k["kode"], sheet=k["sheet"], kolom=int(k["kolom"]))
        for k in data.get("kelas", [])
    ]
    jadwal.slots = [
        Slot(
            hari=s["hari"],
            jam_ke=s.get("jam_ke"),
            baris=int(s["baris"]),
            waktu=s.get("waktu", ""),
            bisa_diisi=bool(s.get("bisa_diisi", False)),
            keterangan=s.get("keterangan", ""),
        )
        for s in data.get("slots", [])
    ]
    jadwal.hari_rentang = {
        h: (int(r[0]), int(r[1])) for h, r in data.get("hari_rentang", {}).items()
    }
    jadwal.sheet_meta = {
        nama: SheetMeta(
            nama=m["nama"],
            teacher_start_row=int(m["teacher_start_row"]),
            teacher_row_count=int(m["teacher_row_count"]),
        )
        for nama, m in data.get("sheet_meta", {}).items()
    }
    jadwal.sel = {
        (item["kelas"], int(item["baris"])): item.get("kode")
        for item in data.get("sel", [])
    }
    kunci_list: list[Kunci] = []
    for k in data.get("kunci", []):
        jenis = JenisKunci(k["jenis"])
        target = k["target"]
        if jenis in (JenisKunci.SEL, JenisKunci.RENTANG) and isinstance(target, list):
            target = tuple(target)
        kunci_list.append(Kunci(jenis=jenis, target=target, aktif=bool(k.get("aktif", True))))
    jadwal.kunci = kunci_list
    return jadwal


def simpan_proyek(jadwal: Jadwal, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(jadwal_ke_dict(jadwal), indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def muat_proyek(path: str | Path) -> Jadwal:
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    return jadwal_dari_dict(data)
