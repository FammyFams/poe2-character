# PoE2 Coach

Reads a Path of Exile 2 character straight from the running game, then has Claude (with web search for the current patch and guides) write a "what to improve next" report. Reports are published to this repo's GitHub Pages site.

**Latest report:** https://fammyfams.github.io/poe2-character/

## Use

Stand in a town or hideout with the game open, then double-click `PoE2 Coach.bat`. Don't touch the mouse for about 40 seconds while it hovers your gear.

| Command | What it does |
|---|---|
| `PoE2 Coach.bat` | Capture → report → publish |
| `PoE2 Coach.bat -Force` | Skip the must-be-in-town check |
| `PoE2 Coach.bat analyze` | Re-write the report from the last capture (no game input) |

## Market check

`trade.ps1` runs searches on the official trade site (`pathofexile.com/api/trade2`, the same API the trade website uses; no login) and lists the cheapest online items with a link to each search. It only searches: it never whispers or contacts sellers. It stays under the site's rate limits. The searches are planned by Claude from your gear (`trade-plan-prompt.md`), or you can write a `searches.json` yourself (format at the top of `trade.ps1`).

## What it reads

- `logs\Client.txt`: name, ascendancy, level, area, level-ups, deaths and where they happened
- Every equipped item as **exact text**: hovers each slot and presses Ctrl+Alt+C (the game's own advanced item copy)
- Skill bar tooltips, the character sheet (C), and the skill gems panel (G) as screenshots

Keys are only sent while the game window is really in front. It never clicks or types text, and it puts your mouse position and clipboard back afterwards. Slot positions assume a 1920x1080 main monitor at the default UI scale.

## Files

| File | Role |
|---|---|
| `capture.ps1` | Reads the game into `last-run\` |
| `analyze.ps1` | Plans trade searches, runs `trade.ps1`, then runs `claude -p` with `coach-prompt.md` and saves `..\reports\<char>-<time>.html` |
| `trade.ps1` | Market check on the official trade site, written to `last-run\trade.md` |
| `publish.ps1` | Rebuilds the site's home page (`..\index.html`, `..\latest.html`) and pushes |
| `coach-prompt.md` | What the report covers. Edit it to change the advice. |

Needs Windows PowerShell 5.1, the [Claude Code](https://claude.com/claude-code) CLI (`claude`) and git.
