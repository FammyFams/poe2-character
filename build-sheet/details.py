# -*- coding: utf-8 -*-
"""Render character-detail sections as HTML fragments.

Each function takes the player dict `me` and returns an HTML string,
or "" when its data is missing. All text is escaped with html.escape.
"""

import html

MIDDLE_DOT = "\u00b7"


def _dl(rows):
    """Build <dl><div><dt>label</dt><dd>value</dd></div>...</dl> markup."""
    parts = ["<dl>"]
    for label, value in rows:
        parts.append("<div><dt>" + html.escape(str(label)) + "</dt><dd>"
                     + html.escape(str(value)) + "</dd></div>")
    parts.append("</dl>")
    return "".join(parts)


def _facts(title, rows):
    """One .facts group: <h3>title</h3> plus a <dl> of rows."""
    return ('<div class="facts"><h3>' + html.escape(str(title)) + "</h3>"
            + _dl(rows) + "</div>")


def changes_section(me):
    """<h2>Since level N</h2> with a list of change strings."""
    changes = me.get("changes")
    if not changes:
        return ""
    items = "".join("<li>" + html.escape(str(c)) + "</li>" for c in changes)
    return '<h2>Since level ' + html.escape(str(me.get("changes_since", ""))) + '</h2><ul class="changes">' + items + "</ul>"


def sheet_section(me):
    """Character sheet groups in a .grid3 of .facts blocks."""
    sheet = me.get("sheet")
    if not sheet:
        return ""
    groups = "".join(_facts(g["title"], g["rows"]) for g in sheet)
    return '<h2>Character sheet</h2><div class="grid3">' + groups + "</div>"


def skill_cards(me):
    """One .card per skill: head (icon + name + info tag), optional dl, supports."""
    skills = me.get("skill_details")
    if not skills:
        return ""
    cards = []
    for skill in skills:
        head = ('<div class="skill-head">'
                '<img class="ic lg" loading="lazy" src="'
                + html.escape(skill.get("image", "")) + '" alt="">'
                "<div><h3>" + html.escape(skill["name"]) + "</h3>"
                '<div class="tag">' + html.escape(skill.get("info", "")) + "</div></div>"
                "</div>")
        rows = skill.get("rows") or []
        dl = _dl(rows) if rows else ""
        supports = []
        for sup in skill.get("supports") or []:
            supports.append('<div class="sup">'
                            '<img class="ic sm" loading="lazy" src="'
                            + html.escape(sup.get("image", "")) + '" alt="">'
                            "<div><div class=\"name\">" + html.escape(sup["name"]) + "</div>"
                            '<div class="note">' + html.escape(sup.get("text", "")) + "</div></div>"
                            "</div>")
        cards.append('<div class="card">' + head + dl + "".join(supports) + "</div>")
    return '<h2>Skill details</h2><div class="grid3">' + "".join(cards) + "</div>"


def passive_section(me):
    """Notable passive groups plus jewelled items; either part may be missing."""
    passives = me.get("passives") or {}
    groups = passives.get("groups")
    jewels = passives.get("jewels")
    parts = []
    if groups:
        blocks = "".join(_facts(g["title"], g["nodes"]) for g in groups)
        parts.append('<h2>Notable passives</h2><div class="grid3">' + blocks + "</div>")
    if jewels:
        items = []
        for jewel in jewels:
            rarity = html.escape(str(jewel["rarity"]))
            rolls = "".join("<li>" + html.escape(str(r)) + "</li>"
                            for r in jewel.get("rolls") or [])
            items.append('<div class="item ' + rarity + '"><div>'
                         "<h3>" + html.escape(jewel["name"]) + "</h3>"
                         '<div class="base">' + html.escape(jewel["base"]) + " "
                         + MIDDLE_DOT + " " + rarity + "</div>"
                         "<ul>" + rolls + "</ul></div></div>")
        parts.append('<h2>Jewels</h2><div class="gear">' + "".join(items) + "</div>")
    return "".join(parts)
