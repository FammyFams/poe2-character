<#
  Builds data.js (what the page reads) from data\readings.json plus currency names and icons from the trade site's
  static data (cached in data\static.json). Run by scan.ps1 and add-ingame.ps1; safe to run on its own.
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
$cur = [ordered]@{}
if (Test-Path $static) {
  $s = [IO.File]::ReadAllText($static) | ConvertFrom-Json
  foreach ($e in ($s.result | Where-Object id -eq 'Currency').entries) {
    if ($e.id -eq 'sep') { continue }
    $cur[$e.id] = [ordered]@{ name = $e.text; icon = $(if ($e.image) { "https://web.poecdn.com$($e.image)" } else { '' }) }
  }
}
$cur['exalted'] = $(if ($cur.Contains('exalted')) { $cur['exalted'] } else { [ordered]@{ name = 'Exalted Orb'; icon = '' } })
$readingsJson = if (Test-Path (Join-Path $Here 'data\readings.json')) { [IO.File]::ReadAllText((Join-Path $Here 'data\readings.json')).Trim() } else { '[]' }
if (-not $readingsJson.StartsWith('[')) { $readingsJson = "[$readingsJson]" }
$data = "window.CX = {""league"":""Conquerors of Wraeclast"",""built"":""$((Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))"",""currencies"":$(ConvertTo-Json $cur -Depth 4 -Compress),""readings"":$readingsJson};"
[IO.File]::WriteAllText((Join-Path $Here 'data.js'), $data, $utf8)
Write-Host "Page data rebuilt: $Here\data.js"
