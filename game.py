#!/usr/bin/env python3
"""Mini juego estilo Game Boy renderizado en terminal."""
import sys
import os
import time
import select
import termios
import tty

# Paleta clásica DMG (Game Boy original)
PAL = [
    (155, 188, 15),  # 0 verde claro
    (139, 172, 15),  # 1 verde medio claro
    (48, 98, 48),    # 2 verde oscuro
    (15, 56, 15),    # 3 verde casi negro
]

def fg(c): return f"\x1b[38;2;{PAL[c][0]};{PAL[c][1]};{PAL[c][2]}m"
def bg(c): return f"\x1b[48;2;{PAL[c][0]};{PAL[c][1]};{PAL[c][2]}m"

RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR = "\x1b[2J\x1b[H"
HOME = "\x1b[H"

TS = 8  # tamaño de tile en píxeles

# Tiles 8×8. Cada dígito = índice de paleta. '0' es transparente para overlays.
T = {
    'grass': [
        "00000000",
        "00100000",
        "00000001",
        "00000000",
        "00000010",
        "01000000",
        "00000000",
        "00000100",
    ],
    'tree': [
        "00322300",
        "03333330",
        "32323333",
        "33232323",
        "33333232",
        "03333330",
        "00033000",
        "00033000",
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
    'flower_a': [
        "00000000",
        "00033000",
        "00322300",
        "03203230",
        "00322300",
        "00033000",
        "00200000",
        "00220000",
    ],
    'flower_b': [
        "00000000",
        "00030000",
        "00303300",
        "03020030",
        "00303300",
        "00030000",
        "00200000",
        "00220000",
    ],
    'path': [
        "11221122",
        "21121212",
        "12211221",
        "11211121",
        "21122112",
        "12121221",
        "11221122",
        "21121212",
    ],
    'stone': [
        "00033000",
        "00322300",
        "03222230",
        "03212230",
        "03222220",
        "00322300",
        "00033000",
        "00000000",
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
    'house': [
        "00033330",
        "00333333",
        "03333333",
        "33222223",
        "33232223",
        "33222223",
        "33222223",
        "33222223",
    ],
}

# Sprite del jugador: 4 direcciones × 2 frames de animación de paso
P = {
    'down': [[
        "00033000",
        "00322300",
        "00133100",
        "01211210",
        "03333330",
        "03313330",
        "00303000",
        "00300300",
    ], [
        "00033000",
        "00322300",
        "00133100",
        "01211210",
        "03333330",
        "03313330",
        "00303000",
        "00030030",
    ]],
    'up': [[
        "00033000",
        "00333300",
        "00333300",
        "03333330",
        "03333330",
        "03333330",
        "00303000",
        "00300300",
    ], [
        "00033000",
        "00333300",
        "00333300",
        "03333330",
        "03333330",
        "03333330",
        "00303000",
        "00030030",
    ]],
    'left': [[
        "00033000",
        "00333300",
        "00133100",
        "03212100",
        "03333300",
        "03333300",
        "00033000",
        "00303000",
    ], [
        "00033000",
        "00333300",
        "00133100",
        "03212100",
        "03333300",
        "03333300",
        "00033000",
        "00033000",
    ]],
    'right': [[
        "00033000",
        "00333300",
        "00133100",
        "00121230",
        "00333330",
        "00333330",
        "00033000",
        "00030300",
    ], [
        "00033000",
        "00333300",
        "00133100",
        "00121230",
        "00333330",
        "00333330",
        "00033000",
        "00030300",
    ]],
}

# Mapa del mundo (20×16 tiles)
MAP_RAW = """
TTTTTTTTTTTTTTTTTTTT
T..................T
T..F.....TT........T
T........TT......H.T
T...S....TT........T
T....FF.........F..T
T.........F........T
T....TT............T
TPPPPPPPPPPPPPPPPPPT
T..............o...T
T..o...........F...T
T...........WWWWWWWT
T....F......WWWWWWWT
T...........WWWWWWWT
T..F........WWWWWWWT
TTTTTTTTTTTTTTTTTTTT
""".strip().split("\n")

# carácter -> (tile, transitable)
TILE_MAP = {
    '.': ('grass', True),
    'T': ('tree', False),
    'W': ('water', False),
    'F': ('flower_a', True),
    'f': ('flower_b', True),
    'P': ('path', True),
    'o': ('stone', False),
    'S': ('sign', False),
    'H': ('house', False),
}

# Tiles que se dibujan encima de hierba (transparencia con '0')
OVERLAYS = {'tree', 'flower_a', 'flower_b', 'stone', 'sign', 'house'}

MAP_W = len(MAP_RAW[0])
MAP_H = len(MAP_RAW)

VIEW_W = 12
VIEW_H = 10


class Game:
    def __init__(self):
        self.world = [list(r) for r in MAP_RAW]
        self.px, self.py = 5, 9
        self.facing = 'down'
        self.frame = 0
        self.water_anim = 0
        self.flowers = 0
        self.total = sum(row.count('F') + row.count('f') for row in MAP_RAW)
        self.message = "Flechas/WASD: mover  ·  E: mirar  ·  Q: salir"

    def tile_at(self, x, y):
        if not (0 <= x < MAP_W and 0 <= y < MAP_H):
            return ('tree', False)
        return TILE_MAP.get(self.world[y][x], ('grass', True))

    def try_move(self, dx, dy):
        nx, ny = self.px + dx, self.py + dy
        _, walkable = self.tile_at(nx, ny)
        if walkable:
            if 0 <= nx < MAP_W and 0 <= ny < MAP_H:
                c = self.world[ny][nx]
                if c in ('F', 'f'):
                    self.world[ny][nx] = '.'
                    self.flowers += 1
                    if self.flowers >= self.total:
                        self.message = f"¡Has recogido todas las flores! ({self.flowers}/{self.total})"
                    else:
                        self.message = f"Recoges una flor.  ({self.flowers}/{self.total})"
            self.px, self.py = nx, ny
            self.frame ^= 1

    def interact(self):
        d = {'down': (0, 1), 'up': (0, -1), 'left': (-1, 0), 'right': (1, 0)}[self.facing]
        tx, ty = self.px + d[0], self.py + d[1]
        if not (0 <= tx < MAP_W and 0 <= ty < MAP_H):
            return
        c = self.world[ty][tx]
        msgs = {
            'S': "* Bienvenido al claro del bosque *",
            'H': "Una casita acogedora. La puerta está cerrada.",
            'T': "Un árbol frondoso. Huele a resina.",
            'W': "Agua cristalina. Reflejos del cielo.",
            'F': "Una flor delicada.",
            'f': "Una flor amarilla.",
            'o': "Una piedra cubierta de musgo.",
        }
        self.message = msgs.get(c, "...")

    def render(self):
        cx = max(0, min(self.px - VIEW_W // 2, MAP_W - VIEW_W))
        cy = max(0, min(self.py - VIEW_H // 2, MAP_H - VIEW_H))
        pw, ph = VIEW_W * TS, VIEW_H * TS
        buf = [[0] * pw for _ in range(ph)]

        for ty in range(VIEW_H):
            for tx in range(VIEW_W):
                wx, wy = cx + tx, cy + ty
                if 0 <= wx < MAP_W and 0 <= wy < MAP_H:
                    name, _ = TILE_MAP.get(self.world[wy][wx], ('grass', True))
                else:
                    name = 'grass'
                if name == 'water' and self.water_anim:
                    name = 'water_a'
                is_overlay = name in OVERLAYS
                if is_overlay:
                    base = T['grass']
                    for py in range(TS):
                        row_base = base[py]
                        for px in range(TS):
                            buf[ty * TS + py][tx * TS + px] = int(row_base[px])
                tile = T[name]
                for py in range(TS):
                    row = tile[py]
                    for px in range(TS):
                        v = row[px]
                        if is_overlay and v == '0':
                            continue
                        buf[ty * TS + py][tx * TS + px] = int(v)

        # Jugador encima
        psprite = P[self.facing][self.frame]
        ppx = (self.px - cx) * TS
        ppy = (self.py - cy) * TS
        for py in range(TS):
            for px in range(TS):
                v = psprite[py][px]
                if v != '0':
                    by, bx = ppy + py, ppx + px
                    if 0 <= bx < pw and 0 <= by < ph:
                        buf[by][bx] = int(v)

        # Volcado a terminal con medio-bloques
        out = [HOME]
        bc = fg(3)
        out.append(bc + '╔' + '═' * pw + '╗' + RESET + '\n')
        for py in range(0, ph, 2):
            out.append(bc + '║' + RESET)
            cur_t = cur_b = -1
            line = []
            for px in range(pw):
                top = buf[py][px]
                bot = buf[py + 1][px] if py + 1 < ph else top
                if top != cur_t or bot != cur_b:
                    line.append(bg(bot) + fg(top))
                    cur_t, cur_b = top, bot
                line.append('▀')
            out.append(''.join(line))
            out.append(RESET + bc + '║' + RESET + '\n')
        out.append(bc + '╚' + '═' * pw + '╝' + RESET + '\n')

        # Caja de mensaje
        msg = self.message
        if len(msg) > pw - 2:
            msg = msg[:pw - 2]
        out.append(bc + '╔' + '═' * pw + '╗' + RESET + '\n')
        out.append(bc + '║ ' + RESET + fg(3) + msg.ljust(pw - 2) + RESET + bc + '║' + RESET + '\n')
        out.append(bc + '╚' + '═' * pw + '╝' + RESET + '\n')
        out.append(bc + f'  Flores: {self.flowers}/{self.total}'.ljust(pw + 2) + RESET + '\n')

        sys.stdout.write(''.join(out))
        sys.stdout.flush()

    def run(self):
        size = os.get_terminal_size()
        needed_w = VIEW_W * TS + 2
        needed_h = VIEW_H * TS // 2 + 7
        if size.columns < needed_w or size.lines < needed_h:
            print(f"La terminal es pequeña. Necesita al menos {needed_w}×{needed_h} (tienes {size.columns}×{size.lines}).")
            return

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            sys.stdout.write(HIDE_CURSOR + CLEAR)
            self.render()
            last = time.time()
            while True:
                if time.time() - last > 0.45:
                    self.water_anim ^= 1
                    last = time.time()
                    self.render()
                r, _, _ = select.select([sys.stdin], [], [], 0.04)
                if not r:
                    continue
                ch = sys.stdin.read(1)
                if ch == '\x1b':
                    seq = sys.stdin.read(2)
                    mapping = {'[A': ('up', 0, -1), '[B': ('down', 0, 1),
                               '[C': ('right', 1, 0), '[D': ('left', -1, 0)}
                    if seq in mapping:
                        f, dx, dy = mapping[seq]
                        self.facing = f
                        self.try_move(dx, dy)
                elif ch in 'wW':
                    self.facing = 'up'; self.try_move(0, -1)
                elif ch in 'sS':
                    self.facing = 'down'; self.try_move(0, 1)
                elif ch in 'aA':
                    self.facing = 'left'; self.try_move(-1, 0)
                elif ch in 'dD':
                    self.facing = 'right'; self.try_move(1, 0)
                elif ch in 'eE \r\n':
                    self.interact()
                elif ch in 'qQ\x03':
                    break
                self.render()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
            sys.stdout.write(SHOW_CURSOR + RESET + '\n')


if __name__ == '__main__':
    Game().run()
