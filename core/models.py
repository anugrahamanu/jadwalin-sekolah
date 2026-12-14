"""Model data inti untuk aplikasi penyusun jadwal pelajaran."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import re
from typing import Any


KODE_PELAJARAN_RE = re.compile(r"^([A-Z]+)\.(\d+)$")


@dataclass(frozen=True)
class Guru:
    nomor: int
    nama: str
    mapel_teks: str


@dataclass(frozen=True)
class Mapel:
    huruf: str
    nama: str


@dataclass(frozen=True)
class Kelas:
    kode: str
    sheet: str
    kolom: int


@dataclass(frozen=True)
class Slot:
    hari: str
    jam_ke: int | None
    baris: int
    waktu: str
    bisa_diisi: bool
    keterangan: str = ""


@dataclass
class Penugasan:
    kelas: str
    mapel_huruf: str
    guru_no: int
    jp: int
    ukuran_blok: list[int] = field(default_factory=list)

    @property
    def kode(self) -> str:
        return f"{self.mapel_huruf}.{self.guru_no}"


class JenisKunci(str, Enum):
    SEL = "SEL"
    GURU = "GURU"
    KELAS = "KELAS"
    HARI = "HARI"
    RENTANG = "RENTANG"


@dataclass
class Kunci:
    jenis: JenisKunci
    target: Any
    aktif: bool = True


def parse_kode_pelajaran(kode: str | None) -> tuple[str, int] | None:
    """Parse 'E.31' -> ('E', 31). Kembalikan None jika bukan format valid."""
    if not kode or not isinstance(kode, str):
        return None
    m = KODE_PELAJARAN_RE.match(kode.strip())
    if not m:
        return None
    return m.group(1), int(m.group(2))


@dataclass
class SheetMeta:
    nama: str
    teacher_start_row: int
    teacher_row_count: int


@dataclass
class Jadwal:
    """Representasi lengkap jadwal sekolah lintas semua sheet kelas."""

    guru: dict[int, Guru] = field(default_factory=dict)
    mapel: dict[str, Mapel] = field(default_factory=dict)
    kelas: list[Kelas] = field(default_factory=list)
    slots: list[Slot] = field(default_factory=list)
    # Peta (kode_kelas, baris) -> kode pelajaran ("E.31") atau None jika kosong
    sel: dict[tuple[str, int], str | None] = field(default_factory=dict)
    # Rentang baris per hari: {"SENIN": (7, 15), ...} (baris yang bisa_diisi)
    hari_rentang: dict[str, tuple[int, int]] = field(default_factory=dict)
    sheet_meta: dict[str, SheetMeta] = field(default_factory=dict)
    kunci: list[Kunci] = field(default_factory=list)
    sumber_file: str | None = None
    versi: int = 1
    waktu_simpan: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def kelas_by_kode(self) -> dict[str, Kelas]:
        return {k.kode: k for k in self.kelas}

    def slot_by_baris(self) -> dict[int, Slot]:
        return {s.baris: s for s in self.slots}

    def slots_bisa_diisi(self) -> list[Slot]:
        return [s for s in self.slots if s.bisa_diisi]

    def hitung_penugasan(self) -> list[Penugasan]:
        """Turunkan daftar Penugasan otomatis dari sel jadwal saat ini."""
        slot_map = self.slot_by_baris()
        hasil: list[Penugasan] = []

        # Kelompokkan slot yang bisa diisi per hari (terurut berdasarkan baris)
        slots_per_hari: dict[str, list[Slot]] = {}
        for s in self.slots:
            if s.bisa_diisi:
                slots_per_hari.setdefault(s.hari, []).append(s)
        for hari_slots in slots_per_hari.values():
            hari_slots.sort(key=lambda s: s.baris)

        for k in self.kelas:
            jp_count: dict[str, int] = {}
            blok_per_kode: dict[str, list[int]] = {}

            for hari, hari_slots in slots_per_hari.items():
                prev_kode: str | None = None
                run_len = 0
                for s in hari_slots:
                    kode = self.sel.get((k.kode, s.baris))
                    if kode == prev_kode and kode is not None:
                        run_len += 1
                    else:
                        if prev_kode is not None:
                            blok_per_kode.setdefault(prev_kode, []).append(run_len)
                        prev_kode = kode
                        run_len = 1 if kode is not None else 0
                    if kode is not None:
                        jp_count[kode] = jp_count.get(kode, 0) + 1
                if prev_kode is not None:
                    blok_per_kode.setdefault(prev_kode, []).append(run_len)

            for kode, total_jp in sorted(jp_count.items()):
                parsed = parse_kode_pelajaran(kode)
                if not parsed:
                    continue
                huruf, guru_no = parsed
                hasil.append(
                    Penugasan(
                        kelas=k.kode,
                        mapel_huruf=huruf,
                        guru_no=guru_no,
                        jp=total_jp,
                        ukuran_blok=blok_per_kode.get(kode, []),
                    )
                )
        return hasil
