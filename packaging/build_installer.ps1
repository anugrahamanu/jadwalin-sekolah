# Build Windows Installer (JadwalinSekolah_Setup.exe) menggunakan Inno Setup
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

$iscc = @(
    "${env:LOCALAPPDATA}\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $iscc) {
    throw "ISCC.exe (Inno Setup 6) tidak ditemukan. Pasang Inno Setup terlebih dahulu."
}

& $iscc "packaging\installer.iss"
Write-Host "Installer selesai: dist\JadwalinSekolah_Setup.exe"
