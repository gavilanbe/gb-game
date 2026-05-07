"""Sprites estáticos: tiles 8x8, NPCs y criaturas.

Datos puros + helpers de transformación. Carga de assets generados
(load_generated_gb_assets) y caché de TILE_PIXELS escalado siguen en
rpg.py porque mutan globals que el resto del juego mira directamente.
"""
from gb.config import (
    INK_LIGHT, INK_MID, INK_SHADOW, INK_DARK,
    OVERWORLD_SPRITE, FRONT_BATTLE_BOX, BACK_BATTLE_BOX,
)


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
