# Reproducible Windows build script for NovaMind
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host "=== [1/4] Running NovaMind test suite ===" -ForegroundColor Cyan
.\.venv\Scripts\pytest.exe -v

Write-Host "=== [2/4] Cleaning previous build output ===" -ForegroundColor Cyan
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist\NovaMind") { Remove-Item -Recurse -Force "dist\NovaMind" }

Write-Host "=== [3/4] Building NovaMind.exe (PyInstaller onedir) ===" -ForegroundColor Cyan
.\.venv\Scripts\pyinstaller.exe --noconfirm novamind.spec

if (-not (Test-Path "dist\NovaMind\NovaMind.exe")) {
    throw "Build failed: dist\NovaMind\NovaMind.exe was not created."
}
Write-Host "Built: dist\NovaMind\NovaMind.exe" -ForegroundColor Green

Write-Host "=== [4/4] Checking for Inno Setup compiler (ISCC.exe) ===" -ForegroundColor Cyan
$iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
if (-not $iscc) {
    $iscc = Get-ChildItem "C:\Program Files (x86)\Inno Setup*", "C:\Program Files\Inno Setup*", "$env:LOCALAPPDATA\Programs\Inno Setup*" -Filter "ISCC.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}

if ($iscc) {
    Write-Host "Compiling installer with: $iscc" -ForegroundColor Cyan
    & $iscc "installer\NovaMind.iss"
    Write-Host "Installer created in dist\installer\" -ForegroundColor Green
} else {
    Write-Host "Inno Setup (ISCC.exe) is not installed." -ForegroundColor Yellow
    Write-Host "Install Inno Setup 6 from https://jrsoftware.org/isdl.php, then run:" -ForegroundColor Yellow
    Write-Host '  & "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\NovaMind.iss' -ForegroundColor Yellow
}
