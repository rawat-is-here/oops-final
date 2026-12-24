# R-CHER Clean Distribution Zip Packager
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DesktopPath = [Environment]::GetFolderPath('Desktop')
$ZipPath = Join-Path $DesktopPath "R-CHER.zip"

Write-Host "======================================================================"
Write-Host "   R-CHER - Clean Distribution Zip Packager"
Write-Host "======================================================================"
Write-Host ""

# Clean caches first
Write-Host "[*] Cleaning temporary cache files..."
Get-ChildItem -Path $ScriptDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Get-ChildItem -Path $ScriptDir -Recurse -File -Filter "*.pyc" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

if (Test-Path $ZipPath) {
    Remove-Item $ZipPath -Force
    Write-Host "[*] Removed old R-CHER.zip"
}

Write-Host "[*] Compressing folder to $ZipPath..."

# Exclude .venv or temp git files to keep zip lightweight
Add-Type -AssemblyName System.IO.Compression.FileSystem
$tempFolder = Join-Path $env:TEMP "rcher_pkg_$(Get-Random)"
New-Item -ItemType Directory -Path $tempFolder | Out-Null

try {
    # Copy files excluding .venv, .git, *.zip, .env, Conversations, etc.
    Get-ChildItem -Path $ScriptDir -Exclude ".venv", ".git", "*.zip", ".env", "Conversations" | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination $tempFolder -Recurse -Force
    }
    # Strip runtime user data (Chrome profile, SQLite DBs) and intermediate build objects
    $stagedData = Join-Path $tempFolder "jarvis\data"
    if (Test-Path $stagedData) {
        Remove-Item -Path $stagedData -Recurse -Force
        New-Item -ItemType Directory -Path $stagedData | Out-Null
    }
    Get-ChildItem -Path $tempFolder -Recurse -Filter "*.o" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

    [System.IO.Compression.ZipFile]::CreateFromDirectory($tempFolder, $ZipPath, [System.IO.Compression.CompressionLevel]::Optimal, $false)
    # Also update repository copy for git
    Copy-Item -Path $ZipPath -Destination (Join-Path $ScriptDir "R-CHER.zip") -Force
    $zipSize = (Get-Item $ZipPath).Length / 1MB
    Write-Host ""
    Write-Host ("======================================================================") -ForegroundColor Green
    Write-Host ("[SUCCESS] Ready-to-send ZIP created: {0} ({1:N1} MB)" -f $ZipPath, $zipSize) -ForegroundColor Green
    Write-Host ("You can now send 'R-CHER.zip' from your Desktop to anyone!") -ForegroundColor Green
    Write-Host ("======================================================================") -ForegroundColor Green
} finally {
    Remove-Item -Path $tempFolder -Recurse -Force -ErrorAction SilentlyContinue
}
