"""Map definitions and JSON loader."""

import json
import os


MAP_DATA_PATH = os.path.join(os.path.dirname(__file__), "maps.json")

# tile_id -> (sprite_name, walkable, special)
# special: 'tall_grass' permite encuentros aleatorios
TILE_DEF = {
    '.': ('grass',      True,  None),
    ',': ('tall_grass', True,  'tall_grass'),
    'T': ('tree',       False, None),
    'P': ('path',       True,  None),
    'W': ('water',      False, None),
    'F': ('flower',     True,  None),
    '#': ('wall_in',    False, None),
    '-': ('fence',      False, None),
    'S': ('sign',       False, 'sign'),
    'a': ('roof',       False, None),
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
        self.grid = raw.split('\n') if isinstance(raw, str) else list(raw)
        self.w = len(self.grid[0])
        self.h = len(self.grid)
        self.warps = warps or {}
        self.npcs = npcs or []
        self.signs = signs or {}
        self.encounters = encounters or []
        self.items = items or []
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


def _coord_key(entry):
    return tuple(entry)


def _decode_warps(warps):
    return {
        _coord_key(entry['from']): tuple(entry['to'])
        for entry in warps or []
    }


def _decode_signs(signs):
    return {
        _coord_key(entry['at']): entry['text']
        for entry in signs or []
    }


def _decode_encounters(encounters):
    return [tuple(entry) for entry in encounters or []]


def _load_map_data(path=MAP_DATA_PATH):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def build_maps(path=MAP_DATA_PATH):
    data = _load_map_data(path)
    out = {}
    for map_id, entry in data['maps'].items():
        out[map_id] = GameMap(
            entry.get('name', map_id),
            entry['grid'],
            warps=_decode_warps(entry.get('warps')),
            npcs=entry.get('npcs', []),
            signs=_decode_signs(entry.get('signs')),
            encounters=_decode_encounters(entry.get('encounters')),
            items=entry.get('items', []),
            music=entry.get('music'),
        )
    return out
