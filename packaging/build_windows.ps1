<#
.SYNOPSIS
    Builds Windows executables (onedir + portable onefile) and Inno Setup installer for MolSivDesigner.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
#>

[CmdletBinding()]
param(
    [switch]$SkipPortable,
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $RepoRoot

try {
    $Python = Join-Path $RepoRoot ".venv\Scripts\python.exe"
    $PyInstaller = Join-Path $RepoRoot ".venv\Scripts\pyinstaller.exe"

    if (-not (Test-Path $Python)) {
        throw "Virtual environment Python not found at $Python"
    }
    if (-not (Test-Path $PyInstaller)) {
        throw "PyInstaller not found at $PyInstaller. Install with: .venv\Scripts\python.exe -m pip install pyinstaller"
    }

    Write-Host "==> 1. Generating application icon..." -ForegroundColor Cyan
    & $Python packaging\generate_icon.py
    if ($LASTEXITCODE -ne 0) { throw "Icon generation failed." }

    Write-Host "==> 2. Building onedir Windows executable (dist\MolSivDesigner\MolSivDesigner.exe)..." -ForegroundColor Cyan
    & $PyInstaller --noconfirm --clean packaging\molsiv_designer.spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller onedir build failed." }

    if (-not $SkipPortable) {
        Write-Host "==> 3. Building standalone portable executable (dist\MolSivDesigner-Portable.exe)..." -ForegroundColor Cyan
        & $PyInstaller --noconfirm --clean packaging\molsiv_designer_portable.spec
        if ($LASTEXITCODE -ne 0) { throw "PyInstaller onefile build failed." }
    }

    if (-not $SkipInstaller) {
        $IsccCandidates = @(
            (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
            "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
            "C:\Program Files\Inno Setup 6\ISCC.exe"
        )
        $Iscc = $IsccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        if (-not $Iscc) {
            $Cmd = Get-Command iscc -ErrorAction SilentlyContinue
            if ($Cmd) { $Iscc = $Cmd.Source }
        }
        if (-not $Iscc) {
            throw "Inno Setup 6 (ISCC.exe) not found. Install via: winget install JRSoftware.InnoSetup"
        }

        Write-Host "==> 4. Compiling Windows installer with Inno Setup..." -ForegroundColor Cyan
        & $Iscc packaging\molsiv_designer.iss
        if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }
    }

    Write-Host "`nBuild completed successfully!" -ForegroundColor Green
    Write-Host "  Onedir bundle:   $RepoRoot\dist\MolSivDesigner\MolSivDesigner.exe"
    if (-not $SkipPortable) {
        Write-Host "  Portable EXE:    $RepoRoot\dist\MolSivDesigner-Portable.exe"
    }
    if (-not $SkipInstaller) {
        Write-Host "  Setup Installer: $RepoRoot\dist\installer\MolSivDesigner-1.0.0-Setup.exe"
    }
}
finally {
    Pop-Location
}
