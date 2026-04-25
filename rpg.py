#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BESTIARIO DEL VALLE BREZO
Mini-RPG estilo Game Boy en terminal. Mecánicas y estética de la era DMG,
pero con criaturas, mundo, nombres y arte 100% originales.
"""
import sys, os, time, select, termios, tty, json, random, signal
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
# 1. CONFIG · paleta DMG y constantes de pantalla
# ============================================================
PAL = [(155, 188, 15), (139, 172, 15), (48, 98, 48), (15, 56, 15)]

TS = 8                  # tile = 8x8 px
VW, VH = 16, 12         # vista = 16x12 tiles
SW, SH = VW * TS, VH * TS  # 128 x 96 px
SAVE_PATH = os.path.expanduser("~/gb-game/save.json")

def fg(c): return f"\x1b[38;2;{PAL[c][0]};{PAL[c][1]};{PAL[c][2]}m"
def bg(c): return f"\x1b[48;2;{PAL[c][0]};{PAL[c][1]};{PAL[c][2]}m"
RESET = "\x1b[0m"
HIDE  = "\x1b[?25l"
SHOW  = "\x1b[?25h"
CLEAR = "\x1b[2J\x1b[H"
HOME  = "\x1b[H"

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
}

# ============================================================
# 4. SPRITE DEL JUGADOR · 16x16, 4 direcciones, 2 frames
# ============================================================
def _sp(s):
    """Convierte ASCII art en matriz de paleta. ' '/0=transparente."""
    legend = {' ': 0, '.': 1, 'o': 2, '#': 3, 'x': 0}
    out = []
    for line in s.strip("\n").split("\n"):
        out.append([legend.get(c, 0) for c in line])
    return out

# Protagonista estilo RPG-GB · gorra con visera, pelo lados, cara
# centrada, cuerpo y zapatos definidos.
# Esquema de color elegido para evitar el "halo verde":
#   `#` = 3 darkest  → gorra, contornos, ropa oscura, ojos, zapatos
#   `o` = 2 medium   → pelo y cara (mismo tono = piel oscura GB)
#   `.` = 1 light    → SÓLO interior de la camiseta (queda enmarcado
#                       por brazos oscuros, así no parece halo)
PLAYER = {
    ('down', 0): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
...#o##oo##o#...
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
..####....####..
"""),
    ('down', 1): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
...#o##oo##o#...
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
...####..####...
"""),
    ('up', 0): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
...#oooooooo#...
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
..####....####..
"""),
    ('up', 1): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
...#oooooooo#...
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
...####..####...
"""),
    ('left', 0): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
...#o##oooooo#..
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
..####....####..
"""),
    ('left', 1): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
...#o##oooooo#..
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
...####..####...
"""),
    ('right', 0): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
..#oooooo##o#...
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
..####....####..
"""),
    ('right', 1): _sp("""
.....######.....
....########....
..############..
...##oooooo##...
..#oooooo##o#...
...#oooooooo#...
...##oooooo##...
..############..
..##........##..
..##........##..
..##........##..
..##........##..
..############..
...##......##...
...##......##...
...####..####...
"""),
}

# --- NPCs con identidad visual distinta ---
# Convención de colores compartida con PLAYER:
#   `#` = 3 darkest (contornos / ropa oscura / detalles)
#   `o` = 2 medium  (pelo, piel, cuerpo medio)
#   `.` = 1 light   (ropa clara, pelo cano, bata blanca)

# Vecino genérico · señor más ancho, sin gorra, pelo simple.
NPC_STATIC = _sp("""
xxx########xxxxx
xx##oooooo##xxxx
xx##oooooo##xxxx
xx#oo####oo#xxxx
xx#o##oo##o#xxxx
xx#oooooooo#xxxx
xx##oo##oo##xxxx
x####oooo####xxx
.##............#
.##............#
.#............#x
.#............#x
.##..........##x
xx####....####xx
xxx##......##xxx
xxx####..####xxx
""")

# Profesor ARCÓN · pelo cano (light), gafas (banda oscura),
# bata blanca cubriendo todo el torso y los brazos.
NPC_PROF = _sp("""
xxxx########xxxx
xxx##........##x
xxx##........##x
xxx##........##x
xx#............#
xx############.#
xx#............#
xx##........##.x
xx############.x
.##............#
.#..############
.#..############
.#..############
xx####....####xx
xxx##......##xxx
xxx####..####xxx
""")

# Rival · gorra al revés (visera atrás), un mechón asoma adelante.
NPC_RIVAL = _sp("""
xxxxx######xxxxx
xxxx########....
xxx############.
xxx##oooooo##xxx
xx#o##oo##o#xxxx
xx#oooooooo#xxxx
xx##oo##oo##xxxx
x####oooo####xxx
x##oo######oo##x
x#oo########oo#x
x#oo########oo#x
x##oo######oo##x
x####oooo####xxx
xxx##......##xxx
xxx##......##xxx
xx####....####xx
""")

# Líder HELIA · sombrero de paja de ala muy ancha + 2 hojas.
NPC_LEADER = _sp("""
x##xxxxxxxxxx##x
.##############x
.##############x
xxx##oooooo##xxx
xx#oo####oo#xxxx
xx#o##oo##o#xxxx
xx#oooooooo#xxxx
xx##oo##oo##xxxx
x####....####xxx
x#............#x
x#............#x
x#............#x
x#............#x
x#............#x
x##..........##x
xx####....####xx
""")

# Madre · pelo recogido en moño, vestido largo claro.
NPC_MOM = _sp("""
xxxxxxx##xxxxxxx
xxxx########xxxx
xxx##oooooo##xxx
xx##oooooooo##xx
xx#oo####oo##xxx
xx#o##oo##o##xxx
xx#oooooooo##xxx
xx##oooooo##xxxx
x####oooo####xxx
x..############x
x..############x
x...##########.x
x...##########.x
x...##########.x
xx############xx
xx####....####xx
""")

# Tendero · gorro de mercader plano, delantal claro con bolsillos.
NPC_SHOP = _sp("""
xxx############x
xx##oooooooo##xx
xxx##########xxx
xxx##oooooo##xxx
xx#o##oo##o#xxxx
xx#oooooooo#xxxx
xx##oo##oo##xxxx
x####oooo####xxx
x##............#
x#..############
x#..####ooo#####
x#..####ooo#####
x#..############
xx####....####xx
xxx##......##xxx
xxx####..####xxx
""")

# Minero MAURO · casco con linterna frontal.
NPC_MINER = _sp("""
xxxxx######xxxxx
xxxx##oooo##xxxx
xxx############x
xxx############x
xxx##oooooo##xxx
xx#oo####oo##xxx
xx#o##oo##o##xxx
xx#oooooooo##xxx
x####oooooo####x
x##oooooooooo##x
x#oo########oo#x
x##oo######oo##x
xx##oo####oo##xx
xxx####xx####xxx
xxx##oo##oo##xxx
xxx####xx####xxx
""")

# ============================================================
# 5. CRIATURAS · sprites originales 32x32
# ============================================================
# FLAMUR · salamandra ígnea. Cuerpo compacto con llama al costado.
FLAMUR_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxx##########xxxxxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxx##oo########oo##xxxxxxx
xxxxxxxx##oo##o####o##oo##xxxxxx
xxxxxxxx#oo###oo##oo###oo#xxxxxx
xxxxxxxx#oo###oo##oo###oo#xxxxxx
xxxxxxxx##oo########oo##xxxxxxxx
xxxxxxxxx##oooo####oooo##xxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxxxx############xxxxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxx##oooooooooooo##xxxxxxx
xxxxxxxx##oooooooooooooo##xxxxxx
xxxxxxx##oooo########oooo##xxxxx
xxxxxxx#oooo##oooooo##oooo#xxxxx
xxxxxxx#oooo##oooooo##oooo#xxxxx
xxxxxxx#oooo##oooooo##oooo#xxxxx
xxxxxxx##oo##oooooooo##oo##xxxxx
xxxxxxxx####oooo##oooo####xxxxxx
xxxxxxxxxx##oo##xx##oo##xxxxxxxx
xxxxxxxx##oo##xxxxxx##oo##xxxxxx
xxxxxxxx######xxxxxx######xxxxxx
xxxxxxxxxxxxxxxxxxxxxxxx##xxxxxx
xxxxxxxxxxxxxxxxxxxxxxx####xxxxx
xxxxxxxxxxxxxxxxxxxxxx##oo##xxxx
xxxxxxxxxxxxxxxxxxxxx##oooo##xxx
xxxxxxxxxxxxxxxxxxxxxx######xxxx
xxxxxxxxxxxxxxxxxxxxxxx####xxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

FLAMUR_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxx##########xxxxxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxx##oooooooooooo##xxxxxxx
xxxxxxxx##oooooooooooooo##xxxxxx
xxxxxxxx#oooooooooooooooo#xxxxxx
xxxxxxxx#oooooooooooooooo#xxxxxx
xxxxxxxx##oooooooooooooo##xxxxxx
xxxxxxxxx##oooooooooooo##xxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxxxx############xxxxxxxxx
xxxxxxxxx##oooooooooooooo##xxxxx
xxxxxxxx##oooooooooooooooo##xxxx
xxxxxxx##oooooooooooooooooo##xxx
xxxxxx##ooo############oooo##xxx
xxxxxx#oooo##oooooooo##oooo##xxx
xxxxxx#oooo##oooooooo##oooo##xxx
xxxxxx##oo########oo########oo##
xxxxxxx####oooooo##oooo######oo#
xxxxxxxxxx##oo##xx##oo##xxxxx###
xxxxxxxx##oo##xxxxxx##oo##xxxxxx
xxxxxxxx######xxxxxx######xxxxxx
xxxxxxxxxxxxxxxxxxxxxxxx##xxxxxx
xxxxxxxxxxxxxxxxxxxxxxx####xxxxx
xxxxxxxxxxxxxxxxxxxxxx##oo##xxxx
xxxxxxxxxxxxxxxxxxxxx##oooo##xxx
xxxxxxxxxxxxxxxxxxxxxx######xxxx
xxxxxxxxxxxxxxxxxxxxxxx####xxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

# ONDÍN · gota de agua con cara y aletas laterales
ONDIN_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx##xxxxxxxxxxxxxx
xxxxxxxxxxxxxxx####xxxxxxxxxxxxx
xxxxxxxxxxxxxx##oo##xxxxxxxxxxxx
xxxxxxxxxxxx##oooooo##xxxxxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxx##oooooooooooo##xxxxxxx
xxxxxxxx##oooooooooooooo##xxxxxx
xxxxxxx##oooo##oooo##oooo##xxxxx
xxxxx####oo####oo####oo####xxxxx
xxxx##oooooo##oooo##oooooo##xxxx
xxxx#ooooooooooooooooooooooo#xxx
xxxx#oooooooooooooooooooooooo#xx
xxxx#oooooo##############oooo#xx
xxxx#ooooo##oooooooooooo##ooo#xx
xxxx##oo##oooooooooooooooo##o##x
xxxxx###ooooooooooooooooooo###xx
xxxxxx#oooooooooooooooooooooo#xx
xxxxxx##oooooooooooooooooooo##xx
xxxxxxx##oooooooooooooooooo##xxx
xxxxxxxx##oooooooooooooooo##xxxx
xxxxxxxxx##oooooooooooooo##xxxxx
xxxxxxxxxx##oooooooooooo##xxxxxx
xxxxxxxxxxx############xxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

ONDIN_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxx##xxxxxxxxxxxxxx
xxxxxxxxxxxxxxx####xxxxxxxxxxxxx
xxxxxxxxxxxxxx##oo##xxxxxxxxxxxx
xxxxxxxxxxxx##oooooo##xxxxxxxxxx
xxxxxxxxxx##oooooooooo##xxxxxxxx
xxxxxxxxx##oooooooooooo##xxxxxxx
xxxxxxxx##oooooooooooooo##xxxxxx
xxxxxxx##oooooooooooooooo##xxxxx
xxxxx####oooooooooooooooo####xxx
xxxx##oooooooooooooooooooooo##xx
xxxx#oooooooooooooooooooooooo#xx
xxxx#oooooooooooooooooooooooo#xx
xxxx#oooooooooooooooooooooooo#xx
xxxx##oooooooooooooooooooooo##xx
xxxxx##oooooooooooooooooooo##xxx
xxxxxx##oooooooooooooooooo##xxxx
xxxxxxx##oooooooooooooooo##xxxxx
xxxxxxxx##oooooooooooooo##xxxxxx
xxxxxxxxx##oooooooooooo##xxxxxxx
xxxxxxxxxx############xxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

# RATÍN · roedor con orejas grandes y cola larga al costado
RATIN_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxx####xxxxxxxxxxxx####xxxxx
xxxxxx##oo##xxxxxxxxxx##oo##xxxx
xxxxxx#oooo#xxxxxxxxxx#oooo#xxxx
xxxxxx##oo##xxxxxxxxxx##oo##xxxx
xxxxxxx########xxxx########xxxxx
xxxxxx##oooooooo####oooooooo##xx
xxxxx##oooooooooooooooooooooo##x
xxxx##oo##oooooooooooooooo##oo##
xxxx#oo####oooooooooooooo####oo#
xxxx#oo####oooooooooooooo####oo#
xxxx##oo##oooo##oooo##oooo##oo##
xxxxx##ooooooo########ooooooo##x
xxxxxx##ooooooooo##ooooooooo##xx
xxxxxxx##############oooooo##xxx
xxxxxx##oooooooooooooooooooo##xx
xxxxx##oooooooooooooooooooooo##x
xxxx##oooooooooooooooooooooooo##
xxxx#oooooooooooooooooooooooooo#
xxxx#oooooooooooooooooooooooooo#
xxxx##oooooooooooooooooooooooo##
xxxxx##oooo####oooo####oooo##xxx
xxxxxx####xx####xx####xx####xxxx
xxxxxxxxxxxxxxxxxxxxxxxxxx####xx
xxxxxxxxxxxxxxxxxxxxxxxxx##xxxxx
xxxxxxxxxxxxxxxxxxxxxxx##xxxxxxx
xxxxxxxxxxxxxxxxxxxxx##xxxxxxxxx
xxxxxxxxxxxxxxxxxxx##xxxxxxxxxxx
xxxxxxxxxxxxxxxxx##xxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

RATIN_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxx####xxxxxxxxxxxx####xxxxx
xxxxxx##oo##xxxxxxxxxx##oo##xxxx
xxxxxx##oo##xxxxxxxxxx##oo##xxxx
xxxxxx##oo##xxxxxxxxxx##oo##xxxx
xxxxxxx########xxxx########xxxxx
xxxxxx##oooooooo####oooooooo##xx
xxxxx##oooooooooooooooooooooo##x
xxxx##oooooooooooooooooooooooo##
xxxx#oooooooooooooooooooooooooo#
xxxx#oooooooooooooooooooooooooo#
xxxx#oooooooooooooooooooooooooo#
xxxx##oooooooooooooooooooooooo##
xxxxx##oooooooooooooooooooooo##x
xxxx##oooooooooooooooooooooooo##
xxxx#oooooooooooooooooooooooooo#
xxxx#oooooooooooooooooooooooooo#
xxxx#oooooooooooooooooooooooooo#
xxxx##oooooooooooooooooooooooo##
xxxxx##oooooooooooooooooooooo##x
xxxxxx##oooooooooooooooooooo##xx
xxxxxxx######oooooooooo######xxx
xxxxxxxxxxxx##oooooooo##xxxxxxxx
xxxxxxxxxxxxx########xxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxx####xx
xxxxxxxxxxxxxxxxxxxxxxxxx##xxxxx
xxxxxxxxxxxxxxxxxxxxxxx##xxxxxxx
xxxxxxxxxxxxxxxxxxxxx##xxxxxxxxx
xxxxxxxxxxxxxxxxxxx##xxxxxxxxxxx
xxxxxxxxxxxxxxxxx##xxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

# FRONDÍ · brote vegetal con dos hojas arriba
FRONDI_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxx##xxxxxxxx##xxxxxxxx
xxxxxxxxxxx####xxxxxx####xxxxxxx
xxxxxxxxxx##oo##xxxx##oo##xxxxxx
xxxxxxxxx##oooo######oooo##xxxxx
xxxxxxxxxx################xxxxxx
xxxxxxxxx##oooooooooooooo##xxxxx
xxxxxxxx##oooooooooooooooo##xxxx
xxxxxxx##oooooooooooooooooo##xxx
xxxxxx##oooo############oooo##xx
xxxxxx#oooo##oooooooooo##oooo#xx
xxxxx##ooo####oooooo####ooo##xxx
xxxxx#oooo###oooooooo###oooo#xxx
xxxxx#oooo###oooooooo###oooo#xxx
xxxxx##ooo####oooooo####ooo##xxx
xxxxxx#oooo##oooooooooo##oooo#xx
xxxxxx##oooooooo####oooooooo##xx
xxxxxxx##oooooo######oooooo##xxx
xxxxxxxx##oooooooooooooooo##xxxx
xxxxxxxxx##oooooooooooooo##xxxxx
xxxxxxxxxx##oooooooooooo##xxxxxx
xxxxxxxxxxx##oooooooooo##xxxxxxx
xxxxxxxxxxxx############xxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

FRONDI_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxx##xxxxxxxx##xxxxxxxx
xxxxxxxxxxx####xxxxxx####xxxxxxx
xxxxxxxxxx##oo##xxxx##oo##xxxxxx
xxxxxxxxx##oooo######oooo##xxxxx
xxxxxxxxxx##oooooooooooooo##xxxx
xxxxxxxxx##oooooooooooooooo##xxx
xxxxxxxx##oooooooooooooooooo##xx
xxxxxxx##oooooooooooooooooooo##x
xxxxxx##oooooooooooooooooooooo##
xxxxx##ooooooooooooooooooooooo##
xxxxx#oooooooooooooooooooooooo#x
xxxxx#oooooooooooooooooooooooo#x
xxxxx#oooooooooooooooooooooooo#x
xxxxx##oooooooooooooooooooooo##x
xxxxxx##oooooooooooooooooooo##xx
xxxxxxx##oooooooooooooooooo##xxx
xxxxxxxx##oooooooooooooooo##xxxx
xxxxxxxxx##oooooooooooooo##xxxxx
xxxxxxxxxx##oooooooooooo##xxxxxx
xxxxxxxxxxx##oooooooooo##xxxxxxx
xxxxxxxxxxxx############xxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

# BRASAR · evolución de Flamur (nv16). Cuernos + cinturón oscuro + llama cola.
BRASAR_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxx###xxxxxx###xxxxxxxxxx
xxxxxxxxx##o##xxxx##o##xxxxxxxxx
xxxxxxxxx##o########o##xxxxxxxxx
xxxxxxxxx##############xxxxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxx##oo########oo##xxxxxxxxx
xxxxxxx#oo###o##o###oo#xxxxxxxxx
xxxxxxx#oo###o##o###oo#xxxxxxxxx
xxxxxxx##oo########oo##xxxxxxxxx
xxxxxxxx##oooooooooo##xxxxxxxxxx
xxxxxxxxx############xxxxxxxxxxx
xxxxxxxx##oooooooooo##xxxxxxxxxx
xxxxxxx##oooooooooooo##xxxxxxxxx
xxxxxx##oooooooooooooo##xxxxxxxx
xxxxx##ooooo########ooooo##xxxxx
xxxxx#oooo##oooooooo##oooo#xxxxx
xxxxx#oooo##oooooooo##oooo#xxxxx
xxxxx#oooo##oooooooo##oooo#xxxxx
xxxxx##ooo##oooooooo##ooo##xxxxx
xxxxxx####oooooooooooo####xxxxxx
xxxxxxxx##oo########oo##xxxxxxxx
xxxxxx##oo##xxxxxxxx##oo##xxxxxx
xxxxxx##oo##xxxxxxxx##oo##xxxxxx
xxxxxxx####xxxxxxxxxx####xxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxx##xxxxx
xxxxxxxxxxxxxxxxxxxxxxxx####xxxx
xxxxxxxxxxxxxxxxxxxxxxx##oo##xxx
xxxxxxxxxxxxxxxxxxxxxx##oooo##xx
xxxxxxxxxxxxxxxxxxxxxxx######xxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

BRASAR_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxx###xxxxxx###xxxxxxxxxx
xxxxxxxxx##o##xxxx##o##xxxxxxxxx
xxxxxxxxx##o########o##xxxxxxxxx
xxxxxxxxx##############xxxxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxx##oooooooooooooo##xxxxxxx
xxxxxxx#oooooooooooooooo#xxxxxxx
xxxxxxx#oooooooooooooooo#xxxxxxx
xxxxxxx##oooooooooooooo##xxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxx##oooooooooooooo##xxxxxxx
xxxxxx##oooooooooooooooo##xxxxxx
xxxxx##oooooooooooooooooo##xxxxx
xxxxx##oo################oo##xxx
xxxxx##oo##oooooooooo##oo##xxxxx
xxxxx##oo##oooooooooo##oo##xxxxx
xxxxx##oo################oo##xxx
xxxxxx####oooooooooooo####xxxxxx
xxxxxxxx##oo########oo##xxxxxxxx
xxxxxx##oo##xxxxxxxx##oo##xxxxxx
xxxxxx######xxxxxxxx######xxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxx##xxxxx
xxxxxxxxxxxxxxxxxxxxxxxx####xxxx
xxxxxxxxxxxxxxxxxxxxxxx##oo##xxx
xxxxxxxxxxxxxxxxxxxxxx##oooo##xx
xxxxxxxxxxxxxxxxxxxxxxx######xxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

# ROCÁN · criatura rocosa, cuerpo achaparrado con brazos pedregosos
ROCAN_FRONT = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxx##########xxxxxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxxx##oo########oo##xxxxxxxx
xxxxxxxx#oo###o##o###oo#xxxxxxxx
xxxxxxxx#oo###o##o###oo#xxxxxxxx
xxxxxxxx##oo########oo##xxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxxxxx############xxxxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxx##oooooooooooooo##xxxxxxx
xxxxxx##oooo########oooo##xxxxxx
xxxxx##oooo##oooooo##oooo##xxxxx
xxxx##oooo##oooooooo##oooo##xxxx
xxx##oooo##oooooooooo##oooo##xxx
xx##oooo##oooooooooooo##oooo##xx
xx#oooo##oooooooooooooo##oooo#xx
xx##oo##oooooooooooooooo##oo##xx
xxx####oo################oo####x
xxxxxx##oo################oo##xx
xxxxxx##oo################oo##xx
xxxxxx##oo################oo##xx
xxxxxxx##oo##############oo##xxx
xxxxxxxx########oooo########xxxx
xxxxxxxxxxx############xxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

ROCAN_BACK = _sp("""
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxx##########xxxxxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxxx#oooooooooooooo#xxxxxxxx
xxxxxxxx#oooooooooooooo#xxxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxxxxx############xxxxxxxxxx
xxxxxxxxx##oooooooooo##xxxxxxxxx
xxxxxxxx##oooooooooooo##xxxxxxxx
xxxxxxx##oooooooooooooo##xxxxxxx
xxxxxx##oooooooooooooooo##xxxxxx
xxxxx##oooooooooooooooooo##xxxxx
xxxx##oooooooooooooooooooo##xxxx
xxx##oooooooooooooooooooooo##xxx
xx##oooooooooooooooooooooooo##xx
xx#oooooooooooooooooooooooooo#xx
xx##oooooooooooooooooooooooo##xx
xxx####oo################oo####x
xxxxxx##oo################oo##xx
xxxxxx##oo################oo##xx
xxxxxx##oo################oo##xx
xxxxxxx##oo##############oo##xxx
xxxxxxxx########oooo########xxxx
xxxxxxxxxxx############xxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
""")

CREATURE_SPRITES = {
    'flamur': {'front': FLAMUR_FRONT, 'back': FLAMUR_BACK},
    'ondin':  {'front': ONDIN_FRONT,  'back': ONDIN_BACK},
    'ratin':  {'front': RATIN_FRONT,  'back': RATIN_BACK},
    'frondi': {'front': FRONDI_FRONT, 'back': FRONDI_BACK},
    'brasar': {'front': BRASAR_FRONT, 'back': BRASAR_BACK},
    'rocan':  {'front': ROCAN_FRONT,  'back': ROCAN_BACK},
}

# ============================================================
# 6. DATOS DE JUEGO · tipos, movimientos, especies
# ============================================================
TYPES = ['NORMAL', 'FUEGO', 'AGUA', 'PLANTA', 'TIERRA']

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
    'chispa':     {'name': 'CHISPA',     'type': 'FUEGO',  'power': 30, 'pp': 25, 'acc':  98},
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

    def gain_xp(self, n):
        """Devuelve (mensajes, evoluciona_a) — si la especie tiene evolución
        disponible tras el subir de nivel, devuelve la especie destino."""
        msgs = []
        self.xp += n
        msgs.append(f"GANA {n} PUNTOS DE EXPERIENCIA.")
        evolves_to = None
        while self.xp >= self.xp_for_next() and self.level < 100:
            self.xp -= self.xp_for_next()
            self.level += 1
            old_hp = self.max_hp
            self.recompute_stats()
            self.hp += (self.max_hp - old_hp)
            msgs.append(f"{self.name} SUBE AL NIVEL {self.level}!")
            for lvl, mk in SPECIES[self.species]['moveset']:
                if lvl == self.level:
                    if len(self.moves) < 4:
                        self.moves.append([mk, MOVES[mk]['pp']])
                        msgs.append(f"APRENDE {MOVES[mk]['name']}!")
                    else:
                        msgs.append(f"QUIERE APRENDER {MOVES[mk]['name']}.")
                        msgs.append("...PERO YA SABE 4.")
            # ¿cumple requisitos de evolución?
            evo = SPECIES[self.species].get('evolves_to')
            if evo and self.level >= evo[1]:
                evolves_to = evo[0]
        return msgs, evolves_to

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
########################
#______________________#
#__BB_______________O__#
#__BC__________________#
#______________________#
#__________rrrrr_______#
#__________rrrrr_______#
#__________rrrrr_______#
#______________________#
#______________________#
#______________________#
#______________________#
#______________________#
#______________________#
#__________X___________#
#______________________#
########################"""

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
T..F....PP..F..........T
T.......PP.............T
T..,,,..PP..,,,,,,.....T
T..,,,..PP..,,,,,,..F..T
T..,,,..PP..,,,,,,.....T
T.......PP.............T
T...F...PP....,,,,.....T
T.......PP....,,,,...F.T
T.......PP....,,,,.....T
T..,,,..PP.............T
T..,,,..PP.............T
T..,,,..PP....aaaaa....T
T.......PP....bbbbb....T
T....F..PP....bbcbb....T
T.......PP.............T
T..,,,,,PP,,,,,,,,,,,..T
T..,,,,,PP,,,,,,,,,,,..T
TTTTTTTTTTPPTTTTTTTTTTTT"""

MAP_ROUTE2 = """\
TTTTTTTTPPTTTTTTTTTTTTTT
T......PP..............T
T.oooo.PP..............T
T..oo..PP......oooo....T
T......PP.......oo.....T
T......PP..............T
T......PP..............T
T..,,,.PP..............T
T..,,,.PP.......F......T
T..,,,.PP..............T
T......PP..............T
T......PP....oooo......T
T......PP.....oo.......T
T......PP..............T
T......PP..........S...T
T......PP..............T
TTTTTTTTTTTTTTTTTTTTTTTT"""

MAP_GYM = """\
########################
#______________________#
#______,,,,,,,,,,______#
#______,,,,,,,,,,______#
#______________________#
#______________________#
#______________________#
#______________________#
#______________________#
#______________________#
#__________X___________#
#______________________#
########################"""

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
    'R': ('shelf',      False, None),
    'O': ('tv',         False, 'pc'),
    ' ': ('grass',      False, None),
}

class GameMap:
    def __init__(self, name, raw, warps=None, npcs=None, signs=None,
                 encounters=None, music=None):
        self.name = name
        self.grid = raw.split('\n')
        self.w = len(self.grid[0])
        self.h = len(self.grid)
        self.warps = warps or {}        # (x,y) -> ('map', tx, ty, facing)
        self.npcs = npcs or []          # list of dicts
        self.signs = signs or {}        # (x,y) -> texto
        self.encounters = encounters or []  # list of (species, lvl_lo, lvl_hi, weight)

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
    """Pinta un tile 8x8 en coords de tile."""
    if name not in T:
        return
    tile = T[name]
    px0 = tx * TS
    py0 = ty * TS
    for py in range(TS):
        row = tile[py]
        for px in range(TS):
            v = row[px]
            if transparent and v == '0':
                continue
            yy = py0 + py
            xx = px0 + px
            if 0 <= xx < SW and 0 <= yy < SH:
                buf[yy][xx] = int(v)

def put_sprite(buf, px, py, sprite, transparent_zero=True):
    """Pinta un sprite arbitrario (matriz) en coords de píxel."""
    h = len(sprite)
    if h == 0: return
    w = len(sprite[0])
    for y in range(h):
        for x in range(w):
            v = sprite[y][x]
            if transparent_zero and v == 0:
                continue
            yy = py + y
            xx = px + x
            if 0 <= xx < SW and 0 <= yy < SH:
                buf[yy][xx] = v

def put_text(buf, px, py, text, color=3):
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

def draw_box(buf, px, py, w, h, fill=0, border=3):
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

# ============================================================
# 10. FLUSH al terminal con caracteres de medio bloque
# ============================================================
def flush(buf, prev_buf=None):
    """Vuelca el buffer al terminal usando '▀' (medio bloque)."""
    out = [HOME]
    for py in range(0, SH, 2):
        cur_t = cur_b = -1
        line = []
        for px in range(SW):
            top = buf[py][px]
            bot = buf[py+1][px] if py+1 < SH else top
            if top != cur_t or bot != cur_b:
                line.append(bg(bot) + fg(top))
                cur_t, cur_b = top, bot
            line.append('▀')
        out.append(''.join(line) + RESET + '\n')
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
        self.x, self.y = 6, 8
        self.facing = 'down'
        self.team = []                        # list[Beast], máx 6
        self.box  = []                        # caja de almacenamiento (ilimitada)
        self.bag  = {'cepo': 3, 'pocion': 2, 'panacea': 1}
        self.badges = []
        self.flags = set()
        self.seen = set()                     # especies vistas en combate
        self.caught = set()                   # especies capturadas/iniciales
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
            'flags': list(self.flags),
            'seen': list(self.seen),
            'caught': list(self.caught),
            'steps': self.steps,
            'money': self.money,
        }
    def load(self, d):
        self.player_name = d['player_name']
        self.rival_name  = d['rival_name']
        self.map_id  = d['map_id']
        self.x, self.y = d['x'], d['y']
        self.facing = d['facing']
        self.team = [Beast.from_dict(b) for b in d['team']]
        self.box  = [Beast.from_dict(b) for b in d.get('box', [])]
        self.bag = d.get('bag', {})
        self.badges = d.get('badges', [])
        self.flags = set(d['flags'])
        self.seen = set(d.get('seen', []))
        self.caught = set(d.get('caught', []))
        self.steps = d['steps']
        self.money = d['money']


# ============================================================
# 13. MAPAS DEL JUEGO · instancias
# ============================================================
def build_maps():
    # === Tu casa (interior) ===
    # Puerta de salida X en (11, 14). Sale a town(4, 5) mirando abajo.
    home = GameMap('home', MAP_HOME_INTERIOR,
        warps={(11, 14): ('town', 4, 5, 'down')},
        npcs=[
            {'x': 16, 'y': 6, 'sprite': 'mom', 'facing': 'down',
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
                "TOMA, ESTE PEQUEÑIN ES TUYO.",
             ]},
        ],
        signs={(3, 2): "BITACORA: 'TODO LISTO PARA HOY.'"})

    # === Villa Brezo ===
    # Puertas: tu casa (4, 4), lab (16, 4), rival (7, 11). Salida sur (10, 18) y (11, 18).
    town = GameMap('town', MAP_TOWN,
        warps={
            (4, 4):   ('home',       11, 13, 'down'),
            (16, 4):  ('lab',        11, 13, 'down'),
            (7, 11):  ('rival_home', 11, 13, 'down'),
            (10, 18): ('route',       9, 1,  'down'),
            (11, 18): ('route',       9, 1,  'down'),
        },
        npcs=[
            {'x': 13, 'y': 7, 'sprite': 'static', 'facing': 'down',
             'name':'VECINO',
             'lines': ["BIENVENIDO A VILLA BREZO.",
                       "POR EL SENDERO DEL SUR",
                       "VERAS BICHOS EN LA HIERBA."]},
            {'x': 20, 'y': 6, 'sprite': 'shop', 'facing': 'down',
             'name':'TENDERO', 'event':'shop',
             'lines': ["¡BIENVENIDO!",
                       "TENGO LO NECESARIO",
                       "PARA TUS VIAJES."]},
        ],
        signs={})

    # === Casa del rival === Misma planta. X (11,14) sale a town(7, 12).
    rival_home = GameMap('rival_home', MAP_HOME_INTERIOR,
        warps={(11, 14): ('town', 7, 12, 'down')},
        npcs=[
            {'x': 16, 'y': 6, 'sprite': 'mom', 'facing': 'down',
             'name':'HERMANA',
             'lines': ["MI HERMANO {r} HA SALIDO",
                       "HACIA EL SENDERO. ¡QUE BRUTO!"]},
        ],
        signs={})

    # === Sendero del Musgo === Entrada N en (8/9, 0). Gimnasio en (16, 14).
    # Salida S en (10/11, 18) → Valle del Eco.
    route = GameMap('route', MAP_ROUTE,
        warps={
            (8, 0): ('town', 10, 17, 'up'),
            (9, 0): ('town', 10, 17, 'up'),
            (16, 14): ('gym', 11, 9, 'up'),
            (10, 18): ('route2', 8, 1, 'down'),
            (11, 18): ('route2', 9, 1, 'down'),
        },
        npcs=[
            {'x': 9, 'y': 8, 'sprite': 'rival', 'facing': 'down',
             'name': '{r}',  'event': 'rival_battle',
             'lines': [
                "¡{p}! TE ESTABA BUSCANDO.",
                "EL PROF. TAMBIEN ME DIO",
                "UN FAMULO. ¡COMPROBEMOS",
                "QUIEN ESCOGIO MEJOR!",
             ]},
        ],
        signs={
            (4, 1):   "SENDERO DEL MUSGO.",
            (15, 12): "GIMNASIO BREZO:",
            (15, 13): "LIDER HELIA.",
            (12, 17): "AL SUR: VALLE DEL ECO. PELIGRO.",
        },
        encounters=[
            ('ratin',  2, 4, 55),
            ('frondi', 3, 5, 30),
            ('ondin',  3, 4, 15),
        ],
    )

    # === Valle del Eco · ruta 2 con Rocán y entrenador MINERO MAURO ===
    route2 = GameMap('route2', MAP_ROUTE2,
        warps={
            (8, 0): ('route', 10, 17, 'up'),
            (9, 0): ('route', 10, 17, 'up'),
        },
        npcs=[
            {'x': 16, 'y': 8, 'sprite': 'miner', 'facing': 'down',
             'name': 'MAURO', 'event': 'miner_battle',
             'lines': [
                "¡EH, FORASTERO!",
                "ESTOS PEDRUSCOS",
                "SON MI FAMILIA.",
                "¡VEAMOS LA TUYA!",
             ]},
        ],
        signs={
            (4, 1):   "VALLE DEL ECO.",
            (19, 14): "FIN DE LA DEMO. GRACIAS POR JUGAR.",
        },
        encounters=[
            ('rocan',  4, 7, 50),
            ('frondi', 4, 6, 30),
            ('ratin',  4, 6, 20),
        ],
    )

    # === Gimnasio · líder HELIA con 2 Frondí ===
    gym = GameMap('gym', MAP_GYM,
        warps={(11, 10): ('route', 16, 15, 'down')},
        npcs=[
            {'x': 11, 'y': 5, 'sprite': 'leader', 'facing': 'down',
             'name': 'HELIA', 'event': 'gym_battle',
             'lines': [
                "SOY HELIA, LIDER DE",
                "ESTE GIMNASIO.",
                "MI JARDIN ES FEROZ.",
                "¡DEMUESTRA TU VALIA!",
             ]},
        ],
        signs={(3, 2): "GIMNASIO BREZO · TIPO PLANTA."},
    )

    return {'home': home, 'town': town, 'lab': lab,
            'rival_home': rival_home, 'route': route, 'gym': gym,
            'route2': route2}


# ============================================================
# 14. RENDER OVERWORLD
# ============================================================
def render_overworld(buf, state, gm, anim_frame):
    cx = max(0, min(state.x - VW//2, gm.w - VW))
    cy = max(0, min(state.y - VH//2, gm.h - VH))

    # Pinta cada tile (capa base = hierba/suelo, después overlay)
    for vy in range(VH):
        for vx in range(VW):
            wx, wy = cx + vx, cy + vy
            ch = gm.tile(wx, wy)
            # base: dentro de casas usar suelo, fuera usar hierba
            base = 'floor' if ch in ('_', 'r', 'B', 'C', 'X', 'R', '#') else 'grass'
            put_tile(buf, vx, vy, base)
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
                put_tile(buf, vx, vy, 'tall_grass')
            elif ch == 'F':
                put_tile(buf, vx, vy, 'flower', transparent=True)
            elif ch == 'S':
                put_tile(buf, vx, vy, 'sign', transparent=True)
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
            elif ch == 'R':
                put_tile(buf, vx, vy, 'shelf')
            elif ch == 'O':
                put_tile(buf, vx, vy, 'tv')

    # NPCs
    for n in gm.npcs:
        nvx = n['x'] - cx
        nvy = n['y'] - cy
        if -2 <= nvx < VW and -2 <= nvy < VH:
            sprite = {'static':NPC_STATIC, 'prof':NPC_PROF, 'rival':NPC_RIVAL,
                      'leader':NPC_LEADER, 'mom':NPC_MOM, 'shop':NPC_SHOP,
                      'miner':NPC_MINER}[n['sprite']]
            # sombra
            sh_y = nvy * TS + 12
            for sx in range(nvx * TS + 4, nvx * TS + 12):
                if 0 <= sx < SW and 0 <= sh_y < SH:
                    v = buf[sh_y][sx]
                    if v < 2:
                        buf[sh_y][sx] = 2
            put_sprite(buf, nvx*TS, nvy*TS - 4, sprite)

    # Jugador · sombra sutil bajo los pies + sprite
    pvx = state.x - cx
    pvy = state.y - cy
    shadow_y = pvy * TS + 12
    for sx in range(pvx * TS + 4, pvx * TS + 12):
        if 0 <= sx < SW and 0 <= shadow_y < SH:
            v = buf[shadow_y][sx]
            if v < 2:
                buf[shadow_y][sx] = 2
    psprite = PLAYER[(state.facing, anim_frame % 2)]
    put_sprite(buf, pvx*TS, pvy*TS - 4, psprite)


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
                # 4 inversiones de paleta rápidas (18 Hz)
                elapsed = time.time() - self.start
                if int(elapsed * 18) % 2 == 0:
                    for y in range(SH):
                        row = buf[y]
                        for x in range(SW):
                            row[x] = 3 - row[x]
            elif p < 0.82:
                # wipe en caja: 4 bandas negras crecen desde los bordes
                q = (p - 0.38) / 0.44
                bx = int(SW // 2 * q)
                by = int(SH // 2 * q)
                for y in range(by):
                    row = buf[y]
                    for x in range(SW):
                        row[x] = 3
                for y in range(SH - by, SH):
                    row = buf[y]
                    for x in range(SW):
                        row[x] = 3
                for y in range(by, SH - by):
                    row = buf[y]
                    for x in range(bx):
                        row[x] = 3
                    for x in range(SW - bx, SW):
                        row[x] = 3
            else:
                # Hold en negro
                for y in range(SH):
                    row = buf[y]
                    for x in range(SW):
                        row[x] = 3
        elif self.kind == 'fade_out':
            threshold = int(p * 16)
            for y in range(SH):
                row = buf[y]
                for x in range(SW):
                    if self._BAYER[y & 3][x & 3] < threshold:
                        row[x] = 3
        elif self.kind == 'fade_in':
            threshold = int((1.0 - p) * 16)
            for y in range(SH):
                row = buf[y]
                for x in range(SW):
                    if self._BAYER[y & 3][x & 3] < threshold:
                        row[x] = 3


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
        sx, sy = (SW - 32) // 2, (SH - 40) // 2
        if p < 0.12:
            put_sprite(buf, sx, sy, CREATURE_SPRITES[self.old_species]['front'])
            msg = "¿EVOLUCIONANDO?"
        elif p < 0.88:
            # Flicker de silueta cada vez más rápido
            freq = 3 + (p - 0.12) * 18
            phase = int(t * freq) % 2
            sp_key = self.old_species if phase == 0 else self.new_species
            sp = CREATURE_SPRITES[sp_key]['front']
            color = 3 if phase == 0 else 2
            self._silhouette(buf, sx, sy, sp, color)
            msg = "..."
        else:
            put_sprite(buf, sx, sy, CREATURE_SPRITES[self.new_species]['front'])
            msg = f"¡{SPECIES[self.new_species]['name']}!"
        tw = text_width(msg)
        put_text(buf, (SW - tw) // 2, SH - 16, msg)
        if 0.12 < p < 0.88:
            put_text(buf, SW - 42, 4, 'B:CANCEL')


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

    def render(self, buf):
        # caja fondo blanco (paleta 0) con borde oscuro
        bx, by, bw, bh = 4, SH - 36, SW - 8, 32
        draw_box(buf, bx, by, bw, bh, fill=0, border=3)
        # 2 líneas visibles a la vez
        line_a = self.lines[self.idx] if self.idx < len(self.lines) else ''
        line_b = self.lines[self.idx + 1] if self.idx + 1 < len(self.lines) else ''
        shown_a = line_a[:self.char] if self.char <= len(line_a) else line_a
        shown_b = ''
        if self.char > len(line_a):
            shown_b = line_b[:self.char - len(line_a) - 1]
        put_text(buf, bx + 6, by + 6, shown_a, color=3)
        put_text(buf, bx + 6, by + 16, shown_b, color=3)
        # ▼ parpadeante cuando línea(s) reveladas
        full_a_done = self.char >= len(line_a)
        full_b_done = self.char >= len(line_a) + 1 + len(line_b)
        ready = (self.idx + 1 >= len(self.lines) and full_a_done) or full_b_done
        if ready:
            if time.time() - self.blink_t > 0.4:
                self.blink ^= 1
                self.blink_t = time.time()
            if self.blink:
                put_text(buf, bx + bw - 12, by + bh - 10, '▼', color=3)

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
    OPTS = ['EQUIPO', 'MOCHILA', 'BESTIARIO', 'GUARDAR', 'SALIR']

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
                self.sub = TeamMenu(self.state)
            elif self.idx == 1:
                self.sub = BagMenu(self.state, in_battle=False)
            elif self.idx == 2:
                self.sub = BestiaryMenu(self.state)
            elif self.idx == 3:
                save_game(self.state)
                self.toast = Dialog(['¡PARTIDA GUARDADA!'])
            elif self.idx == 4:
                return True
        elif key == 'B':
            play_sfx('cancel')
            return True
        return False

    def render(self, buf):
        if self.sub:
            self.sub.render(buf)
            return
        bx, by, bw, bh = SW - 60, 4, 56, 70
        draw_box(buf, bx, by, bw, bh, fill=0, border=3)
        put_text(buf, bx + 16, by + 4, 'MENU', color=3)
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
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=3)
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
            buf[y][SW // 2] = 3
        if sp in self.state.seen or sp in self.state.caught:
            sprite = CREATURE_SPRITES[sp]['front']
            if sp in self.state.caught:
                put_sprite(buf, dx, 18, sprite)
            else:
                self._silhouette(buf, dx, 18, sprite, 3)
            d = SPECIES[sp]
            if sp in self.state.caught:
                put_text(buf, dx, 54, d['name'])
                put_text(buf, dx, 62, f"TIPO {'/'.join(d['types'])}")
                put_text(buf, dx, 70, f"HP {d['base_hp']:>3}")
                put_text(buf, dx, 78, f"ATK {d['base_atk']:>2}")
            else:
                put_text(buf, dx, 54, '???')
                put_text(buf, dx, 62, 'DATOS INCOMPLETOS')
        else:
            put_text(buf, dx, 40, 'DESCONOCIDO')
        put_text(buf, 8, SH - 10, 'B: VOLVER')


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
        if key == 'UP':
            self.idx = (self.idx - 1) % n; play_sfx('cursor')
        elif key == 'DOWN':
            self.idx = (self.idx + 1) % n; play_sfx('cursor')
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
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=3)
        title = 'CAMBIAR FAMULO' if self.in_battle else 'EQUIPO'
        put_text(buf, 8, 6, title)
        if not self.state.team:
            put_text(buf, 8, 22, 'NO TIENES FAMULOS.')
            if not self.forced:
                put_text(buf, 8, SH - 12, 'B: VOLVER')
            return
        active = (self.battle.player_beast if self.in_battle and self.battle
                  else None)
        for i, b in enumerate(self.state.team):
            y = 18 + i * 11
            if i == self.idx:
                put_text(buf, 5, y, '►')
            marker = '*' if b is active else ' '
            put_text(buf, 12, y, f'{marker}{b.name:<6}')
            put_text(buf, 58, y, f'NV{b.level:>2}')
            bx = 80; by = y + 2; bw = 30; bh = 3
            for x in range(bx - 1, bx + bw + 1):
                buf[by - 1][x] = 3; buf[by + bh][x] = 3
            for yy in range(by, by + bh):
                buf[yy][bx - 1] = 3; buf[yy][bx + bw] = 3
            fill_rect(buf, bx, by, bw, bh, 0)
            pct = b.hp / b.max_hp if b.max_hp else 0
            fill_rect(buf, bx, by, int(bw * pct), bh, 3)
        if self.in_battle:
            hint = 'A:CAMBIAR' if not self.forced else 'ELIGE UNO'
        else:
            hint = 'A:VER  B:VOLVER'
        put_text(buf, 8, SH - 12, hint)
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
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=3)
        b = self.b
        put_text(buf, 6, 6, b.name)
        put_text(buf, 74, 6, f'NV {b.level}')
        put_text(buf, 6, 14, f"TIPO:{'/'.join(b.types)}")
        # Sprite a la izquierda
        front = CREATURE_SPRITES[b.species]['front']
        put_sprite(buf, 4, 22, front)
        # Stats a la derecha
        x = 46
        put_text(buf, x, 24, f'PV {b.hp}/{b.max_hp}')
        put_text(buf, x, 32, f'ATK {b.atk}')
        put_text(buf, x, 40, f'DEF {b.def_}')
        put_text(buf, x, 48, f'VEL {b.spe}')
        # Movimientos en cuadrícula 2x2 abajo
        put_text(buf, 6, 60, 'MOVIMIENTOS:')
        for i, (mk, pp) in enumerate(b.moves):
            col = i % 2
            row = i // 2
            xm = 6 + col * 62
            ym = 68 + row * 10
            m = MOVES[mk]
            put_text(buf, xm, ym, m['name'][:9])
            put_text(buf, xm, ym + 4, f"PP{pp:>2}/{m['pp']:<2}")
        put_text(buf, 6, SH - 10, 'B: VOLVER')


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
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=3)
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
        self.scroll = 0       # scroll de la caja si crece

    def _lists(self):
        return (self.state.team, self.state.box)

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
                play_sfx('cursor')
        elif key == 'DOWN':
            if cur_list:
                self.idx[self.side] = (self.idx[self.side] + 1) % len(cur_list)
                play_sfx('cursor')
        elif key in ('LEFT', 'RIGHT'):
            self.side = 1 - self.side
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
        # volver al panel del destino para fluidez
        self.side = 1 - src_side

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=3)
        put_text(buf, 8, 4, 'PC · ALMACEN')
        panels = [('EQUIPO', self.state.team), ('CAJA', self.state.box)]
        col_w = (SW - 8) // 2
        for pi, (title, lst) in enumerate(panels):
            px = 4 + pi * col_w
            py = 14
            put_text(buf, px + 4, py, title)
            # separador vertical si panel derecho
            if pi == 1:
                for y in range(py, SH - 14):
                    buf[y][px] = 3
            for i, b in enumerate(lst[:7]):
                y = py + 10 + i * 8
                is_cursor = (self.side == pi and self.idx[pi] == i)
                is_sel = self.selected == (pi, i)
                prefix = '►' if is_cursor else (' ')
                tag = '#' if is_sel else ' '
                put_text(buf, px + 2, y, prefix)
                put_text(buf, px + 8, y, f'{tag}{b.name:<6}NV{b.level:>2}')
        # pie con ayuda
        hint = '<>PANEL A:SELEC B:SALIR' if self.selected is None else \
               'A:MOVER AQUI  B:CANCEL'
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
        return False

    def render(self, buf):
        draw_box(buf, 2, 2, SW - 4, SH - 4, fill=0, border=3)
        put_text(buf, 8, 6, 'MOCHILA')
        if not self.items:
            put_text(buf, 8, 22, 'ESTA VACIA.')
            put_text(buf, 8, SH - 12, 'B: VOLVER')
            if self.msg: self.msg.render(buf)
            return
        for i, k in enumerate(self.items):
            y = 18 + i * 10
            if i == self.idx:
                put_text(buf, 5, y, '►')
            put_text(buf, 12, y, f'{ITEMS[k]["name"]:<13}x{self.state.bag[k]}')
        # descripción del seleccionado
        if 0 <= self.idx < len(self.items):
            desc = ITEMS[self.items[self.idx]]['desc']
            wrapped = wrap_text(desc, 20)
            for i, line in enumerate(wrapped[:2]):
                put_text(buf, 8, SH - 28 + i * 8, line)
        put_text(buf, 8, SH - 10, 'A:USAR  B:VOLVER')
        if self.msg:
            self.msg.render(buf)


# ============================================================
# 16. BATTLE · sistema completo de combate por turnos
# ============================================================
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
                 foe_team=None, is_trainer=False, trainer_name=None, after=None):
        self.state = state
        self.is_trainer = is_trainer
        self.trainer_name = trainer_name or state.rival_name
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
        self.bag_menu = None
        self.team_menu = None
        self.evolve_scene = None
        # Animaciones cortas
        self.attack_anim_t = 0       # timestamp del jab
        self.attack_anim_player = True  # quién lanza el jab
        self.throw_anim_t = 0        # animación de cepo lanzado
        self.throw_anim_caught = False  # éxito de captura (parpadeo dentro)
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
    def queue_attack(self, attacker, target, move_key, target_is_player):
        m = MOVES[move_key]
        self.queued.append(('msg', f"{attacker.name} USA {m['name']}!"))
        # Tras el mensaje, animar el "jab" del atacante
        self.queued.append(('attack_anim', not target_is_player))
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
        # Animación pura (sin texto durante 1.4s) + después los mensajes
        self.queued.append(('throw_anim', None))
        if ok:
            self.queued.append(('msg', f"¡ATRAPASTE A {self.foe.name}!"))
            self.queued.append(('catch_success', None))
        else:
            self.queued.append(('msg', "¡SE ESCAPO!"))
            self.queued.append(('foe_turn_after_item', None))

    def switch_to(self, idx, forced=False):
        """Cambia el fámulo activo al team[idx]. Si `forced`, no consume turno
        (es obligatorio tras KO). En caso normal, el enemigo ataca."""
        old = self.player_beast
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
                self.dialog = Dialog([f"¡ADELANTE, {self.player_beast.name}!"])
                self.mode = 'INTRO2'
            return
        if self.mode == 'INTRO2':
            self.dialog.tick(key)
            if self.dialog.done:
                self.mode = 'MENU'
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
        if self.mode == 'THROW_ANIM':
            elapsed = time.time() - self.throw_anim_t
            # Disparos de SFX en momentos clave
            if not getattr(self, '_throw_clicked', False) and elapsed > 0.45:
                play_sfx('click')
                self._throw_clicked = True
            if elapsed >= 1.4:
                self._throw_clicked = False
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
                    self.move_idx = 0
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
            if key in ('UP','DOWN'):
                if len(self.player_beast.moves) > 2:
                    self.move_idx ^= 2
                    play_sfx('cursor')
            elif key in ('LEFT','RIGHT'):
                if len(self.player_beast.moves) > 1:
                    self.move_idx = (self.move_idx ^ 1) % len(self.player_beast.moves)
                    play_sfx('cursor')
            elif key == 'B':
                play_sfx('cancel')
                self.mode = 'MENU'
            elif key == 'A':
                if self.move_idx < len(self.player_beast.moves):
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
                    # XP por cada KO (para combates multi-fámulo)
                    xp = (SPECIES[self.foe.species]['xp_yield'] * self.foe.level) // 7
                    old_lvl = self.player_beast.level
                    xp_msgs, evolves_to = self.player_beast.gain_xp(xp)
                    if self.player_beast.level > old_lvl:
                        play_sfx('levelup')
                    has_next = (self.is_trainer and
                                self.foe_idx + 1 < len(self.foe_team))
                    events = [('msg', f"¡{self.foe.name} SE HA DEBILITADO!")]
                    events += [('msg', m) for m in xp_msgs]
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
                self.queued.insert(0, ('msg', f"¡{self.trainer_name} SACA A {self.foe.name}!"))
            elif kind == 'catch_success':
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
                if self.foe.hp > 0:
                    self.foe_turn()
            elif kind == 'check_then_player':
                if self.player_beast.hp > 0:
                    mk = ev[1]
                    self.queue_attack(self.player_beast, self.foe, mk, target_is_player=False)
            elif kind == 'win':
                play_music('victory', loop=False)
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
                self.result = 'run'
                return
        # cola vacía: si nadie KO, vuelve a menú
        if self.player_beast.hp > 0 and self.foe.hp > 0:
            self.mode = 'MENU'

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
        # fondo: dos plataformas
        fill_rect(buf, 0, 0, SW, SH, 0)
        # plataforma enemigo (arriba-izquierda… espera, GB lo pone arriba-derecha)
        # Hacemos: enemigo arriba-derecha, jugador abajo-izquierda
        # Plataforma enemigo
        for i in range(20):
            for j in range(2):
                x = SW - 50 + i + j
                y = 36 - j
                if 0 <= x < SW and 0 <= y < SH:
                    buf[y][x] = 2
        for i in range(36):
            x = SW - 60 + i
            buf[37][x] = 3
            buf[38][x] = 2
        # Plataforma jugador
        for i in range(36):
            x = 4 + i
            buf[78][x] = 3
            buf[79][x] = 2

        # Sprites + animación de jab
        foe_sprite = CREATURE_SPRITES[self.foe.species]['front']
        my_sprite  = CREATURE_SPRITES[self.player_beast.species]['back']
        flash_now = (self.flash > 0 and (self.flash // 2) % 2 == 0)
        # Animación de cepo: durante throw_anim el rival parpadea
        in_throw = self.mode == 'THROW_ANIM'
        throw_t = (time.time() - self.throw_anim_t) if in_throw else 999
        if in_throw:
            # Fase 1 (0-0.45s): el cepo vuela en arco hacia el enemigo
            # Fase 2 (0.45-1.1s): rival parpadea dentro
            # Fase 3 (1.1-1.4s): éxito → desaparece, fallo → reaparece
            if throw_t > 0.45:
                # Parpadeo: alternar visible/invisible cada 0.12s
                blink_phase = int((throw_t - 0.45) / 0.12) % 2
                if throw_t > 1.1 and self.throw_anim_caught:
                    flash_now = True   # ocultar definitivamente
                elif blink_phase == 1:
                    flash_now = True
        # Calcula offset si hay jab activo
        jab_dx, jab_dy = 0, 0
        ja_t = time.time() - self.attack_anim_t if self.attack_anim_t else 999
        if 0 <= ja_t < 0.28:
            # 0..0.14: avanza en diagonal hacia el rival; 0.14..0.28: vuelve
            phase = ja_t / 0.14 if ja_t < 0.14 else (0.28 - ja_t) / 0.14
            mag = int(phase * 8)  # max 8 px
            if self.attack_anim_player:
                jab_dx, jab_dy = mag, -mag    # jugador embiste arriba-derecha
            else:
                jab_dx, jab_dy = -mag, mag    # enemigo embiste abajo-izquierda
        # Foe (top-right)
        foe_off_x = jab_dx if not self.attack_anim_player else 0
        foe_off_y = jab_dy if not self.attack_anim_player else 0
        if not flash_now:
            put_sprite(buf, SW - 50 + foe_off_x, 4 + foe_off_y, foe_sprite)
        # Player back (bottom-left)
        sx = 6 + (random.randint(-1, 1) if self.shake > 0 else 0)
        my_off_x = jab_dx if self.attack_anim_player else 0
        my_off_y = jab_dy if self.attack_anim_player else 0
        put_sprite(buf, sx + my_off_x, 44 + my_off_y, my_sprite)
        if self.shake > 0: self.shake -= 1
        if self.flash > 0: self.flash -= 1

        # Cepo en vuelo (sólo durante fase 1 de throw_anim)
        if in_throw and throw_t < 0.45:
            t = throw_t / 0.45  # 0..1
            # Origen: pies del jugador. Destino: centro del rival.
            sx0, sy0 = 22, 70
            sx1, sy1 = SW - 32, 18
            cx = int(sx0 + (sx1 - sx0) * t)
            cy = int(sy0 + (sy1 - sy0) * t - 24 * (1 - (2*t - 1)**2))
            # Sprite cepo 6x6
            cepo = [
                [0,3,3,3,3,0],
                [3,2,2,2,2,3],
                [3,2,3,3,2,3],
                [3,2,3,3,2,3],
                [3,2,2,2,2,3],
                [0,3,3,3,3,0],
            ]
            for dy, row in enumerate(cepo):
                for dx, v in enumerate(row):
                    if v == 0: continue
                    yy = cy + dy; xx = cx + dx
                    if 0 <= xx < SW and 0 <= yy < SH:
                        buf[yy][xx] = v
        elif in_throw and throw_t < 1.4:
            # Cepo en el suelo bajo el rival
            cx, cy = SW - 35, 32
            cepo = [
                [0,3,3,3,3,0],
                [3,2,2,2,2,3],
                [0,3,3,3,3,0],
            ]
            for dy, row in enumerate(cepo):
                for dx, v in enumerate(row):
                    if v == 0: continue
                    yy = cy + dy; xx = cx + dx
                    if 0 <= xx < SW and 0 <= yy < SH:
                        buf[yy][xx] = v

        # Cuadros de info
        # Enemigo: arriba-izquierda
        draw_box(buf, 2, 2, 70, 20, fill=0, border=3)
        put_text(buf, 6, 6, self.foe.name, color=3)
        put_text(buf, 50, 6, f"NV{self.foe.level}", color=3)
        if self.foe.status:
            put_text(buf, 6, 14, self.foe.status, color=3)
        # barra HP enemigo
        put_text(buf, 6, 14, "PV:", color=3)
        bx = 22; by = 15; bw = 44; bh = 4
        fill_rect(buf, bx, by, bw, bh, 0)
        # marco
        for x in range(bx-1, bx+bw+1):
            buf[by-1][x] = 3; buf[by+bh][x] = 3
        for y in range(by, by+bh):
            buf[y][bx-1] = 3; buf[y][bx+bw] = 3
        # animar barra
        target_pct = self.foe.hp / self.foe.max_hp
        cur_pct = self.foe_hp_anim / self.foe.max_hp
        if cur_pct > target_pct:
            cur_pct = max(target_pct, cur_pct - 0.04)
            self.foe_hp_anim = cur_pct * self.foe.max_hp
        elif cur_pct < target_pct:
            self.foe_hp_anim = self.foe.hp
            cur_pct = target_pct
        bar_color = 2 if cur_pct > 0.5 else (3 if cur_pct > 0.2 else 3)
        fill_rect(buf, bx, by, int(bw * cur_pct), bh, bar_color)

        # Jugador: abajo-derecha (caja más alta para que quepa el HP numérico)
        draw_box(buf, SW - 72, SH - 60, 70, 36, fill=0, border=3)
        put_text(buf, SW - 68, SH - 56, self.player_beast.name, color=3)
        put_text(buf, SW - 22, SH - 56, f"NV{self.player_beast.level}", color=3)
        if self.player_beast.status:
            put_text(buf, SW - 16, SH - 48, self.player_beast.status, color=3)
        put_text(buf, SW - 68, SH - 48, "PV:", color=3)
        bx = SW - 50; by = SH - 47; bw = 44; bh = 4
        fill_rect(buf, bx, by, bw, bh, 0)
        for x in range(bx-1, bx+bw+1):
            buf[by-1][x] = 3; buf[by+bh][x] = 3
        for y in range(by, by+bh):
            buf[y][bx-1] = 3; buf[y][bx+bw] = 3
        target_pct = self.player_beast.hp / self.player_beast.max_hp
        cur_pct = self.player_hp_anim / self.player_beast.max_hp
        if cur_pct > target_pct:
            cur_pct = max(target_pct, cur_pct - 0.03)
            self.player_hp_anim = cur_pct * self.player_beast.max_hp
        elif cur_pct < target_pct:
            self.player_hp_anim = self.player_beast.hp
            cur_pct = target_pct
        fill_rect(buf, bx, by, int(bw * cur_pct), bh, 3)
        put_text(buf, SW - 50, SH - 38, f"{self.player_beast.hp:>3}/{self.player_beast.max_hp:<3}", color=3)

        # Cuadro inferior según modo
        if self.mode == 'MENU':
            draw_box(buf, 0, SH - 32, SW, 32, fill=0, border=3)
            opts = [('LUCHA',6,SH-26),('OBJETO',60,SH-26),('EQUIPO',6,SH-14),('HUIR',60,SH-14)]
            for i, (txt, x, y) in enumerate(opts):
                if i == self.menu_idx:
                    put_text(buf, x - 6, y, '►', color=3)
                put_text(buf, x, y, txt, color=3)
        elif self.mode == 'MOVE':
            draw_box(buf, 0, SH - 32, SW, 32, fill=0, border=3)
            for i, (mk, pp) in enumerate(self.player_beast.moves):
                col = i % 2; row = i // 2
                x = 8 + col * 60
                y = SH - 26 + row * 12
                if i == self.move_idx:
                    put_text(buf, x - 6, y, '►', color=3)
                put_text(buf, x, y, MOVES[mk]['name'][:9], color=3)
            if self.move_idx < len(self.player_beast.moves):
                mk = self.player_beast.moves[self.move_idx][0]
                pp = self.player_beast.moves[self.move_idx][1]
                put_text(buf, SW - 60, SH - 12, f"PP {pp:>2}/{MOVES[mk]['pp']:<2}", color=3)
                put_text(buf, SW - 60, SH - 4, f"TIPO {MOVES[mk]['type']}", color=3)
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
        self.pending_battle_tag = None  # 'rival' / 'gym' / None — para recompensas al ganar
        self._last_music_map = None # detecta cambios de música por zona

    @property
    def gm(self): return self.maps[self.state.map_id]

    # Música por área (qué pista corresponde a cada mapa)
    MAP_MUSIC = {
        'home':       'interior',
        'rival_home': 'interior',
        'lab':        'interior',
        'town':       'town',
        'route':      'route',
        'route2':     'route',
        'gym':        'gym',
    }

    def update_music_for_map(self):
        """Cambia la música si el mapa actual lo requiere y no estamos
        en combate o transición."""
        if self.battle or self.transition:
            return
        track = self.MAP_MUSIC.get(self.state.map_id, 'overworld')
        if track != self._last_music_map:
            self._last_music_map = track
            play_music(track)

    # --- animación de pasos -------------------------------------
    def try_move(self, dx, dy):
        # giro instantáneo si miras a otro lado
        new_face = {(0,-1):'up',(0,1):'down',(-1,0):'left',(1,0):'right'}[(dx,dy)]
        if self.state.facing != new_face:
            self.state.facing = new_face
        nx, ny = self.state.x + dx, self.state.y + dy
        if not self.gm.walkable(nx, ny, self.gm.npcs):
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
        # encuentro?
        if self.gm.special(nx, ny) == 'tall_grass' and self.gm.encounters:
            if random.randint(1, 100) <= 12:
                self.start_wild_encounter()

    def trigger_encounter(self, species, lvl, is_trainer=False,
                          foe_team=None, trainer_name=None):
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
            )
            play_music('battle')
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
        for n in self.gm.npcs:
            if n['x'] == tx and n['y'] == ty:
                self._talk_to(n)
                return
        # cartel?
        if (tx, ty) in self.gm.signs:
            self.dialog = Dialog(self._fmt(self.gm.signs[(tx, ty)]).split('\n'))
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

    def _talk_to(self, npc):
        lines = [self._fmt(L) for L in npc.get('lines', [])]
        ev = npc.get('event')

        def after():
            if ev == 'gift_starter' and 'has_starter' not in self.state.flags:
                self.state.team.append(Beast('flamur', 5))
                self.state.flags.add('has_starter')
                self.state.caught.add('flamur')
                self.state.seen.add('flamur')
                self.dialog = Dialog([
                    "¡HAS RECIBIDO A FLAMUR!",
                    "AHORA SAL Y CONOCE EL VALLE.",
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
                self.trigger_encounter('ondin', 6, is_trainer=True)
            elif ev == 'rival_battle' and 'rival_battled' in self.state.flags:
                self.dialog = Dialog([
                    "¡BUEN COMBATE, {p}!".replace('{p}', self.state.player_name),
                    "ME VOY AL SIGUIENTE PUEBLO.",
                ])
            elif ev == 'gym_battle' and 'gym_brezo' not in self.state.badges:
                self.pending_battle_tag = 'gym'
                self.trigger_encounter(
                    None, None,
                    foe_team=[('frondi', 8), ('frondi', 10)],
                    is_trainer=True,
                    trainer_name='HELIA',
                )
            elif ev == 'gym_battle' and 'gym_brezo' in self.state.badges:
                self.dialog = Dialog([
                    "YA TIENES LA INSIGNIA HOJA.",
                    "¡VE AL VALLE DEL ECO!",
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
                )
            elif ev == 'miner_battle' and 'miner_mauro' in self.state.flags:
                self.dialog = Dialog([
                    "¡VUELVE CUANDO HAYAS",
                    "ESCUCHADO EL VALLE!",
                ])
        self.dialog = Dialog(lines, after=after)

    # --- main step ----------------------------------------------
    def step(self, key):
        # batalla
        if self.battle:
            self.battle.tick(key)
            if self.battle.mode == 'DONE':
                won = self.battle.result == 'win'
                tag = getattr(self, 'pending_battle_tag', None)
                # regenerar parcialmente si pierdes
                if self.battle.result == 'lose':
                    for b in self.state.team:
                        b.hp = b.max_hp
                        b.status = None  # el descanso también cura estados
                    play_sfx('heal')
                    self.state.map_id = 'home'
                    self.state.x, self.state.y = 11, 8
                    self.state.facing = 'down'
                # Recompensas según el tag del combate, sólo si hay victoria
                if won and tag == 'rival':
                    self.state.flags.add('rival_battled')
                    self.state.money += 80
                    self.dialog = Dialog([
                        f"¡GANAS 80$ DEL RIVAL!",
                    ])
                elif won and tag == 'gym' and 'gym_brezo' not in self.state.badges:
                    self.state.badges.append('gym_brezo')
                    self.state.money += 250
                    self.dialog = Dialog([
                        "¡HAS DERROTADO A HELIA!",
                        "GANAS LA INSIGNIA HOJA.",
                        "Y 250$ DE RECOMPENSA.",
                    ])
                elif won and tag == 'miner':
                    self.state.flags.add('miner_mauro')
                    self.state.money += 150
                    self.dialog = Dialog([
                        "¡MAURO QUEDA IMPRESIONADO!",
                        "¡GANAS 150$!",
                    ])
                # limpiar tag al acabar (gane o pierda)
                self.pending_battle_tag = None
                self.battle = None
                # Vuelve a la música del mapa actual
                self._last_music_map = None
                self.update_music_for_map()
            return
        # transición visual (pre-combate, fades)
        if self.transition:
            self.transition.tick()
            if self.transition.done:
                self.transition = None
            return
        # menú principal (START)
        if getattr(self, 'main_menu', None):
            if self.main_menu.tick(key):
                self.main_menu = None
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
            return
        # input overworld
        if key == 'UP':    self.try_move(0, -1)
        elif key == 'DOWN':self.try_move(0, 1)
        elif key == 'LEFT':self.try_move(-1, 0)
        elif key == 'RIGHT':self.try_move(1, 0)
        elif key == 'A':   self.interact()
        elif key == 'START':
            play_sfx('menu')
            self.main_menu = MainMenu(self.state)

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
        render_overworld(buf, self.state, self.gm, self.water_anim)
        if self.dialog:
            self.dialog.render(buf)
        if getattr(self, 'main_menu', None):
            self.main_menu.render(buf)
        # overlay de transición al final (pre-combate, fades)
        if self.transition:
            self.transition.apply(buf)
        # mini HUD: nombre del mapa arriba a la derecha si no hay diálogo
        if not self.dialog:
            label = {'home':'TU CASA', 'town':'VILLA BREZO',
                     'lab':'LABORATORIO', 'rival_home':f"CASA {self.state.rival_name}",
                     'route':'SENDERO MUSGO', 'gym':'GIMNASIO BREZO'}.get(self.state.map_id, '')
            if label:
                w = text_width(label) + 6
                draw_box(buf, SW - w - 2, 2, w, 12, fill=0, border=3)
                put_text(buf, SW - w + 1, 5, label, color=3)


# ============================================================
# 18. SAVE / LOAD
# ============================================================
def save_game(state):
    try:
        with open(SAVE_PATH, 'w') as f:
            json.dump(state.to_dict(), f)
    except Exception:
        pass

def load_game():
    if not os.path.exists(SAVE_PATH):
        return None
    try:
        with open(SAVE_PATH) as f:
            d = json.load(f)
        s = State()
        s.load(d)
        return s
    except Exception:
        return None

# ============================================================
# 19. TITLE SCREEN
# ============================================================
def draw_title(buf, blink, has_save):
    fill_rect(buf, 0, 0, SW, SH, 1)
    # marco decorado
    for x in range(SW):
        buf[0][x] = 3; buf[SH-1][x] = 3
    for y in range(SH):
        buf[y][0] = 3; buf[y][SW-1] = 3
    # TITULO en grande (5x7 escalado x2)
    title = "BESTIARIO"
    sub   = "DEL VALLE BREZO"
    # escalar manualmente
    def big_text(text, px, py, scale=2, color=3):
        cx = px
        for ch in text.upper():
            g = FONT.get(ch) or FONT.get(' ')
            for gy, row in enumerate(g):
                for gx, b in enumerate(row):
                    if b == '1':
                        for sy in range(scale):
                            for sx in range(scale):
                                xx = cx + gx*scale + sx
                                yy = py + gy*scale + sy
                                if 0 <= xx < SW and 0 <= yy < SH:
                                    buf[yy][xx] = color
            cx += (5+1)*scale
    bw = len(title) * 12
    big_text(title, (SW - bw) // 2, 14, scale=2, color=3)
    sw = len(sub) * 6
    put_text(buf, (SW - sw) // 2, 38, sub, color=3)

    # Sprite decorativo: Flamur en el centro
    put_sprite(buf, (SW - 32) // 2, 50, FLAMUR_FRONT)
    # Opciones
    opts = ["NUEVO JUEGO"]
    if has_save: opts.insert(0, "CONTINUAR")
    y0 = SH - 24
    for i, o in enumerate(opts):
        ww = text_width(o)
        put_text(buf, (SW - ww) // 2, y0 + i * 9, o, color=3)
    # cursor
    if blink:
        put_text(buf, (SW - text_width(opts[0])) // 2 - 8, y0, '►', color=3)


def title_screen(inp):
    saved = load_game()
    has_save = saved is not None
    sel = 0
    options = (['CONTINUAR', 'NUEVO JUEGO'] if has_save else ['NUEVO JUEGO'])
    blink = 1
    blink_t = time.time()
    last = None
    play_music('title')
    while True:
        buf = new_buffer()
        draw_title(buf, blink, has_save)
        y0 = SH - 24
        ww = text_width(options[sel])
        put_text(buf, (SW - ww) // 2 - 8, y0 + sel * 9, '►', color=3)
        flush(buf, last)
        last = buf
        if time.time() - blink_t > 0.4:
            blink ^= 1; blink_t = time.time()
        k = inp.poll(0.05)
        if k == 'UP' and len(options) > 1:
            sel = (sel - 1) % len(options); play_sfx('cursor')
        elif k == 'DOWN' and len(options) > 1:
            sel = (sel + 1) % len(options); play_sfx('cursor')
        elif k == 'A':
            play_sfx('confirm')
            if options[sel] == 'CONTINUAR':
                return saved
            else:
                return State()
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
    sys.stdout.write(HIDE + CLEAR)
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
        while True:
            k = inp.poll(0.04)
            if k == 'QUIT':
                break
            game.step(k)
            buf = new_buffer()
            game.render(buf)
            flush(buf, last_buf)
            last_buf = buf
    finally:
        stop_music()
        sys.stdout.write(SHOW + RESET + '\n')
        inp.restore()


if __name__ == '__main__':
    main()
