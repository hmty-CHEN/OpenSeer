"""1.2.1：合并三份核对时补上的两处。注释里是 rpid 和回答日期。"""
from seer_env import Battle, custom_skill, spec

N = 11
FAST, SLOW = (1000, 300, 200, 300, 200, 300), (1000, 300, 200, 300, 200, 50)
ATTR = lambda k, eff=(): custom_skill(k, '属性', 0, effects=list(eff))


def test_sundial_halves_attribute_direct_damage():
    """304950047729（2026-07-05）：古王（旧日之晷）的非真实伤害减少也管属性直接伤害。"""
    def run(mark):
        b = Battle([spec(0, skills=[ATTR(0, [(2388, 0, 40, 1)])], stats=FAST)], [spec(0, skills=[ATTR(1)], stats=SLOW)])
        if mark:
            b.op('count_fx', 0, 4540, 5, 5)
        h = b.hp(1); b.step(0, N)
        return h - b.hp(1)
    full = run(False)
    assert full > 1 and run(True) == full // 2


def test_forced_power_change_does_not_break_attack_seal():
    """257530647313（2025-03-21）：变威力加强制执行只打得穿盔和技能无效，打不穿封攻击。"""
    def run(block):
        sk = custom_skill(0, '物理', 100, effects=[(645, 2, 2)], must=True, crit=0)
        b = Battle([spec(0, skills=[sk], stats=FAST)], [spec(0, skills=[ATTR(1)], stats=SLOW)])
        b.op('count_fx', 1, block, 1); b.op('count_fx', 0, 4629, 1); b.set_hp(0, 100)      # 4629：强制执行
        h = b.hp(1); b.step(0, 0)
        return h - b.hp(1)
    assert run(4620) > 0                                # 4620：攻击技能无效
    assert run(4104) == 0                                # 738 的封攻击
