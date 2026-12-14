"""Penyusun jadwal otomatis berbasis OR-Tools CP-SAT."""
from __future__ import annotations

import collections
from copy import deepcopy
from dataclasses import dataclass, field
from enum import Enum
import time
from typing import Callable

from ortools.sat.python import cp_model

from core.models import Jadwal, JenisKunci, Kunci, parse_kode_pelajaran
from core.validator import HasilValidasi, validasi_jadwal


class ModeKunci(str, Enum):
    KUNCI_SEMUA = "KUNCI_SEMUA"
    KUNCI_SEBAGIAN = "KUNCI_SEBAGIAN"
    BEBAS = "BEBAS"


@dataclass
class OpsiSolver:
    mode_kunci: ModeKunci = ModeKunci.KUNCI_SEBAGIAN
    batas_waktu: float = 60.0
    jumlah_worker: int = 8
    bobot_tetap: int = 10
    bobot_pindah_hari: int = -8
    # Aturan opsional
    guru_tidak_tersedia: dict[int, set[int]] = field(default_factory=dict)
    maks_jp_per_hari: dict[int, int] = field(default_factory=dict)
    maks_jp_per_hari_default: int | None = None
    maks_berturut: int | None = None
    mapel_dilarang_jam_terakhir: set[str] = field(default_factory=set)
    # Batas ruang/fasilitas bersama per huruf mapel (mis. {"J": 1, "H": 2})
    batas_ruang_mapel: dict[str, int] = field(default_factory=dict)


@dataclass
class HasilSolver:
    berhasil: bool
    status: str  # OPTIMAL, FEASIBLE, INFEASIBLE, UNKNOWN, KUNCI_SEMUA
    jadwal_baru: Jadwal | None
    sel_berubah: list[tuple[str, int, str | None, str | None]] = field(default_factory=list)
    kontigu_dilonggarkan: bool = False
    penjelasan_infeasible: list[str] = field(default_factory=list)
    validasi: HasilValidasi | None = None
    durasi_detik: float = 0.0


def _guru_dari_kode(kode: str) -> int:
    parsed = parse_kode_pelajaran(kode)
    if parsed is None:
        raise ValueError(f"Kode pelajaran tidak valid: {kode!r}")
    return parsed[1]


def _mapel_dari_kode(kode: str) -> str:
    parsed = parse_kode_pelajaran(kode)
    if parsed is None:
        raise ValueError(f"Kode pelajaran tidak valid: {kode!r}")
    return parsed[0]


def _deskripsi_kunci(k: Kunci, jadwal: Jadwal) -> str:
    slot_map = jadwal.slot_by_baris()
    if k.jenis == JenisKunci.SEL:
        kelas_kode, baris = k.target
        s = slot_map.get(baris)
        if s:
            return f"Kunci {s.hari} jam {s.jam_ke} {kelas_kode}"
        return f"Kunci sel ({kelas_kode}, baris {baris})"
    if k.jenis == JenisKunci.GURU:
        if isinstance(k.target, int):
            g = jadwal.guru.get(k.target)
            nama = f" ({g.nama})" if g else ""
            return f"Kunci guru nomor {k.target}{nama}"
        return f"Kunci guru {sorted(k.target)}"
    if k.jenis == JenisKunci.KELAS:
        return f"Kunci kelas {k.target}"
    if k.jenis == JenisKunci.HARI:
        return f"Kunci hari {k.target}"
    if k.jenis == JenisKunci.RENTANG:
        return f"Kunci rentang {k.target}"
    return f"Kunci {k.jenis.value}: {k.target}"


def kumpulkan_sel_terkunci(
    jadwal: Jadwal,
    kunci_list: list[Kunci],
) -> tuple[set[tuple[str, int]], dict[tuple[str, int], list[int]]]:
    """
    Hitung himpunan sel terkunci (kelas_kode, baris) dari daftar Kunci aktif.
    Kembalikan (fixed_set, asal_kunci_per_sel) di mana asal_kunci_per_sel memetakan
    setiap sel terkunci ke indeks-indeks kunci di kunci_list yang menguncinya.
    """
    fixed: set[tuple[str, int]] = set()
    asal: dict[tuple[str, int], list[int]] = collections.defaultdict(list)
    slot_map = jadwal.slot_by_baris()
    semua_pos = [pos for pos, val in jadwal.sel.items() if val is not None]

    for idx, k in enumerate(kunci_list):
        if not k.aktif:
            continue
        cocok: list[tuple[str, int]] = []
        if k.jenis == JenisKunci.SEL:
            pos = tuple(k.target)
            if pos in jadwal.sel and jadwal.sel[pos] is not None:
                cocok.append(pos)
        elif k.jenis == JenisKunci.GURU:
            target_set = {k.target} if isinstance(k.target, int) else set(k.target)
            for pos in semua_pos:
                kode = jadwal.sel[pos]
                if kode and _guru_dari_kode(kode) in target_set:
                    cocok.append(pos)
        elif k.jenis == JenisKunci.KELAS:
            target_set = (
                {k.target.upper()}
                if isinstance(k.target, str)
                else {str(c).upper() for c in k.target}
            )
            for pos in semua_pos:
                if pos[0].upper() in target_set:
                    cocok.append(pos)
        elif k.jenis == JenisKunci.HARI:
            target_set = (
                {k.target.upper()}
                if isinstance(k.target, str)
                else {str(h).upper() for h in k.target}
            )
            for pos in semua_pos:
                s = slot_map.get(pos[1])
                if s and s.hari.upper() in target_set:
                    cocok.append(pos)
        elif k.jenis == JenisKunci.RENTANG:
            # Target: (hari, jam_awal, jam_akhir) atau (baris_awal, baris_akhir)
            if len(k.target) == 3:
                hari_t, j1, j2 = k.target
                hari_u = str(hari_t).upper()
                for pos in semua_pos:
                    s = slot_map.get(pos[1])
                    if s and s.hari.upper() == hari_u and s.jam_ke is not None and j1 <= s.jam_ke <= j2:
                        cocok.append(pos)
            elif len(k.target) == 2:
                b1, b2 = k.target
                for pos in semua_pos:
                    if b1 <= pos[1] <= b2:
                        cocok.append(pos)

        for pos in cocok:
            fixed.add(pos)
            asal[pos].append(idx)

    return fixed, asal


def _bangun_dan_selesaikan(
    jadwal: Jadwal,
    fixed: set[tuple[str, int]],
    opsi: OpsiSolver,
    kontigu_wajib: bool,
    kunci_asumsi: list[tuple[int, set[tuple[str, int]]]] | None = None,
    cek_batal: Callable[[], bool] | None = None,
) -> tuple[int, cp_model.CpSolver, dict[tuple[str, int, str], cp_model.IntVar], dict[int, cp_model.IntVar]]:
    """Bangun model CP-SAT dan jalankan solver."""
    m = cp_model.CpModel()
    x: dict[tuple[str, int, str], cp_model.IntVar] = {}
    types: dict[str, collections.Counter[str]] = {}
    asumsi_vars: dict[int, cp_model.IntVar] = {}

    # Kelompokkan baris bisa_diisi per hari
    baris_per_hari: dict[str, list[int]] = collections.defaultdict(list)
    for s in jadwal.slots:
        if s.bisa_diisi:
            baris_per_hari[s.hari].append(s.baris)
    for blist in baris_per_hari.values():
        blist.sort()

    jam_terakhir_baris = {blist[-1] for blist in baris_per_hari.values() if blist}

    # Mode diagnosis INFEASIBLE dengan assumption literals:
    # Semua sel dijadikan variabel, dan setiap kunci aktif memaksa selnya tetap bernilai awal
    # hanya jika assumption literal-nya aktif.
    effective_fixed = set() if kunci_asumsi is not None else fixed

    # 1. Variabel per kelas
    for k in jadwal.kelas:
        P = [
            s.baris
            for s in jadwal.slots
            if s.bisa_diisi
            and jadwal.sel.get((k.kode, s.baris)) is not None
            and (k.kode, s.baris) not in effective_fixed
        ]
        L = collections.Counter(jadwal.sel[(k.kode, b)] for b in P)
        types[k.kode] = L
        for b in P:
            for t in L:
                x[(k.kode, b, t)] = m.NewBoolVar(f"x_{k.kode}_{b}_{t}")
        for b in P:
            m.Add(sum(x[(k.kode, b, t)] for t in L) == 1)
        for t, count in L.items():
            m.Add(sum(x[(k.kode, b, t)] for b in P) == count)

    # Jika mode diagnosis asumsi, tambahkan assumption literal per kunci
    if kunci_asumsi is not None:
        for kunci_idx, pos_set in kunci_asumsi:
            lit = m.NewBoolVar(f"assump_{kunci_idx}")
            asumsi_vars[kunci_idx] = lit
            m.AddAssumption(lit)
            for (kelas_kode, b) in pos_set:
                kode_awal = jadwal.sel.get((kelas_kode, b))
                if kode_awal and (kelas_kode, b, kode_awal) in x:
                    m.Add(x[(kelas_kode, b, kode_awal)] == 1).OnlyEnforceIf(lit)

    # 2. Tidak ada guru ganda pada baris waktu yang sama lintas semua kelas
    fixed_load: collections.Counter[tuple[int, int]] = collections.Counter()
    for (kelas_kode, b) in effective_fixed:
        kode = jadwal.sel.get((kelas_kode, b))
        if kode:
            fixed_load[(b, _guru_dari_kode(kode))] += 1

    # Jika ada bentrok pada sel yang dikunci sendiri (tanpa mode asumsi), model langsung infeasible
    for (b, g_no), cnt in fixed_load.items():
        if cnt > 1:
            m.Add(cnt <= 1)

    rows_by_teacher: dict[tuple[int, int], list[cp_model.IntVar]] = collections.defaultdict(list)
    for (kelas_kode, b, t), var in x.items():
        g_no = _guru_dari_kode(t)
        rows_by_teacher[(b, g_no)].append(var)

    for key, vs in rows_by_teacher.items():
        m.Add(sum(vs) + fixed_load[key] <= 1)

    # 2b. Batas ruangan / fasilitas bersama per huruf mapel (lintas semua kelas pada baris sama)
    if opsi.batas_ruang_mapel:
        fixed_mapel_load: collections.Counter[tuple[int, str]] = collections.Counter()
        for (kelas_kode, b) in effective_fixed:
            kode = jadwal.sel.get((kelas_kode, b))
            if kode:
                h = _mapel_dari_kode(kode)
                if h in opsi.batas_ruang_mapel:
                    fixed_mapel_load[(b, h)] += 1

        rows_by_mapel: dict[tuple[int, str], list[cp_model.IntVar]] = collections.defaultdict(list)
        for (kelas_kode, b, t), var in x.items():
            h = _mapel_dari_kode(t)
            if h in opsi.batas_ruang_mapel:
                rows_by_mapel[(b, h)].append(var)

        semua_kunci_mapel = set(rows_by_mapel.keys()) | set(fixed_mapel_load.keys())
        for (b, h) in semua_kunci_mapel:
            batas = opsi.batas_ruang_mapel[h]
            if batas > 0:
                m.Add(sum(rows_by_mapel.get((b, h), [])) + fixed_mapel_load.get((b, h), 0) <= batas)

    # 3. Aturan opsional: guru tidak tersedia & mapel dilarang jam terakhir
    for (kelas_kode, b, t), var in x.items():
        g_no = _guru_dari_kode(t)
        if b in opsi.guru_tidak_tersedia.get(g_no, set()):
            m.Add(var == 0)
        if opsi.mapel_dilarang_jam_terakhir and b in jam_terakhir_baris:
            if _mapel_dari_kode(t) in opsi.mapel_dilarang_jam_terakhir:
                m.Add(var == 0)

    # 4. Aturan opsional: maks JP guru per hari & maks jam berturut-turut
    if opsi.maks_jp_per_hari or opsi.maks_jp_per_hari_default is not None or opsi.maks_berturut is not None:
        semua_guru = set(jadwal.guru.keys())
        for g_no in semua_guru:
            maks_harian = opsi.maks_jp_per_hari.get(g_no, opsi.maks_jp_per_hari_default)
            for hari, blist in baris_per_hari.items():
                slot_exprs = []
                for b in blist:
                    vs = rows_by_teacher.get((b, g_no), [])
                    fl = fixed_load.get((b, g_no), 0)
                    slot_exprs.append(sum(vs) + fl)
                if maks_harian is not None:
                    m.Add(sum(slot_exprs) <= maks_harian)
                if opsi.maks_berturut is not None and len(slot_exprs) > opsi.maks_berturut:
                    w = opsi.maks_berturut + 1
                    for start in range(len(slot_exprs) - w + 1):
                        m.Add(sum(slot_exprs[start : start + w]) <= opsi.maks_berturut)

    # 5. Kontigu (berurutan) per kelas, per hari, per pelajaran
    penalti_kontigu: list[cp_model.IntVar] = []
    for k in jadwal.kelas:
        L = types[k.kode]
        if not L:
            continue
        for hari, blist in baris_per_hari.items():
            pos = [b for b in blist if jadwal.sel.get((k.kode, b)) is not None]
            for t in L:
                # Untuk setiap posisi: var jika bebas, True jika fixed dengan t sama, False jika fixed dengan t lain
                z: list[cp_model.IntVar | bool] = []
                for b in pos:
                    if (k.kode, b, t) in x:
                        z.append(x[(k.kode, b, t)])
                    elif (k.kode, b) in effective_fixed:
                        z.append(jadwal.sel.get((k.kode, b)) == t)
                    else:
                        z.append(False)

                for i in range(len(pos)):
                    for l in range(i + 2, len(pos)):
                        if z[i] is False or z[l] is False:
                            continue
                        for j in range(i + 1, l):
                            if z[j] is True:
                                continue
                            zi = 1 if z[i] is True else z[i]
                            zl = 1 if z[l] is True else z[l]
                            if z[j] is False:
                                if kontigu_wajib:
                                    m.Add(zi + zl <= 1)
                                else:
                                    pel = m.NewBoolVar("")
                                    m.Add(zi + zl - 1 <= pel)
                                    penalti_kontigu.append(pel)
                            else:
                                zj = z[j]
                                if kontigu_wajib:
                                    m.Add(zi + zl - 1 <= zj)
                                else:
                                    pel = m.NewBoolVar("")
                                    m.Add(zi + zl - 1 - zj <= pel)
                                    penalti_kontigu.append(pel)

    # 6. Objective (hanya jika bukan mode diagnosis asumsi)
    if kunci_asumsi is None:
        obj = [
            opsi.bobot_tetap * var
            for (kelas_kode, b, t), var in x.items()
            if jadwal.sel.get((kelas_kode, b)) == t
        ]
        for k in jadwal.kelas:
            L = types[k.kode]
            for hari, blist in baris_per_hari.items():
                for t in L:
                    cur = sum(
                        1
                        for b in blist
                        if jadwal.sel.get((k.kode, b)) == t and (k.kode, b) not in effective_fixed
                    )
                    vs = [x[(k.kode, b, t)] for b in blist if (k.kode, b, t) in x]
                    if not vs:
                        continue
                    dev = m.NewIntVar(0, len(blist), "")
                    m.Add(dev >= sum(vs) - cur)
                    m.Add(dev >= cur - sum(vs))
                    obj.append(opsi.bobot_pindah_hari * dev)
        for pel in penalti_kontigu:
            obj.append(-50 * pel)
        m.Maximize(sum(obj))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = opsi.batas_waktu
    solver.parameters.num_workers = 1 if kunci_asumsi is not None else opsi.jumlah_worker

    if cek_batal is not None:
        class _CancelCallback(cp_model.CpSolverSolutionCallback):
            def on_solution_callback(self) -> None:
                if cek_batal():
                    self.StopSearch()

        status = solver.Solve(m, _CancelCallback())
    else:
        status = solver.Solve(m)

    return status, solver, x, asumsi_vars


def _jelaskan_infeasible(jadwal: Jadwal, opsi: OpsiSolver) -> list[str]:
    """Jalankan ulang dengan assumption literals untuk menemukan kunci yang bertentangan."""
    kunci_aktif = [(idx, k) for idx, k in enumerate(jadwal.kunci) if k.aktif]
    if not kunci_aktif:
        return ["Tidak ditemukan solusi meskipun tanpa kunci aktif (periksa aturan tambahan/ketersediaan guru)."]

    kunci_asumsi: list[tuple[int, set[tuple[str, int]]]] = []
    for idx, k in kunci_aktif:
        pos_set, _ = kumpulkan_sel_terkunci(jadwal, [k])
        if pos_set:
            kunci_asumsi.append((idx, pos_set))

    if not kunci_asumsi:
        return ["Tidak ditemukan solusi (kunci aktif tidak mengenai sel pelajaran)."]

    opsi_diag = deepcopy(opsi)
    opsi_diag.batas_waktu = min(opsi.batas_waktu, 15.0)
    status, solver, _x, asumsi_vars = _bangun_dan_selesaikan(
        jadwal,
        fixed=set(),
        opsi=opsi_diag,
        kontigu_wajib=True,
        kunci_asumsi=kunci_asumsi,
    )
    if status != cp_model.INFEASIBLE:
        return ["Kunci-kunci yang dipilih saling bertentangan dengan aturan kontigu atau ketersediaan guru."]

    var_to_idx = {v.Index(): idx for idx, v in asumsi_vars.items()}
    konflik_idx = [var_to_idx[lit] for lit in solver.SufficientAssumptionsForInfeasibility() if lit in var_to_idx]
    if not konflik_idx:
        return ["Model tidak memiliki solusi karena batasan wajib tidak dapat dipenuhi bersamaan."]

    daftar = [_deskripsi_kunci(jadwal.kunci[i], jadwal) for i in konflik_idx]
    if len(daftar) == 1:
        return [f"{daftar[0]} tidak dapat dipenuhi bersama aturan jadwal."]
    return [f"{' dan '.join(daftar)} saling bertentangan."]


def susun_jadwal(
    jadwal: Jadwal,
    opsi: OpsiSolver | None = None,
    cek_batal: Callable[[], bool] | None = None,
) -> HasilSolver:
    """Susun ulang jadwal otomatis sesuai mode kunci dan aturan yang dipilih."""
    t0 = time.perf_counter()
    opts = opsi or OpsiSolver()

    # Mode KUNCI_SEMUA: tidak ada perubahan, hanya validasi
    if opts.mode_kunci == ModeKunci.KUNCI_SEMUA:
        salinan = deepcopy(jadwal)
        val = validasi_jadwal(salinan)
        return HasilSolver(
            berhasil=True,
            status="KUNCI_SEMUA",
            jadwal_baru=salinan,
            sel_berubah=[],
            validasi=val,
            durasi_detik=time.perf_counter() - t0,
        )

    if opts.mode_kunci == ModeKunci.BEBAS:
        fixed: set[tuple[str, int]] = set()
    else:
        fixed, _ = kumpulkan_sel_terkunci(jadwal, jadwal.kunci)

    # Percobaan 1: kontigu sebagai wajib
    kontigu_dilonggarkan = False
    status, solver, x, _ = _bangun_dan_selesaikan(
        jadwal, fixed=fixed, opsi=opts, kontigu_wajib=True, cek_batal=cek_batal
    )

    # Percobaan 2: jika INFEASIBLE, coba kontigu sebagai penalti lunak
    if status == cp_model.INFEASIBLE:
        status_soft, solver_soft, x_soft, _ = _bangun_dan_selesaikan(
            jadwal, fixed=fixed, opsi=opts, kontigu_wajib=False, cek_batal=cek_batal
        )
        if status_soft in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            status, solver, x = status_soft, solver_soft, x_soft
            kontigu_dilonggarkan = True
        else:
            penjelasan = _jelaskan_infeasible(jadwal, opts)
            return HasilSolver(
                berhasil=False,
                status="INFEASIBLE",
                jadwal_baru=None,
                penjelasan_infeasible=penjelasan,
                durasi_detik=time.perf_counter() - t0,
            )

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return HasilSolver(
            berhasil=False,
            status="UNKNOWN",
            jadwal_baru=None,
            penjelasan_infeasible=["Solver tidak menemukan solusi dalam batas waktu yang ditentukan."],
            durasi_detik=time.perf_counter() - t0,
        )

    jadwal_baru = deepcopy(jadwal)
    sel_berubah: list[tuple[str, int, str | None, str | None]] = []
    for (kelas_kode, b, t), var in x.items():
        if solver.Value(var):
            lama = jadwal.sel.get((kelas_kode, b))
            jadwal_baru.sel[(kelas_kode, b)] = t
            if lama != t:
                sel_berubah.append((kelas_kode, b, lama, t))

    val = validasi_jadwal(
        jadwal_baru,
        penugasan_acuan=jadwal.hitung_penugasan(),
        batas_ruang_mapel=opts.batas_ruang_mapel or None,
    )
    status_str = "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE"
    return HasilSolver(
        berhasil=True,
        status=status_str,
        jadwal_baru=jadwal_baru,
        sel_berubah=sel_berubah,
        kontigu_dilonggarkan=kontigu_dilonggarkan,
        validasi=val,
        durasi_detik=time.perf_counter() - t0,
    )
