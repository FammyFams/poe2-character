<#
  PoE2 Coach - capture step. Reads your character out of the running game into coach\last-run\.

  What it does (only while the "Path of Exile 2" window is really in front; it stops otherwise):
    1. Reads logs\Client.txt for name, class, level, area, deaths and level-up times.
    2. Refuses to run outside a town or hideout (use -Force to skip that check).
    3. Opens the inventory if needed (I), hovers each equipped slot and presses Ctrl+Alt+C
       (the game's own "copy item text, advanced"), so gear is exact text, not a picture.
    4. Hovers each skill on the skill bar and screenshots its tooltip.
    5. Opens the character sheet (C), screenshots it, closes it again.
  6. Opens the skill gems panel (G), screenshots it (shows the support gems), closes it again.
  7. Opens the passive tree (P), screenshots it at normal zoom and zoomed out (mouse wheel), zooms back, closes it.
  It never clicks and never types text. Your mouse position and clipboard are put back afterwards.
  Slot positions are for a 1920x1080 main monitor at the game's default UI scale.

    powershell -STA -File capture.ps1 [-Force]
#>
param([switch]$Force)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class W {
  [DllImport("user32.dll")] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, int data, UIntPtr extra);
  public static void Wheel(int notches) { mouse_event(0x0800, 0, 0, notches * 120, UIntPtr.Zero); }
  public struct POINT { public int X, Y; }
  public static void Down(byte sc) { keybd_event(0, sc, 0x8, UIntPtr.Zero); }
  public static void Up(byte sc)   { keybd_event(0, sc, 0xA, UIntPtr.Zero); }
}
"@
[void][W]::SetProcessDPIAware()

$Here    = Split-Path -Parent $MyInvocation.MyCommand.Path
$GameDir = 'A:\SteamLibrary\steamapps\common\Path of Exile 2'
$LogPath = Join-Path $GameDir 'logs\Client.txt'
$Out     = Join-Path $Here 'last-run'

# scan codes
$SC = @{ Ctrl = 0x1D; Alt = 0x38; C = 0x2E; I = 0x17; G = 0x22; P = 0x19 }

# screen positions on the main monitor (1920x1080), inventory panel open on the right
$Gear = [ordered]@{
  'Weapon' = @(1380,225); 'Off-hand / Quiver' = @(1793,225); 'Helmet' = @(1587,160); 'Body Armour' = @(1587,305)
  'Amulet' = @(1690,240); 'Ring (left)' = @(1483,305); 'Ring (right)' = @(1690,305)
  'Gloves' = @(1457,395); 'Boots' = @(1715,395); 'Belt' = @(1587,425)
  'Life Flask' = @(1447,515); 'Mana Flask' = @(1708,515)
  'Charm 1' = @(1525,513); 'Charm 2' = @(1578,513); 'Charm 3' = @(1630,513)
}
# picture box of each slot (centre x, centre y, width, height) for the icons in the report
$GearBox = [ordered]@{
  'weapon' = @(1382,228,106,216); 'quiver' = @(1792,228,106,216); 'helmet' = @(1586,160,106,106); 'body' = @(1586,305,106,160)
  'amulet' = @(1688,240,60,60); 'ring-left' = @(1483,305,60,60); 'ring-right' = @(1688,305,60,60)
  'gloves' = @(1456,396,108,108); 'boots' = @(1716,396,108,108); 'belt' = @(1586,425,106,56)
  'life-flask' = @(1458,515,58,108); 'mana-flask' = @(1718,515,58,108)
  'charm-1' = @(1535,513,54,54); 'charm-2' = @(1589,513,54,54); 'charm-3' = @(1642,513,54,54)
}
$Skills = [ordered]@{
  'LMB' = @(1557,975); 'RMB' = @(1658,975); 'Q' = @(1453,1042); 'E' = @(1505,1042)
  'R' = @(1557,1042); 'T' = @(1610,1042); 'F' = @(1662,1042)
}

function Read-Log {
  $lines = Get-Content -LiteralPath $LogPath -Tail 60000 -Encoding UTF8
  $info = [ordered]@{ Name = $null; Class = $null; Level = $null; Area = $null; AreaLevel = $null
                      LevelUps = @(); Deaths = @() }
  $area = $null
  foreach ($l in $lines) {
    if ($l -match 'Generating level (\d+) area "([^"]+)"') { $area = $Matches[2]; $info.Area = $area; $info.AreaLevel = [int]$Matches[1] }
    elseif ($l -match '^(\S+ \S+).*\] : (\S+) \(([^)]+)\) is now level (\d+)') {
      $info.Name = $Matches[2]; $info.Class = $Matches[3]; $info.Level = [int]$Matches[4]
      $info.LevelUps += "$($Matches[1])  level $($Matches[4])  ($($Matches[2]), in $area)"
    }
  }
  if ($info.Name) {
    $n = [regex]::Escape($info.Name)
    foreach ($l in $lines) {
      if ($l -match 'Generating level \d+ area "([^"]+)"') { $area = $Matches[1] }
      elseif ($l -match "^(\S+ \S+).*\] : $n has been slain") { $info.Deaths += "$($Matches[1])  died in $area" }
    }
  }
  $info.LevelUps = @($info.LevelUps | Where-Object { $_ -match "\($([regex]::Escape($info.Name))," } | Select-Object -Last 15)
  $info.Deaths   = @($info.Deaths | Select-Object -Last 25)
  $info
}

function Assert-Front {
  if ([W]::GetForegroundWindow() -ne $script:Game) { throw "stopped: the game is no longer the window in front, so no more keys were sent." }
}
function Send-Combo([byte[]]$codes) {
  Assert-Front
  foreach ($c in $codes) { [W]::Down($c); Start-Sleep -Milliseconds 30 }
  [array]::Reverse($codes)
  foreach ($c in $codes) { [W]::Up($c); Start-Sleep -Milliseconds 30 }
}
function Move-To($xy) {
  [void][W]::SetCursorPos($xy[0] + 4, $xy[1] + 4); Start-Sleep -Milliseconds 120
  [void][W]::SetCursorPos($xy[0], $xy[1])
}
function Copy-Hovered {
  # Ctrl+Alt+C = advanced item text (mod tiers); fall back to plain Ctrl+C
  foreach ($combo in @(@($SC.Ctrl, $SC.Alt, $SC.C), @($SC.Ctrl, $SC.C))) {
    [System.Windows.Forms.Clipboard]::Clear()
    Send-Combo $combo
    for ($i = 0; $i -lt 8; $i++) {
      Start-Sleep -Milliseconds 100
      if ([System.Windows.Forms.Clipboard]::ContainsText()) { return [System.Windows.Forms.Clipboard]::GetText() }
    }
  }
  return $null
}
function Get-ScreenBitmap {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.X, $b.Y, 0, 0, $bmp.Size); $g.Dispose()
  $bmp
}
function Save-Crop($bmp, [int]$x, [int]$y, [int]$w, [int]$h, $path, [switch]$Jpeg) {
  $r = New-Object System.Drawing.Rectangle $x, $y, $w, $h
  $c = $bmp.Clone($r, $bmp.PixelFormat)
  if ($Jpeg) {
    $enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
    $ps = New-Object System.Drawing.Imaging.EncoderParameters 1
    $ps.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 85L
    $c.Save($path, $enc, $ps)
  } else { $c.Save($path, [System.Drawing.Imaging.ImageFormat]::Png) }
  $c.Dispose()
}
function Save-Screen($path, [System.Drawing.Rectangle]$crop) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  if (-not $crop) { $crop = $b }
  $bmp = New-Object System.Drawing.Bitmap $crop.Width, $crop.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($crop.X, $crop.Y, 0, 0, $bmp.Size)
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

# ---------- 1. log ----------
$log = Read-Log
if (-not $log.Name) { throw "No character found in $LogPath. Play a little (level up once) and try again." }
Write-Host "Character: $($log.Name)  $($log.Class)  level $($log.Level)  in $($log.Area)"

# ---------- 2. safety ----------
if (-not $Force -and $log.Area -notmatch '(?i)town|hideout') {
  throw "You're in '$($log.Area)', not a town or hideout. Go to town (or run with -Force) so nothing hits you while the tool uses your mouse."
}
$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
if ($screen.Width -ne 1920 -or $screen.Height -ne 1080) { Write-Warning "Main monitor is $($screen.Width)x$($screen.Height); slot positions were made for 1920x1080 and may miss." }

$script:Game = [W]::FindWindow([NullString]::Value, 'Path of Exile 2')
if ($script:Game -eq [IntPtr]::Zero) { throw "The game window 'Path of Exile 2' isn't open." }

Remove-Item -Recurse -Force -LiteralPath $Out -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $Out | Out-Null

$oldClip = if ([System.Windows.Forms.Clipboard]::ContainsText()) { [System.Windows.Forms.Clipboard]::GetText() } else { $null }
$oldPos = New-Object W+POINT; [void][W]::GetCursorPos([ref]$oldPos)
$openedInventory = $false

try {
  if ([W]::GetForegroundWindow() -ne $script:Game) {
    [W]::keybd_event(0x12, 0, 0, [UIntPtr]::Zero); [W]::keybd_event(0x12, 0, 2, [UIntPtr]::Zero)   # Alt tap lets Windows hand over focus
    if ([W]::IsIconic($script:Game)) { [void][W]::ShowWindow($script:Game, 9) }
    [void][W]::SetForegroundWindow($script:Game)
    Start-Sleep -Milliseconds 700
  }
  Assert-Front

  # ---------- 3. gear ----------
  Move-To $Gear['Weapon']; Start-Sleep -Milliseconds 600
  $first = Copy-Hovered
  if (-not $first) {                      # inventory probably closed: open it and try again
    Send-Combo @($SC.I); $openedInventory = $true; Start-Sleep -Milliseconds 900
    Move-To $Gear['Weapon']; Start-Sleep -Milliseconds 600
    $first = Copy-Hovered
    if (-not $first) { throw "Couldn't read the weapon slot. Is the inventory panel where it normally is (right side, default UI scale)?" }
  }
  # icons: one clean screenshot of the open inventory (mouse moved off so no tooltip), cut into slot pictures
  $Icons = Join-Path $Out 'icons'; New-Item -ItemType Directory -Force -Path $Icons | Out-Null
  Move-To @(960, 400); Start-Sleep -Milliseconds 500
  $shot = Get-ScreenBitmap
  foreach ($k in $GearBox.Keys) { $v = $GearBox[$k]; Save-Crop $shot ($v[0] - $v[2] / 2) ($v[1] - $v[3] / 2) $v[2] $v[3] (Join-Path $Icons "gear-$k.png") }
  foreach ($k in $Skills.Keys) { $v = $Skills[$k]; Save-Crop $shot ($v[0] - 25) ($v[1] - 25) 50 50 (Join-Path $Icons "skill-$k.png") }
  $shot.Dispose()
  $gearText = New-Object System.Text.StringBuilder
  foreach ($slot in $Gear.Keys) {
    if ($slot -eq 'Weapon') { $t = $first } else { Move-To $Gear[$slot]; Start-Sleep -Milliseconds 600; $t = Copy-Hovered }
    if (-not $t) { $t = '(empty, or nothing could be copied)' }
    [void]$gearText.AppendLine("===== $slot =====").AppendLine($t.Trim()).AppendLine()
    Write-Host ("  {0,-18} {1}" -f $slot, (($t -split "`n") | Where-Object { $_ -match '\S' -and $_ -notmatch '^(Item Class|Rarity)' } | Select-Object -First 1))
  }
  Set-Content -LiteralPath (Join-Path $Out 'gear.txt') -Value $gearText.ToString() -Encoding UTF8

  # ---------- 4. skills ----------
  $tipArea = New-Object System.Drawing.Rectangle 1000, 200, 920, 880
  foreach ($k in $Skills.Keys) {
    Move-To $Skills[$k]; Start-Sleep -Milliseconds 1400
    Assert-Front
    Save-Screen (Join-Path $Out "skill-$k.png") $tipArea
  }
  Move-To @(960, 400)
  if ($openedInventory) { Send-Combo @($SC.I); $openedInventory = $false; Start-Sleep -Milliseconds 500 }

  # ---------- 5. character sheet ----------
  Send-Combo @($SC.C); Start-Sleep -Milliseconds 1300
  Save-Screen (Join-Path $Out 'character-sheet.png')
  Send-Combo @($SC.C); Start-Sleep -Milliseconds 500

  # ---------- 6. skill gems panel (supports) ----------
  Send-Combo @($SC.G); Start-Sleep -Milliseconds 1300
  Save-Screen (Join-Path $Out 'skill-gems.png')
  Move-To @(330, 600); Start-Sleep -Milliseconds 300            # scroll the gem list (mouse wheel only, no clicks)
  for ($p = 2; $p -le 3; $p++) {
    for ($n = 0; $n -lt 8; $n++) { Assert-Front; [W]::Wheel(-1); Start-Sleep -Milliseconds 60 }
    Start-Sleep -Milliseconds 500
    Save-Screen (Join-Path $Out "skill-gems-$p.png")
  }
  for ($n = 0; $n -lt 16; $n++) { Assert-Front; [W]::Wheel(1); Start-Sleep -Milliseconds 30 }   # put the list back at the top
  Send-Combo @($SC.G); Start-Sleep -Milliseconds 500

  # ---------- 7. passive tree (skill points) ----------
  Move-To @(960, 540)
  Send-Combo @($SC.P); Start-Sleep -Milliseconds 1500
  Save-Screen (Join-Path $Out 'passives.png')                                     # normal zoom, around your allocated nodes
  for ($n = 0; $n -lt 6; $n++) { Assert-Front; [W]::Wheel(-1); Start-Sleep -Milliseconds 90 }   # zoom out (mouse wheel only)
  Start-Sleep -Milliseconds 700
  Save-Screen (Join-Path $Out 'passives-zoomed.png')
  for ($n = 0; $n -lt 6; $n++) { Assert-Front; [W]::Wheel(1); Start-Sleep -Milliseconds 90 }    # zoom back in
  Start-Sleep -Milliseconds 300
  Send-Combo @($SC.P)
}
finally {
  if ($openedInventory -and [W]::GetForegroundWindow() -eq $script:Game) { Send-Combo @($SC.I) }
  [void][W]::SetCursorPos($oldPos.X, $oldPos.Y)
  if ($oldClip) { [System.Windows.Forms.Clipboard]::SetText($oldClip) } else { [System.Windows.Forms.Clipboard]::Clear() }
}

# gem panel pictures for the report (the panel only, as small JPEGs)
$i = 1
foreach ($f in 'skill-gems.png', 'skill-gems-2.png', 'skill-gems-3.png') {
  $p = Join-Path $Out $f
  if (Test-Path $p) { $bmp = [System.Drawing.Bitmap]::FromFile($p); Save-Crop $bmp 0 90 660 760 (Join-Path $Out "icons\gems-$i.jpg") -Jpeg; $bmp.Dispose() }
  $i++
}
foreach ($f in 'passives', 'passives-zoomed') {          # the passive tree, full screen, as JPEG for the website
  $p = Join-Path $Out "$f.png"
  if (Test-Path $p) { $bmp = [System.Drawing.Bitmap]::FromFile($p); Save-Crop $bmp 0 0 $bmp.Width $bmp.Height (Join-Path $Out "icons\$f.jpg") -Jpeg; $bmp.Dispose() }
}

# ---------- log summary ----------
$s = New-Object System.Text.StringBuilder
[void]$s.AppendLine("Captured: $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
[void]$s.AppendLine("Character: $($log.Name)   Class/ascendancy: $($log.Class)   Level: $($log.Level)")
[void]$s.AppendLine("Current area: $($log.Area) (area level $($log.AreaLevel))").AppendLine()
[void]$s.AppendLine("Recent level-ups (time, level, area code):"); $log.LevelUps | % { [void]$s.AppendLine("  $_") }
[void]$s.AppendLine().AppendLine("Recent deaths ($($log.Deaths.Count) shown):"); $log.Deaths | % { [void]$s.AppendLine("  $_") }
Set-Content -LiteralPath (Join-Path $Out 'log.txt') -Value $s.ToString() -Encoding UTF8

Write-Host "Saved to $Out"
