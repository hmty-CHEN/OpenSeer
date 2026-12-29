
#include "seer.h"
namespace seer {
static inline bool low(B& b, int me, int den) { return hp_below(b, me, 1, den); }
static inline void all_x2(B& b, int me, int n, bool dbl) { boost_all(b, me, dbl ? n * 2 : n); }          // “全属性+n，…时强化效果翻倍”

// ───── 积木 ─────
FX_ON(4001, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) b.cx.fx_off = 1; }
FX_ON(4002, H_MASK) { if (b.ev == opp(me)) b.mk_lock[opp(me)] = 1; }
FX_ON(4003, H_PRIO) { b.prio[me] += t.a[0]; }
FX_ON(4004, H_PRIO) { b.prio[opp(me)] -= t.a[0]; }
FX_ON(4005, H_OPP_ENTER) { Timed c = t; del_fx(b, me, t); drain_pct(b, me, 1, c.a[0]); }
FX_ON(4010, H_VALID) { if (b.cx.atk == me && b.cx.cat != ATTR && !b.cx.invalid) { invalid_skill(b); use_cnt(b, me, t); } }
FX_ON(4011, H_VALID) { if (b.cx.atk == me && b.cx.cat == ATTR && !b.cx.invalid) { invalid_skill(b); use_cnt(b, me, t); } }
FX_ON(4012, H_VALID) { if (b.cx.atk == me && !b.cx.invalid) { invalid_skill(b); use_cnt(b, me, t); } }

// ───── 先制 ─────
FX_USE(843) { next_fx(b, me, 843, a[0], {a[1]}); }
FX_ON(843, H_PRIO) { b.prio[me] += t.a[0]; }
FX_USE(499) { if (!acted_first(b, me)) next_fx(b, me, BK_PRIO, 1, {a[0]}, 499); }
FX_USE(619) { next_fx(b, me, BK_FOE_PRIO, a[0], {a[1]}, 619); }
FX_WHILE(881, H_PRIO) { if (has_down(b, me)) b.prio[me] += 3; }
FX_WHILE(668, H_PRIO) { if (has_up(b, opp(me))) b.prio[me] += 1; }
FX_WHILE(1002, H_PRIO) { if (any_st(b, opp(me))) b.prio[me] += 1; }
FX_WHILE(1484, H_PRIO) { if (low(b, me, 2)) b.prio[me] += 1; }
FX_USE(1218) { kill_fx(b, me, 1218, {a[0], a[1]}); }
FX_ON(1218, H_NOT_KILL) { next_fx(b, me, BK_PRIO, t.a[0], {t.a[1]}, 1218); }

// ───── 免疫、弹控、免断 ─────
FX_USE(191) { react_fx(b, me, 191, a[0]); }
FX_ON(191, H_ST_TRY) { b.st.reflect = 1; }
FX_USE(48) { react_fx(b, me, 48, a[0]); }
FX_ON(48, H_ST_TRY) { b.st.immune = 1; }
FX_USE(47) { react_fx(b, me, 47, a[0]); }
FX_ON(47, H_DROP_TRY) { b.deny = 1; }
FX_USE(1440) { count_fx(b, me, 1440, a[0]); }
FX_ON(1440, H_ST_TRY) { b.st.immune = 1; use_cnt(b, me, t); }                                              // 次数免控每次“受到”都消耗（05 §3）
FX_ON(928, H_ST_TRY) { b.st.immune = 1; use_cnt(b, me, t); }
FX_USE(2059) { count_fx(b, me, 2059, a[0], {a[1]}); }
FX_ON(2059, H_ST_TRY) { b.st.immune = 1; int v = t.a[0]; use_cnt(b, me, t); drain_fix(b, me, v); }
FX_USE(821) { react_fx(b, me, 821, a[0]); }
FX_ON(821, H_DISPEL_TRY) { b.deny = 1; }
FX_USE(1683) { react_fx(b, me, 1683, a[0]); }
FX_ON(1683, H_UPLOSS_TRY) { if (b.ev2 != 2) b.deny = 1; }               // 反转属于附加能力下降（术语表 316），只能被“免疫能力下降”挡
FX_USE(1684) { bind_fx(b, me, 1684, a[0]); }
FX_ON(1684, H_DOWNLOSS_TRY) { if (b.sg_tgt == opp(me)) b.deny = 1; }
FX_USE(1475) { react_fx(b, me, 1475, a[0], {a[1]}); }
FX_ON(1475, H_PINK_IN) { b.pk.amt -= b.pk.amt * std::min<int>(100, t.a[0]) / 100; }
void imm_atk_n(B& b, int me, int n) { count_fx(b, me, 570, n, {P(b, me).id >= 4834}); }       // 重装·派鲁基达（4834）及以后的精灵：被对手无视时也消耗次数，之前的保留（opus1272836909956071431）
FX_USE(570) { imm_atk_n(b, me, a[0]); }
FX_ON(570, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid && (imm_attack(b) || t.a[0])) use_cnt(b, me, t); }

// ───── 封技能 ─────
FX_USE(478) { react_fx(b, me, 478, a[0]); }
FX_ON(478, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) invalid_skill(b); }
FX_ON(4009, H_VALID) { if (b.cx.atk == opp(me) && !b.cx.invalid && (!t.a[0] || b.cx.cat == ATTR)) { invalid_skill(b); use_cnt(b, me, t); } }
FX_USE(936) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) react_fx(b, me, 478, a[2]); }
FX_USE(1128) { kill_fx(b, me, 1128, {a[0]}); }
FX_ON(1128, H_KILL) { add_fx(b, opp(me), BK_SEAL_ATK, -1, t.a[0], TF_SIDE); }
FX_USE(1165) { bind_fx(b, me, 1165, a[0], {a[1]}); }
FX_ON(1165, H_AFTER) { if (foe_atk(b, me)) { const int n = t.a[0]; del_fx(b, me, t); bind_next(b, me, BK_ATTR_FX_OFF, n, {}, 1165); } }
FX_USE(1077) { react_fx(b, me, 1077, a[0], {a[1], a[2]}); }
FX_ON(1077, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[0]) != INF_OK) bind_next(b, me, BK_ATTR_FX_OFF, t.a[1], {}, 1077); }   // 04[43]
FX_USE(1188) { react_fx(b, me, 1188, a[0], {a[1], a[2]}); }
FX_ON(1188, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[0]) != INF_OK) drain_pct(b, me, 1, t.a[1]); }
FX_USE(1322) { react_fx(b, me, 1322, a[0], {a[1], a[2], a[3]}); }
FX_ON(1322, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) drop_all(b, me, opp(me), t.a[2]); }
FX_USE(1235) { react_fx(b, me, 1235, a[0], {a[1], a[2]}); }
FX_ON(1235, H_HIT) { if (!foe_atk(b, me)) return; bool y = chance(b, t.a[0]); if (y) b.cx.dodge = 1; if (!y || b.cx.must_hit) pp_zero_rand(b, me, opp(me), t.a[1]); }   // 02[63]：附加的必中使补偿必定生效，技能自带必中不会
FX_USE(2351) { kill_fx(b, me, 2351, {a[0], a[1]}); }
FX_ON(2351, H_KILL, H_NOT_KILL) { if (h == H_NOT_KILL && !drop_all(b, me, opp(me), t.a[0])) bind_fx(b, me, BK_NO_SWITCH, t.a[1]); }

// ───── 消除回合类效果 ─────
FX_USE(180) { dispel(b, me, opp(me)); }
FX_USE(797) { if (dispel(b, me, opp(me))) bind_fx(b, me, 679, a[0]); }
FX_USE(679) { bind_fx(b, me, 679, a[0]); }
FX_ON(679, H_HEAL_IN) { if (b.hl_tgt == opp(me) && b.acting == opp(me) && b.cx.on) b.heal_block = 1; }   // 对手自己的出手流程内，所有回血都封（官方名词解释 405；作者 2024-08-13：帝君的魂印回血可以封，流程以外的封不到）
FX_USE(889) { if (dispel(b, me, opp(me))) inflict(b, me, opp(me), a[0]); }
FX_USE(928) { if (dispel(b, me, opp(me))) add_fx(b, me, 928, -1, a[0], TF_SIDE); }
FX_USE(781) { if (dispel(b, me, opp(me))) react_fx(b, me, 478, a[0]); }
FX_USE(942) { if (dispel(b, me, opp(me))) drain_pct(b, me, 1, a[0]); }
FX_USE(945) { if (dispel(b, me, opp(me))) heal_frac(b, me, 1, 1); }
FX_USE(1114) { if (dispel(b, me, opp(me))) pp_zero_rand(b, me, opp(me), a[0]); }

FX_USE(1297) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[0]) != INF_OK) drain_pct(b, me, 1, a[1]); }
FX_USE(1959) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) dmg_up(b, 100); }
FX_USE(1808) { if (has_round_fx(b, opp(me))) { b.cx.up0 += a[0]; dispel(b, me, opp(me)); } }
FX_USE(1962) { kill_fx(b, me, 1962); }
FX_ON(1962, H_NOT_KILL) { dispel(b, me, opp(me)); }

// ───── 能力等级：消强、吸强、反转 ─────
FX_USE(3) { clear_down(b, me); }
FX_USE(33) { clear_up(b, me, opp(me)); }
FX_USE(636) { if (a[0] == 0 ? clear_up(b, me, opp(me)) : clear_down(b, me)) inflict(b, me, opp(me), a[1]); }
FX_USE(1217) { if (clear_up(b, me, opp(me))) seal_atk(b, opp(me), a[0]); }
FX_USE(985) { if (steal_up(b, me, opp(me))) next_fx(b, me, 478, a[0]); }
FX_USE(1044) { if (steal_up(b, me, opp(me))) next_fx(b, me, 1044, a[0]); }
FX_ON(1044, H_UP) { if (my_atk(b, me)) dmg_up(b, 100); }
FX_USE(1207) { i8 u[6]; memcpy(u, P(b, opp(me)).stage, 6); if (!steal_up(b, me, opp(me))) return; for (int i = 0; i < 6; i++) if (u[i] > 0) boost(b, me, i, u[i]); next_fx(b, me, BK_FOE_PRIO, a[0], {a[1]}, 1207); }
FX_USE(1061) { i8 u[6]; memcpy(u, P(b, opp(me)).stage, 6); if (reverse_up(b, me, opp(me))) { for (int i = 0; i < 6; i++) if (u[i] > 0) boost(b, me, i, u[i]); } else clear_up(b, me, opp(me)); }
FX_USE(1164) { if (!reverse_up(b, me, opp(me))) { clear_up(b, me, opp(me)); dispel(b, me, opp(me)); } }
FX_USE(1347) { if (reverse_up(b, me, opp(me))) inflict(b, me, opp(me), a[0]); else clear_up(b, me, opp(me)); }
FX_USE(710) { if (clear_down(b, me)) react_fx(b, me, 47, a[0]); }
FX_USE(1115) { if (clear_down(b, me)) seal_atk(b, opp(me), a[0]); }
FX_USE(1700) { if (clear_down(b, me)) count_fx(b, me, 1440, a[0]); }
FX_USE(733) { if (reverse_down(b, me)) inflict(b, me, opp(me), a[0]); }
FX_USE(907) { if (reverse_down(b, me)) pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(1056) { if (reverse_down(b, me)) react_fx(b, me, 478, a[0]); }
FX_USE(1208) { if (reverse_down(b, me)) seal_atk(b, opp(me), a[0]); }
FX_USE(1221) { if (reverse_down(b, me)) count_fx(b, me, 1440, a[0]); }
FX_USE(1232) { i8 u[6]; memcpy(u, P(b, me).stage, 6); if (reverse_down(b, me)) for (int i = 0; i < 6; i++) if (u[i] < 0) drop(b, me, opp(me), i, -u[i]); }
FX_USE(1524) { bool ok = false; for (int i = 0; i < 6; i++) { int v = P(b, me).stage[i]; if (v < 0) ok |= drop(b, me, opp(me), i, -v) > 0; } clear_down(b, me); if (ok) heal_frac(b, me, 1, 1); }

// ───── 强化 ─────
FX_USE(585) { for (int i = 0; i < 6 && i < n; i++) { if (a[i] > 0) boost(b, me, i, a[i]); } }
FX_USE(433) { turns_fx(b, me, 433, a[0], {a[1], a[2], a[3], a[4], a[5], a[6]}); }
FX_ON(433, H_DMG_PRE) { if (b.cx.atk == me) for (int i = 0; i < 6; i++) boost(b, me, i, t.a[i]); }
FX_USE(885) { all_x2(b, me, a[0], P(b, me).hp > P(b, opp(me)).hp); }
FX_USE(946) { all_x2(b, me, a[0], P(b, me).hp < P(b, opp(me)).hp); }
FX_USE(893) { all_x2(b, me, a[0], full_hp(b, me)); }
FX_USE(962) { all_x2(b, me, a[0], !has_up(b, me)); }
FX_USE(993) { all_x2(b, me, a[0], has_st(b, opp(me), a[1])); }
FX_USE(1001) { all_x2(b, me, a[0], any_st(b, opp(me))); }
FX_USE(1014) { all_x2(b, me, a[0], hp_above(b, me, 1, a[1])); }
FX_USE(1669) { all_x2(b, me, a[0], chance(b, n_alive(b, me) * a[1])); }
FX_USE(849) { turns_fx(b, me, 849, a[0], {a[1]}); }
FX_ON(849, H_DMG_PRE) { if (b.cx.atk != me) return; int ix[6] = {0, 1, 2, 3, 4, 5}; for (int k = 0; k < t.a[0] && k < 6; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); if (drop(b, me, opp(me), ix[k], 1)) boost(b, me, ix[k], 1); } }

// ───── 恢复、吸取、附加伤害（回合类在伤害前结算，03[106]～[111]） ─────
FX_USE(43) { heal_frac(b, me, 1, a[0]); }
// “恢复 1/n 并造成等量百分比伤害”（技能月亮）：回满时溢出的不算；被禁疗、减疗时自己少回，伤害不变

void heal_hit(B& b, int me, i32 v) {
  const Pet& p = P(b, me); const i32 n = p.hp > 0 ? std::min<i32>(v, p.hpmax - p.hp) : 0;
  heal(b, me, v); if (n > 0) pct_dmg(b, me, opp(me), n);
}
FX_USE(1005) { heal_hit(b, me, frac(b, me, 1, a[0])); }
FX_USE(1239) { const bool l = low(b, me, a[1]); const int got = heal_frac(b, me, 1, a[0]); if (l && got > 0) pct_dmg(b, me, opp(me), got); }   // 实际恢复量类月亮（opus936805394643157064）
FX_USE(852) { int k = low(b, me, a[1]) ? 2 : 1, v = frac(b, me, a[0], 100) * k; pct_dmg(b, me, opp(me), v); heal(b, me, v); }
FX_USE(894) { drain_fix(b, me, a[0] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1)); }
FX_USE(1241) { drain_fix(b, me, a[0] * (low(b, me, a[1]) ? 2 : 1)); }
FX_USE(837) { drain_fix(b, me, used_pct(b, me, a[0], a[1], a[2])); }
FX_USE(1163) { pct_dmg(b, me, opp(me), (panel_val(b, me, SPA) + panel_val(b, me, SPEED)) * used_pct(b, me, a[0], a[1], a[2]) / 100); }
FX_USE(906) { pct_max(b, me, opp(me), used_pct(b, me, a[0], a[1], a[2]), 100); }
FX_USE(1047) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) drain_pct(b, me, 1, a[2]); }
FX_USE(2533) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pp_add_all(b, me, a[2]); }
FX_USE(28) { pct_max(b, me, opp(me), 1, a[0]); }
FX_USE(29) { fix_dmg(b, me, opp(me), a[0]); }
FX_USE(57) { turns_fx(b, me, 57, a[0], {a[1]}); }
FX_ON(57, H_DMG_PRE) { if (b.cx.atk == me) heal_frac(b, me, 1, t.a[0]); }
FX_USE(532) { turns_fx(b, me, 532, a[0], {a[1]}); }
FX_ON(532, H_DMG_PRE) { if (b.cx.atk == me) heal_hit(b, me, frac(b, me, 1, t.a[0])); }
FX_USE(1065) { turns_fx(b, me, 1065, a[0], {a[1], a[2]}); }
FX_ON(1065, H_DMG_PRE) { if (b.cx.atk == me) heal_hit(b, me, frac(b, me, 1, t.a[0]) * (low(b, me, t.a[1]) ? 2 : 1)); }
FX_USE(597) {
  turns_fx(b, me, 597, a[0], {a[1]});

  for (int i = 0; i < b.cx.sk->ne; i++) if (const int e = EU[b.cx.sk->e0 + i].eid; e == 532 || e == 971) {
    Timed *x = find_fx(b, me, e), *d = find_fx(b, me, 597);
    if (x && d && x < d) std::swap(*x, *d);
  }
}
FX_ON(597, H_DMG_PRE) { if (b.cx.atk == me) drain_pct(b, me, 1, t.a[0]); }
FX_USE(971) { turns_fx(b, me, 971, a[0], {a[1], a[2]}); }
FX_ON(971, H_DMG_PRE) { if (b.cx.atk == me) drain_pct(b, me, low(b, me, t.a[1]) ? 2 : 1, t.a[0]); }
FX_USE(1647) { turns_fx(b, me, 1647, a[0], {a[1], a[2], a[3]}); }
FX_ON(1647, H_DMG_PRE) { if (b.cx.atk == me) { int d = drain_pct(b, me, low(b, me, t.a[1]) ? 2 : 1, t.a[0]); if (d <= 0 && b.pk.immune) true_dmg(b, me, opp(me), t.a[2]); } }
FX_USE(1892) { turns_fx(b, me, 1892, a[0], {a[1], a[2], a[3]}); }
FX_ON(1892, H_DMG_PRE) { if (b.cx.atk == me) { drain_fix(b, me, t.a[0] * (low(b, me, t.a[1]) ? 2 : 1)); if (b.pk_miss()) true_dmg(b, me, opp(me), t.a[2]); } }
FX_USE(1303) { turns_fx(b, me, 1303, 4); }
FX_ON(1303, H_DMG_PRE) { if (b.cx.atk != me) return; bool f = full_hp(b, me); drain_pct(b, me, low(b, me, 2) ? 2 : 1, 3); if (f) for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, 100); }
FX_USE(1027) { turns_fx(b, me, 1027, a[0], {a[1]}); }
FX_ON(1027, H_DMG_PRE) { if (b.cx.atk == me && !has_up(b, me)) fix_dmg(b, me, opp(me), t.a[0]); }
FX_USE(1154) { turns_fx(b, me, 1154, a[0], {a[1], a[2]}); }
FX_ON(1154, H_DMG_PRE) { if (b.cx.atk != me) return; int k = P(b, me).hp < P(b, opp(me)).hp ? 2 : 1; if (t.a[1] == 0) fix_dmg(b, me, opp(me), t.a[0] * k); else pct_max(b, me, opp(me), t.a[0] * k, 100); }
FX_USE(1531) { turns_fx(b, me, 1531, a[0], {a[1], a[2]}); }
FX_ON(1531, H_AFTER) { if (b.cx.atk != me) return; if (t.a[1] == 0) { fix_dmg(b, me, opp(me), t.a[0]); if (b.pk_miss()) true_dmg(b, me, opp(me), t.a[0]); } else true_dmg(b, me, opp(me), frac(b, opp(me), t.a[0], 100)); }   // 04[121]
FX_USE(927) { turns_fx(b, me, 927, a[0], {a[1], a[2]}); }
FX_ON(927, H_USE_END) { if (b.cx.atk != me) return; bool l = low(b, me, t.a[1]); int v = frac(b, me, 1, t.a[0]); heal(b, me, v, true); if (l) pct_dmg(b, me, opp(me), v); }   // 04[167]
FX_USE(1236) { react_fx(b, me, 1236, a[0], {a[1]}); }
FX_ON(1236, H_DMG_PRE) { if (foe_atk(b, me)) pct_max(b, me, opp(me), 1, t.a[0]); }                         // 03[96]
FX_WHILE(1088, H_AFTER) { if (fx_ok(b) && b.cx.dealt > a[0]) drain_pct(b, me, 1, a[1]); }                 // 04[93]
FX_USE(833) { add_fx(b, me, 833, 1, -1, TF_ROUND, {a[0]}); }
FX_ON(833, H_POST) { if (P(b, opp(me)).hp <= 0) return; const u8 pr = b.protect; b.protect = 1; drain_pct(b, me, 1, t.a[0]); b.protect = pr; }   // 未击败类：打不死人，致死留 1（opus 2024-05-10、cv40778673）                             // 05[3]
FX_USE(840) { kill_fx(b, me, 840, {a[0]}); }
FX_ON(840, H_KILL) { add_fx(b, me, BK_KILL_ENTER_DRAIN, -1, 1, TF_SIDE, {t.a[0]}); }
FX_USE(1156) { kill_fx(b, me, 1156); }
FX_ON(1156, H_KILL) { heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); }

// ───── PP ─────
FX_WHILE(1285, H_USE_END) { if (fx_ok(b) && P(b, opp(me)).hp > 0) pp_sub_all(b, opp(me), a[0]); }
FX_USE(1222) { if (acted_first(b, me)) pp_zero_rand(b, me, opp(me), a[0]); }

// ───── 无视类（命中前，不受封效果影响，08 §3） ─────
FX_WHILE(699, H_PRE) { b.cx.ign_imm = 1; }
FX_WHILE(697, H_PRE) { b.cx.ign_cap = 1; }
FX_WHILE(1568, H_PRE) { b.cx.ign_shield = 1; }
FX_WHILE(1767, H_PRE) { b.inv_up[opp(me)] |= 1 << DEF | 1 << SPD; }
FX_WHILE(1874, H_PRE) { b.inv_dn[me] |= 1 << ATK | 1 << SPA; }
FX_WHILE(760, H_POWER) { if (b.cx.atk == me && b.cx.eff < 1.f) b.cx.eff = 1.f; }
FX_USE(486) { next_fx(b, me, 486, a[0]); }
FX_ON(486, H_SPEED, H_PRE) { if (h == H_SPEED ? b.s[me].chose : b.cx.atk == me) b.ign_up[opp(me)] = 63; }
FX_USE(1926) { count_fx(b, me, 1926, a[0]); }
FX_ON(1926, H_PRE, H_AFTER) { if (my_atk(b, me)) { if (h == H_PRE) b.cx.ign_imm = 1; else use_cnt(b, me, t); } }
FX_USE(1304) { next_fx(b, me, 1304, a[0], {a[1]}); }
FX_ON(1304, H_POWER) { if (my_atk(b, me)) b.cx.def_cut += t.a[0]; }
FX_USE(886) { count_fx(b, me, 886, 1, {a[0]}); }
FX_ON(886, H_POWER, H_AFTER) { if (my_atk(b, me)) { if (h == H_POWER) b.cx.def_cut += t.a[0]; else if (b.cx.slot >= 0) use_cnt(b, me, t); } }

// ───── 威力、致命、增伤、减伤 ─────
FX_WHILE(882, H_POWER) { b.cx.varied = 1; int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0; b.cx.power += a[0] * k; }
FX_WHILE(925, H_POWER) { if (full_hp(b, me)) b.cx.power = b.cx.power * (100 + a[0]) / 100; }
FX_WHILE(696, H_POWER) { b.cx.crit_add += used_pct(b, me, a[0], a[1], a[2]); }
FX_USE(58) { next_fx(b, me, 58, a[0]); }
FX_ON(58, H_POWER) { if (my_atk(b, me)) b.cx.must_crit = 1; }
FX_USE(681) { next_fx(b, me, 681, a[0]); }
FX_ON(681, H_PRE, H_POWER) { if (my_atk(b, me)) b.cx.must_hit = b.cx.must_crit = 1; }
FX_USE(693) { next_fx(b, me, 693, a[0], {a[1]}); }
FX_ON(693, H_UP) { if (my_atk(b, me)) dmg_up(b, t.a[0]); }                                                // 03[165]
FX_USE(776) { next_fx(b, me, 776, a[0]); }
FX_ON(776, H_UP) { if (my_atk(b, me)) dmg_up(b, 100); }                                                   // 03[166]
FX_WHILE(795, H_UP) { if (fx_ok(b)) dmg_up(b, std::min<int>(a[1], a[0] * P(b, me).used[b.cx.slot < 0 ? 0 : b.cx.slot])); }   // used 已含本次
FX_WHILE(842, H_UP) { if (fx_ok(b) && has_up(b, me)) dmg_up(b, a[0]); }
FX_WHILE(1048, H_UP) { if (fx_ok(b) && any_st(b, opp(me))) dmg_up(b, a[0]); }
FX_USE(921) { if (chance(b, a[0])) dmg_up(b, (a[1] - 1) * 100); else react_fx(b, me, 478, a[2]); }
FX_USE(1129) { if (chance(b, a[0] * (has_up(b, me) ? 2 : 1))) dmg_up(b, (a[1] - 1) * 100); }
FX_WHILE(811, H_AFTER) { if (fx_ok(b) && b.cx.dealt > 0) count_fx(b, me, 811, 1, {b.cx.dealt}); }
FX_ON(811, H_CUT) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.dmg -= t.a[0]; use_cnt(b, me, t); } }     // 03[184]：红伤高于 0 才消耗
FX_USE(816) { count_fx(b, me, 816, a[0]); }
FX_ON(816, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { int v = b.cx.dmg; block_dmg(b); use_cnt(b, me, t); if (Timed* q = find_fx(b, me, 4901)) use_cnt(b, me, *q); true_dmg(b, me, opp(me), v); } }   // 03[307]
FX_USE(1337) { if (!(P(b, me).hp > P(b, opp(me)).hp && inflict(b, me, opp(me), a[1], a[0]) == INF_OK)) dispel(b, me, opp(me)); }
FX_USE(1680) { if (!any_st(b, opp(me))) true_dmg(b, me, opp(me), a[0]); }
}  // namespace seer
