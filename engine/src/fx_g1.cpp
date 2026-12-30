// 可学普通技能用到的效果，编号 700 以下（多为早期效果）。时点依据 docs/机制/节点总表.tsv，注释里的 03[..] 为原表行号
#include "fx_g.h"
namespace seer {
bool foe_nemesis(B& b, int me) { return type_mul(P(b, opp(me)).type, P(b, me).type) > 1.f; }
int run_len(B& b, int me) { const int k = b.cx.slot; if (k < 0) return 0; Timed* t = find_fx(b, me, X_RUN); if (t && t->a[0] == k) return t->a[1]; add_fx(b, me, X_RUN, -1, -1, 0, {k, 0}); return 0; }
FX_ON(X_RUN, H_USE_END) { if (b.cx.atk == me) { if (b.cx.slot == t.a[0]) t.a[1]++; else del_fx(b, me, t); } }
i32 give_all(B& b, int me) { const i32 v = P(b, me).hp; if (v > 0) lose_hp(b, me, v, me, K_COST); return v; }
bool send_down(B& b, int me, int mult) { bool ok = false; i8 u[6]; memcpy(u, P(b, me).stage, 6); for (int i = 0; i < 6; i++) if (u[i] < 0) ok |= drop(b, me, opp(me), i, -u[i] * mult) > 0; if (ok) clear_down(b, me); return ok; }
FX_ON(X_NODMG, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) block_dmg(b); }

// ───── 威力 ─────
FX_WHILE(2, H_POWER) { if (hp_below(b, opp(me), 1, 2)) dbl_dmg(b, 2); }
FX_WHILE(9, H_POWER) { b.cx.power = (i16)std::max<int>(b.cx.power, std::min<int>(a[1], b.cx.power + a[0] * run_len(b, me))); }
FX_WHILE(30, H_POWER) { if (late(b)) dbl_dmg(b, 2); }
FX_WHILE(40, H_POWER) { if (!late(b)) dbl_dmg(b, 2); }
FX_WHILE(35, H_POWER) { const Pet& q = P(b, opp(me)); const bool phy = b.cx.cat == PHY; b.cx.power = (i16)(b.cx.power + 20 * (std::max<int>(0, q.stage[phy ? ATK : SPA]) + std::max<int>(0, q.stage[phy ? DEF : SPD]))); }   // 威力 +20×对方相应的攻防强化等级（cv15673259）
FX_WHILE(37, H_POWER) { if (hp_below(b, me, 1, a[0])) dbl_dmg(b, a[1]); }
FX_WHILE(96, H_POWER) { if (has_st(b, opp(me), S_BURN)) dbl_dmg(b, 2); }
FX_WHILE(100, H_POWER) { b.cx.power = (i16)(165 - 65 * P(b, me).hp / std::max<int>(1, P(b, me).hpmax) + (b.cfg.det ? 0 : rnd(b, 21) - 10)); }                  // 165-65×体力比例，±10（cv15673259）
FX_WHILE(118, H_POWER) { b.cx.power = (i16)rnd(b, a[0], a[1]); }
FX_WHILE(129, H_POWER) { if (gender(b, opp(me)) == a[0]) dbl_dmg(b, 2); }
FX_WHILE(511, H_POWER) { if (chance(b, a[0] + (hp_below(b, me, 1, a[1]) ? a[2] : 0))) dbl_dmg(b, 2); }
FX_WHILE(612, H_POWER) { if (chance(b, a[0])) { b.cx.varied = 1; b.cx.hits = (i16)a[1]; } }

// ───── 先制 ─────
FX_WHILE(482, H_PRIO) { if (chance(b, a[0])) b.prio[me] += a[1]; }
FX_WHILE(616, H_PRIO) { if (hp_below(b, me, 1, a[0])) b.prio[me] += a[1]; }
FX_USE(629) { if (a[0] == 0 ? clear_up(b, me, opp(me)) : clear_down(b, me)) next_fx(b, me, BK_PRIO, 1, {a[1]}, 629); }
FX_USE(635) { if (steal_up(b, me, opp(me))) next_fx(b, me, BK_PRIO, 1, {a[0]}, 635); }

// ───── 致命一击 ─────
FX_USE(32) { next_fx(b, me, 32, a[0]); }                                                                    // “使用后 n 回合”；战斗技能石写作“下回合致命提升”
FX_ON(32, H_POWER) { if (my_atk(b, me)) b.cx.crit16 += 1; }
FX_WHILE(441, H_POWER) { b.cx.crit_add += (i16)std::min<int>(a[1], a[0] * (P(b, me).used[b.cx.slot < 0 ? 0 : b.cx.slot] + 1)); }
FX_USE(498) { turns_fx(b, me, 498, a[0], {a[1]}); }
FX_ON(498, H_POWER) { if (my_atk(b, me)) b.cx.crit16 += (i16)(16 / std::max<int>(1, t.a[0])); }
FX_USE(620) { turns_fx(b, me, 620, a[0], {a[1]}); }
FX_ON(620, H_POWER) { if (my_atk(b, me)) b.cx.crit16 += t.a[0]; }
FX_USE(160) { react_fx(b, me, 160, a[0]); }
FX_ON(160, H_USE_END) { if (b.cx.atk == opp(me) && !b.cx.hit) next_fx(b, me, 58, 1); }
FX_USE(652) { if (clear_up(b, me, opp(me))) next_fx(b, me, 58, a[0]); }
FX_USE(662) { react_fx(b, me, 662, a[0]); }
FX_ON(662, H_BLOCK) { if (foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0) block_dmg(b); }

// ───── 异常状态 ─────
FX_USE(11) { inflict_dot(b, me, S_POISON, a[0]); }
FX_USE(13) { inflict(b, me, opp(me), S_PARASITE, 100, a[0]); }                                              // 草系免疫在 inflict 里
FX_USE(14) { inflict_dot(b, me, S_FROSTBITE, a[0]); }
FX_USE(16) { inflict(b, me, opp(me), S_SLEEP, a[0]); }
FX_USE(20) { inflict(b, me, me, S_TIRED, a[0], a[1] + 1); }                                                 // 当回合结束时先扣 1，实际停 n 回合（同 22）
FX_USE(74) { rand_st(b, me, 1, 30, ST_DOT3); }
FX_USE(147) { if (late(b)) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(152) { react_fx(b, me, 152, a[0], {a[1], a[2]}); }
FX_ON(152, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(155) { heal_frac(b, me, 1, 1); clear_down(b, me); inflict(b, me, me, S_SLEEP, 100, a[0] + 1); }
FX_USE(176) { rand_st(b, me, 1, a[0], ST_SIX); }
FX_USE(181) { inflict(b, me, opp(me), a[1], a[0] + std::min<int>(a[3], a[2] * run_len(b, me))); }          // “最多提高 n%”限的是增加量：有 [40,0,10,30] 这样基础值高于 n 的实例
FX_USE(451) { rand_st(b, me, a[1], a[0], ST_DOT3); }
FX_USE(464) { if (foe_nemesis(b, me)) inflict(b, me, opp(me), S_BURN, a[0]); }
FX_USE(471) { if (!late(b)) react_fx(b, me, E_IMM_ST, a[0]); }
FX_USE(544) { cure(b, me, ST_DOT3); }
FX_USE(549) { rand_st(b, me, a[0], 100, ST_DOT3 | bit(S_FEAR) | bit(S_TIRED) | bit(S_PARA)); }
FX_USE(559) { react_fx(b, me, 559, a[0]); }
FX_ON(559, H_AFTER) { if (foe_atk(b, me)) rand_st(b, me, 1, 100, ST_SIX); }
FX_USE(563) { turns_fx(b, me, 563, a[0]); }
FX_ON(563, H_AFTER) { if (my_atk(b, me) && b.cx.cat == SPE && b.cx.dealt > 0) inflict(b, me, opp(me), S_BURN); }
FX_USE(592) { next_fx(b, me, 592, a[0], {a[1], a[2]}); }
FX_ON(592, H_AFTER) { if (my_atk(b, me) && b.cx.hit) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(640) { inflict(b, me, opp(me), a[1], a[0] * (foe_nemesis(b, me) ? 2 : 1), a[2]); }

// ───── 秒杀 ─────
FX_USE(495) { if (has_st(b, opp(me), a[0]) && chance(b, a[1])) kill(b, me, opp(me)); }
FX_USE(691) { if (chance(b, a[0])) kill(b, me, opp(me)); }
FX_USE(62) { next_fx(b, me, 62, a[0]); }                                                                    // n 回合后；自身被击败或下场则失效
FX_ON(62, H_EXPIRE) { if (P(b, me).hp > 0) kill(b, me, opp(me)); }

// ───── 能力等级 ─────
static void stages(B& b, int me, int tgt, const i16* v, int mult = 1) { for (int i = 0; i < 6; i++) if (v[i] > 0) boost(b, tgt, i, v[i] * mult); else if (v[i] < 0) drop(b, me, tgt, i, -v[i] * mult); }
FX_USE(63) { send_down(b, me, 1); }
FX_USE(79) { cost_hp(b, me, P(b, me).hp / 2); boost(b, me, ATK, 2); boost(b, me, SPA, 2); boost(b, me, SPEED, 2); }   // 近似：原文没写提升哪几项
FX_USE(85) { steal_up(b, me, opp(me)); }
FX_USE(126) { turns_fx(b, me, 126, a[0], {a[1]}); }
FX_ON(126, H_DMG_PRE) { if (b.cx.atk == me) { boost(b, me, ATK, t.a[0]); boost(b, me, SPEED, t.a[0]); } }
FX_USE(137) { cost_hp(b, me, P(b, me).hp / 2); boost(b, me, ATK, 2); boost(b, me, SPEED, 2); }
FX_USE(143) { reverse_up(b, me, opp(me)); }
FX_USE(148) { if (late(b) && chance(b, a[1])) { if (a[2] < 0) drop(b, me, opp(me), a[0], -a[2]); else boost(b, opp(me), a[0], a[2]); } }
FX_USE(156) { react_fx(b, me, 156, a[0]); }
FX_ON(156, H_SPEED, H_PRE) { b.ign_up[opp(me)] = 63; }                                                      // 对手的能力提升在攻防、速度上都不起作用
FX_USE(166) { react_fx(b, me, 166, a[0], {a[1], a[2], a[3]}); }
FX_ON(166, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && chance(b, t.a[1])) { if (t.a[2] < 0) drop(b, me, opp(me), t.a[0], -t.a[2]); else boost(b, opp(me), t.a[0], t.a[2]); } }
FX_USE(186) { if (late(b) && chance(b, a[1])) boost(b, me, a[0], a[2]); }
FX_USE(190) { react_fx(b, me, 190, a[0]); }
FX_ON(190, H_PRE) { if (foe_atk(b, me)) clear_up(b, me, opp(me)); }                                         // 02[40]
FX_USE(198) { int ix[6] = {0, 1, 2, 3, 4, 5}; for (int k = 0; k < a[0] && k < 6; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); drop(b, me, opp(me), ix[k], a[1]); } }
FX_USE(403) { const int m = P(b, me).type == P(b, opp(me)).type ? 2 : 1; if (chance(b, a[0] * m)) { boost(b, me, SPA, a[1] * m); boost(b, me, SPEED, a[1] * m); } }
FX_ON(X_GROW, H_ROUND_START) { boost(b, me, t.a[0], t.a[1]); }
FX_USE(407) { next_fx(b, me, X_GROW, a[2], {a[0], a[1]}, 407); }
FX_WHILE(421, H_AFTER) { if (fx_ok(b) && P(b, opp(me)).hp <= 0) for (int i = 0; i < 6; i++) boost(b, me, i, P(b, opp(me)).stage[i]); }
FX_USE(430) { if (clear_up(b, me, opp(me))) boost(b, me, a[0], a[1]); }
FX_USE(446) { int ix[6] = {0, 1, 2, 3, 4, 5}; for (int k = 0; k < 3; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); boost(b, me, ix[k], 1); } }
FX_USE(474) { if (!late(b) && chance(b, a[1])) boost(b, me, a[0], a[2]); }
FX_USE(477) { react_fx(b, me, 477, a[0], {a[1], a[2], a[3], a[4], a[5], a[6]}); }
FX_ON(477, H_PRE) { if (foe_atk(b, me)) stages(b, me, opp(me), t.a); }                                      // 02[43]
FX_WHILE(473, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) boost(b, me, a[1], a[2]); }
FX_WHILE(501, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) drop(b, me, opp(me), a[1], a[2]); }
FX_USE(538) { if (clear_up(b, me, opp(me))) stages(b, me, me, a); }
FX_USE(546) { if (has_st(b, opp(me), a[0])) stages(b, me, opp(me), a + 1); }
FX_USE(577) { if (has_up(b, me)) { if (a[1] < 0) drop(b, me, opp(me), a[0], -a[1]); else boost(b, opp(me), a[0], a[1]); } }
FX_USE(590) { stages(b, me, opp(me), a, chance(b, a[6]) ? 2 : 1); }
FX_USE(646) { if (P(b, me).hp > P(b, opp(me)).hp) stages(b, me, opp(me), a); }
FX_USE(650) { kill_fx(b, me, 650, {a[0], a[1], a[2], a[3], a[4], a[5]}); }
FX_ON(650, H_KILL) { stages(b, me, me, t.a); }
FX_USE(655) { if (a[0] == 0 ? clear_up(b, me, opp(me)) : clear_down(b, me)) stages(b, me, a[1] ? me : opp(me), a + 2); }
FX_USE(678) { kill_fx(b, me, 678, {a[0], a[1], a[2]}); }
FX_ON(678, H_NOT_KILL) { next_fx(b, me, X_GROW, t.a[0], {t.a[1], t.a[2]}, 678); }

// ───── 恢复、吸血、自伤 ─────
FX_WHILE(1, H_AFTER) { if (fx_ok(b) && b.cx.dealt > 0) heal(b, me, b.cx.dealt / 2, true); }
FX_WHILE(6, H_AFTER) { if (fx_ok(b) && b.cx.dealt > 0) fix_dmg(b, me, me, b.cx.dealt / std::max<int>(1, a[0])); }
FX_USE(66) { kill_fx(b, me, 66, {a[0]}); }
FX_ON(66, H_KILL) { heal_frac(b, me, 1, t.a[0]); }
FX_USE(77) { turns_fx(b, me, 77, a[0], {a[1]}); }
FX_ON(77, H_DMG_PRE) { if (b.cx.atk == me && b.cx.hit) heal(b, me, t.a[0]); }                               // 03[62]：技能命中则
FX_USE(89) { turns_fx(b, me, 89, a[0], {a[1]}); }
FX_ON(89, H_AFTER) { if (my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt / std::max<int>(1, t.a[0]), true); }     // 04[112]
FX_USE(153) { turns_fx(b, me, 153, a[0], {a[1]}); }
FX_ON(153, H_AFTER) { if (my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt / std::max<int>(1, t.a[0]), true); }    // 04[113]
FX_MISS(136) { if (!b.cx.hit) heal_frac(b, me, 1, a[0]); }
FX_USE(136) {}
FX_USE(177) { react_fx(b, me, 177, a[0], {a[1]}); }
FX_ON(177, H_USE_END) { if (b.cx.atk == opp(me) && !b.cx.hit) heal_frac(b, me, 1, t.a[0]); }
FX_USE(187) { react_fx(b, me, 187, a[0], {a[1]}); }
FX_ON(187, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) heal_frac(b, me, 1, t.a[0]); }
FX_WHILE(194, H_AFTER) { if (fx_ok(b) && b.cx.dealt > 0) heal(b, me, b.cx.dealt / std::max<int>(1, has_st(b, opp(me), a[1]) ? a[2] : a[0]), true); }
FX_USE(404) { heal_frac(b, me, 1, 1); heal_frac(b, opp(me), 1, 1); }
FX_USE(406) { react_fx(b, me, 406, a[0], {a[1], a[2]}); }
FX_ON(406, H_AFTER) { if (foe_atk(b, me) && b.cx.hit && chance(b, t.a[0])) heal(b, me, t.a[1]); }           // 04[25]
FX_USE(438) { if (chance(b, a[0])) heal_frac(b, me, 1, a[1]); }
FX_USE(452) { turns_fx(b, me, 452, a[0]); }
FX_ON(452, H_AFTER) { if (my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt, true); }
FX_WHILE(458, H_AFTER) { if (fx_ok(b) && !late(b) && b.cx.dealt > 0) heal(b, me, b.cx.dealt * a[0] / 100, true); }        // 04[108]
FX_USE(466) { heal(b, me, a[0]); }
FX_USE(519) { turns_fx(b, me, 519, a[0], {a[1]}); }
FX_ON(519, H_DMG_PRE) { if (b.cx.atk != me) return; int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] != 0; if (k) heal(b, me, t.a[0] * k); }
FX_WHILE(565, H_AFTER) { if (fx_ok(b) && !late(b)) heal(b, me, frac(b, me, 1, a[0]), true); }               // 04[119]：0 血可触发
FX_USE(598) { if (chance(b, a[0])) pp_add_all(b, me, a[1]); }
FX_USE(561) { if (!late(b)) add_fx(b, me, 561, 1, -1, 0); }
FX_ON(561, H_DEATH) { Pet& p = P(b, me); if (p.hp <= 0 && acted_first(b, me)) { TR("    [%d] 体力归 0 后回满", me); p.hp = p.hpmax; del_fx(b, me, t); } }   // 04[132]：当回合对手出手后自身 0 血则回满
FX_USE(702) { next_fx(b, me, 702, a[0]); }
FX_ON(702, H_AFTER) { if (my_atk(b, me) && b.cx.hit && b.cx.crit) heal_frac(b, me, 1, 1); }

// ───── 体力直接变化 ─────
FX_WHILE(7, H_HIT) { if (P(b, opp(me)).hp <= P(b, me).hp) b.cx.dodge = 1; }                                  // 对方体力高于自己时才能命中
FX_USE(7) { const int o = opp(me), d = P(b, o).hp - P(b, me).hp; if (d > 0) lose_hp(b, o, d, me, K_COST); }
FX_USE(38) { const int o = opp(me); Pet& q = P(b, o); if (q.hp > 0) add_hpmax(b, o, -std::min<int>(a[0], q.hpmax - 1)); }
FX_USE(59) { add_fx(b, me, X_NEXTBOOST, -1, -1, TF_SIDE, {a[0], a[1]}); give_all(b, me); }
FX_ON(X_NEXTBOOST, H_ENTER) { const int x = t.a[0], y = t.a[1]; del_fx(b, me, t); boost(b, me, x, 1); boost(b, me, y, 1); }
FX_USE(529) {
  const int o = opp(me); Pet &x = P(b, me), &y = P(b, o); if (x.hp <= 0 || y.hp <= 0 || hp_guard(b, o)) return;
  const i32 hx = std::max<i32>(1, (i32)x.hpmax * y.hp / y.hpmax), hy = std::max<i32>(1, (i32)y.hpmax * x.hp / x.hpmax); x.hp = (i16)hx; y.hp = (i16)hy; TR("    体力百分比对调：[%d] %d，[%d] %d", me, hx, o, hy);
}

// ───── 附加伤害 ─────
FX_USE(76) { if (chance(b, a[0])) turns_fx(b, me, 76, a[1], {a[2]}); }
FX_ON(76, H_DMG_PRE) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), t.a[0]); }                               // 03[65]：出手则附加
FX_USE(93) { if (chance(b, a[0])) fix_dmg(b, me, opp(me), a[1]); }
FX_USE(111) { fix_dmg(b, me, opp(me), rnd(b, 100, 200)); }                                                  // 100%～200%×等级（cv15673259）
FX_USE(112) { const i32 v = std::min<i32>(rnd(b, 250, 300), P(b, opp(me)).hp - 1); fix_dmg(b, me, opp(me), v); give_all(b, me); }
FX_USE(120) { if (b.cfg.det || rnd(b, 2)) pct_max(b, me, opp(me), 1, a[0]); else pct_max(b, me, me, 1, a[0]); }
FX_USE(133) { if (has_st(b, opp(me), S_BURN)) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(140) { const i32 h = P(b, opp(me)).hp; pct_dmg(b, me, opp(me), rnd(b, h / std::max<int>(1, a[0]), h / std::max<int>(1, a[1]))); }
FX_USE(167) { if (has_down(b, opp(me))) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(192) { pct_dmg(b, me, opp(me), P(b, opp(me)).hp * a[0] / 100); }
FX_USE(402) { if (late(b)) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(411) { pct_dmg(b, me, opp(me), P(b, opp(me)).hp * std::min<int>(a[2], a[0] + a[1] * run_len(b, me)) / 100); }
FX_USE(423) { fix_dmg(b, me, opp(me), panel_val(b, opp(me), DEF)); }
FX_USE(428) { if (foe_nemesis(b, me)) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(436) { pct_dmg(b, me, opp(me), (P(b, me).hpmax - P(b, me).hp) * a[0] / 100); }
FX_USE(459) { pct_dmg(b, me, opp(me), panel_val(b, opp(me), DEF) * a[0] / 100); }
FX_USE(462) { react_fx(b, me, 462, a[0], {a[1]}); }
FX_ON(462, H_DMG_PRE) { if (foe_atk(b, me) && b.cx.hit) fix_dmg(b, me, opp(me), t.a[0]); }                  // 03[9]
FX_USE(502) {  // 属性技能后手施放，当次不能触发“直接攻击”
  add_fx(b, me, 502, a[0] + (b.cx.cat == ATTR && late_use(b, me)), -1, TF_ROUND, {a[1]});
}
FX_ON(502, H_DMG_PRE) { if (my_atk(b, me) && b.cx.hit) pct_dmg(b, me, opp(me), P(b, opp(me)).hp / std::max<int>(1, t.a[0])); }   // 03[50]：对手当前体力的 1/n
FX_USE(581) { if (P(b, me).type == P(b, opp(me)).type) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(605) { const Pet &x = P(b, me), &y = P(b, opp(me)); if (a[0] ? x.hp < y.hp : x.hp > y.hp) pct_dmg(b, me, opp(me), (a[1] ? x.hp : x.hpmax - x.hp) * a[2] / 100); }
FX_USE(580) { react_fx(b, me, 580, a[0], {a[1]}); }
FX_ON(580, H_AFTER) { if (foe_atk(b, me) && b.cx.dealt > 0) pct_dmg(b, me, opp(me), b.cx.dealt * t.a[0] / 100); }
FX_USE(658) { count_fx(b, me, 658, 1, {a[0]}); }
FX_ON(658, H_USE_END) { if (foe_atk(b, me) && b.cx.dealt > 0) { const i32 v = b.cx.dealt * t.a[0] / 100; use_cnt(b, me, t); pct_dmg(b, me, opp(me), v); } }   // 04[173]

// ───── 造成的伤害 ─────
FX_WHILE(8, H_BLOCK) { const int o = opp(me), cap = P(b, o).hp - 1 + (has_shield(b, o) && !b.cx.ign_shield ? b.s[o].shield : 0); if (fx_ok(b) && b.cx.dmg > cap) b.cx.dmg = std::max(0, cap); }                // 手下留情
FX_WHILE(34, H_CAP) { if (fx_ok(b)) b.cx.dmg = b.s[me].atk_taken * a[0]; }                                  // 03[290]：重写伤害，晚于锁伤
FX_USE(53) { turns_fx(b, me, 53, a[0], {a[1]}); }
FX_ON(53, H_UP) { if (my_atk(b, me)) dmg_up(b, (t.a[0] - 1) * 100); }                                       // 03[59]
FX_WHILE(64, H_UP) { if (!fx_ok(b)) return; if (has_st(b, me, S_BURN)) dmg_up(b, 300); else if (P(b, me).stmask & ST_DOT3) dmg_up(b, 100); }                          // 抵消烧伤的减半后再翻倍
FX_WHILE(135, H_FLOOR) { if (fx_ok(b)) b.cx.floor = std::max<i32>(b.cx.floor, a[0]); }
FX_WHILE(193, H_UP) { if (fx_ok(b) && has_st(b, opp(me), a[0])) dmg_up(b, 100); }
FX_WHILE(500, H_UP) { if (fx_ok(b) && has_st(b, opp(me), S_FEAR)) dmg_up(b, 100); }
FX_USE(600) { if (gender(b, opp(me)) == a[0]) b.cx.up0 += a[1]; else inflict(b, me, opp(me), a[3], a[2]); }

// ───── 受到的伤害 ─────
FX_USE(41) { react_fx(b, me, 41, a[0]); }
FX_ON(41, H_DOWN) { if (foe_atk(b, me) && (TYPE[b.cx.type].a == 3 || TYPE[b.cx.type].b == 3)) dmg_div(b, 2); }
FX_USE(44) { react_fx(b, me, 44, a[0]); }
FX_ON(44, H_DOWN) { if (foe_atk(b, me) && b.cx.cat == SPE) dmg_div(b, 2); }
FX_USE(49) { add_fx(b, me, 49, -1, -1, 0, {a[0]}); }
FX_ON(49, H_FLAT) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = std::min<int>(t.a[0], b.cx.dmg); b.cx.dmg -= v; if ((t.a[0] -= (i16)v) <= 0) del_fx(b, me, t); } }
FX_USE(127) { if (chance(b, a[0])) react_fx(b, me, 127, a[1]); }
FX_ON(127, H_DOWN) { if (foe_atk(b, me)) dmg_div(b, 2); }                                                   // 03[68]
FX_USE(128) { react_fx(b, me, 128, a[0]); }
FX_ON(128, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const i32 v = b.cx.dmg; block_dmg(b); heal(b, me, v); } }     // 03[304]
FX_USE(131) { if (gender(b, opp(me)) == a[0]) add_fx(b, me, X_NODMG, 1, -1, 0, {}, 131); }
FX_USE(170) { if (!late(b)) { add_fx(b, me, X_NODMG, 1, -1, 0, {}, 170); heal_frac(b, me, 1, a[0]); } }
FX_USE(463) { react_fx(b, me, 463, a[0], {a[1]}); }
FX_ON(463, H_FLAT) { if (foe_atk(b, me)) b.cx.dmg -= t.a[0]; }                                              // 03[15]
FX_USE(506) { react_fx(b, me, 506, 1, {a[0]}); }                                                      // 实际是 1 回合：先出手当回合就管用，后出手顺延到下回合（总表 04[130]）
FX_ON(506, H_LETHAL) { if (b.cx.on && b.cx.atk == opp(me) && b.le.kind != K_KILL && b.le.kind != K_COST) b.le.keep = std::max(b.le.keep, t.a[0]); }          // 04[130]
FX_USE(508) { next_fx(b, me, 508, 1, {a[0]}); }
FX_ON(508, H_FLAT) { if (foe_atk(b, me)) b.cx.dmg -= t.a[0]; }                                              // 03[13]
FX_USE(525) { react_fx(b, me, 525, a[0], {a[1]}); }
FX_ON(525, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0 && chance(b, t.a[0])) block_dmg(b); }
FX_USE(524) { react_fx(b, me, 524, a[0], {a[1]}); }
FX_ON(524, H_DEFEATED) { inflict(b, me, opp(me), S_TIRED, 100, t.a[0]); }

// ───── 令对手技能无效、MISS ─────
FX_USE(52) { react_fx(b, me, 52, a[0]); }
FX_ON(52, H_VALID) { if (b.cx.atk == opp(me) && acted_first(b, me) && !b.cx.invalid) invalid_skill(b); }
FX_USE(78) { react_fx(b, me, 78, a[0]); }
FX_ON(78, H_HIT) { if (foe_atk(b, me) && b.cx.cat == PHY) b.cx.dodge = 1; }                                 // “必定 miss”：必中技能照样命中
FX_USE(86) { react_fx(b, me, 86, a[0]); }
FX_ON(86, H_HIT) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) b.cx.dodge = 1; }
FX_USE(106) { react_fx(b, me, 106, a[0]); }
FX_ON(106, H_HIT) { if (foe_atk(b, me) && b.cx.cat == SPE) b.cx.dodge = 1; }
FX_USE(432) { react_fx(b, me, 432, a[0]); }
FX_ON(432, H_HIT) { if (foe_atk(b, me)) b.cx.dodge = 1; }
FX_USE(654) { react_fx(b, me, 654, a[0], {a[1], a[2]}); }                                                   // a[2]：0 物理 1 特殊 2 两者
FX_ON(654, H_HIT) { if (foe_atk(b, me) && (t.a[1] == 2 || b.cx.cat == t.a[1]) && chance(b, t.a[0])) b.cx.dodge = 1; }
FX_USE(613) { react_fx(b, me, 613, a[0], {a[1]}); }
FX_ON(613, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid && (TYPE[b.cx.type].a == t.a[0] || TYPE[b.cx.type].b == t.a[0])) invalid_skill(b); }

FX_USE(1999) { turns_fx(b, me, 1999, a[0], {a[1]}); }
FX_ON(1999, H_VALID) { if (my_atk(b, me) && !b.cx.invalid && has_type(b, opp(me), t.a[0])) invalid_skill(b); }        // 对自己的限制

// ───── PP ─────
FX_WHILE(412, H_PRE) { if (hp_below(b, me, 1, a[0])) b.cx.no_pp = 1; }
FX_USE(656) { if (chance(b, a[0])) pp_zero_rand(b, me, opp(me), a[1]); }

// ───── 换人后生效、系别 ─────
FX_USE(435) { add_fx(b, me, X_NEXTUSE, -1, 1, TF_SIDE, {1}); give_all(b, me); }
FX_ON(X_NEXTUSE, H_FIRST, H_PRE, H_USE_END) {
  if (h == H_FIRST) { const SkillDef* s = chosen(b, me); if (s && (!t.a[0] || s->cat != ATTR)) must_first(b, me, t.a[0] ? 4 : 5); return; }                                // 435 四级、1812 五级（02 §2）
  if (b.cx.atk != me || (t.a[0] && b.cx.cat == ATTR)) return;
  if (h == H_PRE) (t.a[0] ? b.cx.soft_hit : b.cx.must_hit) = 1; else use_cnt(b, me, t);                      // 435 是假必中，1812 是真必中（09 §1.1）
}
FX_USE(55) {                                                                                                // 绑定对手在场精灵，不按回合到期，双方都断不掉，对手下场或死亡才结束（cv10186324）；只换伤害计算里的克制和本系，天敌、魂印看的还是精灵原本的系别（cv40566800，2025-01-31）
  (void)a; const int o = opp(me); if (side_has(b, me, MK_SWAPTYPE) || side_has(b, o, MK_SWAPTYPE)) return;
  b.swapty = 1; add_fx(b, me, MK_SWAPTYPE, -1, -1, TF_FOE);
}
FX_ON(MK_SWAPTYPE, H_EXPIRE) { (void)b; (void)me; (void)t; (void)h; }                                        // 记号，由内核 battle_type() 读取
}  // namespace seer
