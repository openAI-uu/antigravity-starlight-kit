[CmdletBinding()]
param(
    [string]$OutPath = (Join-Path $PSScriptRoot 'AntigravitySplashLauncher.exe')
)

$ErrorActionPreference = 'Stop'

$fwDirs = @(
    'C:\Windows\Microsoft.NET\Framework64\v4.0.30319',
    'C:\Windows\Microsoft.NET\Framework\v4.0.30319'
)

$fwDir = $null
foreach ($d in $fwDirs) {
    if ((Test-Path (Join-Path $d 'csc.exe')) -and (Test-Path (Join-Path $d 'WPF\PresentationFramework.dll'))) {
        $fwDir = $d
        break
    }
}

if (-not $fwDir) {
    throw 'Could not locate Windows .NET Framework 4.x csc.exe and WPF assemblies.'
}

$csc = Join-Path $fwDir 'csc.exe'
$wpf = Join-Path $fwDir 'WPF'
$src = Join-Path $PSScriptRoot 'AntigravitySplashLauncher.cs'
$ico = Join-Path $PSScriptRoot 'assets\antigravity-starlight.ico'

$argsList = @(
    '/nologo',
    '/target:winexe',
    '/optimize+',
    "/out:$OutPath",
    "/r:$wpf\PresentationFramework.dll",
    "/r:$wpf\PresentationCore.dll",
    "/r:$wpf\WindowsBase.dll",
    "/r:$fwDir\System.Xaml.dll"
)
if (Test-Path $ico) {
    $argsList += "/win32icon:$ico"
}
$argsList += $src

Write-Host "Building AntigravitySplashLauncher.exe using $csc ..."
& $csc @argsList
if ($LASTEXITCODE -ne 0) {
    throw "csc.exe failed with exit code $LASTEXITCODE"
}

$item = Get-Item $OutPath
Write-Host "Build succeeded: $($item.FullName) ($($item.Length) bytes)"
