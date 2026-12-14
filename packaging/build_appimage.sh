#!/usr/bin/env bash
# Build Linux AppImage menggunakan PyInstaller + appimagetool
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

python3 -m PyInstaller --noconfirm --clean packaging/jadwal_app.spec

APPDIR="$ROOT_DIR/build/JadwalinSekolah.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
cp "$ROOT_DIR/dist/JadwalinSekolah" "$APPDIR/usr/bin/JadwalinSekolah"
cp "$ROOT_DIR/packaging/jadwal-app.desktop" "$APPDIR/jadwal-app.desktop"
python3 -c "from PIL import Image; Image.open('packaging/jadwal_icon.ico').save('$APPDIR/jadwal-app.png')"
sed -i 's/^Terminal=false/Terminal=false\nIcon=jadwal-app/' "$APPDIR/jadwal-app.desktop"

cat > "$APPDIR/AppRun" <<'EOF'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "${0}")")"
exec "$HERE/usr/bin/JadwalinSekolah" "$@"
EOF
chmod +x "$APPDIR/AppRun"

if command -v appimagetool >/dev/null 2>&1; then
    appimagetool "$APPDIR" "$ROOT_DIR/dist/JadwalinSekolah-x86_64.AppImage"
    echo "Build selesai: dist/JadwalinSekolah-x86_64.AppImage"
else
    echo "AppDir siap di $APPDIR (pasang appimagetool untuk membungkus menjadi .AppImage)"
fi
