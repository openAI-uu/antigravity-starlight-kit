[CmdletBinding()]
param(
    [switch]$SkipTheme,
    [switch]$SkipLauncher,
    [switch]$SkipShortcut,
    [switch]$Rebuild,
    [switch]$Preview,
    [string]$TargetExe = '',
    [string]$ShortcutName = 'Antigravity 星穹启动',
    [double]$Duration = 6.2
)

$ErrorActionPreference = 'Stop'
$kitRoot = $PSScriptRoot

function Find-AntigravityExe {
    param([string]$Override)
    if ($Override -and (Test-Path $Override)) { return $Override }

    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\antigravity\Antigravity.exe'),
        (Join-Path $env:ProgramFiles 'Antigravity\Antigravity.exe')
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { return $c }
    }

    $sh = New-Object -ComObject WScript.Shell
    $searchDirs = @(
        [Environment]::GetFolderPath('Desktop'),
        (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs')
    )
    foreach ($dir in $searchDirs) {
        if (-not (Test-Path $dir)) { continue }
        $links = Get-ChildItem $dir -Recurse -Filter '*Antigravity*.lnk' -ErrorAction SilentlyContinue
        foreach ($l in $links) {
            try {
                $t = $sh.CreateShortcut($l.FullName).TargetPath
                if ($t -and ($t -like '*Antigravity.exe') -and (Test-Path $t)) {
                    return $t
                }
            } catch {}
        }
    }
    return (Join-Path $env:LOCALAPPDATA 'Programs\antigravity\Antigravity.exe')
}

# 1. Install Antigravity Theme Plugin
if (-not $SkipTheme) {
    $pluginDst = Join-Path $env:USERPROFILE '.gemini\config\plugins\antigravity-starlight-theme'
    New-Item -ItemType Directory -Force -Path (Join-Path $pluginDst 'themes'), (Join-Path $pluginDst 'assets') | Out-Null
    Copy-Item (Join-Path $kitRoot 'theme-plugin\plugin.json') $pluginDst -Force
    Copy-Item (Join-Path $kitRoot 'theme-plugin\themes\*') (Join-Path $pluginDst 'themes') -Force
    Copy-Item (Join-Path $kitRoot 'theme-plugin\assets\*') (Join-Path $pluginDst 'assets') -Force
    Write-Host "[OK] Theme plugin installed to: $pluginDst"
}

# 2. Build & Deploy Zero-Invasion Transparent Desktop Launcher
$deployDir = Join-Path $env:LOCALAPPDATA 'AntigravityStarlightLauncher'
$exeInKit = Join-Path $kitRoot 'desktop-launcher\AntigravitySplashLauncher.exe'

if (-not $SkipLauncher) {
    if ($Rebuild -or (-not (Test-Path $exeInKit))) {
        & (Join-Path $kitRoot 'desktop-launcher\build.ps1') -OutPath $exeInKit
    }
    New-Item -ItemType Directory -Force -Path (Join-Path $deployDir 'assets') | Out-Null
    Copy-Item $exeInKit (Join-Path $deployDir 'AntigravitySplashLauncher.exe') -Force
    Copy-Item (Join-Path $kitRoot 'desktop-launcher\assets\*') (Join-Path $deployDir 'assets') -Force
    Write-Host "[OK] Transparent desktop launcher deployed to: $deployDir"
}

# 3. Create Non-Invasive Desktop Shortcut
$deployedExe = Join-Path $deployDir 'AntigravitySplashLauncher.exe'
$deployedIco = Join-Path $deployDir 'assets\antigravity-starlight.ico'
$resolvedTarget = Find-AntigravityExe -Override $TargetExe

if ((-not $SkipLauncher) -and (-not $SkipShortcut)) {
    $sh = New-Object -ComObject WScript.Shell
    $lnkPath = Join-Path ([Environment]::GetFolderPath('Desktop')) "$ShortcutName.lnk"
    $sc = $sh.CreateShortcut($lnkPath)
    $sc.TargetPath = $deployedExe
    $sc.WorkingDirectory = $deployDir

    $argParts = @()
    if ($resolvedTarget) { $argParts += "--target `"$resolvedTarget`"" }
    if ($Duration -ne 6.2) { $argParts += "--duration $Duration" }
    $sc.Arguments = ($argParts -join ' ')

    if (Test-Path $deployedIco) {
        $sc.IconLocation = "$deployedIco,0"
    }
    $sc.Description = 'Antigravity 星穹少女无边框纯透明桌面启动特效（零侵入外置启动器）'
    $sc.Save()
    Write-Host "[OK] Desktop shortcut created: $lnkPath -> $resolvedTarget"
}

# 4. Optional Live Preview
if ($Preview -and (Test-Path $deployedExe)) {
    Write-Host '[INFO] Running splash preview...'
    $prevArgs = @('--preview')
    if ($Duration -ne 6.2) { $prevArgs += @('--duration', "$Duration") }
    Start-Process -FilePath $deployedExe -ArgumentList $prevArgs -Wait
    Write-Host '[OK] Preview finished.'
}

Write-Host ''
Write-Host 'Installation complete!'
Write-Host 'Next step in Antigravity: open Customizations -> Antigravity 星穹少女主题 -> click Apply on your preferred theme preset.'
