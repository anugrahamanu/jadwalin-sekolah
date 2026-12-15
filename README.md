# Jadwalin Sekolah (v1.0.0)

> **🇮🇩 Bahasa Indonesia** | **🇬🇧 English** (scroll down)

---

## 🇮🇩 Bahasa Indonesia

**Jadwalin Sekolah** adalah aplikasi desktop (Windows & Linux) untuk membantu sekolah (SMP) menyusun, memeriksa bentrok, dan mengelola jadwal pelajaran secara otomatis menggunakan **OR-Tools CP-SAT** tanpa merusak format file Excel asli.

### Fitur Utama
- **Impor & Ekspor Excel (`.xlsx`)**: Membaca jadwal asli, mempertahankan warna/merge/gaya sel saat diekspor ke `<nama>_REVISI.xlsx` (tidak menimpa file asli), serta mendukung **Buat Jadwal Baru dari Nol**.
- **Deteksi Bentrok & Saran Pindah**: Mendeteksi bentrok guru lintas kelas/sheet, mapel terpecah, kode tidak valid, dan bentrok ruang bersama (**Lab Komputer / Lapangan PJOK**), lengkap dengan saran pindah 1-klik.
- **Susun Otomatis & Mode Kunci (`🔒`)**: Mode *Kunci Semua*, *Kunci Sebagian* (Guru / Kelas / Hari / Sel), dan *Bebas* dengan prinsip perubahan seminimal mungkin serta penjelasan jika `INFEASIBLE`.
- **Kelola Guru & Rekap 24 JP**: Tambah, sisip, ubah nomor urut guru (`1..N`) secara aman, **Request Hari Libur Guru** + saran hari pengganti, info **Hari Libur**, dan tab **Rekap Beban Guru (Cek 24 JP / Sertifikasi)**.
- **Ekspor PDF & Riwayat Versi**: Ekspor **PDF Induk** (A4 Landscape), **PDF Per Kelas**, **PDF Per Guru**, simpan/buka proyek `.jadwal.json`, **Riwayat Versi** (restore 1-klik), Undo/Redo, Pencarian Cepat, serta **Mode Terang & Mode Gelap**.

### Persyaratan Sistem (System Requirements)
| Komponen | Minimal | Rekomendasi |
|---|---|---|
| **Sistem Operasi** | Windows 10 (64-bit) / Linux 64-bit (`x86_64`, **GLIBC ≥ 2.35**) | Windows 11 (64-bit) / MX Linux 23+, Ubuntu 22.04+, Linux Mint 21+, Debian 12+ |
| **Prosesor (CPU)** | Dual-Core 64-bit (Intel Core i3 / AMD Ryzen 3 / setara) | Quad-Core+ (Intel Core i5 / AMD Ryzen 5+, optimal untuk solver CP-SAT multi-thread) |
| **RAM** | 4 GB | 8 GB atau lebih |
| **Penyimpanan** | 300 MB ruang kosong | 500 MB ruang kosong (SSD) |
| **Resolusi Layar** | 1280 × 720 (HD) | 1366 × 768 / 1920 × 1080 (Full HD) |

### Cara Memasang (Windows 10 / 11 — 64-bit)
**Syarat sistem:** Windows 10 (64-bit) atau Windows 11 (64-bit). *(Tidak mendukung Windows 7/8/8.1 maupun 32-bit.)*

1. Buka halaman **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Unduh file **`JadwalinSekolah_Setup.exe`**.
3. Klik ganda `JadwalinSekolah_Setup.exe` → ikuti wizard (**Next → Pilih folder → Centang shortcut Desktop → Install → Finish**).
4. Buka aplikasi **Jadwalin Sekolah** dari Desktop atau Start Menu.

### Cara Memasang di Linux (Lengkap)
**Distro Linux yang didukung (64-bit `x86_64`):**
- **Debian / Ubuntu (`apt`):** MX Linux, Ubuntu (22.04+), Linux Mint, Debian (12+), Pop!_OS, Zorin OS, Elementary OS.
- **Fedora / RHEL (`dnf`):** Fedora Workstation, Rocky Linux, AlmaLinux.
- **Arch (`pacman`):** Arch Linux, Manjaro, EndeavourOS.
- **openSUSE (`zypper`):** openSUSE Leap / Tumbleweed.

#### Cara 1 — Paket `.deb` (Direkomendasikan untuk MX Linux, Debian, Ubuntu, Linux Mint)
1. Unduh **`jadwalin-sekolah_1.0.0_amd64.deb`** dari **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Buka terminal di folder `Downloads` (tempat file diunduh), lalu jalankan:
   ```bash
   sudo apt update
   sudo apt install -y ./jadwalin-sekolah_1.0.0_amd64.deb
   ```
   *(Dependensi grafis Qt6 seperti `libxcb-cursor0`, `libegl1`, `libgl1`, dan pintasan menu aplikasi akan terpasang otomatis.)*
3. Buka **Jadwalin Sekolah** dari **Menu Aplikasi → Education / Office**, atau ketik `jadwalin-sekolah` di terminal.
4. **Cara Uninstall (jika perlu):**
   ```bash
   sudo apt remove -y jadwalin-sekolah
   ```

#### Cara 2 — AppImage (Semua Distro Linux: Fedora, Arch/Manjaro, openSUSE, MX Linux, dll.)
1. Unduh **`JadwalinSekolah-x86_64.AppImage`** dari **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Beri izin eksekusi (klik kanan file → **Properties → Permissions → Allow executing file as program**), atau lewat terminal:
   ```bash
   chmod +x JadwalinSekolah-x86_64.AppImage
   ```
3. Pasang library pendukung Qt6 (jika belum ada di sistem):
   - **MX Linux / Debian / Ubuntu / Mint:**
     ```bash
     sudo apt update && sudo apt install -y libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0 libfuse2
     ```
   - **Fedora:**
     ```bash
     sudo dnf install -y xcb-util-cursor mesa-libEGL mesa-libGL libxkbcommon-x11 fuse-libs
     ```
   - **Arch / Manjaro:**
     ```bash
     sudo pacman -S --needed xcb-util-cursor mesa libxkbcommon-x11 fuse2
     ```
4. Jalankan aplikasi (klik ganda atau lewat terminal):
   ```bash
   ./JadwalinSekolah-x86_64.AppImage
   ```
   *(Jika muncul error FUSE di Debian/MX Linux terbaru, jalankan tanpa FUSE dengan: `./JadwalinSekolah-x86_64.AppImage --appimage-extract-and-run`)*

#### Cara 3 — Menjalankan dari Kode Sumber (*Source Code*)
```bash
git clone https://github.com/anugrahamanu/jadwalin-sekolah.git
cd jadwalin-sekolah
sudo apt update && sudo apt install -y python3-venv python3-pip libxcb-cursor0 libegl1 libgl1
python3 -m venv .venv
source .venv/bin/activate
pip install openpyxl ortools PySide6 reportlab

# Jalankan langsung:
python app.py
```

### Jika Aplikasi Tidak Bisa Dibuka (Troubleshooting)
- **Windows muncul *"Windows protected your PC"* (SmartScreen):** Klik **More info** → klik **Run anyway** (normal untuk aplikasi indie yang belum memiliki sertifikat berbayar).
- **Linux `.AppImage` tidak merespons saat diklik ganda:** Pastikan sudah diberi izin eksekusi (`chmod +x JadwalinSekolah-x86_64.AppImage`) atau jalankan tanpa FUSE:
  ```bash
  ./JadwalinSekolah-x86_64.AppImage --appimage-extract-and-run
  ```
- **Linux muncul error `xcb` / `qt.qpa.plugin` / `libxcb-cursor`:** Pasang library grafis Qt6:
  ```bash
  sudo apt update && sudo apt install -y libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0
  ```
- **Linux muncul error `GLIBC_2.38 not found` (Debian 12 / MX Linux 23 / Ubuntu 22.04 atau Linux lama):**
  - Cara cek versi GLIBC di terminal Linux Anda:
    ```bash
    ldd --version
    ```
    *(Lihat angka versi pada baris pertama, mis. `ldd (Debian GLIBC 2.36...)` → berarti versi GLIBC Anda `2.36`.)*
  - Paket `.deb` & `.AppImage` terbaru sudah dibangun dengan **Ubuntu 22.04 (GLIBC 2.35)** sehingga kompatibel di Debian 12 / MX Linux 23 (GLIBC 2.36) ke atas. Unduh ulang file terbaru dari **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
  - Jika sistem Anda memakai distro sangat lama (**GLIBC < 2.35**), jangan paksa upgrade GLIBC sistem — cukup jalankan langsung dari **kode sumber** (Cara 3 di atas) menggunakan `python3 -m venv .venv` dan `python app.py`.
- **Masih gagal dibuka di Linux?** Jalankan dari terminal (`jadwalin-sekolah` atau `./JadwalinSekolah-x86_64.AppImage`) untuk melihat pesan error-nya, lalu laporkan di tab **[Issues](https://github.com/anugrahamanu/jadwalin-sekolah/issues)**.

### FAQ (Pertanyaan yang Sering Diajukan)
1. **Apakah file Excel asli saya akan rusak atau tertimpa?**  
   Tidak. Saat klik **Ekspor Excel**, aplikasi otomatis membuat file baru (`<nama>_REVISI.xlsx`) dan hanya mengubah nilai sel pelajaran tanpa merusak warna, merge, atau lebar kolom asli.
2. **Apa fungsi Mode Kunci (`🔒`)?**  
   Untuk menandai guru, kelas, hari, atau sel tertentu agar **tidak berubah** saat Anda menjalankan **Susun Otomatis** sekaligus melindunginya dari edit manual yang tidak sengaja.
3. **Kenapa saat klik *Susun Otomatis* hasilnya *"Status: OPTIMAL, tidak ada sel yang berubah"*?**  
   Karena solver bekerja dengan prinsip **perubahan seminimal mungkin**. Jika jadwal saat ini sudah bebas bentrok dan tidak melanggar aturan apa pun, mempertahankan jadwal sekarang sudah merupakan solusi optimal.
4. **Apa bedanya *Simpan/Buka Proyek* (`.jadwal.json`) dengan *Impor/Ekspor Excel* (`.xlsx`)?**  
   File `.jadwal.json` menyimpan seluruh kondisi kerja sementara termasuk **daftar kunci (`🔒`)** dan versi agar bisa dilanjutkan nanti. File `.xlsx` adalah file jadwal jadi untuk dibuka/dicetak di Excel.
5. **Bagaimana jika ada guru yang minta libur di hari tertentu (mis. Rabu)?**  
   Pilih guru di panel kanan tab **Guru** → klik **📅 Request Libur** → centang hari yang diminta kosong → klik **Cari Saran & Susun**. Aplikasi akan mencarikan saran pemindahan hari/jam bebas bentrok.
6. **Bisakah membuat jadwal dari nol tanpa file Excel awal?**  
   Bisa. Klik tombol **Jadwal Baru**, tentukan jumlah kelas VII/VIII/IX, tambahkan guru di panel kanan, lalu **klik 2x** pada sel jadwal untuk mengisinya.
7. **Di Linux (MX Linux / Ubuntu / Mint), pilih `.deb` atau `.AppImage`?**  
   Pilih **`.deb`** karena dependensi Qt6 dan pintasan menu aplikasi terpasang otomatis. Gunakan **`.AppImage`** jika memakai distro non-Debian (Fedora, Arch, Manjaro, openSUSE).
8. **Apakah ada versi HP Android (`.apk`)?**  
   Versi `v1.0.0` saat ini khusus desktop (**Windows & Linux**) agar nyaman mengelola tabel 18 kelas sekaligus.

---

## 🇬🇧 English

**Jadwalin Sekolah** is a cross-platform desktop application (Windows & Linux) for junior high schools to automatically build, validate, and optimize class timetables using **OR-Tools CP-SAT** while preserving the original Excel formatting.

### Key Features
- **Excel Import & Export (`.xlsx`)**: Reads existing timetables, preserves original styles/merges/colors when exporting to `<name>_REVISI.xlsx` (never overwrites the original), and supports **Creating a New Schedule from Scratch**.
- **Conflict Detection & Move Suggestions**: Detects cross-sheet teacher conflicts, split subjects, invalid codes, and shared-facility conflicts (**Computer Lab / Sports Field**), complete with one-click swap suggestions.
- **Auto-Scheduling & Lock Modes (`🔒`)**: Supports *Lock All*, *Partial Lock* (Teacher / Class / Day / Cell), and *Free* modes with minimal-change optimization and `INFEASIBLE` conflict explanations.
- **Teacher Management & 24-JP Workload Summary**: Safely add, insert, delete, and renumber teachers (`1..N`), **Teacher Day-Off Requests** with conflict-free reschedule suggestions, off-day tracking, and a **Workload Summary (24 JP)** tab.
- **PDF Export & Version History**: Export **Master PDF** (A4 Landscape), **Per-Class PDF**, and **Per-Teacher PDF**, save/open `.jadwal.json` projects, **Version History** (1-click restore), Undo/Redo, Quick Search, and **Light / Dark Mode**.

### System Requirements
| Component | Minimum | Recommended |
|---|---|---|
| **OS** | Windows 10 (64-bit) / Linux 64-bit (`x86_64`, **GLIBC ≥ 2.35**) | Windows 11 (64-bit) / MX Linux 23+, Ubuntu 22.04+, Linux Mint 21+, Debian 12+ |
| **Processor (CPU)** | Dual-Core 64-bit (Intel Core i3 / AMD Ryzen 3 or equivalent) | Quad-Core+ (Intel Core i5 / AMD Ryzen 5+, faster multi-thread CP-SAT solver) |
| **RAM** | 4 GB | 8 GB or higher |
| **Storage** | 300 MB free space | 500 MB free space (SSD) |
| **Display** | 1280 × 720 (HD) | 1366 × 768 / 1920 × 1080 (Full HD) |

### How to Install (Windows 10 / 11 — 64-bit)
**System requirement:** Windows 10 (64-bit) or Windows 11 (64-bit). *(Windows 7/8/8.1 and 32-bit are not supported.)*

1. Go to the **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)** page.
2. Download **`JadwalinSekolah_Setup.exe`**.
3. Double-click `JadwalinSekolah_Setup.exe` and follow the installation wizard (**Next → Choose folder → Optional Desktop shortcut → Install → Finish**).
4. Launch **Jadwalin Sekolah** from your Desktop or Start Menu.

### How to Install on Linux (Complete Guide)
**Supported Linux distributions (64-bit `x86_64`):**
- **Debian / Ubuntu (`apt`):** MX Linux, Ubuntu (22.04+), Linux Mint, Debian (12+), Pop!_OS, Zorin OS, Elementary OS.
- **Fedora / RHEL (`dnf`):** Fedora Workstation, Rocky Linux, AlmaLinux.
- **Arch (`pacman`):** Arch Linux, Manjaro, EndeavourOS.
- **openSUSE (`zypper`):** openSUSE Leap / Tumbleweed.

#### Option 1 — `.deb` Package (Recommended for MX Linux, Debian, Ubuntu, Linux Mint)
1. Download **`jadwalin-sekolah_1.0.0_amd64.deb`** from **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Install via terminal (Qt6 dependencies and app menu entry are installed automatically):
   ```bash
   sudo apt update
   sudo apt install -y ./jadwalin-sekolah_1.0.0_amd64.deb
   ```
3. Launch **Jadwalin Sekolah** from the Application Menu or run `jadwalin-sekolah`.
4. **Uninstall:** `sudo apt remove -y jadwalin-sekolah`

#### Option 2 — AppImage (All Linux Distros)
1. Download **`JadwalinSekolah-x86_64.AppImage`** from **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Make it executable and run:
   ```bash
   chmod +x JadwalinSekolah-x86_64.AppImage
   # Debian/Ubuntu/MX Linux Qt6 & FUSE libs:
   sudo apt update && sudo apt install -y libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0 libfuse2
   ./JadwalinSekolah-x86_64.AppImage
   ```
   *(If FUSE is unavailable, run `./JadwalinSekolah-x86_64.AppImage --appimage-extract-and-run`)*

#### Option 3 — Run from Source
```bash
git clone https://github.com/anugrahamanu/jadwalin-sekolah.git
cd jadwalin-sekolah
python3 -m venv .venv
source .venv/bin/activate
pip install openpyxl ortools PySide6 reportlab
python app.py
```

### Troubleshooting (If the App Won't Open)
- **Windows shows *"Windows protected your PC"* (SmartScreen):** Click **More info** → **Run anyway** (expected for unsigned indie apps).
- **Linux `.AppImage` does not open on double-click:** Ensure it is executable (`chmod +x JadwalinSekolah-x86_64.AppImage`) or run without FUSE:
  ```bash
  ./JadwalinSekolah-x86_64.AppImage --appimage-extract-and-run
  ```
- **Linux shows `xcb` / `qt.qpa.plugin` / `libxcb-cursor` error:** Install the Qt6 XCB runtime libraries:
  ```bash
  sudo apt update && sudo apt install -y libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0
  ```
- **Linux shows `GLIBC_2.38 not found` (Debian 12 / MX Linux 23 / older distros):**
  - How to check your GLIBC version in the Linux terminal:
    ```bash
    ldd --version
    ```
    *(Check the version number on the first line, e.g. `ldd (Debian GLIBC 2.36...)` → your GLIBC version is `2.36`.)*
  - The latest `.deb` & `.AppImage` packages are built on **Ubuntu 22.04 (GLIBC 2.35)** for full compatibility with Debian 12 / MX Linux 23 (GLIBC 2.36) and newer. Please re-download from **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
  - If your distro has **GLIBC < 2.35**, do not force-upgrade system GLIBC — run directly from **source** (Option 3 above) using `python3 -m venv .venv` and `python app.py`.
- **Still having trouble?** Run from a terminal (`jadwalin-sekolah` or `./JadwalinSekolah-x86_64.AppImage`) to see the exact error message and report it under **[Issues](https://github.com/anugrahamanu/jadwalin-sekolah/issues)**.

### FAQ (Frequently Asked Questions)
1. **Will my original Excel file be overwritten or lose its formatting?**  
   No. **Export Excel** always writes to a new file (`<name>_REVISI.xlsx`) and updates only lesson cell values, preserving colors, merged cells, and column widths.
2. **What is Lock Mode (`🔒`) for?**  
   It protects specific teachers, classes, days, or cells from being modified during **Auto-Schedule** and prevents accidental manual edits.
3. **Why does *Auto-Schedule* say *"OPTIMAL — no cells changed"*?**  
   The solver minimizes changes from your current timetable. If your timetable already has 0 conflicts and violates no constraints, keeping it unchanged is already optimal.
4. **What is the difference between *Save/Open Project* (`.jadwal.json`) and *Excel* (`.xlsx`)?**  
   `.jadwal.json` saves your working draft including all **locks (`🔒`)** and version metadata. `.xlsx` is the final spreadsheet for sharing and printing.
5. **How do I handle a teacher's day-off request?**  
   Select the teacher in the **Guru** panel → click **📅 Request Libur** → check the requested day(s) → click **Cari Saran & Susun** to get conflict-free reschedule suggestions.
6. **Can I create a timetable from scratch without an existing Excel file?**  
   Yes. Click **Jadwal Baru**, choose the number of classes per grade, add teachers in the right panel, and **double-click** any cell to assign a subject and teacher.
7. **Should I download `.deb` or `.AppImage` on Linux?**  
   Use **`.deb`** on MX Linux / Debian / Ubuntu / Mint (automatically installs Qt6 dependencies and menu shortcut). Use **`.AppImage`** on Fedora, Arch, Manjaro, or openSUSE.
8. **Is there an Android `.apk` version?**  
   `v1.0.0` is desktop-only (**Windows & Linux**), designed for full multi-class timetable editing.

---

*Jadwalin Sekolah **v1.0.0** — Dibuat dengan ❤️ by **Anugh Studio***
