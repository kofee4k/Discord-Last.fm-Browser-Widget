$ErrorActionPreference = 'Stop'

$Exe = Join-Path $PSScriptRoot 'host\dist\lastfm_widget_host.exe'
if (-not (Test-Path -LiteralPath $Exe)) { throw 'Build the native host first by running build-host.ps1.' }

$FirefoxExtensionId = 'lastfm-widget-bridge@kofee4k'
$AppDir = Join-Path $env:LOCALAPPDATA 'LastfmDiscordWidget'
New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
$InstalledExe = Join-Path $AppDir 'lastfm_widget_host.exe'
Copy-Item -LiteralPath $Exe -Destination $InstalledExe -Force

$ManifestPath = Join-Path $AppDir 'firefox-native-host.json'
$Manifest = @{
    name = 'com.kofee4k.lastfm_widget'
    description = 'Local Last.fm profile data bridge for Discord widget'
    path = $InstalledExe
    type = 'stdio'
    allowed_extensions = @($FirefoxExtensionId)
}
$ManifestJson = $Manifest | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($ManifestPath, $ManifestJson, [System.Text.UTF8Encoding]::new($false))

$RegistryPath = 'HKCU:\Software\Mozilla\NativeMessagingHosts\com.kofee4k.lastfm_widget'
New-Item -Path $RegistryPath -Force | Out-Null
Set-Item -Path $RegistryPath -Value $ManifestPath
Write-Host "Registered native host for Firefox extension $FirefoxExtensionId"
Write-Host "Captured profile JSON will be saved under $AppDir\browser_profile.json"
