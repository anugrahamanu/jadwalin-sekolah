"""Riwayat versi jadwal otomatis (simpan & muat snapshot .jadwal.json)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from core.models import Jadwal
from core.project_io import muat_proyek, simpan_proyek


class RiwayatVersi:
    """Mengelola folder riwayat versi otomatis setiap kali perubahan diterapkan."""

    def __init__(self, folder: str | Path) -> None:
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    def simpan_versi(self, jadwal: Jadwal, label: str = "revisi") -> Path:
        jadwal.waktu_simpan = datetime.now().isoformat(timespec="seconds")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_label = "".join(c if c.isalnum() or c in "-_" else "_" for c in label)
        path = self.folder / f"v{jadwal.versi:03d}_{stamp}_{safe_label}.jadwal.json"
        return simpan_proyek(jadwal, path)

    def daftar_versi(self) -> list[Path]:
        return sorted(self.folder.glob("*.jadwal.json"))

    def muat_versi(self, path: str | Path) -> Jadwal:
        return muat_proyek(path)
