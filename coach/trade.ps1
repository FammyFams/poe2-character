<#
  PoE2 Coach - market check. Runs item searches on the official trade site (pathofexile.com/api/trade2, the same
  searches the trade website makes; no login) and writes what's for sale, cheapest first, to last-run\trade.md.
  Read-only: it never whispers or contacts anyone. Keeps under the site's rate limits (about 1 search per 11 s).

    powershell -File trade.ps1 [-Searches last-run\searches.json] [-League "Conquerors of Wraeclast"] [-Show 6] [-Passes 2]

  searches.json is a list like:
  [ { "name": "Lightning quiver", "why": "...", "category": "armour.quiver", "maxLevel": 32, "rarity": "nonunique",
      "stats": [ { "text": "Adds # to # Lightning damage to Attacks", "min": 10 },
                 { "text": "#% increased Attack Speed", "min": 5 } ] } ]
  "text" is the stat as the trade site writes it (pseudo stats like "+#% total to Cold Resistance" work too), or give "id".
  Optional per search: "maxStr"/"maxDex"/"maxInt" (only items you can wear), "type" (base type), "minEv" (minimum evasion rating on the item), "minDps" (minimum total weapon DPS), "uniqueName", "maxPrice" (in exalted), "status" ("online" default, or "any").
#>
param(
  [string]$Searches = (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'last-run\searches.json'),
  [string]$League = 'Conquerors of Wraeclast',
  [int]$Show = 6,
  [int]$Passes = 2,
  [string]$Out
)
$ErrorActionPreference = 'Stop'
$Here  = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Out) { $Out = Join-Path (Split-Path -Parent $Searches) 'trade.md' }
$Api   = 'https://www.pathofexile.com/api/trade2'
$Site  = 'https://pathofexile2.com/trade/search/poe2'
$UA    = 'poe2-coach/0.2 (personal build helper; read-only searches)'
$Cache = Join-Path $Here 'cache'
New-Item -ItemType Directory -Force -Path $Cache | Out-Null
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$leagueUrl = [uri]::EscapeDataString($League)

function Wait-RateLimit($resp) {
  # X-Rate-Limit-Ip: "max:period:penalty,..."  X-Rate-Limit-Ip-State: "hits:period:activePenalty,..."
  $rules = "$($resp.Headers['X-Rate-Limit-Ip'])" -split ','
  $state = "$($resp.Headers['X-Rate-Limit-Ip-State'])" -split ','
  $wait = 0
  for ($i = 0; $i -lt [Math]::Min($rules.Count, $state.Count); $i++) {
    $r = $rules[$i] -split ':'; $s = $state[$i] -split ':'
    if ($r.Count -lt 3 -or $s.Count -lt 3) { continue }
    if ([int]$s[2] -gt 0) { $wait = [Math]::Max($wait, [int]$s[2]) }                       # already penalised
    elseif ([int]$s[0] -ge [int]$r[0] - 1) { $wait = [Math]::Max($wait, [int]$r[1]) }     # about to hit a window
  }
  if ($wait -gt 0) { Write-Host "  (waiting $wait s for the trade site's rate limit)"; Start-Sleep -Seconds $wait }
}
function Invoke-Trade([string]$method, [string]$url, $body, [switch]$NoWait) {
  for ($try = 0; $try -lt 3; $try++) {
    try {
      $p = @{ Uri = $url; Method = $method; UserAgent = $UA; UseBasicParsing = $true; Headers = @{ Accept = 'application/json' } }
      if ($body) { $p.Body = [Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Depth 12 -Compress)); $p.ContentType = 'application/json' }
      $resp = Invoke-WebRequest @p
      $json = [Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray()) | ConvertFrom-Json
      Wait-RateLimit $resp
      return $json
    } catch {
      $r = $_.Exception.Response
      if ($r -and [int]$r.StatusCode -eq 429) {
        if ($NoWait) { throw "rate limited" }
        $sec = [int]("0" + $r.Headers['Retry-After']); if ($sec -lt 5) { $sec = 60 }
        Write-Host "  (rate limited: waiting $sec s)"; Start-Sleep -Seconds $sec; continue
      }
      throw
    }
  }
  throw "Trade site kept rate-limiting; try again later."
}

# ---------- stat text -> trade stat id ----------
$statFile = Join-Path $Cache 'stats.json'
if (-not (Test-Path $statFile) -or (Get-Item $statFile).LastWriteTime -lt (Get-Date).AddDays(-3)) {
  Invoke-WebRequest "$Api/data/stats" -UserAgent $UA -UseBasicParsing -OutFile $statFile
}
$statGroups = ([IO.File]::ReadAllText($statFile) | ConvertFrom-Json).result
function Norm([string]$t) { ($t.ToLower() -replace '^\+', '' -replace '\s+', ' ').Trim() }
$statIndex = @{}
foreach ($pref in 'explicit', 'pseudo', 'implicit', 'rune', 'enchant', 'fractured', 'desecrated', 'skill') {
  foreach ($g in $statGroups | Where-Object id -eq $pref) {
    foreach ($e in $g.entries) { $k = Norm $e.text; if (-not $statIndex.ContainsKey($k)) { $statIndex[$k] = $e.id } }
  }
}
function Get-StatId($s) {
  if ($s.id) { return $s.id }
  $k = Norm $s.text
  if ($statIndex.ContainsKey($k)) { return $statIndex[$k] }
  $k2 = $k -replace '\d+(\.\d+)?', '#'
  if ($statIndex.ContainsKey($k2)) { return $statIndex[$k2] }
  return $null
}
function Clean([string]$t) { $t -replace '\[[^\]|]*\|([^\]]*)\]', '$1' -replace '\[([^\]]*)\]', '$1' }

# ---------- currency rates (official exchange) -> value of each currency in exalted ----------
function Get-Rates {
  $file = Join-Path $Cache 'rates.json'
  if ((Test-Path $file) -and (Get-Item $file).LastWriteTime -gt (Get-Date).AddHours(-3)) {
    $o = [IO.File]::ReadAllText($file) | ConvertFrom-Json; $h = @{}; $o.PSObject.Properties | ForEach-Object { $h[$_.Name] = [double]$_.Value }; return $h
  }
  # fallback = rates measured on the exchange on 2026-12-12 (or the last saved ones, if there are any)
  $rates = @{ exalted = 1.0; chaos = 1.0; divine = 50.0; alch = 0.25; regal = 0.33; annul = 2.0; vaal = 1.0; aug = 0.05; transmute = 0.03 }
  if (Test-Path $file) { ([IO.File]::ReadAllText($file) | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $rates[$_.Name] = [double]$_.Value } }
  # Offers are whole numbers, so each currency is read from the side that isn't rounded to 1:1, using the 2nd-best offer
  # (a real price, not a one-off). Cheap ones from sellers of exalted ("4 alch -> 1 ex"), dear ones from sellers of the
  # currency ("1 divine -> 45 ex"). Only 4 requests: the exchange has a stricter rate limit than item search.
  $plan = @{ alch = 'sell'; regal = 'sell'; chaos = 'buy'; divine = 'buy' }
  foreach ($c in $plan.Keys) {
    try {
      if ($plan[$c] -eq 'sell') {
        $r = Invoke-Trade 'POST' "$Api/exchange/poe2/$leagueUrl" @{ query = @{ status = @{ option = 'online' }; have = @($c); want = @('exalted') }; sort = @{ have = 'asc' }; engine = 'new' } -NoWait
        $v = @($r.result.PSObject.Properties | Select-Object -First 6 | ForEach-Object { $o = $_.Value.listing.offers[0]; [double]$o.item.amount / [double]$o.exchange.amount } | Sort-Object -Descending)
      } else {
        $r = Invoke-Trade 'POST' "$Api/exchange/poe2/$leagueUrl" @{ query = @{ status = @{ option = 'online' }; have = @('exalted'); want = @($c) }; sort = @{ have = 'asc' }; engine = 'new' } -NoWait
        $v = @($r.result.PSObject.Properties | Select-Object -First 6 | ForEach-Object { $o = $_.Value.listing.offers[0]; [double]$o.exchange.amount / [double]$o.item.amount } | Sort-Object)
      }
      if ($v.Count -ge 2) { $rates[$c] = $v[1] } elseif ($v.Count) { $rates[$c] = $v[0] }
      Start-Sleep -Seconds 4
    } catch {
      Write-Host "  (currency exchange busy: using saved/default rates instead)"; break    # don't sit out a long cooldown
    }
  }
  [IO.File]::WriteAllText($file, ($rates | ConvertTo-Json), (New-Object Text.UTF8Encoding $false))
  $rates
}
$Rates = Get-Rates
function To-Ex($p) { if (-not $p) { return $null }; $r = $Rates[$p.currency]; if ($null -eq $r) { return $null }; [double]$p.amount * $r }
function Fmt([double]$ex) {
  if ($ex -ge $Rates.divine * 0.9) { return ('{0:0.#} div (~{1:0} ex)' -f ($ex / $Rates.divine), $ex) }
  if ($ex -lt 0.95) { return ('~{0:0.##} ex' -f $ex) }
  return ('~{0:0.#} ex' -f $ex)
}

# ---------- build each search's query ----------
function Get-Query($q) {
  $filters = @(); $skipped = @()
  foreach ($s in $q.stats) {
    $id = Get-StatId $s
    if ($id) { $f = @{ id = $id; disabled = $false }; if ($null -ne $s.min) { $f.value = @{ min = $s.min } }; $filters += $f }
    else { $skipped += $s.text }
  }
  $qf = @{}; $tf = @{}
  if ($q.category) { $tf.category = @{ option = $q.category } }
  if ($q.rarity)   { $tf.rarity = @{ option = $q.rarity } }
  if ($tf.Count)   { $qf.type_filters = @{ filters = $tf } }
  $rf = @{}
  if ($q.maxLevel) { $rf.lvl = @{ max = [int]$q.maxLevel } }
  if ($null -ne $q.maxStr) { $rf.str = @{ max = [int]$q.maxStr } }
  if ($null -ne $q.maxDex) { $rf.dex = @{ max = [int]$q.maxDex } }
  if ($null -ne $q.maxInt) { $rf.int = @{ max = [int]$q.maxInt } }
  if ($rf.Count)   { $qf.req_filters = @{ filters = $rf } }
  $ef = @{}
  if ($q.minEv)    { $ef.ev  = @{ min = [int]$q.minEv } }
  if ($q.minDps)   { $ef.dps = @{ min = [int]$q.minDps } }
  if ($ef.Count)   { $qf.equipment_filters = @{ filters = $ef } }
  if ($q.maxPrice) { $qf.trade_filters = @{ filters = @{ price = @{ max = $q.maxPrice; option = 'exalted' } } } }
  $status = if ($q.status) { $q.status } else { 'online' }
  $query = @{ status = @{ option = $status }; stats = @(@{ type = 'and'; filters = $filters }); filters = $qf }
  if ($q.type) { $query.type = $q.type }
  if ($q.uniqueName) { $query.name = $q.uniqueName }
  @{ query = $query; skipped = $skipped }
}

# one pass of one search: the 10 cheapest listings, with prices in exalted
function Invoke-Search($q) {
  $b = Get-Query $q
  $res = Invoke-Trade 'POST' "$Api/search/poe2/$leagueUrl" @{ query = $b.query; sort = @{ price = 'asc' } }
  $ids = @($res.result | Select-Object -First 10)
  $items = @()
  if ($ids.Count) { $items = @((Invoke-Trade 'GET' "$Api/fetch/$($ids -join ',')?query=$($res.id)" $null).result | Where-Object { $_ }) }
  $ex = @($items | ForEach-Object { To-Ex $_.listing.price } | Where-Object { $null -ne $_ } | Sort-Object)
  [pscustomobject]@{
    Total = $res.total; Id = $res.id; Items = $items; Skipped = $b.skipped
    Cheapest = $(if ($ex.Count) { $ex[0] } else { $null })
    Median   = $(if ($ex.Count) { $ex[[int][Math]::Floor(($ex.Count - 1) / 2)] } else { $null })
    Time = Get-Date
  }
}

# ---------- run: every search twice (a "double check"), a minute or more apart ----------
# (ForEach-Object unrolls the JSON list: in PowerShell 5.1, @(... | ConvertFrom-Json) would wrap the whole list as one item)
$list = @(([IO.File]::ReadAllText($Searches) | ConvertFrom-Json) | ForEach-Object { $_ })
$results = @{}
foreach ($pass in 1..$Passes) {
  if ($pass -gt 1) { Write-Host "Double-checking prices (pass $pass of $Passes)..." }
  for ($n = 0; $n -lt $list.Count; $n++) {
    $q = $list[$n]
    Write-Host "Searching: $($q.name)"
    try { $r = Invoke-Search $q } catch { $r = [pscustomobject]@{ Error = $_.Exception.Message } }
    if (-not $results[$n]) { $results[$n] = @() }
    $results[$n] += $r
  }
}

$rateLine = ($Rates.Keys | Where-Object { $_ -ne 'exalted' } | Sort-Object | ForEach-Object { "1 $_ = $('{0:0.##}' -f $Rates[$_]) ex" }) -join ', '
$md = New-Object Text.StringBuilder
[void]$md.AppendLine("# Market check: $League ($(Get-Date -Format 'yyyy-MM-dd HH:mm'))").AppendLine()
[void]$md.AppendLine("Online listings from the official trade site, cheapest first. Every search was run $Passes times, a minute or more apart, to double-check the prices. ""Typical"" = the middle price of the 10 cheapest listings. Prices are what sellers ask, converted to exalted with today's rates from the official currency exchange: $rateLine.").AppendLine()

for ($n = 0; $n -lt $list.Count; $n++) {
  $q = $list[$n]; $rs = @($results[$n]); $last = $rs[-1]
  [void]$md.AppendLine("## $($q.name)")
  if ($q.why) { [void]$md.AppendLine("_Why:_ $($q.why)") }
  $crit = ($q.stats | ForEach-Object { if ($null -ne $_.min) { "$($_.text) (min $($_.min))" } else { $_.text } }) -join '; '
  [void]$md.AppendLine("_Search:_ $($q.category) | level <= $($q.maxLevel) | $crit")
  if ($last.Error) { [void]$md.AppendLine("Search failed: $($last.Error)").AppendLine(); continue }
  if ($last.Skipped) { [void]$md.AppendLine("_Couldn't match these stats, so they were left out:_ $($last.Skipped -join '; ')") }
  [void]$md.AppendLine("_Listings found:_ $($last.Total)   _Link:_ $Site/$leagueUrl/$($last.Id)")
  $checks = for ($k = 0; $k -lt $rs.Count; $k++) {
    $r = $rs[$k]
    if ($r.Error) { "check $($k + 1) ($($r.Time)): failed" }
    elseif ($null -eq $r.Cheapest) { "check $($k + 1) at $($r.Time.ToString('HH:mm')): nothing listed" }
    else { "check $($k + 1) at $($r.Time.ToString('HH:mm')): cheapest $(Fmt $r.Cheapest), typical $(Fmt $r.Median), $($r.Total) listed" }
  }
  [void]$md.AppendLine("_Price check:_ $($checks -join ' | ')")
  $ch = @($rs | Where-Object { $null -ne $_.Cheapest } | ForEach-Object Cheapest)
  if ($ch.Count -ge 2) {
    $lo = ($ch | Measure-Object -Minimum).Minimum; $hi = ($ch | Measure-Object -Maximum).Maximum
    $verdict = if ($hi -le [Math]::Max($lo * 1.5, $lo + 1)) { 'prices held steady between checks' } else { 'prices moved between checks: expect to pay nearer the higher number' }
    [void]$md.AppendLine("_Verdict:_ $verdict.")
  }
  [void]$md.AppendLine()
  if (-not $last.Items.Count) { [void]$md.AppendLine("Nothing listed. Loosen the numbers or raise the level.").AppendLine(); continue }

  [void]$md.AppendLine("| Price | ~Exalted | Item | Req lvl | Mods | Icon |").AppendLine("|---|---|---|---|---|---|")
  foreach ($x in ($last.Items | Select-Object -First $Show)) {
    $i = $x.item; $p = $x.listing.price
    $price = if ($p) { "$($p.amount) $($p.currency)" } else { 'no price' }
    $exv = To-Ex $p; $exs = if ($null -ne $exv) { Fmt $exv } else { '?' }
    $lvl = ($i.requirements | Where-Object name -eq 'Level' | ForEach-Object { $_.values[0][0] }) -join ''
    $mods = @()
    foreach ($m in @($i.implicitMods) + @($i.runeMods) + @($i.explicitMods)) {
      if (-not $m) { continue }
      if ($m -is [string]) { $mods += (Clean $m); continue }
      $tier = ($m.mods | Where-Object tier | Select-Object -First 1).tier
      $mods += (Clean $m.description) + $(if ($tier) { " ($tier)" } else { '' })
    }
    $nm = (@($i.name, $i.typeLine) | Where-Object { $_ }) -join ', '
    # weapons: the trade site's own DPS numbers (total / physical / elemental)
    if ($i.extended.dps) { $nm += " · DPS $([int]$i.extended.dps) (phys $([int]$i.extended.pdps), ele $([int]$i.extended.edps))" }
    [void]$md.AppendLine("| $price | $exs | $nm ($($i.rarity), ilvl $($i.ilvl)) | $lvl | $(($mods -join '<br>') -replace '\|', '/') | $($i.icon) |")
  }
  [void]$md.AppendLine()
}

[IO.File]::WriteAllText($Out, $md.ToString(), (New-Object Text.UTF8Encoding $false))
Write-Host "Saved: $Out"
