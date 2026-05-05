"""Narrative constants for the Brezo Valley demo.

Keeping these strings here makes the route flow easier to rebalance without
digging through battle, render and input code.
"""

AREA_LABELS = {
    'town': 'VILLA BREZO',
    'route': 'SENDA RAIZ',
    'route2': 'CUEVA ECO',
    'echo_town': 'CIUDAD ECO',
    'echo_house': 'CASA ECO',
    'echo_shop': 'TIENDA ECO',
    'gym': 'GIMNASIO ECO',
}

MAP_MUSIC = {
    'home': 'interior',
    'rival_home': 'interior',
    'lab': 'lab',
    'town': 'town',
    'route': 'route',
    'route2': 'echo_valley',
    'echo_town': 'town',
    'echo_house': 'interior',
    'echo_shop': 'interior',
    'gym': 'gym',
}

OBJECTIVES = {
    'starter': [
        "OBJETIVO:",
        "VE AL LABORATORIO.",
    ],
    'rival': [
        "OBJETIVO:",
        "BUSCA A DARIO",
        "EN SENDA RAIZ.",
    ],
    'lira': [
        "OBJETIVO:",
        "HABLA CON LIRA",
        "JUNTO A LA CUEVA.",
    ],
    'cave': [
        "OBJETIVO:",
        "CRUZA CUEVA ECO",
        "Y BUSCA A MAURO.",
    ],
    'gym': [
        "OBJETIVO:",
        "LLEGA A CIUDAD ECO",
        "Y RETA A HELIA.",
    ],
    'done': [
        "FIN DE LA DEMO.",
        "GRACIAS POR JUGAR.",
        "PUEDES GUARDAR.",
    ],
}

GATE_LINES = {
    'town_route_no_starter': [
        "ANTES DE SALIR",
        "VE AL LABORATORIO.",
        "EL PROF. ARCON",
        "TE ESTA ESPERANDO.",
    ],
    'route_cave_no_rival': [
        "LA SENDA SIGUE,",
        "PERO DARIO TE BUSCA",
        "ANTES DE LA CUEVA.",
    ],
    'route_cave_no_lira': [
        "LIRA LEVANTA LA MANO.",
        "LA CUEVA RESPONDE",
        "A PASOS FIRMES.",
        "HABLA CON ELLA.",
    ],
    'cave_gym_no_mauro': [
        "LA SALIDA RESUENA",
        "DEMASIADO FUERTE.",
        "MAURO TE HA VISTO.",
        "NO PUEDES PASAR.",
    ],
}

TRAINER_REVISIT_LINES = {
    'rival_battle': [
        "DARIO: ESA CUEVA",
        "NO ERA UN ATAJO.",
        "LIRA GUARDA",
        "LA ENTRADA.",
    ],
    'moss_trainer_battle': [
        "LIRA: YA OYES",
        "EL PULSO DE LA CUEVA.",
        "PISA ENTRE LOS BRILLOS",
        "Y NO CORRAS.",
    ],
    'miner_battle': [
        "MAURO: AHORA EL",
        "TUNEL TE RECONOCE.",
        "CIUDAD ECO ESTA",
        "AL OTRO LADO.",
    ],
    'gym_battle': [
        "HELIA: LA INSIGNIA",
        "HOJA ES TUYA.",
        "LA CIUDAD YA",
        "GUARDA TU PASO.",
    ],
    'gym_trainer_battle': [
        "SILVA: HELIA ESTA",
        "EN EL FONDO.",
        "NO DEJES QUE",
        "LA HIERBA TE GUIE.",
    ],
}
