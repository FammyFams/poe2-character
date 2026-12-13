<#
  Market refresh, run by hand when you want fresh numbers (nothing runs on a timer):
    powershell -File currency\refresh.ps1            # read everything, commit the data and push (site rebuilds for friends)
    powershell -File currency\refresh.ps1 -NoPush    # read only
  1. GGG's hourly Currency Exchange feed (fetch-cx.mjs): fills in every hour since the last refresh, so the hourly
     history has no gaps however long you wait between runs
  2. poe.ninja overview and daily history (fetch-ninja.ps1 -SkipOld)
  3. trade-site bulk scan (scan.ps1, one query per 15 s, stops on a 429; about 10 min, skip with -NoScan)
  Search-only: no whispers, no orders. Log: currency\data\refresh.log (not committed).
#>
param([switch]$NoPush, [switch]$NoScan)
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Repo = Split-Path -Parent $Here
$Log = Join-Path $Here 'data\refresh.log'
function Say($m) { "$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')) $m" | Add-Content -Path $Log -Encoding UTF8 }

$mutex = New-Object Threading.Mutex($false, 'Global\poe2-market-refresh')
if (-not $mutex.WaitOne(0)) { Say 'previous run still going, skipped'; exit 0 }
try {
  Say 'start'
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Here 'fetch-ninja.ps1') -SkipOld *>> $Log
  & node (Join-Path $Here 'fetch-cx.mjs') 'Conquerors of Wraeclast' 2026-12-10 *>> $Log
  if (-not $NoScan) { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Here 'scan.ps1') *>> $Log }
  if (-not $NoPush) {
    Push-Location $Repo
    git add currency/data/readings.json currency/data/ninja-overview.json currency/data/ninja-history.json currency/data/cx-conquerors-of-wraeclast.json *>> $Log
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
      git commit -m "Data: market refresh $((Get-Date).ToUniversalTime().ToString('yyyy-MM-dd HH:mm'))Z" -- currency/data/readings.json currency/data/ninja-overview.json currency/data/ninja-history.json currency/data/cx-conquerors-of-wraeclast.json *>> $Log
      git pull --rebase --autostash *>> $Log
      git push *>> $Log
      Say "pushed ($LASTEXITCODE)"
    } else { Say 'no data change' }
    Pop-Location
  }
  Say 'done'
} finally { $mutex.ReleaseMutex() }
