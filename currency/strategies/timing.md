## How this was measured

GGG publishes what traded on the in-game Currency Exchange every hour: how many of each currency changed hands and for how much. That gives a real traded price for every hour, not a listing. We downloaded every hour of the first 15 days of the last two leagues (Forbidden Rites, Runes of Aldur) and every hour of this league so far.

Early in a league almost everything priced in exalted goes up all day, because the exalted itself is losing value (the divine went from 24 ex to 116 ex in this league's first two days). So a simple "price at night minus price in the morning" mostly measures that, not the time of day. We take out the climb first (a 25-hour moving median), then look at what is left by hour of day.

Then the honest part: the best buy and sell hours were picked on one league and checked on the other. A rule only counts if it made money on the league it wasn't picked from, by more than the cost of trading (estimated from how much the price bounces from hour to hour).

## What it found

- **Buying in the morning and selling at night doesn't pay.** With the climb removed it lost money for 18 of 20 currencies. Evenings are the cheap hours, late mornings the dear ones.
- **The rules that held on both leagues, after costs:** Perfect Exalted and Perfect Chaos (buy 8–9 pm, sell 9 am–noon next day), Orb of Chance (buy 10 pm, sell 1–4 pm next day), Vaal Orb (buy 3–5 pm, sell 6 am), Armourer's Scrap (buy 9–10 pm, sell 11 am–noon). Two things do rise through the day: Uncut Skill Gems (level 20) and Omen of Amelioration.
- **Chaos, Divine, Annulment and Fracturing have no time-of-day edge you can rely on.** For these, what matters is the day-by-day trend, not the hour.
- **The day-by-day trend is the big money.** From day 3 to day 7 in both past leagues, Chaos rose 97% and 224% against divines and Annulment 108% and 180%, while Exalted lost 63% and 39% and most crafting orbs (Artificer's, Alchemy, Gemcutter's Prism, Armourer's Scrap, Whetstone) fell 20–76%.

## Limits

Two past leagues are two tests, not a law. The hourly price is an average of filled trades, so a single order can do worse, and every order costs gold. This league started faster than both past ones; it is tracking Forbidden Rites (36, 55, 103 ex per divine on days 1–3 against 47, 67, 94).

## Sources

- GGG Currency Exchange feed: `https://web.poecdn.com/api/currency-exchange/poe2/<hour>` ([API reference](https://www.pathofexile.com/developer/docs/reference#currencyexchange))
- poe.ninja daily history and overview: [poe.ninja/poe2/economy](https://poe.ninja/poe2/economy)
- pathofexile.com trade site (bulk exchange listings), and the in-game Currency Exchange read off the screen
- Research on past leagues: [POE2WAY timeline](https://www.poe2way.com/market/timeline?league=Forbidden+Rites), [divinetendies week-one recap](https://www.divinetendies.com/guides/poe2-economy-week-1-runes-of-aldur), [timesaver.gg](https://timesaver.gg/blog/poe2-trade-prices-wrong-standard-vs-league-forbidden-rites-0-5-5)
- Code: `currency/fetch-cx.mjs` (download), `currency/timing-stats.mjs` (statistics), `currency/timing-merge.mjs` (page data)
