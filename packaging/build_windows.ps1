# Build Windows executable (.exe) menggunakan PyInstaller
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

python -m PyInstaller --noconfirm --clean packaging/jadwal_app.spec
Write-Host "Build selesai: dist\JadwalinSekolah.exe"
