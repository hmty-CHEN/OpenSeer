// 可学普通技能用到的效果，编号 700 以上。时点依据 docs/机制/节点总表.tsv，注释里的 03[..] 为原表行号
#include "fx_g.h"
namespace seer {
static void stages(B& b, int me, int tgt, const i16* v) { for (int i = 0; i < 6; i++) if (v[i] > 0) boost(b, tgt, i, v[i]); else if (v[i] < 0) drop(b, me, tgt, i, -v[i]); }
static inline int used_now(B& b, int me) { return P(b, me).used[b.cx.slot < 0 ? 0 : b.cx.slot]; }

// ───── 先制、必先 ─────
FX_WHILE(714, H_PRIO) { if (has_up(b, opp(me))) b.prio[me] += a[0]; }
FX_USE(714) { clear_up(b, me, opp(me)); }
FX_WHILE(785, H_PRIO) { const SkillDef* s = chosen(b, me); const float e = s ? type_mul(s->type, P(b, opp(me)).type) : 0; if (e > 0 && e < 1.f) b.prio[me] += 2; }      // 微弱：小于 1 倍；0 倍是“无效”，不算
FX_WHILE(1174, H_PRIO) { if (has_up(b, me)) b.prio[me] += 2; }
FX_WHILE(1193, H_PRIO) { if (hp_below(b, me, 1, a[0])) b.prio[me] += a[1]; }
FX_WHILE(1491, H_PRIO) { if (foe_nemesis(b, me)) b.prio[me] += 1; }
FX_WHILE(1807, H_PRIO) { if (has_down(b, me)) b.prio[me] += 2; }
FX_WHILE(1634, H_FIRST) { if (P(b, me).hp < 250) must_first(b, me, 10); }                                   // 必先 10 级（02 §2）
FX_USE(1201) { if (!late(b) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) next_fx(b, me, BK_PRIO, a[2], {a[3]}, 1201); }

// ───── 威力、致命一击 ─────
FX_WHILE(810, H_POWER) { b.cx.power = (i16)std::max(1, b.cx.power - a[0] * used_now(b, me)); }
FX_WHILE(1444, H_POWER) { b.cx.power = (i16)(240 - 100 * P(b, me).hp / std::max<int>(1, P(b, me).hpmax)); }  // 240-100×体力比例（cv15673259）
FX_WHILE(1538, H_POWER) { const Pet& q = P(b, opp(me)); b.cx.atk_val = std::max<int>(q.st[ATK], q.st[SPA]); }   // 面板值，不受能力等级影响（rpid 296599713585）
FX_WHILE(1652, H_POWER) { b.cx.varied = 1; const Pet& p = P(b, me); b.cx.power = (i16)(b.cx.power + a[1] * ((p.hpmax - p.hp) * 100 / std::max<int>(1, p.hpmax) / std::max<int>(1, a[0]))); }
FX_WHILE(1685, H_POWER) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], any_st(b, opp(me)) ? a[2] : a[1]); }
FX_WHILE(1315, H_POWER) { b.cx.crit_add += a[0]; }
FX_WHILE(1429, H_POWER) { if (chance(b, 50)) b.cx.must_crit = 1; }
FX_USE(1429) { if (!b.cx.crit) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1204) { count_fx(b, me, 1204, a[0], {b.cx.cat == ATTR}); }
FX_ON(1204, H_POWER, H_USE_END) { if (my_atk(b, me)) { if (h == H_POWER) b.cx.must_crit = 1; else if (t.a[0]++) use_cnt(b, me, t); } }      // a0=0：由攻击技能给出，这次攻击自己不消耗
FX_USE(718) { react_fx(b, me, 718, a[0], {a[1]}); }
FX_ON(718, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) next_fx(b, me, 58, t.a[0]); }
FX_USE(1585) { react_fx(b, me, 1585, a[0], {a[1]}); }
FX_ON(1585, H_AFTER) { if (foe_atk(b, me)) next_fx(b, me, 58, t.a[0]); }
FX_WHILE(1748, H_AFTER) { if (fx_ok(b) && !b.cx.crit) next_fx(b, me, 58, a[0]); }

// ───── 造成的伤害 ─────
FX_WHILE(750, H_PRE) { if (!late(b)) b.cx.ign_cap = 1; }
FX_USE(790) { turns_fx(b, me, 790, a[0]); }
FX_ON(790, H_PRE) { if (my_atk(b, me)) b.cx.ign_cap = 1; }
FX_WHILE(890, H_UP) { if (fx_ok(b) && has_up(b, me)) dmg_up(b, 100); }
FX_WHILE(1178, H_UP) { if (fx_ok(b) && !has_up(b, me)) dmg_up(b, 100); }
FX_USE(1063) { const int f = P(b, opp(me)).id; for (int x : {3142, 3242, 3190, 3170, 3205}) if (f == x) b.cx.up0 += a[0]; }    // 王·战联：王·雷伊、王·盖亚、王·布莱克、王·卡修斯、王·缪斯
FX_ON(X_UPN, H_UP, H_USE_END) { if (my_atk(b, me)) { if (h == H_UP) { if (t.a[1]) dmg_up(b, t.a[0]); } else if (t.a[1]++) use_cnt(b, me, t); } }
FX_USE(1037) { if (clear_up(b, me, opp(me))) count_fx(b, me, X_UPN, a[0], {a[1], b.cx.cat == ATTR}); }
FX_USE(1176) { if (chance(b, a[0])) dmg_up(b, (a[1] - 1) * 100); else fix_dmg(b, me, opp(me), a[2]); }
FX_USE(1328) { if (chance(b, used_pct(b, me, a[0], a[2], a[3]))) dmg_up(b, (a[1] - 1) * 100); }
FX_USE(1701) { if (chance(b, a[0] * (late(b) ? 2 : 1))) dmg_up(b, 100); }
FX_USE(1581) { if (hp_below(b, opp(me), 1, a[0])) b.cx.up0 += a[1]; }
FX_USE(1673) { if (!(chance(b, a[0]) && kill(b, me, opp(me)))) b.cx.v[3] = a[1]; }                           // 03[177]、03[294]
FX_WHILE(1673, H_FLOOR) { if (fx_ok(b)) b.cx.floor = std::max<i32>(b.cx.floor, b.cx.v[3]); }
FX_USE(1318) { if (!(chance(b, a[0]) && kill(b, me, opp(me)))) drop_all(b, me, opp(me), a[1]); }
FX_WHILE(929, H_CAP, H_AFTER) { if (!fx_ok(b)) return; if (h == H_CAP) b.cx.dmg = b.s[me].atk_taken * a[0]; else if (b.cx.dealt > 0) heal(b, me, b.cx.dealt, true); }      // 同 34

// ───── 附加伤害 ─────
FX_USE(744) { if (P(b, me).hp > P(b, opp(me)).hp) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(751) { pct_dmg(b, me, opp(me), P(b, opp(me)).hp * a[0] / 100); }
FX_USE(808) { int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0; if (k) fix_dmg(b, me, opp(me), a[0] * k); }
FX_USE(814) { if (!late(b)) pct_dmg(b, me, opp(me), (panel_val(b, me, DEF) + panel_val(b, me, SPD)) * a[0] / 100); }
FX_USE(818) { const Side& s = b.s[me]; const i32 v = s.atk_taken + s.pink_taken + s.true_taken; if (v > 0) pct_dmg(b, me, opp(me), v); }
FX_ON(X_FIXNEXT, H_AFTER) { if (b.cx.atk == me) { const int v = t.a[0]; use_cnt(b, me, t); fix_dmg(b, me, opp(me), v); } }
FX_USE(838) { kill_fx(b, me, 838, {a[0]}); }
FX_ON(838, H_NOT_KILL) { add_fx(b, me, X_FIXNEXT, -1, 1, TF_FOE, {t.a[0]}, 838); }                                      // 04[7]：己方精灵下次使用技能后
FX_USE(932) { if (!late(b)) pct_dmg(b, me, opp(me), panel_val(b, me, ATK) * a[0] / 100); }
FX_USE(996) { if (hp_above(b, me, 1, a[0])) pct_dmg(b, me, opp(me), P(b, me).hp * a[1] / 100); }
FX_USE(1046) { if (!any_st(b, opp(me))) pct_max(b, me, opp(me), 1, a[0]); }
FX_USE(1072) { pct_dmg(b, me, opp(me), P(b, me).hp * std::min<int>(a[2], a[0] + a[1] * run_len(b, me)) / 100); }
FX_USE(1272) { if (b.s[me].shield > 0) fix_dmg(b, me, opp(me), b.s[me].shield); }
FX_USE(1282) { fix_dmg(b, me, opp(me), a[0]); }
FX_MISS(1282) { if (!b.cx.hit) give_all(b, me); }                                                      // 命中了只是效果失效的不算未命中（下同）
FX_USE(1313) { fix_dmg(b, me, opp(me), a[0]); }
FX_MISS(1313) { if (b.cx.hit) return; give_all(b, me); count_fx(b, opp(me), BK_SEAL_ANY, 1); }                                                 // “同时”接在未命中之后
FX_USE(1480) { fix_dmg(b, me, opp(me), used_pct(b, me, a[0], a[1], a[2])); }
FX_USE(1528) { true_dmg(b, me, opp(me), a[0]); }
FX_WHILE(1553, H_AFTER) { if (fx_ok(b) && b.cx.dealt > 0 && hp_above(b, me, 1, a[0])) pct_dmg(b, me, opp(me), b.cx.dealt * a[1] / 100); }      // 04[97]
FX_USE(1563) { const bool all = P(b, me).hp < a[2]; if (all) give_all(b, me); else cost_hp(b, me, a[0]); fix_dmg(b, me, opp(me), a[1] * (all ? 2 : 1)); }
FX_USE(1574) { pct_dmg(b, me, opp(me), (panel_val(b, me, ATK) + panel_val(b, me, SPEED)) * used_pct(b, me, a[0], a[1], a[2]) / 100); }
FX_USE(1653) { const Pet& q = P(b, opp(me)); fix_dmg(b, me, opp(me), a[1] * (q.hp * 100 / std::max<int>(1, q.hpmax) / std::max<int>(1, a[0]))); }
FX_USE(1720) { const int v = b.s[opp(me)].shield; if (v > 0) true_dmg(b, me, opp(me), v * a[0] / 100); }
FX_USE(1185) { const i32 v = P(b, me).hp / std::max<int>(1, a[0]); if (v > 0) { cost_hp(b, me, v); pct_dmg(b, me, opp(me), v); } }
FX_USE(1324) { const i32 v = P(b, me).hpmax; give_all(b, me); pct_dmg(b, me, opp(me), v); bind_fx(b, me, E_NO_SELF_HEAL, 3); }
FX_USE(1908) { if (chance(b, a[0])) pct_max(b, me, me, 1, a[1]); else pct_dmg(b, me, opp(me), frac(b, me, 1, a[3])); }
FX_USE(764) { react_fx(b, me, 764, a[0], {a[1]}); }
FX_ON(764, H_AFTER) { if (foe_atk(b, me)) pct_max(b, me, opp(me), 1, t.a[0]); }                             // 04[133]
FX_USE(1142) { add_fx(b, me, 1142, 1, -1, 0, {a[0], a[1]}); }
FX_ON(1142, H_NEW_END) { const i32 v = P(b, me).hp - t.a[0]; if (v > 0) { lose_hp(b, me, v, me, K_COST); pct_dmg(b, me, opp(me), v * t.a[1] / 100); } }      // 05[87]
FX_USE(1007) { turns_fx(b, me, 1007, a[0], {a[1], a[2], a[3]}); }
FX_ON(1007, H_AFTER) { if (my_atk(b, me) && b.cx.hit && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) drop_all(b, me, opp(me), t.a[2]); }
FX_USE(1028) { turns_fx(b, me, 1028, a[0], {a[1], a[2], a[3], a[4], a[5], a[6], a[7]}); }
FX_ON(1028, H_AFTER) {                                                                                      // 04[24]：命中则
  if (b.cx.atk != me || !b.cx.hit) return;
  int k = 0; for (int i = 0; i < 6; i++) if (t.a[i] < 0) k += drop(b, me, opp(me), i, -t.a[i]);
  if (!k) pct_max(b, me, opp(me), 1, t.a[6]);
}

// ───── 恢复、吸取 ─────
FX_USE(704) { if (P(b, me).hp < a[1]) heal_frac(b, me, 1, 1); else heal(b, me, a[0]); }
FX_USE(708) { heal(b, me, a[0] * (hp_below(b, me, 1, a[1]) ? 2 : 1)); }
FX_USE(724) { react_fx(b, me, 724, a[0], {a[1], a[2]}); }
FX_ON(724, H_AFTER) { if (foe_atk(b, me) && b.cx.hit && chance(b, t.a[0])) heal_frac(b, me, 1, t.a[1]); }   // 04[27]
FX_USE(734) { if (!has_up(b, opp(me)) && !has_down(b, opp(me))) heal(b, me, a[0]); }
FX_USE(746) { bind_fx(b, me, 746, a[0], {a[1]}); }
FX_ON(746, H_HEAL_IN) { if (b.hl_tgt == opp(me) && !b.heal_block) { const Pet& q = P(b, opp(me)); const i32 v = std::min<i32>(b.heal_amt, q.hpmax - q.hp); if (v > 0) heal(b, me, v * t.a[0] / 5); } }
FX_USE(1015) { if (P(b, me).hp < P(b, opp(me)).hp) heal_frac(b, me, 1, a[0]); }
FX_USE(1025) { if (steal_up(b, me, opp(me))) heal_frac(b, me, 1, a[0]); }
FX_USE(1039) { turns_fx(b, me, 1039, a[0], {a[1], a[2]}); }
FX_ON(1039, H_DMG_PRE) { if (b.cx.atk == me) heal_frac(b, me, 1, hp_below(b, me, 1, t.a[1]) ? 1 : t.a[0]); }
FX_USE(1148) { drain_fix(b, me, rnd(b, a[0], a[1])); }
FX_USE(1362) { if (!late(b)) drain_fix(b, me, a[0]); }
FX_USE(1723) { int z = 0; const Pet& q = P(b, opp(me)); for (int i = 0; i < 5; i++) z += q.sk[i] && q.pp[i] <= 0; drain_fix(b, me, a[0] + (z >= a[1] ? a[2] : 0)); }
FX_USE(1925) { drain_pct(b, me, 1, a[0]); }
FX_USE(705) { Pet &x = P(b, me), &y = P(b, opp(me)); if (x.hp <= 0 || y.hp <= 0 || hp_guard(b, opp(me))) return; const i16 h = x.hp; x.hp = std::min(y.hp, x.hpmax); y.hp = std::min(h, y.hpmax); TR("    互换体力：[%d] %d，[%d] %d", me, x.hp, opp(me), y.hp); }
FX_USE(1463) { if (!late(b)) add_fx(b, me, 1463, 1, -1, 0); }
FX_ON(1463, H_DEATH) { if (P(b, me).hp > 0) return; del_fx(b, me, t); revive(b, me, P(b, me).hpmax, false); cure(b, me); clear_down(b, me); }  // 04[200]

// ───── 能力等级 ─────
FX_USE(706) { send_down(b, me, a[0]); }
FX_USE(712) { bind_fx(b, me, 712, a[0], {a[1], a[2], a[3], a[4], a[5], a[6]}); }                           // 近似：能力值按 0 点算（公式里取 1）
FX_ON(712, H_POWER, H_SPEED) {
  const int o = opp(me); if (h == H_SPEED) { if (t.a[SPEED]) b.spd[o] -= stat_val(b, o, SPEED); return; }
  if (b.cx.atk == o) { if (t.a[b.cx.cat == PHY ? ATK : SPA]) b.cx.atk_val = 1; } else if (t.a[b.cx.cat == PHY ? DEF : SPD]) b.cx.def_val = 1;
}
FX_USE(727) { if (late(b)) { memcpy(P(b, me).stage, b.s[me].snap.stage, 6); TR("    [%d] 能力等级返回到上回合结束时", me); } }
FX_USE(765) { add_fx(b, me, 765, a[0], -1, TF_ROUND | TF_FOE); }                                      // 当回合末就消一次，后出手不延长；最后一次在扣到 0 时消
FX_ON(765, H_TURN_END, H_EXPIRE) { clear_up(b, me, opp(me)); }                                                        // 05[90]：每回合扣减点后消强，不是实时阻止
FX_USE(896) { i8 u[6]; memcpy(u, P(b, me).stage, 6); if (reverse_down(b, me)) for (int i = 0; i < 6; i++) if (u[i] < 0) boost(b, me, i, -u[i]); }
FX_USE(1009) { if (clear_up(b, me, opp(me))) drop_all(b, me, opp(me), a[0]); }
FX_WHILE(1113, H_AFTER) { if (fx_ok(b)) clear_up(b, me, me); }
FX_USE(1130) { drop_all(b, me, opp(me), a[0] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1)); }
FX_USE(1134) { if (!send_down(b, me, 1)) boost_all(b, me, a[0]); }
FX_USE(1191) { drop_all(b, me, me, a[0]); }
FX_USE(1260) { if (send_down(b, me, 2)) react_fx(b, me, E_IMM_DROP, a[0]); }
FX_USE(1346) { turns_fx(b, me, 1346, a[0], {a[1], a[2], a[3]}); }
FX_ON(1346, H_DMG_PRE) { if (b.cx.atk == me && !(chance(b, t.a[0]) && boost_all(b, me, t.a[1]))) drop_all(b, me, opp(me), t.a[2]); }
FX_USE(1352) { if (clear_down(b, me)) boost_all(b, me, a[0]); }
FX_USE(1476) { drop_all(b, me, opp(me), a[0] * (hp_below(b, me, 1, a[1]) ? 2 : 1)); }
FX_USE(1468) {
  const int o = opp(me); bool ok = false; for (int s : {me, o}) { ok |= clear_up(b, me, s) > 0; ok |= clear_down(b, s) > 0; if (b.s[s].shield > 0) { clear_shield(b, s); ok = true; } }
  if (ok) { fix_dmg(b, me, o, a[0]); pp_zero_rand(b, me, o, a[1]); }
}

// ───── 异常状态 ─────
FX_USE(771) { turns_fx(b, me, 771, a[0], {a[1]}); }
FX_ON(771, H_AFTER) { if (my_atk(b, me) && b.cx.hit) rand_st(b, me, 1, t.a[0]); }
FX_USE(782) { inflict(b, me, opp(me), a[1], used_pct(b, me, a[0], a[2], a[3])); }
FX_USE(788) { if (clear_up(b, me, opp(me))) react_fx(b, me, E_IMM_ST, a[0]); }
FX_USE(846) { rand_st(b, me, a[1], a[0], ST_CTRL, true); }
FX_USE(851) { rand_st(b, me, a[0], 100, ST_DOT3 | bit(S_FEAR) | bit(S_BLIND)); }
FX_USE(916) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) heal_frac(b, me, 1, 1); }
FX_USE(917) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pct_dmg(b, me, opp(me), frac(b, me, 1, a[2])); }
FX_USE(1000) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) fix_dmg(b, me, opp(me), a[2]); }
FX_USE(1488) { if (foe_nemesis(b, me)) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1865) { u64 pool = ST_RAND; for (int k = 0; k < a[0]; k++) { const int s = st_draw(b, pool); if (s >= 0) inflict(b, me, me, s); } }

// ───── 护盾、受到的伤害 ─────
FX_USE(720) { if (!late(b)) add_fx(b, me, 720, 1, -1, 0); }
FX_ON(720, H_HIT) { if (foe_atk(b, me)) b.cx.dodge = 1; }
FX_USE(721) { if (late(b)) next_fx(b, me, 721, a[0]); }
FX_ON(721, H_HIT) { if (foe_atk(b, me)) b.cx.dodge = 1; }
FX_USE(874) { add_fx(b, me, 874, a[0], -1, TF_ROUND | TF_FOE, {a[1]}); }                               // 绑对手，后出手不延长（总表 03[208]）
FX_ON(874, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0 && b.cx.dmg < t.a[0]) block_dmg(b); }              // 03[208]
FX_ON(X_FLATN, H_FLAT) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = t.a[0]; use_cnt(b, me, t); b.cx.dmg -= v; } }
FX_WHILE(1202, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) count_fx(b, me, X_FLATN, a[1], {a[2]}, 1202); }        // 03[245]
FX_USE(1259) { react_fx(b, me, 1259, a[0], {a[1], a[2], a[3], a[4], a[5], a[6], a[7]}); }
FX_ON(1259, H_ONHIT, H_BLOCK) {
  if (h == H_ONHIT) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !chance(b, t.a[0])) stages(b, me, opp(me), t.a + 1); return; }          // 对手用属性技能也判一次：触发则没有伤害可免，未触发给补偿
  if (!foe_atk(b, me)) return;
  if (chance(b, t.a[0])) { if (b.cx.dmg > 0) block_dmg(b); } else stages(b, me, opp(me), t.a + 1);
}       // 03[22]
FX_USE(1545) { const int v = b.s[opp(me)].shield; if (v > 0) { clear_shield(b, opp(me)); add_shield(b, me, v); } }

// ───── 令对手技能无效 ─────
FX_USE(854) { count_fx(b, me, 854, 1, {a[0]}); }
FX_ON(854, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid && b.cx.power > t.a[0]) { invalid_skill(b); use_cnt(b, me, t); } }
FX_USE(1266) { bind_fx(b, me, 1266, a[0], {a[1]}); }                                // 和 1717、738 同一句式：挂在对手身上、触发一次即移除（作者 cv9878256 评论：这类条件效果绑定对面）
FX_ON(1266, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) { const int n = t.a[0]; del_fx(b, me, t); seal_atk(b, opp(me), n); } }
FX_USE(1664) { if (!late(b)) { add_fx(b, me, 1664, 1, -1, 0, {a[0]}); kill_fx(b, me, X_1664, {a[0]}); } }                    // “延续”：后出手时本来就没有这个效果
FX_ON(1664, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid && b.cx.power < t.a[0]) invalid_skill(b); }
FX_ON(X_1664, H_KILL) { add_fx(b, me, 1664, 1, -1, 0, {t.a[0]}); }

// ───── PP ─────
FX_USE(1494) { if (full_hp(b, me) && chance(b, a[0])) pp_zero_rand(b, me, opp(me), a[1]); }
FX_USE(1589) { if (any_st(b, opp(me))) pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(1603) { if (chance(b, a[0])) pp_sub_all(b, opp(me), a[1]); }
FX_USE(1663) { kill_fx(b, me, 1663, {a[0]}); }
FX_ON(1663, H_KILL) { add_fx(b, opp(me), X_PPNEXT, -1, -1, TF_SIDE, {t.a[0]}); }
FX_ON(X_PPNEXT, H_ENTER) { const int k = t.a[0]; del_fx(b, me, t); pp_zero_rand(b, opp(me), me, k); }

// ───── 换人后生效、复制 ─────
FX_USE(1812) { add_fx(b, me, X_NEXTUSE, -1, 1, TF_SIDE, {0}); give_all(b, me); }
FX_USE(904) { dispel(b, me, opp(me)); add_fx(b, me, E_IMM_ST_SIDE, -1, a[0], TF_SIDE); add_fx(b, me, X_904, -1, -1, TF_SIDE, {a[1], a[2]}); give_all(b, me); }
FX_ON(X_904, H_ENTER) { const int s = t.a[0], k = t.a[1]; del_fx(b, me, t); add_shield(b, me, s); add_fx(b, me, E_SEAL_ATTR_T, k, -1, TF_ROUND); }
FX_USE(1911) { add_fx(b, me, X_GOFF, -1, -1, 0, {a[0], 1}, 1911); }
FX_USE(1937) { add_fx(b, me, X_GOFF, -1, -1, 0, {a[0], 0}, 1937); }
FX_ON(X_GOFF, H_LEAVE) { if (voluntary(b, me) && P(b, me).hp > 0) add_fx(b, me, X_GON, -1, -1, TF_SIDE, {t.a[0], t.a[1]}, t.a[1]); }
FX_ON(X_GON, H_ENTER) { const int v = t.a[0], c = t.a[1]; del_fx(b, me, t); if (c) add_cover(b, me, v); else add_shield(b, me, v); }
// 复制对手当回合选择的技能：换成那个技能来用（类别、系别、威力、命中、致命、效果都是它的，按自己的面板打），先后手都能复制，先制不复制（恐怖镜像讲解 opus496430526444861076）；互相复制时按未触发处理
FX_WHILE(1619, H_PHASE) {
  Use& c = b.cx; const SkillDef* k = chosen(b, opp(me)); if (c.atk != me || !k || has_eff(k, 1619) || !chance(b, 50)) return;
  c.sk = k; c.cat = k->cat; c.type = k->type; c.power = k->power; c.hits = k->hits; c.crit16 = k->crit16; TR("    复制 #%d", k->id);
}
FX_USE(1619) { heal_frac(b, me, 1, 2); drop_all(b, me, opp(me), 1); }                                    // 没复制到才会执行到这里
FX_USE(2371) { if (chance(b, a[0]) && inflict(b, me, me, a[1]) == INF_OK) imm_atk_n(b, me, a[2]); }
}  // namespace seer
