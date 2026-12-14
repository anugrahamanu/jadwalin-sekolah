"""Pengelolaan daftar guru dan penomoran ulang 1..N yang aman."""
from __future__ import annotations

from dataclasses import dataclass

from core.models import Guru, Jadwal, JenisKunci, parse_kode_pelajaran


@dataclass(frozen=True)
class SelButuhPengganti:
    kelas: str
    baris: int
    kode_lama: str
    guru_lama: Guru


@dataclass(frozen=True)
class InfoHariGuru:
    guru: Guru
    total_jp: int
    hari_mengajar: tuple[str, ...]
    hari_libur: tuple[str, ...]


def ringkasan_hari_guru(jadwal: Jadwal) -> dict[int, InfoHariGuru]:
    """Hitung total JP, hari mengajar, dan hari libur/kosong untuk setiap guru."""
    urutan_hari = list(dict.fromkeys(s.hari for s in jadwal.slots if s.bisa_diisi))
    slot_map = jadwal.slot_by_baris()

    jp_per_guru: dict[int, int] = {no: 0 for no in jadwal.guru}
    hari_per_guru: dict[int, set[str]] = {no: set() for no in jadwal.guru}

    for (_kls, baris), kode in jadwal.sel.items():
        parsed = parse_kode_pelajaran(kode)
        if not parsed:
            continue
        g_no = parsed[1]
        if g_no not in jadwal.guru:
            continue
        jp_per_guru[g_no] += 1
        s = slot_map.get(baris)
        if s:
            hari_per_guru[g_no].add(s.hari)

    hasil: dict[int, InfoHariGuru] = {}
    for no, g in sorted(jadwal.guru.items()):
        mengajar = tuple(h for h in urutan_hari if h in hari_per_guru[no])
        libur = tuple(h for h in urutan_hari if h not in hari_per_guru[no])
        hasil[no] = InfoHariGuru(
            guru=g,
            total_jp=jp_per_guru[no],
            hari_mengajar=mengajar,
            hari_libur=libur,
        )
    return hasil


@dataclass(frozen=True)
class RekapBebanGuru:
    guru: Guru
    total_jp: int
    rincian_kelas: dict[str, int]
    hari_mengajar: tuple[str, ...]
    hari_libur: tuple[str, ...]
    status: str  # "0 JP", "Kurang", "Ideal", "Berlebih"

    def rincian_teks(self) -> str:
        if not self.rincian_kelas:
            return "-"
        return ", ".join(f"{kls} ({jp})" for kls, jp in sorted(self.rincian_kelas.items()))


def rekap_beban_guru(
    jadwal: Jadwal,
    target_min_jp: int = 24,
    target_maks_jp: int = 30,
) -> list[RekapBebanGuru]:
    """Hitung rekap beban mengajar tiap guru (total JP, rincian kelas, hari libur, dan status target JP)."""
    info_hari = ringkasan_hari_guru(jadwal)
    rincian: dict[int, dict[str, int]] = {no: {} for no in jadwal.guru}

    for (kls, _baris), kode in jadwal.sel.items():
        parsed = parse_kode_pelajaran(kode)
        if not parsed:
            continue
        g_no = parsed[1]
        if g_no in rincian:
            rincian[g_no][kls] = rincian[g_no].get(kls, 0) + 1

    hasil: list[RekapBebanGuru] = []
    for no in sorted(jadwal.guru.keys()):
        info = info_hari[no]
        jp = info.total_jp
        if jp == 0:
            status = "0 JP"
        elif jp < target_min_jp:
            status = f"Kurang (<{target_min_jp} JP)"
        elif jp > target_maks_jp:
            status = f"Berlebih (>{target_maks_jp} JP)"
        else:
            status = f"Ideal ({target_min_jp}-{target_maks_jp} JP)"

        hasil.append(
            RekapBebanGuru(
                guru=info.guru,
                total_jp=jp,
                rincian_kelas=rincian[no],
                hari_mengajar=info.hari_mengajar,
                hari_libur=info.hari_libur,
                status=status,
            )
        )
    return hasil


def _snapshot_nama_guru_per_sel(jadwal: Jadwal) -> dict[tuple[str, int], str]:
    """Catat nama guru untuk setiap sel terisi sebelum perubahan nomor."""
    snap: dict[tuple[str, int], str] = {}
    for pos, kode in jadwal.sel.items():
        if kode is None:
            continue
        parsed = parse_kode_pelajaran(kode)
        if parsed is None:
            continue
        _, guru_no = parsed
        guru = jadwal.guru.get(guru_no)
        if guru is not None:
            snap[pos] = guru.nama
    return snap


def verifikasi_integritas_guru(
    snap_sebelum: dict[tuple[str, int], str],
    jadwal: Jadwal,
    abaikan_sel: set[tuple[str, int]] | None = None,
) -> None:
    """Pastikan setiap sel terisi tetap menunjuk nama guru yang sama."""
    abaikan = abaikan_sel or set()
    for pos, nama_lama in snap_sebelum.items():
        if pos in abaikan:
            continue
        kode_baru = jadwal.sel.get(pos)
        parsed = parse_kode_pelajaran(kode_baru)
        if parsed is None:
            raise RuntimeError(
                f"Integritas gagal di {pos}: sel menjadi tidak valid ({kode_baru!r}), "
                f"sebelumnya guru '{nama_lama}'."
            )
        _, guru_no_baru = parsed
        guru_baru = jadwal.guru.get(guru_no_baru)
        if guru_baru is None or guru_baru.nama != nama_lama:
            nama_baru = guru_baru.nama if guru_baru else "<tidak ditemukan>"
            raise RuntimeError(
                f"Integritas gagal di {pos}: guru berubah dari '{nama_lama}' menjadi '{nama_baru}'."
            )


def _terapkan_pemetaan_nomor(jadwal: Jadwal, peta_nomor: dict[int, int]) -> None:
    """Perbarui nomor di jadwal.guru, jadwal.sel, dan jadwal.kunci berdasarkan peta_nomor."""
    guru_baru: dict[int, Guru] = {}
    for no_lama, g in jadwal.guru.items():
        if no_lama not in peta_nomor:
            continue
        no_baru = peta_nomor[no_lama]
        guru_baru[no_baru] = Guru(nomor=no_baru, nama=g.nama, mapel_teks=g.mapel_teks)
    jadwal.guru = guru_baru

    for pos, kode in list(jadwal.sel.items()):
        if kode is None:
            continue
        parsed = parse_kode_pelajaran(kode)
        if parsed is None:
            continue
        huruf, no_lama = parsed
        if no_lama in peta_nomor:
            jadwal.sel[pos] = f"{huruf}.{peta_nomor[no_lama]}"

    for k in jadwal.kunci:
        if k.jenis == JenisKunci.GURU:
            if isinstance(k.target, int) and k.target in peta_nomor:
                k.target = peta_nomor[k.target]
            elif isinstance(k.target, (list, tuple, set)):
                mapped = [peta_nomor[n] for n in k.target if n in peta_nomor]
                k.target = type(k.target)(mapped)


def urutkan_ulang_guru(jadwal: Jadwal, urutan_nomor_lama: list[int] | None = None) -> dict[int, int]:
    """
    Urutkan ulang nomor guru menjadi 1..N tanpa loncat.
    Kembalikan peta {nomor_lama: nomor_baru} dan verifikasi integritas tiap sel.
    """
    snap = _snapshot_nama_guru_per_sel(jadwal)
    if urutan_nomor_lama is None:
        urutan = sorted(jadwal.guru.keys())
    else:
        if set(urutan_nomor_lama) != set(jadwal.guru.keys()) or len(urutan_nomor_lama) != len(jadwal.guru):
            raise ValueError("urutan_nomor_lama harus memuat semua nomor guru tepat satu kali.")
        urutan = list(urutan_nomor_lama)

    peta_nomor = {no_lama: idx for idx, no_lama in enumerate(urutan, start=1)}
    _terapkan_pemetaan_nomor(jadwal, peta_nomor)
    verifikasi_integritas_guru(snap, jadwal)
    return peta_nomor


def tambah_guru(
    jadwal: Jadwal,
    nama: str,
    mapel_teks: str,
    posisi: int | None = None,
) -> Guru:
    """
    Tambah guru baru. Jika posisi diberikan (1..N+1), sisipkan di posisi tersebut
    dan geser guru lain secara aman dengan penomoran ulang 1..N+1.
    """
    nama_clean = nama.strip()
    if not nama_clean:
        raise ValueError("Nama guru tidak boleh kosong.")

    snap = _snapshot_nama_guru_per_sel(jadwal)
    sorted_keys = sorted(jadwal.guru.keys())

    if posisi is None or posisi > len(sorted_keys):
        no_baru = (max(sorted_keys) + 1) if sorted_keys else 1
        guru_baru = Guru(nomor=no_baru, nama=nama_clean, mapel_teks=mapel_teks.strip())
        jadwal.guru[no_baru] = guru_baru
        # Rapikan jika ada loncatan nomor sebelumnya
        if sorted_keys and sorted_keys != list(range(1, len(sorted_keys) + 1)):
            peta = urutkan_ulang_guru(jadwal)
            return jadwal.guru[peta[no_baru]]
        verifikasi_integritas_guru(snap, jadwal)
        return guru_baru

    if posisi < 1:
        raise ValueError("Posisi penyisipan minimal 1.")

    # Bangun pemetaan baru: guru sebelum posisi -> 1..posisi-1, guru >= posisi -> posisi+1..N+1
    peta_nomor: dict[int, int] = {}
    for idx, no_lama in enumerate(sorted_keys, start=1):
        peta_nomor[no_lama] = idx if idx < posisi else idx + 1

    _terapkan_pemetaan_nomor(jadwal, peta_nomor)
    guru_baru = Guru(nomor=posisi, nama=nama_clean, mapel_teks=mapel_teks.strip())
    jadwal.guru[posisi] = guru_baru
    verifikasi_integritas_guru(snap, jadwal)
    return guru_baru


def ubah_guru(
    jadwal: Jadwal,
    nomor: int,
    nama: str | None = None,
    mapel_teks: str | None = None,
) -> Guru:
    """Ubah nama dan/atau keterangan mapel guru tanpa mengubah nomornya."""
    if nomor not in jadwal.guru:
        raise KeyError(f"Guru dengan nomor {nomor} tidak ditemukan.")
    lama = jadwal.guru[nomor]
    nama_baru = lama.nama if nama is None else nama.strip()
    if not nama_baru:
        raise ValueError("Nama guru tidak boleh kosong.")
    mapel_baru = lama.mapel_teks if mapel_teks is None else mapel_teks.strip()
    baru = Guru(nomor=nomor, nama=nama_baru, mapel_teks=mapel_baru)
    jadwal.guru[nomor] = baru
    return baru


def ubah_nomor_guru(
    jadwal: Jadwal,
    nomor_lama: int,
    nomor_baru: int,
) -> dict[int, int]:
    """
    Pindahkan nomor urut guru dari nomor_lama ke posisi nomor_baru (1..N).
    Semua kode HURUF.NOMOR di jadwal dan kunci guru diperbarui otomatis dan diverifikasi aman.
    """
    if nomor_lama not in jadwal.guru:
        raise KeyError(f"Guru dengan nomor {nomor_lama} tidak ditemukan.")
    urutan = sorted(jadwal.guru.keys())
    if not (1 <= nomor_baru <= len(urutan)):
        raise ValueError(f"Nomor urut baru harus antara 1 dan {len(urutan)}.")
    urutan.remove(nomor_lama)
    urutan.insert(nomor_baru - 1, nomor_lama)
    return urutkan_ulang_guru(jadwal, urutan_nomor_lama=urutan)


def hapus_guru(
    jadwal: Jadwal,
    nomor: int,
    urutkan_ulang: bool = True,
) -> list[SelButuhPengganti]:
    """
    Hapus guru dari tabel guru.
    - Semua jam milik guru tersebut dikosongkan (None) dan dikembalikan sebagai daftar SelButuhPengganti.
    - Jika urutkan_ulang=True, nomor guru dirapatkan kembali ke 1..N dan seluruh sel diverifikasi.
    """
    if nomor not in jadwal.guru:
        raise KeyError(f"Guru dengan nomor {nomor} tidak ditemukan.")

    guru_dihapus = jadwal.guru[nomor]
    snap = _snapshot_nama_guru_per_sel(jadwal)
    butuh_pengganti: list[SelButuhPengganti] = []
    sel_dikosongkan: set[tuple[str, int]] = set()

    for pos, kode in list(jadwal.sel.items()):
        if kode is None:
            continue
        parsed = parse_kode_pelajaran(kode)
        if parsed and parsed[1] == nomor:
            butuh_pengganti.append(
                SelButuhPengganti(
                    kelas=pos[0],
                    baris=pos[1],
                    kode_lama=kode,
                    guru_lama=guru_dihapus,
                )
            )
            jadwal.sel[pos] = None
            sel_dikosongkan.add(pos)

    del jadwal.guru[nomor]

    # Hapus guru yang dihapus dari target kunci GURU
    for k in jadwal.kunci:
        if k.jenis == JenisKunci.GURU:
            if k.target == nomor:
                k.aktif = False
            elif isinstance(k.target, (list, tuple, set)):
                sisa = [n for n in k.target if n != nomor]
                k.target = type(k.target)(sisa)

    if urutkan_ulang:
        urutkan_ulang_guru(jadwal)

    verifikasi_integritas_guru(snap, jadwal, abaikan_sel=sel_dikosongkan)
    return butuh_pengganti
