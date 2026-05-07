"""Render primitives: paleta de escape codes, fuente 5x7, dibujo y flush a terminal."""
import sys

from gb.config import (
    PAL, INK_BG, INK_LIGHT, INK_MID, INK_SHADOW, INK_DARK,
    SW, SH,
)


# ============================================================
# Escape codes y pares de color
# ============================================================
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
# Fuente 5x7 pixel (diseñada a mano)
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
# Buffers y dibujo
# ============================================================
def new_buffer(): return [[0]*SW for _ in range(SH)]


def put_sprite(buf, px, py, sprite, transparent_zero=True, scale=1):
    """Pinta un sprite arbitrario (matriz) en coords de píxel."""
    h = len(sprite)
    if h == 0:
        return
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
# Flush al terminal usando '▀' (medio bloque)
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
