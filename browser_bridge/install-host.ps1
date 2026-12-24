$ErrorActionPreference = 'Stop'
$Exe = Join-Path $PSScriptRoot 'host\dist\lastfm_widget_host.exe'
if (-not (Test-Path -LiteralPath $Exe)) { throw 'Build the native host first by running build-host.ps1.' }
$ExtensionId = Read-Host 'Paste the extension ID shown at chrome://extensions'
if ($ExtensionId -notmatch '^[a-p]{32}$') { throw 'That does not look like a Chrome extension ID (32 letters a-p).' }
$AppDir = Join-Path $env:LOCALAPPDATA 'LastfmDiscordWidget'
New-Item -ItemType Directory -Force -Path $AppDir | Out-Null
$InstalledExe = Join-Path $AppDir 'lastfm_widget_host.exe'
Copy-Item -LiteralPath $Exe -Destination $InstalledExe -Force
$ManifestPath = Join-Path $AppDir 'native-host.json'
$Manifest = @{
    name = 'com.kofee4k.lastfm_widget'
    description = 'Local Last.fm profile data bridge for Discord widget'
    path = $InstalledExe
    type = 'stdio'
    allowed_origins = @("chrome-extension://$ExtensionId/")
}
$ManifestJson = $Manifest | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($ManifestPath, $ManifestJson, [System.Text.UTF8Encoding]::new($false))
$RegistryPath = 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.kofee4k.lastfm_widget'
New-Item -Path $RegistryPath -Force | Out-Null
Set-Item -Path $RegistryPath -Value $ManifestPath
Write-Host "Registered native host for extension $ExtensionId"
Write-Host "Captured profile JSON will be saved under $AppDir\browser_profile.json"
