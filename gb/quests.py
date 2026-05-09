"""Story progression, quest flags, gates and save migrations."""

from lore_data import GATE_LINES, OBJECTIVES, TRAINER_REVISIT_LINES


SAVE_VERSION = 1

TRAINER_DONE_FLAGS = {
    'rival_battle': 'rival_battled',
    'moss_trainer_battle': 'trainer_lira',
    'miner_battle': 'miner_mauro',
    'gym_trainer_battle': 'trainer_silva',
}

TRAINER_PREREQ_FLAGS = {
    'moss_trainer_battle': 'rival_battled',
    'miner_battle': 'trainer_lira',
}

BATTLE_REWARDS = {
    'rival': {'flag': 'rival_battled', 'money': 80},
    'scout': {'flag': 'trainer_lira', 'money': 120},
    'gym_trainer': {'flag': 'trainer_silva', 'money': 140},
    'miner': {'flag': 'miner_mauro', 'money': 150},
    'gym': {'badge': 'gym_brezo', 'money': 250},
}


def migrate_save_data(data):
    """Return a save dict upgraded to the current schema."""
    if not isinstance(data, dict):
        data = {}
    migrated = dict(data)
    try:
        version = int(migrated.get('save_version', 0) or 0)
    except (TypeError, ValueError):
        version = 0

    if version < 1:
        migrated.setdefault('box', [])
        migrated.setdefault('badges', [])
        migrated.setdefault('flags', [])
        migrated.setdefault('seen', [])
        migrated.setdefault('caught', [])
        migrated.setdefault('steps', 0)
        migrated.setdefault('money', 200)

    migrated['save_version'] = SAVE_VERSION
    return migrated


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


def trainer_revisit_lines(event, state):
    flag = TRAINER_DONE_FLAGS.get(event)
    if flag and flag in state.flags:
        return TRAINER_REVISIT_LINES.get(event)
    if event == 'gym_battle' and 'gym_brezo' in state.badges:
        return TRAINER_REVISIT_LINES.get(event)
    return None


def pending_trainer_flag(event, state):
    flag = TRAINER_DONE_FLAGS.get(event)
    if not flag or flag in state.flags:
        return None
    prereq = TRAINER_PREREQ_FLAGS.get(event)
    if prereq and prereq not in state.flags:
        return None
    return flag


def blocked_warp_lines(current_map, destination_map, state):
    if (
        current_map == 'town'
        and destination_map == 'route'
        and 'has_starter' not in state.flags
    ):
        return GATE_LINES['town_route_no_starter']
    if current_map == 'route' and destination_map == 'route2':
        if 'rival_battled' not in state.flags:
            return GATE_LINES['route_cave_no_rival']
        if 'trainer_lira' not in state.flags:
            return GATE_LINES['route_cave_no_lira']
    if (
        current_map == 'route2'
        and destination_map == 'echo_town'
        and 'miner_mauro' not in state.flags
    ):
        return GATE_LINES['cave_gym_no_mauro']
    return None


def apply_battle_reward(state, tag):
    reward = BATTLE_REWARDS.get(tag)
    if reward is None:
        return False

    flag = reward.get('flag')
    if flag:
        if flag in state.flags:
            return False
        state.flags.add(flag)

    badge = reward.get('badge')
    if badge:
        if badge in state.badges:
            return False
        state.badges.append(badge)

    state.money += reward.get('money', 0)
    return True
