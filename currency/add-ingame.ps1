<#
  Adds one timestamped reading from the in-game Currency Exchange (read off the screen) to data\readings.json,
  then rebuilds data.js. All prices are in Exalted Orbs per 1 of the currency.

    powershell -File add-ingame.ps1 -Currency divine -Ask 66 -Bid 64 [-Market 65] [-AskStock 120] [-BidStock 300] [-Note "..."]

  -Ask    exalted you pay to buy 1 (cheapest order you could fill)
  -Bid    exalted you get for selling 1 (best order you could fill)
  -Market the exchange's own market ratio, if it shows one
  -Time   when it was read (default: now)
#>
param(
  [Parameter(Mandatory)][string]$Currency,
  [double]$Ask, [double]$Bid, [double]$Market,
  [double]$AskStock, [double]$BidStock,
  [string]$Note = '',
  [datetime]$Time = (Get-Date)
)
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$File = Join-Path $Here 'data\readings.json'
$utf8 = New-Object Text.UTF8Encoding $false
New-Item -ItemType Directory -Force -Path (Join-Path $Here 'data') | Out-Null

$readings = [Collections.ArrayList]@()
if (Test-Path $File) { $old = [IO.File]::ReadAllText($File) | ConvertFrom-Json; foreach ($x in $old) { [void]$readings.Add($x) } }
$rec = [ordered]@{ t = $Time.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'); src = 'ingame'; cur = $Currency; ask = @(); bid = @() }
if ($PSBoundParameters.ContainsKey('Ask')) { $rec.ask = @([ordered]@{ r = $Ask; s = $(if ($PSBoundParameters.ContainsKey('AskStock')) { $AskStock } else { $null }) }) }
if ($PSBoundParameters.ContainsKey('Bid')) { $rec.bid = @([ordered]@{ r = $Bid; s = $(if ($PSBoundParameters.ContainsKey('BidStock')) { $BidStock } else { $null }) }) }
if ($PSBoundParameters.ContainsKey('Market')) { $rec.mkt = $Market }
if ($Note) { $rec.note = $Note }
[void]$readings.Add($rec)
[IO.File]::WriteAllText($File, (ConvertTo-Json @($readings) -Depth 6 -Compress), $utf8)
Write-Host "Added in-game reading: $Currency (ask $Ask, bid $Bid, market $Market) at $($rec.t)"
& (Join-Path $Here 'build.ps1')
