# PoE2 - Quant Trading Strategies

*13 December 2026 · Conquerors of Wraeclast · League day 2*

## Start here

1. Keep **20–30 Exalted** available for gear, maps and crafting.
2. Convert surplus Exalted into Divines as soon as you can afford one without touching that reserve.
3. Test small Chaos and Annulment limit orders while playing.
4. Watch Greater Exalted and Perfect Chaos for emerging crafting demand.
5. Record every trade. Compare your results against simply holding Divines.

The biggest opportunity for a casual player is getting paid for patience. Other players want currency immediately. You can afford to wait while running maps.

## 1. How real quantitative traders think

A quantitative trader looks for a repeatable advantage, estimates its profitability after costs, and limits losses when the underlying assumptions break.

| Strategy | How it works | Application to PoE2 |
|---|---|---|
| **Market making** | Buy at the bid and sell at the ask, earning the difference. | Excellent fit. Place limit orders on the Currency Exchange while playing. |
| **Inventory management** | Reduce purchases when already holding too much of something. | Stop buying Chaos until existing stock sells. Otherwise a price collapse can erase several profitable trades. |
| **Mean reversion** | Buy temporary deviations below a normal price and sell when prices recover. | Useful for panic selling and temporary supply spikes. Dangerous when a patch permanently changes demand. |
| **Momentum** | Buy assets already rising because trends can persist. | Good for currencies becoming useful as players reach maps and endgame crafting. |
| **Statistical arbitrage** | Trade two historically related assets when their relative prices diverge. | Compare Chaos or Annulment against Divine. Accumulate whichever becomes unusually cheap. Limited by the inability to short currencies. |
| **Cross-venue arbitrage** | Buy cheaply in one market and sell simultaneously in another. | Possible between the trade site and Currency Exchange, but execution is unreliable and rarely simultaneous. |
| **Carry and holding** | Earn returns from holding an asset over time. | Divines pay no interest, so this is technically currency appreciation. The opportunity comes from Exalted losing purchasing power. |
| **Volatility provision** | Offer liquidity when others urgently want to exit, demanding a wider spread for the risk. | Place discounted buy orders during heavy farming periods or sudden sell-offs. |
| **Position sizing** | Limit the damage any individual trade can cause. | Start with 5–10 ex per experiment. Avoid committing the entire bankroll to an apparent bargain. |

Real market makers adjust their prices according to volatility and inventory. The more dangerous an asset becomes, the larger the discount they require before buying.

### The costs that matter

- **Spread:** The difference between what you can buy and sell for immediately.
- **Gold:** Both legs consume gold. Cancelling orders can lose the placement fee.
- **Slippage:** Buying several units may exhaust the cheapest offers.
- **Latency:** An order sitting overnight can fill precisely because the market has moved against you.
- **Opportunity cost:** Ten minutes spent trading could have been spent farming.

The Currency Exchange suits passive limit orders. The trade site is useful for discovering discrepancies, but listed stock is weaker evidence than completed trades.

## 2. What happened in previous leagues?

Prices below are Exalted per Divine unless otherwise stated.

| League | Observed prices | Evidence |
|---|---|---|
| 0.1 Early Access | Approximately 7 → 26 → 40 within several days, December 2024 | Contemporary player reports |
| 0.2 Dawn of the Hunt | Approximately 50–60 by April 13, 2025, nine days after launch | Player report |
| 0.3 Rise of the Abyssal | Approximately 115 on day three, August 2025 | Player report |
| 0.4 Fate of the Vaal | Approximately 150–300 in May 2026 | Retrospective player report |
| 0.5 Runes of Aldur | 354 on August 27 → 575 on September 5 → 539 on November 16 | Published snapshots |
| 0.5.5 Forbidden Rites | 64.9 on September 5 → 542.6 on November 16 | Published snapshots |
| **1.0 Conquerors** | **93–102 on December 13** | **Your in-game readings** |

The early leagues have weaker historical evidence. These are individual observations, not reconstructed daily price histories.

### The first 40 hours of Forbidden Rites

Exiles Base recorded hourly Currency Exchange data during the September launch.

| UTC | Divine price |
|---|---:|
| Sep 4, 23:00 | 29.5 |
| Sep 5, 08:00 | 50.5 |
| Sep 5, 16:00 | 75 |
| Sep 6, 02:00 | 79 |
| Sep 6, 05:00 | 38 |
| Sep 6, 08:00 | 84 |
| Sep 6, 13:00 | 95 |

The reported hourly price fell by more than half and recovered within hours, despite substantial trading volume. This supports testing discounted limit orders. Hourly aggregates cannot establish whether you could actually have bought at those lows.

### Which currencies preserved wealth best?

From your `history.json`, Forbidden Rites, September 5–November 16, 2026.

| Currency | Day 1 | Day 73 | Growth | Relative to Divine |
|---|---:|---:|---:|---:|
| Exalted | 1 | 1 | 1× | −88% |
| Divine | 64.9 | 542.6 | 8.4× | — |
| Chaos | 3.2 | 53.2 | 16.6× | +99% |
| Annulment | 9.5 | 211.6 | 22.3× | +166% |
| Fracturing | 212 | 4,590 | 21.7× | +159% |
| Perfect Exalted | 70 | 1,763 | 25.2× | +201% |
| Perfect Chaos | 72 | 6,207 | 86.2× | +931% |
| Perfect Jeweller's | 103 | 276.7 | 2.7× | −68% |

**The interesting finding is that crafting currencies substantially outperformed Divines.** Perfect Jeweller's demonstrates why buying every rare currency is dangerous.

These are two snapshots from one league, partly sourced from commercial currency sellers. Treat them as hypotheses worth testing.

## 3. What changes with free-to-play?

**Observed:** PoE2 launched free on December 11. A December 13 report recorded 629,372 concurrent Steam players at peak. Your Divine quote of 102 is already close to Forbidden Rites' 95 around the same league age.

**Expected effects, still unproven:**

| Change | Likely trading opportunity |
|---|---|
| More casual players | More people accepting immediate exchange prices instead of waiting for better orders. |
| More farmers | Larger supplies of common currency, potentially accelerating Exalted inflation. |
| More inexperienced sellers | Mispriced crafting materials and panic selling. |
| More liquidity | Faster fills, although competition may compress spreads. |
| More players reaching maps | A delayed wave of demand for crafting and endgame currencies. |
| Free account creation | Potentially more bots, RMT and misleading listings. No verified estimate of their current impact. |

Population alone cannot predict inflation. Casual players may consume large amounts of Exalted upgrading gear, temporarily supporting its value.

### Your market today

Latest scanner readings, December 13, approximately 05:15 Pacific.

| Currency | Trade-site typical ask | In-game buy quote | Change in-game over ~46 min |
|---|---:|---:|---:|
| Divine | 80 | 102 | +9.7% |
| Chaos | 6 | 4.7 | −3.3% |
| Annulment | 12 | 11 | 0% |
| Greater Exalted | 7 | 13 | +18.2% |
| Perfect Chaos | — | 49 | +14.0% |
| Fracturing | — | 140 | −26.3% |

The public Exiles Base dashboard also returned a conflicting 53.5 Divine reading. Its hourly aggregate is unsuitable for executing against your live quote.

**The apparent 22 ex Divine arbitrage remains unconfirmed.** Both 80 and 102 are purchase prices. Reverse the in-game exchange to discover what someone will actually pay you. The latest trade-site Divine bid was only 40.

## 4. Five strategies to test

The following thresholds are starting experiments. None has been backtested on your account.

### A. Buy Divines and forget about them

**Baseline · Lowest effort**

- Keep 25 ex liquid.
- At today's 102 rate, buy one Divine once you reach 127 ex.
- Hold until you need an upgrade or the league approaches its end.

A move from 102 to 150 earns 48 ex in purchasing power against Exalted. A fall to 75 costs 27 ex.

**Measure:** Total wealth in Divines. Every active strategy must justify its extra effort against this benchmark.

### B. Make a market in Chaos

**Best first active experiment · 8 ex**

- Check both directions of the exchange.
- With the current 4.7 buy quote, offer 8 ex for two Chaos.
- After filling, offer two Chaos for 10 ex.
- Repeat only if competing orders and gold costs remain reasonable.

Potential gross profit is **2 ex per cycle**, or 25%.

Stop buying if the immediate resale price falls below 3.5 ex. Review after 30 minutes.

**Risk:** Orders only fill during a falling market, leaving unwanted inventory.

**Measure:** Completed cycles, gold spent, profit per hour and time to fill.

### C. Accumulate undervalued crafting currency

**Relative-value strategy · 10–25 ex**

Today's exchange ratios:

- One Divine buys approximately 21.7 Chaos.
- One Divine buys approximately 9.3 Annulments.

Forbidden Rites eventually reached 10.2 Chaos and 2.56 Annulments per Divine.

Buy small quantities when Chaos exceeds 20 per Divine or Annulment exceeds nine per Divine. Sell half when those ratios reach 15 or six respectively.

**Risk:** Different crafting mechanics or drop rates prevent historical demand returning.

**Measure:** Performance against holding the equivalent amount of Divines.

### D. Buy temporary crashes

**Mean reversion · 5–15 ex**

Once sufficient readings exist:

- Calculate the previous six-hour median.
- Place bids 15–20% below it on liquid currencies.
- Sell when prices recover to within 5% of that median.
- Stop accumulating after one purchase.

For an Annulment normally worth 11 ex, try buying at 9 and selling at 11.

**Risk:** A permanent price decline resembles a temporary crash. Avoid this strategy immediately after balance changes.

**Measure:** Percentage recovering within two hours and worst loss per trade.

### E. Exploit cross-market discrepancies selectively

**Opportunistic · 7–20 ex**

Greater Exalted currently has one trade-site unit at 7 ex and an in-game purchase quote of 13.

If you can complete a normal purchase at 7 and confirm an immediate in-game buyer at 10 or more, the gross profit is at least 3 ex.

Require a 20% margin after estimated costs. Skip stale listings and opportunities requiring repeated contact.

**Risk:** The same single 7 ex listing persisted across both scans. It may be unavailable.

**Measure:** Actual completed profit per attempt, including unsuccessful attempts and time spent.

## 5. What the scanner should collect next

| Data | Purpose |
|---|---|
| Both exchange directions, simultaneously | Calculate executable spreads. |
| Five to ten price levels and stock | Estimate slippage and liquidity. |
| Gold cost for each order size | Calculate gold efficiency. |
| Timestamped trade-site bids and asks | Identify persistent suspicious listings. |
| Actual orders, fills, partial fills and cancellations | Estimate realistic execution probability. |
| 5-minute, hourly and daily prices | Test momentum and mean reversion. |
| Chaos/Divine and Annulment/Divine ratios | Separate crafting demand from Exalted inflation. |
| League age, patches and time of day | Compare equivalent market conditions. |

Collect priority currencies every 5–15 minutes where permitted. Respect API limits and keep the scanner read-only.

The site's most useful future feature would be a **strategy scoreboard** showing realized profit, return against Divine, fill rate, maximum loss, gold consumed and minutes spent trading.

After 20 completed cycles, retire strategies that underperform holding Divines or farming maps.

## Sources

- [Avellaneda–Stoikov market making and inventory risk](https://kaisquant.com/posts/avellaneda-stoikov-market-making/) — November 9, 2026, explaining the 2008 model.
- [Gatev et al., Pairs Trading](https://www.nber.org/papers/w7032) — March 1999.
- [Moskowitz et al., Time Series Momentum](https://www.aqr.com/Insights/Research/Journal-Article/Time-Series-Momentum) — May 2012.
- [Mobalytics Currency Exchange mechanics](https://mobalytics.gg/poe-2/guides/currency-exchange) — accessed December 13, 2026.
- Community price reports — [December 17, 2024](https://www.reddit.com/r/PathOfExile2/comments/1hg7pic/), [April 13, 2025](https://www.reddit.com/r/PathOfExile2/comments/1jykvcn/), [August 2025](https://www.reddit.com/r/PathOfExile2/comments/1n5rv3h/), [May 5, 2026](https://www.reddit.com/r/PathOfExile2/comments/1t4evwi/).
- [Exiles Base, first 40 hours of Forbidden Rites](https://exilesbase.com/blog/poe2-forbidden-rites-first-two-days) — September 6, 2026.
- [Timesaver, Forbidden Rites and Runes of Aldur](https://timesaver.gg/blog/poe2-divine-exalted-exchange-rate-forbidden-rites-0-5-5) — September 5, 2026.
- [Timesaver, Runes of Aldur snapshot](https://timesaver.gg/blog/poe2-1-0-league-start-currency-guide) — August 27, 2026 rates.
- [LFCarry, historical exchange rates](https://lfcarry.com/guides/poe2-divine-orbs) — November 16, 2026 rates.
- [Steam launch announcements](https://steamcommunity.com/games/2694490/announcements) — December 11, 2026.
- [PlayersForLife, launch population](https://playersforlife.com/2026/12/13/path-of-exile-2-1-0-out-now-free-steam-players-peak/) — December 13, 2026.
- [Exiles Base, live economy](https://exilesbase.com/poe2/economy) — accessed December 13, 2026.
- Local `currency/data/readings.json`, `history.json` and the three Obsidian project/resource notes — December 13, 2026.
