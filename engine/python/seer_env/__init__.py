"""赛尔号 6v6 对战引擎的 Python 接口。快速上手见 engine/README.md，字段见 engine/docs/接口.md。"""
from ._lib import N_EQUIP, ROOT as _root, TITLE0, lib as _l
from .batch import A_FLEE, A_ITEM, A_PASS, A_SKILL, A_SWITCH, BatchEnv, N_ACT
from .data import GEMS, PETS, SPEC_N, ST, ST_CLASS, TRAITS, TYPES, TZ, counter_names, counter_rows, custom_skill, SKILL_INDEX, SKILL_NAMES, implemented, tail_pets, soulmark_items, king, pet_table, skill_effects, skill_table, spec, team, type_chart
from .debug import Battle
from .gear import MARKS, META_SUITS, NATURES, STYLES, SUITS, TIERS, TITLES, VISORS, battle_panel, best_marks, check_marks, default_build, full_res, geared_teams, loadout, panel, random_build, random_gems, is_varied, random_res, res_cost, user_builds
from .moves import PERFECT, STONE_TYPES, check_moves, default_moves, learnable, move_name, random_moves, random_stone, stone, to_move
from .bots import Greedy, play, random_bot
from .rules import POOLS, PVP_TRAITS, DraftBatch, check_team, random_lists, random_teams
from .match import BAN, BATTLE, LEAD, PICK, SQUAD, STAGES, SUIT, Box, MatchEnv, solve, win_matrix

__version__ = (_root / 'VERSION').read_text().strip()


def lib_equip(i):
    """该套装/称号编号是否有战斗内效果的实现。"""
    return bool(_l.seer_equip_done(int(i)))


def schema():
    """观测和动作的结构说明：各维度、精灵和技能的数目，以及签名 sign。存模型时一起存下 sign，载入时比对：不同就说明观测含义变了，旧网络不能直接用。"""
    import hashlib; from . import _lib as L
    d = {k: getattr(L, k) for k in 'OG OP OI OSK NFXO OFX OCN N_ACT'.split()} | dict(n_pet=L.N_PET, n_skill=L.N_SKILL, n_type=L.N_TYPE)
    ids = pet_table()[:, 0].tolist() + skill_table()[:, 0].tolist(); return d | dict(version=__version__, sign='%d-%s' % (_l.seer_abi(), hashlib.sha1(repr((sorted(d.items()), ids)).encode()).hexdigest()[:10]))
