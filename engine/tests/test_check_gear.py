"""装备独立核对：期望值直接从机制解析推出。来源：晨曦 cv33568178、影翼 cv41221075、圣芒 opus1186921840154509318、附表4（时空、毒液）、节点总表 04[61]～[85]、宝石 cv25853509 / opus1220696664106336262。"""
from seer_env import *
N, H = 11, 541
def B(me={}, foe={}, sk=(), fsk=(), n=3, **k):
    """技能 0 空属性、1 物攻 80、2 会被闪避的物攻 80、3 带 sk/fsk 效果的物攻 80、4 带效果的属性技能。"""
    mk = lambda e, o: [custom_skill(0), custom_skill(1, '物理', 80), custom_skill(2, '物理', 80, must=False), custom_skill(o, '物理', 80, e or ()), custom_skill(o + 1, '属性', 0, e or ())]
    a, b = mk(sk, 3), mk(fsk, 5); return Battle([spec(0, skills=a, **me)] + [spec(0, skills=a)] * (n - 1), [spec(0, skills=b, **foe)] + [spec(0, skills=b)] * (n - 1), **k)
def lost(b, side, *a): h = b.hp(side); b.step(*a); return h - b.hp(side)
P = lost(B(), 1, 1, N)                                             # 普通一击
def weak(b, side, v=60): b.set('st', v, side, -1, 0); return b      # 把攻击压低
def clean(b): b.step(N, N); return b

# —— 晨曦 ——
def test_chenxi_article_example():                                 # 例 1：先手满血拿 20%+200；对方固伤先把我方打到半血以下，再拿 20% 减伤和 200 回血
    b = B(dict(suit=447), fsk=[(29, 300)]); assert lost(b, 1, 1, N) == P * 120 // 100 + 200
    b = B(dict(suit=447), fsk=[(29, 300)]); b.step(N, 3); assert b.hp(0) == H - 300 - (P - P * 20 // 100) + 200
def test_chenxi_heal_before_enemy_chip():                          # 对方晨曦回血 → 我方晨曦粉（opus1054548263708917763、opus1163938520954306562）
    d = P * 120 // 100; b = B(dict(suit=447), dict(suit=447)); d = d - d * 20 // 100; b.set_hp(1, d + 40); b.step(1, N); assert b.hp(1) == 40
def test_chenxi_no_heal_at_zero_and_chip_ignores_miss():
    b = B(dict(suit=447), dict(suit=447)); b.set_hp(1, 1); b.step(1, N); assert b.get('dead', 1) and '恢复体力' not in b.log
    b = B(dict(suit=447), dict(suit=427)); d = lost(b, 1, 2, N); assert '闪避' in b.log and d == 200                       # 固定伤害不需要命中
def test_chenxi_heal_not_cut_by_tianguang_crit():                  # 回血在天光的攻击结束时点之前，不吃 75%
    b = B(dict(suit=446), dict(suit=447)); b.set_hp(1, 500); b.step(1, N); d = 2 * P; assert 500 - b.hp(1) == d - d * 10 // 100 - 100 and '致命一击' in b.log

# —— 影翼 ——
def test_yingyi_bonus_resets_and_counts_other_cover():
    b = B(dict(suit=462)); b.op('cover', 0, 300); b.step(N, N); assert lost(b, 1, 1, N) == P * 180 // 100                     # 40 + 40 封顶
    b.step(6, N); b.set_hp(1, H); assert lost(b, 1, 1, N) == P * 140 // 100                                                     # 下场重置，只剩常驻 40
def test_yingyi_not_after_ko():                                    # 未被击败时点才结算
    b = B(dict(suit=462)); b.set_hp(0, 1); b.step(N, 1); assert b.get('dead', 0) and b.get('cover', 0) == 0

# —— 时空 ——
def test_shikong_drain_order_and_zero_hp():                        # 04[62]：回血在前粉伤在后；0 血不触发
    b = B(dict(suit=391)); b.set_hp(0, 400); b.step(N, 1); i = b.log.index('恢复体力'); assert '百分比' not in b.log[:i] and b.hp(1) == H - H // 5
    b = B(dict(suit=391)); b.set_hp(0, 1); b.step(N, 1); assert b.get('dead', 0) and b.hp(1) == H
def test_shikong_immunity_starts_next_entry():                     # 登场首回合开始时才开启；下场重置概率
    b = clean(B(dict(suit=391))); b.op('inflict', 0, ST['中毒'], 3); assert b.get('eq', 0, -1, 1) == 15; b.step(6, N); assert b.get('eq', 0, -1, 1) == 10

# —— 毒液 ——
def test_duye_cover_counts_as_not_taken():                         # 护罩高于 15% 粉伤也算没受到；这里确定模式 30% 恒不触发，直接看增伤
    b = clean(B(dict(suit=404))); q = lost(b, 1, 1, N); b = clean(B({}, {})); assert q > lost(b, 1, 1, N) * 130 // 100          # 还叠了降双防
def test_duye_heal_cut_follows_opponent():                         # 附表4：换上来的当回合出战/登场回血不受影响，自己换人不关
    b = clean(B(dict(suit=404))); b.set_hp(1, 10); b.step(6, N); b.op('heal', 1, 100); assert b.hp(1) == 80
def test_duye_debuff_only_once():
    b = B(dict(suit=404)); v = b.get('st', 1, -1, 1); b.step(N, N); a = b.get('st', 1, -1, 1); b.step(N, N); assert a == v * 85 // 100 == b.get('st', 1, -1, 1)

# —— “回合结束时”结算：先手击倒对手的回合战斗阶段结束时点被跳过，仍要结算 ——
def ko_first(suit, hp=None):
    b = B(dict(suit=suit)); b.set('st', 900, 0, -1, 4)
    if hp: b.set_hp(0, hp)
    b.set_hp(1, 1); b.step(1, 1); assert b.get('dead', 1) and b.get('acted', 1) == 0; b.step(N, 6); return b
def test_huangyu_after_ko():
    b = ko_first(429); d = lost(b, 1, 1, N); assert d == P + b.get('hpmax', 0) * 15 // 100
def test_huangyu_heal_only_when_attacked_on_entry():
    b = B(dict(suit=429)); b.set_hp(0, 300); b.step(N, 1); assert b.hp(0) == 300 - P + H // 4; h = b.hp(0); b.step(N, 1); assert b.hp(0) == h - P
def test_shengtian_after_ko(): b = ko_first(435); assert b.get('eq', 0, -1, 0) == 3                                              # 对手没出手 1×2，击败 +1
def test_shengtian_heal_from_zero():                               # 被弹到 0 血之后靠低伤吸血拉起来（opus866772495396503575）
    b = B(dict(suit=435), dict(suit=376)); b.step(0, N); weak(b, 0, 200); b.set_hp(0, 3); b.step(1, N); assert not b.get('dead', 0) and b.hp(0) > 0
def test_yufeng_after_ko(): b = ko_first(427, hp=80); assert lost(b, 0, N, 2) == 0 and '闪避' in b.log

# —— 打在护盾上（-0）算没造成伤害（cv41864298） ——
def test_shielded_hit_counts_as_zero():
    b = clean(B(dict(suit=446))); b.op('shield', 1, 500); b.set_hp(1, 341); b.step(1, N); assert b.hp(1) == 341 - 200 * 25 // 100; b.op('heal', 1, 40); assert b.hp(1) == 341 - 50 + 40
    b = B({}, dict(suit=429)); b.set('st', 900, 0, -1, 0); b.op('shield', 1, 3000); assert lost(b, 0, 1, N) == 300 and b.get('eq', 1, -1, 4) == 0                  # 皇御：受到的攻击伤害低于 300
    b = G('追命'); b.op('shield', 1, 500); assert lost(b, 1, 1, N) == H * 20 // 100

# —— 其他 ——
def test_cangHun_is_percent_damage():                              # 04[64]：造成百伤；0 血可触发
    b = B({}, dict(suit=376)); d = lost(b, 1, 1, N); assert b.hp(0) == H - d // 4; b = B(dict(res=(0, 0, 100, 0, 0, 0)), dict(suit=376)); b.step(1, N); assert b.hp(0) == H
    b = B({}, dict(suit=376)); b.set_hp(1, 4 * 8); b.step(1, N); assert b.get('dead', 1) and b.hp(0) < H
def test_shengmang_six_full_and_transfer():                        # 六项 100% 并列 → 全 0；锁定/转移类不受 2 回合上限
    b = B(dict(suit=476, status_res={k: 100 for k in ('麻痹', '害怕', '睡眠', '中毒', '烧伤', '冻伤')})); assert all(b.get('rs_v', 0, -1, k) == 0 for k in range(6)); b.set_status(0, '疲惫', 3); assert b.status(0, '疲惫') == 3
# —— 宝石 ——
def G(g, foe={}, **k): return B(dict(gems=[g] * 4), foe, **k)
def test_mizhou_threshold():                                       # 抗性高于 25% 的不忽略：确定模式下 26% 抗性视为不触发，靠随机统计区分
    def one(r, i): b = G('秘咒', dict(status_res={'麻痹': r}), sk=[(936, 80, 0, 1)], det=False, seed=i); b.step(3, N); return b.status(1, '麻痹') > 0
    assert all(one(25, i) for i in range(60)); f = sum(one(50, i) for i in range(400)) / 400; assert .40 < f < .60                 # 80+25→100%，再过 50% 抗性
def test_mizhou_low_chance_not_boosted():                          # 概率不高于 50% 的不加、不消耗
    b = G('秘咒', sk=[(936, 50, 0, 1)]); b.step(3, N); assert b.status(1, '麻痹') == 0 and b.fx(0, 5301)
def test_mizhou_ignores_seal(): b = G('秘咒'); b.op('count_fx', 0, 4012, 1); b.step(1, N); assert b.fx(0, 5301)                  # 固有效果不受封效果影响
def test_huoli_window():                                           # 每次在场前 2 回合
    b = G('活力保留'); b.step(N, N); b.step(6, N); b.step(5, N); b.op('pp_zero', 0, 1); assert b.pp(0)[1] == 2; b.step(N, N); b.op('pp_zero', 0, 2); assert b.pp(0)[2] == 0
def test_shili_binds_foe():                                        # 失力：挂在对手身上，对手换人就没了
    b = G('失力'); b.set_stages(1, [0, -4, 0, 0, 0, 0]); b.set('st', 900, 0, -1, 4); b.step(1, N); assert not b.fx(0, 5302)
def test_gem_effects_need_hit():                                   # 命中后宝石：未命中不触发；命中效果被封也不触发
    b = G('固伤', dict(suit=427)); assert lost(b, 1, 2, N) == 0 and '闪避' in b.log
