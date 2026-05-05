#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BESTIARIO DEL VALLE BREZO
Mini-RPG estilo Game Boy en terminal. Mecánicas y estética GB/GB+,
pero con criaturas, mundo, nombres y arte 100% originales.
"""
import sys, os, time, select, termios, tty, json, random, signal, math
from lore_data import AREA_LABELS, GATE_LINES, MAP_MUSIC as AREA_MUSIC, OBJECTIVES, TRAINER_REVISIT_LINES
try:
    import audio_gb
    AUDIO = None  # se inicializa en main()
except ImportError:
    audio_gb = None
    AUDIO = None

def play_music(name, loop=True):
    if AUDIO is not None:
        AUDIO.play_music(name, loop=loop)
def play_sfx(name):
    if AUDIO is not None:
        AUDIO.play_sfx(name)
def stop_music():
    if AUDIO is not None:
        AUDIO.stop_music()

# ============================================================
# 1. CONFIG · paleta GB+ y constantes de pantalla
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
SAVE_PATH = os.path.expanduser("~/gb-game/save.json")
GB_ASSET_PATH = os.path.join(os.path.dirname(__file__), "assets", "gb", "generated", "gb_sprites.json")
TITLE_SCREEN_ART = None
TRAINER_BATTLE_SPRITES = {}

def fg(c): return f"\x1b[38;2;{PAL[c][0]};{PAL[c][1]};{PAL[c][2]}m"
def bg(c): return f"\x1b[48;2;{PAL[c][0]};{PAL[c][1]};{PAL[c][2]}m"
RESET = "\x1b[0m"
HIDE  = "\x1b[?25l"
SHOW  = "\x1b[?25h"
NOWRAP = "\x1b[?7l"
WRAP   = "\x1b[?7h"
CLEAR = "\x1b[2J\x1b[H"
HOME  = "\x1b[H"
TERM_PAIR = [[bg(bot) + fg(top) for bot in range(len(PAL))]
             for top in range(len(PAL))]

# ============================================================
# 2. FUENTE 5x7 PIXEL · diseñada a mano
# ============================================================
def _f(s): return s.split("|")

FONT = {
    'A': _f("01110|10001|10001|11111|10001|10001|10001"),
    'B': _f("11110|10001|10001|11110|10001|10001|11110"),
    'C': _f("01111|10000|10000|10000|10000|10000|01111"),
    'D': _f("11110|10001|10001|10001|10001|10001|11110"),
    'E': _f("11111|10000|10000|11110|10000|10000|11111"),
    'F': _f("11111|10000|10000|11110|10000|10000|10000"),
    'G': _f("01111|10000|10000|10011|10001|10001|01111"),
    'H': _f("10001|10001|10001|11111|10001|10001|10001"),
    'I': _f("11111|00100|00100|00100|00100|00100|11111"),
    'J': _f("00111|00010|00010|00010|00010|10010|01100"),
    'K': _f("10001|10010|10100|11000|10100|10010|10001"),
    'L': _f("10000|10000|10000|10000|10000|10000|11111"),
    'M': _f("10001|11011|10101|10101|10001|10001|10001"),
    'N': _f("10001|11001|10101|10011|10001|10001|10001"),
    'O': _f("01110|10001|10001|10001|10001|10001|01110"),
    'P': _f("11110|10001|10001|11110|10000|10000|10000"),
    'Q': _f("01110|10001|10001|10001|10101|10010|01101"),
    'R': _f("11110|10001|10001|11110|10100|10010|10001"),
    'S': _f("01111|10000|10000|01110|00001|00001|11110"),
    'T': _f("11111|00100|00100|00100|00100|00100|00100"),
    'U': _f("10001|10001|10001|10001|10001|10001|01110"),
    'V': _f("10001|10001|10001|10001|10001|01010|00100"),
    'W': _f("10001|10001|10001|10101|10101|11011|10001"),
    'X': _f("10001|10001|01010|00100|01010|10001|10001"),
    'Y': _f("10001|10001|01010|00100|00100|00100|00100"),
    'Z': _f("11111|00001|00010|00100|01000|10000|11111"),
    'Ñ': _f("11011|10001|11001|10101|10011|10001|10001"),
    '0': _f("01110|10001|10011|10101|11001|10001|01110"),
    '1': _f("00100|01100|00100|00100|00100|00100|01110"),
    '2': _f("01110|10001|00001|00010|00100|01000|11111"),
    '3': _f("11110|00001|00001|01110|00001|00001|11110"),
    '4': _f("00010|00110|01010|10010|11111|00010|00010"),
    '5': _f("11111|10000|11110|00001|00001|10001|01110"),
    '6': _f("00110|01000|10000|11110|10001|10001|01110"),
    '7': _f("11111|00001|00010|00100|01000|01000|01000"),
    '8': _f("01110|10001|10001|01110|10001|10001|01110"),
    '9': _f("01110|10001|10001|01111|00001|00010|01100"),
    ' ': _f("00000|00000|00000|00000|00000|00000|00000"),
    '.': _f("00000|00000|00000|00000|00000|00000|00100"),
    ',': _f("00000|00000|00000|00000|00000|00100|01000"),
    "'": _f("00100|00100|00000|00000|00000|00000|00000"),
    '"': _f("01010|01010|00000|00000|00000|00000|00000"),
    '!': _f("00100|00100|00100|00100|00100|00000|00100"),
    '?': _f("01110|10001|00001|00010|00100|00000|00100"),
    ':': _f("00000|00100|00000|00000|00000|00100|00000"),
    ';': _f("00000|00100|00000|00000|00100|00100|01000"),
    '-': _f("00000|00000|00000|11111|00000|00000|00000"),
    '/': _f("00001|00001|00010|00100|01000|10000|10000"),
    '(': _f("00010|00100|01000|01000|01000|00100|00010"),
    ')': _f("01000|00100|00010|00010|00010|00100|01000"),
    '*': _f("00000|10101|01110|11111|01110|10101|00000"),
    '<': _f("00010|00100|01000|10000|01000|00100|00010"),
    '>': _f("01000|00100|00010|00001|00010|00100|01000"),
    '+': _f("00000|00100|00100|11111|00100|00100|00000"),
    '¿': _f("00100|00000|00100|01000|10001|10001|01110"),
    '¡': _f("00100|00000|00100|00100|00100|00100|00100"),
    'Á': _f("00100|01110|10001|11111|10001|10001|10001"),
    'É': _f("00100|11111|10000|11110|10000|10000|11111"),
    'Í': _f("00100|11111|00100|00100|00100|00100|11111"),
    'Ó': _f("00100|01110|10001|10001|10001|10001|01110"),
    'Ú': _f("00100|10001|10001|10001|10001|10001|01110"),
    '▼': _f("00000|11111|01110|01110|00100|00100|00000"),
    '►': _f("01000|01100|01110|01111|01110|01100|01000"),
    '♥': _f("00000|01010|11111|11111|01110|00100|00000"),
}

# ============================================================
# 3. TILES DEL OVERWORLD (8x8, dígitos = paleta 0-3)
# ============================================================
T = {
    'grass': [
        "00000000",
        "00010000",
        "00000002",
        "00000000",
        "01000000",
        "00000020",
        "00000010",
        "00100001",
    ],
    'tall_grass': [
        "02002020",
        "22022022",
        "32322323",
        "23232232",
        "32322323",
        "23232232",
        "32232232",
        "22222222",
    ],
    'tree': [
        "00033300",
        "03333330",
        "33222333",
        "32232223",
        "33222233",
        "03333330",
        "00022000",
        "00022000",
    ],
    'path': [
        "11211212",
        "21121121",
        "11212112",
        "21121211",
        "11212121",
        "12121212",
        "11211212",
        "21121121",
    ],
    'water': [
        "11111111",
        "12112112",
        "21221221",
        "11111111",
        "11111111",
        "12112112",
        "21221221",
        "11111111",
    ],
    'water_a': [
        "11111111",
        "21121121",
        "12212212",
        "11111111",
        "11111111",
        "21121121",
        "12212212",
        "11111111",
    ],
    'fence': [
        "00033000",
        "33333333",
        "00033000",
        "00033000",
        "33333333",
        "00033000",
        "00033000",
        "00033000",
    ],
    'sign': [
        "00000000",
        "03333330",
        "03212130",
        "03333330",
        "03212130",
        "00030000",
        "00030000",
        "00333000",
    ],
    'flower': [
        "00000000",
        "00033000",
        "00322300",
        "03203230",
        "00322300",
        "00033000",
        "00200000",
        "00220000",
    ],
    # casas exteriores: tejado y muros
    'roof_tl': [
        "00000033",
        "00000333",
        "00003322",
        "00033222",
        "00332222",
        "03322222",
        "33222223",
        "32222232",
    ],
    'roof_t': [
        "33333333",
        "32222223",
        "22222222",
        "22222222",
        "22222222",
        "22222222",
        "22222222",
        "23232323",
    ],
    'roof_tr': [
        "33000000",
        "33300000",
        "22330000",
        "22233000",
        "22223300",
        "22222330",
        "32222233",
        "23222223",
    ],
    'wall': [
        "33333333",
        "31111113",
        "31111113",
        "31111113",
        "31111113",
        "31111113",
        "31111113",
        "33333333",
    ],
    'wall_door_l': [
        "33333333",
        "31100003",
        "31000003",
        "31000003",
        "31000003",
        "31000003",
        "31000003",
        "33000003",
    ],
    'wall_door_r': [
        "33333333",
        "30000113",
        "30000013",
        "30000013",
        "30000013",
        "30000013",
        "30000013",
        "30000033",
    ],
    'door': [
        "33333333",
        "30000003",
        "30000003",
        "30222203",
        "30222203",
        "30202203",
        "30222203",
        "33333333",
    ],
    'window': [
        "33333333",
        "30222203",
        "32222223",
        "32222223",
        "32222223",
        "32222223",
        "30222203",
        "33333333",
    ],
    # interiores
    'floor': [
        "11111111",
        "11111111",
        "10111111",
        "11111111",
        "11111101",
        "11111111",
        "10111111",
        "11111111",
    ],
    'rug': [
        "23232323",
        "32323232",
        "22332233",
        "33223322",
        "22332233",
        "33223322",
        "32323232",
        "23232323",
    ],
    'wall_in': [
        "33333333",
        "31313131",
        "33333333",
        "13131313",
        "33333333",
        "31313131",
        "33333333",
        "13131313",
    ],
    'bed_top': [
        "33333333",
        "31222213",
        "31222213",
        "31222213",
        "31111113",
        "30000003",
        "30222203",
        "30222203",
    ],
    'bed_bot': [
        "30222203",
        "30222203",
        "30222203",
        "30222203",
        "30222203",
        "30222203",
        "30000003",
        "33333333",
    ],
    'tv': [
        "33333333",
        "32222223",
        "32111123",
        "32122123",
        "32122123",
        "32111123",
        "32222223",
        "33333333",
    ],
    'shelf': [
        "33333333",
        "30303030",
        "33333333",
        "30303030",
        "33333333",
        "30303030",
        "33333333",
        "33333333",
    ],
    'counter': [
        "00000000",
        "03333330",
        "32222223",
        "32222223",
        "33333333",
        "31111113",
        "31111113",
        "33333333",
    ],
    'crate': [
        "03333330",
        "32111223",
        "31212113",
        "31121113",
        "32111223",
        "33333333",
        "03222230",
        "00333300",
    ],
    'stairs': [
        "33333333",
        "20000000",
        "33222222",
        "20000000",
        "33222222",
        "20000000",
        "33222222",
        "20000000",
    ],
    'cave': [
        "22222222",
        "23222232",
        "22323223",
        "32232232",
        "22322232",
        "23223223",
        "22322322",
        "22232232",
    ],
    'cave_floor': [
        "22222222",
        "22122212",
        "22212222",
        "21222222",
        "22222122",
        "12222221",
        "22212222",
        "22122212",
    ],
    'glow_moss': [
        "10110110",
        "11211211",
        "22122122",
        "23222322",
        "22222222",
        "12211221",
        "11122111",
        "10110110",
    ],
    'crystal': [
        "00033000",
        "00322300",
        "03211230",
        "32111123",
        "03211230",
        "00322300",
        "00033000",
        "00000000",
    ],
    'stone_plaque': [
        "00000000",
        "03333330",
        "03222230",
        "03233230",
        "03222230",
        "03333330",
        "00333300",
        "00000000",
    ],
    'cave_entry': [
        "33333333",
        "34444443",
        "44222244",
        "42222224",
        "42200224",
        "42000024",
        "40000004",
        "40000004",
    ],
    'table': [
        "00000000",
        "03333330",
        "03222230",
        "03222230",
        "03222230",
        "03333330",
        "00300300",
        "00300300",
    ],
    'chair': [
        "00000000",
        "00333300",
        "00322300",
        "00322300",
        "00333300",
        "00033000",
        "00033000",
        "00333300",
    ],
}

def _upgrade_embedded_tiles_to_gb_plus():
    """Older hand-authored tiles used 3 as the darkest tone.

    GB+ reserves 3 for shadow and 4 for line art, so promote embedded tile ink
    3 to 4 before generated tile assets are loaded.
    """
    for name, tile in list(T.items()):
        T[name] = [row.replace('3', '4') for row in tile]

_upgrade_embedded_tiles_to_gb_plus()

# ============================================================
# 4. SPRITE DEL JUGADOR · 16x16, 4 direcciones, 2 frames
# ============================================================
def _sp(s):
    """Convierte ASCII art en matriz de paleta. ' '/0=transparente."""
    legend = {' ': 0, '.': INK_LIGHT, 'o': INK_MID,
              '+': INK_SHADOW, '#': INK_DARK, 'x': 0}
    out = []
    for line in s.strip("\n").split("\n"):
        out.append([legend.get(c, 0) for c in line])
    return out

# Protagonista RPG-GB original: cabeza grande, gorra/visera clara,
# ojos simples y cuerpo compacto. La lectura busca el acabado de sprite
# portátil clásico sin copiar diseños concretos.
#   `#` = ink darkest → contornos, ojos, pelo, botas
#   `o` = ink medium  → gorra, chaqueta, pantalón
#   `.` = ink light   → cara, manos y camiseta
PLAYER = {
    ('down', 0): _sp("""
xxxx########xxxx
xxx#oooooooo#xxx
xx##oooooooo##xx
xx#ooo####ooo#xx
x##..........##x
x#...#..#.....#x
x#.....##.....#x
xx##..##..##xxxx
xxx##########xxx
xx##oo####oo##xx
x##..######..##x
x#...#....#...#x
x#oo########oo#x
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
"""),
    ('down', 1): _sp("""
xxxx########xxxx
xxx#oooooooo#xxx
xx##oooooooo##xx
xx#ooo####ooo#xx
x##..........##x
x#...#..#.....#x
x#.....##.....#x
xx##..##..##xxxx
xxx##########xxx
xx##oo####oo##xx
x##..######..##x
x#...#....#...#x
x#oo########oo#x
xxxx##xxxx##xxxx
xxxxx##xx##xxxxx
xxxx####xx####xx
"""),
    ('up', 0): _sp("""
xxxx########xxxx
xxx#oooooooo#xxx
xx##oooooooo##xx
xx#oooooooooo#xx
x##oo######oo##x
x#oooooooooooo#x
x#oooo####oooo#x
xx############xx
xxx##########xxx
xx##oo####oo##xx
x##oo#....#oo##x
x#ooo#....#ooo#x
x#oo########oo#x
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
"""),
    ('up', 1): _sp("""
xxxx########xxxx
xxx#oooooooo#xxx
xx##oooooooo##xx
xx#oooooooooo#xx
x##oo######oo##x
x#oooooooooooo#x
x#oooo####oooo#x
xx############xx
xxx##########xxx
xx##oo####oo##xx
x##oo#....#oo##x
x#ooo#....#ooo#x
x#oo########oo#x
xxxx##xxxx##xxxx
xxxxx##xx##xxxxx
xxxx####xx####xx
"""),
    ('left', 0): _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xx####oooo##xxxx
x#...###oo#xxxxx
x#....##oo##xxxx
x#..#..#ooo#xxxx
xx#....####xxxxx
xxx########xxxxx
xxxx##oo##xxxxxx
xxx###..###xxxxx
xxx#oo####xxxxxx
xxx#oo####xxxxxx
xxxx######xxxxxx
xxx##xx##xxxxxxx
xx####x####xxxxx
"""),
    ('left', 1): _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xx####oooo##xxxx
x#...###oo#xxxxx
x#....##oo##xxxx
x#..#..#ooo#xxxx
xx#....####xxxxx
xxx########xxxxx
xxxx##oo##xxxxxx
xxx###..###xxxxx
xxx#oo####xxxxxx
xxx#oo####xxxxxx
xxxx######xxxxxx
xxxx##x##xxxxxxx
xxx####x####xxxx
"""),
    ('right', 0): _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xxxx##oooo####xx
xxxxx#oo###...#x
xxxx##oo##....#x
xxxx#ooo#..#..#x
xxxxx####....#xx
xxxxx########xxx
xxxxxx##oo##xxxx
xxxxx###..###xxx
xxxxxx####oo#xxx
xxxxxx####oo#xxx
xxxxxx######xxxx
xxxxxxx##xx##xxx
xxxxx####x####xx
"""),
    ('right', 1): _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xxxx##oooo####xx
xxxxx#oo###...#x
xxxx##oo##....#x
xxxx#ooo#..#..#x
xxxxx####....#xx
xxxxx########xxx
xxxxxx##oo##xxxx
xxxxx###..###xxx
xxxxxx####oo#xxx
xxxxxx####oo#xxx
xxxxxx######xxxx
xxxxxxx##x##xxxx
xxxx####x####xxx
"""),
}

# --- NPCs con identidad visual distinta ---
# Convención de colores compartida con PLAYER:
#   `#` = ink darkest (contornos / ropa oscura / detalles)
#   `o` = ink medium  (pelo, piel, cuerpo medio)
#   `.` = ink light   (ropa clara, pelo cano, bata blanca)

# Vecino generico · pelo redondeado, chaleco oscuro y postura compacta.
NPC_STATIC = _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xxx#........#xxx
xx##..#..#..##xx
xx#....##....#xx
xxx##....##xxxxx
xx############xx
xx##oo####oo##xx
x##..#....#..##x
x#...######...#x
x#oo########oo#x
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")

# Profesor ARCON · pelo cano, gafas y bata clara.
NPC_PROF = _sp("""
xxxx..####..xxxx
xxx.########.xxx
xx##........##xx
xx#..#....#..#xx
xx#...####...#xx
xxx##....##xxxxx
xx############xx
x##..........##x
x#..##....##..#x
x#..#......#..#x
x#..#......#..#x
x##..........##x
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")

# Rival · variante de entrenador con gorra ladeada y chaqueta marcada.
NPC_RIVAL = _sp("""
xxxxxx######xxxx
xxxx#oooooo##xxx
xxx##oooooo###xx
xx#ooo####ooo#xx
x##..........##x
x#..##..#.....#x
x#.....###....#x
xx##..##..##xxxx
xxx##########xxx
xx##oo####oo##xx
x##oo######oo##x
x#oo#....#oooo#x
x#oo########oo#x
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")

# Lider HELIA · sombrero ancho, tunica y silueta de entrenadora.
NPC_LEADER = _sp("""
xx############xx
x#oooooooooooo#x
xx###oooooo###xx
xxx#........#xxx
xx##..#..#..##xx
xx#....##....#xx
xxx##....##xxxxx
xx############xx
x##..oooooo..##x
x#...######...#x
x#..#oooooo#..#x
x#oo########oo#x
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")

# Madre · moño alto, vestido redondeado y manos claras.
NPC_MOM = _sp("""
xxxxxxx##xxxxxxx
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx#........#xxx
xx##..#..#..##xx
xx#....##....#xx
xxx##....##xxxxx
xx############xx
x##oo......oo##x
x#oo........oo#x
x#ooo......ooo#x
x#ooo######ooo#x
xx############xx
xxx###....###xxx
xxx###....###xxx
xx####xxxx####xx
""")

# Tendero · gorra plana y delantal cuadrado.
NPC_SHOP = _sp("""
xxx############x
xx#oooooooooo#xx
xxx##########xxx
xxx#........#xxx
xx##..#..#..##xx
xx#....##....#xx
xxx##....##xxxxx
xx############xx
x##..........##x
x#..########..#x
x#..#oooooo#..#x
x#..#oooooo#..#x
x##..........##x
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")

# Minero MAURO · casco con lampara frontal y ropa pesada.
NPC_MINER = _sp("""
xxxxx######xxxxx
xxxx##....##xxxx
xxx##########xxx
xx##oooooooo##xx
xxx#........#xxx
xx##..#..#..##xx
xx#....##....#xx
xx###....###xxxx
xx############xx
x##oo######oo##x
x#oo#....#ooo#xx
x#oo######oo##xx
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")

def _flip_sprite(sprite):
    return [list(reversed(row)) for row in sprite]

# Vistas laterales/traseras para que cada NPC mantenga identidad cuando gira.
NPC_STATIC_UP = _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xxx#oooooooo#xxx
xx##oo####oo##xx
xx#oooooooooo#xx
xxx##oooo##xxxxx
xx############xx
xx##oo####oo##xx
x##..#....#..##x
x#...######...#x
x#oo########oo#x
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")
NPC_STATIC_LEFT = _sp("""
xxxxxx####xxxxxx
xxxxx#oooo#xxxxx
xxxx##oooo##xxxx
xxx##..###xxxxxx
xx#....##xxxxxxx
xx#..#..#xxxxxxx
xx#....##xxxxxxx
xxx######xxxxxxx
xxxx##oo#xxxxxxx
xxx##..##xxxxxxx
xxx#...#xxxxxxxx
xxx#oo##xxxxxxxx
xxxx####xxxxxxxx
xxx##x##xxxxxxxx
xxx##x##xxxxxxxx
xx#######xxxxxxx
""")

NPC_PROF_UP = _sp("""
xxxx..####..xxxx
xxx.########.xxx
xx##........##xx
xx#..........#xx
xx#...####...#xx
xxx##....##xxxxx
xx############xx
x##..........##x
x#..##....##..#x
x#..#......#..#x
x#..#......#..#x
x##..........##x
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")
NPC_PROF_LEFT = _sp("""
xxxxx..###xxxxxx
xxxx.#####xxxxxx
xxx##....##xxxxx
xx#...#...#xxxxx
xx#....###xxxxxx
xxx##..##xxxxxxx
xx########xxxxxx
x##.....##xxxxxx
x#..##...#xxxxxx
x#..#....#xxxxxx
x#..#....#xxxxxx
x##.....##xxxxxx
xx########xxxxxx
xxx##x##xxxxxxxx
xxx##x##xxxxxxxx
xx#######xxxxxxx
""")

NPC_RIVAL_UP = _sp("""
xxxxxx######xxxx
xxxx#oooooo##xxx
xxx##oooooo###xx
xx#oooooooooo#xx
x##oo######oo##x
x#oooooooooooo#x
x#oooo####oooo#x
xx############xx
xxx##########xxx
xx##oo####oo##xx
x##oo#....#oo##x
x#ooo#....#ooo#x
x#oo########oo#x
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")
NPC_RIVAL_LEFT = _sp("""
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx##oooooo##xxx
xx####oooo##xxxx
x#...###oo#xxxxx
x#....##oo##xxxx
x#..##.#ooo#xxxx
xx#....####xxxxx
xxx########xxxxx
xxxx##oo##xxxxxx
xxx###..###xxxxx
xxx#oo####xxxxxx
xxx#oo####xxxxxx
xxxx######xxxxxx
xxx##xx##xxxxxxx
xx####x####xxxxx
""")

NPC_LEADER_UP = _sp("""
xx############xx
x#oooooooooooo#x
xx###oooooo###xx
xxx#oooooooo#xxx
xx##oo####oo##xx
xx#oooooooooo#xx
xxx##oooo##xxxxx
xx############xx
x##..oooooo..##x
x#...######...#x
x#..#oooooo#..#x
x#oo########oo#x
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")
NPC_LEADER_LEFT = _sp("""
xxx###########xx
xx#ooooooooo#xxx
xxx####ooo##xxxx
xx#...##oo#xxxxx
xx#....##o##xxxx
xx#..#..#oo#xxxx
xxx#....###xxxxx
xx########xxxxxx
x##..ooo##xxxxxx
x#...###.#xxxxxx
x#..#ooo##xxxxxx
x#oo#####xxxxxxx
xx######xxxxxxxx
xxx##x##xxxxxxxx
xxx##x##xxxxxxxx
xx#######xxxxxxx
""")

NPC_MOM_UP = _sp("""
xxxxxxx##xxxxxxx
xxxxx######xxxxx
xxxx#oooooo#xxxx
xxx#oooooooo#xxx
xx##oo####oo##xx
xx#oooooooooo#xx
xxx##oooo##xxxxx
xx############xx
x##oo......oo##x
x#oo........oo#x
x#ooo......ooo#x
x#ooo######ooo#x
xx############xx
xxx###....###xxx
xxx###....###xxx
xx####xxxx####xx
""")
NPC_MOM_LEFT = _sp("""
xxxxxxx##xxxxxxx
xxxxx#####xxxxxx
xxxx#oooo##xxxxx
xxx#....#xxxxxxx
xx##..#..#xxxxxx
xx#....##xxxxxxx
xxx##..#xxxxxxxx
xx########xxxxxx
x##oo...##xxxxxx
x#oo.....#xxxxxx
x#ooo....#xxxxxx
x#ooo###.#xxxxxx
xx#######xxxxxxx
xxx###.##xxxxxxx
xxx###x##xxxxxxx
xx#######xxxxxxx
""")

NPC_SHOP_UP = _sp("""
xxx############x
xx#oooooooooo#xx
xxx##########xxx
xxx#oooooooo#xxx
xx##oo####oo##xx
xx#oooooooooo#xx
xxx##oooo##xxxxx
xx############xx
x##..........##x
x#..########..#x
x#..#oooooo#..#x
x#..#oooooo#..#x
x##..........##x
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")
NPC_SHOP_LEFT = _sp("""
xxx#########xxxx
xx#oooooooo#xxxx
xxx########xxxxx
xxx#....##xxxxxx
xx##..#..#xxxxxx
xx#....##xxxxxxx
xxx##..#xxxxxxxx
xx########xxxxxx
x##.....##xxxxxx
x#..###..#xxxxxx
x#..#oo..#xxxxxx
x#..#oo..#xxxxxx
x##.....##xxxxxx
xxx##x##xxxxxxxx
xxx##x##xxxxxxxx
xx#######xxxxxxx
""")

NPC_MINER_UP = _sp("""
xxxxx######xxxxx
xxxx##....##xxxx
xxx##########xxx
xx##oooooooo##xx
xxx#oooooooo#xxx
xx##oo####oo##xx
xx#oooooooooo#xx
xx###oooo###xxxx
xx############xx
x##oo######oo##x
x#oo#....#ooo#xx
x#oo######oo##xx
xx############xx
xxx##xxxxxx##xxx
xxx##xxxxxx##xxx
xx####xxxx####xx
""")
NPC_MINER_LEFT = _sp("""
xxxxx######xxxxx
xxxx##....#xxxxx
xxx########xxxxx
xx##oooo##xxxxxx
xxx#....#xxxxxxx
xx##..#..#xxxxxx
xx#....##xxxxxxx
xx###..#xxxxxxxx
xx########xxxxxx
x##oo####xxxxxxx
x#oo#...#xxxxxxx
x#oo####xxxxxxxx
xx#######xxxxxxx
xxx##x##xxxxxxxx
xxx##x##xxxxxxxx
xx#######xxxxxxx
""")

NPC_SPRITES = {
    'static': {
        'down': NPC_STATIC, 'up': NPC_STATIC_UP,
        'left': NPC_STATIC_LEFT, 'right': _flip_sprite(NPC_STATIC_LEFT),
    },
    'prof': {
        'down': NPC_PROF, 'up': NPC_PROF_UP,
        'left': NPC_PROF_LEFT, 'right': _flip_sprite(NPC_PROF_LEFT),
    },
    'rival': {
        'down': NPC_RIVAL, 'up': NPC_RIVAL_UP,
        'left': NPC_RIVAL_LEFT, 'right': _flip_sprite(NPC_RIVAL_LEFT),
    },
    'leader': {
        'down': NPC_LEADER, 'up': NPC_LEADER_UP,
        'left': NPC_LEADER_LEFT, 'right': _flip_sprite(NPC_LEADER_LEFT),
    },
    'mom': {
        'down': NPC_MOM, 'up': NPC_MOM_UP,
        'left': NPC_MOM_LEFT, 'right': _flip_sprite(NPC_MOM_LEFT),
    },
    'shop': {
        'down': NPC_SHOP, 'up': NPC_SHOP_UP,
        'left': NPC_SHOP_LEFT, 'right': _flip_sprite(NPC_SHOP_LEFT),
    },
    'miner': {
        'down': NPC_MINER, 'up': NPC_MINER_UP,
        'left': NPC_MINER_LEFT, 'right': _flip_sprite(NPC_MINER_LEFT),
    },
}

def npc_sprite(sprite_id, facing='down'):
    poses = NPC_SPRITES.get(sprite_id, NPC_SPRITES['static'])
    return poses.get(facing, poses['down'])

# ============================================================
# 5. CRIATURAS · sprites originales de fallback
# ============================================================
# FLAMUR · salamandra ígnea. Cuerpo compacto con llama al costado.
FLAMUR_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxx###xxxxxxxxxxxxxxxxxxx
xxxxxxxxx##.#xxxxxxxxxxxxxxx###x
xxxxxxxx##..##xxxxxxxxxxxxx##.#x
xxxxxxx##....#######xxxxxx##..#x
xxxxxx##...##.......##xxx##..##x
xxxxxx#...#...........#x##...#xx
xxxxxx####.............##....#xx
xxxxxxxx#...............##...#xx
xxxxxxxx#...............##..####
xxxxxxx#....#.......#....##.#x#.
xxxxxxx#....##......##...##.###.
xxxxxxx#..oo..........oo.#####..
xxxxxxx#.oooo........oooo#xxx#..
xxxxxxxx#oooo........ooooxxxx#..
xxxxxxxx#.oo..........oo#xxx##..
xxxxxxxxx##...########.#xxxx#...
xxxxxxxxxx#####..o.####xxxxx#...
xxxxxx###xx##.....ooo.###xxx##..
xxxxx##.#x#.......oooo#.#######.
xxxx##..###.#########o#...###o##
xx###...##.........ooo######oooo
x##......#..........oo###..#oooo
x#.......#..........oo#....##oo#
x#######.##........ooo#.....#oo#
xxxxxxx####........ooo#.....#o##
xxxxxxxxxx#####...oo###.....###x
xxxxxxxxxx#...#...o.#.#.....##xx
xxxxxxxxxx#...#######.###...#xxx
xxxxxxxxxx#...#xxxxx#...##.##xxx
xxxxxxxxxx#####xxxxx########xxxx
""")

FLAMUR_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxx###xxxxxxxxxxxxxxxxxxx
xxxxxxxxx##.#xxxxxxxxxxxxxx###xx
xxxxxxxxx#..##xxxxxxxxxxxx##.#xx
xxxxxxxx##...#######xxxxx##..#xx
xxxxxxx##..###.....###xx##..##xx
xxxxxxx#..##....#....####...#xxx
xxxxxxx####.....#.....##....#xxx
xxxxxxxxx#......#......##...#xxx
xxxxxxxx#.......#.......#..##x##
xxxxxxxx#.......#.......##.#xx#.
xxxxxxxx#.......#.......##.#x##.
xxxxxxxx#.......#.......####x#..
xxxxxxxxx#......#......#xxxxx#..
xxxxxxxxx##.....#.....##xxxxx#..
xxxxxxxxoooooooo#ooooooooxxx##..
xxxxxxxxoooooooo#ooooooooxxx#...
xxxxxxxxxooooooo#oooooooxxxx#...
xxxxxx###ooooooo#ooooo###xxx##..
xxxxx##.#ooooooo#ooooo#.###x###.
xxxx##..#.oooooo#ooooo#...###o##
xx###...##oooooo#ooooo#.####oooo
x##......#oooooo#ooooo###..#oooo
x#.......#.ooooo#ooooo#....##oo#
x#######.#.ooooo#ooooo#.....#oo#
xxxxxxx###.ooooo#ooooo#.....#o##
xxxxxxxxx######o#ooo###.....###x
xxxxxxxxxx#...#ooooo#.#.....##xx
xxxxxxxxxx#...#######.###...#xxx
xxxxxxxxxx#...#xxxxx#...##.##xxx
xxxxxxxxxx#####xxxxx########xxxx
""")

# ONDÍN · gota de agua con cara y aletas laterales
ONDIN_FRONT = _sp("""
xxxxxxxxxxxxxxx###xxxxxxxxxxxxxx
xxxxxxxxxxxxxx##.##xxxxxxxxxxxxx
xxxxxxxxxxxxx##...##xxxxxxxxxxxx
xxxxxxxxxxxx##.....##xxxxxxxxxxx
xxxxxxxxxxx##.#####.##xxxxxxxxxx
xxxxxxxxxxx###.....###xxxxxxxxxx
xxxxxxxxxxx#.........#xxxxxxxxxx
###xxxxxxx#...........#xxxxxxx##
#.###xxxx##...........##xxxx###.
#o..####x#.............#x####..o
#oo....###.............###....oo
#oo......#..#.......#..#......oo
x#oo.....##.#######.####.....oo#
x#ooo....#####.....#####....ooo#
x#ooo....###.........###....ooo#
x#ooo.....#...........#.....ooo#
x##o......#.......o...#......o##
xx#o......#.......ooo##......o#x
xx#o#########.....o##oo######o#x
xx###xx##.........oooooo##xx###x
xxxxxxx#..........ooooooo#xxxxxx
xxxxxxx#..........ooooooo#xxxxxx
xxxxxxx#..........ooooooo#xxxxxx
xxxxxx###....#######ooooo##xxxxx
xxxxx##.##.......oooooooo.##xxxx
xxxxx#...##......oooooooo..#xxxx
xxxx##....##.....oooooooo..##xxx
xxx##......##....oooooooo...##xx
xx##........##...oooo........##x
xx#..........####o##..........#x
x##.....######xxxxx######.....##
x#.######xxxxxxxxxxxxxxx######.#
""")

ONDIN_BACK = _sp("""
xxxxxxxxxxxxxxx###xxxxxxxxxxxxxx
xxxxxxxxxxxxxx##.##xxxxxxxxxxxxx
xxxxxxxxxxxxx##...##xxxxxxxxxxxx
xxxxxxxxxxxx##.....##xxxxxxxxxxx
xxxxxxxxxxx##.#####.##xxxxxxxxxx
xxxxxxxxxxx###..#..###xxxxxxxxxx
xxxxxxxxxxx#....#....#xxxxxxxxxx
###xxxxxxx#.....#.....#xxxxxxx##
#.###xxxx##.#########.##xxxx###.
#...####x#......#......#x####...
#......###......#......###......
##.......#......#......#.......#
x#.......#oooooo#oooooo#.......#
x#.......#oooooo#oooooo#.......#
x#.......#oooooo#oooooo#.......#
x#........oooooo#oooooo........#
x##.......oooooo#oooooo.......##
xx#.......#ooooo#ooooo#.......#x
xx#.#######ooooo#ooooo#######.#x
xx###xx#...ooooo#ooooo...#xx###x
xxxxxxx#...ooooo#ooooo...#xxxxxx
xxxxxxx#...ooooo#ooooo...#xxxxxx
xxxxxxx#...ooooo#ooooo...#xxxxxx
xxxxxx###..ooooo#ooooo..###xxxxx
xxxxx##.##.ooooo#ooooo.##.##xxxx
xxxxx#...##.oooo#oooo.##...#xxxx
xxxx##....##oooo#oooo##....##xxx
xxx##......#oooo#oooo#......##xx
xx##........oooo#oooo........##x
xx#.........ooooooooo.........#x
x##.....######xxxxx######.....##
x#.######xxxxxxxxxxxxxxx######.#
""")

# RATÍN · roedor con orejas grandes y cola larga al costado
RATIN_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxx###xxxxxxxxxxxxx###xxxxxx
xxxxxx#...#xxxxxxxxxxx#...#xxxxx
xxxxx#.....#xxxxxxxxx#.....#xxxx
xxxx#..oo...#xxxxxxx#...oo..#xxx
xxxx#.oooo..#########..oooo.#xxx
xxxx#oooooo##.......##oooooo#xxx
xxxx#oooooo...........oooooo#xxx
xxxxx#oooo.............oooo#xxxx
xxxxxx#oo...............oo#xxxxx
xxxxxxx#.................#xxxxxx
xxxxxxx#....#.......#....#xxxxxx
xxxxxxx#....##......##...#xxxxxx
xxxxxxx#.................#xxxxxx
x##xxxx#.....#######.....#xxxx##
xxx###xx#.###...#...###.#xx###xx
xxxxxx##x##......o....##x##xxxxx
xxxxxxxx#.#......oooo#..#xxxxxxx
xxxxxxx#...##....oo##oo..#xxxxxx
xxxxx###.........oooooooo###xxxx
x####x#..........ooooooooo#x####
xxxxxx#..........ooooooooo#xxxxx
xxxxxx#...........oooooooo#xxxxx
xxxxxx##..........ooooooo##xxxxx
xxxxxxx#..........ooooooo####xx#
xxxxxxxx#.........oooooooxxx####
xxxxxxxx######....oooooooxxxx###
xxxxxxxx#....#....oooooooxxxx##x
xxxxxxxx#....#####o#....#xxx###x
xxxxxxxx#....#xxxxx#....#xx###xx
xxxxxxxx######xxxxx######xxx#xxx
""")

RATIN_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxx###xxxxxxxxxxxxx###xxxxxx
xxxxxx#...#xxxxxxxxxxx#...#xxxxx
xxxxx#.....#xxxxxxxxx#.....#xxxx
xxxx#.......#xxxxxxx#.......#xxx
xxxx#.......#########.......#xxx
xxxx#......##.......##......#xxx
xxxx#.....#.#########.#.....#xxx
xxxxx#...#.............#...#xxxx
xxxxxx#.#...............#.#xxxxx
xxxxxxx#.................#xxxxxx
xxxxxxx#.................#xxxxxx
xxxxxxx#.................#xxxxxx
xxxxxxx#.................#xxxxxx
xxxxxxx#ooooooooooooooooo#xxxxxx
xxxxxxxxoooooooooooooooooxxxxxxx
xxxxxxxxoooooooooooooooooxxxxxxx
xxxxxxxxoooooooooooooooooxxxxxxx
xxxxxxx#.ooooooooooooooo.#xxxxxx
xxxxxx##.ooooooooooooooo.##xxxxx
xxxxxx#..ooooooooooooooo..#xxxxx
xxxxxx#..ooooooooooooooo..#xxxxx
xxxxxx#..ooooooooooooooo..#xxxxx
xxxxxx##.ooooooooooooooo.##xxxxx
xxxxxxx#..ooooooooooooo..####xx#
xxxxxxxx#.ooooooooooooo.#xxx####
xxxxxxxx##ooooooooooooo##xxxx###
xxxxxxxx#.ooooooooooooo.#xxxx##x
xxxxxxxx#....#######....#xxx###x
xxxxxxxx#....#xxxxx#....#xx###xx
xxxxxxxx######xxxxx######xxx#xxx
""")

# FRONDÍ · brote vegetal con dos hojas arriba
FRONDI_FRONT = _sp("""
xxxxx###xxxx#ooooooo#xxxx###xxxx
xxxxx#.##xxx##ooooo##xxx##.#xxxx
xxxxx#..##xxx#ooooo#xxx##..#xxxx
xxxxx#...##xx##ooo##xx##...#xxxx
xxxxx#....###x#ooo#x###....#xxxx
xxxxx#......####o####......#xxxx
xxxx##.......#######.......##xxx
xxxx#.........#####.........#xxx
xxxx#.......##.....##.......#xxx
xxxx#...ooooooooooooooooo...#xxx
xxxx#...ooooooooooooooooo...#xxx
xxxx#....ooooooooooooooo....#xxx
xxxx#...#ooooooooooooooo#...#xxx
xxxx#####.oo#.oooooo#.o.#####xxx
xxxxxxx##.oo##oooooo##o.##xxxxxx
xxxxxxxx#..ooooooooooo..#xxxxxxx
xxxxxxxx#..ooooooooooo..#xxxxxxx
xxxxxxxx##.............##xxxxxxx
xxxxxxxxx##..........#.#xxxxxxxx
xxxxxxxxxx###......##.#xxxxxxxxx
xxxxxxx##########o########xxxxxx
xxxxxx##.##......ooo..##.##xxxxx
xxxxxx#...#######oooooo...#xxxxx
xxxxx##...##.....oooooo...##xxxx
xxxx##.....#.....oooooo....##xxx
xxxx#......##....oooooo.....#xxx
xxx##.......#....oooooo.....##xx
xx##........##...oooooo......##x
xx#..........#...oooooo.......#x
x##.....######...oooooo##.....##
x#.######x#############x######.#
x###xxxxxxxxxxxxxxxxxxxxxxxxx###
""")

FRONDI_BACK = _sp("""
xxxxx###xxxx#ooooooo#xxxx###xxxx
xxxxx#.##xxx##ooooo##xxx##.#xxxx
xxxxx#..##xxx#ooooo#xxx##..#xxxx
xxxxx#...##xx##ooo##xx##...#xxxx
xxxxx#....###x#ooo#x###....#xxxx
xxxxx#......####o####......#xxxx
xxxx##.......#######.......##xxx
xxxx#.........#####.........#xxx
xxxx#.......##..#..##.......#xxx
xxxx#....ooooooo#ooooooo....#xxx
xxxx#....ooooooo#ooooooo....#xxx
xxxx#....ooooooo#ooooooo....#xxx
xxxx#...#ooooooo#ooooooo#...#xxx
xxxx#####ooooooo#ooooooo#####xxx
xxxxxxx##ooooooo#ooooooo##xxxxxx
xxxxxxxx#.oooooo#oooooo.#xxxxxxx
xxxxxxxx#.oooooo#oooooo.#xxxxxxx
xxxxxxxx##oooooo#oooooo##xxxxxxx
xxxxxxxxx#oooooo#oooooo#xxxxxxxx
xxxxxxxxxxoooooo#ooooooxxxxxxxxx
xxxxxxx###oooooo#oooooo###xxxxxx
xxxxxx##.#oooooo#oooooo#.##xxxxx
xxxxxx#...oo#########oo...#xxxxx
xxxxx##...oooooo#oooooo...##xxxx
xxxx##....oooooo#oooooo....##xxx
xxxx#......ooooo#ooooo......#xxx
xxx##......ooooo#ooooo......##xx
xx##.......ooooo#ooooo.......##x
xx#........ooooo#ooooo........#x
x##.....###ooooo#ooooo###.....##
x#.######x#ooooo#ooooo#x######.#
x###xxxxxxxxxxxxxxxxxxxxxxxxx###
""")

# BRASAR · evolución de Flamur (nv16). Cuernos + cinturón oscuro + llama cola.
BRASAR_FRONT = _sp("""
xxx#.##xxxxxxxxxxxxxxxxxxx##.#xx
xxx#..##xxxxxxxxxxxxxxxxx##..#xx
xxx##..#xxxxxxxxxxxxxxxxx#..##xx
xxxx#..##xxxxxxxxxxxxxxx##..#xxx
xxxx#...##xxx#######xxx##...#xxx
xxxx#....####.......####....#xxx
xxxx##....#...........#....##xxx
xxxxx#...#.............#...#xxxx
xxxxx#..#...............#..#xxxx
xxxxx#.#.................#.#xxxx
xxxxx###..xxxx.....xxxx..###xxxx
xxxxxx##..x#.x.....x#.x..##xxxxx
xxxxxx##..x..x.....x..x..##xxx##
xxxxxxx#.ooxxx.....xxxoo.#xxxx#o
xxxxxxxxoooo.#######.ooooxxxx##o
xxxx###xoooo#.......#oooox####oo
xxx##.#xxoo...........ooxx#.##oo
xx##..###........o......###.##oo
###....#....#########o...#..#ooo
#......#.........oooooooooo##ooo
.......#.........oooooooooo#oooo
##.....##........oooooooooo#oooo
x####...#........oooooooooo####o
xxxx###.#################oo...##
xxxxx####.........oooooooo.....#
xxxxxx#...........oooooooo......
xxxxxx##..........oooooooo.....#
xxxxxxx########...oooooooo.....#
xxxxxxxx#.....#...oooooooo....##
xxxxxxxx#.....#...oooooooo....#x
xxxxxxxx#.....####o....###...##x
xxxxxxxx#######xxx##########.#xx
""")

BRASAR_BACK = _sp("""
xxx#.##xxxxxxxxxxxxxxxxxxx##.#xx
xxx#..##xxxxxxxxxxxxxxxxx##..#xx
xxx##..#xxxxxxxxxxxxxxxxx#..##xx
xxxx#..##xxxxxxxxxxxxxxx##..#xxx
xxxx#...##xxx#######xxx##...#xxx
xxxx#....####.......####....#xxx
xxxx##....#...........#....##xxx
xxxxx#...#.###########.#...#xxxx
xxxxx#..#.......#.......#..#xxxx
xxxxx#.#........#........#.#xxxx
xxxxx###........#........###xxxx
xxxxxx##........#........##xxxxx
xxxxxx##........#........##xxx##
xxxxxxx#........#........#xxxx#o
xxxxxxxooooooooo#oooooooooxxx##o
xxxx###ooooooooo#ooooooooo####oo
xxx##.#ooooooooo#ooooooooo#.##oo
xx##..##oooooooo#oooooooo##.##oo
###....#oooooooo#oooooooo#..#ooo
#......#oooooooo#oooooooo#.##ooo
.......#oooooooo#oooooooo#.#oooo
##.....#oooooooo#oooooooo###oooo
x####...#ooooooo#ooooooo#######o
xxxx###.#ooooooo#ooooooo#.....##
xxxxx####ooooooo#ooooooo.......#
xxxxxx#..ooooooo#ooooooo........
xxxxxx##.ooooooo#ooooooo.......#
xxxxxxx##ooooooo#ooooooo.......#
xxxxxxxx#.oooooo#oooooo#......##
xxxxxxxx#.oooooo#oooooo#......#x
xxxxxxxx#.ooooooooooooo###...##x
xxxxxxxx#######xxx##########.#xx
""")

# ROCÁN · criatura rocosa, cuerpo achaparrado con brazos pedregosos
ROCAN_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxx#################xxxxxxx
xxxxxxx##...............##xxxxxx
xxxxxxx#....ooooooooooo..#xxxxxx
xxxxxx##....oooooooooo...##xxxxx
xxxxxx#....ooooooooooo....#xxxxx
xxxxx##..##oooooooooo###..##xxxx
xxxx##....ooooooooooo......##xxx
xxxx#.......................#xxx
xxx##..###.............###..##xx
xxx#.###.#xxxx.....xxxx#.##..#xx
xxx###...#x#.x.....x#.x#..####xx
xx###o...#x..x.....x..x#...o##xx
x##..oo...xxxx.....xxxx...oo.###
##...ooo..#...........#..ooo...#
.....oo###################oo....
#....ooooo##.........##ooooo...#
#.....ooooo###########ooooo....#
##....oooooo.........oooooo...##
x##...ooooooo.......ooooooo...#x
xx#...oooooooo.....oooooooo..##x
xx##..ooooooooo...ooooooooo..#xx
xxx#..oooooooooo#oooooooooo.##xx
xxx##.##.......#.........##.#xxx
xxxx###........#..........###xxx
xxxxx##........##.........##xxxx
xxxxx#..........#..........#xxxx
xxxx##.........###.........##xxx
xxxx#..........#x#..........#xxx
xxx##.....######x######.....##xx
xxx#.######xxxxxxxxxxx######.#xx
""")

ROCAN_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxx#################xxxxxxx
xxxxxxx##...............##xxxxxx
xxxxxxx#...ooooooooooo...#xxxxxx
xxxxxx##...ooooooooooo...##xxxxx
xxxxxx#....ooooooooooo....#xxxxx
xxxxx##..##ooooooooooo##..##xxxx
xxxx##....ooooooooooooo....##xxx
xxxx#.....ooooooooooooo.....#xxx
xxx##..###ooooooooooooo###..##xx
xxx#.###.#ooooooooooooo#.##..#xx
xxx###...#ooooooooooooo#..####xx
xx###o...#ooooooooooooo#...o##xx
x##..oo...ooooooooooooo...oo.###
##...ooo..ooooooooooooo..ooo...#
.....oo##ooooooooooooooo##oo....
#....ooooooooooooooooooooooo...#
#.....ooooooooooooooooooooo....#
##....ooooooooooooooooooooo...##
x##...ooooooooooooooooooooo...#x
xx#...ooooooooooooooooooooo..##x
xx##..ooooooooooooooooooooo..#xx
xxx#..ooooooooooooooooooooo.##xx
xxx##.##.......ooo.......##.#xxx
xxxx###........#o.........###xxx
xxxxx##........##.........##xxxx
xxxxx#..........#..........#xxxx
xxxx##.........###.........##xxx
xxxx#..........#x#..........#xxx
xxx##.....######x######.....##xx
xxx#.######xxxxxxxxxxx######.#xx
""")

# CHISPI · respaldo embebido; el arte runtime principal viene del JSON.
CHISPI_FRONT = _sp("""
xxxxxxxxxxxxxx####xxxxxxxxxxxxxx
xxxxxxxxxxxx########xxxxxxxxxxxx
xxxxxxxxxxx##oooooo##xxxxxxxxxxx
xxxxxxxxxx##oo####oo##xxxxxxxxxx
xxxxxx#####oo#....#oo#####xxxxxx
xxxxx##...#oo#....#oo#...##xxxxx
xxxx##....#ooo####ooo#....##xxxx
xxx##.....##oooooooo##.....##xxx
xx##.......##oooooo##.......##xx
xx#..oooo...###oo###...oooo..#xx
x##.oooooo....####....oooooo.##x
x#.oooooooo...#..#...oooooooo.#x
x#.oooooo##...#..#...##oooooo.#x
xx#ooooo#..#..####..#..#ooooo#xx
xxx###oo#...##.oo.##...#oo###xxx
xxxxx##o#....#oooo#....#o##xxxxx
xxxxxxx##...#oooooo#...##xxxxxxx
xxxxxxxx#...#o#oo#o#...#xxxxxxxx
xxxxxxx##...#oooooo#...##xxxxxxx
xxxxx###....##oooo##....###xxxxx
xxxx##........####........##xxxx
xxx##.........oooo.........##xxx
xxx#..........oooo..........#xxx
xx##.....##...oooo...##.....##xx
xx#.....#..#..oooo..#..#.....#xx
x##.....#..#..oooo..#..#.....##x
x#......####..oooo..####......#x
x#............oooo............#x
xx##......##########......##xxxx
xxx###...##xxxxxxxx##...###xxxxx
xxxxx#####xxxxxxxxxx#####xxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

CHISPI_BACK = _sp("""
xxxxxxxxxxxxxx####xxxxxxxxxxxxxx
xxxxxxxxxxxx########xxxxxxxxxxxx
xxxxxxxxxxx##oooooo##xxxxxxxxxxx
xxxxxxxxxx##oooooooo##xxxxxxxxxx
xxxxxx#####oooooooooo#####xxxxxx
xxxxx##...#oooooooooo#...##xxxxx
xxxx##....#oooooooooo#....##xxxx
xxx##.....##oooooooo##.....##xxx
xx##.......##oooooo##.......##xx
xx#.........###oo###.........#xx
x##...........####...........##x
x#............#..#............#x
x#....oooo....#..#....oooo....#x
xx#..oooooo...####...oooooo..#xx
xxxx###ooooo##.oo.##ooooo###xxxx
xxxxxx##ooooo#oooo#ooooo##xxxxxx
xxxxxxxx##ooo#oooo#ooo##xxxxxxxx
xxxxxxxxx#ooo#oooo#ooo#xxxxxxxxx
xxxxxxxx##ooo#oooo#ooo##xxxxxxxx
xxxxxx###oooo##oo##oooo###xxxxxx
xxxxx##ooooooo####ooooooo##xxxxx
xxxx##oooooooooooooooooooo##xxxx
xxxx#oooooooooooooooooooooo#xxxx
xxx##ooooo##oooooooo##ooooo##xxx
xxx#ooooo#..#oooooo#..#ooooo#xxx
xx##ooooo#..#oooooo#..#ooooo##xx
xx#oooooo####oooooo####oooooo#xx
xx#oooooooooooooooooooooooooo#xx
xxx##oooooo########oooooo##xxxxx
xxx###ooo##xxxxxxxx##ooo###xxxxx
xxxxx#####xxxxxxxxxx#####xxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

# SOMBRI · respaldo embebido; el arte runtime principal viene del JSON.
SOMBRI_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxx#####xxxxxxxxxxxxxxx
xxxxxxxxxx###...###xxxxxxxxxxxxx
xxxxxxxxx##.......##xxxxxxxxxxxx
xxxxxxxx##..oooo...##xxxxxxxxxxx
xxxxxxx##.oooooooo..##xxxxxxxxxx
xxxxxx##.oooo####oo..##xxxxxxxxx
xxxxx##.oooo#....#oo..##xxxxxxxx
xxxx##..ooo#.#..#.#oo..##xxxxxxx
xxx##...ooo#......#oo...##xxxxxx
xxx#....oooo#.##.#oooo...#xxxxxx
xx##.....oooo####oooo....##xxxxx
xx#..##....oooooooo....##.#xxxxx
x##.#..#....oooooo....#..###xxxx
x#..#..##....oooo....##..#.##xxx
x#..#######........#######..#xxx
x#....oooo##########oooo....#xxx
xx#...oooooooooooooooooo...##xxx
xx##..ooooo########ooooo..##xxxx
xxx#...ooo#........#ooo...#xxxxx
xxx##....#..oooooo..#....##xxxxx
xxxx##...#..oooooo..#...##xxxxxx
xxxxx#...##..oooo..##...#xxxxxxx
xxxx##....##########....##xxxxxx
xxx##......#....#......##xxxxxxx
xx##.......#....#.......##xxxxxx
xx#........##..##........#xxxxxx
x##.....####....####.....##xxxxx
x#...####xxxxxxxxxx####...#xxxxx
x####xxxxxxxxxxxxxxxxx####xxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

SOMBRI_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxx#####xxxxxxxxxxxxxx
xxxxxxxxxxx#########xxxxxxxxxxxx
xxxxxxxxx###ooooooo###xxxxxxxxxx
xxxxxxxx##ooooooooooo##xxxxxxxxx
xxxxxxx##ooooooooooooo##xxxxxxxx
xxxxxx##ooooo#####ooooo##xxxxxxx
xxxxx##oooo###...###oooo##xxxxxx
xxxx##oooo##.......##oooo##xxxxx
xxx##oooo##.........##oooo##xxxx
xx##oooo##...........##oooo##xxx
xx#oooo##....####.....##oooo#xxx
x##ooo##....#....#.....##ooo##xx
x#oooo#.....#....#......#oooo#xx
x#oooo#.....######......#oooo#xx
x#oooo##...............##oooo#xx
xx#oooo##.............##oooo#xxx
xx##oooo###############oooo##xxx
xxx#ooooooooooooooooooooooo#xxxx
xxx##ooooooooooooooooooooo##xxxx
xxxx##oooooo########ooooo##xxxxx
xxxxx#ooooo#........#oooo#xxxxxx
xxxxx##ooo#..oooooo..#oo##xxxxxx
xxxxxx#ooo#..oooooo..#oo#xxxxxxx
xxxxx##ooo##..oooo..##oo##xxxxxx
xxxx##ooooo##########oooo##xxxxx
xxx##ooooooooooooooooooooo##xxxx
xx##oooo###xxxxxxxx###oooo##xxxx
x##oo####xxxxxxxxxxxx####oo##xxx
x####xxxxxxxxxxxxxxxxxxxx####xxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

def _scale_sprite_to_box(sprite, box_w, box_h, scale=2):
    scaled = []
    for row in sprite:
        expanded = []
        for v in row:
            expanded.extend([v] * scale)
        for _ in range(scale):
            scaled.append(expanded[:])
    src_h = len(scaled)
    src_w = len(scaled[0]) if src_h else 0
    x0 = max(0, (src_w - box_w) // 2)
    y0 = max(0, (src_h - box_h) // 2)
    out = []
    for y in range(box_h):
        sy = y0 + y
        if sy >= src_h:
            out.append([0] * box_w)
            continue
        row = scaled[sy][x0:x0 + box_w]
        if len(row) < box_w:
            row = row + [0] * (box_w - len(row))
        out.append(row)
    return out

CHISPI_FRONT = _scale_sprite_to_box(CHISPI_FRONT, FRONT_BATTLE_BOX, FRONT_BATTLE_BOX)
CHISPI_BACK = _scale_sprite_to_box(CHISPI_BACK, BACK_BATTLE_BOX, BACK_BATTLE_BOX)
SOMBRI_FRONT = _scale_sprite_to_box(SOMBRI_FRONT, FRONT_BATTLE_BOX, FRONT_BATTLE_BOX)
SOMBRI_BACK = _scale_sprite_to_box(SOMBRI_BACK, BACK_BATTLE_BOX, BACK_BATTLE_BOX)

CREATURE_SPRITES = {
    'flamur': {'front': FLAMUR_FRONT, 'back': FLAMUR_BACK},
    'ondin':  {'front': ONDIN_FRONT,  'back': ONDIN_BACK},
    'ratin':  {'front': RATIN_FRONT,  'back': RATIN_BACK},
    'frondi': {'front': FRONDI_FRONT, 'back': FRONDI_BACK},
    'brasar': {'front': BRASAR_FRONT, 'back': BRASAR_BACK},
    'rocan':  {'front': ROCAN_FRONT,  'back': ROCAN_BACK},
    'muspi':  {'front': CHISPI_FRONT, 'back': CHISPI_BACK},
    'nimbri': {'front': SOMBRI_FRONT, 'back': SOMBRI_BACK},
}

def _rows_to_sprite(rows):
    return [[int(c) for c in row] for row in rows]

def _valid_rows(rows, w, h):
    return (
        isinstance(rows, list) and len(rows) == h and
        all(isinstance(row, str) and len(row) == w for row in rows)
    )

def _make_walk_frame(sprite, facing):
    """Derive a crisp second walking frame from a 16x16 overworld pose."""
    out = [row[:] for row in sprite]

    def shift_band(y0, y1, selector, dx):
        for y in range(y0, y1):
            src = out[y][:]
            row = out[y][:]
            for x, v in enumerate(src):
                if v and selector(x):
                    row[x] = 0
            for x, v in enumerate(src):
                if not v or not selector(x):
                    continue
                nx = x + dx
                if 1 <= nx < OVERWORLD_SPRITE - 1:
                    row[nx] = max(row[nx], v)
                else:
                    row[x] = max(row[x], v)
            out[y] = row

    if facing == 'left':
        shift_band(7, 15, lambda x: True, -1)
    elif facing == 'right':
        shift_band(7, 15, lambda x: True, 1)
    else:
        shift_band(11, 15, lambda x: x < OVERWORLD_SPRITE // 2, -1)
        shift_band(11, 15, lambda x: x >= OVERWORLD_SPRITE // 2, 1)
    return out

TILE_PIXELS = {}

def rebuild_render_caches():
    """Preescala tiles 8x8 a bloques 16x16 para no hacerlo cada frame."""
    global TILE_PIXELS
    scale = TS // SOURCE_TILE
    cache = {}
    for name, tile in T.items():
        rows = []
        for tile_row in tile:
            expanded = []
            for c in tile_row:
                expanded.extend([int(c)] * scale)
            for _ in range(scale):
                rows.append(expanded[:])
        cache[name] = rows
    TILE_PIXELS = cache

def load_generated_gb_assets():
    """Carga sprites derivados de imagegen si existen.

    El JSON guarda valores de paleta: 0 transparente en sprites, 1..4 tinta GB+.
    Si falta el archivo, el juego conserva los sprites ASCII integrados.
    """
    global TITLE_SCREEN_ART, TRAINER_BATTLE_SPRITES
    try:
        with open(GB_ASSET_PATH, encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        return
    for species, sprites in data.get('creatures', {}).items():
        if species not in CREATURE_SPRITES:
            continue
        front = sprites.get('front')
        back = sprites.get('back')
        if front:
            CREATURE_SPRITES[species]['front'] = _rows_to_sprite(front)
        if back:
            CREATURE_SPRITES[species]['back'] = _rows_to_sprite(back)
    humans = data.get('humans', {})
    player = humans.get('player', {})
    for facing in ('down', 'up', 'left', 'right'):
        rows = player.get(facing)
        if _valid_rows(rows, OVERWORLD_SPRITE, OVERWORLD_SPRITE):
            sprite = _rows_to_sprite(rows)
            PLAYER[(facing, 0)] = sprite
            PLAYER[(facing, 1)] = _make_walk_frame(sprite, facing)
    npc_human_keys = {
        'static': 'static',
        'prof': 'prof',
        'rival': 'rival',
        'leader': 'leader',
        'mom': 'mom',
        'shop': 'shop',
        'miner': 'miner',
        'lira': 'lira',
        'collector': 'collector',
        'traveler': 'traveler',
    }
    for npc_id, human_key in npc_human_keys.items():
        poses = humans.get(human_key, {})
        converted = {}
        for facing in ('down', 'up', 'left', 'right'):
            rows = poses.get(facing)
            if _valid_rows(rows, OVERWORLD_SPRITE, OVERWORLD_SPRITE):
                converted[facing] = _rows_to_sprite(rows)
        if len(converted) == 4:
            NPC_SPRITES[npc_id] = converted
    for tile_name, rows in data.get('tiles', {}).items():
        if len(rows) == 8 and all(len(row) == 8 for row in rows):
            T[tile_name] = rows
    title_rows = data.get('title', {}).get('screen')
    if _valid_rows(title_rows, SW, SH):
        TITLE_SCREEN_ART = _rows_to_sprite(title_rows)
    trainer_sprites = {}
    for trainer, poses in data.get('trainers', {}).items():
        front = poses.get('front')
        back = poses.get('back')
        entry = {}
        if _valid_rows(front, 56, 56):
            entry['front'] = _rows_to_sprite(front)
        if _valid_rows(back, 56, 56):
            entry['back'] = _rows_to_sprite(back)
        if entry:
            trainer_sprites[trainer] = entry
    if trainer_sprites:
        TRAINER_BATTLE_SPRITES = trainer_sprites
    # Human, NPC, fámulo and world tile sheets all come from the imagegen asset
    # pipeline. If the JSON is missing or a crop fails, the hand-authored
    # fallbacks above keep the game playable.

load_generated_gb_assets()
rebuild_render_caches()

# ============================================================
# 6. DATOS DE JUEGO · tipos, movimientos, especies
# ============================================================
TYPES = ['NORMAL', 'FUEGO', 'AGUA', 'PLANTA', 'TIERRA',
         'ELECTRO', 'FANTASMA']

# attacker -> defender -> multiplicador
TYPE_CHART = {
    ('FUEGO',  'PLANTA'): 2.0,
    ('FUEGO',  'AGUA'):   0.5,
    ('FUEGO',  'FUEGO'):  0.5,
    ('AGUA',   'FUEGO'):  2.0,
    ('AGUA',   'PLANTA'): 0.5,
    ('AGUA',   'AGUA'):   0.5,
    ('AGUA',   'TIERRA'): 2.0,
    ('PLANTA', 'AGUA'):   2.0,
    ('PLANTA', 'FUEGO'):  0.5,
    ('PLANTA', 'PLANTA'): 0.5,
    ('PLANTA', 'TIERRA'): 2.0,
    ('TIERRA', 'FUEGO'):  2.0,
    ('TIERRA', 'PLANTA'): 0.5,
    ('TIERRA', 'ELECTRO'): 2.0,
    ('ELECTRO', 'AGUA'):   2.0,
    ('ELECTRO', 'PLANTA'): 0.5,
    ('ELECTRO', 'TIERRA'): 0.5,
    ('FANTASMA', 'FANTASMA'): 2.0,
    ('FANTASMA', 'NORMAL'):   0.5,
    ('NORMAL',   'FANTASMA'): 0.5,
}

def type_mult(att, defs):
    m = 1.0
    for d in defs:
        m *= TYPE_CHART.get((att, d), 1.0)
    return m

MOVES = {
    'embiste':    {'name': 'EMBISTE',    'type': 'NORMAL', 'power': 28, 'pp': 35, 'acc': 100},
    'arana':      {'name': 'ARAÑAZO',    'type': 'NORMAL', 'power': 32, 'pp': 30, 'acc':  98},
    'mordisco':   {'name': 'MORDISCO',   'type': 'NORMAL', 'power': 38, 'pp': 25, 'acc':  95},
    'chispa':     {'name': 'LLAMA',      'type': 'FUEGO',  'power': 30, 'pp': 25, 'acc':  98},
    'llamarada':  {'name': 'LLAMARADA',  'type': 'FUEGO',  'power': 50, 'pp': 10, 'acc':  85},
    'gota':       {'name': 'GOTA RAPIDA','type': 'AGUA',   'power': 30, 'pp': 25, 'acc': 100},
    'chorro':     {'name': 'CHORRO',     'type': 'AGUA',   'power': 50, 'pp': 12, 'acc':  95},
    'azote':      {'name': 'AZOTE HOJA', 'type': 'PLANTA', 'power': 32, 'pp': 25, 'acc': 100},
    'lanza_canto':{'name': 'LANZA CANTO','type': 'TIERRA', 'power': 40, 'pp': 15, 'acc':  90},
    'gruñido':    {'name': 'GRUÑIDO',    'type': 'NORMAL', 'power':  0, 'pp': 30, 'acc': 100},
    'toxico':     {'name': 'TOXICO',     'type': 'PLANTA', 'power':  0, 'pp': 15, 'acc':  88,
                   'inflicts': 'PSN', 'inflict_chance': 100},
    'ascuas':     {'name': 'ASCUAS',     'type': 'FUEGO',  'power': 28, 'pp': 25, 'acc':  98,
                   'inflicts': 'BRN', 'inflict_chance':  15},
    'pedrada':    {'name': 'PEDRADA',    'type': 'TIERRA', 'power': 38, 'pp': 15, 'acc':  90},
    'temblor':    {'name': 'TEMBLOR',    'type': 'TIERRA', 'power': 55, 'pp':  8, 'acc':  85},
    'voltio':     {'name': 'VOLTIO',     'type': 'ELECTRO','power': 32, 'pp': 25, 'acc':  98},
    'trueno':     {'name': 'TRUENO',     'type': 'ELECTRO','power': 55, 'pp':  8, 'acc':  86},
    'susto':      {'name': 'SUSTO',      'type': 'FANTASMA','power': 30, 'pp': 25, 'acc': 100},
    'sombra':     {'name': 'SOMBRA',     'type': 'FANTASMA','power': 50, 'pp': 12, 'acc':  94},
}

MOVE_ANIMS = {
    'embiste': 'tackle',
    'arana': 'slash',
    'mordisco': 'bite',
    'chispa': 'flame',
    'llamarada': 'flame',
    'gota': 'water',
    'chorro': 'stream',
    'azote': 'leaf',
    'lanza_canto': 'spike',
    'gruñido': 'growl',
    'toxico': 'poison',
    'ascuas': 'flame',
    'pedrada': 'rock',
    'temblor': 'quake',
    'voltio': 'spark',
    'trueno': 'spark',
    'susto': 'ghost',
    'sombra': 'ghost',
}

# ============================================================
# Objetos · catálogo y tipos de uso
# ============================================================
# use_in: 'battle' | 'overworld' | 'both'
# effect: función que recibe (state, battle_or_none, target_beast_or_none)
#         y devuelve un dict con {'consumed': bool, 'msg': str, 'result': str?}

ITEMS = {
    'cepo': {
        'name': 'CEPO',
        'desc': 'Atrapa a una bestia salvaje. Mejor con poca PV.',
        'use_in': 'battle',
        'price': 50,
    },
    'pocion': {
        'name': 'POCION',
        'desc': 'Restaura 25 PV a un fámulo.',
        'use_in': 'both',
        'heal': 25,
        'price': 30,
    },
    'superpocion': {
        'name': 'SUPER-POCION',
        'desc': 'Restaura 60 PV.',
        'use_in': 'both',
        'heal': 60,
        'price': 100,
    },
    'panacea': {
        'name': 'PANACEA',
        'desc': 'Cura veneno y quemadura.',
        'use_in': 'both',
        'cure_status': True,
        'price': 60,
    },
    'seta_eco': {
        'name': 'SETA ECO',
        'desc': 'Seta rara que vibra con sonidos lejanos.',
        'use_in': 'key',
        'price': 0,
    },
}

# moveset: lista de (nivel, clave_movimiento)
SPECIES = {
    'flamur': {
        'name': 'FLAMUR', 'types': ['FUEGO'],
        'base_hp': 32, 'base_atk': 20, 'base_def': 14, 'base_spe': 18,
        'xp_yield': 50,
        'moveset': [(1,'embiste'), (1,'gruñido'), (5,'chispa'),
                    (8,'ascuas'), (12,'arana'), (16,'llamarada')],
        'evolves_to': ('brasar', 16),
    },
    'brasar': {
        'name': 'BRASAR', 'types': ['FUEGO'],
        'base_hp': 48, 'base_atk': 30, 'base_def': 22, 'base_spe': 24,
        'xp_yield': 110,
        'moveset': [(1,'embiste'), (1,'gruñido'), (1,'chispa'),
                    (1,'ascuas'), (12,'arana'), (16,'llamarada'),
                    (22,'mordisco')],
    },
    'ondin': {
        'name': 'ONDIN', 'types': ['AGUA'],
        'base_hp': 35, 'base_atk': 16, 'base_def': 16, 'base_spe': 15,
        'xp_yield': 50,
        'moveset': [(1,'embiste'), (1,'gota'), (6,'gruñido'), (12,'mordisco'), (18,'chorro')],
    },
    'ratin': {
        'name': 'RATIN', 'types': ['NORMAL'],
        'base_hp': 28, 'base_atk': 18, 'base_def': 12, 'base_spe': 22,
        'xp_yield': 30,
        'moveset': [(1,'arana'), (1,'gruñido'), (4,'embiste'), (9,'mordisco')],
    },
    'frondi': {
        'name': 'FRONDI', 'types': ['PLANTA'],
        'base_hp': 34, 'base_atk': 15, 'base_def': 17, 'base_spe': 12,
        'xp_yield': 45,
        'moveset': [(1,'embiste'), (1,'azote'), (6,'gruñido'),
                    (10,'arana'), (13,'toxico')],
    },
    'rocan': {
        'name': 'ROCAN', 'types': ['TIERRA'],
        'base_hp': 42, 'base_atk': 22, 'base_def': 26, 'base_spe': 8,
        'xp_yield': 60,
        'moveset': [(1,'embiste'), (1,'gruñido'), (4,'lanza_canto'),
                    (9,'arana'), (13,'pedrada'), (18,'temblor')],
    },
    'muspi': {
        'name': 'CHISPI', 'types': ['ELECTRO'],
        'base_hp': 31, 'base_atk': 18, 'base_def': 13, 'base_spe': 26,
        'xp_yield': 48,
        'moveset': [(1,'embiste'), (1,'voltio'), (5,'gruñido'),
                    (9,'mordisco'), (14,'trueno')],
    },
    'nimbri': {
        'name': 'SOMBRI', 'types': ['FANTASMA'],
        'base_hp': 34, 'base_atk': 17, 'base_def': 18, 'base_spe': 18,
        'xp_yield': 52,
        'moveset': [(1,'embiste'), (1,'susto'), (6,'gruñido'),
                    (10,'sombra'), (15,'mordisco')],
    },
}

STARTER_OPTIONS = ['flamur', 'ondin', 'frondi']
STARTER_LAB_SLOTS = [
    {'species': 'flamur', 'x': 7,  'y': 7, 'type_hint': 'LLAMA'},
    {'species': 'ondin',  'x': 11, 'y': 7, 'type_hint': 'GOTA'},
    {'species': 'frondi', 'x': 15, 'y': 7, 'type_hint': 'HOJA'},
]
STARTER_NOTES = {
    'flamur': 'FUEGO VELOZ',
    'ondin':  'AGUA FIRME',
    'frondi': 'PLANTA TENAZ',
}
RIVAL_STARTER = {
    'flamur': 'ondin',
    'ondin':  'frondi',
    'frondi': 'flamur',
}

# ============================================================
# 7. CRIATURA · clase con stats, daño, XP, subida de nivel
# ============================================================
class Beast:
    def __init__(self, species, level, moves=None, hp=None, xp=0, debuff=0,
                 status=None):
        self.species = species
        self.level   = level
        self.debuff  = debuff      # bajadas de atk acumuladas (gruñido)
        self.status  = status      # None | 'PSN' (veneno) | 'BRN' (quemadura)
        self.recompute_stats()
        self.hp  = self.max_hp if hp is None else hp
        self.xp  = xp
        self.moves = moves if moves else self._auto_moves()

    @property
    def data(self): return SPECIES[self.species]
    @property
    def name(self): return self.data['name']
    @property
    def types(self): return self.data['types']

    def recompute_stats(self):
        d = SPECIES[self.species]
        L = self.level
        # fórmula simplificada estilo gen 1
        self.max_hp = (d['base_hp'] * 2 * L) // 100 + L + 10
        self.atk    = (d['base_atk'] * 2 * L) // 100 + 5
        self.def_   = (d['base_def'] * 2 * L) // 100 + 5
        self.spe    = (d['base_spe'] * 2 * L) // 100 + 5

    def _auto_moves(self):
        learned = []
        for lvl, mk in SPECIES[self.species]['moveset']:
            if lvl <= self.level:
                learned.append([mk, MOVES[mk]['pp']])
        return learned[-4:]  # últimos 4

    def xp_for_next(self):
        # curva cúbica simple
        return (self.level + 1) ** 3 - self.level ** 3

    def xp_pct(self):
        need = self.xp_for_next()
        if need <= 0:
            return 1.0
        return max(0.0, min(1.0, self.xp / need))

    def gain_xp(self, n):
        """Devuelve (mensajes, evoluciona_a, movimientos_pendientes)."""
        msgs = []
        learn_moves = []
        self.xp += n
        msgs.append(f"GANA {n} PUNTOS DE EXPERIENCIA.")
        evolves_to = None
        known_moves = {mk for mk, _ in self.moves}
        while self.xp >= self.xp_for_next() and self.level < 100:
            self.xp -= self.xp_for_next()
            self.level += 1
            old_hp = self.max_hp
            self.recompute_stats()
            self.hp += (self.max_hp - old_hp)
            msgs.append(f"{self.name} SUBE AL NIVEL {self.level}!")
            for lvl, mk in SPECIES[self.species]['moveset']:
                if lvl == self.level:
                    if mk in known_moves:
                        continue
                    if len(self.moves) < 4:
                        self.moves.append([mk, MOVES[mk]['pp']])
                        known_moves.add(mk)
                        msgs.append(f"APRENDE {MOVES[mk]['name']}!")
                    else:
                        msgs.append(f"QUIERE APRENDER {MOVES[mk]['name']}.")
                        learn_moves.append(mk)
                        known_moves.add(mk)
            # ¿cumple requisitos de evolución?
            evo = SPECIES[self.species].get('evolves_to')
            if evo and self.level >= evo[1]:
                evolves_to = evo[0]
        return msgs, evolves_to, learn_moves

    def evolve_into(self, new_species):
        """Cambia la especie, recalcula stats conservando porcentaje de HP
        y añade movimientos nuevos del moveset de la evolución que el fámulo
        no conozca aún (si queda sitio)."""
        old_max = self.max_hp
        hp_pct = self.hp / old_max if old_max else 1.0
        self.species = new_species
        self.recompute_stats()
        self.hp = max(1, int(self.max_hp * hp_pct))
        known = {mk for mk, _ in self.moves}
        for lvl, mk in SPECIES[new_species]['moveset']:
            if lvl <= self.level and mk not in known and len(self.moves) < 4:
                self.moves.append([mk, MOVES[mk]['pp']])
                known.add(mk)

    def restore(self):
        """Recupera PV, PP, estados y modificadores temporales."""
        self.hp = self.max_hp
        self.status = None
        self.debuff = 0
        for move in self.moves:
            move[1] = MOVES[move[0]]['pp']

    def to_dict(self):
        return {
            'species': self.species, 'level': self.level,
            'hp': self.hp, 'xp': self.xp,
            'moves': self.moves, 'debuff': self.debuff,
            'status': self.status,
        }
    @classmethod
    def from_dict(cls, d):
        return cls(d['species'], d['level'], moves=d['moves'],
                   hp=d['hp'], xp=d.get('xp',0), debuff=d.get('debuff',0),
                   status=d.get('status'))


def calc_damage(att, defender, move_key):
    m = MOVES[move_key]
    if m['power'] == 0:
        return 0
    L = att.level
    A = max(1, att.atk - att.debuff * 2)
    # Quemadura: ataque físico reducido a la mitad
    if att.status == 'BRN':
        A = max(1, A // 2)
    D = max(1, defender.def_)
    base = ((2 * L // 5 + 2) * m['power'] * A // D) // 50 + 2
    # STAB
    if m['type'] in att.types:
        base = base * 3 // 2
    # tipo
    base = int(base * type_mult(m['type'], defender.types))
    # variación
    base = base * random.randint(85, 100) // 100
    return max(1, base)

def calc_xp_reward(foe, is_trainer=False):
    base = SPECIES[foe.species]['xp_yield']
    reward = max(8, (base * foe.level) // 5)
    if foe.level <= 8:
        reward += 8 + foe.level
    if is_trainer:
        reward = reward * 5 // 4
    return max(1, reward)


# ============================================================
# 8. MAPAS · diseño y leyenda
# ============================================================
# Leyenda:
#   . hierba   , hierba alta   T árbol   P camino   W agua   S cartel
#   F flor     # muro          D puerta  R alfombra   B cama
#   _ suelo interior   X escalera   - valla
#   < > ^ v warps direccionales (visuales)
#   M madre  R rival  P prof    pero usamos índices NPC en `npcs`
#
# Las casas del exterior se construyen colocando en el mapa los caracteres
# = (techo) y | (muro) según tabla de remplazos, para que el código sólo
# tenga que preocuparse de pasabilidad.

MAP_TOWN = """\
TTTTTTTTTTTTTTTTTTTTTTTT
T......................T
T.aaaa........aaaaa....T
T.bbbb........bbbbb....T
T.bbcb........bbcbb....T
T..F.......PP..........T
T..........PP..........T
T..........PP.....F....T
T..........PP..........T
T....aaaa..PP..........T
T....bbbb..PP....F.....T
T....bbcb..PP..........T
T..........PP..........T
T....,,,,..PP..,,,,,...T
T....,,,,..PP..,,,,,...T
T....,,,,..PP..,,,,,...T
T..........PP..........T
T..........PP..........T
TTTTTTTTTTPPTTTTTTTTTTTT"""

# 'a' tejado, 'b' muro, 'c' puerta. Mapeamos al renderizar.

MAP_HOME_INTERIOR = """\
##########
#BB___O__#
#BC______#
#___rrrr_#
#___rtrr_#
#___ryrr_#
#________#
#____X___#
##########"""

MAP_LAB = """\
########################
#______________________#
#__SS__________________#
#______________________#
#______________________#
#__BB______________BB__#
#__BB______________BB__#
#__BB______________BB__#
#______________________#
#__________rrrrr_______#
#__________rrrrr_______#
#__________rrrrr_______#
#______________________#
#______________________#
#__________X___________#
#______________________#
########################"""

MAP_ROUTE = """\
TTTTTTTTPPTTTTTTTTTTTTTT
T..F....PP....S........T
T.......PP.............T
T..,,,..PP..,,,,,,.....T
T..,,,..PP..,,,,,,.F...T
T.......PP.............T
T...F...PP....,,,,.....T
T.......PP....,,,,.....T
T....,,,PP.............T
T....,,,PP.....F.......T
T.......PP.............T
T..S....PP..,,,,,,.....T
T.......PP..,,,,,,.....T
T..,,,,,PP.............T
T..,,,,,PP.....S.......T
T.......PP.............T
T....F..PP..,,,,,,.....T
T.......oEEo...........T
TTTTTTToooooTTTTTTTTTTTT"""

MAP_ROUTE2 = """\
ooooooooooXXoooooooooooo
o::::::::::::::o:::::::o
o:,,,,::::S::::o::***::o
o:,,oo:::::ooooo::*::::o
o::::o:::::o:::::::o:::o
o:S::o::,,::o:,,,,::o::o
o::::ooo:::oo:,,,,::o::o
o:::::::*:::::::o:::o::o
ooo:ooooooo:::::o:::o::o
o:::o:::::::S:::ooo:o::o
o:,,o:oooo:::::,,,,::o:o
o:,,:::o::::ooo,,,,::o:o
o::::::*::::o:::::::o::o
o::::oooo:::o::S::::o::o
o::::o:::::::::::o::X::o
o::::o:::,,,,::::o::X::o
oooooooooooooooooooooooo"""

MAP_GYM = """\
########################
#______________________#
#___,,,,______,,,,_____#
#___,,,,______,,,,_____#
#__________S___________#
#______________________#
#____,,,,____,,,,______#
#____,,,,____,,,,______#
#______________________#
#________rrrr__________#
#________rrrr__________#
#__________XX__________#
########################"""

MAP_ECHO_TOWN = """\
TTTTTTTTTTTTTTTTTTTTTTTT
T......................T
T.oooo........aaaaa....T
T.oEEo........bbbbb....T
T.oEEo........bbcbb....T
T......................T
T....S....PP...........T
T.........PP.....F.....T
T....aaaa.PP..aaaa.....T
T....bbbb.PP..bbbb.....T
T....bbcb.PP..bbcbS....T
T.........PP...........T
T..F......PP.....S.....T
T....,,,,.PP...........T
T....,,,,.PP..W.W......T
T.........PP..WWW......T
T.....F...PP...........T
T.........PP...........T
TTTTTTTTTTPPTTTTTTTTTTTT"""

MAP_ECHO_HOME = """\
##############
#BB____R_____#
#BC____O_____#
#____rrrr____#
#____rtyr____#
#____rrrr____#
#___R________#
#____________#
#_____XX_____#
##############"""

MAP_ECHO_SHOP = """\
##################
#RR__RR____RR__RR#
#RR__RR____RR__RR#
#________________#
#__qq______qq____#
#________________#
#_____mmmmmm_____#
#_____m____m_____#
#________________#
#_______XX_______#
##################"""

# tile_id -> (sprite_name, walkable, special)
# special: 'tall_grass' permite encuentros aleatorios
TILE_DEF = {
    '.': ('grass',      True,  None),
    ',': ('tall_grass', True,  'tall_grass'),
    'T': ('tree',       False, None),  # se descompone en 4 sprites en render
    'P': ('path',       True,  None),
    'W': ('water',      False, None),
    'F': ('flower',     True,  None),
    '#': ('wall_in',    False, None),
    '-': ('fence',      False, None),
    'S': ('sign',       False, 'sign'),
    'a': ('roof',       False, None),  # decorado, render especial
    'b': ('wallx',      False, None),
    'c': ('door',       True,  'door'),
    '_': ('floor',      True,  None),
    'r': ('rug',        True,  None),
    'B': ('bed_top',    False, None),
    'C': ('bed_bot',    False, None),
    'X': ('stairs',     True,  'stairs'),
    'E': ('cave_entry', True,  'door'),
    'R': ('shelf',      False, None),
    'O': ('tv',         False, 'pc'),
    't': ('table',      False, None),
    'y': ('chair',      False, None),
    'm': ('counter',    False, None),
    'q': ('crate',      False, None),
    'o': ('cave',       False, None),
    ':': ('cave_floor', True,  None),
    '*': ('crystal',    False, None),
    ' ': ('grass',      False, None),
}

class GameMap:
    def __init__(self, name, raw, warps=None, npcs=None, signs=None,
                 encounters=None, items=None, music=None):
        self.name = name
        self.grid = raw.split('\n')
        self.w = len(self.grid[0])
        self.h = len(self.grid)
        self.warps = warps or {}        # (x,y) -> ('map', tx, ty, facing)
        self.npcs = npcs or []          # list of dicts
        self.signs = signs or {}        # (x,y) -> texto
        self.encounters = encounters or []  # list of (species, lvl_lo, lvl_hi, weight)
        self.items = items or []        # objetos visibles: x,y,item,qty,flag
        self.music = music

    def tile(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return ' '
        return self.grid[y][x]

    def walkable(self, x, y, npcs_active):
        ch = self.tile(x, y)
        if ch not in TILE_DEF:
            return False
        if not TILE_DEF[ch][1]:
            return False
        for n in npcs_active:
            if n['x'] == x and n['y'] == y:
                return False
        return True

    def special(self, x, y):
        ch = self.tile(x, y)
        return TILE_DEF.get(ch, (None, None, None))[2]


# ============================================================
# 9. RENDER · helpers para escribir píxeles, tiles y texto
# ============================================================
def new_buffer(): return [[0]*SW for _ in range(SH)]

def put_tile(buf, tx, ty, name, transparent=False):
    """Pinta un bloque de mundo ya escalado a 16x16 px."""
    tile = TILE_PIXELS.get(name)
    if tile is None:
        return
    px0 = tx * TS
    py0 = ty * TS
    if px0 >= SW or py0 >= SH or px0 + TS <= 0 or py0 + TS <= 0:
        return
    for dy, src in enumerate(tile):
        yy = py0 + dy
        if not (0 <= yy < SH):
            continue
        row = buf[yy]
        if transparent:
            for dx, ink in enumerate(src):
                if ink == 0:
                    continue
                xx = px0 + dx
                if 0 <= xx < SW:
                    row[xx] = ink
        elif 0 <= px0 and px0 + TS <= SW:
            row[px0:px0 + TS] = src
        else:
            for dx, ink in enumerate(src):
                xx = px0 + dx
                if 0 <= xx < SW:
                    row[xx] = ink

def put_sprite(buf, px, py, sprite, transparent_zero=True, scale=1):
    """Pinta un sprite arbitrario (matriz) en coords de píxel."""
    h = len(sprite)
    if h == 0: return
    w = len(sprite[0])
    for y in range(h):
        for x in range(w):
            v = sprite[y][x]
            if transparent_zero and v == 0:
                continue
            for sy in range(scale):
                yy = py + y * scale + sy
                if not (0 <= yy < SH):
                    continue
                for sx in range(scale):
                    xx = px + x * scale + sx
                    if 0 <= xx < SW:
                        buf[yy][xx] = v

def put_text(buf, px, py, text, color=INK_DARK):
    """Escribe texto con la fuente 5x7. Salta caracteres no soportados."""
    cx = px
    for ch in text.upper():
        if ch == '\n':
            py += 8
            cx = px
            continue
        glyph = FONT.get(ch) or FONT.get(' ')
        for gy, row in enumerate(glyph):
            for gx, b in enumerate(row):
                if b == '1':
                    yy = py + gy
                    xx = cx + gx
                    if 0 <= xx < SW and 0 <= yy < SH:
                        buf[yy][xx] = color
        cx += 6  # 5 anchura + 1 espacio

def text_width(text):
    return len(text) * 6

def fill_rect(buf, px, py, w, h, color):
    for y in range(py, py+h):
        for x in range(px, px+w):
            if 0 <= x < SW and 0 <= y < SH:
                buf[y][x] = color

def draw_box(buf, px, py, w, h, fill=0, border=INK_DARK):
    """Caja con borde redondeado tipo GB."""
    fill_rect(buf, px, py, w, h, fill)
    for x in range(px+1, px+w-1):
        buf[py][x] = border
        buf[py+h-1][x] = border
    for y in range(py+1, py+h-1):
        buf[y][px] = border
        buf[y][px+w-1] = border
    # esquinas redondeadas (sólo punto interior)
    buf[py][px] = fill
    buf[py][px+w-1] = fill
    buf[py+h-1][px] = fill
    buf[py+h-1][px+w-1] = fill
    buf[py+1][px+1] = border
    buf[py+1][px+w-2] = border
    buf[py+h-2][px+1] = border
    buf[py+h-2][px+w-2] = border

def draw_hp_bar(buf, px, py, w, h, hp, max_hp, fill=2):
    pct = 0 if max_hp <= 0 else max(0.0, min(1.0, hp / max_hp))
    fill_rect(buf, px, py, w, h, 0)
    for x in range(px - 1, px + w + 1):
        if 0 <= x < SW:
            if 0 <= py - 1 < SH:
                buf[py - 1][x] = INK_DARK
            if 0 <= py + h < SH:
                buf[py + h][x] = INK_DARK
    for y in range(py, py + h):
        if 0 <= y < SH:
            if 0 <= px - 1 < SW:
                buf[y][px - 1] = INK_DARK
            if 0 <= px + w < SW:
                buf[y][px + w] = INK_DARK
    if pct > 0:
        fill_rect(buf, px, py, max(1, int(w * pct)), h, fill)

def draw_xp_bar(buf, px, py, w, beast):
    pct = beast.xp_pct()
    for x in range(px, px + w):
        if 0 <= x < SW:
            if 0 <= py < SH:
                buf[py][x] = INK_LIGHT
            if 0 <= py + 1 < SH:
                buf[py + 1][x] = INK_LIGHT
    for x in (px - 1, px + w):
        if 0 <= x < SW:
            if 0 <= py < SH:
                buf[py][x] = INK_DARK
            if 0 <= py + 1 < SH:
                buf[py + 1][x] = INK_DARK
    filled = int(w * pct)
    if pct > 0 and filled == 0:
        filled = 1
    for x in range(px, px + filled):
        if 0 <= x < SW:
            if 0 <= py < SH:
                buf[py][x] = INK_SHADOW
            if 0 <= py + 1 < SH:
                buf[py + 1][x] = INK_MID

# ============================================================
# 10. FLUSH al terminal con caracteres de medio bloque
# ============================================================
def _terminal_row(buf, py):
    cur_t = cur_b = -1
    line = []
    for px in range(SW):
        top = buf[py][px]
        bot = buf[py+1][px] if py+1 < SH else top
        if top != cur_t or bot != cur_b:
            line.append(TERM_PAIR[top][bot])
            cur_t, cur_b = top, bot
        line.append('▀')
    return ''.join(line) + RESET

def flush(buf, prev_buf=None):
    """Vuelca el buffer al terminal usando '▀' (medio bloque)."""
    if prev_buf is None:
        out = [HOME]
        for py in range(0, SH, 2):
            out.append(_terminal_row(buf, py) + '\n')
        sys.stdout.write(''.join(out))
        sys.stdout.flush()
        return

    out = []
    for py in range(0, SH, 2):
        if buf[py] == prev_buf[py] and (py + 1 >= SH or buf[py+1] == prev_buf[py+1]):
            continue
        row = py // 2 + 1
        out.append(f"\x1b[{row};1H" + _terminal_row(buf, py))
    if not out:
        return
    sys.stdout.write(''.join(out))
    sys.stdout.flush()

# ============================================================
# 11. INPUT · lectura no-bloqueante
# ============================================================
class Input:
    def __init__(self):
        self.fd = sys.stdin.fileno()
        self.old = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
    def restore(self):
        termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
    def poll(self, timeout=0.0):
        r, _, _ = select.select([sys.stdin], [], [], timeout)
        if not r:
            return None
        ch = sys.stdin.read(1)
        if ch == '\x1b':
            # Secuencia de escape: flechas = \x1b[A/B/C/D (3 bytes).
            # Leemos byte a byte con timeouts generosos para no perder bytes
            # en terminales lentas (SSH, tmux, etc.).
            r2, _, _ = select.select([sys.stdin], [], [], 0.02)
            if not r2:
                return 'ESC'
            ch2 = sys.stdin.read(1)
            if ch2 != '[':
                # No es CSI — secuencia desconocida (F1, Alt+X…). Vacía el
                # resto para no contaminar la siguiente lectura.
                while select.select([sys.stdin], [], [], 0.0)[0]:
                    sys.stdin.read(1)
                return 'ESC'
            r3, _, _ = select.select([sys.stdin], [], [], 0.02)
            if not r3:
                return 'ESC'
            ch3 = sys.stdin.read(1)
            return {'A':'UP','B':'DOWN','C':'RIGHT','D':'LEFT'}.get(ch3, 'ESC')
        if ch in 'wW': return 'UP'
        if ch in 'sS': return 'DOWN'
        if ch in 'aA': return 'LEFT'
        if ch in 'dD': return 'RIGHT'
        if ch in 'jJzZ \r\n': return 'A'
        if ch in 'kKxX':       return 'B'
        if ch in '\x08\x7f':   return 'B'
        if ch == '\t':         return 'START'
        if ch in 'pP':         return 'START'
        if ch in 'qQ\x03':     return 'QUIT'
        return None

# ============================================================
# 12. ESTADO DE JUEGO · persistente
# ============================================================
class State:
    def __init__(self):
        self.player_name = 'NESTOR'
        self.rival_name  = 'DARIO'
        self.map_id  = 'home'
        self.x, self.y = 5, 6
        self.facing = 'down'
        self.team = []                        # list[Beast], máx 6
        self.box  = []                        # caja de almacenamiento (ilimitada)
        self.bag  = {'cepo': 3, 'pocion': 2, 'panacea': 1}
        self.badges = []
        self.flags = set()
        self.seen = set()                     # especies vistas en combate
        self.caught = set()                   # especies capturadas/iniciales
        self.starter_species = None
        self.steps = 0
        self.money = 200

    def to_dict(self):
        return {
            'player_name': self.player_name,
            'rival_name': self.rival_name,
            'map_id': self.map_id,
            'x': self.x, 'y': self.y, 'facing': self.facing,
            'team': [b.to_dict() for b in self.team],
            'box':  [b.to_dict() for b in self.box],
            'bag': self.bag,
            'badges': self.badges,
            'flags': sorted(self.flags),
            'seen': sorted(self.seen),
            'caught': sorted(self.caught),
            'starter_species': self.starter_species,
            'steps': self.steps,
            'money': self.money,
        }
    def load(self, d):
        self.player_name = d.get('player_name', self.player_name)
        self.rival_name  = d.get('rival_name', self.rival_name)
        self.map_id  = d.get('map_id', self.map_id)
        self.x, self.y = d.get('x', self.x), d.get('y', self.y)
        self.facing = d.get('facing', self.facing)
        self.team = [Beast.from_dict(b) for b in d.get('team', [])]
        self.box  = [Beast.from_dict(b) for b in d.get('box', [])]
        bag = dict(self.bag)
        bag.update(d.get('bag', {}))
        self.bag = bag
        self.badges = d.get('badges', [])
        self.flags = set(d.get('flags', []))
        self.seen = set(d.get('seen', []))
        self.caught = set(d.get('caught', []))
        self.starter_species = d.get('starter_species')
        if self.starter_species not in STARTER_OPTIONS:
            self.starter_species = None
        if self.starter_species is None:
            for sp in STARTER_OPTIONS:
                if f'starter_{sp}' in self.flags:
                    self.starter_species = sp
                    break
        if self.starter_species is None and 'has_starter' in self.flags:
            for b in self.team:
                if b.species in STARTER_OPTIONS:
                    self.starter_species = b.species
                    break
        self.steps = d.get('steps', self.steps)
        self.money = d.get('money', self.money)

    def restore_party(self):
        for b in self.team:
            b.restore()

    def rival_starter_species(self):
        return RIVAL_STARTER.get(self.starter_species, 'ondin')


def story_objective_lines(state):
    if 'has_starter' not in state.flags:
        return OBJECTIVES['starter']
    if 'rival_battled' not in state.flags:
        return OBJECTIVES['rival']
    if 'trainer_lira' not in state.flags:
        return OBJECTIVES['lira']
    if 'miner_mauro' not in state.flags:
        return OBJECTIVES['cave']
    if 'gym_brezo' not in state.badges:
        return OBJECTIVES['gym']
    return OBJECTIVES['done']


# ============================================================
# 13. MAPAS DEL JUEGO · instancias
# ============================================================
def build_maps():
    # === Tu casa (interior) ===
    # Puerta de salida X en (5, 7). Sale a town(4, 5) mirando abajo.
    home = GameMap('home', MAP_HOME_INTERIOR,
        warps={(5, 7): ('town', 4, 5, 'down')},
        npcs=[
            {'x': 7, 'y': 5, 'sprite': 'mom', 'facing': 'left',
             'event':'home_heal',
             'name':'MADRE',
             'lines': [
                "¿VAS A SALIR, {p}?",
                "TEN CUIDADO POR EL CAMINO.",
                "DICEN QUE EN LA HIERBA ALTA",
                "SALEN BICHOS A SALUDAR.",
             ]},
        ],
        signs={})

    # === Laboratorio === Puerta X en (11, 14). Sale a town(16, 5).
    lab = GameMap('lab', MAP_LAB,
        warps={(11, 14): ('town', 16, 5, 'down')},
        npcs=[
            {'x': 11, 'y': 4, 'sprite': 'prof', 'facing': 'down',
             'name':'PROF.', 'event':'gift_starter',
             'lines': [
                "¡AH, {p}! TE ESTABA ESPERANDO.",
                "EL VALLE BREZO ESTA LLENO",
                "DE FAMULOS POR DESCUBRIR.",
                "ACERCATE A LA MESA.",
             ]},
        ],
        signs={(3, 2): "BITACORA: 'TODO LISTO PARA HOY.'"})

    # === Villa Brezo ===
    # Puertas: tu casa (4, 4), lab (16, 4), rival (7, 11). Salida sur (10, 18) y (11, 18).
    town = GameMap('town', MAP_TOWN,
        warps={
            (4, 4):   ('home',       5, 6, 'up'),
            (16, 4):  ('lab',        11, 13, 'down'),
            (7, 11):  ('rival_home', 5, 6, 'up'),
            (10, 18): ('route',       9, 1,  'down'),
            (11, 18): ('route',       9, 1,  'down'),
        },
        npcs=[
            {'x': 13, 'y': 7, 'sprite': 'static', 'facing': 'right',
             'name':'VECINO', 'event':'mushroom_quest',
             'lines': ["BIENVENIDO A VILLA BREZO.",
                       "BUSCO UNA SETA ECO",
                       "DE CUEVA ECO."]},
            {'x': 20, 'y': 6, 'sprite': 'shop', 'facing': 'left',
             'name':'TENDERO', 'event':'shop',
             'lines': ["¡BIENVENIDO!",
                       "MI PUESTO DE CALLE",
                       "TIENE LO NECESARIO",
                       "PARA TUS VIAJES."]},
            {'x': 22, 'y': 11, 'sprite': 'collector', 'facing': 'left',
             'name':'COLEC.', 'event':'trade_nimbri',
             'lines': ["COLECCIONO FAMULOS",
                       "DE SOMBRA.",
                       "TE DOY UN SOMBRI",
                       "SI ME DAS UN RATIN."]},
        ],
        signs={},
        items=[
            {'x': 18, 'y': 9, 'item': 'panacea', 'qty': 1,
             'flag': 'item_town_panacea'},
        ])

    # === Casa del rival === Misma planta. X (5,7) sale a town(7, 12).
    rival_home = GameMap('rival_home', MAP_HOME_INTERIOR,
        warps={(5, 7): ('town', 7, 12, 'down')},
        npcs=[
            {'x': 7, 'y': 5, 'sprite': 'mom', 'facing': 'left',
             'name':'HERMANA',
             'lines': ["MI HERMANO {r} HA SALIDO",
                       "HACIA SENDA RAIZ. ¡QUE BRUTO!"]},
        ],
        signs={})

    # === Senda Raiz === Entrada N en (8/9, 0). Boca de Cueva Eco en (10/11, 17).
    route = GameMap('route', MAP_ROUTE,
        warps={
            (8, 0): ('town', 10, 17, 'up'),
            (9, 0): ('town', 10, 17, 'up'),
            (9, 17): ('route2', 10, 1, 'down'),
            (10, 17): ('route2', 11, 1, 'down'),
        },
        npcs=[
            {'x': 9, 'y': 7, 'sprite': 'rival', 'facing': 'up',
             'sight': 6,
             'name': '{r}',  'event': 'rival_battle',
             'lines': [
                "¡{p}! PARA UN MOMENTO.",
                "EL PROF. DICE QUE",
                "LA CUEVA ECO DESPIERTA",
                "CUANDO DOS FAMULOS",
                "MIDEN SU PULSO.",
             ]},
            {'x': 14, 'y': 16, 'sprite': 'lira', 'facing': 'left',
             'sight': 6,
             'name': 'LIRA', 'event': 'moss_trainer_battle',
             'lines': [
                "SOY LIRA, GUIA",
                "DE LA SENDA RAIZ.",
                "SI ENTRAS A LA CUEVA,",
                "TUS PASOS DEBEN",
                "SONAR COMO UNO SOLO.",
             ]},
        ],
        signs={
            (14, 1):  "SENDA RAIZ. LAS RAICES APUNTAN AL ECO.",
            (3, 11):  "PIEDRA GUIA: EL ECO NO ABRE ATAJOS.",
            (15, 14): "BOCA DE CUEVA ECO. ENTRA SIN CORRER.",
        },
        encounters=[
            ('ratin',  2, 4, 55),
            ('frondi', 3, 5, 25),
            ('ondin',  3, 4, 12),
            ('muspi',  3, 5, 8),
        ],
        items=[
            {'x': 5, 'y': 7, 'item': 'pocion', 'qty': 1,
             'flag': 'item_route_pocion'},
            {'x': 18, 'y': 4, 'item': 'cepo', 'qty': 2,
             'flag': 'item_route_cepos'},
        ],
    )

    # === Cueva Eco · viaje bajo la senda hasta Ciudad Eco ===
    route2 = GameMap('route2', MAP_ROUTE2,
        warps={
            (10, 0): ('route', 10, 17, 'up'),
            (11, 0): ('route', 11, 17, 'up'),
            (20, 14): ('echo_town', 3, 5, 'down'),
            (20, 15): ('echo_town', 4, 5, 'down'),
        },
        npcs=[
            {'x': 17, 'y': 14, 'sprite': 'miner', 'facing': 'left',
             'sight': 6,
             'name': 'MAURO', 'event': 'miner_battle',
             'lines': [
                "SOY MAURO.",
                "CUIDO LA SALIDA",
                "QUE LLEVA A CIUDAD ECO.",
                "SI TU FAMULO TIEMBLA,",
                "LA CUEVA LO NOTA.",
             ]},
            {'x': 3, 'y': 5, 'sprite': 'traveler', 'facing': 'right',
             'name': 'VIAJERA', 'event': 'field_heal',
             'lines': [
                "EL BRILLO CANSA",
                "MAS DE LO QUE PARECE.",
                "TENGO AGUA Y VENDAS",
                "PARA TUS FAMULOS.",
             ]},
        ],
        signs={
            (10, 2): "PLACA: TRES ECOS, UNA RAIZ.",
            (2, 5):  "PLACA: EL MUSGO BRILLA DONDE HAY VIDA.",
            (12, 9): "PLACA: AL ESTE, LA CIUDAD ESCUCHA.",
            (15, 13): "SALIDA A CIUDAD ECO.",
        },
        encounters=[
            ('rocan',  4, 7, 45),
            ('frondi', 4, 6, 25),
            ('ratin',  4, 6, 18),
            ('muspi',  5, 7, 10),
            ('nimbri', 5, 7, 2),
        ],
        items=[
            {'x': 12, 'y': 10, 'item': 'superpocion', 'qty': 1,
             'flag': 'item_route2_superpocion'},
            {'x': 6, 'y': 15, 'item': 'seta_eco', 'qty': 1,
             'flag': 'item_route2_seta_eco'},
        ],
    )

    echo_town = GameMap('echo_town', MAP_ECHO_TOWN,
        warps={
            (3, 3): ('route2', 20, 14, 'left'),
            (4, 3): ('route2', 20, 15, 'left'),
            (3, 4): ('route2', 20, 14, 'left'),
            (4, 4): ('route2', 20, 15, 'left'),
            (16, 4): ('gym', 11, 10, 'up'),
            (7, 10): ('echo_house', 6, 7, 'up'),
            (16, 10): ('echo_shop', 8, 8, 'up'),
        },
        npcs=[
            {'x': 6, 'y': 12, 'sprite': 'static', 'facing': 'right',
             'name': 'ABUELA',
             'lines': [
                "CIUDAD ECO NACIO",
                "DONDE LA CUEVA",
                "SOLTO SU PRIMERA",
                "CORRIENTE DE AIRE.",
             ]},
            {'x': 18, 'y': 13, 'sprite': 'traveler', 'facing': 'left',
             'name': 'ENFERM.', 'event': 'field_heal',
             'lines': [
                "RESPIRA.",
                "LA CUEVA DEJA",
                "POLVO EN EL PECHO.",
                "CURO A TUS FAMULOS.",
             ]},
            {'x': 9, 'y': 7, 'sprite': 'collector', 'facing': 'down',
             'name': 'NIÑO',
             'lines': [
                "HELIA NO ENTRENA",
                "EN LA CUEVA.",
                "ENTRENA DONDE",
                "TODOS LA MIRAN.",
             ]},
        ],
        signs={
            (5, 6): "CIUDAD ECO. LA CUEVA TERMINA, EL RETO EMPIEZA.",
            (18, 10): "TIENDA ECO. PROVISIONES Y CEPO.",
            (17, 12): "GIMNASIO ECO: LIDER HELIA.",
        },
        items=[
            {'x': 20, 'y': 7, 'item': 'panacea', 'qty': 1,
             'flag': 'item_echo_town_panacea'},
        ])

    echo_house = GameMap('echo_house', MAP_ECHO_HOME,
        warps={
            (6, 8): ('echo_town', 7, 11, 'down'),
            (7, 8): ('echo_town', 7, 11, 'down'),
        },
        npcs=[
            {'x': 10, 'y': 6, 'sprite': 'traveler', 'facing': 'left',
             'name': 'VECINA',
             'lines': [
                "MI CASA TIEMBLA",
                "CUANDO ALGUIEN GANA",
                "EN EL GIMNASIO.",
                "ES BUENA SEÑAL.",
             ]},
        ],
        signs={(6, 2): "RADIO ECO: SE OYE AGUA BAJO EL SUELO."})

    echo_shop = GameMap('echo_shop', MAP_ECHO_SHOP,
        warps={
            (8, 9): ('echo_town', 16, 11, 'down'),
            (9, 9): ('echo_town', 16, 11, 'down'),
        },
        npcs=[
            {'x': 8, 'y': 5, 'sprite': 'shop', 'facing': 'down',
             'name': 'TENDERO', 'event': 'shop',
             'lines': [
                "LOS VIAJEROS SALEN",
                "DE LA CUEVA CON",
                "LA MOCHILA VACIA.",
                "YO ARREGLO ESO.",
             ]},
            {'x': 13, 'y': 7, 'sprite': 'static', 'facing': 'left',
             'name': 'CLIENTA',
             'lines': [
                "COMPRO PANACEA",
                "ANTES DE ENTRAR",
                "AL GIMNASIO.",
             ]},
        ],
        signs={(3, 4): "CAJAS DE CEPO Y POCIONES."})

    # === Gimnasio Eco · gimnasio urbano de HELIA ===
    gym = GameMap('gym', MAP_GYM,
        warps={
            (11, 11): ('echo_town', 16, 5, 'down'),
            (12, 11): ('echo_town', 16, 5, 'down'),
        },
        npcs=[
            {'x': 11, 'y': 5, 'sprite': 'leader', 'facing': 'down',
             'name': 'HELIA', 'event': 'gym_battle',
             'lines': [
                "SOY HELIA.",
                "MI GIMNASIO ESTA",
                "ENCIMA DEL ECO.",
                "QUIEN LLEGA AQUI",
                "YA HA CRUZADO",
                "LA RAIZ ENTERA.",
             ]},
            {'x': 8, 'y': 8, 'sprite': 'static', 'facing': 'down',
             'sight': 4,
             'name': 'SILVA', 'event': 'gym_trainer_battle',
             'lines': [
                "¡ALTO!",
                "EN ESTE GIMNASIO",
                "NO SE LLEGA A HELIA",
                "PISANDO SIN MIRAR.",
             ]},
        ],
        signs={(11, 4): "GIMNASIO ECO. EL JARDIN MIRA DE VUELTA."},
    )

    return {'home': home, 'town': town, 'lab': lab,
            'rival_home': rival_home, 'route': route, 'gym': gym,
            'route2': route2, 'echo_town': echo_town,
            'echo_house': echo_house, 'echo_shop': echo_shop}


# ============================================================
# 14. RENDER OVERWORLD
# ============================================================
ITEM_CHEST = _sp("""
xxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx
xxxx########xxxx
xxx#........#xxx
xx#..........#xx
xx############xx
x#oooooooooooo#x
x#oo++++++oooo#x
x#ooo++##++ooo#x
x#oooooooooooo#x
x##############x
xx#++++++++++#xx
xxx#++++++++#xxx
xxxx########xxxx
xxxxx#xxxx#xxxxx
xxxxxxxxxxxxxxxx
""")

def active_map_items(gm, state):
    return [it for it in gm.items if it.get('flag') not in state.flags]

def active_map_npcs(gm, state):
    out = []
    for npc in gm.npcs:
        show_flag = npc.get('show_flag')
        hide_flag = npc.get('hide_flag')
        if show_flag and show_flag not in state.flags:
            continue
        if hide_flag and hide_flag in state.flags:
            continue
        out.append(npc)
    return out

def is_cave_map(gm):
    return gm.name == 'route2'

def base_tile_for(gm, ch):
    if is_cave_map(gm):
        if ch in ('o', ':', ',', 'S', 'X', 'E', '*', 'W'):
            return 'cave_floor'
    if ch in ('_', 'r', 'B', 'C', 'X', 'R', '#', 'O', 't', 'y'):
        return 'floor'
    return 'grass'

def render_world_item(buf, vx, vy, anim_frame=0):
    px = vx * TS
    py = vy * TS
    for sx in range(px + 5, px + 11):
        if 0 <= sx < SW and 0 <= py + 13 < SH:
            if buf[py + 13][sx] < INK_MID:
                buf[py + 13][sx] = INK_MID
    put_sprite(buf, px, py, ITEM_CHEST)

PARTY_ICONS = {
    'flamur': _sp("""
xxxxxxxxx#xxxxxx
xxxxxxxx#.#xxxxx
xxxx####o#xxxxxx
xxx#oooo##xxxxxx
xx#oo#oo#o#xxxxx
xx#oooooooo##xxx
x#ooo++++ooo#xxx
x#oo++++++oo##xx
xx#oooooooo#o#xx
xxx#oooooo###xxx
xxxx########xxxx
xxxx##xxx##xxxxx
xxx##xxxxx##xxxx
xxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx
"""),
    'ondin': _sp("""
xxxxxxxxxxxxxxxx
xxxxxxx#xxxxxxxx
xxxxxx#o#xxxxxxx
xxxxx#ooo#xxxxxx
xxxx#ooooo#xxxxx
xxx#ooooooo#xxxx
xxx#o#ooo#o#xxxx
xx#ooooooooo#xxx
xx#ooo+++ooo#xxx
xxx#ooooooo#xxxx
xxxx#ooooo#xxxxx
xxxxx#####xxxxxx
xxx#xxxxxx#xxxxx
xxxx#xxxx#xxxxxx
xxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx
"""),
    'frondi': _sp("""
xxxxxx#xxx#xxxxx
xxxxx#o#x#o#xxxx
xxxx#ooo#ooo#xxx
xxxxx#o###o#xxxx
xxxxxx##x##xxxxx
xxxxxxx#xxxxxxxx
xxxx#######xxxxx
xxx#ooooooo#xxxx
xxx#o#ooo#o#xxxx
xxx#ooooooo#xxxx
xxxx#o+++o#xxxxx
xxxxx#####xxxxxx
xxxx##xxx##xxxxx
xxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx
"""),
}

def party_icon_sprite(species):
    return PARTY_ICONS.get(species, CREATURE_SPRITES[species]['front'])

def draw_type_mark(buf, px, py, species):
    t = SPECIES[species]['types'][0]
    if t == 'FUEGO':
        draw_line(buf, px + 3, py + 6, px + 5, py + 1, INK_DARK)
        draw_line(buf, px + 5, py + 1, px + 8, py + 6, INK_SHADOW)
        draw_line(buf, px + 2, py + 6, px + 9, py + 6, INK_DARK)
        draw_px(buf, px + 5, py + 4, INK_MID)
    elif t == 'AGUA':
        draw_line(buf, px + 5, py + 1, px + 2, py + 5, INK_DARK)
        draw_line(buf, px + 5, py + 1, px + 8, py + 5, INK_DARK)
        draw_line(buf, px + 2, py + 5, px + 5, py + 8, INK_SHADOW)
        draw_line(buf, px + 8, py + 5, px + 5, py + 8, INK_DARK)
        draw_px(buf, px + 5, py + 5, INK_MID)
    elif t == 'PLANTA':
        draw_line(buf, px + 5, py + 7, px + 5, py + 1, INK_DARK)
        draw_line(buf, px + 5, py + 4, px + 1, py + 2, INK_DARK)
        draw_line(buf, px + 5, py + 4, px + 9, py + 2, INK_SHADOW)
        draw_line(buf, px + 1, py + 2, px + 3, py + 6, INK_MID)
        draw_line(buf, px + 9, py + 2, px + 7, py + 6, INK_MID)

def draw_starter_capsule(buf, px, py, species, pulse=0):
    fill_rect(buf, px + 1, py + 10, 14, 5, INK_LIGHT)
    draw_line(buf, px + 1, py + 10, px + 14, py + 10, INK_DARK)
    draw_line(buf, px + 2, py + 15, px + 13, py + 15, INK_DARK)
    put_sprite(buf, px, py, party_icon_sprite(species))
    if pulse:
        draw_px(buf, px + 7, py - 1, INK_DARK)
        draw_px(buf, px + 13, py + 2, INK_SHADOW)

def draw_empty_starter_slot(buf, px, py):
    fill_rect(buf, px + 1, py + 10, 14, 5, INK_LIGHT)
    draw_line(buf, px + 1, py + 10, px + 14, py + 10, INK_DARK)
    draw_line(buf, px + 2, py + 15, px + 13, py + 15, INK_DARK)
    draw_line(buf, px + 4, py + 12, px + 11, py + 12, INK_SHADOW)
    draw_line(buf, px + 5, py + 13, px + 10, py + 13, INK_MID)

def render_lab_starter_capsules(buf, state, gm, cx, cy, anim_frame):
    if gm.name != 'lab':
        return
    visible_slots = []
    for slot in STARTER_LAB_SLOTS:
        vx, vy = slot['x'] - cx, slot['y'] - cy
        if -1 <= vx < VW and -1 <= vy < VH:
            visible_slots.append((slot, vx, vy))
    if not visible_slots:
        return
    xs = [vx * TS for _, vx, _ in visible_slots]
    ys = [vy * TS for _, _, vy in visible_slots]
    x0, x1 = min(xs), max(xs) + TS
    table_x = max(0, x0 - 5)
    table_w = min(SW, x1 + 5) - table_x
    table_y = min(ys) + 9
    fill_rect(buf, table_x, table_y, table_w, 8, INK_LIGHT)
    for x in range(table_x, table_x + table_w):
        if 0 <= table_y < SH:
            buf[table_y][x] = INK_DARK
        if 0 <= table_y + 7 < SH:
            buf[table_y + 7][x] = INK_DARK
        if 0 <= table_y + 4 < SH and x % 4 < 2:
            buf[table_y + 4][x] = INK_MID
    pulse = anim_frame % 2
    chosen = state.starter_species if 'has_starter' in state.flags else None
    for slot, vx, vy in visible_slots:
        px, py = vx * TS, vy * TS
        if chosen == slot['species']:
            draw_empty_starter_slot(buf, px, py)
        elif chosen is not None:
            draw_starter_capsule(buf, px, py, slot['species'], pulse=0)
        else:
            draw_starter_capsule(buf, px, py, slot['species'], pulse)

def render_street_shop(buf, cx, cy):
    """Pinta un puesto callejero fijo de Villa Brezo detrás del tendero."""
    wx, wy = 18, 5
    px = (wx - cx) * TS
    py = (wy - cy) * TS
    if px >= SW or py >= SH or px + 64 <= 0 or py + 56 <= 0:
        return
    fill_rect(buf, px + 3, py + 2, 58, 10, INK_LIGHT)
    for x in range(px + 4, px + 61):
        if 0 <= x < SW:
            if 0 <= py + 1 < SH:
                buf[py + 1][x] = INK_DARK
            if 0 <= py + 12 < SH:
                buf[py + 12][x] = INK_DARK
    for i, x0 in enumerate(range(px + 5, px + 56, 10)):
        fill_rect(buf, x0, py + 3, 6, 8, INK_MID if i % 2 else INK_BG)
    for x in (px + 5, px + 56):
        fill_rect(buf, x, py + 12, 3, 31, INK_DARK)
    fill_rect(buf, px + 12, py + 37, 42, 9, INK_SHADOW)
    fill_rect(buf, px + 10, py + 34, 46, 5, INK_LIGHT)
    for x in range(px + 10, px + 56):
        if 0 <= x < SW and 0 <= py + 34 < SH:
            buf[py + 34][x] = INK_DARK
    for i, item_x in enumerate((px + 16, px + 27, px + 39)):
        fill_rect(buf, item_x, py + 29 + (i % 2), 7, 5, INK_MID)
        for x in range(item_x, item_x + 7):
            if 0 <= x < SW and 0 <= py + 29 + (i % 2) < SH:
                buf[py + 29 + (i % 2)][x] = INK_DARK

def render_overworld(buf, state, gm, anim_frame):
    cx = max(0, min(state.x - VW//2, gm.w - VW))
    cy = max(0, min(state.y - VH//2, gm.h - VH))

    # Pinta cada tile (capa base = hierba/suelo, después overlay)
    for vy in range(VH):
        for vx in range(VW):
            wx, wy = cx + vx, cy + vy
            ch = gm.tile(wx, wy)
            put_tile(buf, vx, vy, base_tile_for(gm, ch))
            if ch == 'T':
                put_tile(buf, vx, vy, 'tree')
            elif ch == 'a':
                left  = gm.tile(wx-1, wy) == 'a'
                right = gm.tile(wx+1, wy) == 'a'
                if not left:    sp = 'roof_tl'
                elif not right: sp = 'roof_tr'
                else:           sp = 'roof_t'
                put_tile(buf, vx, vy, sp)
            elif ch == 'b':
                up = gm.tile(wx, wy-1)
                if up == 'a':
                    # primera fila bajo el tejado: pon ventana al medio si no hay puerta cerca
                    left = gm.tile(wx-1, wy)
                    right = gm.tile(wx+1, wy)
                    door_below = gm.tile(wx, wy+1) == 'c'
                    if left == 'b' and right == 'b' and not door_below:
                        put_tile(buf, vx, vy, 'window')
                    else:
                        put_tile(buf, vx, vy, 'wall')
                else:
                    put_tile(buf, vx, vy, 'wall')
            elif ch == 'c':
                put_tile(buf, vx, vy, 'door')
            elif ch == 'W':
                put_tile(buf, vx, vy, 'water_a' if anim_frame else 'water')
            elif ch == ',':
                put_tile(buf, vx, vy,
                         'glow_moss' if is_cave_map(gm) else 'tall_grass')
            elif ch == 'F':
                put_tile(buf, vx, vy, 'flower', transparent=True)
            elif ch == 'S':
                put_tile(buf, vx, vy,
                         'stone_plaque' if is_cave_map(gm) else 'sign',
                         transparent=True)
            elif ch == '#':
                put_tile(buf, vx, vy, 'wall_in')
            elif ch == '-':
                put_tile(buf, vx, vy, 'fence', transparent=True)
            elif ch == 'P':
                put_tile(buf, vx, vy, 'path')
            elif ch == 'r':
                put_tile(buf, vx, vy, 'rug')
            elif ch == 'B':
                put_tile(buf, vx, vy, 'bed_top')
            elif ch == 'C':
                put_tile(buf, vx, vy, 'bed_bot')
            elif ch == 'X':
                put_tile(buf, vx, vy, 'stairs')
            elif ch == 'E':
                put_tile(buf, vx, vy, 'cave_entry')
            elif ch == 'R':
                put_tile(buf, vx, vy, 'shelf')
            elif ch == 'O':
                put_tile(buf, vx, vy, 'tv')
            elif ch == 't':
                put_tile(buf, vx, vy, 'table', transparent=True)
            elif ch == 'y':
                put_tile(buf, vx, vy, 'chair', transparent=True)
            elif ch == 'm':
                put_tile(buf, vx, vy, 'counter', transparent=True)
            elif ch == 'q':
                put_tile(buf, vx, vy, 'crate', transparent=True)
            elif ch == 'o':
                put_tile(buf, vx, vy, 'cave')
            elif ch == '*':
                put_tile(buf, vx, vy, 'crystal', transparent=True)

    if gm.name == 'town':
        render_street_shop(buf, cx, cy)
    render_lab_starter_capsules(buf, state, gm, cx, cy, anim_frame)

    for it in active_map_items(gm, state):
        ivx = it['x'] - cx
        ivy = it['y'] - cy
        if -1 <= ivx < VW and -1 <= ivy < VH:
            render_world_item(buf, ivx, ivy, anim_frame)

    # NPCs
    world_sprite_scale = SPRITE_SCALE
    for n in active_map_npcs(gm, state):
        nvx = n['x'] - cx
        nvy = n['y'] - cy
        if -2 <= nvx < VW and -2 <= nvy < VH:
            sprite = npc_sprite(n['sprite'], n.get('facing', 'down'))
            # sombra
            sh_y = nvy * TS + 14
            for sx in range(nvx * TS + 4, nvx * TS + 12):
                if 0 <= sx < SW and 0 <= sh_y < SH:
                    v = buf[sh_y][sx]
                    if v < 2:
                        buf[sh_y][sx] = 2
            put_sprite(buf, nvx * TS, nvy * TS, sprite,
                       scale=world_sprite_scale)

    # Jugador · sombra sutil bajo los pies + sprite
    pvx = state.x - cx
    pvy = state.y - cy
    shadow_y = pvy * TS + 14
    for sx in range(pvx * TS + 4, pvx * TS + 12):
        if 0 <= sx < SW and 0 <= shadow_y < SH:
            v = buf[shadow_y][sx]
            if v < 2:
                buf[shadow_y][sx] = 2
    psprite = PLAYER[(state.facing, anim_frame % 2)]
    put_sprite(buf, pvx * TS, pvy * TS, psprite,
               scale=world_sprite_scale)


# ============================================================
# 15. DIALOG · cuadro inferior con efecto typewriter
# ============================================================
def wrap_text(text, max_chars=18):
    """Envuelve texto a máx N caracteres por línea respetando palabras."""
    out = []
    for raw in text.split('\n'):
        words = raw.split(' ')
        cur = ''
        for w in words:
            if not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= max_chars:
                cur += ' ' + w
            else:
                out.append(cur)
                cur = w
        if cur:
            out.append(cur)
    return out


# ============================================================
# Transiciones de pantalla (pre-combate, warp, fade)
# ============================================================
class Transition:
    """Efecto visual superpuesto al buffer. Cuando termina ejecuta `after`.

    Tipos:
      'flash_wipe' — 4 inversiones rápidas + wipe en caja desde los bordes
                     (el clásico pre-combate). Duración recomendada ~1.1 s.
      'fade_in'    — desvela la pantalla desde negro (dither ordenado).
      'fade_out'   — ennegrece la pantalla con dither ordenado.
    """
    # Matriz de dither 4x4 (Bayer) — valores 0..15
    _BAYER = [
        [ 0,  8,  2, 10],
        [12,  4, 14,  6],
        [ 3, 11,  1,  9],
        [15,  7, 13,  5],
    ]

    def __init__(self, kind='flash_wipe', duration=1.1, after=None):
        self.kind = kind
        self.start = time.time()
        self.duration = duration
        self.after = after
        self.done = False
        self._fired = False

    def progress(self):
        if self.done:
            return 1.0
        p = (time.time() - self.start) / max(0.001, self.duration)
        return min(1.0, max(0.0, p))

    def tick(self):
        if self.progress() >= 1.0 and not self._fired:
            self._fired = True
            self.done = True
            if self.after:
                self.after()

    def apply(self, buf):
        p = self.progress()
        if self.kind == 'flash_wipe':
            if p < 0.38:
                # Inversiones de paleta rápidas (18 Hz)
                elapsed = time.time() - self.start
                if int(elapsed * 18) % 2 == 0:
                    for y in range(SH):
                        row = buf[y]
                        for x in range(SW):
                            row[x] = MAX_INK - row[x]
            elif p < 0.82:
                # wipe en caja: 4 bandas negras crecen desde los bordes
                q = (p - 0.38) / 0.44
                bx = int(SW // 2 * q)
                by = int(SH // 2 * q)
                for y in range(by):
                    row = buf[y]
                    for x in range(SW):
                        row[x] = INK_DARK
                for y in range(SH - by, SH):
                    row = buf[y]
                    for x in range(SW):
                        row[x] = INK_DARK
                for y in range(by, SH - by):
                    row = buf[y]
                    for x in range(bx):
                        row[x] = INK_DARK
                    for x in range(SW - bx, SW):
                        row[x] = INK_DARK
            else:
                # Hold en negro
                for y in range(SH):
                    row = buf[y]
                    for x in range(SW):
                        row[x] = INK_DARK
        elif self.kind == 'fade_out':
            threshold = int(p * 16)
            for y in range(SH):
                row = buf[y]
                for x in range(SW):
                    if self._BAYER[y & 3][x & 3] < threshold:
                        row[x] = INK_DARK
        elif self.kind == 'fade_in':
            threshold = int((1.0 - p) * 16)
            for y in range(SH):
                row = buf[y]
                for x in range(SW):
                    if self._BAYER[y & 3][x & 3] < threshold:
                        row[x] = INK_DARK


class EvolutionScene:
    """Cinemática de evolución: sprite antiguo → flicker → sprite nuevo.
    El jugador puede cancelar con B durante el flicker. `after(cancelled)`
    se llama al finalizar."""

    def __init__(self, beast, new_species, after=None):
        self.beast = beast
        self.old_species = beast.species
        self.new_species = new_species
        self.after = after
        self.start = time.time()
        self.duration = 4.5
        self.done = False
        self.cancelled = False

    def tick(self, key):
        if self.done:
            return
        if key == 'B':
            self.cancelled = True
            self._finish()
            return
        if time.time() - self.start >= self.duration:
            self._finish()

    def _finish(self):
        self.done = True
        if not self.cancelled:
            self.beast.evolve_into(self.new_species)
        if self.after:
            self.after(self.cancelled)

    def _silhouette(self, buf, px, py, sprite, color):
        for y, row in enumerate(sprite):
            for x, v in enumerate(row):
                if v == 0: continue
                if 0 <= py + y < SH and 0 <= px + x < SW:
                    buf[py + y][px + x] = color

    def render(self, buf):
        t = time.time() - self.start
        p = min(1.0, t / self.duration)
        fill_rect(buf, 0, 0, SW, SH, 0)
        old_sprite = CREATURE_SPRITES[self.old_species]['front']
        sx, sy = (SW - len(old_sprite[0])) // 2, (SH - len(old_sprite)) // 2 - 8
        if p < 0.12:
            put_sprite(buf, sx, sy, old_sprite)
            msg = "¿EVOLUCIONANDO?"
        elif p < 0.88:
            # Flicker de silueta cada vez más rápido
            freq = 3 + (p - 0.12) * 18
            phase = int(t * freq) % 2
            sp_key = self.old_species if phase == 0 else self.new_species
            sp = CREATURE_SPRITES[sp_key]['front']
            color = INK_DARK if phase == 0 else INK_MID
            self._silhouette(buf, sx, sy, sp, color)
            msg = "..."
        else:
            new_sprite = CREATURE_SPRITES[self.new_species]['front']
            sx = (SW - len(new_sprite[0])) // 2
            put_sprite(buf, sx, sy, new_sprite)
            msg = f"¡{SPECIES[self.new_species]['name']}!"
        tw = text_width(msg)
        put_text(buf, (SW - tw) // 2, SH - 16, msg)
        if 0.12 < p < 0.88:
            put_text(buf, SW - 42, 4, 'B:CANCEL')


class TradeScene:
    """Pantalla de intercambio con seleccion, animacion y cierre dialogado."""

    def __init__(self, state, give_species, receive_species, npc_name='COLEC.',
                 flag=None, after=None):
        self.state = state
        self.give_species = give_species
        self.receive_species = receive_species
        self.npc_name = npc_name
        self.flag = flag
        self.after = after
        self.candidates = [i for i, b in enumerate(state.team)
                           if b.species == give_species]
        self.idx = 0
        self.mode = 'select'
        self.start = 0.0
        self.dialog = None
        self.done = False
        self._mutated = False
        self._old_name = SPECIES[give_species]['name']
        self._new_beast = None
        self._pulse_sfx = 0

    def _selected_team_idx(self):
        if not self.candidates:
            return None
        self.idx = max(0, min(self.idx, len(self.candidates) - 1))
        return self.candidates[self.idx]

    def _selected_beast(self):
        ti = self._selected_team_idx()
        if ti is None or ti >= len(self.state.team):
            return None
        return self.state.team[ti]

    def _finish_trade(self):
        if self._mutated:
            return
        old = self._selected_beast()
        if old is None or old.species != self.give_species:
            self.dialog = Dialog(["EL INTERCAMBIO",
                                  "YA NO ES POSIBLE."])
            self.mode = 'done'
            return
        team_idx = self._selected_team_idx()
        self._old_name = old.name
        self._new_beast = Beast(self.receive_species, max(5, old.level))
        self.state.team[team_idx] = self._new_beast
        self.state.caught.add(self.receive_species)
        self.state.seen.add(self.receive_species)
        if self.flag:
            self.state.flags.add(self.flag)
        self._mutated = True
        play_sfx('confirm')
        self.dialog = Dialog([
            "¡INTERCAMBIO COMPLETO!",
            f"¡RECIBES A {self._new_beast.name}!",
            f"{self._old_name} SE VA",
            f"CON {self.npc_name}.",
        ])
        self.mode = 'done'

    def tick(self, key):
        if self.done:
            return True
        if self.mode == 'select':
            if not self.candidates:
                self.dialog = Dialog(["NO HAY FAMULO",
                                      "PARA CAMBIAR."])
                self.mode = 'done'
                return False
            if key == 'UP':
                self.idx = (self.idx - 1) % len(self.candidates)
                play_sfx('cursor')
            elif key == 'DOWN':
                self.idx = (self.idx + 1) % len(self.candidates)
                play_sfx('cursor')
            elif key == 'B':
                play_sfx('cancel')
                self.dialog = Dialog(["NO SE HACE",
                                      "EL CAMBIO."])
                self.mode = 'done'
            elif key == 'A':
                play_sfx('confirm')
                self.start = time.time()
                self.mode = 'anim'
                self._pulse_sfx = 0
            return False
        if self.mode == 'anim':
            elapsed = time.time() - self.start
            pulse = int(elapsed / 0.34)
            if pulse != self._pulse_sfx and elapsed < 3.2:
                self._pulse_sfx = pulse
                play_sfx('click')
            if elapsed >= 3.75:
                self._finish_trade()
            return False
        if self.mode == 'done':
            if self.dialog:
                self.dialog.tick(key)
                if self.dialog.done:
                    self.done = True
                    if self.after:
                        self.after()
                    return True
            else:
                self.done = True
                return True
            return False
        return False

    def is_animating(self):
        if self.mode == 'anim':
            return True
        return bool(self.dialog and self.dialog.is_animating())

    def _put_centered(self, buf, text, y):
        put_text(buf, (SW - text_width(text)) // 2, y, text, color=INK_DARK)

    def _silhouette(self, buf, px, py, sprite, color):
        for y, row in enumerate(sprite):
            for x, v in enumerate(row):
                if v == 0:
                    continue
                if 0 <= px + x < SW and 0 <= py + y < SH:
                    buf[py + y][px + x] = color

    def _draw_trade_sparks(self, buf, t, strong=False):
        q = max(0.0, min(1.0, t))
        cx, cy = SW // 2, 58
        draw_capture_ring(buf, cx, cy, 7 + int(q * 15),
                          INK_DARK if strong else INK_MID)
        for i, (dx, dy) in enumerate(((-20, -8), (20, -8), (-16, 14), (16, 14))):
            p = max(0.0, min(1.0, q * 1.4 - i * 0.18))
            if p <= 0:
                continue
            x = cx + int(dx * (1 - p))
            y = cy + int(dy * (1 - p))
            draw_star(buf, x, y, 3, INK_DARK if i % 2 == 0 else INK_SHADOW)

    def _draw_trade_machine(self, buf, t):
        # Dos terminales y un cable central con pulso alterno.
        for x in range(22, SW - 22):
            color = INK_DARK if (x + int(t * 24)) % 12 < 6 else INK_SHADOW
            buf[64][x] = color
            if x % 9 in (0, 1):
                buf[65][x] = INK_MID
        draw_box(buf, 8, 38, 48, 52, fill=INK_BG, border=INK_DARK)
        draw_box(buf, SW - 56, 38, 48, 52, fill=INK_BG, border=INK_DARK)
        for px in (18, SW - 46):
            draw_capture_ring(buf, px + 14, 64, 18, INK_MID)
            draw_capture_ring(buf, px + 14, 64, 10, INK_SHADOW)
            if int(t * 8) % 2 == 0:
                draw_star(buf, px + 14, 64, 4, INK_DARK)

    def _draw_trade_capsule(self, buf, cx, cy, closed=True):
        draw_capture_ring(buf, cx, cy, 8, INK_DARK)
        draw_line(buf, cx - 7, cy, cx + 7, cy, INK_DARK)
        fill_rect(buf, cx - 4, cy - 3, 9, 3, INK_LIGHT)
        fill_rect(buf, cx - 4, cy + 1, 9, 3, INK_MID)
        if closed:
            draw_px(buf, cx, cy, INK_DARK)
        else:
            draw_line(buf, cx - 5, cy - 7, cx + 5, cy - 11, INK_DARK)
            draw_line(buf, cx - 5, cy + 7, cx + 5, cy + 11, INK_DARK)

    def _put_sprite_centered(self, buf, cx, cy, sprite):
        h = len(sprite)
        w = len(sprite[0]) if h else 0
        put_sprite(buf, cx - w // 2, cy - h // 2, sprite)

    def _render_select(self, buf):
        old = self._selected_beast()
        receive_level = max(5, old.level if old else 5)
        draw_box(buf, 4, 4, SW - 8, SH - 8, fill=0, border=INK_DARK)
        self._put_centered(buf, 'CAMBIO DE FAMULO', 10)
        for y in range(26, 108):
            buf[y][SW // 2] = INK_DARK
        put_text(buf, 12, 24, 'TU RATIN', color=INK_DARK)
        put_text(buf, 94, 24, 'RECIBES', color=INK_DARK)
        if old:
            put_sprite(buf, 14, 35, CREATURE_SPRITES[old.species]['front'])
            put_text(buf, 17, 93, old.name[:8], color=INK_DARK)
            put_text(buf, 17, 102, f'NV{old.level}', color=INK_DARK)
        else:
            put_text(buf, 15, 58, 'RATIN?', color=INK_DARK)
        put_sprite(buf, 92, 35, CREATURE_SPRITES[self.receive_species]['front'])
        put_text(buf, 97, 93, SPECIES[self.receive_species]['name'][:8],
                 color=INK_DARK)
        put_text(buf, 97, 102, f'NV{receive_level}', color=INK_DARK)
        draw_box(buf, 12, 111, SW - 24, 24, fill=INK_BG, border=INK_DARK)
        if len(self.candidates) > 1:
            put_text(buf, 21, 117, 'UP/DN RATIN', color=INK_DARK)
            put_text(buf, 21, 126, 'A:ENTREGAR B:NO', color=INK_DARK)
        else:
            self._put_centered(buf, 'A:ENTREGAR RATIN', 117)
            self._put_centered(buf, 'B:NO', 126)

    def _render_anim(self, buf):
        old = self._selected_beast()
        old_species = old.species if old else self.give_species
        old_sprite = CREATURE_SPRITES[old_species]['front']
        new_sprite = CREATURE_SPRITES[self.receive_species]['front']
        t = time.time() - self.start
        draw_box(buf, 4, 4, SW - 8, SH - 8, fill=0, border=INK_DARK)
        self._put_centered(buf, 'INTERCAMBIO', 10)
        self._draw_trade_machine(buf, t)
        left_cx, right_cx, cy = 32, 128, 64
        if t < 0.55:
            self._put_sprite_centered(buf, left_cx, cy, old_sprite)
            self._put_sprite_centered(buf, right_cx, cy, new_sprite)
            put_text(buf, 20, 112, 'PREPARANDO CAMBIO')
        elif t < 1.45:
            p = (t - 0.55) / 0.90
            x = int(left_cx + (SW // 2 - left_cx) * p)
            y = int(cy - math.sin(p * math.pi) * 10)
            self._draw_trade_capsule(buf, x, y)
            self._silhouette(buf, right_cx - 28, cy - 28, new_sprite, INK_MID)
            put_text(buf, 25, 112, 'RATIN SALE')
        elif t < 2.25:
            p = (t - 1.45) / 0.80
            phase = int(t * 16) % 2
            sprite = old_sprite if phase == 0 else new_sprite
            self._silhouette(buf, SW // 2 - 28, 36, sprite,
                             INK_DARK if phase == 0 else INK_SHADOW)
            self._draw_trade_sparks(buf, p, strong=True)
            put_text(buf, 42, 112, 'CONECTANDO...')
        elif t < 3.25:
            p = (t - 2.25) / 1.00
            x = int(right_cx + (left_cx - right_cx) * p)
            y = int(cy - math.sin(p * math.pi) * 10)
            self._draw_trade_capsule(buf, x, y)
            self._silhouette(buf, right_cx - 28, cy - 28, old_sprite, INK_MID)
            if p > 0.62:
                self._put_sprite_centered(buf, left_cx, cy, new_sprite)
            put_text(buf, 20, 112,
                     f"LLEGA {SPECIES[self.receive_species]['name']}"[:18])
            self._draw_trade_sparks(buf, p)
        else:
            self._put_sprite_centered(buf, left_cx, cy, new_sprite)
            self._silhouette(buf, right_cx - 28, cy - 28, old_sprite, INK_MID)
            draw_star(buf, left_cx, cy - 27, 7, INK_DARK)
            self._put_centered(buf,
                               f"{SPECIES[self.receive_species]['name']} SE UNE"[:18],
                               112)

    def render(self, buf):
        fill_rect(buf, 0, 0, SW, SH, INK_BG)
        if self.mode == 'select':
            self._render_select(buf)
        elif self.mode == 'anim':
            self._render_anim(buf)
        else:
            draw_box(buf, 4, 4, SW - 8, SH - 8, fill=0, border=INK_DARK)
            if self._new_beast:
                put_sprite(buf, 52, 24, CREATURE_SPRITES[self.receive_species]['front'])
            self._put_centered(buf, 'INTERCAMBIO', 10)
        if self.dialog:
            self.dialog.render(buf)


class Dialog:
    def __init__(self, lines, after=None):
        # acepta list[str] o str con \n; envuelve cada línea automáticamente
        if isinstance(lines, str):
            lines = [lines]
        wrapped = []
        for L in lines:
            wrapped.extend(wrap_text(L, max_chars=18))
        self.lines = wrapped
        self.idx = 0     # línea actual (par)
        self.char = 0    # caracteres revelados
        self.last_tick = time.time()
        self.done = False
        self.after = after
        self.blink = 0
        self.blink_t = time.time()

    def is_animating(self):
        line_a = self.lines[self.idx] if self.idx < len(self.lines) else ''
        line_b = self.lines[self.idx + 1] if self.idx + 1 < len(self.lines) else ''
        return self.char < len(line_a) + 1 + len(line_b)

    def render(self, buf):
        # caja fondo blanco (paleta 0) con borde oscuro
        bx, by, bw, bh = 4, SH - 36, SW - 8, 32
        draw_box(buf, bx, by, bw, bh, fill=0, border=4)
        # 2 líneas visibles a la vez
        line_a = self.lines[self.idx] if self.idx < len(self.lines) else ''
        line_b = self.lines[self.idx + 1] if self.idx + 1 < len(self.lines) else ''
        shown_a = line_a[:self.char] if self.char <= len(line_a) else line_a
        shown_b = ''
        if self.char > len(line_a):
            shown_b = line_b[:self.char - len(line_a) - 1]
        put_text(buf, bx + 6, by + 6, shown_a, color=4)
        put_text(buf, bx + 6, by + 16, shown_b, color=4)
        # ▼ parpadeante cuando línea(s) reveladas
        full_a_done = self.char >= len(line_a)
        full_b_done = self.char >= len(line_a) + 1 + len(line_b)
        ready = (self.idx + 1 >= len(self.lines) and full_a_done) or full_b_done
        if ready:
            if time.time() - self.blink_t > 0.4:
                self.blink ^= 1
                self.blink_t = time.time()
            if self.blink:
                put_text(buf, bx + bw - 12, by + bh - 10, '▼', color=4)

    def tick(self, key):
        # avance automatico de caracteres
        line_a = self.lines[self.idx] if self.idx < len(self.lines) else ''
        line_b = self.lines[self.idx + 1] if self.idx + 1 < len(self.lines) else ''
        total_chars = len(line_a) + 1 + len(line_b)
        # acelerar si pulsas A
        if key in ('A', 'B'):
            if self.char < total_chars:
                self.char = total_chars
                return
            # pasar página
            self.idx += 2
            self.char = 0
            if self.idx >= len(self.lines):
                self.done = True
            return
        # tick temporizador
        now = time.time()
        if self.char < total_chars and now - self.last_tick > 0.025:
            self.char += 1
            self.last_tick = now
            # bip del typewriter cada 6 caracteres (equilibra feedback vs ruido)
            if self.char % 6 == 0:
                play_sfx('textbox')


# ============================================================
# 15b. MENÚS · MainMenu (START), TeamMenu, TeamDetail, BagMenu
# ============================================================
class MainMenu:
    """Menú principal (se abre con START). Contiene submenús."""
    OPTS = ['OBJETIVO', 'EQUIPO', 'MOCHILA', 'BESTIARIO', 'GUARDAR', 'SALIR']

    def __init__(self, state):
        self.state = state
        self.idx = 0
        self.sub = None         # TeamMenu, BagMenu, BestiaryMenu…
        self.toast = None       # Dialog efímero de confirmación

    def tick(self, key):
        if self.toast:
            self.toast.tick(key)
            if self.toast.done:
                self.toast = None
            return False
        if self.sub:
            if self.sub.tick(key):
                self.sub = None
            return False
        n = len(self.OPTS)
        if key == 'UP':
            self.idx = (self.idx - 1) % n; play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % n; play_sfx('cursor')
        elif key == 'A':
            play_sfx('confirm')
            if self.idx == 0:
                self.toast = Dialog(story_objective_lines(self.state))
            elif self.idx == 1:
                self.sub = TeamMenu(self.state)
            elif self.idx == 2:
                self.sub = BagMenu(self.state, in_battle=False)
            elif self.idx == 3:
                self.sub = BestiaryMenu(self.state)
            elif self.idx == 4:
                ok, _ = save_game(self.state)
                if ok:
                    self.toast = Dialog(['¡PARTIDA GUARDADA!'])
                else:
                    self.toast = Dialog(['ERROR AL GUARDAR.',
                                         'REVISA PERMISOS.'])
            elif self.idx == 5:
                return True
        elif key == 'B':
            play_sfx('cancel')
            return True
        return False

    def render(self, buf):
        if self.sub:
            self.sub.render(buf)
            return
        bx, by, bw, bh = SW - 78, 4, 74, 82
        draw_box(buf, bx, by, bw, bh, fill=0, border=4)
        put_text(buf, bx + 25, by + 4, 'MENU', color=4)
        for i, opt in enumerate(self.OPTS):
            y = by + 14 + i * 9
            put_text(buf, bx + 12, y, opt)
            if i == self.idx:
                put_text(buf, bx + 4, y, '►')
        ins = len(self.state.badges)
        put_text(buf, bx + 4, by + bh - 8, f'INS:{ins}')
        if self.toast:
            self.toast.render(buf)


class BestiaryMenu:
    """Lista de especies. Capturadas muestran sprite + stats base; vistas
    sólo silueta y '???'; desconocidas sólo '---'."""

    def __init__(self, state):
        self.state = state
        # Orden canónico: orden de definición en SPECIES
        self.order = list(SPECIES.keys())
        self.idx = 0

    def tick(self, key):
        n = len(self.order)
        if key == 'UP':
            self.idx = (self.idx - 1) % n; play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % n; play_sfx('cursor')
        elif key in ('A', 'B'):
            play_sfx('cancel'); return True
        return False

    def _silhouette(self, buf, px, py, sprite, color):
        for y, row in enumerate(sprite):
            for x, v in enumerate(row):
                if v == 0: continue
                if 0 <= py + y < SH and 0 <= px + x < SW:
                    buf[py + y][px + x] = color

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        put_text(buf, 8, 6, 'BESTIARIO')
        n_total = len(self.order)
        n_seen = len(self.state.seen)
        n_caught = len(self.state.caught)
        put_text(buf, SW - 58, 6, f'{n_caught}/{n_total}')
        # Lista a la izquierda
        visible = 5
        start = max(0, min(self.idx - visible // 2, n_total - visible))
        for i in range(visible):
            sp_idx = start + i
            if sp_idx >= n_total: break
            sp = self.order[sp_idx]
            name = SPECIES[sp]['name']
            if sp in self.state.caught:
                label = f'#{sp_idx+1:02} {name}'
            elif sp in self.state.seen:
                label = f'#{sp_idx+1:02} ???'
            else:
                label = f'#{sp_idx+1:02} ---'
            y = 20 + i * 10
            if sp_idx == self.idx:
                put_text(buf, 5, y, '►')
            put_text(buf, 12, y, label)
        # Detalle a la derecha
        sp = self.order[self.idx]
        dx = SW // 2 + 4
        # separador
        for y in range(14, SH - 14):
            buf[y][SW // 2] = INK_DARK
        if sp in self.state.seen or sp in self.state.caught:
            sprite = CREATURE_SPRITES[sp]['front']
            if sp in self.state.caught:
                put_sprite(buf, dx, 18, sprite)
            else:
                self._silhouette(buf, dx, 18, sprite, 3)
            d = SPECIES[sp]
            info_y = 82 if len(sprite) > 40 else 54
            if sp in self.state.caught:
                put_text(buf, dx, info_y, d['name'])
                put_text(buf, dx, info_y + 8, f"TIPO {'/'.join(d['types'])}")
                put_text(buf, dx, info_y + 16, f"HP {d['base_hp']:>3}")
                put_text(buf, dx, info_y + 24, f"ATK {d['base_atk']:>2}")
            else:
                put_text(buf, dx, info_y, '???')
                put_text(buf, dx, info_y + 8, 'DATOS INCOMPLETOS')
        else:
            put_text(buf, dx, 40, 'DESCONOCIDO')
        put_text(buf, 8, SH - 10, 'B: VOLVER')


class StarterMenu:
    """Selector de fámulo inicial."""

    def __init__(self, state, after=None):
        self.state = state
        self.after = after
        self.idx = 0
        self.msg = None

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            if self.msg.done:
                self.msg = None
            return False
        if key in ('LEFT', 'UP'):
            self.idx = (self.idx - 1) % len(STARTER_OPTIONS)
            play_sfx('cursor')
        elif key in ('RIGHT', 'DOWN'):
            self.idx = (self.idx + 1) % len(STARTER_OPTIONS)
            play_sfx('cursor')
        elif key == 'B':
            self.msg = Dialog(["ELIGE UN FAMULO",
                               "PARA EMPEZAR."])
        elif key == 'A':
            sp = STARTER_OPTIONS[self.idx]
            if 'has_starter' not in self.state.flags:
                self.state.team.append(Beast(sp, 5))
                self.state.flags.add('has_starter')
                self.state.flags.add(f'starter_{sp}')
                self.state.starter_species = sp
                self.state.caught.add(sp)
                self.state.seen.add(sp)
            play_sfx('confirm')
            if self.after:
                self.after(sp)
            return True
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        put_text(buf, 8, 6, 'ELIGE TU FAMULO')
        for i, sp in enumerate(STARTER_OPTIONS):
            y = 28 + i * 18
            if i == self.idx:
                put_text(buf, 14, y, '►')
            put_text(buf, 24, y, SPECIES[sp]['name'])

        sp = STARTER_OPTIONS[self.idx]
        d = SPECIES[sp]
        put_sprite(buf, 98, 26, CREATURE_SPRITES[sp]['front'],
                   scale=SPRITE_SCALE)
        for x in range(12, SW - 12):
            buf[92][x] = INK_DARK
        put_text(buf, 14, 102, d['name'])
        put_text(buf, 14, 112, STARTER_NOTES[sp][:13])
        put_text(buf, 14, 122, f"TIPO {'/'.join(d['types'])}"[:18])
        put_text(buf, 102, 102, f"PV {d['base_hp']:>2}")
        put_text(buf, 102, 112, f"ATQ {d['base_atk']:>2}")
        put_text(buf, 102, 122, f"VEL {d['base_spe']:>2}")
        put_text(buf, 14, SH - 12, 'A:ELEGIR  B:INFO')
        if self.msg:
            self.msg.render(buf)


class StarterInspectScene:
    """Eleccion de inicial desde las capsulas del laboratorio."""

    def __init__(self, state, initial_species, after=None):
        self.state = state
        self.after = after
        self.species = initial_species if initial_species in STARTER_OPTIONS else STARTER_OPTIONS[0]
        self.done = False
        self.msg = None

    def _choose(self):
        sp = self.species
        if 'has_starter' not in self.state.flags:
            self.state.team.append(Beast(sp, 5))
            self.state.flags.add('has_starter')
            self.state.flags.add(f'starter_{sp}')
            self.state.starter_species = sp
            self.state.caught.add(sp)
            self.state.seen.add(sp)
        play_sfx('confirm')
        self.done = True
        if self.after:
            self.after(sp)

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            if self.msg.done:
                self.msg = None
            return False
        if key in ('LEFT', 'RIGHT', 'UP', 'DOWN'):
            play_sfx('cancel')
            self.msg = Dialog(["MIRA ESTA CAPSULA",
                               "EN CONCRETO."])
        elif key == 'B':
            play_sfx('cancel')
            self.done = True
            return True
        elif key == 'A':
            self._choose()
            return True
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        sp = self.species
        d = SPECIES[sp]
        put_text(buf, 12, 8, 'ESTA CAPSULA')
        draw_box(buf, 12, 24, 28, 28, fill=INK_LIGHT, border=INK_DARK)
        put_sprite(buf, 18, 30, party_icon_sprite(sp))
        put_text(buf, 52, 27, d['name'])
        put_text(buf, 52, 39, f"TIPO {d['types'][0]}")
        put_text(buf, 52, 51, STARTER_NOTES[sp][:13])
        put_sprite(buf, 14, 66, CREATURE_SPRITES[sp]['front'])
        put_text(buf, 80, 72, f"PV  {d['base_hp']:>2}")
        put_text(buf, 80, 84, f"ATQ {d['base_atk']:>2}")
        put_text(buf, 80, 96, f"DEF {d['base_def']:>2}")
        put_text(buf, 80, 108, f"VEL {d['base_spe']:>2}")
        draw_box(buf, 8, SH - 20, SW - 16, 16, fill=INK_BG, border=INK_DARK)
        put_text(buf, 18, SH - 14, 'A:ELEGIR ESTE  B:NO')
        if self.msg:
            self.msg.render(buf)


class LabIntroCutscene:
    """Entrada guiada al laboratorio: el profesor te lleva hasta la mesa."""

    def __init__(self, game):
        self.game = game
        self.state = game.state
        self.gm = game.gm
        self.prof = next(
            (n for n in self.gm.npcs if n.get('event') == 'gift_starter'),
            None,
        )
        self.prof_home = None
        if self.prof:
            self.prof_home = (
                self.prof['x'],
                self.prof['y'],
                self.prof.get('facing', 'down'),
            )
        self.done = False
        self.phase = 'greeting'
        self.step_delay = 0.24
        self._last_step = time.time()
        self._path = []
        self._path_idx = 0
        self.dialog = None
        self._place_start()
        self.dialog = Dialog([
            game._fmt("PROF.: ¡{p}!"),
            "TE ESTABA ESPERANDO.",
            "VEN CONMIGO.",
            "NO TE SEPARES.",
        ], after=self._start_follow)

    def _place_start(self):
        # El profesor espera justo al lado de la entrada, no en su mesa.
        self.state.x, self.state.y = 11, 13
        self.state.facing = 'right'
        if self.prof:
            self.prof['x'], self.prof['y'] = 12, 13
            self.prof['facing'] = 'left'

    def _set_pose(self, prof_pose=None, player_pose=None):
        if self.prof and prof_pose:
            self.prof['x'], self.prof['y'], self.prof['facing'] = prof_pose
        if player_pose:
            self.state.x, self.state.y, self.state.facing = player_pose

    def _start_path(self, phase, path):
        self.phase = phase
        self._path = path
        self._path_idx = 0
        self._last_step = 0.0

    def _start_follow(self):
        self.dialog = None
        self._start_path('follow', [
            ((12, 12, 'up'),    (11, 13, 'up')),
            ((11, 12, 'left'),  (11, 13, 'up')),
            ((11, 11, 'up'),    (11, 12, 'up')),
            ((11, 10, 'up'),    (11, 11, 'up')),
            ((11,  9, 'up'),    (11, 10, 'up')),
            ((10,  9, 'left'),  (11,  9, 'up')),
            ((10,  8, 'right'), (11,  8, 'up')),
        ])

    def _start_return(self):
        self.dialog = None
        self._start_path('return', [
            ((10, 7, 'up'), None),
            ((10, 6, 'up'), None),
            ((10, 5, 'up'), None),
            ((11, 5, 'right'), None),
            ((11, 4, 'down'), None),
        ])

    def _finish_follow(self):
        self._set_pose((10, 8, 'right'), (11, 8, 'up'))
        self.phase = 'table_dialog'
        self.dialog = Dialog([
            "PROF.: ESTA ES",
            "LA MESA.",
            "MIRA UNA CAPSULA",
            "DE FRENTE.",
            "CUANDO LO TENGAS",
            "CLARO, PULSA A.",
            "YO VUELVO A MI SITIO.",
        ], after=self._start_return)

    def _finish_return(self):
        if self.prof and self.prof_home:
            self.prof['x'], self.prof['y'], self.prof['facing'] = self.prof_home
        self.state.x, self.state.y = 11, 8
        self.state.facing = 'up'
        self.done = True

    def _advance_path(self):
        if self._path_idx >= len(self._path):
            if self.phase == 'follow':
                self._finish_follow()
            else:
                self._finish_return()
            return
        prof_pose, player_pose = self._path[self._path_idx]
        self._set_pose(prof_pose, player_pose)
        self._path_idx += 1
        self.game.anim_frame = (self.game.anim_frame + 1) % 2
        self.game.water_anim = self.game.anim_frame
        play_sfx('step')

    def tick(self, key):
        if self.done:
            return True
        if self.dialog:
            self.dialog.tick(key)
            if self.dialog.done:
                after = self.dialog.after
                self.dialog = None
                if after:
                    after()
            return False
        now = time.time()
        if self._last_step == 0.0 or now - self._last_step >= self.step_delay:
            self._last_step = now
            self._advance_path()
        return self.done

    def is_animating(self):
        if self.dialog:
            return self.dialog.is_animating()
        return not self.done

    def render_dialog(self, buf):
        if self.dialog:
            self.dialog.render(buf)


class TrainerNoticeScene:
    """Linea de vision clasica: aviso, avance del entrenador y dialogo."""

    def __init__(self, game, npc):
        self.game = game
        self.state = game.state
        self.gm = game.gm
        self.npc = npc
        self.done = False
        self.phase = 'alert'
        self.started = time.time()
        self.last_step = 0.0
        self.step_delay = 0.18
        self._face_each_other()
        play_sfx('confirm')

    def _face_each_other(self):
        dx = self.state.x - self.npc['x']
        dy = self.state.y - self.npc['y']
        if abs(dx) > abs(dy):
            self.npc['facing'] = 'right' if dx > 0 else 'left'
            self.state.facing = 'left' if dx > 0 else 'right'
        elif dy:
            self.npc['facing'] = 'down' if dy > 0 else 'up'
            self.state.facing = 'up' if dy > 0 else 'down'

    def _can_step_to(self, x, y):
        if (x, y) == (self.state.x, self.state.y):
            return False
        npcs = [n for n in active_map_npcs(self.gm, self.state)
                if n is not self.npc]
        return self.gm.walkable(x, y, npcs)

    def _next_step(self):
        dx = self.state.x - self.npc['x']
        dy = self.state.y - self.npc['y']
        if abs(dx) + abs(dy) <= 1:
            return None
        if abs(dx) >= abs(dy) and dx:
            step = (1 if dx > 0 else -1, 0)
        else:
            step = (0, 1 if dy > 0 else -1)
        nx = self.npc['x'] + step[0]
        ny = self.npc['y'] + step[1]
        if self._can_step_to(nx, ny):
            return nx, ny
        if step[0] and dy:
            alt = (self.npc['x'], self.npc['y'] + (1 if dy > 0 else -1))
            if self._can_step_to(*alt):
                return alt
        if step[1] and dx:
            alt = (self.npc['x'] + (1 if dx > 0 else -1), self.npc['y'])
            if self._can_step_to(*alt):
                return alt
        return None

    def _start_dialog(self):
        self._face_each_other()
        self.done = True
        self.game._talk_to(self.npc)

    def tick(self, key):
        if self.done:
            return True
        now = time.time()
        if self.phase == 'alert':
            if now - self.started >= 0.55:
                self.phase = 'walk'
                self.last_step = 0.0
            return False
        if self.last_step and now - self.last_step < self.step_delay:
            return False
        self.last_step = now
        nxt = self._next_step()
        if nxt is None:
            self._start_dialog()
            return True
        old_x, old_y = self.npc['x'], self.npc['y']
        self.npc['x'], self.npc['y'] = nxt
        if nxt[0] > old_x:
            self.npc['facing'] = 'right'
        elif nxt[0] < old_x:
            self.npc['facing'] = 'left'
        elif nxt[1] > old_y:
            self.npc['facing'] = 'down'
        else:
            self.npc['facing'] = 'up'
        self.game.anim_frame = (self.game.anim_frame + 1) % 2
        play_sfx('step')
        return False

    def is_animating(self):
        return not self.done

    def render_dialog(self, buf):
        if self.phase != 'alert':
            return
        cx = max(0, min(self.state.x - VW//2, self.gm.w - VW))
        cy = max(0, min(self.state.y - VH//2, self.gm.h - VH))
        vx = self.npc['x'] - cx
        vy = self.npc['y'] - cy
        px = vx * TS + 4
        py = vy * TS - 12
        if -12 <= px < SW and -12 <= py < SH:
            draw_box(buf, px, py, 9, 11, fill=INK_BG, border=INK_DARK)
            put_text(buf, px + 2, py + 2, '!', color=INK_DARK)


class TeamMenu:
    """Lista del equipo con HP bars.

    Modo overworld: A abre TeamDetail. B vuelve.
    Modo batalla: A intenta cambiar al fámulo seleccionado (consume turno).
                  Si `forced=True` (tras KO) no se puede salir con B.
    """

    def __init__(self, state, in_battle=False, battle=None, forced=False):
        self.state = state
        self.idx = 0
        self.detail = None
        self.in_battle = in_battle
        self.battle = battle
        self.forced = forced
        self.msg = None
        self.moving_idx = None
        self.move_snapshot = None

    def _active_beast(self):
        return self.battle.player_beast if self.in_battle and self.battle else None

    def _can_reorder_idx(self, idx):
        if self.forced:
            self.msg = Dialog(["AHORA DEBES ELEGIR",
                               "QUIEN SALE."])
            return False
        if len(self.state.team) <= 1:
            self.msg = Dialog(["NO HAY OTRO FAMULO",
                               "PARA ORDENAR."])
            return False
        active = self._active_beast()
        if active is not None and self.state.team[idx] is active:
            self.msg = Dialog(["EL FAMULO ACTIVO",
                               "NO SE MUEVE AQUI.",
                               "USA A:CAMBIAR."])
            return False
        return True

    def _start_reorder(self):
        if not self._can_reorder_idx(self.idx):
            return
        self.moving_idx = self.idx
        self.move_snapshot = list(self.state.team)
        play_sfx('confirm')

    def _move_selected(self, delta):
        if self.moving_idx is None:
            return
        target = self.moving_idx + delta
        if target < 0 or target >= len(self.state.team):
            play_sfx('cancel')
            return
        active = self._active_beast()
        if active is not None and self.state.team[target] is active:
            play_sfx('cancel')
            return
        team = self.state.team
        team[self.moving_idx], team[target] = team[target], team[self.moving_idx]
        self.moving_idx = target
        self.idx = target
        play_sfx('cursor')

    def _finish_reorder(self, keep=True):
        if self.moving_idx is None:
            return
        if not keep and self.move_snapshot is not None:
            self.state.team[:] = self.move_snapshot
            self.idx = min(self.idx, len(self.state.team) - 1)
            play_sfx('cancel')
        else:
            play_sfx('confirm')
        self.moving_idx = None
        self.move_snapshot = None

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            if self.msg.done:
                self.msg = None
            return False
        if self.detail:
            if self.detail.tick(key):
                self.detail = None
            return False
        n = len(self.state.team)
        if n == 0:
            if key == 'B' and not self.forced:
                play_sfx('cancel'); return True
            return False
        if self.moving_idx is not None:
            if key == 'UP':
                self._move_selected(-1)
            elif key == 'DOWN':
                self._move_selected(1)
            elif key == 'A':
                self._finish_reorder(keep=True)
            elif key == 'B':
                self._finish_reorder(keep=False)
            return False
        if key == 'UP':
            self.idx = (self.idx - 1) % n; play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % n; play_sfx('cursor')
        elif key in ('LEFT', 'RIGHT'):
            self._start_reorder()
        elif key == 'A':
            play_sfx('confirm')
            if self.in_battle:
                chosen = self.state.team[self.idx]
                if chosen is self.battle.player_beast:
                    self.msg = Dialog([f"¡{chosen.name} YA ESTA FUERA!"])
                elif chosen.hp <= 0:
                    self.msg = Dialog([f"{chosen.name} NO TIENE FUERZAS."])
                else:
                    self.battle.switch_to(self.idx)
                    return True
            else:
                self.detail = TeamDetail(self.state.team[self.idx])
        elif key == 'B':
            if self.forced:
                # No se puede cancelar: necesitas elegir a alguien vivo
                self.msg = Dialog(["¡DEBES ELEGIR",
                                   "OTRO FAMULO!"])
                return False
            play_sfx('cancel')
            return True
        return False

    def render(self, buf):
        if self.detail:
            self.detail.render(buf)
            return
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        title = 'ORDEN' if self.moving_idx is not None else ('CAMBIAR' if self.in_battle else 'EQUIPO')
        put_text(buf, 16, 14, title)
        if not self.state.team:
            put_text(buf, 16, 42, 'NO TIENES FAMULOS.')
            if not self.forced:
                put_text(buf, 16, SH - 18, 'B: VOLVER')
            return
        active = self._active_beast()
        for i, b in enumerate(self.state.team):
            y = 34 + i * 16
            if self.moving_idx == i:
                put_text(buf, 14, y, 'M')
            elif i == self.idx:
                put_text(buf, 14, y, '►')
            marker = '*' if b is active else ' '
            put_text(buf, 26, y, f'{marker}{b.name[:8]:<8}')
            put_text(buf, 82, y, f'NV{b.level}')
            if b.status:
                put_text(buf, 82, y + 8, b.status)
            draw_hp_bar(buf, 104, y + 2, 42, 5, b.hp, b.max_hp)
            put_text(buf, 104, y + 9, f'{b.hp:>2}/{b.max_hp:<2}')
        if self.moving_idx is not None:
            hint = 'UP/DN MOVER A:OK'
        elif self.in_battle:
            hint = 'A:CAMBIAR' if not self.forced else 'ELIGE UNO'
        else:
            hint = 'A:VER <>:ORDEN'
        put_text(buf, 16, SH - 12, hint)
        if self.moving_idx is None and not self.in_battle and not self.forced:
            put_text(buf, 116, SH - 12, 'B:SAL')
        elif self.moving_idx is None and self.in_battle and not self.forced:
            put_text(buf, 104, SH - 12, '<>:ORD')
        elif self.moving_idx is not None:
            put_text(buf, 116, SH - 12, 'B:NO')
        if self.msg:
            self.msg.render(buf)


class TeamDetail:
    """Detalle de un fámulo: sprite, stats y movimientos."""

    def __init__(self, beast):
        self.b = beast

    def tick(self, key):
        if key in ('A', 'B'):
            play_sfx('cancel')
            return True
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        b = self.b
        put_text(buf, 16, 14, b.name)
        put_text(buf, 108, 14, f'NIV {b.level}')
        put_text(buf, 16, 30, f"TIPO {'/'.join(b.types)}")
        put_text(buf, 104, 30, 'B:VOLVER')
        # Sprite a la izquierda
        front = CREATURE_SPRITES[b.species]['front']
        put_sprite(buf, 14, 42, front, scale=SPRITE_SCALE)
        # Stats a la derecha
        x = 86
        put_text(buf, x, 46, f'PV {b.hp}/{b.max_hp}')
        draw_hp_bar(buf, x + 4, 58, 54, 5, b.hp, b.max_hp)
        put_text(buf, x, 68, 'PX')
        draw_xp_bar(buf, x + 18, 70, 40, b)
        put_text(buf, x, 80, f'ATQ {b.atk}')
        put_text(buf, x, 92, f'DEF {b.def_}')
        put_text(buf, x, 104, f'VEL {b.spe}')
        # Movimientos en lista compacta.
        for xx in range(12, SW - 12):
            buf[106][xx] = INK_DARK
        for i, (mk, pp) in enumerate(b.moves):
            m = MOVES[mk]
            y = 114 + i * 9
            put_text(buf, 18, y, m['name'][:12])
            put_text(buf, 104, y, f"PP {pp:>2}/{m['pp']:<2}")


class LearnMoveMenu:
    """Pantalla de olvido de movimiento cuando un fámulo ya sabe 4."""

    def __init__(self, beast, move_key):
        self.beast = beast
        self.move_key = move_key
        self.idx = 0
        self.msg = None

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            return self.msg.done
        total = len(self.beast.moves) + 1
        if key == 'UP':
            self.idx = (self.idx - 1) % total
            play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % total
            play_sfx('cursor')
        elif key == 'A':
            new_name = MOVES[self.move_key]['name']
            play_sfx('confirm')
            if self.idx < len(self.beast.moves):
                old_key = self.beast.moves[self.idx][0]
                old_name = MOVES[old_key]['name']
                self.beast.moves[self.idx] = [self.move_key,
                                              MOVES[self.move_key]['pp']]
                self.msg = Dialog([
                    f"{self.beast.name} OLVIDA",
                    f"{old_name}.",
                    f"¡APRENDE {new_name}!",
                ])
            else:
                self.msg = Dialog([
                    f"{self.beast.name} NO",
                    f"APRENDE {new_name}.",
                ])
        elif key == 'B':
            play_sfx('cancel')
            new_name = MOVES[self.move_key]['name']
            self.msg = Dialog([
                f"{self.beast.name} NO",
                f"APRENDE {new_name}.",
            ])
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        new_name = MOVES[self.move_key]['name']
        put_text(buf, 10, 8, f"{self.beast.name} QUIERE")
        put_text(buf, 10, 18, f"APRENDER {new_name}"[:22])
        put_text(buf, 10, 32, "OLVIDAR CUAL?")
        for i, (mk, pp) in enumerate(self.beast.moves):
            y = 48 + i * 15
            if i == self.idx:
                put_text(buf, 12, y, '►')
            put_text(buf, 24, y, MOVES[mk]['name'][:13])
            put_text(buf, 108, y, f"PP{pp:>2}")
        cancel_i = len(self.beast.moves)
        y = 48 + cancel_i * 15
        if self.idx == cancel_i:
            put_text(buf, 12, y, '►')
        put_text(buf, 24, y, "NO APRENDER")
        put_text(buf, 10, SH - 12, "A:ELEGIR  B:NO")
        if self.msg:
            self.msg.render(buf)


class ShopMenu:
    """Tienda: lista de objetos con precios, compras con state.money."""
    STOCK = ['cepo', 'pocion', 'superpocion', 'panacea']

    def __init__(self, state):
        self.state = state
        self.idx = 0
        self.msg = None

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            if self.msg.done: self.msg = None
            return False
        n = len(self.STOCK)
        if key == 'UP':
            self.idx = (self.idx - 1) % n; play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % n; play_sfx('cursor')
        elif key == 'A':
            k = self.STOCK[self.idx]
            price = ITEMS[k]['price']
            if self.state.money < price:
                self.msg = Dialog(["¡NO TIENES SUFICIENTE",
                                   "DINERO!"])
                return False
            self.state.money -= price
            self.state.bag[k] = self.state.bag.get(k, 0) + 1
            play_sfx('confirm')
            self.msg = Dialog([f"¡COMPRAS 1 {ITEMS[k]['name']}!",
                               f"TE QUEDAN {self.state.money}$."])
            return False
        elif key == 'B':
            play_sfx('cancel')
            return True
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        put_text(buf, 8, 6, 'TIENDA')
        put_text(buf, SW - 52, 6, f'${self.state.money}')
        for i, k in enumerate(self.STOCK):
            y = 18 + i * 10
            name = ITEMS[k]['name']
            price = ITEMS[k]['price']
            if i == self.idx:
                put_text(buf, 5, y, '►')
            put_text(buf, 12, y, f'{name:<12}${price:>3}')
        if 0 <= self.idx < len(self.STOCK):
            desc = ITEMS[self.STOCK[self.idx]]['desc']
            for i, line in enumerate(wrap_text(desc, 20)[:2]):
                put_text(buf, 8, SH - 28 + i * 8, line)
        put_text(buf, 8, SH - 10, 'A:COMPRAR  B:SALIR')
        if self.msg:
            self.msg.render(buf)


class BoxMenu:
    """PC/caja: mover fámulos entre equipo y almacén.

    Controles: UP/DOWN cursor. LEFT/RIGHT alterna panel (equipo/caja).
    A: selecciona origen. A de nuevo: mueve al otro panel. B: cancela.
    Restricción: el equipo no puede quedar vacío y no puede exceder 6.
    """

    def __init__(self, state):
        self.state = state
        self.side = 0         # 0 = equipo, 1 = caja
        self.idx = [0, 0]     # cursor en cada panel
        self.selected = None  # (side, idx) seleccionado para mover
        self.msg = None
        self.scroll = [0, 0]  # ventana visible de cada panel

    VISIBLE = 7

    def _lists(self):
        return (self.state.team, self.state.box)

    def _sync_view(self, side):
        lst = self._lists()[side]
        if not lst:
            self.idx[side] = 0
            self.scroll[side] = 0
            return
        self.idx[side] = max(0, min(self.idx[side], len(lst) - 1))
        if self.idx[side] < self.scroll[side]:
            self.scroll[side] = self.idx[side]
        elif self.idx[side] >= self.scroll[side] + self.VISIBLE:
            self.scroll[side] = self.idx[side] - self.VISIBLE + 1
        max_scroll = max(0, len(lst) - self.VISIBLE)
        self.scroll[side] = max(0, min(self.scroll[side], max_scroll))

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            if self.msg.done: self.msg = None
            return False
        teams = self._lists()
        cur_list = teams[self.side]
        if key == 'UP':
            if cur_list:
                self.idx[self.side] = (self.idx[self.side] - 1) % len(cur_list)
                self._sync_view(self.side)
                play_sfx('cursor')
        elif key == 'DOWN':
            if cur_list:
                self.idx[self.side] = (self.idx[self.side] + 1) % len(cur_list)
                self._sync_view(self.side)
                play_sfx('cursor')
        elif key in ('LEFT', 'RIGHT'):
            self.side = 1 - self.side
            self._sync_view(self.side)
            play_sfx('cursor')
        elif key == 'A':
            if self.selected is None:
                # marcar origen
                if cur_list:
                    self.selected = (self.side, self.idx[self.side])
                    play_sfx('confirm')
            else:
                # completar movimiento: del selected al panel contrario al origen
                src_side, src_idx = self.selected
                src = self._lists()[src_side]
                if src_side == self.side:
                    # mismo panel: cancelar selección si toca otra pos
                    if self.idx[self.side] == src_idx:
                        self.selected = None
                        play_sfx('cancel')
                    else:
                        self.selected = (self.side, self.idx[self.side])
                        play_sfx('confirm')
                else:
                    self._move(src_side, src_idx)
        elif key == 'B':
            if self.selected is not None:
                self.selected = None
                play_sfx('cancel')
            else:
                play_sfx('cancel')
                return True
        return False

    def _move(self, src_side, src_idx):
        team, box = self.state.team, self.state.box
        src = (team, box)[src_side]
        dst = (team, box)[1 - src_side]
        beast = src[src_idx]
        if 1 - src_side == 0:  # destino equipo
            if len(team) >= 6:
                self.msg = Dialog(["EQUIPO LLENO (MAX 6)."])
                self.selected = None; return
        else:                  # destino caja
            if len(team) <= 1 and src_side == 0:
                self.msg = Dialog(["NO PUEDES VACIAR",
                                   "EL EQUIPO."])
                self.selected = None; return
        src.pop(src_idx)
        dst.append(beast)
        play_sfx('confirm')
        self.selected = None
        # reajustar cursores
        self.idx[src_side] = min(self.idx[src_side], max(0, len(src) - 1))
        self._sync_view(src_side)
        self._sync_view(1 - src_side)
        # volver al panel del destino para fluidez
        self.side = 1 - src_side

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        put_text(buf, 8, 4, 'PC · ALMACEN')
        panels = [('EQUIPO', self.state.team), ('CAJA', self.state.box)]
        col_w = (SW - 8) // 2
        for pi, (title, lst) in enumerate(panels):
            px = 4 + pi * col_w
            py = 14
            put_text(buf, px + 4, py, title)
            if len(lst) > self.VISIBLE:
                start = self.scroll[pi]
                end = min(len(lst), start + self.VISIBLE)
                span = f'{start + 1}-{end}/{len(lst)}'
                put_text(buf, px + col_w - text_width(span) - 2, py, span)
            # separador vertical si panel derecho
            if pi == 1:
                for y in range(py, SH - 14):
                    buf[y][px] = INK_DARK
            start = self.scroll[pi]
            end = min(len(lst), start + self.VISIBLE)
            for row, actual_i in enumerate(range(start, end)):
                b = lst[actual_i]
                y = py + 10 + row * 8
                is_cursor = (self.side == pi and self.idx[pi] == actual_i)
                is_sel = self.selected == (pi, actual_i)
                prefix = '►' if is_cursor else (' ')
                tag = '#' if is_sel else ' '
                put_text(buf, px + 2, y, prefix)
                put_text(buf, px + 8, y, f'{tag}{b.name:<6}NV{b.level:>2}')
        # pie con ayuda
        hint = '<> A:SEL B:SALIR' if self.selected is None else \
               'A:MOVER B:CANCEL'
        put_text(buf, 6, SH - 10, hint)
        if self.msg:
            self.msg.render(buf)


class BagMenu:
    """Lista de objetos. A: usar. B: volver.
    En batalla, usar CEPO dispara captura vía battle.attempt_catch()."""

    def __init__(self, state, in_battle=False, battle=None):
        self.state = state
        self.in_battle = in_battle
        self.battle = battle
        self.idx = 0
        self.msg = None
        self._refresh()

    def _refresh(self):
        self.items = [k for k, v in self.state.bag.items() if v > 0]
        if self.idx >= len(self.items):
            self.idx = max(0, len(self.items) - 1)

    def tick(self, key):
        if self.msg:
            self.msg.tick(key)
            if self.msg.done:
                self.msg = None
                self._refresh()
            return False
        n = len(self.items)
        if n == 0:
            if key == 'B':
                play_sfx('cancel'); return True
            return False
        if key == 'UP':
            self.idx = (self.idx - 1) % n; play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % n; play_sfx('cursor')
        elif key == 'A':
            play_sfx('confirm')
            return self._use()
        elif key == 'B':
            play_sfx('cancel'); return True
        return False

    def _use(self):
        key = self.items[self.idx]
        item = ITEMS[key]
        if self.in_battle:
            if key == 'cepo':
                if self.battle.is_trainer:
                    self.msg = Dialog(["¡NO PUEDES ROBAR",
                                       "EL FAMULO DE OTRO!"])
                    return False
                self.battle.attempt_catch()
                return True
            if 'heal' in item:
                b = self.battle.player_beast
                if b.hp >= b.max_hp:
                    self.msg = Dialog([f"{b.name} NO NECESITA CURACION."])
                    return False
                heal = min(item['heal'], b.max_hp - b.hp)
                b.hp += heal
                self.state.bag[key] -= 1
                play_sfx('heal')
                self.battle.queue_msg(f"¡{b.name} RECUPERA {heal} PV!")
                self.battle.queued.append(('foe_turn_after_item', None))
                return True
            if item.get('cure_status'):
                b = self.battle.player_beast
                if b.status is None:
                    self.msg = Dialog([f"{b.name} ESTA BIEN."])
                    return False
                b.status = None
                self.state.bag[key] -= 1
                play_sfx('heal')
                self.battle.queue_msg(f"¡{b.name} SE RECUPERA!")
                self.battle.queued.append(('foe_turn_after_item', None))
                return True
            self.msg = Dialog(["NO ES MOMENTO",
                               "DE USAR ESO."])
            return False
        else:
            if key == 'cepo':
                self.msg = Dialog(["NO SE PUEDE USAR AQUI."])
                return False
            if 'heal' in item:
                for b in self.state.team:
                    if b.hp < b.max_hp:
                        heal = min(item['heal'], b.max_hp - b.hp)
                        b.hp += heal
                        self.state.bag[key] -= 1
                        play_sfx('heal')
                        self.msg = Dialog([f"¡{b.name} RECUPERA {heal} PV!"])
                        return False
                self.msg = Dialog(["NADIE NECESITA CURACION."])
                return False
            if item.get('cure_status'):
                for b in self.state.team:
                    if b.status:
                        b.status = None
                        self.state.bag[key] -= 1
                        play_sfx('heal')
                        self.msg = Dialog([f"¡{b.name} SE RECUPERA!"])
                        return False
                self.msg = Dialog(["NADIE ESTA AFECTADO."])
                return False
            self.msg = Dialog(["PARECE IMPORTANTE.",
                               "MEJOR GUARDARLO."])
            return False
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=4)
        put_text(buf, 16, 14, 'MOCHILA')
        if not self.items:
            put_text(buf, 16, 42, 'ESTA VACIA.')
            put_text(buf, 16, SH - 18, 'B: VOLVER')
            if self.msg: self.msg.render(buf)
            return
        visible = self.items[:5]
        for i, k in enumerate(visible):
            y = 42 + i * 20
            if i == self.idx:
                put_text(buf, 14, y, '►')
            put_text(buf, 28, y, ITEMS[k]["name"][:12])
            put_text(buf, 126, y, f'x{self.state.bag[k]}')
        # descripción del seleccionado
        if 0 <= self.idx < len(self.items):
            desc = ITEMS[self.items[self.idx]]['desc']
            for x in range(16, SW - 16):
                buf[104][x] = INK_DARK
            wrapped = wrap_text(desc, 22)
            for i, line in enumerate(wrapped[:2]):
                put_text(buf, 18, 112 + i * 9, line)
        put_text(buf, 16, SH - 18, 'A:USAR  B:VOLVER')
        if self.msg:
            self.msg.render(buf)


# ============================================================
# 16. BATTLE · sistema completo de combate por turnos
# ============================================================
CAPTURE_CEPO_OPEN = [
    "00444400",
    "04333340",
    "43222234",
    "43244234",
    "43244234",
    "43222234",
    "04333340",
    "00444400",
]
CAPTURE_CEPO_CLOSED = [
    "00044000",
    "00433400",
    "04322340",
    "43244234",
    "43244234",
    "04322340",
    "00433400",
    "00044000",
]

def draw_capture_cepo(buf, cx, cy, closed=False, scale=1):
    sprite = CAPTURE_CEPO_CLOSED if closed else CAPTURE_CEPO_OPEN
    scale = max(1, int(scale))
    x0 = int(cx) - (len(sprite[0]) * scale) // 2
    y0 = int(cy) - (len(sprite) * scale) // 2
    for dy, row in enumerate(sprite):
        for dx, c in enumerate(row):
            v = int(c)
            if v == 0:
                continue
            for sy in range(scale):
                yy = y0 + dy * scale + sy
                if not (0 <= yy < SH):
                    continue
                for sx in range(scale):
                    xx = x0 + dx * scale + sx
                    if 0 <= xx < SW:
                        buf[yy][xx] = v

def draw_capture_ring(buf, cx, cy, radius, color=INK_DARK):
    radius = int(radius)
    if radius <= 0:
        return
    half_h = max(2, radius // 2)
    points = set()
    for dx in range(-radius, radius + 1):
        dy = int(half_h * (1 - abs(dx) / max(1, radius)))
        points.add((cx + dx, cy + dy))
        points.add((cx + dx, cy - dy))
    for dy in range(-half_h, half_h + 1):
        dx = int(radius * (1 - abs(dy) / max(1, half_h)))
        points.add((cx + dx, cy + dy))
        points.add((cx - dx, cy + dy))
    for x, y in points:
        if 0 <= x < SW and 0 <= y < SH:
            buf[y][x] = color

def draw_px(buf, x, y, color=INK_DARK):
    x, y = int(x), int(y)
    if 0 <= x < SW and 0 <= y < SH:
        buf[y][x] = color

def draw_line(buf, x0, y0, x1, y1, color=INK_DARK):
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        draw_px(buf, x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy

def draw_star(buf, cx, cy, r=7, color=INK_DARK):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                   (1, 1), (-1, -1), (1, -1), (-1, 1)):
        draw_line(buf, cx, cy, cx + dx * r, cy + dy * r, color)
    draw_px(buf, cx, cy, color)

def draw_diamond(buf, cx, cy, r=4, color=INK_DARK):
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        draw_line(buf, x0, y0, x1, y1, color)

class Battle:
    """
    Estados:
      INTRO -> aparece enemigo, mensaje "¡UN X SALVAJE APARECIO!"
      INTRO2-> "¡ADELANTE Y!"
      MENU  -> menú LUCHA/OBJETO/HUIR/EQUIPO
      MOVE  -> seleccionar movimiento
      RESOLVE -> mensajes de turno animados
      WIN/LOSE -> recompensas o desmayo
      DONE  -> volver al overworld
    """
    def __init__(self, state, foe_species=None, foe_level=None,
                 foe_team=None, is_trainer=False, trainer_name=None,
                 trainer_key=None, after=None):
        self.state = state
        self.is_trainer = is_trainer
        self.trainer_name = trainer_name or state.rival_name
        trainer_keys = {
            'HELIA': 'leader',
            'MAURO': 'miner',
            state.rival_name: 'rival',
        }
        self.trainer_key = trainer_key or trainer_keys.get(self.trainer_name, 'rival')
        # Soporte de entrenadores con varios fámulos
        if foe_team:
            self.foe_team = [Beast(sp, lv) for sp, lv in foe_team]
        else:
            self.foe_team = [Beast(foe_species, foe_level)]
        self.foe_idx = 0
        self.foe = self.foe_team[0]
        self.player_beast = state.team[0]
        self.mode = 'INTRO'
        first_msg = (f"¡UN {self.foe.name} SALVAJE APARECIO!"
                     if not is_trainer
                     else f"¡{self.trainer_name} TE RETA!")
        self.dialog = Dialog([first_msg])
        self.menu_idx = 0
        self.move_idx = 0
        self.queued = []
        self.after = after
        self.shake = 0
        self.player_hp_anim = self.player_beast.hp
        self.foe_hp_anim    = self.foe.max_hp
        self.flash = 0
        self.intro_phase = 0
        self.intro_t = time.time()
        self.foe_send_needs_player = False
        self.foe_send_show_trainer = False
        self.bag_menu = None
        self.team_menu = None
        self.evolve_scene = None
        self.learn_menu = None
        # Animaciones cortas
        self.attack_anim_t = 0       # timestamp del jab
        self.attack_anim_player = True  # quién lanza el jab
        self.attack_anim_move = None
        self.attack_anim_target_is_player = False
        self.throw_anim_t = 0        # animación de cepo lanzado
        self.throw_anim_caught = False  # éxito de captura (parpadeo dentro)
        self.throw_anim_shakes = 0
        self._throw_sfx_marks = set()
        self.foe_captured_visual = False
        self.foe_fainted_visual = False
        self.foe_faint_t = 0
        self.caught_success = False
        # registro automático de bestiario
        for fb in self.foe_team:
            state.seen.add(fb.species)

    # --- helpers -------------------------------------------------
    def queue_msg(self, text):
        if isinstance(text, str):
            self.queued.append(('msg', text))
        else:
            for t in text:
                self.queued.append(('msg', t))

    def _cancel_pending_player_action(self):
        """Descarta acciones elegidas por un fámulo que ya no puede actuar."""
        self.queued = [ev for ev in self.queued if ev[0] != 'check_then_player']

    def queue_attack(self, attacker, target, move_key, target_is_player):
        m = MOVES[move_key]
        self.queued.append(('msg', f"{attacker.name} USA {m['name']}!"))
        self.queued.append(('attack_anim', not target_is_player,
                            move_key, target_is_player))
        if move_key == 'gruñido':
            target.debuff += 1
            self.queued.append(('msg', f"BAJA EL ATAQUE DE {target.name}!"))
            self._queue_status_tick(attacker, not target_is_player)
            return
        # chequeo de precisión
        if random.randint(1, 100) > m.get('acc', 100):
            self.queued.append(('msg', f"¡{attacker.name} FALLA!"))
            self._queue_status_tick(attacker, not target_is_player)
            return
        # daño (sólo si el mov tiene poder)
        if m['power'] > 0:
            dmg = calc_damage(attacker, target, move_key)
            eff = type_mult(m['type'], target.types)
            self.queued.append(('damage', target_is_player, dmg, eff))
            if eff > 1.0:
                self.queued.append(('msg', "¡ES SUPER EFECTIVO!"))
            elif eff < 1.0 and eff > 0:
                self.queued.append(('msg', "NO ES MUY EFECTIVO..."))
            self.queued.append(('check_ko', target_is_player))
        # efecto de estado post-ataque
        if m.get('inflicts') and target.status is None:
            if random.randint(1, 100) <= m.get('inflict_chance', 100):
                self.queued.append(('inflict_status', target_is_player, m['inflicts']))
        # tick de estado del atacante al final de su turno
        self._queue_status_tick(attacker, not target_is_player)

    def _queue_status_tick(self, attacker, attacker_is_player):
        """Al final de cada turno, si el atacante tiene PSN/BRN, sufre daño."""
        if attacker.status in ('PSN', 'BRN'):
            dmg = max(1, attacker.max_hp // (8 if attacker.status == 'PSN' else 16))
            label = 'VENENO' if attacker.status == 'PSN' else 'QUEMADURA'
            self.queued.append(('msg', f"¡{attacker.name} SUFRE {label}!"))
            self.queued.append(('status_damage', attacker_is_player, dmg))
            self.queued.append(('check_ko', attacker_is_player))

    def _trainer_defeat_lines(self):
        if self.trainer_key == 'rival':
            return [
                "DARIO: ¡NO ME LO CREO!",
                "TU FAMULO Y TU",
                "HACEIS BUEN EQUIPO.",
                "TOMA 80$.",
                "SIGUE LA SENDA.",
                "LIRA SABE ENTRAR",
                "A CUEVA ECO.",
            ]
        if self.trainer_key == 'leader':
            return [
                "HELIA: TU RITMO",
                "ECHA RAICES.",
                "ACEPTO TU VICTORIA.",
                "GANAS INSIGNIA HOJA.",
                "Y 250$.",
                "CIUDAD ECO GUARDA",
                "TU NOMBRE.",
            ]
        if self.trainer_key == 'miner':
            return [
                "MAURO: JA, BUEN GOLPE.",
                "HASTA LAS PIEDRAS",
                "HAN OIDO ESE COMBATE.",
                "GANAS 150$.",
                "LA SALIDA A",
                "CIUDAD ECO YA",
                "NO TE ESCUPE.",
            ]
        if self.trainer_name == 'SILVA':
            return [
                "SILVA: TE HE VISTO",
                "BIEN LOS PIES.",
                "PUEDES SEGUIR.",
                "GANAS 140$.",
            ]
        if self.trainer_key == 'scout':
            return [
                "LIRA: ESO SI HA SIDO",
                "UN PASO LIMPIO.",
                "TU EQUIPO YA SE MUEVE",
                "COMO UNO SOLO.",
                "GANAS 120$.",
                "ENTRA A CUEVA ECO.",
            ]
        return [f"{self.trainer_name}: BUEN COMBATE."]

    # --- IA enemiga ----------------------------------------------
    def foe_turn(self):
        # elige mov al azar entre los que tengan PP
        opts = [i for i, (mk, pp) in enumerate(self.foe.moves) if pp > 0]
        if not opts:
            self.queue_msg(f"{self.foe.name} NO TIENE FUERZAS!")
            return
        i = random.choice(opts)
        mk, pp = self.foe.moves[i]
        self.foe.moves[i][1] -= 1
        self.queue_attack(self.foe, self.player_beast, mk, target_is_player=True)

    def player_turn(self, move_idx):
        mk, pp = self.player_beast.moves[move_idx]
        if pp <= 0:
            self.queue_msg("NO QUEDAN PP!")
            return
        self.player_beast.moves[move_idx][1] -= 1
        # orden por velocidad
        if self.player_beast.spe >= self.foe.spe:
            self.queue_attack(self.player_beast, self.foe, mk, target_is_player=False)
            self.queued.append(('check_then_foe', None))
        else:
            self.foe_turn()
            self.queued.append(('check_then_player', mk))

    def attempt_catch(self):
        """Usa un CEPO. Encola la animación + resultado."""
        self.state.bag['cepo'] = self.state.bag.get('cepo', 1) - 1
        hp_factor = (self.foe.max_hp - self.foe.hp) / self.foe.max_hp
        chance = 30 + hp_factor * 60
        chance *= max(0.45, 1.0 - self.foe.level * 0.03)
        ok = random.random() * 100 < chance
        self.throw_anim_caught = ok
        if ok:
            self.throw_anim_shakes = 3
        else:
            self.throw_anim_shakes = max(1, min(3, int(chance // 25) + 1))
        self._throw_sfx_marks = set()
        self.foe_captured_visual = False
        # Animación pura (sin texto) + después los mensajes de resultado.
        self.queued.append(('throw_anim', None))
        if ok:
            self.queued.append(('msg', f"¡ATRAPASTE A {self.foe.name}!"))
            self.queued.append(('catch_success', None))
        else:
            self.queued.append(('msg', "¡SE ESCAPO!"))
            self.queued.append(('foe_turn_after_item', None))

    def _capture_shake_times(self):
        return [1.34 + i * 0.42 for i in range(max(0, self.throw_anim_shakes))]

    def _capture_breakout_time(self):
        if self.throw_anim_caught:
            return 999.0
        times = self._capture_shake_times()
        return (times[-1] + 0.32) if times else 1.48

    def _capture_anim_duration(self):
        if self.throw_anim_caught:
            return 2.92
        return self._capture_breakout_time() + 0.58

    def switch_to(self, idx, forced=False):
        """Cambia el fámulo activo al team[idx]. Si `forced`, no consume turno
        (es obligatorio tras KO). En caso normal, el enemigo ataca."""
        old = self.player_beast
        if forced:
            self._cancel_pending_player_action()
        # Intercambio para que team[0] sea siempre el activo
        self.state.team[0], self.state.team[idx] = self.state.team[idx], self.state.team[0]
        self.player_beast = self.state.team[0]
        self.player_hp_anim = self.player_beast.hp
        old.debuff = 0   # se resetea al retirar (tradición gen 1)
        if forced:
            self.queue_msg(f"¡ADELANTE, {self.player_beast.name}!")
        else:
            self.queue_msg(f"¡{old.name} VUELVE!")
            self.queue_msg(f"¡ADELANTE, {self.player_beast.name}!")
            if self.foe.hp > 0:
                self.queued.append(('foe_turn_after_item', None))

    # --- input principal -----------------------------------------
    def tick(self, key):
        if self.mode == 'INTRO':
            self.dialog.tick(key)
            if self.dialog.done:
                self.intro_t = time.time()
                if self.is_trainer:
                    self.foe_send_needs_player = True
                    self.foe_send_show_trainer = True
                    self.dialog = Dialog([f"¡{self.trainer_name} SACA A {self.foe.name}!"])
                    self.mode = 'FOE_SEND'
                    play_sfx('throw')
                else:
                    self.dialog = Dialog([f"¡ADELANTE, {self.player_beast.name}!"])
                    self.mode = 'INTRO2'
                    play_sfx('throw')
            return
        if self.mode == 'FOE_SEND':
            self.dialog.tick(key)
            if self.dialog.done:
                self.intro_t = time.time()
                if self.foe_send_needs_player:
                    self.foe_send_needs_player = False
                    self.dialog = Dialog([f"¡ADELANTE, {self.player_beast.name}!"])
                    self.mode = 'INTRO2'
                    play_sfx('throw')
                else:
                    self.mode = 'MENU'
            return
        if self.mode == 'INTRO2':
            self.dialog.tick(key)
            if self.dialog.done:
                self.mode = 'MENU'
            return
        if self.mode == 'TRAINER_WIN':
            self.dialog.tick(key)
            if self.dialog.done:
                self.mode = 'DONE'
                self.result = 'win'
            return
        if self.mode == 'MSG':
            self.dialog.tick(key)
            if self.dialog.done:
                self.process_queue()
            return
        if self.mode == 'BAG':
            if self.bag_menu.tick(key):
                self.bag_menu = None
                if self.queued:
                    self.process_queue()
                else:
                    self.mode = 'MENU'
            return
        if self.mode == 'SWITCH':
            if self.team_menu.tick(key):
                self.team_menu = None
                if self.queued:
                    self.process_queue()
                else:
                    self.mode = 'MENU'
            return
        if self.mode == 'EVOLVE':
            self.evolve_scene.tick(key)
            if self.evolve_scene.done:
                self.evolve_scene = None
                if self.queued:
                    self.process_queue()
                else:
                    self.mode = 'MENU'
            return
        if self.mode == 'LEARN_MOVE':
            if self.learn_menu.tick(key):
                self.learn_menu = None
                if self.queued:
                    self.process_queue()
                else:
                    self.mode = 'MENU'
            return
        if self.mode == 'THROW_ANIM':
            elapsed = time.time() - self.throw_anim_t
            marks = self._throw_sfx_marks
            if 'impact' not in marks and elapsed > 0.56:
                play_sfx('click')
                marks.add('impact')
            for i, t0 in enumerate(self._capture_shake_times()):
                mark = f'shake{i}'
                if mark not in marks and elapsed > t0:
                    play_sfx('click')
                    marks.add(mark)
            if (not self.throw_anim_caught and 'breakout' not in marks
                    and elapsed > self._capture_breakout_time()):
                play_sfx('cancel')
                marks.add('breakout')
            if self.throw_anim_caught and 'seal' not in marks and elapsed > 2.56:
                play_sfx('confirm')
                marks.add('seal')
            if elapsed >= self._capture_anim_duration():
                if self.throw_anim_caught:
                    self.foe_captured_visual = True
                # tras el parpadeo, sigue procesando los msg de resultado
                self.process_queue()
            return
        if self.mode == 'MENU':
            if key == 'UP' or key == 'DOWN':
                self.menu_idx ^= 2
                play_sfx('cursor')
            elif key == 'LEFT' or key == 'RIGHT':
                self.menu_idx ^= 1
                play_sfx('cursor')
            elif key == 'A':
                play_sfx('confirm')
                if self.menu_idx == 0:   # LUCHA
                    self.mode = 'MOVE'
                    n_moves = len(self.player_beast.moves)
                    if n_moves:
                        self.move_idx = min(self.move_idx, n_moves - 1)
                elif self.menu_idx == 1: # OBJETO
                    self.bag_menu = BagMenu(self.state, in_battle=True, battle=self)
                    self.mode = 'BAG'
                elif self.menu_idx == 2: # EQUIPO (cambiar fámulo)
                    if len(self.state.team) <= 1:
                        self.dialog = Dialog(["NO TIENES OTROS FAMULOS."])
                        self.mode = 'MSG'
                    else:
                        self.team_menu = TeamMenu(self.state, in_battle=True,
                                                  battle=self, forced=False)
                        self.mode = 'SWITCH'
                elif self.menu_idx == 3: # HUIR
                    if self.is_trainer:
                        self.dialog = Dialog(["¡NO PUEDES HUIR!"])
                        self.mode = 'MSG'
                    else:
                        self.dialog = Dialog(["¡HUYES SIN MIRAR ATRAS!"])
                        self.mode = 'MSG'
                        self.queued.append(('end_run', None))
            return
        if self.mode == 'MOVE':
            n_moves = len(self.player_beast.moves)
            if n_moves == 0:
                self.mode = 'MENU'
                return
            self.move_idx %= n_moves
            if key in ('UP', 'LEFT'):
                if n_moves > 1:
                    self.move_idx = (self.move_idx - 1) % n_moves
                    play_sfx('cursor')
            elif key in ('DOWN', 'RIGHT'):
                if n_moves > 1:
                    self.move_idx = (self.move_idx + 1) % n_moves
                    play_sfx('cursor')
            elif key == 'B':
                play_sfx('cancel')
                self.mode = 'MENU'
            elif key == 'A':
                if self.move_idx < n_moves:
                    play_sfx('confirm')
                    self.player_turn(self.move_idx)
                    self.process_queue()

    def process_queue(self):
        while self.queued:
            ev = self.queued.pop(0)
            kind = ev[0]
            if kind == 'msg':
                self.dialog = Dialog([ev[1]])
                self.mode = 'MSG'
                return
            elif kind == 'damage':
                target_is_player, dmg, eff = ev[1], ev[2], ev[3]
                if target_is_player:
                    self.player_beast.hp = max(0, self.player_beast.hp - dmg)
                    self.shake = 6
                    play_sfx('damage')
                else:
                    self.foe.hp = max(0, self.foe.hp - dmg)
                    self.flash = 4
                    play_sfx('super' if eff > 1.0 else 'hit')
            elif kind == 'check_ko':
                target_is_player = ev[1]
                if target_is_player and self.player_beast.hp <= 0:
                    self._cancel_pending_player_action()
                    play_sfx('faint')
                    self.queued.insert(0, ('msg', f"¡{self.player_beast.name} SE HA DEBILITADO!"))
                    # ¿Quedan otros fámulos vivos?
                    alive = any(i > 0 and b.hp > 0
                                for i, b in enumerate(self.state.team))
                    if alive:
                        self.queued.insert(1, ('forced_switch', None))
                    else:
                        self.queued.insert(1, ('lose', None))
                elif (not target_is_player) and self.foe.hp <= 0:
                    play_sfx('faint')
                    self.foe_fainted_visual = True
                    self.foe_faint_t = time.time()
                    # XP por cada KO (para combates multi-fámulo)
                    xp = calc_xp_reward(self.foe, is_trainer=self.is_trainer)
                    old_lvl = self.player_beast.level
                    xp_msgs, evolves_to, learn_moves = self.player_beast.gain_xp(xp)
                    if self.player_beast.level > old_lvl:
                        play_sfx('levelup')
                    has_next = (self.is_trainer and
                                self.foe_idx + 1 < len(self.foe_team))
                    events = [('msg', f"¡{self.foe.name} SE HA DEBILITADO!")]
                    events += [('msg', m) for m in xp_msgs]
                    events += [('learn_move', self.player_beast, mk)
                               for mk in learn_moves]
                    if evolves_to:
                        events.append(('evolve', self.player_beast, evolves_to))
                    events.append(('next_foe', None) if has_next else ('win', None))
                    for i, e in enumerate(events):
                        self.queued.insert(i, e)
            elif kind == 'next_foe':
                # Saca el siguiente fámulo del entrenador
                self.foe_idx += 1
                self.foe = self.foe_team[self.foe_idx]
                self.foe_hp_anim = self.foe.max_hp
                self.foe_send_needs_player = False
                self.foe_send_show_trainer = False
                self.foe_fainted_visual = False
                self.foe_faint_t = 0
                self.dialog = Dialog([f"¡{self.trainer_name} SACA A {self.foe.name}!"])
                self.intro_t = time.time()
                self.mode = 'FOE_SEND'
                play_sfx('throw')
                return
            elif kind == 'catch_success':
                self.caught_success = True
                play_music('capture_fanfare', loop=False)
                captured = Beast(self.foe.species, self.foe.level,
                                 hp=max(1, self.foe.hp))
                self.state.caught.add(captured.species)
                if len(self.state.team) < 6:
                    self.state.team.append(captured)
                    self.queued.append(('msg',
                        f"{captured.name} ENTRA EN TU EQUIPO."))
                else:
                    self.state.box.append(captured)
                    self.queued.append(('msg', "EQUIPO LLENO."))
                    self.queued.append(('msg',
                        f"{captured.name} VA A LA CAJA DEL PC."))
                self.queued.append(('end_run', None))
                continue
            elif kind == 'foe_turn_after_item':
                if self.foe.hp > 0 and self.player_beast.hp > 0:
                    self.foe_turn()
                    self.queued.append(('check_then_player_noop', None))
            elif kind == 'check_then_player_noop':
                pass  # nada, ya se resolvió check_ko del ataque enemigo
            elif kind == 'forced_switch':
                # Obligatorio tras KO: abre menú sin cancelación posible
                self.team_menu = TeamMenu(self.state, in_battle=True,
                                          battle=self, forced=True)
                self.mode = 'SWITCH'
                return
            elif kind == 'learn_move':
                beast, move_key = ev[1], ev[2]
                known = {mk for mk, _ in beast.moves}
                if move_key in known:
                    continue
                if len(beast.moves) < 4:
                    beast.moves.append([move_key, MOVES[move_key]['pp']])
                    self.queued.insert(0, ('msg',
                        f"¡{beast.name} APRENDE {MOVES[move_key]['name']}!"))
                    continue
                self.learn_menu = LearnMoveMenu(beast, move_key)
                self.mode = 'LEARN_MOVE'
                return
            elif kind == 'evolve':
                beast, new_sp = ev[1], ev[2]
                old_name = beast.name
                def _after(cancelled, b=beast, new=new_sp, old=old_name):
                    if cancelled:
                        self.queued.insert(0,
                            ('msg', f"¡{old} NO EVOLUCIONA!"))
                    else:
                        self.queued.insert(0,
                            ('msg', f"¡{old} EVOLUCIONA EN {b.name}!"))
                self.evolve_scene = EvolutionScene(beast, new_sp, after=_after)
                self.mode = 'EVOLVE'
                return
            elif kind == 'attack_anim':
                self.attack_anim_t = time.time()
                self.attack_anim_player = ev[1]
                self.attack_anim_move = ev[2] if len(ev) > 2 else 'embiste'
                self.attack_anim_target_is_player = ev[3] if len(ev) > 3 else (not ev[1])
                play_sfx('attack')
                continue
            elif kind == 'throw_anim':
                # Arranca animación bloqueante; el modo THROW_ANIM
                # consume tiempo y al terminar continúa la cola.
                self.throw_anim_t = time.time()
                play_sfx('throw')
                self.mode = 'THROW_ANIM'
                return
            elif kind == 'inflict_status':
                target_is_player, status = ev[1], ev[2]
                target = self.player_beast if target_is_player else self.foe
                if target.status is None:
                    target.status = status
                    label = {'PSN': 'ENVENENADO', 'BRN': 'QUEMADO'}[status]
                    self.queued.insert(0, ('msg', f"¡{target.name} QUEDA {label}!"))
            elif kind == 'status_damage':
                is_player, dmg = ev[1], ev[2]
                target = self.player_beast if is_player else self.foe
                if target.hp > 0:
                    target.hp = max(0, target.hp - dmg)
                    if is_player: self.shake = 4
                    else:         self.flash = 3
                    play_sfx('damage')
            elif kind == 'check_then_foe':
                if self.foe.hp > 0 and self.player_beast.hp > 0:
                    self.foe_turn()
            elif kind == 'check_then_player':
                if self.player_beast.hp > 0 and self.foe.hp > 0:
                    mk = ev[1]
                    self.queue_attack(self.player_beast, self.foe, mk, target_is_player=False)
            elif kind == 'win':
                if self.is_trainer:
                    play_music('trainer_victory')
                    self.dialog = Dialog(self._trainer_defeat_lines())
                    self.intro_t = time.time()
                    self.mode = 'TRAINER_WIN'
                    return
                else:
                    # Los salvajes normales no disparan fanfarria de victoria.
                    # Captura y subida de nivel ya tienen su propio feedback.
                    pass
                self.queued.append(('end', None))
                continue
            elif kind == 'lose':
                self.queued.append(('msg', "TE QUEDAS SIN FAMULOS..."))
                self.queued.append(('msg', "...REGRESAS A CASA SIN FUERZAS."))
                self.queued.append(('end_lose', None))
                continue
            elif kind == 'end':
                self.mode = 'DONE'
                self.result = 'win'
                return
            elif kind == 'end_lose':
                self.mode = 'DONE'
                self.result = 'lose'
                return
            elif kind == 'end_run':
                self.mode = 'DONE'
                self.result = 'caught' if self.caught_success else 'run'
                return
        # cola vacía: si nadie KO, vuelve a menú
        if self.player_beast.hp > 0 and self.foe.hp > 0:
            self.mode = 'MENU'

    def is_animating(self):
        now = time.time()
        if self.mode in ('INTRO', 'FOE_SEND', 'INTRO2', 'TRAINER_WIN', 'MSG') and self.dialog:
            if self.mode in ('INTRO', 'FOE_SEND', 'INTRO2', 'TRAINER_WIN') and now - self.intro_t < 0.70:
                return True
            return self.dialog.is_animating()
        if self.mode == 'THROW_ANIM':
            return True
        if self.mode == 'EVOLVE' and self.evolve_scene:
            return True
        if self.mode == 'LEARN_MOVE' and self.learn_menu and self.learn_menu.msg:
            return self.learn_menu.msg.is_animating()
        if self.flash > 0 or self.shake > 0:
            return True
        if self.attack_anim_t and now - self.attack_anim_t < self._attack_anim_duration():
            return True
        if abs(self.foe_hp_anim - self.foe.hp) > 0.01:
            return True
        if abs(self.player_hp_anim - self.player_beast.hp) > 0.01:
            return True
        return False

    def _intro_progress(self, duration=0.55):
        return max(0.0, min(1.0, (time.time() - self.intro_t) / duration))

    def _attack_anim_kind(self):
        return MOVE_ANIMS.get(self.attack_anim_move or 'embiste', 'tackle')

    def _attack_anim_duration(self):
        return {
            'tackle': 0.32,
            'slash': 0.38,
            'bite': 0.42,
            'spark': 0.42,
            'flame': 0.48,
            'water': 0.42,
            'stream': 0.52,
            'leaf': 0.46,
            'spike': 0.46,
            'growl': 0.50,
            'poison': 0.50,
            'rock': 0.44,
            'quake': 0.58,
            'ghost': 0.54,
        }.get(self._attack_anim_kind(), 0.40)

    def _battle_points(self):
        player = (46, 81)
        foe = (126, 52)
        if self.attack_anim_player:
            return player, foe
        return foe, player

    def _draw_sendout_sparks(self, buf, cx, cy, q):
        if q <= 0.05:
            return
        draw_capture_ring(buf, cx, cy, 4 + int(q * 12), INK_MID)
        if q > 0.35:
            for dx, dy in ((0, -13), (10, -6), (-10, -6), (0, 10)):
                x, y = cx + dx, cy + dy
                if 0 <= x < SW and 0 <= y < SH:
                    buf[y][x] = INK_DARK

    def _put_foe_trainer(self, buf, px, py):
        front = TRAINER_BATTLE_SPRITES.get(self.trainer_key, {}).get('front')
        if front:
            put_sprite(buf, px, py, front, scale=BATTLE_SPRITE_SCALE)
            return
        ow_key = {
            'rival': 'rival',
            'leader': 'leader',
            'miner': 'miner',
            'scout': 'static',
        }.get(self.trainer_key, 'static')
        put_sprite(buf, px + 13, py + 13, npc_sprite(ow_key, 'down'), scale=2)

    def _draw_attack_effect(self, buf, t):
        if t < 0:
            return
        kind = self._attack_anim_kind()
        duration = self._attack_anim_duration()
        q = max(0.0, min(1.0, t / max(0.01, duration)))
        src, dst = self._battle_points()
        sx, sy = src
        tx, ty = dst

        def lerp(a, b, p):
            return a + (b - a) * p

        def projectile(p, color=INK_DARK, r=3, trail=True):
            x = int(lerp(sx, tx, p))
            y = int(lerp(sy, ty, p) - 10 * (1 - (2 * p - 1) ** 2))
            draw_diamond(buf, x, y, r, color)
            if trail:
                back = max(0.0, p - 0.12)
                draw_line(buf, x, y, int(lerp(sx, tx, back)),
                          int(lerp(sy, ty, back)), INK_MID)
            return x, y

        def flame_tongue(cx, cy, size, sway=0):
            height = max(6, size * 2 + 2)
            tip_y = cy - height // 2
            for yy in range(height + 1):
                p = yy / max(1, height)
                y = tip_y + yy
                center = cx + int(sway * (1.0 - p))
                half = max(1, int(math.sin(p * math.pi) * size))
                color = INK_SHADOW if yy < height * 0.62 else INK_MID
                draw_line(buf, center - half, y, center + half, y, color)
                draw_px(buf, center - half, y, INK_DARK)
                draw_px(buf, center + half, y, INK_DARK)
            draw_px(buf, cx + sway, tip_y, INK_DARK)
            draw_px(buf, cx, cy, INK_LIGHT)

        if kind == 'tackle':
            if q > 0.58:
                draw_star(buf, tx, ty, 5 + int((q - 0.58) * 10), INK_DARK)
        elif kind == 'slash':
            phase = min(1.0, q * 1.6)
            if phase > 0.15:
                off = int((phase - 0.15) * 12)
                draw_line(buf, tx - 14 + off, ty - 12,
                          tx - 2 + off, ty + 11, INK_DARK)
                draw_line(buf, tx - 6 + off, ty - 10,
                          tx + 6 + off, ty + 12, INK_SHADOW)
                if q > 0.62:
                    draw_star(buf, tx + 4, ty, 5, INK_DARK)
        elif kind == 'bite':
            close = 1.0 - abs(q - 0.45) / 0.45
            gap = max(2, int(12 - close * 9))
            for dx in (-11, -5, 1, 7):
                draw_line(buf, tx + dx, ty - gap,
                          tx + dx + 3, ty - gap + 6, INK_DARK)
                draw_line(buf, tx + dx, ty + gap,
                          tx + dx + 3, ty + gap - 6, INK_DARK)
            if q > 0.55:
                draw_star(buf, tx, ty, 5, INK_SHADOW)
        elif kind == 'growl':
            for i in range(3):
                p = max(0.0, min(1.0, q * 1.15 - i * 0.18))
                if p <= 0:
                    continue
                x = int(lerp(sx, tx, p * 0.75))
                y = int(lerp(sy, ty, p * 0.75))
                color = INK_DARK if i == 0 else INK_MID
                draw_capture_ring(buf, x, y, 5 + int(p * 12), color)
        elif kind == 'poison':
            for i, (ox, oy) in enumerate(((-10,-8), (8,-11), (0,-2), (-5,9), (12,6))):
                p = max(0.0, min(1.0, q * 1.4 - i * 0.13))
                if p <= 0:
                    continue
                y = ty + oy - int(p * 8)
                draw_capture_ring(buf, tx + ox, y, 2 + int(p * 4), INK_SHADOW)
                draw_px(buf, tx + ox, y, INK_MID)
        elif kind == 'ghost':
            for i, (ox, oy) in enumerate(((-12, -8), (10, -11), (-4, 4), (13, 6))):
                p = max(0.0, min(1.0, q * 1.35 - i * 0.14))
                if p <= 0:
                    continue
                sway = int(math.sin((p + i * 0.2) * math.pi) * 5)
                y = ty + oy - int(p * 11)
                draw_capture_ring(buf, tx + ox + sway, y, 3 + int(p * 5),
                                  INK_DARK if i % 2 == 0 else INK_SHADOW)
                draw_px(buf, tx + ox + sway, y, INK_MID)
            if q > 0.68:
                draw_star(buf, tx, ty - 3, 5, INK_DARK)
        elif kind == 'leaf':
            for i, side in enumerate((-1, 1, -1, 1, 0)):
                p = max(0.0, min(1.0, q * 1.2 - i * 0.10))
                if p <= 0:
                    continue
                x = int(lerp(sx, tx, p) + side * math.sin(p * math.pi) * 14)
                y = int(lerp(sy, ty, p) - 10 * math.sin(p * math.pi))
                draw_diamond(buf, x, y, 3, INK_DARK)
                draw_line(buf, x - 3, y, x + 3, y, INK_MID)
            if q > 0.70:
                draw_line(buf, tx - 13, ty + 9, tx + 13, ty - 9, INK_DARK)
        elif kind == 'spark':
            for i in range(3):
                p = max(0.0, min(1.0, q * 1.25 - i * 0.08))
                if p <= 0:
                    continue
                color = INK_DARK if i % 2 == 0 else INK_SHADOW
                x, y = projectile(p, color, r=2 + (i % 2), trail=False)
                draw_line(buf, x - 4, y, x + 4, y, INK_DARK)
                draw_line(buf, x, y - 4, x, y + 4, INK_DARK)
            if q > 0.68:
                draw_star(buf, tx, ty, 5, INK_DARK)
        elif kind == 'flame':
            for i in range(4):
                p = max(0.0, min(1.0, q * 1.32 - i * 0.10))
                if p <= 0:
                    continue
                x = int(lerp(sx, tx, p) + math.sin((p + i * 0.21) * math.pi) * 5)
                y = int(lerp(sy, ty, p) - 13 * math.sin(p * math.pi))
                back = max(0.0, p - 0.15)
                bx = int(lerp(sx, tx, back))
                by = int(lerp(sy, ty, back) - 9 * math.sin(back * math.pi))
                flame_tongue(x, y, 3 + (i % 2) + int(p * 2),
                             -1 if i % 2 else 1)
                if i < 2:
                    draw_line(buf, bx, by, x, y, INK_SHADOW)
            if q > 0.56:
                burst = min(1.0, (q - 0.56) / 0.44)
                for i, ox in enumerate((-12, -5, 2, 9)):
                    h = 5 + int(burst * 10) - (i % 2) * 2
                    base_y = ty + 10
                    sway = -2 if i % 2 else 2
                    flame_tongue(tx + ox, base_y - h // 2, 4 + h // 3, sway)
                if q > 0.78:
                    draw_star(buf, tx, ty - 2, 6, INK_DARK)
        elif kind == 'water':
            for i in range(3):
                p = max(0.0, min(1.0, q * 1.20 - i * 0.12))
                if p <= 0:
                    continue
                projectile(p, INK_SHADOW if i == 1 else INK_DARK, r=2, trail=False)
            if q > 0.65:
                draw_capture_ring(buf, tx, ty, 6 + int((q - 0.65) * 18), INK_MID)
        elif kind == 'stream':
            p = min(1.0, q * 1.35)
            x = int(lerp(sx, tx, p))
            y = int(lerp(sy, ty, p))
            draw_line(buf, sx, sy, x, y, INK_DARK)
            draw_line(buf, sx, sy + 3, x, y + 3, INK_SHADOW)
            draw_line(buf, sx, sy - 3, x, y - 3, INK_MID)
            if q > 0.62:
                draw_capture_ring(buf, tx, ty, 8, INK_DARK)
        elif kind == 'rock':
            p = min(1.0, q * 1.15)
            x, y = projectile(p, INK_DARK, r=5, trail=True)
            draw_px(buf, x - 1, y - 1, INK_SHADOW)
            if q > 0.70:
                draw_star(buf, tx, ty, 6, INK_DARK)
        elif kind == 'spike':
            for i, ox in enumerate((-14, -6, 2, 10)):
                p = max(0.0, min(1.0, q * 1.4 - i * 0.12))
                if p <= 0:
                    continue
                h = int(4 + p * 15)
                base_y = ty + 17
                draw_line(buf, tx + ox, base_y, tx + ox + 4, base_y - h, INK_DARK)
                draw_line(buf, tx + ox + 8, base_y, tx + ox + 4, base_y - h, INK_SHADOW)
        elif kind == 'quake':
            shake = int(math.sin(q * math.pi * 8) * 3)
            for y in (74, 77, 100, 103):
                draw_line(buf, 8 + shake, y, 78 + shake, y, INK_DARK)
                draw_line(buf, 88 - shake, y - 27, 152 - shake, y - 27, INK_DARK)
            for i in range(4):
                x = 20 + i * 25 + shake
                draw_line(buf, x, 106, x + 8, 102, INK_SHADOW)

    # --- render --------------------------------------------------
    def render(self, buf):
        # Si estamos en BAG, la mochila ocupa la pantalla completa
        if self.mode == 'BAG' and self.bag_menu:
            self.bag_menu.render(buf)
            return
        if self.mode == 'SWITCH' and self.team_menu:
            self.team_menu.render(buf)
            return
        if self.mode == 'EVOLVE' and self.evolve_scene:
            self.evolve_scene.render(buf)
            return
        if self.mode == 'LEARN_MOVE' and self.learn_menu:
            self.learn_menu.render(buf)
            return
        fill_rect(buf, 0, 0, SW, SH, 0)

        # Plataformas GB: pequeñas elipses sugeridas con dos líneas.
        for i in range(58):
            x = 96 + i
            if 0 <= x < SW:
                buf[73][x] = INK_DARK
                buf[74][x] = 2
        for i in range(70):
            x = 10 + i
            if 0 <= x < SW:
                buf[100][x] = INK_DARK
                buf[101][x] = 2

        if self.mode == 'INTRO':
            q = self._intro_progress(0.45)
            if self.is_trainer:
                player_trainer = TRAINER_BATTLE_SPRITES.get('player', {}).get('back')
                self._put_foe_trainer(buf, 94 + int((1 - q) * 22), 17)
                if player_trainer:
                    put_sprite(buf, 15 - int((1 - q) * 18), 45,
                               player_trainer, scale=BATTLE_SPRITE_SCALE)
                else:
                    put_sprite(buf, 18, 52, CREATURE_SPRITES[self.player_beast.species]['back'],
                               scale=BATTLE_SPRITE_SCALE)
            else:
                self._draw_sendout_sparks(buf, 126, 52, q)
                put_sprite(buf, 98, 18 - int((1 - q) * 10),
                           CREATURE_SPRITES[self.foe.species]['front'],
                           scale=BATTLE_SPRITE_SCALE)
            self.dialog.render(buf)
            return

        if self.mode == 'FOE_SEND':
            q = self._intro_progress(0.60)
            if self.foe_send_show_trainer and q < 0.78:
                self._put_foe_trainer(buf, 94 + int(q * 30), 17)
            if self.foe_send_needs_player:
                player_trainer = TRAINER_BATTLE_SPRITES.get('player', {}).get('back')
                if player_trainer:
                    put_sprite(buf, 15, 45, player_trainer, scale=BATTLE_SPRITE_SCALE)
            else:
                put_sprite(buf, 18, 52, CREATURE_SPRITES[self.player_beast.species]['back'],
                           scale=BATTLE_SPRITE_SCALE)
            if q > 0.20:
                q2 = min(1.0, (q - 0.20) / 0.80)
                self._draw_sendout_sparks(buf, 126, 52, q2)
                put_sprite(buf, 98, 18 + int((1 - q2) * 16),
                           CREATURE_SPRITES[self.foe.species]['front'],
                           scale=BATTLE_SPRITE_SCALE)
            self.dialog.render(buf)
            return

        if self.mode == 'INTRO2':
            q = self._intro_progress(0.60)
            put_sprite(buf, 98, 18, CREATURE_SPRITES[self.foe.species]['front'],
                       scale=BATTLE_SPRITE_SCALE)
            player_trainer = TRAINER_BATTLE_SPRITES.get('player', {}).get('back')
            if player_trainer and q < 0.75:
                put_sprite(buf, 15 - int(q * 20), 45,
                           player_trainer, scale=BATTLE_SPRITE_SCALE)
            q2 = min(1.0, max(0.0, (q - 0.18) / 0.82))
            if q2 > 0:
                self._draw_sendout_sparks(buf, 45, 82, q2)
                put_sprite(buf, 18, 52 + int((1 - q2) * 18),
                           CREATURE_SPRITES[self.player_beast.species]['back'],
                           scale=BATTLE_SPRITE_SCALE)
            self.dialog.render(buf)
            return

        if self.mode == 'TRAINER_WIN':
            q = self._intro_progress(0.45)
            self._put_foe_trainer(buf, 94 + int((1 - q) * 12), 17)
            put_sprite(buf, 18, 52, CREATURE_SPRITES[self.player_beast.species]['back'],
                       scale=BATTLE_SPRITE_SCALE)
            self.dialog.render(buf)
            return

        # Sprites + animación de jab
        foe_sprite = CREATURE_SPRITES[self.foe.species]['front']
        my_sprite  = CREATURE_SPRITES[self.player_beast.species]['back']
        flash_now = (self.flash > 0 and (self.flash // 2) % 2 == 0)
        # Animación de cepo: vuelo, absorción, tensión y resolución.
        in_throw = self.mode == 'THROW_ANIM'
        throw_t = (time.time() - self.throw_anim_t) if in_throw else 999
        capture_breakout_t = self._capture_breakout_time() if in_throw else 999
        capture_absorb = in_throw and 0.52 <= throw_t < 1.04
        capture_contained = (
            in_throw and throw_t >= 0.88
            and (self.throw_anim_caught or throw_t < capture_breakout_t)
        )
        capture_breakout = (
            in_throw and not self.throw_anim_caught
            and capture_breakout_t <= throw_t < capture_breakout_t + 0.48
        )
        if in_throw:
            if capture_absorb and int(throw_t * 22) % 2 == 0:
                flash_now = True
            elif capture_breakout and int((throw_t - capture_breakout_t) * 20) % 2 == 0:
                flash_now = True
        # Calcula offset si hay jab activo
        jab_dx, jab_dy = 0, 0
        ja_t = time.time() - self.attack_anim_t if self.attack_anim_t else 999
        anim_kind = self._attack_anim_kind()
        anim_duration = self._attack_anim_duration()
        quake_shake = 0
        if 0 <= ja_t < min(0.28, anim_duration) and anim_kind in ('tackle', 'bite'):
            phase = ja_t / 0.14 if ja_t < 0.14 else (0.28 - ja_t) / 0.14
            mag = int(phase * (14 if anim_kind == 'tackle' else 6))
            if self.attack_anim_player:
                jab_dx, jab_dy = mag, -mag    # jugador embiste arriba-derecha
            else:
                jab_dx, jab_dy = -mag, mag    # enemigo embiste abajo-izquierda
        if anim_kind == 'quake' and 0 <= ja_t < anim_duration:
            quake_shake = int(math.sin((ja_t / anim_duration) * math.pi * 10) * 3)
        # Foe (top-right)
        foe_off_x = jab_dx if not self.attack_anim_player else 0
        foe_off_y = jab_dy if not self.attack_anim_player else 0
        if anim_kind == 'quake' and self.attack_anim_player:
            foe_off_x += quake_shake
        if not flash_now and not self.foe_captured_visual and not capture_contained:
            if self.foe_fainted_visual:
                ft = time.time() - self.foe_faint_t
                if ft < 0.50 and int(ft * 18) % 2 == 0:
                    sink = int((ft / 0.50) * 18)
                    put_sprite(buf, 98 + foe_off_x, 18 + foe_off_y + sink,
                               foe_sprite, scale=BATTLE_SPRITE_SCALE)
            else:
                put_sprite(buf, 98 + foe_off_x, 18 + foe_off_y, foe_sprite,
                           scale=BATTLE_SPRITE_SCALE)
        # Player back (bottom-left)
        sx = 18 + (random.randint(-2, 2) if self.shake > 0 else 0)
        my_off_x = jab_dx if self.attack_anim_player else 0
        my_off_y = jab_dy if self.attack_anim_player else 0
        if anim_kind == 'quake' and not self.attack_anim_player:
            my_off_x += quake_shake
        put_sprite(buf, sx + my_off_x, 52 + my_off_y, my_sprite,
                   scale=BATTLE_SPRITE_SCALE)
        if self.shake > 0: self.shake -= 1
        if self.flash > 0: self.flash -= 1

        if 0 <= ja_t < anim_duration:
            self._draw_attack_effect(buf, ja_t)

        if in_throw:
            start_x, start_y = 49, 90
            hit_x, hit_y = 126, 51
            trap_x, trap_y = 126, 70

            def _ease(p):
                p = max(0.0, min(1.0, p))
                return p * p * (3 - 2 * p)

            def _sparkle(cx, cy, q, strong=False):
                r = 3 + int(q * (7 if strong else 4))
                draw_star(buf, cx, cy, r, INK_DARK)
                if strong:
                    draw_capture_ring(buf, cx, cy, 5 + int(q * 10), INK_MID)

            if throw_t < 0.14:
                q = throw_t / 0.14
                wobble = int(math.sin(q * math.pi * 4) * 2)
                draw_capture_cepo(buf, start_x + wobble, start_y, closed=False, scale=2)
                draw_capture_ring(buf, start_x, start_y, 4 + int(q * 7), INK_MID)
            elif throw_t < 0.58:
                q = _ease((throw_t - 0.14) / 0.44)
                cx = int(start_x + (hit_x - start_x) * q)
                cy = int(start_y + (hit_y - start_y) * q
                         - 38 * math.sin(q * math.pi))
                old_q = max(0.0, q - 0.14)
                ox = int(start_x + (hit_x - start_x) * old_q)
                oy = int(start_y + (hit_y - start_y) * old_q
                         - 38 * math.sin(old_q * math.pi))
                draw_line(buf, ox, oy, cx, cy, INK_MID)
                draw_capture_cepo(buf, cx, cy, closed=False)
                if q > 0.58:
                    _sparkle(cx - 5, cy + 5, q - 0.58)
            elif throw_t < 1.04:
                q = _ease((throw_t - 0.58) / 0.46)
                ring_r = 8 + int(q * 26)
                draw_capture_ring(buf, hit_x, hit_y, ring_r, INK_DARK)
                draw_capture_ring(buf, hit_x, hit_y, 4 + int(q * 15), INK_MID)
                for ox, oy in ((-18, -12), (18, -8), (-15, 13), (13, 12)):
                    draw_line(buf, hit_x + ox, hit_y + oy,
                              trap_x, trap_y - int(12 * (1 - q)), INK_SHADOW)
                draw_diamond(buf, hit_x, hit_y, 6 + int(q * 6), INK_DARK)
                draw_capture_cepo(buf, trap_x, trap_y - int((1 - q) * 18),
                                  closed=q > 0.55, scale=2)
            else:
                off_x = 0
                off_y = 0
                for i, t0 in enumerate(self._capture_shake_times()):
                    dt = throw_t - t0
                    if -0.18 <= dt <= 0.22:
                        p = (dt + 0.18) / 0.40
                        amp = max(0, int((1 - p) * (6 - i)))
                        side = -1 if i % 2 == 0 else 1
                        off_x += int(math.sin(p * math.pi * 2) * amp * side)
                        off_y -= int(math.sin(p * math.pi) * 2)
                if capture_breakout:
                    q = _ease((throw_t - capture_breakout_t) / 0.48)
                    draw_capture_ring(buf, trap_x, trap_y, 8 + int(q * 28), INK_DARK)
                    draw_capture_ring(buf, trap_x, trap_y, 3 + int(q * 16), INK_MID)
                    draw_capture_cepo(buf, trap_x - int(q * 14),
                                      trap_y + int(q * 10),
                                      closed=False, scale=2)
                    _sparkle(trap_x, trap_y - 6, q, strong=True)
                else:
                    draw_capture_cepo(buf, trap_x + off_x, trap_y + off_y,
                                      closed=True, scale=2)
                    if self.throw_anim_caught and throw_t > 2.38:
                        q = _ease((throw_t - 2.38) / 0.50)
                        draw_capture_ring(buf, trap_x, trap_y, 6 + int(q * 18), INK_MID)
                        for dx, dy in ((0, -15), (12, -8), (-12, -8),
                                       (9, 9), (-9, 9)):
                            _sparkle(trap_x + dx, trap_y + dy, q)

        # Cuadros de info
        if not self.foe_captured_visual:
            draw_box(buf, 6, 6, 74, 30, fill=0, border=4)
            put_text(buf, 12, 12, self.foe.name[:8], color=4)
            foe_lv = f"NV{self.foe.level}"
            put_text(buf, 52, 12, foe_lv, color=4)
            put_text(buf, 12, 25, "PV", color=4)
            target_pct = self.foe.hp / self.foe.max_hp
            cur_pct = self.foe_hp_anim / self.foe.max_hp
            if cur_pct > target_pct:
                cur_pct = max(target_pct, cur_pct - 0.04)
                self.foe_hp_anim = cur_pct * self.foe.max_hp
            elif cur_pct < target_pct:
                self.foe_hp_anim = self.foe.hp
                cur_pct = target_pct
            draw_hp_bar(buf, 30, 26, 40, 4, self.foe_hp_anim, self.foe.max_hp)
            if self.foe.status:
                put_text(buf, 52, 25, self.foe.status, color=4)

        # Jugador
        draw_box(buf, 70, 72, 84, 36, fill=0, border=4)
        put_text(buf, 76, 80, self.player_beast.name[:8], color=4)
        player_lv = f"NV{self.player_beast.level}"
        put_text(buf, 126, 80, player_lv, color=4)
        put_text(buf, 76, 92, "PV", color=4)
        target_pct = self.player_beast.hp / self.player_beast.max_hp
        cur_pct = self.player_hp_anim / self.player_beast.max_hp
        if cur_pct > target_pct:
            cur_pct = max(target_pct, cur_pct - 0.03)
            self.player_hp_anim = cur_pct * self.player_beast.max_hp
        elif cur_pct < target_pct:
            self.player_hp_anim = self.player_beast.hp
            cur_pct = target_pct
        draw_hp_bar(buf, 94, 93, 46, 4, self.player_hp_anim,
                    self.player_beast.max_hp)
        put_text(buf, 104, 97,
                 f"{self.player_beast.hp:>2}/{self.player_beast.max_hp:<2}",
                 color=4)
        draw_xp_bar(buf, 94, 104, 46, self.player_beast)
        if self.player_beast.status:
            put_text(buf, 126, 97, self.player_beast.status, color=4)

        # Cuadro inferior según modo
        if self.mode == 'MENU':
            draw_box(buf, 0, SH - 36, SW, 36, fill=0, border=4)
            opts = [('LUCHA',28,SH-28),('OBJETO',94,SH-28),
                    ('EQUIPO',28,SH-12),('HUIR',94,SH-12)]
            for i, (txt, x, y) in enumerate(opts):
                if i == self.menu_idx:
                    put_text(buf, x - 6, y, '►', color=4)
                put_text(buf, x, y, txt, color=4)
        elif self.mode == 'MOVE':
            draw_box(buf, 0, SH - 38, SW, 38, fill=0, border=4)
            detail_x = 104
            for y in range(SH - 34, SH - 4):
                buf[y][98] = INK_DARK
            for i, (mk, pp) in enumerate(self.player_beast.moves[:4]):
                x = 18
                y = SH - 34 + i * 8
                if i == self.move_idx:
                    put_text(buf, x - 8, y, '►', color=4)
                put_text(buf, x, y, MOVES[mk]['name'][:12], color=4)
            if self.move_idx < len(self.player_beast.moves):
                mk = self.player_beast.moves[self.move_idx][0]
                pp = self.player_beast.moves[self.move_idx][1]
                m = MOVES[mk]
                put_text(buf, detail_x, SH - 33, m['type'][:7], color=4)
                put_text(buf, detail_x, SH - 23, f"PP {pp:>2}/{m['pp']:<2}", color=4)
                put_text(buf, detail_x, SH - 13, f"POT {m['power']:>2}", color=4)
        elif self.mode == 'THROW_ANIM':
            pass
        else:
            self.dialog.render(buf)


# ============================================================
# 17. JUEGO PRINCIPAL · loop, transiciones, eventos
# ============================================================
class Game:
    def __init__(self, state):
        self.state = state
        self.maps = build_maps()
        self.dialog = None
        self.battle = None
        self.anim_frame = 0
        self.water_t = time.time()
        self.water_anim = 0
        self.pending_warp = None
        self.flash_t = 0
        self.transition = None      # Transition activa (pre-combate, fade…)
        self.main_menu = None       # MainMenu abierto con START
        self.starter_menu = None    # elección de fámulo inicial
        self.starter_inspect = None # elección desde cápsulas del laboratorio
        self.cutscene = None        # escenas automáticas de historia
        self.trade_scene = None     # escena de intercambio con NPC
        self.pending_battle_tag = None  # 'rival' / 'gym' / None — para recompensas al ganar
        self._last_music_map = None # detecta cambios de música por zona
        self._resume_map_music_at = 0.0
        self._repair_loaded_position()

    @property
    def gm(self): return self.maps[self.state.map_id]

    SAFE_STARTS = {
        'home': (5, 6, 'down'),
        'rival_home': (5, 6, 'down'),
        'lab': (11, 13, 'down'),
        'town': (10, 17, 'up'),
        'route': (9, 1, 'down'),
        'route2': (10, 1, 'down'),
        'echo_town': (4, 5, 'down'),
        'echo_house': (6, 7, 'up'),
        'echo_shop': (8, 8, 'up'),
        'gym': (11, 9, 'up'),
    }

    def _repair_loaded_position(self):
        if self.state.map_id not in self.maps:
            self.state.map_id = 'home'
        gm = self.maps[self.state.map_id]
        npcs = active_map_npcs(gm, self.state)
        if gm.walkable(self.state.x, self.state.y, npcs):
            return
        x, y, facing = self.SAFE_STARTS.get(self.state.map_id,
                                            self.SAFE_STARTS['home'])
        self.state.x, self.state.y, self.state.facing = x, y, facing

    def _item_at(self, x, y):
        for it in active_map_items(self.gm, self.state):
            if it['x'] == x and it['y'] == y:
                return it
        return None

    def _npc_at(self, x, y):
        for npc in active_map_npcs(self.gm, self.state):
            if npc['x'] == x and npc['y'] == y:
                return npc
        return None

    def _pickup_item(self, it):
        key = it['item']
        qty = it.get('qty', 1)
        self.state.flags.add(it['flag'])
        self.state.bag[key] = self.state.bag.get(key, 0) + qty
        name = ITEMS.get(key, {}).get('name', key.upper())
        play_sfx('item_get')
        if qty == 1:
            self.dialog = Dialog([f"¡ENCUENTRAS {name}!",
                                  "LO GUARDAS EN LA MOCHILA."])
        else:
            self.dialog = Dialog([f"¡ENCUENTRAS {qty} {name}!",
                                  "LOS GUARDAS EN LA MOCHILA."])

    def _starter_slot_at(self, x, y):
        if self.state.map_id != 'lab' or 'has_starter' in self.state.flags:
            return None
        for slot in STARTER_LAB_SLOTS:
            if slot['x'] == x and slot['y'] == y:
                return slot
        return None

    def _open_starter_choice(self, slot):
        if 'starter_prompted' not in self.state.flags:
            self.dialog = Dialog([
                "PROF. ARCON TE HACE",
                "UNA SEÑA.",
                "HABLA CON EL ANTES",
                "DE TOCAR LA MESA.",
            ])
            return

        def after_pick(sp):
            self.dialog = Dialog([
                f"¡HAS RECIBIDO A {SPECIES[sp]['name']}!",
                "PROF.: BUENA ELECCION.",
                "ESE FAMULO YA",
                "CONFIA EN TI.",
                "AHORA BUSCA A DARIO",
                "EN SENDA RAIZ.",
            ])
        self.starter_inspect = StarterInspectScene(
            self.state, slot['species'], after=after_pick)

    def _maybe_start_lab_intro(self):
        if self.state.map_id != 'lab':
            return False
        if 'has_starter' in self.state.flags:
            return False
        if 'starter_prompted' in self.state.flags:
            return False
        self.state.flags.add('starter_prompted')
        self.cutscene = LabIntroCutscene(self)
        return True

    def _complete_mushroom_quest(self):
        if 'mushroom_quest_done' in self.state.flags:
            self.dialog = Dialog([
                "LA SETA ECO HACE",
                "CANTAR MIS MACETAS.",
                "GRACIAS OTRA VEZ.",
            ])
            return
        if self.state.bag.get('seta_eco', 0) <= 0:
            self.dialog = Dialog([
                "SI VES UNA SETA ECO",
                "EN CUEVA ECO, TRAEMELA.",
                "TE PAGARE CON CEPO.",
            ])
            return
        self.state.bag['seta_eco'] -= 1
        self.state.flags.add('mushroom_quest_done')
        self.state.bag['cepo'] = self.state.bag.get('cepo', 0) + 3
        self.state.money += 90
        play_sfx('confirm')
        self.dialog = Dialog([
            "¡ESTA ES!",
            "LA SETA ECO RESUENA.",
            "TOMA 3 CEPO",
            "Y 90$.",
        ])

    def _trade_nimbri(self):
        if 'trade_nimbri' in self.state.flags:
            self.dialog = Dialog([
                "CUIDA BIEN DE SOMBRI.",
                "SE ESCONDE CERCA",
                "DE LAS FAROLAS.",
            ])
            return
        idx = next((i for i, b in enumerate(self.state.team)
                    if b.species == 'ratin'), None)
        if idx is None:
            self.dialog = Dialog([
                "NECESITO UN RATIN",
                "PARA EL CAMBIO.",
                "SI ME DAS UNO,",
                "TE DOY MI SOMBRI.",
            ])
            return
        if len(self.state.team) <= 1:
            self.dialog = Dialog([
                "NO TE DEJARE SIN",
                "FAMULOS DE CAMINO.",
                "CAPTURA OTRO ANTES",
                "DE DARME A RATIN.",
            ])
            return
        self.trade_scene = TradeScene(
            self.state,
            give_species='ratin',
            receive_species='nimbri',
            npc_name='COLEC.',
            flag='trade_nimbri',
        )

    def _field_heal(self):
        if not self.state.team:
            self.dialog = Dialog([
                "VIAJAR SIN FAMULOS",
                "ES MUY SILENCIOSO.",
            ])
            return
        self.state.restore_party()
        play_sfx('heal')
        self.dialog = Dialog([
            "LISTO.",
            "TUS FAMULOS RESPIRAN",
            "MEJOR CON EL ECO.",
        ])

    # Musica por area (datos en lore_data.py junto al resto del flujo).
    MAP_MUSIC = AREA_MUSIC

    def update_music_for_map(self):
        """Cambia la música si el mapa actual lo requiere y no estamos
        en combate o transición."""
        if self.battle or self.transition:
            return
        if self.dialog and self._resume_map_music_at:
            return
        if self._resume_map_music_at:
            if time.time() < self._resume_map_music_at:
                return
            self._resume_map_music_at = 0.0
        track = self.MAP_MUSIC.get(self.state.map_id, 'overworld')
        if track != self._last_music_map:
            self._last_music_map = track
            play_music(track)

    def _resume_map_music_now(self):
        self._resume_map_music_at = 0.0
        self._last_music_map = None
        self.update_music_for_map()

    def _trainer_revisit_lines(self, ev):
        done_by_event = {
            'rival_battle': 'rival_battled',
            'moss_trainer_battle': 'trainer_lira',
            'miner_battle': 'miner_mauro',
            'gym_trainer_battle': 'trainer_silva',
        }
        flag = done_by_event.get(ev)
        if flag and flag in self.state.flags:
            return TRAINER_REVISIT_LINES.get(ev)
        if ev == 'gym_battle' and 'gym_brezo' in self.state.badges:
            return TRAINER_REVISIT_LINES.get(ev)
        return None

    def _post_battle_music_delay(self, battle):
        if battle.result == 'caught':
            return 4.4
        if battle.result == 'win':
            return 0.0
        return 0.0

    TRAINER_DONE_FLAGS = {
        'rival_battle': 'rival_battled',
        'moss_trainer_battle': 'trainer_lira',
        'miner_battle': 'miner_mauro',
        'gym_trainer_battle': 'trainer_silva',
    }

    def _pending_trainer_flag(self, npc):
        ev = npc.get('event')
        flag = self.TRAINER_DONE_FLAGS.get(ev)
        if not flag or flag in self.state.flags:
            return None
        if ev == 'moss_trainer_battle' and 'rival_battled' not in self.state.flags:
            return None
        if ev == 'miner_battle' and 'trainer_lira' not in self.state.flags:
            return None
        return flag

    def _npc_sees_player(self, npc):
        sight = int(npc.get('sight', 0) or 0)
        if sight <= 0:
            return False
        if not self._pending_trainer_flag(npc):
            return False
        if not self.state.team or self.state.team[0].hp <= 0:
            return False
        notice_radius = int(npc.get('notice_radius', 1))
        if abs(self.state.x - npc['x']) + abs(self.state.y - npc['y']) <= notice_radius:
            return True
        vecs = {
            'up': (0, -1), 'down': (0, 1),
            'left': (-1, 0), 'right': (1, 0),
        }
        dx, dy = vecs.get(npc.get('facing', 'down'), (0, 1))
        blockers = {(n['x'], n['y']) for n in active_map_npcs(self.gm, self.state)
                    if n is not npc}
        for dist in range(1, sight + 1):
            x = npc['x'] + dx * dist
            y = npc['y'] + dy * dist
            if (x, y) == (self.state.x, self.state.y):
                return True
            if (x, y) in blockers:
                return False
            ch = self.gm.tile(x, y)
            if ch not in TILE_DEF or not TILE_DEF[ch][1]:
                return False
        return False

    def _maybe_start_trainer_notice(self):
        for npc in active_map_npcs(self.gm, self.state):
            if self._npc_sees_player(npc):
                self.cutscene = TrainerNoticeScene(self, npc)
                return True
        return False

    # --- animación de pasos -------------------------------------
    def _blocked_warp_lines(self, nx, ny, target):
        dst = target[0]
        cur = self.state.map_id
        if cur == 'town' and dst == 'route' and 'has_starter' not in self.state.flags:
            return GATE_LINES['town_route_no_starter']
        if cur == 'route' and dst == 'route2':
            if 'rival_battled' not in self.state.flags:
                return GATE_LINES['route_cave_no_rival']
            if 'trainer_lira' not in self.state.flags:
                return GATE_LINES['route_cave_no_lira']
        if cur == 'route2' and dst == 'echo_town' and 'miner_mauro' not in self.state.flags:
            return GATE_LINES['cave_gym_no_mauro']
        return None

    def try_move(self, dx, dy):
        # giro instantáneo si miras a otro lado
        new_face = {(0,-1):'up',(0,1):'down',(-1,0):'left',(1,0):'right'}[(dx,dy)]
        if self.state.facing != new_face:
            self.state.facing = new_face
        nx, ny = self.state.x + dx, self.state.y + dy
        if not self.gm.walkable(nx, ny, active_map_npcs(self.gm, self.state)):
            return
        if self._item_at(nx, ny):
            return
        if self._starter_slot_at(nx, ny):
            return
        if (nx, ny) in self.gm.warps:
            blocked = self._blocked_warp_lines(nx, ny, self.gm.warps[(nx, ny)])
            if blocked:
                play_sfx('cancel')
                self.dialog = Dialog(blocked)
                return
        self.state.x = nx
        self.state.y = ny
        self.state.steps += 1
        self.anim_frame = (self.anim_frame + 1) % 2
        # warp?
        if (nx, ny) in self.gm.warps:
            tgt = self.gm.warps[(nx, ny)]
            self.pending_warp = tgt
            self.flash_t = time.time()
            # puerta (c) o escaleras (X) suenan distinto a un warp de ruta
            src = self.gm.tile(nx, ny)
            if src in ('c', 'X'):
                play_sfx('door')
            else:
                play_sfx('warp')
            return
        # entrenador con linea de vision?
        if self._maybe_start_trainer_notice():
            return
        # encuentro?
        if self.gm.special(nx, ny) == 'tall_grass' and self.gm.encounters:
            if random.randint(1, 100) <= 12:
                self.start_wild_encounter()

    def trigger_encounter(self, species, lvl, is_trainer=False,
                          foe_team=None, trainer_name=None, trainer_key=None,
                          battle_music=None):
        """Dispara una transición pre-combate sincronizada con SFX encounter.
        La Battle se crea cuando termina la transición. Soporta un solo
        fámulo (species/lvl) o un equipo (foe_team)."""
        play_sfx('encounter')
        stop_music()
        state = self.state
        def begin():
            self.battle = Battle(
                state,
                foe_species=species,
                foe_level=lvl,
                foe_team=foe_team,
                is_trainer=is_trainer,
                trainer_name=trainer_name,
                trainer_key=trainer_key,
            )
            music = battle_music or ('trainer_battle' if is_trainer else 'battle')
            play_music(music)
        self.transition = Transition('flash_wipe', duration=1.1, after=begin)

    def start_wild_encounter(self):
        if not self.state.team:
            return
        if self.state.team[0].hp <= 0:
            return
        total = sum(w for _, _, _, w in self.gm.encounters)
        r = random.randint(1, total)
        acc = 0
        for sp, lo, hi, w in self.gm.encounters:
            acc += w
            if r <= acc:
                lvl = random.randint(lo, hi)
                self.trigger_encounter(sp, lvl, is_trainer=False)
                return

    def interact(self):
        # mira la celda enfrente
        d = {'up':(0,-1),'down':(0,1),'left':(-1,0),'right':(1,0)}[self.state.facing]
        tx, ty = self.state.x + d[0], self.state.y + d[1]
        # NPC ahí?
        npc = self._npc_at(tx, ty)
        if npc:
            self._talk_to(npc)
            return
        if self.gm.tile(tx, ty) == 'm':
            npc = self._npc_at(tx + d[0], ty + d[1])
            if npc:
                self._talk_to(npc)
                return
        item = self._item_at(tx, ty)
        if item:
            self._pickup_item(item)
            return
        starter_slot = self._starter_slot_at(tx, ty)
        if starter_slot:
            self._open_starter_choice(starter_slot)
            return
        # cartel?
        sign_lines = self._sign_lines(tx, ty)
        if sign_lines:
            self.dialog = Dialog(sign_lines)
            return
        # tile interactivo (p.ej. PC)
        special = self.gm.special(tx, ty)
        if special == 'pc':
            play_sfx('menu')
            self.main_menu = MainMenu(self.state)
            self.main_menu.sub = BoxMenu(self.state)
            return

    def _fmt(self, s):
        return s.replace('{p}', self.state.player_name).replace('{r}', self.state.rival_name)

    def _sign_lines(self, tx, ty):
        if (tx, ty) not in self.gm.signs:
            return None
        if self.state.map_id == 'route' and (tx, ty) == (15, 14):
            if 'trainer_lira' not in self.state.flags:
                return [
                    "BOCA DE CUEVA ECO.",
                    "LIRA REVISA",
                    "A QUIEN ENTRA.",
                ]
            return [
                "BOCA DE CUEVA ECO.",
                "EL ECO YA CONOCE",
                "TUS PASOS.",
            ]
        if self.state.map_id == 'route2' and (tx, ty) == (15, 13):
            if 'miner_mauro' not in self.state.flags:
                return [
                    "AL ESTE:",
                    "CIUDAD ECO.",
                    "MAURO GUARDA",
                    "LA SALIDA.",
                ]
            return [
                "AL ESTE:",
                "CIUDAD ECO.",
                "LA SALIDA RESPIRA",
                "TRANQUILO.",
            ]
        if self.state.map_id == 'gym' and (tx, ty) == (11, 4):
            return [
                "GIMNASIO ECO.",
                "AQUI HELIA ENTRENA",
                "CON LUZ Y RAICES.",
            ]
        return self._fmt(self.gm.signs[(tx, ty)]).split('\n')

    def _talk_to(self, npc):
        npc['facing'] = {
            'up': 'down', 'down': 'up',
            'left': 'right', 'right': 'left',
        }.get(self.state.facing, npc.get('facing', 'down'))
        lines = [self._fmt(L) for L in npc.get('lines', [])]
        ev = npc.get('event')
        revisit_lines = self._trainer_revisit_lines(ev)
        if revisit_lines:
            self.dialog = Dialog(revisit_lines)
            return

        def after():
            if ev == 'gift_starter' and 'has_starter' not in self.state.flags:
                if 'starter_prompted' not in self.state.flags:
                    self._maybe_start_lab_intro()
                else:
                    self.dialog = Dialog([
                        "ELIGE UNA CAPSULA",
                        "DE LA MESA.",
                        "MIRALA DE FRENTE",
                        "Y PULSA A.",
                    ])
            elif ev == 'gift_starter':
                self.dialog = Dialog([
                    "TU FAMULO TE MIRA",
                    "CON GANAS DE AVENTURA.",
                    "SIGUE TU OBJETIVO",
                    "DESDE EL MENU.",
                ])
            elif ev == 'rival_battle' and 'rival_battled' not in self.state.flags:
                if not self.state.team:
                    self.dialog = Dialog([
                        "¡VUELVE CUANDO TENGAS",
                        "TU PROPIO FAMULO!",
                    ])
                    return
                # Flag se pondrá sólo si ganas (ver Game.step)
                self.pending_battle_tag = 'rival'
                self.trigger_encounter(self.state.rival_starter_species(), 6,
                                       is_trainer=True,
                                       trainer_key='rival')
            elif ev == 'rival_battle' and 'rival_battled' in self.state.flags:
                self.dialog = Dialog([
                    "¡BUEN COMBATE, {p}!".replace('{p}', self.state.player_name),
                    "LIRA ESPERA JUNTO",
                    "A CUEVA ECO.",
                ])
            elif ev == 'moss_trainer_battle' and 'trainer_lira' not in self.state.flags:
                if not self.state.team:
                    self.dialog = Dialog([
                        "PRIMERO NECESITAS",
                        "UN FAMULO PROPIO.",
                    ])
                    return
                self.pending_battle_tag = 'scout'
                self.trigger_encounter(
                    None, None,
                    foe_team=[('muspi', 5), ('ratin', 6)],
                    is_trainer=True,
                    trainer_name='LIRA',
                    trainer_key='scout',
                )
            elif ev == 'gym_trainer_battle' and 'trainer_silva' not in self.state.flags:
                if not self.state.team:
                    self.dialog = Dialog([
                        "VUELVE CON UN",
                        "FAMULO PROPIO.",
                    ])
                    return
                self.pending_battle_tag = 'gym_trainer'
                self.trigger_encounter(
                    None, None,
                    foe_team=[('frondi', 8), ('muspi', 8)],
                    is_trainer=True,
                    trainer_name='SILVA',
                    trainer_key='scout',
                )
            elif ev == 'mushroom_quest':
                self._complete_mushroom_quest()
            elif ev == 'trade_nimbri':
                self._trade_nimbri()
            elif ev == 'gym_battle' and 'gym_brezo' not in self.state.badges:
                self.pending_battle_tag = 'gym'
                self.trigger_encounter(
                    None, None,
                    foe_team=[('frondi', 8), ('frondi', 10)],
                    is_trainer=True,
                    trainer_name='HELIA',
                    trainer_key='leader',
                    battle_music='gym_battle',
                )
            elif ev == 'gym_battle' and 'gym_brezo' in self.state.badges:
                self.dialog = Dialog([
                    "YA TIENES LA INSIGNIA HOJA.",
                    "CIUDAD ECO",
                    "GUARDA TU ECO.",
                ])
            elif ev == 'shop':
                self.main_menu = MainMenu(self.state)
                self.main_menu.sub = ShopMenu(self.state)
            elif ev == 'miner_battle' and 'miner_mauro' not in self.state.flags:
                self.pending_battle_tag = 'miner'
                self.trigger_encounter(
                    None, None,
                    foe_team=[('rocan', 9), ('rocan', 11)],
                    is_trainer=True,
                    trainer_name='MAURO',
                    trainer_key='miner',
                )
            elif ev == 'miner_battle' and 'miner_mauro' in self.state.flags:
                self.dialog = Dialog([
                    "LA SALIDA YA",
                    "NO PROTESTA.",
                    "HELIA TE ESPERA",
                    "EN CIUDAD ECO.",
                ])
            elif ev == 'field_heal':
                self._field_heal()
            elif ev == 'home_heal':
                if self.state.team:
                    self.state.restore_party()
                    play_sfx('heal')
                    self.dialog = Dialog([
                        "DESCANSA UN POCO.",
                        "TUS FAMULOS ESTAN",
                        "COMO NUEVOS.",
                        *story_objective_lines(self.state)[1:],
                    ])
                else:
                    self.dialog = Dialog([
                        "EL PROF. ARCON TE ESPERA",
                        "EN EL LABORATORIO.",
                    ])
        self.dialog = Dialog(lines, after=after)

    # --- main step ----------------------------------------------
    def step(self, key):
        # batalla
        if self.battle:
            self.battle.tick(key)
            if self.battle.mode == 'DONE':
                finished_battle = self.battle
                won = self.battle.result == 'win'
                tag = getattr(self, 'pending_battle_tag', None)
                # regenerar parcialmente si pierdes
                if self.battle.result == 'lose':
                    self.state.restore_party()
                    play_sfx('heal')
                    self.state.map_id = 'home'
                    self.state.x, self.state.y = 5, 6
                    self.state.facing = 'down'
                # Recompensas según el tag del combate, sólo si hay victoria
                if won and tag == 'rival':
                    self.state.flags.add('rival_battled')
                    self.state.money += 80
                elif won and tag == 'scout':
                    self.state.flags.add('trainer_lira')
                    self.state.money += 120
                elif won and tag == 'gym_trainer':
                    self.state.flags.add('trainer_silva')
                    self.state.money += 140
                elif won and tag == 'gym' and 'gym_brezo' not in self.state.badges:
                    self.state.badges.append('gym_brezo')
                    self.state.money += 250
                elif won and tag == 'miner':
                    self.state.flags.add('miner_mauro')
                    self.state.money += 150
                # limpiar tag al acabar (gane o pierda)
                self.pending_battle_tag = None
                self.battle = None
                self._last_music_map = None
                delay = self._post_battle_music_delay(finished_battle)
                if delay:
                    self._resume_map_music_at = time.time() + delay
                else:
                    self.update_music_for_map()
            return
        if (
            self._resume_map_music_at
            and time.time() >= self._resume_map_music_at
            and not self.dialog
        ):
            self.update_music_for_map()
        # transición visual (pre-combate, fades)
        if self.transition:
            self.transition.tick()
            if self.transition.done:
                self.transition = None
            return
        # escena de intercambio
        if getattr(self, 'trade_scene', None):
            if self.trade_scene.tick(key):
                self.trade_scene = None
            return
        # menú principal (START)
        if getattr(self, 'main_menu', None):
            if self.main_menu.tick(key):
                self.main_menu = None
            return
        # selector de inicial
        if getattr(self, 'starter_menu', None):
            if self.starter_menu.tick(key):
                self.starter_menu = None
            return
        # inspección de cápsula inicial
        if getattr(self, 'starter_inspect', None):
            if self.starter_inspect.tick(key):
                self.starter_inspect = None
            return
        # escenas automáticas de historia
        if getattr(self, 'cutscene', None):
            if self.cutscene.tick(key):
                self.cutscene = None
            return
        # diálogo
        if self.dialog:
            self.dialog.tick(key)
            if self.dialog.done:
                aft = self.dialog.after
                self.dialog = None
                if aft: aft()
            return
        # warp animation: flash blanco breve
        if self.pending_warp:
            if time.time() - self.flash_t > 0.25:
                tgt_map, tx, ty, fc = self.pending_warp
                self.state.map_id = tgt_map
                self.state.x, self.state.y = tx, ty
                self.state.facing = fc
                self.pending_warp = None
                self.update_music_for_map()
                self._maybe_start_lab_intro()
            return
        # input overworld
        if self._maybe_start_lab_intro():
            return
        if key == 'UP':    self.try_move(0, -1)
        elif key == 'DOWN':self.try_move(0, 1)
        elif key == 'LEFT':self.try_move(-1, 0)
        elif key == 'RIGHT':self.try_move(1, 0)
        elif key == 'A':   self.interact()
        elif key == 'START':
            play_sfx('menu')
            self.main_menu = MainMenu(self.state)

    def is_animating(self):
        if self.battle:
            return self.battle.is_animating()
        if self.transition or self.pending_warp:
            return True
        if getattr(self, 'cutscene', None):
            return self.cutscene.is_animating()
        if self.dialog and self.dialog.is_animating():
            return True
        if getattr(self, 'starter_menu', None):
            msg = getattr(self.starter_menu, 'msg', None)
            return bool(msg and msg.is_animating())
        if getattr(self, 'starter_inspect', None):
            msg = getattr(self.starter_inspect, 'msg', None)
            return bool(msg and msg.is_animating())
        if getattr(self, 'trade_scene', None):
            return self.trade_scene.is_animating()
        if getattr(self, 'main_menu', None):
            dialogs = [getattr(self.main_menu, 'toast', None)]
            sub = getattr(self.main_menu, 'sub', None)
            dialogs.append(getattr(sub, 'msg', None))
            detail = getattr(sub, 'detail', None)
            dialogs.append(getattr(detail, 'msg', None))
            return any(d and d.is_animating() for d in dialogs)
        return False

    # --- render --------------------------------------------------
    def render(self, buf):
        # animación agua
        if time.time() - self.water_t > 0.45:
            self.water_anim ^= 1
            self.water_t = time.time()
        if self.battle:
            self.battle.render(buf)
            if self.transition:
                self.transition.apply(buf)
            return
        # warp flash
        if self.pending_warp:
            fill_rect(buf, 0, 0, SW, SH, 0)
            return
        if getattr(self, 'starter_inspect', None):
            self.starter_inspect.render(buf)
            return
        if getattr(self, 'trade_scene', None):
            self.trade_scene.render(buf)
            return
        render_overworld(buf, self.state, self.gm, self.water_anim)
        if getattr(self, 'cutscene', None):
            self.cutscene.render_dialog(buf)
            return
        if getattr(self, 'starter_menu', None):
            self.starter_menu.render(buf)
            return
        if self.dialog:
            self.dialog.render(buf)
        if getattr(self, 'main_menu', None):
            self.main_menu.render(buf)
        # overlay de transición al final (pre-combate, fades)
        if self.transition:
            self.transition.apply(buf)
        # mini HUD: nombre del mapa arriba a la derecha si no hay diálogo
        if not self.dialog:
            label = AREA_LABELS.get(self.state.map_id, '')
            if label:
                w = text_width(label) + 6
                draw_box(buf, SW - w - 2, 2, w, 12, fill=0, border=4)
                put_text(buf, SW - w + 1, 5, label, color=4)


# ============================================================
# 18. SAVE / LOAD
# ============================================================
def save_game(state):
    tmp_path = SAVE_PATH + '.tmp'
    try:
        save_dir = os.path.dirname(SAVE_PATH)
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(state.to_dict(), f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, SAVE_PATH)
        return True, None
    except Exception as exc:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        return False, exc

def load_game():
    if not os.path.exists(SAVE_PATH):
        return None
    try:
        with open(SAVE_PATH, encoding='utf-8') as f:
            d = json.load(f)
        s = State()
        s.load(d)
        return s
    except Exception:
        return None

# ============================================================
# 19. TITLE SCREEN
# ============================================================
TITLE_MENU_TOP = 110

def title_options(has_save):
    opts = ["NUEVO JUEGO"]
    if has_save:
        opts.append("CONTINUAR")
    return opts

def title_menu_y0(has_save):
    return 116 if has_save else 122

def draw_big_text(buf, text, px, py, scale=2, color=INK_DARK):
    cx = px
    for ch in text.upper():
        g = FONT.get(ch) or FONT.get(' ')
        for gy, row in enumerate(g):
            for gx, b in enumerate(row):
                if b != '1':
                    continue
                for sy in range(scale):
                    for sx in range(scale):
                        xx = cx + gx * scale + sx
                        yy = py + gy * scale + sy
                        if 0 <= xx < SW and 0 <= yy < SH:
                            buf[yy][xx] = color
        cx += (5 + 1) * scale

def draw_title_fallback(buf):
    fill_rect(buf, 0, 0, SW, SH, INK_BG)
    for x in range(SW):
        buf[0][x] = INK_DARK
        buf[SH - 1][x] = INK_DARK
    for y in range(SH):
        buf[y][0] = INK_DARK
        buf[y][SW - 1] = INK_DARK
    for x in range(5, SW - 5):
        buf[4][x] = INK_DARK
        buf[SH - 5][x] = INK_DARK
    for y in range(5, SH - 5):
        buf[y][4] = INK_DARK
        buf[y][SW - 5] = INK_DARK

    title = "FAMULO"
    title_scale = 3
    tw = len(title) * (5 + 1) * title_scale
    draw_big_text(buf, title, (SW - tw) // 2 + 2, 16 + 2, scale=title_scale, color=INK_MID)
    draw_big_text(buf, title, (SW - tw) // 2, 16, scale=title_scale, color=INK_DARK)

    put_sprite(buf, 38, 55, PLAYER[('down', 0)], scale=2)
    title_sprite = CREATURE_SPRITES['flamur']['front']
    put_sprite(buf, 78, 47, title_sprite)
    for x in range(28, 132):
        if x % 3:
            buf[99][x] = INK_MID
        if x % 4 == 0:
            buf[101][x] = INK_SHADOW

def draw_title_menu(buf, has_save, selected=None, blink=True):
    fill_rect(buf, 8, TITLE_MENU_TOP, SW - 16, 29, INK_BG)
    for x in range(12, SW - 12):
        buf[TITLE_MENU_TOP + 1][x] = INK_MID
    opts = title_options(has_save)
    y0 = title_menu_y0(has_save)
    for i, opt in enumerate(opts):
        yy = y0 + i * 11
        ww = text_width(opt)
        xx = (SW - ww) // 2
        put_text(buf, xx, yy, opt, color=INK_DARK)
        if selected == i and blink:
            put_text(buf, xx - 10, yy, '►', color=INK_DARK)

def draw_title(buf, has_save, selected=None, blink=True):
    if TITLE_SCREEN_ART is not None:
        for y, row in enumerate(TITLE_SCREEN_ART):
            buf[y] = row[:]
    else:
        draw_title_fallback(buf)
    draw_title_menu(buf, has_save, selected, blink)

def title_screen(inp):
    saved = load_game()
    has_save = saved is not None
    sel = 0
    options = title_options(has_save)
    blink = 1
    blink_t = time.time()
    last = None
    dirty = True
    play_music('title')
    while True:
        if time.time() - blink_t > 0.4:
            blink ^= 1
            blink_t = time.time()
            dirty = True
        if dirty or last is None:
            buf = new_buffer()
            draw_title(buf, has_save, sel, bool(blink))
            flush(buf, last)
            last = buf
            dirty = False
        k = inp.poll(0.025)
        if k == 'UP' and len(options) > 1:
            sel = (sel - 1) % len(options); play_sfx('cursor'); dirty = True
        elif k == 'DOWN' and len(options) > 1:
            sel = (sel + 1) % len(options); play_sfx('cursor'); dirty = True
        elif k == 'A':
            play_sfx('confirm')
            if options[sel] == 'NUEVO JUEGO':
                return State()
            return saved
        elif k == 'QUIT':
            return None


# ============================================================
# 20. MAIN
# ============================================================
def main():
    global AUDIO
    # CLI flags
    no_audio = '--no-audio' in sys.argv
    # comprobar tamaño de terminal
    size = os.get_terminal_size()
    needed_cols = SW
    needed_rows = SH // 2 + 2
    if size.columns < needed_cols or size.lines < needed_rows:
        print(f"Terminal demasiado pequeña.")
        print(f"Necesitas al menos {needed_cols} cols x {needed_rows} filas.")
        print(f"Tienes {size.columns} x {size.lines}.")
        return

    # Inicializar audio (genera WAVs si no existen, ~0.4s)
    if audio_gb is not None and not no_audio:
        print("Cargando audio...", end='', flush=True)
        AUDIO = audio_gb.get()
        print(" listo.")

    inp = Input()
    sys.stdout.write(HIDE + NOWRAP + CLEAR)
    sys.stdout.flush()
    try:
        state = title_screen(inp)
        if state is None:
            return
        if not state.team and 'has_starter' not in state.flags:
            game = Game(state)
            game.dialog = Dialog([
                f"¡BIENVENIDO, {state.player_name}!",
                "BAJA Y SAL DE CASA.",
                "EL PROF. ARCON TE ESPERA",
                "EN EL LABORATORIO.",
            ])
        else:
            game = Game(state)
        # Música según el mapa donde arrancamos
        game.update_music_for_map()

        last_buf = None
        last_render_t = 0.0
        target_frame = 1 / 30
        while True:
            k = inp.poll(0.008)
            if k == 'QUIT':
                break
            game.step(k)
            now = time.time()
            if (
                last_buf is None or
                k is not None or
                now - last_render_t >= target_frame
            ):
                buf = new_buffer()
                game.render(buf)
                flush(buf, last_buf)
                last_buf = buf
                last_render_t = now
    finally:
        stop_music()
        sys.stdout.write(WRAP + SHOW + RESET + '\n')
        inp.restore()


if __name__ == '__main__':
    main()
