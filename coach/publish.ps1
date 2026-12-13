<#
  PoE2 Coach - publish step. Commits new reports and pushes; GitHub Actions then builds the Astro site in ..\site
  (home page, currency page, latest.html, reports\, build-sheet\) and publishes it to Pages.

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

# The site (home page, currency page, latest.html) is built by Astro in ..\site on GitHub from these reports.
Write-Host "Newest report: $($latest.Name)"

if ($NoPush) { return }
Push-Location $Root
try {
  git add -A reports
  if (Test-Path (Join-Path $Root 'currency')) { git add -A currency }
  git diff --cached --quiet
  if ($LASTEXITCODE -eq 0) { Write-Host "Nothing new to publish."; return }
  git commit -q -m "Report: $($latest.BaseName)"
  git push -q origin HEAD
  if ($LASTEXITCODE -ne 0) { throw "git push failed (see above)." }
  Write-Host "Pushed. GitHub Pages updates in a minute or two."
} finally { Pop-Location }
