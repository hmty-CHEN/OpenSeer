"""第二阶段全面复核（第 5 席）：b2、b3、b4、c1、d1、e2。每条先在改前失败、改后通过。"""
from test_c1 import mk, hit, NOP, has
from test_g1 import N

SEAL_ATK_T, SEAL_ATTR = 4306, 478


# ───── 黄月英 4971：“盔”（免疫攻击）不触发，挡伤触发（作者回答 2026-11-27 opus1275248946367692807#评论：“盔会触发魂印吗｜不会”“挡暴、免死挡……可以，这些都是挡伤”） ─────
def yueying(eid):
    b = mk(0, [hit()], team=(4971,), fsk=[NOP]); b.op('count_fx', 1, eid, 1); b.step(0, N); b.step(6, N); return b


def test_yueying_helm_is_not_immune():
    assert not has(yueying(570), 0, SEAL_ATK_T)


def test_yueying_block_counts():
    assert has(yueying(972), 0, SEAL_ATK_T)


# ───── 黄月英 4971：登场后，循天机的免疫随记录变化（官方修复 2026-12-04 opus1277912831159697447） ─────
def test_yueying_xun_follows_record():
    from seer_env.data import ST
    b = mk(4971, [NOP], team=(0,), fsk=[NOP]); b.step(6, N); b.set('v', ST['中毒'] + 1, 0, 0, 4); b.step(5, N)
    assert b.get('fx_a', 0, 0, 5005) == ST['中毒']
    b.set('v', b.turn, 0, -1, 5); b.op('inflict', 0, ST['烧伤'], 2)                 # 记录窗口内对手附加了另一种异常
    assert b.get('v', 0, -1, 4) == ST['烧伤'] + 1 and b.get('fx_a', 0, 0, 5005) == ST['烧伤']


# ───── 环·源 4258：环·源在场下存活时，执行者的伤害免疫照样给队友（作者回答 2026-08-31 opus1241594274171060231#reply312530579857“可以给队友”；术语表“己方在场精灵获得”） ─────
def test_huanyuan_bench_shares():
    b = mk(0, [NOP], foe=3291, team=(4258,)); b.step(0, 0)
    assert '摧毁 1 架执行者' in b.log


# ───── 幽冥帝尊·修罗 3592：对手换人后伏尸对下只的吸取，回给己方在场精灵，不限修罗（作者回答 2026-11-21 opus1272672644620091399#reply320843268177） ─────
def test_shura_next_drain_heals_whoever_is_out():
    b = mk(3592, [NOP], team=(0,), fsk=[NOP], fteam=(0,))
    b.step(6, N); b.set('fx_a', 100, 0, 1, 5511); b.set_hp(0, 500); b.step(N, 6)
    assert b.hp(0) == 600, b.log



def test_ruize_no_cross_after_accel():
    b = mk(4865, [hit(10)], fsk=[NOP], stats=(9000, 300, 200, 300, 200, 300), fstats=(30000, 300, 200, 300, 200, 100))
    b.step(0, 0)
    assert '受到固定伤害 1000' not in b.log and b.hp(0) == 9000


def test_ruize_cross_without_accel():
    b = mk(4865, [NOP], fsk=[NOP], stats=(9000, 300, 200, 300, 200, 300), fstats=(30000, 300, 200, 300, 200, 100))
    b.step(0, 0)
    assert '受到固定伤害 1000' in b.log
