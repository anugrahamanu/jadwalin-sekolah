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

### Cara Memasang (Windows)
1. Buka halaman **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Unduh file **`JadwalinSekolah_Setup.exe`**.
3. Klik ganda `JadwalinSekolah_Setup.exe` → ikuti wizard (**Next → Pilih folder → Centang shortcut Desktop → Install → Finish**).
4. Buka aplikasi **Jadwalin Sekolah** dari Desktop atau Start Menu.

### Cara Memasang (Linux / MX Linux / Dari Source)
**Distro Linux yang didukung (64-bit `x86_64`):**
- **Debian / Ubuntu (`apt`):** MX Linux, Ubuntu (22.04+), Linux Mint, Debian (12+), Pop!_OS, Zorin OS, Elementary OS.
- **Fedora / RHEL (`dnf`):** Fedora Workstation, Rocky Linux, AlmaLinux.
- **Arch (`pacman`):** Arch Linux, Manjaro, EndeavourOS.
- **openSUSE (`zypper`):** openSUSE Leap / Tumbleweed.

**Opsi 1 — Install paket `.deb` (Paling mudah untuk MX Linux / Debian / Ubuntu / Linux Mint):**
1. Unduh **`jadwalin-sekolah_1.0.0_amd64.deb`** dari **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Install lewat terminal (dependensi Qt6 otomatis terpasang):
```bash
sudo apt update
sudo apt install -y ./jadwalin-sekolah_1.0.0_amd64.deb
```
3. Buka **Jadwalin Sekolah** dari menu aplikasi.

**Opsi 2 — Langsung pakai AppImage (semua distro Linux):**
1. Unduh **`JadwalinSekolah-x86_64.AppImage`** dari **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)**.
2. Jalankan di terminal:
```bash
chmod +x JadwalinSekolah-x86_64.AppImage
# Khusus Debian/Ubuntu/MX Linux jika belum ada library Qt6/FUSE:
sudo apt update && sudo apt install -y libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0 libfuse2
./JadwalinSekolah-x86_64.AppImage
```

**Opsi 2 — Jalankan dari source / build manual:**
```bash
git clone https://github.com/anugrahamanu/jadwalin-sekolah.git
cd jadwalin-sekolah
sudo apt update && sudo apt install -y python3-venv python3-pip libxcb-cursor0 libegl1 libgl1
python3 -m venv .venv
source .venv/bin/activate
pip install openpyxl ortools PySide6 reportlab pyinstaller

# Jalankan langsung:
python app.py

# Atau build menjadi AppImage:
bash packaging/build_appimage.sh
```

---

## 🇬🇧 English

**Jadwalin Sekolah** is a cross-platform desktop application (Windows & Linux) for junior high schools to automatically build, validate, and optimize class timetables using **OR-Tools CP-SAT** while preserving the original Excel formatting.

### Key Features
- **Excel Import & Export (`.xlsx`)**: Reads existing timetables, preserves original styles/merges/colors when exporting to `<name>_REVISI.xlsx` (never overwrites the original), and supports **Creating a New Schedule from Scratch**.
- **Conflict Detection & Move Suggestions**: Detects cross-sheet teacher conflicts, split subjects, invalid codes, and shared-facility conflicts (**Computer Lab / Sports Field**), complete with one-click swap suggestions.
- **Auto-Scheduling & Lock Modes (`🔒`)**: Supports *Lock All*, *Partial Lock* (Teacher / Class / Day / Cell), and *Free* modes with minimal-change optimization and `INFEASIBLE` conflict explanations.
- **Teacher Management & 24-JP Workload Summary**: Safely add, insert, delete, and renumber teachers (`1..N`), **Teacher Day-Off Requests** with conflict-free reschedule suggestions, off-day tracking, and a **Workload Summary (24 JP)** tab.
- **PDF Export & Version History**: Export **Master PDF** (A4 Landscape), **Per-Class PDF**, and **Per-Teacher PDF**, save/open `.jadwal.json` projects, **Version History** (1-click restore), Undo/Redo, Quick Search, and **Light / Dark Mode**.

### How to Install (Windows)
1. Go to the **[Releases v1.0.0](https://github.com/anugrahamanu/jadwalin-sekolah/releases/tag/v1.0.0)** page.
2. Download **`JadwalinSekolah_Setup.exe`**.
3. Double-click `JadwalinSekolah_Setup.exe` and follow the installation wizard (**Next → Choose folder → Optional Desktop shortcut → Install → Finish**).
4. Launch **Jadwalin Sekolah** from your Desktop or Start Menu.

### How to Install (Linux / From Source)
**Supported Linux distributions (64-bit `x86_64`):**
- **Debian / Ubuntu (`apt`):** MX Linux, Ubuntu (22.04+), Linux Mint, Debian (12+), Pop!_OS, Zorin OS, Elementary OS.
- **Fedora / RHEL (`dnf`):** Fedora Workstation, Rocky Linux, AlmaLinux.
- **Arch (`pacman`):** Arch Linux, Manjaro, EndeavourOS.
- **openSUSE (`zypper`):** openSUSE Leap / Tumbleweed.

**Option 1 — Install `.deb` package (Recommended for MX Linux / Debian / Ubuntu / Mint):**
```bash
# Download jadwalin-sekolah_1.0.0_amd64.deb from Releases v1.0.0, then:
sudo apt update
sudo apt install -y ./jadwalin-sekolah_1.0.0_amd64.deb
```

**Option 2 — Run the pre-built AppImage (all Linux distros):**
```bash
# Download JadwalinSekolah-x86_64.AppImage from Releases v1.0.0, then:
chmod +x JadwalinSekolah-x86_64.AppImage
sudo apt update && sudo apt install -y libxcb-cursor0 libegl1 libgl1 libxkbcommon-x11-0 libfuse2
./JadwalinSekolah-x86_64.AppImage
```

**Option 2 — Run from source:**
```bash
git clone https://github.com/anugrahamanu/jadwalin-sekolah.git
cd jadwalin-sekolah
python3 -m venv .venv
source .venv/bin/activate
pip install openpyxl ortools PySide6 reportlab

# Run directly:
python app.py

# Or build a Linux AppImage:
pip install pyinstaller
bash packaging/build_appimage.sh
```

---

*Jadwalin Sekolah **v1.0.0** — Dibuat dengan ❤️ by **Anugh Studio***
