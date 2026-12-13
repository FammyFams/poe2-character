<#
  Currency market scan. Reads the official trade site's bulk currency exchange (pathofexile.com/api/trade2/exchange,
  the same searches the website makes; no login) for each currency against Exalted Orbs, both directions, and adds one
  timestamped reading per currency to data\readings.json. Then rebuilds data.js for the page.
  Read-only: it never whispers or contacts anyone.

    powershell -File scan.ps1 [-Currencies divine,chaos] [-League "Conquerors of Wraeclast"]

  Rate limits (from the site's headers): 5 per 15 s, 10 per 90 s, 30 per 5 min; going over locks you out for up to
  30 min, on the trade website too. So: one query every 15 s (11 s still drew a 10-minute lockout), and on a 429 the scan stops and keeps what it has.
  A full scan of the default list is 38 queries, about 10 minutes.
#>
param(
  [string[]]$Currencies = @('divine', 'chaos', 'annul', 'alch', 'regal', 'vaal', 'aug', 'transmute', 'chance', 'artificers',
    'gcp', 'bauble', 'fracturing-orb', 'greater-exalted-orb', 'perfect-exalted-orb', 'greater-jewellers-orb',
    'perfect-jewellers-orb', 'hinekoras-lock', 'mirror'),
  [string]$League = 'Conquerors of Wraeclast',
  [int]$Gap = 15
)
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$File = Join-Path $Here 'data\readings.json'
$Api  = 'https://www.pathofexile.com/api/trade2'
$UA   = 'poe2-coach/0.2 (personal build helper; read-only searches)'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$lg = [uri]::EscapeDataString($League)
$utf8 = New-Object Text.UTF8Encoding $false
New-Item -ItemType Directory -Force -Path (Join-Path $Here 'data') | Out-Null

$script:stopped = $false
function Get-Offers($have, $want) {
  if ($script:stopped) { return $null }
  $b = @{ query = @{ status = @{ option = 'online' }; have = @($have); want = @($want) }; sort = @{ have = 'asc' }; engine = 'new' } | ConvertTo-Json -Depth 8 -Compress
  try {
    $resp = Invoke-WebRequest "$Api/exchange/poe2/$lg" -Method POST -Body $b -ContentType 'application/json' -UserAgent $UA -UseBasicParsing
  } catch {
    $r = $_.Exception.Response
    if ($r -and [int]$r.StatusCode -eq 429) {
      Write-Host "  Trade site says slow down (wait $($r.Headers['Retry-After']) s). Stopping here and keeping what was read."
      $script:stopped = $true; return $null
    }
    Write-Host "  error $have -> $want : $($_.Exception.Message)"; return @()
  }
  # wait: at least $Gap s, longer if any window is nearly full
  $wait = $Gap
  $rules = "$($resp.Headers['X-Rate-Limit-Ip'])" -split ','; $state = "$($resp.Headers['X-Rate-Limit-Ip-State'])" -split ','
  for ($i = 0; $i -lt [Math]::Min($rules.Count, $state.Count); $i++) {
    $ru = $rules[$i] -split ':'; $st = $state[$i] -split ':'; if ($ru.Count -lt 3 -or $st.Count -lt 3) { continue }
    if ([int]$st[2] -gt 0) { $wait = [Math]::Max($wait, [int]$st[2]) } elseif ([int]$st[0] -ge [int]$ru[0] - 1) { $wait = [Math]::Max($wait, [int]$ru[1]) }
  }
  $j = $resp.Content | ConvertFrom-Json
  $out = @()
  if ($j.result -isnot [array]) {
    foreach ($p in $j.result.PSObject.Properties) {
      $o = @($p.Value.listing.offers)[0]; if (-not $o) { continue }
      # pay = what the seller wants from you (your $have), get = what they give (your $want)
      $out += [pscustomobject]@{ pay = [double]$o.exchange.amount; get = [double]$o.item.amount; stock = [double]$o.item.stock }
    }
  }
  Start-Sleep -Seconds $wait
  , $out
}

$readings = [Collections.ArrayList]@()
if (Test-Path $File) { $old = [IO.File]::ReadAllText($File) | ConvertFrom-Json; foreach ($x in $old) { [void]$readings.Add($x) } }
$scanId = (Get-Date).ToUniversalTime().ToString('yyyyMMddHHmmss')
$n = 0
foreach ($c in $Currencies) {
  if ($script:stopped) { break }
  # buy $c with exalted: rate = exalted per 1 $c (cheapest first)
  $buy = Get-Offers 'exalted' $c
  # sell $c for exalted: rate = exalted you get per 1 $c (best first); stock = how many $c they will take
  $sell = Get-Offers $c 'exalted'
  if ($script:stopped) { break }     # don't record a half-read currency
  $ask = @($buy | Where-Object { $_.get -gt 0 } | ForEach-Object { [ordered]@{ r = [Math]::Round($_.pay / $_.get, 4); s = [Math]::Floor($_.stock) } } | Sort-Object { $_.r } | Select-Object -First 8)
  $bid = @($sell | Where-Object { $_.pay -gt 0 } | ForEach-Object { $r = $_.get / $_.pay; [ordered]@{ r = [Math]::Round($r, 4); s = [Math]::Floor($_.stock / $r) } } | Sort-Object { - $_.r } | Select-Object -First 8)
  # re-read the file first so readings added meanwhile (add-ingame.ps1) are kept
  $readings = [Collections.ArrayList]@(); if (Test-Path $File) { $old = [IO.File]::ReadAllText($File) | ConvertFrom-Json; foreach ($x in $old) { [void]$readings.Add($x) } }
  [void]$readings.Add([ordered]@{ t =(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'); src = 'trade'; scan = $scanId; cur = $c; ask = $ask; bid = $bid })
  $n++
  Write-Host ("  {0,-24} buy {1,-8} sell {2}" -f $c, $(if ($ask.Count) { "$($ask[0].r) ex" } else { '-' }), $(if ($bid.Count) { "$($bid[0].r) ex" } else { '-' }))
  [IO.File]::WriteAllText($File, (ConvertTo-Json @($readings) -Depth 6 -Compress), $utf8)
}
Write-Host "Read $n of $($Currencies.Count) currencies."
& (Join-Path $Here 'build.ps1')
