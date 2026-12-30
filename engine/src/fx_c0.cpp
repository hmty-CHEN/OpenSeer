// 第 73～120 名里被多只精灵共用的效果。编号段 4307～4319。时点依据 docs/机制/节点总表.tsv。
#include "seer.h"
namespace seer {
namespace {
enum : int { X_SEAL_ATK_ROUND = 4306 /*fx_adv：回合类，对手攻击技能无效*/, X_574_FIRST = 4307, X_574_CRIT = 4308, X_HPMAX_NEXT = 4309 };
inline bool nemesis(B& b, int me) { return type_mul(P(b, opp(me)).type, P(b, me).type) > 1.f; }   // 对手为自身天敌
}  // namespace

// ───── 异常、能力等级 ─────
FX_USE(12) { inflict_dot(b, me, S_BURN, a[0]); }
FX_USE(749) { if (chance(b, a[0])) drop_all(b, me, opp(me), a[1]); }
FX_USE(1326) { boost_all(b, me, a[0] * (has_shield(b, me) ? 2 : 1)); }
FX_USE(1055) { if (clear_up(b, me, opp(me))) next_fx(b, me, X_SEAL_ATK_ROUND, a[0], {}, 1055); }
FX_USE(485) { if (clear_up(b, me, opp(me))) heal_frac(b, me, 1, 1); }
FX_USE(1823) {                                                                                     // a[4]=0 改自身、1 改对手；a[5..10] 为六项等级
  if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK || inflict(b, me, opp(me), a[3], a[2]) == INF_OK) return;
  const int t = a[4] ? opp(me) : me;
  for (int i = 0; i < 6 && 5 + i < n; i++) { const int v = a[5 + i]; if (v < 0) drop(b, me, t, i, -v); else if (v > 0) boost(b, t, i, v); }
}
FX_WHILE(1355, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.crit) count_fx(b, me, E_IMM_ST_N, a[0]); }

// ───── 天敌 ─────
FX_USE(1489) { if (nemesis(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) react_fx(b, me, 426, a[2], {a[3]}, 1489); }
FX_USE(1490) { if (nemesis(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) bind_fx(b, me, BK_ATTR_FX_OFF, a[2], {}, 1490); }

// ───── 后出手 ─────
FX_USE(723) { if (!acted_first(b, me)) next_fx(b, me, BK_FOE_PRIO, a[0], {a[1]}, 723); }
FX_USE(863) { if (!acted_first(b, me)) next_fx(b, me, X_SEAL_ATK_ROUND, a[0], {}, 863); }
FX_USE(1799) { if (!acted_first(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) seal_atk(b, opp(me), a[2]); }

// ───── 消除回合类 ─────
FX_USE(880) { if (dispel(b, me, opp(me))) next_fx(b, me, BK_PRIO, 1, {a[0]}, 880); }
FX_USE(913) { if (dispel(b, me, opp(me))) next_fx(b, me, 693, 1, {a[0]}, 913); }
FX_USE(1688) {
  const int o = opp(me); bool ok = clear_up(b, me, me) > 0; ok |= clear_up(b, me, o) > 0; ok |= dispel(b, me, me) > 0; ok |= dispel(b, me, o) > 0;
  if (ok) { drain_pct(b, me, 1, a[0]); inflict(b, me, o, a[2], a[1]); }
}
FX_USE(1294) {
  const int o = opp(me); bool ok = false;
  for (int s : {me, o}) { ok |= clear_up(b, me, s) > 0; ok |= clear_down(b, s) > 0; if (b.s[s].shield > 0) { clear_shield(b, s); ok = true; } }
  if (!ok) return;                                                                                    // 什么都没消到：不附加也不吸取（实战 ）
  rand_st(b, me, 2);
  if (!P(b, o).stmask) add_fx(b, me, 1294, 1, -1, 0);                                                // “未触发”＝消到了，但附加之后对手身上没有异常（opus1005888594927157250；）；荣光之裁不影响
}
FX_ON(1294, H_POST) { if (P(b, opp(me)).hp > 0) drain_pct(b, me, 1, 3); }                            // 05[18]

// ───── 恢复、吸取、附加伤害 ─────
FX_USE(1067) { turns_fx(b, me, 1067, a[0], {a[1], a[2], a[3]}); }
FX_ON(1067, H_DMG_PRE) { if (b.cx.atk == me) { if (hp_below(b, me, 1, t.a[1])) drain_pct(b, me, 1, t.a[2]); else heal_frac(b, me, 1, t.a[0]); } }
FX_USE(1449) { bind_fx(b, me, 1449, a[0], {a[1]}); }
FX_ON(1449, H_HEAL_IN) {                                                                            // 封回血反噬：b.ev=原本恢复量（cv27435524）
  const int o = opp(me); if (b.hl_tgt != o || b.acting != o || !b.cx.on || b.heal_block) return;
  b.heal_block = 1; const Pet& q = P(b, o); pct_dmg(b, me, o, std::min<int>(b.ev, q.hpmax - q.hp) / std::max<int>(1, t.a[0]));
}
FX_USE(761) { bind_fx(b, me, 761, a[0], {a[1]}); }
FX_ON(761, H_HEAL_IN) { if (b.hl_tgt == opp(me)) heal_less(b, t.a[0]); }
FX_USE(1450) { bool l = false; for (int i = 0; i < 5; i++) l |= P(b, opp(me)).sk[i] && P(b, opp(me)).pp[i] < a[1]; drain_fix(b, me, a[0] * (l ? 2 : 1)); }
FX_USE(1451) { const int x = P(b, me).hp, y = P(b, opp(me)).hp; if (x > y) { reshield(b, me, 1451, a[0]); add_fx(b, me, 1451, -1, -1, 0, {}); } else if (x < y) heal_frac(b, me, 1, a[1]); }
FX_ON(1451, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_USE(1273) { if (full_hp(b, me)) pct_dmg(b, me, opp(me), frac(b, me, 1, a[0])); }
FX_WHILE(1066, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt < a[0]) fix_dmg(b, me, opp(me), a[1] + (acted_first(b, me) ? a[2] : 0)); }
FX_WHILE(1082, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt < a[0]) pct_dmg(b, me, opp(me), frac(b, me, a[1], 100)); }
FX_USE(1740) {
  int k = 0; for (int i = 0; i < 4; i++) k += P(b, me).sk[i] && P(b, me).pp[i] < P(b, me).ppmax[i];
  if (k && fix_dmg(b, me, opp(me), k * a[0]) <= 0 && b.pk.immune) true_dmg(b, me, opp(me), 200);
}

// ───── PP ─────
FX_USE(2031) {                                                                                     // 不超过各技能自己的 PP 上限
  const int v = P(b, me).pp[b.cx.slot < 0 ? 0 : b.cx.slot]; int d[2] = {0, 0};
  for (int s = 0; s < 2; s++) for (int i = 0; i < 5; i++) { Pet& q = P(b, s); if (!q.sk[i]) continue; const int w = std::min<int>(v, q.ppmax[i]); d[s] += std::abs(q.pp[i] - w); q.pp[i] = (i8)w; }
  if (d[opp(me)] >= a[0]) inflict(b, me, opp(me), a[1]);
  if (d[me] >= a[2]) inflict(b, me, opp(me), a[3]);
}

// ───── 先制、无视、威力、增伤 ─────
FX_WHILE(1860, H_PRIO, H_PRE) { if (has_up(b, me)) return; if (h == H_PRIO) b.prio[me] += 1; else if (b.cx.atk == me) b.cx.must_hit = 1; }
FX_WHILE(195, H_PRE) { if (b.cx.atk == me) b.ign_up[opp(me)] |= 1 << DEF | 1 << SPD; }
FX_WHILE(1863, H_POWER) { if (b.cx.atk != me) return; int k = 0; for (int i = 0; i < 5; i++) k += P(b, me).sk[i] && P(b, me).pp[i] < P(b, me).ppmax[i]; b.cx.varied = 1; b.cx.hits = (i16)std::min(100, a[0] + a[1] * k); }
FX_WHILE(1103, H_UP) { if (my_atk(b, me) && fx_ok(b) && has_up(b, opp(me))) dmg_up(b, a[0]); }
FX_WHILE(2073, H_UP) { if (my_atk(b, me) && fx_ok(b)) b.cx.up += a[0] * __builtin_popcountll(P(b, opp(me)).stmask); }
FX_USE(920) { kill_fx(b, me, 920, {a[0]}); }
FX_ON(920, H_NOT_KILL) { next_fx(b, me, 4310, 1, {t.a[0]}, 920); }
FX_ON(4310, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }

// ───── 挡伤 ─────
FX_USE(692) { react_fx(b, me, 692, a[0]); }
FX_ON(692, H_BLOCK) { if (foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); true_dmg(b, me, opp(me), v); } }   // 03[308]

// ───── 牺牲、对手下只精灵 ─────
FX_USE(574) {
  add_fx(b, me, X_574_FIRST, -1, 1, TF_SIDE); add_fx(b, me, X_574_CRIT, -1, 1, TF_SIDE);
  if (P(b, me).hp > 0) lose_hp(b, me, P(b, me).hp, me, K_COST);
}
FX_ON(X_574_FIRST, H_FIRST, H_PRE, H_ACT_END) {                                                      // 必先 4 级（判定流程表 03[15]）；嗑药、切换、被控不消耗，出手就消耗
  if (h == H_FIRST) { if (b.s[me].chose) must_first(b, me, 4); }
  else if (h == H_PRE) { if (b.cx.atk == me) { b.cx.soft_hit = 1; t.a[1] = b.turn; } }
  else if (t.a[1] == b.turn && b.acting == me) use_cnt(b, me, t);
}
FX_ON(X_574_CRIT, H_POWER, H_AFTER) { if (!my_atk(b, me)) return; if (h == H_POWER) b.cx.must_crit = 1; else if (b.cx.hit) use_cnt(b, me, t); }
FX_WHILE(883, H_AFTER) {
  if (!my_atk(b, me) || !fx_ok(b)) return;
  const int o = opp(me); Timed* t = nullptr; for (int i = 0; i < b.s[o].nfx; i++) if (b.s[o].fx[i].eid == X_HPMAX_NEXT) t = &b.s[o].fx[i];
  const int v = std::min<int>(a[1], (t ? t->a[0] : 0) + a[0]); add_fx(b, o, X_HPMAX_NEXT, -1, -1, TF_SIDE, {v});
}
FX_ON(X_HPMAX_NEXT, H_ENTER) { const int v = t.a[0]; del_fx(b, me, t); add_hpmax(b, me, -frac(b, me, v, 100)); }
}  // namespace seer
