#!/usr/bin/env python3
"""Validate the project's Game Boy-style rendering constraints."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import rpg  # noqa: E402

EXPECTED_PAL = [
    (190, 216, 84),
    (155, 188, 15),
    (112, 152, 28),
    (48, 98, 48),
    (15, 56, 15),
]


def assert_matrix(name, sprite, w, h, values=None):
    if values is None:
        values = range(len(rpg.PAL))
    assert len(sprite) == h, f"{name}: expected height {h}, got {len(sprite)}"
    allowed = set(values)
    for y, row in enumerate(sprite):
        assert len(row) == w, f"{name}: row {y} expected width {w}, got {len(row)}"
        bad = set(row) - allowed
        assert not bad, f"{name}: row {y} has invalid palette values {sorted(bad)}"


def sprite_bbox(sprite):
    pts = [
        (x, y)
        for y, row in enumerate(sprite)
        for x, value in enumerate(row)
        if value != 0
    ]
    assert pts, "sprite is empty"
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def validate_render_buffer(name, render_fn):
    buf = rpg.new_buffer()
    render_fn(buf)
    assert len(buf) == rpg.GB_SCREEN_H, f"{name}: bad buffer height"
    for y, row in enumerate(buf):
        assert len(row) == rpg.GB_SCREEN_W, f"{name}: bad row width at {y}"
        bad = set(row) - set(range(len(rpg.PAL)))
        assert not bad, f"{name}: invalid palette values {sorted(bad)}"


def main():
    assert (rpg.SW, rpg.SH) == (160, 144), f"screen is {rpg.SW}x{rpg.SH}, expected 160x144"
    assert (rpg.GB_SCREEN_W, rpg.GB_SCREEN_H) == (160, 144)
    assert rpg.PAL == EXPECTED_PAL, "palette drifted from the GB+ art palette"
    assert rpg.SOURCE_TILE == 8
    assert rpg.TS == 16
    assert rpg.OVERWORLD_SPRITE == 16
    assert rpg.FRONT_BATTLE_BOX == 56
    assert rpg.BACK_BATTLE_BOX == 48
    assert rpg.TITLE_SCREEN_ART is not None, "generated title screen art was not loaded"
    assert_matrix("title art", rpg.TITLE_SCREEN_ART, 160, 144)
    assert rpg.TRAINER_BATTLE_SPRITES, "generated trainer battle sprites were not loaded"

    for name, tile in rpg.T.items():
        assert len(tile) == 8, f"tile {name}: expected 8 rows"
        for y, row in enumerate(tile):
            assert len(row) == 8, f"tile {name}: row {y} expected width 8"
            bad = set(row) - {"0", "1", "2", "3", "4"}
            assert not bad, f"tile {name}: invalid chars {sorted(bad)}"

    for key, sprite in rpg.PLAYER.items():
        assert_matrix(f"PLAYER {key}", sprite, 16, 16)

    for npc_id, poses in rpg.NPC_SPRITES.items():
        for facing, sprite in poses.items():
            assert_matrix(f"NPC {npc_id}:{facing}", sprite, 16, 16)

    for species, sprites in rpg.CREATURE_SPRITES.items():
        front = sprites["front"]
        back = sprites["back"]
        assert_matrix(f"{species}.front", front, 56, 56)
        assert_matrix(f"{species}.back", back, 48, 48)
        fx0, fy0, fx1, fy1 = sprite_bbox(front)
        bx0, by0, bx1, by1 = sprite_bbox(back)
        assert fx1 - fx0 >= 48 and fy1 - fy0 >= 38, f"{species}.front is undersized"
        assert bx1 - bx0 >= 38 and by1 - by0 >= 32, f"{species}.back is undersized"

    for trainer, sprites in rpg.TRAINER_BATTLE_SPRITES.items():
        assert_matrix(f"{trainer}.trainer.front", sprites["front"], 56, 56)
        assert_matrix(f"{trainer}.trainer.back", sprites["back"], 56, 56)
        fx0, fy0, fx1, fy1 = sprite_bbox(sprites["front"])
        bx0, by0, bx1, by1 = sprite_bbox(sprites["back"])
        assert fx1 - fx0 >= 28 and fy1 - fy0 >= 42, f"{trainer}.trainer.front is undersized"
        assert bx1 - bx0 >= 28 and by1 - by0 >= 42, f"{trainer}.trainer.back is undersized"

    validate_render_buffer("title", lambda buf: rpg.draw_title(buf, False))
    validate_render_buffer("home", lambda buf: rpg.Game(rpg.State()).render(buf))
    gate_state = rpg.State()
    gate_state.map_id = "town"
    gate_state.x, gate_state.y = 10, 17
    gate_game = rpg.Game(gate_state)
    gate_game.try_move(0, 1)
    assert gate_state.map_id == "town" and gate_state.y == 17
    assert gate_game.dialog is not None, "town exit should point player to the lab before starter"

    state = rpg.State()
    state.team = [rpg.Beast("flamur", 5)]
    validate_render_buffer("battle", lambda buf: rpg.Battle(state, foe_species="ratin", foe_level=4).render(buf))
    move_state = rpg.State()
    move_state.team = [rpg.Beast("flamur", 5)]
    move_battle = rpg.Battle(move_state, foe_species="ratin", foe_level=4)
    move_battle.mode = "MOVE"
    move_battle.move_idx = len(move_battle.player_beast.moves) - 1
    for key in ("RIGHT", "RIGHT", "UP", "DOWN", "LEFT"):
        move_battle.tick(key)
        assert 0 <= move_battle.move_idx < len(move_battle.player_beast.moves)
    move_battle.move_idx = len(move_battle.player_beast.moves) - 1
    move_battle.mode = "MENU"
    move_battle.menu_idx = 0
    move_battle.tick("A")
    assert move_battle.mode == "MOVE"
    assert move_battle.move_idx == len(move_battle.player_beast.moves) - 1
    validate_render_buffer("move selector", lambda buf: move_battle.render(buf))
    trainer_state = rpg.State()
    trainer_state.team = [rpg.Beast("flamur", 5)]
    validate_render_buffer(
        "trainer intro",
        lambda buf: rpg.Battle(
            trainer_state,
            foe_team=[("frondi", 8)],
            is_trainer=True,
            trainer_name="HELIA",
            trainer_key="leader",
        ).render(buf),
    )
    validate_render_buffer("starter", lambda buf: rpg.StarterMenu(rpg.State()).render(buf))

    print("GB+ constraints OK: 160x144, 5 tones, 8x8 tiles, 16x16 humans, 56x56/48x48 fámulos.")


if __name__ == "__main__":
    main()
