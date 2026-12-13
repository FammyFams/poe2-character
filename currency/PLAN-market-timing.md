# Plan: market timing (2026-12-13, league day 3)

Question from the user: how do prices move hour to hour and day to day, is it worth buying in the
morning and selling at night, and what can I do right now to get rich. Findings go on the site for friends.

Local time is Pacific (UTC-8). Readings so far: trade site 12:01Z and 13:11Z, in-game 12:27Z and 13:15Z.

## Workers
- Claude: plan, read the game, run the scans, check every number, final edits, publish, vault.
- Codex gpt-6.3-astra (heavy): review this plan and sharpen the worker prompts; web research on past
  leagues' hourly/daily price shape; the analysis of all readings into a verdict.
- Codex gpt-5.6-terra / gpt-5.6-luna (cheap): fetch scripts, the site page code, small checks.

## Steps
1. Now, while the user is at Ange: read the in-game Currency Exchange (market ratio vs Exalted, 21
   currencies). Clicks only I Want + the picker. Never Place Order.
2. Trade-site scan in the background (scan.ps1, 15 s per query, about 10 min).
3. Historical data: find public price-history sources for PoE2 (poe.ninja, poe2scout or others) that
   have hourly or daily points for this league and past leagues; fetch them politely and save in
   currency/data/history-*.json with the source URL.
4. Hourly logger: a scheduled task that runs the trade-site scan every hour while the user plays, so
   the site gets a real intraday line (in-game reads only when the user asks, as they need the mouse).
5. Analysis (Astra): per currency, the day-over-day trend, the time-of-day pattern (EU evening vs NA
   evening vs early morning), the in-game vs trade-site gap, the spread on the in-game order book, and
   a verdict: buy morning / sell night, hold, or flip now. Each claim says which data it rests on and
   how sure it is (we only have a few hours of our own data).
6. Site: a "Market timing" page on the Astro site (same data-terminal style, no pills/badges):
   "Do this now" list, buy-morning-sell-night verdict table, hourly line per currency, history from
   past leagues, sources. Link it from the home page and the currency page.
7. Check: npm run build, open the preview, check numbers against the data. Commit and push.
8. Vault: update "1 - Projects/PoE2 Currency Exchange.md" (results, how to use, log). Memory pointer.

## Rules
- Search-only trading: never whisper, never place orders.
- Trade API: 15 s between queries; stop on any 429.
- Trade-site price = typical of the 5 cheapest, never the cheapest.
- Say plainly where the data is too thin to call a pattern.
