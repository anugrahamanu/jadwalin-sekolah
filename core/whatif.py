"""Uji tukar (what-if): cek dampak penukaran dua blok dan hitung rangkaian tukar tambahan minimal."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

from core.models import Guru, Jadwal, JenisKunci, Kunci, parse_kode_pelajaran
from core.solver import ModeKunci, OpsiSolver, susun_jadwal
from core.validator import BentrokGuru, MapelTerpecah, validasi_jadwal


@dataclass(frozen=True)
class BlokSel:
    kelas: str
    baris_list: tuple[int, ...]


@dataclass(frozen=True)
class LangkahTukar:
    nomor: int
    kelas: str
    baris: int
    hari: str
    jam_ke: int | None
    kode_lama: str | None
    kode_baru: str | None

    def ringkas(self) -> str:
        return (
            f"Langkah {self.nomor}: {self.kelas} {self.hari} jam {self.jam_ke} "
            f"({self.kode_lama} -> {self.kode_baru})"
        )


@dataclass
class HasilUjiTukar:
    aman: bool
    berhasil_diselesaikan: bool
    jadwal_hasil: Jadwal | None
    bentrok_awal: list[BentrokGuru] = field(default_factory=list)
    mapel_terpecah_awal: list[MapelTerpecah] = field(default_factory=list)
    langkah_tambahan: list[LangkahTukar] = field(default_factory=list)
    penjelasan: list[str] = field(default_factory=list)


def uji_tukar(
    jadwal: Jadwal,
    blok_a: BlokSel,
    blok_b: BlokSel,
    batas_waktu: float = 30.0,
) -> HasilUjiTukar:
    """
    Uji penukaran isi blok_a <-> blok_b.
    - Jika aman (0 bentrok, 0 mapel terpecah): kembalikan jadwal hasil tukar langsung.
    - Jika bentrok: laporkan penyebabnya lalu jalankan solver dengan dua blok dikunci
      pada posisi barunya dan sel lain bebas bergerak untuk mencari rangkaian tukar minimal.
    """
    if len(blok_a.baris_list) != len(blok_b.baris_list) or len(blok_a.baris_list) == 0:
        raise ValueError("Kedua blok harus memiliki jumlah jam yang sama dan tidak kosong.")

    jadwal_tukar = deepcopy(jadwal)
    for ba, bb in zip(blok_a.baris_list, blok_b.baris_list):
        pos_a = (blok_a.kelas, ba)
        pos_b = (blok_b.kelas, bb)
        if pos_a not in jadwal_tukar.sel or pos_b not in jadwal_tukar.sel:
            raise KeyError(f"Posisi tidak valid: {pos_a} atau {pos_b}")
        jadwal_tukar.sel[pos_a], jadwal_tukar.sel[pos_b] = (
            jadwal_tukar.sel[pos_b],
            jadwal_tukar.sel[pos_a],
        )

    val_awal = validasi_jadwal(jadwal_tukar)
    if not val_awal.bentrok and not val_awal.mapel_terpecah:
        return HasilUjiTukar(
            aman=True,
            berhasil_diselesaikan=True,
            jadwal_hasil=jadwal_tukar,
            penjelasan=["Tukar aman: tidak ada bentrok guru maupun mapel terpecah."],
        )

    # Ada bentrok atau mapel terpecah -> kunci kedua blok di posisi barunya, biarkan lainnya bebas
    kunci_blok: list[Kunci] = []
    pos_blok: set[tuple[str, int]] = set()
    for ba in blok_a.baris_list:
        pos = (blok_a.kelas, ba)
        pos_blok.add(pos)
        kunci_blok.append(Kunci(JenisKunci.SEL, pos, aktif=True))
    for bb in blok_b.baris_list:
        pos = (blok_b.kelas, bb)
        pos_blok.add(pos)
        kunci_blok.append(Kunci(JenisKunci.SEL, pos, aktif=True))

    jadwal_tukar.kunci = kunci_blok
    hasil_solver = susun_jadwal(
        jadwal_tukar,
        OpsiSolver(mode_kunci=ModeKunci.KUNCI_SEBAGIAN, batas_waktu=batas_waktu),
    )

    if not hasil_solver.berhasil or hasil_solver.jadwal_baru is None:
        return HasilUjiTukar(
            aman=False,
            berhasil_diselesaikan=False,
            jadwal_hasil=None,
            bentrok_awal=val_awal.bentrok,
            mapel_terpecah_awal=val_awal.mapel_terpecah,
            penjelasan=hasil_solver.penjelasan_infeasible
            or ["Tidak ditemukan rangkaian tukar tambahan yang valid."],
        )

    slot_map = jadwal.slot_by_baris()
    langkah: list[LangkahTukar] = []
    perubahan_tambahan = [
        (kls, brs, lama, baru)
        for (kls, brs, lama, baru) in hasil_solver.sel_berubah
        if (kls, brs) not in pos_blok
    ]
    perubahan_tambahan.sort(key=lambda item: (item[0], item[1]))

    for idx, (kls, brs, lama, baru) in enumerate(perubahan_tambahan, start=1):
        s = slot_map[brs]
        langkah.append(
            LangkahTukar(
                nomor=idx,
                kelas=kls,
                baris=brs,
                hari=s.hari,
                jam_ke=s.jam_ke,
                kode_lama=lama,
                kode_baru=baru,
            )
        )

    return HasilUjiTukar(
        aman=False,
        berhasil_diselesaikan=True,
        jadwal_hasil=hasil_solver.jadwal_baru,
        bentrok_awal=val_awal.bentrok,
        mapel_terpecah_awal=val_awal.mapel_terpecah,
        langkah_tambahan=langkah,
        penjelasan=[b.ringkas() for b in val_awal.bentrok],
    )


@dataclass
class HasilRequestLibur:
    berhasil: bool
    guru: Guru | None
    hari_libur: tuple[str, ...]
    jadwal_baru: Jadwal | None
    sel_berubah: list[tuple[str, int, str | None, str | None]] = field(default_factory=list)
    saran_hari_tujuan: list[str] = field(default_factory=list)
    penjelasan: list[str] = field(default_factory=list)


def proses_request_libur_guru(
    jadwal: Jadwal,
    guru_no: int,
    hari_diminta_libur: list[str],
    opsi_dasar: OpsiSolver | None = None,
    batas_waktu: float = 30.0,
) -> HasilRequestLibur:
    """
    Proses permintaan guru agar kosong (tidak mengajar) di hari-hari tertentu.
    Menjalankan solver CP-SAT untuk memindahkan jam guru tersebut ke hari lain tanpa bentrok,
    serta merangkum saran hari/jam tujuan pemindahannya.
    """
    hari_set = {h.strip().upper() for h in hari_diminta_libur if h.strip()}
    guru_obj = jadwal.guru.get(guru_no)
    if not hari_set:
        return HasilRequestLibur(
            berhasil=False,
            guru=guru_obj,
            hari_libur=(),
            jadwal_baru=None,
            penjelasan=["Pilih minimal satu hari yang ingin dikosongkan."],
        )

    baris_libur = {
        s.baris for s in jadwal.slots if s.bisa_diisi and s.hari.upper() in hari_set
    }

    opsi = deepcopy(opsi_dasar) if opsi_dasar is not None else OpsiSolver()
    opsi.batas_waktu = batas_waktu
    if opsi.mode_kunci == ModeKunci.KUNCI_SEMUA:
        opsi.mode_kunci = ModeKunci.KUNCI_SEBAGIAN
    opsi.guru_tidak_tersedia.setdefault(guru_no, set()).update(baris_libur)

    hasil = susun_jadwal(jadwal, opsi)
    if not hasil.berhasil or hasil.jadwal_baru is None:
        return HasilRequestLibur(
            berhasil=False,
            guru=guru_obj,
            hari_libur=tuple(sorted(hari_set)),
            jadwal_baru=None,
            penjelasan=hasil.penjelasan_infeasible
            or ["Tidak ditemukan susunan tanpa bentrok untuk mengosongkan hari tersebut."],
        )

    # Susun ringkasan saran: jam guru_no yang dipindah masuk ke hari/jam apa saja
    slot_map = jadwal.slot_by_baris()
    tujuan_per_kelas_hari: dict[tuple[str, str], list[int]] = {}
    for kls, brs, _lama, baru in hasil.sel_berubah:
        parsed = parse_kode_pelajaran(baru)
        if parsed and parsed[1] == guru_no:
            s = slot_map.get(brs)
            if s and s.hari.upper() not in hari_set:
                tujuan_per_kelas_hari.setdefault((kls, s.hari), []).append(s.jam_ke or brs)

    saran: list[str] = []
    for (kls, hari), jams in sorted(tujuan_per_kelas_hari.items()):
        jams_sorted = sorted(jams)
        jam_str = ", ".join(str(j) for j in jams_sorted)
        saran.append(f"Kelas {kls} -> dipindah ke {hari} jam {jam_str} ({len(jams_sorted)} JP)")

    if not saran:
        saran.append("Guru tersebut sudah kosong di hari yang dipilih (tidak ada jadwal yang perlu dipindah).")

    return HasilRequestLibur(
        berhasil=True,
        guru=guru_obj,
        hari_libur=tuple(sorted(hari_set)),
        jadwal_baru=hasil.jadwal_baru,
        sel_berubah=hasil.sel_berubah,
        saran_hari_tujuan=saran,
        penjelasan=[f"Status: {hasil.status} ({hasil.durasi_detik:.2f} detik)"],
    )
