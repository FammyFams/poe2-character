"""Build the character sheets from their character.json snapshots and local wiki data.

    python build.py
"""
import html, json, os, re

from details import changes_section, passive_section, sheet_section, skill_cards

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "wiki-data")
ICON_DIR = "../wiki-data/icons/"


def load(name, folder=DATA):
    return json.load(open(os.path.join(folder, name), encoding="utf8"))


SKILLS, SUPPORTS, ITEMS = load("skills.json"), load("supports.json"), load("items.json")
PASSIVES = load("passives.json")
SOURCES = load("sources.json")
DEADEYE = load("character.json", HERE)
TITAN = load("titan/character.json", HERE)
STORMWEAVER = load("stormweaver/character.json", HERE)
SHEETS = [("stormweaver.html", STORMWEAVER), ("index.html", DEADEYE), ("titan.html", TITAN)]
esc = html.escape


def lines(text):
    """Wiki stat text to plain lines: [[a|b]] -> b, [[a]] -> a, <br> splits, other tags dropped."""
    if not text:
        return []
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    out = []
    for t in (t.strip() for t in text.split("\n")):
        if not t or t == "Base":                  # "Base" is a heading in some skills' stat text
            continue
        if out and t[0].islower() and not out[-1].endswith((".", ":", ")")):
            out[-1] += " " + t                    # the wiki breaks some sentences across lines
        else:
            out.append(t)
    return out


def first(text):
    got = lines(text)
    return " ".join(got) if got else ""


def img(file, cls="ic", alt=""):
    if not file or not os.path.isfile(os.path.join(DATA, "icons", file)):
        return ""
    return f'<img class="{cls}" src="{ICON_DIR}{esc(file)}" alt="{esc(alt)}">'


def real_levels(entry):
    return [l for l in entry["levels"] if (l.get("level") or "0") not in ("0", "")]


def skill(name):
    e = SKILLS[name]["tiers"][0]
    levels = real_levels(e)
    costs = [(int(l["level"]), l["cost_amounts"]) for l in levels if l.get("cost_amounts")]
    spirit = next((l["spirit_reservation_flat"] for l in e["levels"] if l.get("spirit_reservation_flat")), None)
    return {"name": name, "icon": e["icon"], "desc": first(e["gem"].get("gem_description") or e["skills"][0].get("description")),
            "tags": (e["gem"].get("gem_tags") or "").replace(",", " · "), "stats": lines(e["skills"][0].get("stat_text")),
            "cost": (costs[0], costs[-1]) if costs else None, "spirit": spirit, "levels": levels,
            "page": e["page"]}


def support(name):
    tiers = SUPPORTS[name]["tiers"]
    t = tiers[0]
    return {"name": name, "icon": t["icon"], "desc": first(t["gem"].get("gem_description")),
            "tiers": [x["name"] for x in tiers], "page": t["page"]}


def item(name):
    if name not in ITEMS:
        return dict(name=name, icon=None, base=[], implicit=[], explicit=[], base_item="", req=[], page="")
    e = ITEMS[name]
    it = e["item"]
    base = []
    w, a = e.get("weapon"), e.get("armour")
    if w:
        base.append(f"{w['physical_damage_min']}–{w['physical_damage_max']} physical, {w['attack_speed']} attacks/s, {w['critical_strike_chance']}% crit")
    if a:
        for key, label in (("armour", "armour"), ("evasion", "evasion"), ("energy_shield", "energy shield")):
            lo, hi = a.get(f"{key}_min"), a.get(f"{key}_max")
            if lo and hi and hi != "0":
                base.append(f"{lo if lo == hi else lo + '–' + hi} {label}")
    req = [f"level {it['required_level']}"] if it.get("required_level") not in (None, "", "0", "1") else []
    for k, lab in (("required_strength", "Str"), ("required_dexterity", "Dex"), ("required_intelligence", "Int")):
        if it.get(k) not in (None, "", "0"):
            req.append(f"{it[k]} {lab}")
    return {"name": name, "icon": e["icon"], "rarity": it.get("rarity"), "class": it.get("class"), "base_item": it.get("base_item"),
            "implicit": lines(it.get("implicit_stat_text")), "explicit": lines(it.get("explicit_stat_text")),
            "desc": first(it.get("description")), "base": base, "req": req, "page": e["page"]}


def icon_for(ref):
    if ref.startswith("skill:"):
        return skill(ref[6:])["icon"]
    return item(ref)["icon"]


def wiki_link(page, text):
    return f'<a class="wl" href="https://www.poe2wiki.net/wiki/{esc(page.replace(" ", "_"))}">{esc(text)}</a>'


# ---------------------------------------------------------------- sections

def navigation(me):
    links = []
    for path, character in SHEETS:
        selected = ' aria-current="page"' if me is character else ""
        links.append(f'<a href="{path}"{selected}>{esc(character["ascendancy"])} · {esc(character["name"])}</a>')
    archive = '<a href="#archive">Archive</a>' if me is DEADEYE else ""
    guide = '<a href="titan-guide.html">Build guide</a>' if me is TITAN else ""
    return f"""<nav aria-label="Build sheet"><a href="../">Fammerman’s PoE2</a><a href="#gear">Gear</a><a href="#skills">Skills</a><a href="#tree">Tree</a>{archive}{guide}</nav>
<nav class="characters" aria-label="Characters">{''.join(links)}</nav>"""


def header(me):
    stats = "".join(f'<div class="stat"><b>{v}</b><span>{esc(k)}</span></div>' for k, v in me["stats"].items())
    sp = me["spirit"]
    stats += f'<div class="stat"><b>{sp["used"]} / {sp["total"]}</b><span>Spirit used</span></div>'
    portrait = (f'<img class="portrait" src="{esc(me["portrait"])}" alt="{esc(me["ascendancy"])} portrait">'
                if "portrait" in me else img(PASSIVES['extra_icons'].get('deadeye'), 'portrait', 'Deadeye portrait'))
    return f"""<header>
  {portrait}
  <div>
    <h1>{esc(me['name'])}</h1>
    <div class="sub">Level {me['level']} {esc(me['ascendancy'])} · {esc(me['act'])} · <span class="bolt">{esc(me.get("build", "Lightning Arrow bow"))}</span></div>
    <div class="sub">Captured {esc(me["captured"])} Pacific</div>
    <div class="stats">{stats}</div>
  </div>
</header>"""


def supports_section():
    cards = []
    tiers = {t["name"]: t for entry in SUPPORTS.values() for t in entry["tiers"]}
    for plan in DEADEYE["support_plan"]:
        name = plan["skill"]
        s = skill(name) if name in SKILLS else {}
        title = wiki_link(s["page"], name) if s else esc(name)
        info = [f'Level {plan["gem_level"]}', f'{len(plan["supports"])}/{plan["sockets"]} filled']
        if plan.get("metric"):
            info.append(plan["metric"])
        rows = []
        for sup in plan["supports"]:
            gem = sup["gem"]
            t = tiers.get(gem, {})
            label = wiki_link(t["page"], gem) if t else esc(gem)
            rows.append(f'<div class="sup">{img(t.get("icon"), "ic sm")}<span class="name">{label}</span></div>')
        cards.append(f"""<div class="card">
    <div class="skill-head">{img(s.get('icon'), 'ic lg')}<div><h3>{title}</h3><div class="tag">{esc(' · '.join(info))}</div></div></div>
    {''.join(rows)}
    <p class="muted small">{esc(plan['tag'])}</p>
  </div>""")
    capacity = " · ".join(f"{k} {used}/{total}" for k, (used, total) in DEADEYE["support_capacity"].items())
    return f"""<h2>Skills and socketed gems · level 51 archive</h2>
<p class="muted small">Support capacity used · {esc(capacity)}</p>
<div class="grid3">{''.join(cards)}</div>
<div class="tip"><div>{esc(DEADEYE['jeweller_tip'])}</div></div>"""


def tree_section():
    tree = DEADEYE["passives"]
    src = esc(tree["image"])
    sets = esc(" · II ".join(tree["weapon_sets"]))
    return f"""<h2>Passive tree and Deadeye · level 51 archive</h2>
<p>Unspent points · {tree['skill_points_free']} passive · {tree['ascendancy_points_free']} ascendancy · Weapon sets I {sets}</p>
<a href="{src}"><img src="{src}" style="width:100%;height:auto" loading="lazy" alt="Level 51 allocated paths in gold. Open full size"></a>
{ideas_section([i for i in DEADEYE["ideas"] if i.get("section") == "tree"])}"""


def upgrades_section():
    lis = []
    for u in DEADEYE["upgrades"]:
        icons = "".join(img(icon_for(r)) for r in u["icons"])
        if u.get("image"):
            icons = f'<img class="ic" src="{esc(u["image"])}" alt="">'
        link = f' <a class="wl" href="{esc(u["url"])}">Trade search</a>' if u.get("url") else ""
        lis.append(f'<li><div class="icons">{icons}</div><div><div class="t">{esc(u["title"])}</div><div class="d">{esc(u["text"])}{link}</div></div></li>')
    return f'<h2>Upgrade next</h2>\n<ol class="up">{"".join(lis)}</ol>'


def resist_section(me):
    data = json.dumps(me["resistances"])
    return f"""<h2>Resistances</h2>
<div class="card"><div class="res" id="res"></div></div>
<p class="muted small">{esc(me['resistance_note'])}</p>
<p><b>Recent deaths</b> · {esc(me['deaths'])}</p>
<script>
  const RES = {data}, CAP = {me['res_cap']}, LO = -25, HI = 100;
  const COL = {{Fire: "#ff8a4c", Cold: "#7fc8ff", Lightning: "#49d9ff", Chaos: "#c47cff"}};
  const pos = v => ((v - LO) / (HI - LO)) * 100;
  const box = document.getElementById("res");
  RES.forEach(([name, v], i) => {{
    const a = Math.min(pos(0), pos(v)), b = Math.max(pos(0), pos(v));
    const row = document.createElement("div");
    row.className = "res-row";
    row.innerHTML = `<div class="lbl">${{name}}</div>
      <div class="track">
        <div class="fill" style="left:${{a}}%;width:${{b - a}}%;background:${{v < 0 ? "var(--red)" : COL[name]}}"></div>
        <div class="zero" style="left:${{pos(0)}}%"></div>
        <div class="cap" style="left:${{pos(CAP)}}%">${{i === 0 ? '<span class="cap-lbl">' + CAP + '% cap</span>' : ""}}</div>
      </div>
      <div class="val ${{v < 0 ? "neg" : ""}}">${{v}}%</div>`;
    box.appendChild(row);
  }});
  const sc = document.createElement("div");
  sc.className = "scale";
  sc.innerHTML = `<div></div><div>${{[-25, 0, 25, 50, 75, 100].map(v => `<span style="left:${{pos(v)}}%">${{v}}%</span>`).join("")}}</div><div></div>`;
  box.appendChild(sc);
</script>"""


def skillbar_section():
    slots = []
    for b in DEADEYE["skill_bar"]:
        s = skill(b["skill"])
        stats = "".join(f"<li>{esc(x)}</li>" for x in b["stats"])
        cost = f'<div class="ds">{b["mana"]} mana · {esc(b["timing"])}</div>'
        lvl = ""
        if b.get("gem_level"):
            n = b.get("supports_socketed", 0)
            lvl = f'<div class="lv">Level {b["gem_level"]} · {n} support socket{"s" if n != 1 else ""}</div>'
        slots.append(f"""<div class="slot{' main' if b.get('main') else ''}"><span class="k">{esc(b['key'])}</span>{img(s['icon'])}
      <div class="nm">{wiki_link(s['page'], s['name'])}</div>{lvl}<div class="ds">{esc(s['desc'])}</div>{cost}
      <div class="tg">{esc(s['tags'])}</div>{'<ul class="sk">' + stats + '</ul>' if stats else ''}</div>""")
    note = f'<p class="muted small">{esc(DEADEYE["gems_note"])}</p>' if DEADEYE.get("gems_note") else ""
    return f'<h2>Skill bar</h2>\n{note}<div class="bar">{"".join(slots)}</div>'


def gear_section(me):
    cards = []
    for g in me["gear"]:
        w = item(g["wiki"])
        icon = f'<img class="ic lg" src="{esc(g["image"])}" alt="">' if g.get("image") else img(w["icon"], "ic lg")
        rolls = "".join(f'<li class="{c}">{esc(t)}</li>' for t, c in g["rolls"])
        wiki = []
        if g["rarity"] == "unique":
            if w.get("base_item") or w["base"]:
                wiki.append(f"Base: {esc(w.get('base_item') or '')}" + (f" ({'; '.join(map(esc, w['base']))})" if w["base"] else ""))
            wiki += [esc(x) for x in w.get("explicit", [])]
        else:
            if w["base"]:
                wiki.append(esc("; ".join(w["base"])))
            wiki += [f"Implicit: {esc(x)}" for x in w["implicit"]]
        if w["req"]:
            wiki.append("Requires " + esc(", ".join(w["req"])))
        base_name = w["name"] if g["rarity"] != "unique" else (w.get("base_item") or g.get("base") or "")
        base_line = f'{esc(base_name)} · {esc(g["rarity"])}'
        cards.append(f"""<div class="item {g['rarity']}">{icon}<div>
    <div class="slotname">{esc(g['slot'])}</div><h3>{esc(g['name'])}</h3><div class="base">{base_line}</div>
    <ul>{rolls}</ul>
    {f'<div class="wiki"><span>{wiki_link(w["page"], "Wiki")}</span> ' + '<br>'.join(wiki) + '</div>' if (wiki and w.get("page")) else ''}</div></div>""")
    if "gear_note" in me:
        note = esc(me["gear_note"])
    elif me is TITAN:
        equipped = {g["slot"]: esc(g["name"]) for g in me["gear"]}
        note = f'Weapon set I · {equipped["Weapon"]} and {equipped["Shield"]}. Item rolls include socketed runes.'
    else:
        note = "Coloured lines show your rolls. Grey text gives the wiki data for the item or its base type."
    return f'<h2>Gear</h2>\n<p class="muted small">{note}</p>\n<div class="gear">{"".join(cards)}</div>'


def conductivity_note(s):
    have = DEADEYE["stats"]["Intelligence"]
    rows = [(int(l["level"]), int(l["intelligence_requirement"] or 0)) for l in s["levels"] if l.get("intelligence_requirement") is not None]
    ok = max((lv for lv, need in rows if need <= have), default=None)
    nxt = next(((lv, need) for lv, need in rows if need > have), None)
    out = f"Lowers enemies' lightning resistance. With your {have} Int the wiki allows it up to gem level {ok}"
    if nxt:
        out += f"; level {nxt[0]} needs {nxt[1]} Int"
    return out + "."


def ideas_section(ideas):
    cards = []
    for idea in ideas:
        if "text" in idea:
            cards.append(f'<div class="idea"><div><div class="kind">{esc(idea["kind"])}</div><h3>{esc(idea["title"])}</h3><p>{esc(idea["text"])}</p></div></div>')
            continue
        if "skill" in idea:
            s = skill(idea["skill"])
            icon, title, page, text = s["icon"], s["name"], s["page"], conductivity_note(s) if idea.get("note") == "conductivity" else s["desc"]
        elif "passive" in idea:
            p = PASSIVES["passives"][idea["passive"]]
            icon, title, page, text = p["icon_file"], p["name"], p["page"], first(p["stat_text"]) + f" ({p['ascendancy_class']} notable)."
        elif "gem" in idea:
            g = support(idea["gem"])
            icon, title, page, text = g["icon"], g["name"], g["page"], g["desc"]
        else:
            it = item(idea["item"])
            icon, title, page = it["icon"], it["name"], it["page"]
            text = f"{it['base_item']}: " + "; ".join(it["explicit"])
        cards.append(f'<div class="idea">{img(icon, "ic lg")}<div><div class="kind">{esc(idea["kind"])}</div><h3>{wiki_link(page, title)}</h3><p>{esc(text)}</p></div></div>')
    return f'<div class="ideas">{"".join(cards)}</div>'


def footer():
    return f"""<footer>
  Build plan and guide ideas from community guides by <b>{'</b> and <b>'.join(map(esc, DEADEYE['credits']))}</b>.
  Skill, gem and item data and icons from the <a href="https://www.poe2wiki.net">poe2wiki.net</a> data API (Cargo tables),
  fetched {esc(SOURCES['fetched'])} into <code>wiki-data\\</code>.
  Character stats, equipment icons and item rolls captured {esc(DEADEYE['captured'])}. Path of Exile 2 is a game by Grinding Gear Games.
</footer>"""


def panel_sections(me):
    """Skills table, gem panels and tree for sheets captured as panel screenshots (Titan and Stormweaver)."""
    rows = []
    for s in me["skills"]:
        rows.append(f"""<tr><th scope="row">{esc(s['skill'])}</th><td>{esc(s['key'] or '–')}</td>
<td>{esc(s['weapon_set'])}</td><td>{s['level']}</td><td>{esc(s['supports'])}</td><td>{esc(s['metric'] or '–')}</td></tr>""")
    tree = esc(me["passives"]["image"])
    labels = ["Mace Strike, Dagger Stab, Raise Shield and Sunder",
              "Shroud, Earthshatter and Infernal Cry", "Herald of Ash, Molten Forge, Magma Barrier and Time of Need"]
    shots = me.get("panels") or [{"image": f"titan/gems-{i}.jpg", "label": label} for i, label in enumerate(labels, 1)]
    panels = ''.join(f'<a href="{esc(p["image"])}"><img loading="lazy" src="{esc(p["image"])}" alt="{esc(p["label"])}"></a>'
                     for p in shots)
    skills_note = me.get("skills_note", "Filled sockets count support gems. Open a panel to see each gem.")
    tree_note = me["passives"].get("note", "No unspent passive or ascendancy points. The black area covers game chat.")
    tree_class = "tree narrow" if me["passives"].get("narrow") else "tree"
    return f"""<section id="skills">
<h2>Skills and sockets</h2>
<p>Support capacity used · {esc(me['capacity'])}</p>
<div class="skill-list"><table>
<thead><tr><th>Skill</th><th>Key</th><th>Set</th><th>Level</th><th>Filled</th><th>In hideout</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="muted small">{esc(skills_note)}</p>
<div class="panels">{panels}</div>
{skill_cards(me)}</section>
<h2 id="tree">Level {me['level']} passive tree</h2>
<p class="muted small">{esc(tree_note)}</p>
<a href="{tree}"><img class="{tree_class}" src="{tree}" loading="lazy" alt="{esc(me['ascendancy'])} passive tree and ascendancy with allocated paths in gold"></a>
{passive_section(me)}
<footer>Captured in Path of Exile 2 on {esc(me['captured'])} Pacific. Game by Grinding Gear Games.</footer>"""


def deadeye_sections():
    return f"""
<section id="skills">{skillbar_section()}</section>
<h2>Level 76 skill sockets</h2>
<script>
  function showArchive() {{
    if (location.hash === "#archive") document.getElementById("archive").open = true;
  }}
  addEventListener("hashchange", showArchive);
  addEventListener("DOMContentLoaded", showArchive);
</script>
<p class="muted small">Open a panel to see each socket. Support capacity used: Str 7/13, Dex 11/38, Int 4/12. DPS shown for weapon set II (Carrion Arch): Lightning Arrow 10,944, Lightning Rod 5,860, Herald of Thunder 2,322 per hit. Projected Mirage is off to fit the 145 Spirit from Armageddon Ward.</p>
<div style="display:flex;flex-wrap:wrap;gap:12px"><a style="flex:1 1 265px" href="skills-76-0.jpg"><img loading="lazy" style="width:100%;height:auto" src="skills-76-0.jpg" alt="Bow Shot, Lightning Arrow, Lightning Rod and Herald of Thunder"></a>
<a style="flex:1 1 265px" href="skills-76-1.jpg"><img loading="lazy" style="width:100%;height:auto" src="skills-76-1.jpg" alt="Skill gems panel, middle"></a>
<a style="flex:1 1 265px" href="skills-76-2.jpg"><img loading="lazy" style="width:100%;height:auto" src="skills-76-2.jpg" alt="Skill gems panel, bottom: Wind Dancer, Attrition, Voltaic Mark and Barrage"></a></div>
<h2 id="tree">Level 76 passive tree</h2>
<a href="tree-76.jpg"><img src="tree-76.jpg" loading="lazy" style="width:100%;height:auto" alt="Deadeye level 76 passive tree with allocated paths in gold"></a>
<details id="archive">
<summary>Level 51 archive · supports and passive tree</summary>
{supports_section()}
{tree_section()}
</details>
<h2>Optional gem swaps</h2>
{ideas_section([i for i in DEADEYE["ideas"] if i.get("section") != "tree"])}
{footer()}"""


def main():
    for path, me in SHEETS:
        plan = upgrades_section() if me is DEADEYE else ""
        details = deadeye_sections() if me is DEADEYE else panel_sections(me)
        page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(me['name'])} | {esc(me.get('build', 'Lightning Arrow'))} {esc(me['ascendancy'])}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&amp;display=swap">
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="wrap">
{navigation(me)}
{header(me)}
{changes_section(me)}
{resist_section(me)}
{sheet_section(me)}
{plan}
<section id="gear">{gear_section(me)}</section>
{details}
</div>
</body>
</html>
"""
        with open(os.path.join(HERE, path), "w", encoding="utf8") as out:
            out.write(page)
        print("wrote", path)


if __name__ == "__main__":
    main()
