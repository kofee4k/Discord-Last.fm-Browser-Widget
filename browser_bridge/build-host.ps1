$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Run this build script in Windows PowerShell 5.1 (powershell.exe), which includes the .NET Framework compiler.'
}
$HostDir = Join-Path $PSScriptRoot 'host'
$OutputDir = Join-Path $HostDir 'dist'
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$Source = Get-Content -LiteralPath (Join-Path $HostDir 'host.cs') -Raw
$OutputExe = Join-Path $OutputDir 'lastfm_widget_host.exe'
Add-Type -TypeDefinition $Source -Language CSharp -ReferencedAssemblies 'System.Web.Extensions.dll' -OutputType ConsoleApplication -OutputAssembly $OutputExe
Write-Host "Built: $OutputExe"
