"""Constantes globales: paleta GB+, dimensiones de pantalla, paths."""
import os

# ============================================================
# Paleta GB+ (5 tonos)
# ============================================================
PAL = [
    (190, 216, 84),  # 0 paper / clear highlight
    (155, 188, 15),  # 1 classic GB green
    (112, 152, 28),  # 2 extra midtone for volume
    (48, 98, 48),    # 3 shadow
    (15, 56, 15),    # 4 line art / text
]
INK_BG, INK_LIGHT, INK_MID, INK_SHADOW, INK_DARK = range(len(PAL))
MAX_INK = INK_DARK

# ============================================================
# Dimensiones de pantalla y assets
# ============================================================
GB_SCREEN_W, GB_SCREEN_H = 160, 144
SOURCE_TILE = 8
OVERWORLD_SPRITE = 16
FRONT_BATTLE_BOX = 56
BACK_BATTLE_BOX = 48

TS = 16                 # bloque mundo = 16x16 px, compuesto de tiles 8x8
VW, VH = 10, 9          # vista Pokemon-like: 10x9 bloques de 16 px
SW, SH = GB_SCREEN_W, GB_SCREEN_H
SPRITE_SCALE = 1        # assets runtime: 16, 32 y 56 px
BATTLE_SPRITE_SCALE = 1

# ============================================================
# Paths
# ============================================================
SAVE_PATH = os.path.expanduser("~/gb-game/save.json")
_PKG_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GB_ASSET_PATH = os.path.join(_PKG_ROOT, "assets", "gb", "generated", "gb_sprites.json")
