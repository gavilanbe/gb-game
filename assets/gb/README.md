# GB asset pipeline

These assets keep the game inside a GB-style graphics budget, with one extra
green ink for depth and coherence with the generated reference art:

- Screen: 160x144 px.
- Palette: five GB+ tones, `#BED854`, `#9BBC0F`, `#70981C`, `#306230`, `#0F380F`.
- World characters: 16x16 px.
- World tiles: 8x8 source patterns, composed into 16x16 world blocks.
- Fámulo battle fronts: 56x56 px runtime boxes.
- Fámulo battle backs: 48x48 px runtime boxes. This keeps the GB feel while
  giving the player-side sprites enough room to preserve the generated detail.

`reference/` contains the built-in `image_gen` outputs used as art direction:

- `characters-npcs-reference.png`: main character and NPC overworld sheet.
- `famulos-front-back-reference.png`: fámulo front/back battle sheet.
- `title-screen-reference.png`: generated title concept with the original
  protagonist, a fámulo companion, and the `FAMULO` logo.
- `trainers-battle-reference.png`: trainer battle-intro sheet with front and
  send-out/back poses for the protagonist, rival, professor, leader, miner and
  shop/traveler archetypes.
- `tiles-ui-reference.png`: world tiles and UI reference sheet.

`generated/gb_sprites.json` contains runtime fámulo sprites and tile candidates
derived from the reference sheets and snapped to values `0..4`, where `0` is
transparent for sprites and `1..4` are visible GB+ inks. The game uses the
generated fámulos and generated human/NPC overworld sprites directly. The
generated tile sheet is used as art direction, then hand-snapped into clean 8x8
runtime tiles because direct downsampling gets muddy at real GB scale. The title
reference is snapped into a true 160x144 background while the menu text stays
code-rendered so it can react to save data. Trainer battle sprites are snapped
into 56x56 front/back poses and shown before trainer fámulos enter combat.
Rebuild it with:

```bash
python3 tools/prepare_gb_assets.py
```

The game loads this JSON automatically if it exists and falls back to the
embedded ASCII sprites if it is missing.

Before considering a sprite/UI pass finished, run:

```bash
python3 tools/validate_gb_assets.py
```

That check fails if the project drifts away from the GB constraints above.
