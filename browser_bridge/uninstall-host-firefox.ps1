$ErrorActionPreference = 'Stop'
$RegistryPath = 'HKCU:\Software\Mozilla\NativeMessagingHosts\com.kofee4k.lastfm_widget'
$ManifestPath = Join-Path $env:LOCALAPPDATA 'LastfmDiscordWidget\firefox-native-host.json'

if (Test-Path -LiteralPath $RegistryPath) {
    Remove-Item -LiteralPath $RegistryPath -Recurse -Force
}
if (Test-Path -LiteralPath $ManifestPath) {
    Remove-Item -LiteralPath $ManifestPath -Force
}

Write-Host 'Removed the Firefox native host registration. Shared host files and captured data were left untouched.'
