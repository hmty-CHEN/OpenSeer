"""规则回归测试。"""
import json, os
from test_b2 import S, mk, nop, hit, base, N, ME, FOE, FEAR, BIND, CURSE
from seer_env import *

PID = {}
for _l in open(os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'pets.jsonl')):
    _x = json.loads(_l)
    for _s in _x.get('soulmarks') or []: PID.setdefault(_s, _x['id'])
IMM = 1440                                                                      # 免疫下 n 次异常


def test_cover_same_source_refreshes():
    b = mk(0, [S([(2122, 300, 5)]), nop()]); b.step(0, N); b.step(0, N); assert b.get('cover', 0) == 300


def test_reflect_when_already_zero():
    b = mk(0, [S([(855, 200)]), nop()], fsk=[hit(100, [(1788, 0, BIND, 30)]), nop()], team=[0]); b.step(0, 1); h = b.hp(1)
    b.set_hp(0, 50); b.step(1, 0); assert h - b.hp(1) == 2 * base(100), h - b.hp(1)


def test_status_lands_on_ko():                                                  # 击败当刻照样挂异常：不算“未触发”
    b = mk(0, [hit(900, [(1471, 100, FEAR, 2)])], team=[0], fteam=[0]); b.set_hp(1, 10); b.set_hp(0, 500); b.set_stages(1, [1] * 6)
    b.step(0, N); assert b.hp(1) == 0 and b.hp(0) == 500


def test_1788_true_when_submitted():
    b = mk(0, [S([(1788, 100, BIND, 30)])]); b.op('count_fx', 1, IMM, 1); b.set_status(0, '臣服', 2); b.step(0, N)
    assert b.get('true_taken', 1) == 300 and b.get('pink_taken', 1) == 0


def test_849_bonus_uses_real_heal():
    b = mk(PID[849], [hit(100)], fteam=[0, 0]); b.step(0, N); full = b.get('pink_taken', 1)
    b = mk(PID[849], [hit(100)], fteam=[0, 0]); b.set_hp(0, 500); b.step(0, N); assert full == 0 and b.get('pink_taken', 1) == 200


def test_ice_point_every_round():
    foe = lambda: [spec(0, stats=FOE, trait='瞬杀')]
    b = Battle([spec(PID[2141], skills=[38523, 29445], stats=ME)], foe()); b.op('turns_fx', 1, 679, 3); b.step(N, N)
    assert not b.fx(1, 679) and b.status(1, '冰封') > 0
    b = Battle([spec(PID[2141], skills=[29445], stats=ME)], foe()); b.op('turns_fx', 1, 679, 3); b.step(N, N)
    assert b.fx(1, 679) and b.status(1, '冰封') == 0


def test_curse_after_drain():
    b = mk(0, [S([(1255, 4, 100, CURSE, 3)]), S([(971, 4, 3, 2)]), nop()]); b.step(0, N); b.set_status(1, '诅咒', 0); b.step(1, N); b.set_status(1, '诅咒', 0); b.step(2, N)
    log = b.log.split('== 第')[-1]; assert log.index('受到百分比伤害') < log.index('进入诅咒')


def test_old_regen_after_feather():
    a = [spec(PID[410], stats=ME), spec(PID[1930], stats=ME)]; b = Battle(a, [spec(0, stats=FOE)]); b.step(0, N); b.set_hp(0, 480); b.step(N, N)
    assert '神羽' in b.log and b.hp(0) == 1000


def test_records_public_and_kings():                                            # 没出战的精灵王数由外部传入
    b = mk(0, [nop()]); b.set('kings', 3, 0); assert b.get('kings', 0) == 3
