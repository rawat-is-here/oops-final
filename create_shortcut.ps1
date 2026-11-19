# R-CHER Desktop Shortcut Creator
param (
    [string]$Mode = "silent"
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DesktopPath = [Environment]::GetFolderPath('Desktop')
$IconPath = Join-Path $ScriptDir "jarvis\assets\rcher.ico"

if ($Mode -eq "console") {
    $TargetPath = Join-Path $ScriptDir "Run_R-CHER.bat"
} else {
    $TargetPath = Join-Path $ScriptDir "run_rcher.vbs"
}

$WshShell = New-Object -ComObject WScript.Shell
$ShortcutPath = Join-Path $DesktopPath "R-CHER.lnk"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.WorkingDirectory = $ScriptDir
if (Test-Path $IconPath) {
    $Shortcut.IconLocation = "$IconPath,0"
}
$Shortcut.Description = "R-CHER - Autonomous Desktop Companion AI"
$Shortcut.Save()

Write-Host "[SUCCESS] R-CHER Desktop shortcut created at: $ShortcutPath"
