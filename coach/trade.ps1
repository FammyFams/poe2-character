<#
  PoE2 Coach - market check. Runs item searches on the official trade site (pathofexile.com/api/trade2, the same
  searches the trade website makes; no login) and writes what's for sale, cheapest first, to last-run\trade.md.
  Read-only: it never whispers or contacts anyone. Keeps under the site's rate limits (about 1 search per 11 s).

    powershell -File trade.ps1 [-Searches last-run\searches.json] [-League "Conquerors of Wraeclast"] [-Show 6]

  searches.json is a list like:
  [ { "name": "Lightning quiver", "why": "...", "category": "armour.quiver", "maxLevel": 32, "rarity": "nonunique",
      "stats": [ { "text": "Adds # to # Lightning damage to Attacks", "min": 10 },
                 { "text": "#% increased Attack Speed", "min": 5 } ] } ]
  "text" is the stat as the trade site writes it (pseudo stats like "+#% total to Cold Resistance" work too), or give "id".
  Optional per search: "type" (base type), "uniqueName", "maxPrice" (in exalted), "status" ("online" default, or "any").
#>
param(
  [string]$Searches = (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'last-run\searches.json'),
  [string]$League = 'Conquerors of Wraeclast',
  [int]$Show = 6,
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
function Invoke-Trade([string]$method, [string]$url, $body) {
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

# ---------- run ----------
$list = [IO.File]::ReadAllText($Searches) | ConvertFrom-Json
$md = New-Object Text.StringBuilder
[void]$md.AppendLine("# Market check: $League ($(Get-Date -Format 'yyyy-MM-dd HH:mm'))").AppendLine()
[void]$md.AppendLine("Cheapest online listings from the official trade site, with the search link for each. Prices are what sellers ask (1 exalted ~ several chaos; divine >> exalted).").AppendLine()

foreach ($q in $list) {
  Write-Host "Searching: $($q.name)"
  $filters = @(); $skipped = @()
  foreach ($s in $q.stats) {
    $id = Get-StatId $s
    if ($id) { $f = @{ id = $id; disabled = $false }; if ($null -ne $s.min) { $f.value = @{ min = $s.min } }; $filters += $f }
    else { $skipped += $s.text }
  }
  $qf = @{}
  $tf = @{}
  if ($q.category) { $tf.category = @{ option = $q.category } }
  if ($q.rarity)   { $tf.rarity = @{ option = $q.rarity } }
  if ($tf.Count)   { $qf.type_filters = @{ filters = $tf } }
  if ($q.maxLevel) { $qf.req_filters  = @{ filters = @{ lvl = @{ max = [int]$q.maxLevel } } } }
  if ($q.maxPrice) { $qf.trade_filters = @{ filters = @{ price = @{ max = $q.maxPrice; option = 'exalted' } } } }
  $status = if ($q.status) { $q.status } else { 'online' }
  $query = @{ status = @{ option = $status }; stats = @(@{ type = 'and'; filters = $filters }); filters = $qf }
  if ($q.type) { $query.type = $q.type }
  if ($q.uniqueName) { $query.name = $q.uniqueName }

  [void]$md.AppendLine("## $($q.name)")
  if ($q.why) { [void]$md.AppendLine("_Why:_ $($q.why)") }
  $crit = ($q.stats | ForEach-Object { if ($null -ne $_.min) { "$($_.text) (min $($_.min))" } else { $_.text } }) -join '; '
  [void]$md.AppendLine("_Search:_ $($q.category) | level <= $($q.maxLevel) | $crit")
  if ($skipped) { [void]$md.AppendLine("_Couldn't match these stats, so they were left out:_ $($skipped -join '; ')") }

  try {
    $res = Invoke-Trade 'POST' "$Api/search/poe2/$leagueUrl" @{ query = $query; sort = @{ price = 'asc' } }
  } catch {
    [void]$md.AppendLine("Search failed: $($_.Exception.Message)").AppendLine(); continue
  }
  [void]$md.AppendLine("_Listings found:_ $($res.total)   _Link:_ $Site/$leagueUrl/$($res.id)").AppendLine()
  $ids = @($res.result | Select-Object -First $Show)
  if (-not $ids.Count) { [void]$md.AppendLine("Nothing listed. Loosen the numbers or raise the level.").AppendLine(); continue }

  $items = (Invoke-Trade 'GET' "$Api/fetch/$($ids -join ',')?query=$($res.id)" $null).result
  [void]$md.AppendLine("| Price | Item | Req lvl | Mods |").AppendLine("|---|---|---|---|")
  foreach ($x in $items) {
    if (-not $x) { continue }
    $i = $x.item; $p = $x.listing.price
    $price = if ($p) { "$($p.amount) $($p.currency)" } else { 'no price' }
    $lvl = ($i.requirements | Where-Object name -eq 'Level' | ForEach-Object { $_.values[0][0] }) -join ''
    $mods = @()
    foreach ($m in @($i.implicitMods) + @($i.runeMods) + @($i.explicitMods)) {
      if (-not $m) { continue }
      if ($m -is [string]) { $mods += (Clean $m); continue }
      $tier = ($m.mods | Where-Object tier | Select-Object -First 1).tier
      $mods += (Clean $m.description) + $(if ($tier) { " ($tier)" } else { '' })
    }
    $nm = (@($i.name, $i.typeLine) | Where-Object { $_ }) -join ', '
    [void]$md.AppendLine("| $price | $nm ($($i.rarity), ilvl $($i.ilvl)) | $lvl | $(($mods -join '<br>') -replace '\|', '/') |")
  }
  [void]$md.AppendLine()
}

[IO.File]::WriteAllText($Out, $md.ToString(), (New-Object Text.UTF8Encoding $false))
Write-Host "Saved: $Out"
