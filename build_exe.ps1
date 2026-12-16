# Build JAGGU_AI.exe using PyInstaller
param(
    [switch]$InstallPyInstaller
)

if ($InstallPyInstaller) {
    pip install pyinstaller
}

pyinstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name "JAGGU_AI" `
    --add-data ".env.example;." `
    main.py

Write-Host "Build complete: dist\JAGGU_AI.exe"
