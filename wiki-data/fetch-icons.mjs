// Downloads official poe2wiki icons for the given item/gem page names (and passive names) into icons\.
// Same API as fetch_wiki.py (Cargo "items" and "passive_skills" tables + imageinfo), one request at a time, 1 s apart.
// Icons already in icons\ are skipped. File name = slug of the name, as fetch_wiki.py does.
//   node fetch-icons.mjs "Fork" "Elemental Focus" ...        (items/gems)
//   node fetch-icons.mjs --passive "Thunderstep" ...           (passive skills)
import { existsSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const API = 'https://www.poe2wiki.net/api.php';
const UA = { 'User-Agent': 'build-sheet-wiki-data/1.0 (personal build page)' };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const slug = (s) => s.toLowerCase().replace(/'/g, '_039_').replace(/[^a-z0-9_]+/g, '_').replace(/^_|_$/g, '');
let args = process.argv.slice(2); const passive = args[0] === '--passive'; if (passive) args = args.slice(1);

async function api(params) {
  const url = API + '?' + new URLSearchParams({ ...params, format: 'json' });
  for (let i = 0; i < 4; i++) {
    try { const r = await fetch(url, { headers: UA }); if (r.status === 429) { await sleep(10000 * (i + 1)); continue; } const j = await r.json(); await sleep(1000); return j; }
    catch { await sleep(5000 * (i + 1)); }
  }
  throw new Error('wiki unreachable');
}
for (const name of args) {
  const base = slug(name);
  if (['png', 'webp'].some((e) => existsSync(join(here, 'icons', `${base}.${e}`)))) { console.log(`have  ${name}`); continue; }
  const q = passive
    ? { action: 'cargoquery', tables: 'passive_skills', fields: 'name,icon=icon', where: `passive_skills.name="${name}"`, limit: 1 }
    : { action: 'cargoquery', tables: 'items', fields: 'name,inventory_icon=icon', where: `items.name="${name}"`, limit: 1 };
  const row = (await api(q)).cargoquery?.[0]?.title;
  const file = row && row.icon;
  if (!file) { console.log(`none  ${name}`); continue; }
  const info = await api({ action: 'query', titles: file, prop: 'imageinfo', iiprop: 'url' });
  const url = Object.values(info.query?.pages || {})[0]?.imageinfo?.[0]?.url;
  if (!url) { console.log(`nourl ${name}`); continue; }
  const r = await fetch(url, { headers: UA }); const ext = url.split('.').pop().split('?')[0].toLowerCase();
  writeFileSync(join(here, 'icons', `${base}.${ext}`), Buffer.from(await r.arrayBuffer()));
  console.log(`saved ${name} -> ${base}.${ext}`); await sleep(1000);
}
