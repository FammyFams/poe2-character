// How PoE2 currency moved in past leagues. Hand-collected from price-tracker write-ups (their numbers come from
// poe2scout / poe.ninja); checked 2026-12-13. Only the points listed were measured: lines between them are joins.
// Prices in Exalted Orbs per 1. "day" = days since that league started.
window.CXH = {
  checked: '2026-12-13',
  leagues: [
    { id: 'cow', name: 'Conquerors of Wraeclast (now)', start: '2026-12-11T20:00:00Z', approxStart: true },
    { id: 'fr', name: 'Forbidden Rites (0.5.5)', start: '2026-09-04T20:00:00Z',
      divine: [ { day: 1, ex: 64.9, src: 0 }, { day: 73, ex: 542.6, src: 1 } ] },
    { id: 'ra', name: 'Runes of Aldur (0.5)', start: '2026-05-29T20:00:00Z',
      divine: [ { day: 90, ex: 354, src: 2 }, { day: 99, ex: 575, src: 0 }, { day: 171, ex: 539.3, src: 1 } ] }
  ],
  // Forbidden Rites, day 1 (Sep 5) vs day 73 (Nov 16)
  moves: {
    league: 'Forbidden Rites', from: 'Sep 5 (day 1)', to: 'Nov 16 (day 73)',
    rows: [
      { id: 'exalted', a: 1, b: 1 },
      { id: 'divine', a: 64.9, b: 542.6 },
      { id: 'chaos', a: 3.2, b: 53.2, note: '20 chaos per divine → 10.2' },
      { id: 'annul', a: 9.5, b: 211.6, note: '0.39 div' },
      { id: 'fracturing-orb', a: 212, b: 4590, note: '8.46 div' },
      { id: 'perfect-exalted-orb', a: 70, b: 1763, note: '3.25 div' },
      { id: 'perfect-chaos-orb', a: 72, b: 6207, note: '11.44 div' },
      { id: 'perfect-jewellers-orb', a: 103, b: 276.7, note: '0.51 div' }
    ]
  },
  rules: [
    ['Exalted Orbs lose value every week.', 'They are the most common map drop, so supply grows fastest. Last league a divine went from 65 ex on day 1 to 543 ex by day 73, so exalted kept about 1/8 of their value against divines.'],
    ['The real divine price takes a week or two to settle.', 'Early on, divines are rare and the price jumps around. Expect big swings this first week.'],
    ['Turn spare exalted into divines early.', 'Every source says the same: buy divines while they are cheap, then save in divines.'],
    ['Chaos and Annulment Orbs did even better than divines last league.', 'Chaos went from 3.2 ex to about 53 ex (about 2× better than holding divines), Annulment from 9.5 to about 212 ex. Only one data source for this, so treat it as a lean, not a rule.'],
    ['The rare "perfect" orbs rose the most, but are hard to sell.', 'Perfect Chaos went up about 86× in exalted. Few buyers, though, and Perfect Jeweller’s Orbs lost two-thirds of their value against divines.'],
    ['When the league ends, everything moves to Standard and gets cheaper.', 'On Standard a divine was only about 253 ex (Nov 16). Spend or use what you want before the league ends.']
  ],
  sources: [
    { n: 'timesaver.gg – Divine/Exalted rate, Forbidden Rites (poe2scout, Sep 5 2026)', url: 'https://timesaver.gg/blog/poe2-divine-exalted-exchange-rate-forbidden-rites-0-5-5' },
    { n: 'lfcarry.com – PoE 2 Divine Orbs guide (rates Nov 16 2026)', url: 'https://lfcarry.com/guides/poe2-divine-orbs' },
    { n: 'timesaver.gg – 1.0 league start currency guide', url: 'https://timesaver.gg/blog/poe2-1-0-league-start-currency-guide' }
  ]
};
