"""Dialog pengaturan bobot objective dan batas waktu solver."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSpinBox,
)

from core.solver import OpsiSolver


class SettingsDialog(QDialog):
    """Mengatur bobot tetap, bobot pindah hari, dan batas waktu solver."""

    def __init__(self, opsi: OpsiSolver, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pengaturan Bobot & Solver")
        layout = QFormLayout(self)

        self.sp_tetap = QSpinBox()
        self.sp_tetap.setRange(0, 100)
        self.sp_tetap.setValue(opsi.bobot_tetap)
        layout.addRow("Bobot sel tetap sama (+):", self.sp_tetap)

        self.sp_pindah = QSpinBox()
        self.sp_pindah.setRange(-100, 0)
        self.sp_pindah.setValue(opsi.bobot_pindah_hari)
        layout.addRow("Penalti pindah hari (-):", self.sp_pindah)

        self.sp_waktu = QSpinBox()
        self.sp_waktu.setRange(5, 600)
        self.sp_waktu.setValue(int(opsi.batas_waktu))
        layout.addRow("Batas waktu solver (detik):", self.sp_waktu)

        self.sp_maks_jp = QSpinBox()
        self.sp_maks_jp.setRange(0, 12)
        self.sp_maks_jp.setSpecialValueText("Tidak dibatasi")
        self.sp_maks_jp.setValue(opsi.maks_jp_per_hari_default or 0)
        layout.addRow("Maks JP guru per hari:", self.sp_maks_jp)

        self.sp_lab_j = QSpinBox()
        self.sp_lab_j.setRange(0, 18)
        self.sp_lab_j.setSpecialValueText("Tidak dibatasi")
        self.sp_lab_j.setValue(opsi.batas_ruang_mapel.get("J", 0))
        layout.addRow("Maks kelas Lab Informatika (J) bersamaan:", self.sp_lab_j)

        self.sp_lap_h = QSpinBox()
        self.sp_lap_h.setRange(0, 18)
        self.sp_lap_h.setSpecialValueText("Tidak dibatasi")
        self.sp_lap_h.setValue(opsi.batas_ruang_mapel.get("H", 0))
        layout.addRow("Maks kelas Lapangan PJOK (H) bersamaan:", self.sp_lap_h)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def terapkan_ke(self, opsi: OpsiSolver) -> None:
        opsi.bobot_tetap = self.sp_tetap.value()
        opsi.bobot_pindah_hari = self.sp_pindah.value()
        opsi.batas_waktu = float(self.sp_waktu.value())
        maks_jp = self.sp_maks_jp.value()
        opsi.maks_jp_per_hari_default = maks_jp if maks_jp > 0 else None
        for huruf, spin in (("J", self.sp_lab_j), ("H", self.sp_lap_h)):
            val = spin.value()
            if val > 0:
                opsi.batas_ruang_mapel[huruf] = val
            else:
                opsi.batas_ruang_mapel.pop(huruf, None)
