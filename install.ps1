# Chitauri Audio Suite - Windows Desktop App Installer
$ErrorActionPreference = "Stop"

$SourceDir = $PSScriptRoot
$SourceExe = Join-Path $SourceDir "chitauri.exe"
$SourceIco = Join-Path $SourceDir "desktop_app\logo.ico"
if (-not (Test-Path $SourceIco)) {
    $SourceIco = Join-Path $SourceDir "assets\logo.ico"
}

if (-not (Test-Path $SourceExe)) {
    Write-Error "chitauri.exe not found in $SourceDir"
    exit 1
}

# Install into standard per-user Windows Programs directory
$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Chitauri"
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$ExePath = Join-Path $InstallDir "chitauri.exe"
$IcoPath = Join-Path $InstallDir "logo.ico"

Copy-Item $SourceExe -Destination $ExePath -Force
if (Test-Path $SourceIco) {
    Copy-Item $SourceIco -Destination $IcoPath -Force
}

Write-Host "Registering Chitauri Audio Suite as a Windows Desktop App..." -ForegroundColor Green

$WshShell = New-Object -ComObject WScript.Shell

# 1. Desktop Shortcut
$DesktopPath = [System.Environment]::GetFolderPath('Desktop')
$DesktopLnk = Join-Path $DesktopPath "Chitauri.lnk"
$Shortcut1 = $WshShell.CreateShortcut($DesktopLnk)
$Shortcut1.TargetPath = $ExePath
$Shortcut1.IconLocation = "$IcoPath,0"
$Shortcut1.Description = "Chitauri Audio Suite"
$Shortcut1.WorkingDirectory = $InstallDir
$Shortcut1.Save()

# 2. Start Menu / All Apps Shortcut
$StartMenuPath = [System.IO.Path]::Combine([System.Environment]::GetFolderPath('ApplicationData'), 'Microsoft\Windows\Start Menu\Programs')
$StartLnk = Join-Path $StartMenuPath "Chitauri.lnk"
$Shortcut2 = $WshShell.CreateShortcut($StartLnk)
$Shortcut2.TargetPath = $ExePath
$Shortcut2.IconLocation = "$IcoPath,0"
$Shortcut2.Description = "Chitauri Audio Suite"
$Shortcut2.WorkingDirectory = $InstallDir
$Shortcut2.Save()

# 3. Windows App Paths & Installed Apps Registration
try {
    $RegKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\App Paths\chitauri.exe"
    if (-not (Test-Path $RegKey)) { New-Item -Path $RegKey -Force | Out-Null }
    Set-ItemProperty -Path $RegKey -Name "(Default)" -Value $ExePath
    Set-ItemProperty -Path $RegKey -Name "Path" -Value $InstallDir

    $UninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\ChitauriAudioSuite"
    if (-not (Test-Path $UninstallKey)) { New-Item -Path $UninstallKey -Force | Out-Null }
    Set-ItemProperty -Path $UninstallKey -Name "DisplayName" -Value "Chitauri Audio Suite"
    Set-ItemProperty -Path $UninstallKey -Name "DisplayIcon" -Value "$IcoPath,0"
    Set-ItemProperty -Path $UninstallKey -Name "DisplayVersion" -Value "1.0.0"
    Set-ItemProperty -Path $UninstallKey -Name "Publisher" -Value "Chitauri Audio (GPL-3.0)"
    Set-ItemProperty -Path $UninstallKey -Name "InstallLocation" -Value $InstallDir
    Set-ItemProperty -Path $UninstallKey -Name "NoModify" -Value 1 -Type DWord
    Set-ItemProperty -Path $UninstallKey -Name "NoRepair" -Value 1 -Type DWord
} catch {
    Write-Warning "Registry registration note: $_"
}

Write-Host "Chitauri Audio Suite installed cleanly as a Desktop App." -ForegroundColor Cyan
Write-Host " - Installed Binary: $ExePath"
Write-Host " - Desktop Shortcut: $DesktopLnk"
Write-Host " - Start Menu App:   $StartLnk"
