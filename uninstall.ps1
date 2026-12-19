[CmdletBinding()]
param(
    [switch]$KeepTheme,
    [string]$ShortcutName = 'Antigravity 星穹启动'
)

$ErrorActionPreference = 'Stop'

# 1. Remove custom desktop shortcut (never touches original Antigravity.lnk)
$lnkPath = Join-Path ([Environment]::GetFolderPath('Desktop')) "$ShortcutName.lnk"
if (Test-Path $lnkPath) {
    Remove-Item $lnkPath -Force
    Write-Host "[OK] Removed desktop shortcut: $lnkPath"
}

# 2. Remove deployed launcher directory
$deployDir = Join-Path $env:LOCALAPPDATA 'AntigravityStarlightLauncher'
if (Test-Path $deployDir) {
    Remove-Item $deployDir -Recurse -Force
    Write-Host "[OK] Removed launcher directory: $deployDir"
}

# 3. Optionally remove installed Antigravity theme plugin
if (-not $KeepTheme) {
    $pluginDst = Join-Path $env:USERPROFILE '.gemini\config\plugins\antigravity-starlight-theme'
    if (Test-Path $pluginDst) {
        Remove-Item $pluginDst -Recurse -Force
        Write-Host "[OK] Removed theme plugin: $pluginDst"
    }
}

Write-Host 'Uninstall complete. Original Antigravity installation was never modified.'
