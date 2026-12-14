"""Dialog Petunjuk Penggunaan Aplikasi Jadwalin Sekolah."""
from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

HTML_PETUNJUK = """
<h2>Petunjuk Penggunaan — Jadwalin Sekolah</h2>
<p>Aplikasi ini membantu menyusun, memeriksa bentrok, dan mengelola jadwal pelajaran SMP secara otomatis tanpa merusak format file Excel asli.</p>

<h3>1. Mulai Cepat (Impor, Proyek &amp; Ekspor)</h3>
<ul>
  <li><b>Impor Excel:</b> Buka file jadwal <code>.xlsx</code> sekolah Anda. Aplikasi otomatis membaca sheet kelas, daftar guru, kode mapel, dan mendeteksi bentrok.</li>
  <li><b>Simpan / Buka Proyek (<code>.jadwal.json</code>):</b> Simpan pekerjaan sementara lengkap dengan daftar kunci (🔒) agar bisa dilanjutkan kapan saja tanpa mengulang kunci dari awal.</li>
  <li><b>Ekspor Excel:</b> Menyimpan hasil ke file baru (<code>_REVISI.xlsx</code>) dengan mempertahankan warna, merge, dan tata letak asli (tidak menimpa file asli).</li>
  <li><b>PDF Induk / PDF Kelas / PDF Guru:</b> Cetak jadwal induk (1 lembar per tingkat), per kelas, atau per guru.</li>
</ul>

<h3>2. Mengedit Jadwal &amp; Tampilan</h3>
<ul>
  <li><b>Seret &amp; Lepas (Drag &amp; Drop):</b> Seret satu sel pelajaran ke sel lain untuk menukar jam secara manual (sel terkunci otomatis dilindungi).</li>
  <li><b>Klik Kanan pada Sel:</b> Kunci/Buka Kunci sel, <b>Uji Tukar (What-If)</b> untuk mengecek dampak tukar, atau Kosongkan Sel.</li>
  <li><b>Mode Detail / Mode Ringkas:</b> Beralih antara tampilan lengkap (kode + mapel + nama guru) atau ringkas (kode saja).</li>
  <li><b>Undo / Redo:</b> Batalkan atau ulangi perubahan kapan saja (<code>Ctrl+Z</code> / <code>Ctrl+Y</code>).</li>
  <li><b>Mode Terang / Mode Gelap:</b> Ganti tema warna aplikasi melalui tombol di bilah atas.</li>
</ul>

<h3>3. Mode Kunci (🔒)</h3>
<ul>
  <li><b>Kunci sebagian:</b> Hanya guru/kelas/hari/sel yang Anda kunci yang tetap diam saat <b>Susun Otomatis</b>; sel lainnya bebas digeser untuk menghilangkan bentrok.</li>
  <li><b>Kunci semua (cek saja):</b> Tidak ada sel yang diubah; hanya mengecek bentrok dan pelanggaran aturan.</li>
  <li><b>Bebas (susun total):</b> Semua sel bebas disusun ulang oleh solver.</li>
</ul>

<h3>4. Susun Otomatis &amp; Mengatasi Bentrok</h3>
<ul>
  <li><b>Tab Bentrok &amp; Masalah:</b> Menampilkan semua bentrok guru, bentrok ruang, dan mapel terpecah.</li>
  <li><b>Saran Pemindahan:</b> Di bawah setiap bentrok guru tersedia saran pindah. <b>Klik 1x</b> untuk melihat sel tujuan, <b>Klik 2x</b> untuk langsung menerapkan tukar.</li>
  <li><b>Susun Otomatis:</b> Menyelesaikan bentrok di seluruh sekolah secara otomatis dengan perubahan seminimal mungkin. Pratinjau perubahan selalu ditampilkan sebelum Anda klik <b>Terapkan</b>.</li>
  <li><b>Pengaturan Bobot:</b> Atur bobot prioritas, batas waktu solver, maks JP guru/hari, serta batas kapasitas ruang bersama (<b>Lab Komputer / J</b> dan <b>Lapangan PJOK / H</b>).</li>
</ul>

<h3>5. Kelola Guru, Request Libur, Rekap 24 JP &amp; Lab</h3>
<ul>
  <li><b>Panel Guru (kanan):</b> Tambah, sisip, ubah, hapus guru, atau <b>Urutkan Ulang 1..N</b> secara aman (kode di seluruh jadwal otomatis ikut diperbarui).</li>
  <li><b>Request Libur...:</b> Pilih guru dan centang hari yang diminta kosong — aplikasi akan mencarikan saran hari/jam pengganti bebas bentrok.</li>
  <li><b>Tab Rekap Beban Guru:</b> Cek total JP tiap guru terhadap target sertifikasi (default 24–30 JP), lengkap dengan rincian kelas dan hari libur.</li>
  <li><b>Tab Lab &amp; Olahraga:</b> Lihat jadwal pemakaian Lab Komputer dan Lapangan PJOK (hari, jam ke-, waktu, kelas, dan nama guru).</li>
</ul>

<h3>6. Pencarian Cepat</h3>
<ul>
  <li><b>Kotak Cari di Toolbar Atas:</b> Ketik kode (<code>E.31</code>), nama guru, mapel, atau kelas untuk menyorot sel yang cocok. Tekan <b>Enter</b> untuk melompat antar hasil.</li>
  <li><b>Kotak Cari di Panel Guru:</b> Filter guru berdasarkan nomor, nama, mapel, atau hari libur (mis. ketik <code>RABU</code>).</li>
</ul>

<hr>
<p style="text-align:center;"><i>Jadwalin Sekolah <b>v1.0.0</b> — Dibuat dengan ❤️ by <b>Anugh Studio</b></i></p>
"""


class HelpDialog(QDialog):
    """Jendela panduan penggunaan aplikasi berbahasa Indonesia."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Petunjuk Penggunaan — Jadwalin Sekolah")
        self.resize(680, 540)

        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setHtml(HTML_PETUNJUK)
        layout.addWidget(browser)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.accept)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
