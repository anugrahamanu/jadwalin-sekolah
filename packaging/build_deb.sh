#!/usr/bin/env bash
# Build paket .deb untuk Debian / Ubuntu / Linux Mint / MX Linux
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VERSION="1.0.0"
PKG_NAME="jadwalin-sekolah"
DEB_DIR="$ROOT_DIR/build/${PKG_NAME}_${VERSION}_amd64"

if [ ! -f "$ROOT_DIR/dist/JadwalinSekolah" ]; then
    python3 -m PyInstaller --noconfirm --clean packaging/jadwal_app.spec
fi

rm -rf "$DEB_DIR"
mkdir -p "$DEB_DIR/DEBIAN"
mkdir -p "$DEB_DIR/usr/bin"
mkdir -p "$DEB_DIR/usr/share/applications"
mkdir -p "$DEB_DIR/usr/share/icons/hicolor/256x256/apps"

cp "$ROOT_DIR/dist/JadwalinSekolah" "$DEB_DIR/usr/bin/jadwalin-sekolah"
chmod 755 "$DEB_DIR/usr/bin/jadwalin-sekolah"

python3 -c "from PIL import Image; Image.open('packaging/jadwal_icon.ico').save('$DEB_DIR/usr/share/icons/hicolor/256x256/apps/jadwalin-sekolah.png')"

cat > "$DEB_DIR/usr/share/applications/jadwalin-sekolah.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Jadwalin Sekolah
Comment=Aplikasi Penyusun Jadwal Pelajaran Otomatis
Exec=/usr/bin/jadwalin-sekolah
Icon=jadwalin-sekolah
Categories=Education;Office;
Terminal=false
EOF

cat > "$DEB_DIR/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: education
Priority: optional
Architecture: amd64
Depends: libxcb-cursor0, libegl1, libgl1, libxkbcommon-x11-0
Maintainer: Anugh Studio <anugrahamanu@users.noreply.github.com>
Description: Aplikasi Penyusun Jadwal Pelajaran Otomatis (SMP)
 Menyusun, memeriksa bentrok guru/ruang, dan mengelola jadwal pelajaran
 SMP secara otomatis menggunakan OR-Tools CP-SAT tanpa merusak format Excel.
EOF

OUT_DEB="$ROOT_DIR/dist/${PKG_NAME}_${VERSION}_amd64.deb"
dpkg-deb --build "$DEB_DIR" "$OUT_DEB"
echo "Build .deb selesai: $OUT_DEB"
