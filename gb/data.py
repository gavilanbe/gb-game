"""Datos del juego: tipos, movimientos, items, especies y la clase Beast."""
import random


# ============================================================
# Tipos y tabla de efectividad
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


# ============================================================
# Movimientos
# ============================================================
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
# use_in: 'battle' | 'overworld' | 'both' | 'key'
# ============================================================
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


# ============================================================
# Especies · stats base, moveset y evoluciones
# moveset: lista de (nivel, clave_movimiento)
# ============================================================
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
# Beast · stats, daño, XP, subida de nivel, evolución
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
                   hp=d['hp'], xp=d.get('xp', 0), debuff=d.get('debuff', 0),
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
