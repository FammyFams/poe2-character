<#
  Refreshes the trade site's static data (currency names and icons, data\static.json) once a week. The Astro site in
  ..\site reads data\*.json at build time. Run by scan.ps1 and add-ingame.ps1.
#>
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$utf8 = New-Object Text.UTF8Encoding $false
$static = Join-Path $Here 'data\static.json'
if (-not (Test-Path $static) -or (Get-Item $static).LastWriteTime -lt (Get-Date).AddDays(-7)) {
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  try { Invoke-WebRequest 'https://www.pathofexile.com/api/trade2/data/static' -UserAgent 'poe2-coach/0.2 (personal build helper; read-only searches)' -UseBasicParsing -OutFile $static }
  catch { Write-Host "  (couldn't refresh currency icons: $($_.Exception.Message))" }
}
Write-Host "Currency data ready in $Here\data (the Astro site in ..\site reads it at build time)."
