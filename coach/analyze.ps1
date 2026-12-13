<#
  PoE2 Coach - analysis step. Uses coach\last-run\ (from capture.ps1):
    1. Claude plans 4-6 upgrade searches (trade-plan-prompt.md) -> last-run\searches.json
    2. trade.ps1 runs them on the official trade site       -> last-run\trade.md   (read-only, no messages to anyone)
    3. Claude writes the report (coach-prompt.md, with web search for the current patch and guides)
  The report is saved in ..\reports\ (the GitHub Pages site); the run is kept in coach\runs\<time>\ so the next report can
  say what changed.

    powershell -File analyze.ps1 [-NoTrade] [-NoOpen]
#>
param([switch]$NoTrade, [switch]$NoOpen, [switch]$KeepSearches,   # -KeepSearches: reuse last-run\searches.json instead of planning new ones
      [ValidateSet('claude', 'codex')][string]$Worker = 'claude',  # -Worker codex: the user's ChatGPT plan (Codex CLI) does the planning and the report
      [string]$Model = 'gpt-6.3-astra')
$ErrorActionPreference = 'Stop'
$Here    = Split-Path -Parent $MyInvocation.MyCommand.Path
$Run     = Join-Path $Here 'last-run'
$Runs    = Join-Path $Here 'runs'
$Reports = Join-Path (Split-Path -Parent $Here) 'reports'
New-Item -ItemType Directory -Force -Path $Runs, $Reports | Out-Null

if (-not (Test-Path (Join-Path $Run 'gear.txt'))) { throw "Nothing captured yet: run capture.ps1 first." }
$logText = Get-Content -Raw (Join-Path $Run 'log.txt')
$name = if ($logText -match 'Character: (\S+)') { $Matches[1] } else { 'character' }

function Invoke-Claude([string]$promptFile, [string[]]$tools) {
  if ($Worker -eq 'codex') {
    # Codex gets the same prompt plus everything Claude would have: the vault, Claude's memory notes and skills.
    $ctx = @"
You are working for Claude (the lead) on the user's Path of Exile 2 coach. Before you start, read what Claude knows:
- The run's files are in this folder: $Run (gear.txt, log.txt, player-notes.md, trade.md, previous\, and the screenshots;
  the character sheet, passive tree and skill tooltip screenshots are attached as images).
- The user's Obsidian vault: A:\Users\matth\Desktop\obsidian brain (read "1 - Projects\PoE2 Character Coach.md",
  "1 - Projects\Path of Exile 2 Build.md" and "1 - Projects\PoE2 Currency Exchange.md").
- Claude's memory notes: C:\Users\matth\.claude\projects\a--Users-matth-Desktop-gaming\memory\ (start with MEMORY.md).
- The current build sheet data: A:\Users\matth\Desktop\gaming\Path of Exile 2\build-sheet\character.json and ..\wiki-data\.
- Claude's skills (for page design rules): C:\Users\matth\.claude\skills\ (taste-skill\references\app-screens.md).
Never message, whisper or contact anyone. Then do this task:

"@
    $prompt = $ctx + (Get-Content -Raw (Join-Path $Here $promptFile))
    $outFile = Join-Path $Run ("codex-" + [IO.Path]::GetFileNameWithoutExtension($promptFile) + '.txt')
    $cx = @()
    if ($tools -contains 'WebSearch') { $cx += '--search' }
    $cx += @('exec', '--skip-git-repo-check', '--sandbox', 'read-only', '-m', $Model, '-C', $Run, '-o', $outFile)
    foreach ($img in 'character-sheet.png', 'passives.png', 'skill-LMB.png', 'skill-RMB.png') {
      $p = Join-Path $Run $img; if (Test-Path $p) { $cx += @('-i', $p) }
    }
    $cx += '-'
    $prompt | & codex @cx | Out-Null
    if (-not (Test-Path $outFile)) { throw "Codex returned nothing for $promptFile" }
    return [IO.File]::ReadAllText($outFile)
  }
  Push-Location $Run
  try { return (Get-Content -Raw (Join-Path $Here $promptFile) | & claude -p --allowedTools @tools --add-dir $Run | Out-String) }
  finally { Pop-Location }
}

# the player's own goals and preferences (e.g. keeping item rarity)
$notes = Join-Path $Here 'player-notes.md'
if (Test-Path $notes) { Copy-Item $notes (Join-Path $Run 'player-notes.md') -Force }

# give Claude the previous run of the same character to compare with
Remove-Item -Recurse -Force (Join-Path $Run 'previous') -ErrorAction SilentlyContinue
Remove-Item -Force (Join-Path $Run 'trade.md') -ErrorAction SilentlyContinue
if (-not $KeepSearches) { Remove-Item -Force (Join-Path $Run 'searches.json') -ErrorAction SilentlyContinue }
$prev = Get-ChildItem $Runs -Directory | Sort-Object Name -Descending |
        Where-Object { (Get-Content -Raw (Join-Path $_.FullName 'log.txt') -ErrorAction SilentlyContinue) -match "Character: $([regex]::Escape($name)) " } |
        Select-Object -First 1
if ($prev) {
  New-Item -ItemType Directory -Path (Join-Path $Run 'previous') | Out-Null
  Get-ChildItem $prev.FullName -File | Where-Object Extension -in '.txt', '.png', '.md' | Copy-Item -Destination (Join-Path $Run 'previous')
  Write-Host "Comparing with the run from $($prev.Name)"
}

# ---------- market check ----------
if (-not $NoTrade) {
  try {
    if (-not (Test-Path (Join-Path $Run 'searches.json'))) {
      Write-Host "Planning trade searches for $name..."
      $plan = Invoke-Claude 'trade-plan-prompt.md' @('Read', 'Glob')
      $a = $plan.IndexOf('['); $b = $plan.LastIndexOf(']')
      if ($a -lt 0 -or $b -lt $a) { throw "no JSON list in the reply" }
      $json = $plan.Substring($a, $b - $a + 1); [void]($json | ConvertFrom-Json)
      [IO.File]::WriteAllText((Join-Path $Run 'searches.json'), $json, (New-Object Text.UTF8Encoding $false))
    } else { Write-Host "Reusing the planned trade searches in searches.json" }
    & (Join-Path $Here 'trade.ps1') -Searches (Join-Path $Run 'searches.json')
  } catch {
    Write-Warning "Market check skipped: $($_.Exception.Message)"
  }
}

# ---------- report ----------
$stamp = Get-Date -Format 'yyyy-MM-dd_HHmm'
Write-Host "Asking Claude to look over $name (reads the gear, sheet, skills and market, then checks current guides online; takes a few minutes)..."
$html = Invoke-Claude 'coach-prompt.md' @('Read', 'Glob', 'WebSearch', 'WebFetch')

$start = $html.IndexOf('<!DOCTYPE'); if ($start -lt 0) { $start = $html.IndexOf('<html') }
$end = $html.LastIndexOf('</html>')
if ($start -lt 0 -or $end -lt 0) {
  $bad = Join-Path $Runs "$name-$stamp-raw.txt"; Set-Content $bad $html -Encoding UTF8
  throw "Claude didn't return a page. Its reply is in $bad"
}
$html = $html.Substring($start, $end + 7 - $start)

# icons: copy the cropped game pictures next to the report and point the page at them
$iconSrc = Join-Path $Run 'icons'
if (Test-Path $iconSrc) {
  $assetDir = Join-Path $Reports "assets\$name-$stamp"
  New-Item -ItemType Directory -Force -Path $assetDir | Out-Null
  Copy-Item (Join-Path $iconSrc '*') $assetDir
  $html = $html -replace '(src|href)="(\./)?icons/', "`$1=""assets/$name-$stamp/"
}
$report = Join-Path $Reports "$name-$stamp.html"
[IO.File]::WriteAllText($report, $html, (New-Object Text.UTF8Encoding $false))

$keep = Join-Path $Runs $stamp
New-Item -ItemType Directory -Force -Path $keep | Out-Null
Get-ChildItem $Run -File | Copy-Item -Destination $keep
Copy-Item $report (Join-Path $keep 'report.html')

Write-Host "Report: $report"
if (-not $NoOpen) { Start-Process $report }
