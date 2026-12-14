"""Validasi jadwal: deteksi bentrok guru, mapel terpecah, kode tidak valid, dan selisih JP."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from core.models import Jadwal, Penugasan, parse_kode_pelajaran


@dataclass(frozen=True)
class BentrokGuru:
    guru_no: int
    guru_nama: str
    hari: str
    jam_ke: int | None
    baris: int
    kelas_bentrok: tuple[str, ...]
    kode_list: tuple[str, ...]

    def ringkas(self) -> str:
        kelas_str = " dan ".join(self.kelas_bentrok)
        return (
            f"Bentrok guru #{self.guru_no} ({self.guru_nama}) pada "
            f"{self.hari} jam {self.jam_ke} (baris {self.baris}): {kelas_str}"
        )


@dataclass(frozen=True)
class SaranPindah:
    kelas: str
    baris_asal: int
    baris_tujuan: int
    hari_tujuan: str
    jam_tujuan: int | None
    kode_asal: str
    kode_tujuan: str | None
    kontigu_aman: bool = True

    def ringkas(self) -> str:
        tujuan_str = f"tukar dengan {self.kode_tujuan}" if self.kode_tujuan else "slot kosong"
        catatan = "" if self.kontigu_aman else " (catatan: mapel terpecah)"
        return (
            f"Pindah {self.kelas} ({self.kode_asal}) -> {self.hari_tujuan} jam {self.jam_tujuan} "
            f"({tujuan_str}){catatan}"
        )


@dataclass(frozen=True)
class MapelTerpecah:
    kelas: str
    hari: str
    kode: str
    baris_list: tuple[int, ...]


@dataclass(frozen=True)
class KodeTidakValid:
    kelas: str
    baris: int
    kode: str
    alasan: str


@dataclass(frozen=True)
class SelisihJP:
    kelas: str
    kode: str
    seharusnya: int
    sekarang: int


@dataclass(frozen=True)
class BentrokRuang:
    mapel_huruf: str
    mapel_nama: str
    batas_kelas: int
    hari: str
    jam_ke: int | None
    baris: int
    kelas_list: tuple[str, ...]
    waktu: str = ""
    detail_kelas_guru: tuple[tuple[str, str], ...] = ()

    def ringkas(self) -> str:
        waktu_str = f" ({self.waktu})" if self.waktu else ""
        if self.detail_kelas_guru:
            rincian = ", ".join(f"{kls} — {guru}" for kls, guru in self.detail_kelas_guru)
        else:
            rincian = ", ".join(self.kelas_list)
        return (
            f"Bentrok Ruang {self.mapel_nama} ({self.mapel_huruf}) | "
            f"{self.hari} Jam ke-{self.jam_ke}{waktu_str} | "
            f"{rincian} (batas maks {self.batas_kelas} kelas)"
        )


@dataclass
class HasilValidasi:
    bentrok: list[BentrokGuru] = field(default_factory=list)
    bentrok_ruang: list[BentrokRuang] = field(default_factory=list)
    mapel_terpecah: list[MapelTerpecah] = field(default_factory=list)
    kode_tidak_valid: list[KodeTidakValid] = field(default_factory=list)
    selisih_jp: list[SelisihJP] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not (
            self.bentrok
            or self.bentrok_ruang
            or self.mapel_terpecah
            or self.kode_tidak_valid
            or self.selisih_jp
        )


def validasi_jadwal(
    jadwal: Jadwal,
    penugasan_acuan: list[Penugasan] | None = None,
    batas_ruang_mapel: dict[str, int] | None = None,
) -> HasilValidasi:
    """Jalankan semua pengecekan aturan pada objek Jadwal."""
    hasil = HasilValidasi()
    slot_map = jadwal.slot_by_baris()

    # 1. Cek format kode, keberadaan guru/mapel, dan kumpulkan penggunaan guru & mapel per baris
    # (baris, guru_no) -> list[(kelas_kode, kode_pelajaran)]
    guru_di_baris: dict[tuple[int, int], list[tuple[str, str]]] = defaultdict(list)
    mapel_di_baris: dict[tuple[int, str], list[tuple[str, int]]] = defaultdict(list)

    for k in jadwal.kelas:
        for s in jadwal.slots:
            if not s.bisa_diisi:
                continue
            kode = jadwal.sel.get((k.kode, s.baris))
            if kode is None:
                continue

            parsed = parse_kode_pelajaran(kode)
            if parsed is None:
                hasil.kode_tidak_valid.append(
                    KodeTidakValid(k.kode, s.baris, kode, "Format bukan HURUF.NOMOR")
                )
                continue

            huruf, guru_no = parsed
            if jadwal.mapel and huruf not in jadwal.mapel:
                hasil.kode_tidak_valid.append(
                    KodeTidakValid(k.kode, s.baris, kode, f"Kode mapel '{huruf}' tidak ada di legenda")
                )
            if guru_no not in jadwal.guru:
                hasil.kode_tidak_valid.append(
                    KodeTidakValid(k.kode, s.baris, kode, f"Nomor guru {guru_no} tidak ada di tabel guru")
                )

            guru_di_baris[(s.baris, guru_no)].append((k.kode, kode))
            mapel_di_baris[(s.baris, huruf)].append((k.kode, guru_no))

    # 2. Deteksi bentrok guru lintas semua kelas pada baris yang sama
    for (baris, guru_no), entries in sorted(guru_di_baris.items()):
        if len(entries) > 1:
            slot = slot_map[baris]
            guru_obj = jadwal.guru.get(guru_no)
            guru_nama = guru_obj.nama if guru_obj else f"Guru #{guru_no}"
            hasil.bentrok.append(
                BentrokGuru(
                    guru_no=guru_no,
                    guru_nama=guru_nama,
                    hari=slot.hari,
                    jam_ke=slot.jam_ke,
                    baris=baris,
                    kelas_bentrok=tuple(e[0] for e in entries),
                    kode_list=tuple(e[1] for e in entries),
                )
            )

    # 2b. Deteksi bentrok ruang / fasilitas bersama (mis. Lab Informatika 'J', Lapangan PJOK 'H')
    if batas_ruang_mapel:
        for (baris, huruf), entries in sorted(mapel_di_baris.items()):
            batas = batas_ruang_mapel.get(huruf)
            if batas is not None and batas > 0 and len(entries) > batas:
                slot = slot_map[baris]
                mapel_nama = jadwal.mapel[huruf].nama if huruf in jadwal.mapel else huruf
                detail = tuple(
                    (kls, jadwal.guru[g_no].nama if g_no in jadwal.guru else f"Guru #{g_no}")
                    for kls, g_no in entries
                )
                hasil.bentrok_ruang.append(
                    BentrokRuang(
                        mapel_huruf=huruf,
                        mapel_nama=mapel_nama,
                        batas_kelas=batas,
                        hari=slot.hari,
                        jam_ke=slot.jam_ke,
                        baris=baris,
                        kelas_list=tuple(kls for kls, _ in entries),
                        waktu=slot.waktu,
                        detail_kelas_guru=detail,
                    )
                )

    # 3. Deteksi mapel terpecah dalam satu hari (istirahat tidak memutus urutan)
    slots_per_hari: dict[str, list[int]] = defaultdict(list)
    for s in jadwal.slots:
        if s.bisa_diisi:
            slots_per_hari[s.hari].append(s.baris)
    for baris_list in slots_per_hari.values():
        baris_list.sort()

    for k in jadwal.kelas:
        for hari, baris_list in slots_per_hari.items():
            # Peta kode -> list indeks posisi di hari itu
            posisi_kode: dict[str, list[int]] = defaultdict(list)
            for idx, b in enumerate(baris_list):
                kode = jadwal.sel.get((k.kode, b))
                if kode is not None:
                    posisi_kode[kode].append(idx)
            for kode, idxs in posisi_kode.items():
                if len(idxs) > 1 and (idxs[-1] - idxs[0] + 1) != len(idxs):
                    hasil.mapel_terpecah.append(
                        MapelTerpecah(
                            kelas=k.kode,
                            hari=hari,
                            kode=kode,
                            baris_list=tuple(baris_list[i] for i in idxs),
                        )
                    )

    # 4. Cek kesesuaian JP terhadap penugasan acuan (jika diberikan)
    if penugasan_acuan is not None:
        aktual: dict[tuple[str, str], int] = defaultdict(int)
        for (kelas_kode, _baris), kode in jadwal.sel.items():
            if kode is not None:
                aktual[(kelas_kode, kode)] += 1

        acuan_map = {(p.kelas, p.kode): p.jp for p in penugasan_acuan}
        semua_kunci = set(aktual.keys()) | set(acuan_map.keys())
        for kelas_kode, kode in sorted(semua_kunci):
            exp = acuan_map.get((kelas_kode, kode), 0)
            got = aktual.get((kelas_kode, kode), 0)
            if exp != got:
                hasil.selisih_jp.append(SelisihJP(kelas_kode, kode, exp, got))

    return hasil


def saran_atasi_bentrok(
    jadwal: Jadwal,
    bentrok: BentrokGuru,
    maks_saran: int = 5,
) -> list[SaranPindah]:
    """
    Cari saran pemindahan/penukaran 1-langkah untuk menghilangkan bentrok guru.
    Memprioritaskan pemindahan yang tidak menimbulkan bentrok baru dan tidak memecah mapel.
    """
    slot_map = jadwal.slot_by_baris()

    # Bangun peta cepat: (baris, guru_no) -> set[kelas_kode]
    guru_di_baris: dict[tuple[int, int], set[str]] = defaultdict(set)
    for (kls, brs), kode in jadwal.sel.items():
        parsed = parse_kode_pelajaran(kode)
        if parsed:
            guru_di_baris[(brs, parsed[1])].add(kls)

    # Baris bisa_diisi per hari (untuk cek kontigu cepat)
    slots_per_hari: dict[str, list[int]] = defaultdict(list)
    for s in jadwal.slots:
        if s.bisa_diisi:
            slots_per_hari[s.hari].append(s.baris)
    for blist in slots_per_hari.values():
        blist.sort()

    def _kontigu_hari_aman(kls: str, hari: str, ganti: dict[int, str | None]) -> bool:
        blist = slots_per_hari.get(hari, [])
        posisi: dict[str, list[int]] = defaultdict(list)
        for idx, b in enumerate(blist):
            kd = ganti[b] if b in ganti else jadwal.sel.get((kls, b))
            if kd is not None:
                posisi[kd].append(idx)
        for idxs in posisi.values():
            if len(idxs) > 1 and (idxs[-1] - idxs[0] + 1) != len(idxs):
                return False
        return True

    kandidat: list[SaranPindah] = []
    guru_a = bentrok.guru_no
    hari_asal = bentrok.hari

    for kls, kode_asal in zip(bentrok.kelas_bentrok, bentrok.kode_list):
        for s in jadwal.slots:
            if not s.bisa_diisi or s.baris == bentrok.baris:
                continue
            kode_tujuan = jadwal.sel.get((kls, s.baris))
            if kode_tujuan == kode_asal:
                continue

            # Cek 1: guru_a tidak boleh sedang mengajar kelas lain di s.baris
            kelas_guru_a_di_tujuan = guru_di_baris.get((s.baris, guru_a), set()) - {kls}
            if kelas_guru_a_di_tujuan:
                continue

            # Cek 2: jika sel tujuan ada guru_b, guru_b tidak boleh sedang mengajar kelas lain di bentrok.baris
            parsed_b = parse_kode_pelajaran(kode_tujuan)
            if parsed_b:
                guru_b = parsed_b[1]
                if guru_b == guru_a:
                    continue
                kelas_guru_b_di_asal = guru_di_baris.get((bentrok.baris, guru_b), set()) - {kls}
                if kelas_guru_b_di_asal:
                    continue

            ganti = {bentrok.baris: kode_tujuan, s.baris: kode_asal}
            kontigu_ok = _kontigu_hari_aman(kls, hari_asal, ganti) and (
                s.hari == hari_asal or _kontigu_hari_aman(kls, s.hari, ganti)
            )

            kandidat.append(
                SaranPindah(
                    kelas=kls,
                    baris_asal=bentrok.baris,
                    baris_tujuan=s.baris,
                    hari_tujuan=s.hari,
                    jam_tujuan=s.jam_ke,
                    kode_asal=kode_asal,
                    kode_tujuan=kode_tujuan,
                    kontigu_aman=kontigu_ok,
                )
            )

    # Prioritaskan: kontigu_aman=True, lalu slot kosong, lalu hari yang sama, lalu urutan baris
    kandidat.sort(
        key=lambda x: (
            not x.kontigu_aman,
            x.kode_tujuan is not None,
            x.hari_tujuan != hari_asal,
            x.kelas,
            x.baris_tujuan,
        )
    )
    return kandidat[:maks_saran]
