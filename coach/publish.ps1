<#
  PoE2 Coach - publish step. Rebuilds the GitHub Pages home page (index.html at the repo root) from ..\reports\
  and pushes. The site is served from the repo root:
    index.html            home: latest coach report, every report, and the build sheet
    latest.html           the newest report, with a small bar back to the home page
    reports\*.html        every report
    build-sheet\          the Fammerman build sheet
    currency\             currency exchange page (currency\scan.ps1 refreshes it)

    powershell -File publish.ps1 [-NoPush]
#>
param([switch]$NoPush)
$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Reports = Join-Path $Root 'reports'
$utf8    = New-Object Text.UTF8Encoding $false
New-Item -ItemType File -Force -Path (Join-Path $Root '.nojekyll') | Out-Null

$all = @(Get-ChildItem $Reports -Filter '*.html' -ErrorAction SilentlyContinue | Sort-Object Name -Descending)
if (-not $all.Count) { throw "No reports yet: run analyze.ps1 first." }
$latest = $all | Sort-Object LastWriteTime -Descending | Select-Object -First 1

function Get-Label($f) { $f.BaseName -replace '^(.*)-(\d{4}-\d\d-\d\d)_(\d\d)(\d\d)$', '$1 &middot; $2 $3:$4' }
$gold = 'color:#e0b85a'

# latest.html = newest report with a bar back home
$html = [IO.File]::ReadAllText($latest.FullName) -replace '(src|href)="assets/', '$1="reports/assets/'
$bar = "<div style=""position:sticky;top:0;z-index:99;background:#0b0907;border-bottom:1px solid #5a4520;padding:8px 14px;font:14px system-ui,sans-serif;color:#c8b48a""><a style=""$gold"" href=""index.html"">&larr; PoE2 home</a> &middot; latest coach report</div>"
$m = [regex]::Match($html, '<body[^>]*>', 'IgnoreCase')
$html = if ($m.Success) { $html.Insert($m.Index + $m.Length, $bar) } else { $bar + $html }
[IO.File]::WriteAllText((Join-Path $Root 'latest.html'), $html, $utf8)

$rows = ($all | ForEach-Object { "<li><a style=""$gold"" href=""reports/$($_.Name)"">$(Get-Label $_)</a></li>" }) -join "`n"
$sheet = if (Test-Path (Join-Path $Root 'build-sheet\index.html')) {
  "<a class=""card"" href=""build-sheet/""><span class=""k"">Build sheet</span><b>Fammerman, Deadeye</b><span>Skills, supports, gear and upgrade plan, with wiki data.</span></a>"
} else { '' }
$cx = if (Test-Path (Join-Path $Root 'currency\index.html')) {
  "<a class=""card"" href=""currency/""><span class=""k"">Currency exchange</span><b>Rates, what to hold, arbitrage</b><span>Timestamped trade-site and in-game rates, with how past leagues went.</span></a>"
} else { '' }
$page = @"
<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Path of Exile 2 - character coach</title>
<style>
 body{margin:0;background:#0f0c09;color:#d9cdb4;font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif}
 main{max-width:760px;margin:0 auto;padding:40px 20px 60px}
 h1{color:#e0b85a;font-weight:600;margin:0 0 4px;font-size:30px}
 p.sub{margin:0 0 28px;color:#a8977a}
 .cards{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));margin-bottom:34px}
 .card{display:block;padding:18px 20px;border:1px solid #5a4520;border-radius:10px;background:#16110c;color:#d9cdb4;text-decoration:none}
 .card:hover{border-color:#e0b85a}
 .card .k{display:block;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#a8977a}
 .card b{display:block;color:#e0b85a;font-size:19px;font-weight:600;margin:2px 0 6px}
 h2{color:#e0b85a;font-weight:600;font-size:19px;border-bottom:1px solid #3a2c16;padding-bottom:6px}
 ul{padding-left:20px} li{margin:4px 0}
</style></head>
<body><main>
<h1>Path of Exile 2</h1>
<p class="sub">Character reports read straight from the game, with advice and live trade prices.</p>
<div class="cards">
<a class="card" href="latest.html"><span class="k">Latest coach report</span><b>$(Get-Label $latest)</b><span>What to fix next: defenses, damage, gear, and what's on the market.</span></a>
$sheet
$cx
</div>
<h2>All coach reports</h2>
<ul>
$rows
</ul>
</main></body></html>
"@
[IO.File]::WriteAllText((Join-Path $Root 'index.html'), $page, $utf8)
Write-Host "Site updated: $Root\index.html"

if ($NoPush) { return }
Push-Location $Root
try {
  git add -A index.html latest.html .nojekyll reports
  if (Test-Path (Join-Path $Root 'currency')) { git add -A currency }
  git diff --cached --quiet
  if ($LASTEXITCODE -eq 0) { Write-Host "Nothing new to publish."; return }
  git commit -q -m "Report: $($latest.BaseName)"
  git push -q origin HEAD
  if ($LASTEXITCODE -ne 0) { throw "git push failed (see above)." }
  Write-Host "Pushed. GitHub Pages updates in a minute or two."
} finally { Pop-Location }
