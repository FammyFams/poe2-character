# PoE2 Stuff organizer

Double-click **Sort Stuff.bat**. Choose **S** to merge stacks and sort, **M** to merge stacks alone, or **V** to preview both. Each option takes the mouse and uses Ctrl+C after five seconds. The script brings the game forward. Leave the mouse and keyboard alone until it finishes.

GGG's [macro rules](https://www.pathofexile.com/developer/docs) limit game actions and screen or clipboard reads per manual press. Automated scanning and sorting risk account penalties. The offline planner alone sends no input.

## Before starting

- Use the English Windows client at 1920 × 1080, default UI scale, main display at (0, 0). Stand in a safe hideout.
- Open the **Stuff** folder with the four normal 12 × 12 tabs labeled **1 2 3 4** in that order. Clear the search, close dialogs and leave the cursor empty.
- **Hold F12 to stop.** It also stops when the game loses focus, the mouse moves unexpectedly or the layout no longer matches. If an item is on the cursor, put it in a free stash space. Rerun to start from a fresh scan. Completed moves stay in place.

## What goes where

| Tab | Preferred items |
|---|---|
| 1 | Dump inventory here. Sorting clears this tab when space permits. |
| 2 | Equipment, belts, rings and amulets |
| 3 | Essences, materials, catalysts, omens, Wombgifts and trials |
| 4 | Charms, jewels, augments, tablets, fragments and other small items |

You can unload loot into tab 1 between runs. The script sorts whatever is in Stuff when it starts. It never empties your character inventory. Overflow fills unused space in tabs 2 through 4 first, then tab 1 from the bottom right. Check free space before the next dump.

Items are placed in rows, with larger gear first. The planner simulates every move into empty space, including temporary placements for cycles. It can stop if it cannot find a free rectangle, or if an item footprint is ambiguous. It does not sell items, use inventory, edit affinities or contact players.

## Stacking

The organizer merges matching essences, crafting materials, bones, catalysts, omens, liquid emotions, runes, soul cores, other augments, distilled emotions and fossils. It skips unknown groups, splinters, shards, fragments and text indicating automatic conversion. In particular, filling a stack of 300 Breach Splinters creates a Revelatory Wombgift.

It compares the full clipboard text, ignoring the quantity and the unstack hint that appears above one unit. Different tiers, limits or modifiers stay separate. It fills the fullest partial stacks first and returns any excess to the original slot. For example, 3, 4 and 8 with a limit of 10 become 10 and 5. A merge can fill one stack without freeing a slot.

Before touching items, the script simulates transfers and checks totals for each item. It checks both slots before each merge and reads back the resulting counts. A mismatch stops the run. If interrupted, check for a held item before rerunning. The next scan starts with the current stash.

## Files and checks

Python 3.8+ on Windows, standard library only. No AI calls, network requests, install step or scheduled jobs. Scans use the game clipboard and try to restore common clipboard formats. Avoid keeping irreplaceable content on the clipboard.

- `python organize.py plan` computes a preview from the previous scan offline. It never applies saved moves.
- `python organize.py scan` reads all four tabs and saves the preview in `local/merges.json` and `local/moves.json`. Positions use the tab number, column A–L and row 1–12.
- `python organize.py stack` consolidates matching stacks and leaves other items in place.
- `python organize.py sort` scans, merges, arranges and reads all four tabs again to verify the exact contents.
- `local/` contains the latest item text, plan, progress and verification. It is ignored by Git.
- `python -m unittest` runs the offline tests.
