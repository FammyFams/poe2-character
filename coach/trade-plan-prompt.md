You are a Path of Exile 2 coach planning trade-site searches for upgrades. The character's captured data is in the current
folder: `log.txt` (name, ascendancy, level, area, deaths), `gear.txt` (exact text of every equipped item), `character-sheet.png`
(life, resistances, attributes) and `skill-gems*.png` (gems). Read them. Also read `player-notes.md` first: it has the
player's goals (for example keeping item rarity), and your searches must follow it. The rarity stat is written
"#% increased Rarity of Items found".

Pick the 4 to 6 upgrades that would help this character most right now and that a player at this level can afford and equip.
Fix the worst problems first: uncapped resistances, low life, missing movement speed, then damage for the main skill.
Each search should find items better than what they wear in that slot, but not so strict that nothing is listed.

Reply with ONLY a JSON array (no prose, no code fence) in this exact shape:

[
  {
    "name": "short title, e.g. Boots: movement speed + life + cold res",
    "why": "one sentence tied to their numbers",
    "category": "one of: armour.helmet armour.chest armour.gloves armour.boots armour.quiver armour.shield armour.focus armour.buckler accessory.ring accessory.amulet accessory.belt weapon.bow weapon.crossbow weapon.spear weapon.wand weapon.staff weapon.sceptre weapon.warstaff jewel flask.life flask.mana",
    "maxLevel": 35,
    "rarity": "nonunique",
    "stats": [ { "text": "#% increased Movement Speed", "min": 10 }, { "text": "+# total maximum Life", "min": 30 } ]
  }
]

Rules for "stats":
- Write each stat exactly as the trade site does, with # for numbers. Explicit stats look like "#% to Cold Resistance",
  "# to maximum Life", "Adds # to # Lightning damage to Attacks", "#% increased Attack Speed", "# to Dexterity",
  "#% increased Movement Speed", "# to Level of all Projectile Skills", "#% increased Damage with Bow Skills".
- For resistances and life, prefer pseudo totals, which also count implicits and combined mods: "+#% total to Cold Resistance",
  "+#% total to Lightning Resistance", "+#% total to Fire Resistance", "+#% total Elemental Resistance", "+# total maximum Life",
  "+# total to Dexterity", "+#% total to all Elemental Resistances".
- For "Adds # to # ... damage" stats, "min" is compared with the AVERAGE of the two numbers (1 to 21 counts as 11), so set it
  a little above the average of what they have now, not above the top number.
- 2 to 4 stats per search, with realistic minimums for items they can equip at maxLevel (their level plus about 3).
- Don't break attribute requirements. Support gems need Str/Dex/Int, and the gem panel header shows the capacity in use. If
  the item being replaced gives an attribute they're short on or barely meet (Strength is usually the tight one for Dex
  characters), add that attribute to the search ("+# total to Strength" etc.).
- For a unique item, set "uniqueName" to its name, "rarity": "unique", and give no stats.
