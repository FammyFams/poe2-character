"""Pulls the build sheet's skills, support gems, items and passives from the poe2wiki.net data API (MediaWiki
Cargo tables) and saves them as local JSON, plus each one's official icon in icons\.

    python fetch_wiki.py

Writes skills.json, supports.json, items.json, passives.json, sources.json and icons\*.png.
Nothing here scrapes pages: every value comes from api.php?action=cargoquery (or imageinfo for icon files).
"""
import html, json, os, re, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, "icons")
os.makedirs(ICONS, exist_ok=True)
API = "https://www.poe2wiki.net/api.php"
UA = {"User-Agent": "build-sheet-wiki-data/1.0 (personal build page)"}

SKILLS = ["Lightning Arrow", "Barrage", "Lightning Rod", "Spark", "Orb of Storms", "Herald of Thunder", "Conductivity", "Voltaic Mark"]
SUPPORTS = ["Rapid Attacks", "Lightning Attunement", "Chain", "Elemental Armament", "Concentrated Area",
            "Premeditation", "Murderous Intent"]
ITEMS = ["Widowhail", "Bitterbloom", "Ingenuity",                                   # uniques
         "Crude Bow", "Two-Point Quiver", "Feathered Robe", "Wicker Tiara", "Crimson Amulet", "Lazuli Ring",
         "Ruby Ring", "Gauze Wraps", "Embossed Boots", "Rawhide Belt", "Utility Belt", "Ruby Charm",
         "Lesser Storm Rune", "Lesser Jeweller's Orb",
         "Enfolding Dawn", "Swathed Cap", "Iron Ring", "Stitched Gloves", "Thawing Charm", "Stone Charm",   # gear at level 40
         "Blunt Quiver", "Lizardscale Boots", "Safrin's Resolve", "Thunderstep", "Byrnabas", "Yoke of Suffering",
         "Toxic Quiver", "Azure Amulet", "Ornate Belt"]  # upgrades
PASSIVES = ["Gathering Winds"]
EXTRA_FILES = {"deadeye": "File:Deadeye portrait.png"}                              # icons with no table row

ITEM_FIELDS = ("_pageName=page,name,class,class_id,rarity,base_item,required_level,required_strength,"
               "required_dexterity,required_intelligence,implicit_stat_text,explicit_stat_text,stat_text,"
               "flavour_text,description,help_text,inventory_icon,tags")
SKILL_FIELDS = "_pageName=page,skill_id,active_skill_name,description,cast_time,stat_text,skill_icon,item_class_restriction"
GEM_FIELDS = "_pageName=page,gem_description,gem_tags,gem_tier,primary_attribute"
LEVEL_FIELDS = ("_pageName=page,level,level_requirement,dexterity_requirement,intelligence_requirement,"
                "strength_requirement,cost_amounts,cost_types,cost_multiplier,attack_time,attack_speed_multiplier,"
                "cooldown,stored_uses,spirit_reservation_flat,damage_effectiveness,critical_strike_chance,duration")
WEAPON_FIELDS = ("_pageName=page,physical_damage_min,physical_damage_max,lightning_damage_min,lightning_damage_max,"
                 "attack_speed,critical_strike_chance,weapon_range")
ARMOUR_FIELDS = "_pageName=page,armour_min,armour_max,evasion_min,evasion_max,energy_shield_min,energy_shield_max,movement_speed"
PASSIVE_FIELDS = "_pageName=page,id,name,stat_text,icon,ascendancy_class,is_notable,reminder_text,flavour_text"


def api(**params):
    params["format"] = "json"
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))


def cargo(tables, fields, where, **extra):
    rows, offset = [], 0
    while True:
        j = api(action="cargoquery", tables=tables, fields=fields, where=where, limit=500, offset=offset, **extra)
        if "error" in j:
            raise RuntimeError(f"{tables}: {j['error']}")
        batch = [r["title"] for r in j.get("cargoquery", [])]
        rows += [{k.replace(" ", "_"): html.unescape(v) if isinstance(v, str) else v for k, v in r.items()}
                 for r in batch]                    # the API sends ' and & as HTML codes
        if len(batch) < 500:
            return rows
        offset += 500


def quoted(names):
    return ",".join('"' + n.replace('"', '\\"') + '"' for n in names)


def by_page(rows):
    out = {}
    for r in rows:
        out.setdefault(r["page"], []).append(r)
    return out


def icon_url(file_title):
    j = api(action="query", titles=file_title, prop="imageinfo", iiprop="url")
    for p in j["query"]["pages"].values():
        if "imageinfo" in p:
            return p["imageinfo"][0]["url"]
    return None


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


SOURCES = {}
try:                                            # icons already downloaded keep their source, no new request
    OLD = json.load(open(os.path.join(HERE, "sources.json"), encoding="utf8")).get("icons", {})
except (OSError, ValueError):
    OLD = {}


def fetch(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 4:
                raise
            time.sleep(10 * (attempt + 1))      # the wiki asked us to slow down


def save_icon(key, file_title):
    """Downloads a wiki file into icons\ and returns the saved file name (or None)."""
    if not file_title:
        return None
    if not file_title.startswith("File:"):
        file_title = "File:" + file_title
    for name, src in OLD.items():
        if src["file"] == file_title and os.path.exists(os.path.join(ICONS, name)):
            SOURCES[name] = src
            return name
    url = icon_url(file_title)
    if not url:
        print("  no file:", file_title)
        return None
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".png"
    name = slug(key) + ext
    open(os.path.join(ICONS, name), "wb").write(fetch(url))
    SOURCES[name] = {"file": file_title, "url": url}
    time.sleep(1.0)
    return name


def gems(names, tier_names):
    """Item rows + skill_gems + skill + skill_levels for each gem, keyed by the name asked for."""
    wanted = {}
    for n in names:
        for t in tier_names(n):
            wanted[t] = n
    items = cargo("items", ITEM_FIELDS, f"items.name IN ({quoted(wanted)})")
    # one entry per name: the page named exactly like the gem, not variants such as "Spark (Earthbound)"
    exact = {r["name"] for r in items if r["page"] == r["name"]}
    items = [r for r in items if r["page"] == r["name"] or r["name"] not in exact]
    pages = sorted({r["page"] for r in items})
    pq = quoted(pages)
    gem_rows = by_page(cargo("skill_gems", GEM_FIELDS, f"skill_gems._pageName IN ({pq})"))
    skill_rows = by_page(cargo("skill", SKILL_FIELDS, f"skill._pageName IN ({pq})"))
    level_rows = by_page(cargo("skill_levels", LEVEL_FIELDS, f"skill_levels._pageName IN ({pq})",
                               order_by="skill_levels._pageName,skill_levels.level"))
    out = {}
    for it in items:
        ask = wanted[it["name"]]
        page = it["page"]
        levels = sorted(level_rows.get(page, []), key=lambda r: int(r.get("level") or 0))
        entry = {"name": it["name"], "page": page, "item": it, "gem": (gem_rows.get(page) or [{}])[0],
                 "skills": skill_rows.get(page, []), "levels": levels}
        entry["icon"] = save_icon(it["page"], it.get("inventory_icon"))     # by page: two pages can share a name
        out.setdefault(ask, {"asked": ask, "tiers": []})["tiers"].append(entry)
        print("ok", it["name"], f"({len(levels)} levels)")
    for v in out.values():
        v["tiers"].sort(key=lambda e: e["name"])
    for n in names:
        if n not in out:
            print("MISSING gem:", n)
    return out


def main():
    skills = gems(SKILLS, lambda n: [n])
    supports = gems(SUPPORTS, lambda n: [n] + [f"{n} {r}" for r in ("I", "II", "III", "IV", "V")])

    items = {}
    rows = cargo("items", ITEM_FIELDS, f"items.name IN ({quoted(ITEMS)})")
    pq = quoted(sorted({r["page"] for r in rows}))
    weapons = by_page(cargo("weapons", WEAPON_FIELDS, f"weapons._pageName IN ({pq})"))
    armours = by_page(cargo("armours", ARMOUR_FIELDS, f"armours._pageName IN ({pq})"))
    for r in rows:
        if r["name"] in items:                  # same name on more than one page: keep the first
            continue
        items[r["name"]] = {"name": r["name"], "page": r["page"], "item": r,
                            "weapon": (weapons.get(r["page"]) or [None])[0],
                            "armour": (armours.get(r["page"]) or [None])[0],
                            "icon": save_icon(r["name"], r.get("inventory_icon"))}
        print("ok", r["name"])
    for n in ITEMS:
        if n not in items:
            print("MISSING item:", n)

    passives = {}
    for r in cargo("passive_skills", PASSIVE_FIELDS, f"passive_skills.name IN ({quoted(PASSIVES)})"):
        passives.setdefault(r["name"], {**r, "icon_file": save_icon(r["name"], r.get("icon"))})
        print("ok", r["name"])

    extras = {k: save_icon(k, f) for k, f in EXTRA_FILES.items()}

    def dump(name, data):
        json.dump(data, open(os.path.join(HERE, name), "w", encoding="utf8"), indent=1, ensure_ascii=False)

    dump("skills.json", skills)
    dump("supports.json", supports)
    dump("items.json", items)
    dump("passives.json", {"passives": passives, "extra_icons": extras})
    dump("sources.json", {"api": API, "fetched": time.strftime("%Y-%m-%d %H:%M"), "icons": SOURCES})
    print("done:", len(skills), "skills,", len(supports), "supports,", len(items), "items,", len(passives), "passives,",
          len(SOURCES), "icons")


if __name__ == "__main__":
    main()
