<#
  Fetches PoE2 price history from poe.ninja (public JSON the poe.ninja site itself uses; read-only, 2 s between calls).
  Writes data\ninja-overview.json (every category, current league: price, volume, 7-day sparkline)
  and data\ninja-history.json (daily price history per currency for this league and past leagues).

    powershell -File fetch-ninja.ps1            # current league overviews + currency history for all leagues
    powershell -File fetch-ninja.ps1 -SkipOld   # current league only (fast, for hourly refresh)
#>
param([switch]$SkipOld)
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$utf8 = New-Object Text.UTF8Encoding $false
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$UA = 'poe2-market-notes/0.1 (personal, read-only)'
$Base = 'https://poe.ninja/poe2/api/economy/exchange/current'
$Current = 'Conquerors of Wraeclast'
$Old = @('Runes of Aldur', 'Forbidden Rites')
$Types = @('Currency','Fragments','Abyss','UncutGems','LineageSupportGems','Essences','SoulCores','Idols','Runes','Ritual','Expedition','Delirium','Breach')

function Get-Json($url) {
  for ($try = 0; $try -lt 3; $try++) {
    try { $r = Invoke-WebRequest $url -UserAgent $UA -UseBasicParsing -TimeoutSec 30; Start-Sleep -Seconds 2; return ($r.Content | ConvertFrom-Json) }
    catch {
      $code = $_.Exception.Response.StatusCode.value__
      if ($code -eq 404) { Start-Sleep -Seconds 2; return $null }
      if ($code -eq 429) { Write-Host "  429 from poe.ninja, waiting 60 s"; Start-Sleep -Seconds 60 } else { Start-Sleep -Seconds 5 }
    }
  }
  return $null
}
function Q($s) { [uri]::EscapeDataString($s) }
$now = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')

# 1. Overviews for every category in the current league
$ov = [ordered]@{ fetched = $now; league = $Current; source = "$Base/overview"; types = [ordered]@{} }
foreach ($t in $Types) {
  $j = Get-Json "$Base/overview?league=$(Q $Current)&type=$t"
  if ($j) { $ov.types[$t] = $j; Write-Host "overview $t : $(@($j.lines).Count) lines" } else { Write-Host "overview $t : none" }
}
[IO.File]::WriteAllText((Join-Path $Here 'data\ninja-overview.json'), (ConvertTo-Json $ov -Depth 12 -Compress), $utf8)

# 2. Daily history per currency (Currency category), current + old leagues
$histFile = Join-Path $Here 'data\ninja-history.json'
$hist = [ordered]@{ fetched = $now; source = "$Base/details"; leagues = [ordered]@{} }
if ($SkipOld -and (Test-Path $histFile)) {
  $prev = [IO.File]::ReadAllText($histFile) | ConvertFrom-Json
  foreach ($p in $prev.leagues.PSObject.Properties) { if ($p.Name -ne $Current) { $hist.leagues[$p.Name] = $p.Value } }
}
$leagues = @($Current); if (-not $SkipOld) { $leagues += $Old }
foreach ($lg in $leagues) {
  $o = Get-Json "$Base/overview?league=$(Q $lg)&type=Currency"
  if (-not $o) { Write-Host "no overview for $lg"; continue }
  $ids = @{}; foreach ($it in $o.items) { $ids[$it.id] = $it.detailsId }
  foreach ($it in $o.core.items) { $ids[$it.id] = $it.detailsId }
  $per = [ordered]@{}
  foreach ($id in $ids.Keys) {
    $d = Get-Json "$Base/details?league=$(Q $lg)&type=Currency&id=$($ids[$id])"
    if (-not $d) { continue }
    $per[$id] = [ordered]@{ name = $d.item.name; pairs = @($d.pairs | ForEach-Object { [ordered]@{ id = $_.id; history = @($_.history) } }) }
  }
  $hist.leagues[$lg] = [ordered]@{ core = $o.core; items = $per }
  Write-Host "history $lg : $($per.Count) currencies"
}
[IO.File]::WriteAllText($histFile, (ConvertTo-Json $hist -Depth 12 -Compress), $utf8)
Write-Host "Saved data\ninja-overview.json and data\ninja-history.json"
