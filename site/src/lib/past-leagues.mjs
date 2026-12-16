// Daily prices for past leagues from currency/data/cx-daily.json (GGG's hourly exchange feed, four hours sampled per
// league day, volumes summed). Ids are GGG metadata ids, lower case.
export const EX = 'currencyaddmodtorare', DIV = 'currencymodvalues', CHAOS = 'currencyrerollrare';
export const PAST = ['Dawn of the Hunt', 'Rise of the Abyssal', 'Fate of the Vaal', 'Runes of Aldur', 'Forbidden Rites'];
// The three exchange rates on the page, as [item, quote]: quote per one item.
export const RATES = [[DIV, CHAOS], [DIV, EX], [CHAOS, EX]];

// [{day, rate}] of `quote` per one `item`, skipping days with less than minQuote of the quote currency traded.
export function pairSeries(cxDaily, league, item, quote, minQuote = 0) {
  const days = cxDaily?.leagues?.[league]?.days || {};
  const out = [];
  for (const [day, row] of Object.entries(days)) {
    const p = row?.p || {};
    let vItem, vQuote;
    if (p[`${item}|${quote}`]) [vItem, vQuote] = p[`${item}|${quote}`];
    else if (p[`${quote}|${item}`]) [vQuote, vItem] = p[`${quote}|${item}`];
    else continue;
    if (vItem > 0 && vQuote > 0 && vQuote >= minQuote) out.push({ day: +day, rate: vQuote / vItem });
  }
  return out.sort((a, b) => a.day - b.day);
}

// Every item priced in Exalted that has at least minDays of data in at least minLeagues past leagues.
export function broadItems(cxDaily, minDays = 40, minLeagues = 4) {
  const count = {};
  for (const league of PAST) {
    const seen = {};
    for (const row of Object.values(cxDaily?.leagues?.[league]?.days || {}))
      for (const key of Object.keys(row?.p || {})) {
        const [other, base] = key.split('|');
        if (base === EX && other !== DIV && other !== CHAOS) seen[other] = (seen[other] || 0) + 1;
      }
    for (const [id, n] of Object.entries(seen)) if (n >= minDays) count[id] = (count[id] || 0) + 1;
  }
  return Object.keys(count).filter(id => count[id] >= minLeagues).sort();
}
