// 套装、称号、宝石、特质的战斗内效果。固定或百分比的面板加成不在这里：由 python/seer_env/gear.py 算进 stat。

#include "seer.h"
namespace seer {
static inline bool plain(B& b) { return !b.cx.extra; }                                  // 不是额外行动攻击
static inline i32 pinked(B& b, int me, i32 amt, int tgt) { const int h = P(b, tgt).hp; pct_dmg(b, me, tgt, amt); return h - P(b, tgt).hp; }   // 百分比伤害，返回体力实际减少量
// “造成/受到的攻击伤害”一律取护盾抵消之后的 cx.dealt（打在护盾上显示 -0，cv41864298）
constexpr u64 AFTER0 = bit(H_AFTER);                                                    // 攻击后效果：自身体力为 0 也结算

// ───────── 套装（eq[0～3] 换人清零，eq[4～7] 全场保留） ─────────
// 晨曦之星：eq0=本回合忽略对手 10 点速度
EQUIP(447, hooks({H_ROUND_START, H_SPEED, H_UP, H_DOWN, H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: s.eq[0] = !any_st(b, me); break;
    case H_SPEED: if (s.eq[0]) b.spd[o] -= 10; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += hp_above(b, me, 1, 2) ? 20 : 10; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += hp_below(b, me, 1, 2) ? 20 : 10; break;
    default: if (my_atk(b, me)) fix_dmg(b, me, o, hp_above(b, me, 1, 2) ? 200 : 100); else if (foe_atk(b, me)) heal(b, me, hp_below(b, me, 1, 2) ? 200 : 100);   // 未命中也附加；体力为 0 不回血
  }
}
// 影翼裁决：eq0=本次在场的额外增伤，eq1=本回合减粉
EQUIP(462, hooks({H_ROUND_START, H_UP, H_NOT_DEFEATED, H_PINK_IN})) {
  switch (h) {
    case H_ROUND_START: s.eq[1] = s.cover > 0 ? 0 : (i16)std::min(25, 5 + 5 * ((p.hpmax - p.hp) * 100 / p.hpmax / 15)); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 40 + s.eq[0]; break;
    case H_NOT_DEFEATED: if (p.fresh == 2) { add_cover(b, me, std::min(300, (p.hpmax - p.hp) * 10 / p.hpmax * 50)); s.eq[0] = (i16)std::min(40, s.cover / 50 * 10); } break;   // 其他来源的护罩也计入
    default: b.pk.amt -= b.pk.amt * s.eq[1] / 100;
  }
}
// 天光云影：eq4=令对手减疗的回合
EQUIP(446, hooks({H_POWER, H_USE_END, H_HEAL_IN})) {
  const int o = opp(me);
  switch (h) {
    case H_POWER: if (my_atk(b, me) && (p.fresh || P(b, o).fresh)) b.cx.must_crit = 1; break;
    case H_HEAL_IN: if (b.hl_tgt == o && s.eq[4] == b.turn) heal_less(b, 75); break;
    default: if (my_atk(b, me)) { const bool z = b.cx.dealt <= 0; if (z || b.cx.crit) s.eq[4] = b.turn; if (z || !b.cx.crit) pct_dmg(b, me, o, (P(b, o).hpmax - P(b, o).hp) * 25 / 100); }
  }
}
// 时空战甲：eq0=免控判断已开，eq1=概率，eq2/eq3=红伤、粉伤减免各 1 次
EQUIP(391, hooks({H_ROUND_START, H_ST_TRY, H_FLAT, H_PINK_IN, H_AFTER})) {
  switch (h) {
    case H_ROUND_START: if (p.fresh) s.eq[0] = 1, s.eq[1] = 10; break;
    case H_ST_TRY: if (s.eq[0]) { if (chance(b, s.eq[1])) b.st.immune = 1; else s.eq[2] = s.eq[3] = 1, s.eq[1] = std::min<i16>(30, s.eq[1] + 5); } break;   // 与魂印、技能的免控平行，各判各的
    case H_FLAT: if (foe_atk(b, me) && s.eq[2]) { s.eq[2] = 0; dmg_cut(b, 30); } break;
    case H_PINK_IN: if (s.eq[3]) { s.eq[3] = 0; b.pk.amt -= b.pk.amt * 30 / 100; } break;
    default: if (foe_atk(b, me)) { const i32 a = P(b, opp(me)).hp / 5; heal(b, me, a); pct_dmg(b, me, opp(me), a); }          // 对手未命中也触发；先回血后粉伤，0 血时整条不触发（节点总表 04[62]）
  }
}
// 毒液战甲：eq4=削对手恢复已开（绑定对手在场精灵）
EQUIP(404, hooks({H_ROUND_START, H_OPP_ENTER, H_HEAL_IN, H_DMG_PRE})) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: s.eq[4] = 1; if (b.turn == 1) for (int i = 0; i < b.s[o].n; i++) { i16* v = b.s[o].pet[i].st; v[DEF] = (i16)(v[DEF] * 85 / 100); v[SPD] = (i16)(v[SPD] * 85 / 100); v[SPEED] = (i16)(v[SPEED] * 90 / 100); } break;
    case H_OPP_ENTER: s.eq[4] = 0; break;
    case H_HEAL_IN: if (b.hl_tgt == o && s.eq[4] && !b.potion) heal_less(b, 30); break;
    default: if (my_atk(b, me) && !(chance(b, 30) && pinked(b, me, frac(b, o, 15, 100), o) > 0)) b.cx.up0 += 30;            // 免疫、被护罩挡住也算没受到
  }
}
// 皇御神临：eq4=下次攻击 +40%，eq5=受到攻击的回合，eq6=攻击后附加百分比伤害的回合
EQUIP(429, hooks({H_UP, H_AFTER, H_BATTLE_END, H_NEW_END}), AFTER0) {
  const int o = opp(me);
  switch (h) {
    case H_UP: if (my_atk(b, me) && s.eq[4]) { b.cx.up += 40; if (plain(b)) s.eq[4] = 0; } break;
    case H_BATTLE_END: if (s.eq[5] == b.turn && p.fresh) heal_frac(b, me, 1, 4); break;
    case H_NEW_END: if (s.eq[5] != b.turn) s.eq[6] = (i16)(b.turn + 1); break;            // “回合结束时”：先手把对手击倒的回合也要结算，不能挂在战斗阶段结束
    default: if (foe_atk(b, me) && b.cx.hit) { s.eq[5] = b.turn;  if (b.cx.dealt < 300) fix_dmg(b, me, o, 300); else s.eq[4] = 1; } else if (my_atk(b, me) && s.eq[6] == b.turn) pct_dmg(b, me, o, frac(b, me, 15, 100));
  }
}
// 胜天之命：eq0=胜天之力层数
EQUIP(435, hooks({H_APPEAR, H_UP, H_PINK_IN, H_AFTER, H_NEW_END, H_KILL}), AFTER0) {
  const int o = opp(me); const auto add = [&](int n) { s.eq[0] = (i16)std::min(10, s.eq[0] + n); };
  switch (h) {
    case H_APPEAR: add(2 * n_dead(b, me)); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 4 * s.eq[0]; break;
    case H_PINK_IN: b.pk.amt -= b.pk.amt * 2 * s.eq[0] / 100; break;
    case H_NEW_END: if (s.acted) add(b.s[o].acted ? 1 : 2); break;
    case H_KILL: add(1); break;
    default: if (my_atk(b, me) && s.eq[0]) { if (b.cx.dealt < 300) { const i32 a = frac(b, o, 2 * s.eq[0], 100); pct_dmg(b, me, o, a); heal(b, me, a, true); } else pct_dmg(b, me, o, (i32)((long long)b.cx.dealt * 4 * s.eq[0] / 100)); }   // 被弹到 0 血也能吸起来
  }
}
// 御风：eq4=下回合闪避的回合
EQUIP(427, hooks({H_HIT, H_DOWN, H_DMG_PRE, H_NEW_END})) {
  switch (h) {
    case H_HIT: if (b.cx.def == me && (p.fresh || s.eq[4] == b.turn)) b.cx.dodge = 1; break;
    case H_DOWN: if (foe_atk(b, me) && p.fresh) b.cx.down += 20; break;
    case H_DMG_PRE: if (b.cx.atk == me && any_st(b, opp(me))) fix_dmg(b, me, opp(me), p.hpmax / 8); break;
    default: if (hp_below(b, me, 1, 6)) s.eq[4] = (i16)(b.turn + 1);
  }
}

EQUIP(387, hooks({H_POWER, H_AFTER, H_ROUND_START}), AFTER0) {
  switch (h) {
    case H_POWER: if (my_atk(b, me)) b.cx.def_cut += 15; break;
    case H_AFTER: if (foe_atk(b, me)) s.eq[0] = (i16)(b.turn + 1); break;
    default: if (s.eq[0] == b.turn && inflict(b, me, opp(me), S_PARA, 100, 1) != INF_OK) pct_max(b, me, opp(me), 1, 6);
  }
}
EQUIP(421, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_dmg += 15, b.cx.crit16 += 1; }                         // 永夜玄铠
EQUIP(428, hooks({H_DOWN})) { if (foe_atk(b, me) && hp_above(b, me, 1, 2)) b.cx.down += 15; }                      // 耀世战铠：与通用减伤加算
EQUIP(437, hooks({H_ROUND_START, H_HEAL_IN})) { if (h == H_ROUND_START) s.eq[0] = hp_below(b, me, 1, 2) ? b.turn : (i16)0; else if (b.hl_tgt == me) heal_more(b, s.eq[0] == b.turn ? 30 : 15); }   // 苍星战甲
EQUIP(442, hooks({H_ROUND_START, H_UP, H_POWER})) { if (h == H_ROUND_START) s.eq[0] = full_hp(b, me); else if (!my_atk(b, me)) return; else if (h == H_UP) b.cx.up += s.eq[0] ? 20 : 0; else b.cx.crit16 += !s.eq[0]; }   // 空元战甲
// 圣芒佑界：eq0=本次在场已触发抗性的次数；抗性改写在 equip_begin
EQUIP(476, hooks({H_HIT, H_ST_TRY, H_ST_IN})) {
  switch (h) {
    case H_HIT: if (b.cx.atk == me) b.cx.hit_mul = (i16)(b.cx.hit_mul * 115 / 100); break;
    case H_ST_TRY: b.st.turns = std::min<i8>(b.st.turns, 2); break;
    default: if (b.st.tgt == me && b.st.id == S_RESIST) { if (const int k = 30 - 5 * s.eq[0]; k > 0) heal(b, me, frac(b, me, k, 100)); s.eq[0]++; }
  }
}
// 次热门和数值简单的
EQUIP(357, hooks({H_AFTER}), AFTER0) { if (foe_atk(b, me) && b.cx.dealt > 0) pct_dmg(b, me, opp(me), b.cx.dealt / 10); }           // 护卫队
EQUIP(365, hooks({H_UP})) { if (my_atk(b, me)) b.cx.up += acted_first(b, me) ? 60 : 30; }                          // 银翼骑士
EQUIP(371, hooks({H_DOWN})) { if (foe_atk(b, me)) b.cx.down += 10; }                                               // 至高胜利
EQUIP(376, hooks({H_AFTER}), AFTER0) { if (foe_atk(b, me) && b.cx.dealt > 0) pct_dmg(b, me, opp(me), b.cx.dealt / 4); }            // 原始苍魂：0 血可触发，百分比伤害（节点总表 04[64]）；护卫队同类
EQUIP(377, hooks({H_UP, H_POWER})) { if (!my_atk(b, me)) return; if (h == H_UP) b.cx.up += 40; else b.cx.crit16 += 2; }            // 皇帝战铠
EQUIP(389, hooks({H_UP, H_POWER})) { if (!my_atk(b, me)) return; if (h == H_UP) b.cx.up += 30; else if (hp_below(b, opp(me), 1, 2)) b.cx.crit16 += 4; }   // 天启
EQUIP(392, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_add += 7; }                                            // 热血勇者
EQUIP(393, hooks({H_POWER, H_DMG_PRE})) {                                                                          // 笑傲巅峰：eq0=本次在场已用攻击次数
  if (!my_atk(b, me)) return;
  if (h == H_POWER) { b.cx.crit_dmg += 15; b.cx.crit16 += (i16)std::min(4, 1 + s.eq[0]); } else { s.eq[0]++; if (!b.cx.crit) pct_dmg(b, me, opp(me), frac(b, me, 13, 100)); }
}
EQUIP(401, hooks({H_UP})) { if (my_atk(b, me) && acted_first(b, me)) b.cx.up += 70; }                              // 零度
EQUIP(411, hooks({H_BATTLE_END})) { heal(b, me, 50); }                                                             // 元神守护
EQUIP(425, hooks({H_AFTER})) { if (my_atk(b, me) && b.cx.hit) fix_dmg(b, me, opp(me), p.id == 4237 ? 240 : 120); } // 乾古
EQUIP(431, hooks({H_UP})) { if (my_atk(b, me) && acted_first(b, me)) b.cx.up += 13; }                              // 圣乐铠甲（典藏版）
EQUIP(438, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_add += 14; }                                           // 祥龙战甲
EQUIP(458, hooks({H_UP})) { if (my_atk(b, me)) b.cx.up += b.cx.crit ? 30 : 15; }                                   // 遗迹守护
EQUIP(465, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_dmg += 35, b.cx.crit16 += 4; }                         // 魔王克星
EQUIP(474, hooks({H_DOWN})) { if (foe_atk(b, me)) b.cx.down += b.cx.crit ? 20 : 10; }                              // 天人
EQUIP(477, hooks({H_UP, H_POWER})) { if (!my_atk(b, me)) return; if (h == H_UP) b.cx.up += 25; else if (hp_below(b, opp(me), 1, 2)) b.cx.must_crit = 1; }   // 黄金的逆袭

// ───────── 称号：编号 512+spe_name_bonus，其余称号只有面板 ─────────
EQUIP(664, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_add += 10; }                                           // 劳动最光荣
EQUIP(756, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_add += 14; }                                           // 赛尔小劳模
EQUIP(816, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_add += 15; }                                           // 时空穿梭者
EQUIP(819, hooks({H_AFTER})) { if (foe_atk(b, me) && b.cx.dealt > 0) boost(b, me, SPEED, 1); }                     // 追风
EQUIP(823, hooks({H_UP})) { if (my_atk(b, me) && p.id == 3681) b.cx.up += 50; }                                    // 玲珑（仅月玲珑）
EQUIP(824, hooks({H_AFTER})) { if (my_atk(b, me) && b.cx.hit) fix_dmg(b, me, opp(me), 66); }                       // 清凉大使
EQUIP(839, hooks({H_POWER})) { if (my_atk(b, me)) b.cx.crit_add += 16; }                                           // 藏匿大师

void equip_begin(B& b, int me) {
  Side& s = b.s[me]; if (s.suit != 476) return;
  for (int i = 0; i < s.n; i++) {                                                      // 圣芒佑界：唯一最高的一项 → 100%，其余（含全异常抗性）→ 0；并列最高则全部归 0
    Pet& p = s.pet[i]; const int k = unique_resist_slot(p);
    for (int j = 0; j < 6; j++) p.rs_v[j] = j == k ? 100 : 0;
    p.r_ctl = p.r_weak = p.r_all = 0;
  }
}

// ───────── 宝石（按满级参数） ─────────
enum { X_GEM_CRIT = 5300, X_GEM_CTRL = 5301, X_GEM_WEAKEN = 5302, X_TZ_CUT = 5303 };
FX_ON(5300, H_POWER) { if (my_atk(b, me) && plain(b)) { if (chance(b, t.a[0])) b.cx.must_crit = 1; else if (P(b, me).sm == 2176) b.cx.crit_src++; /* 没打出也算 1 个来源（术语表 607） */ use_cnt(b, me, t); } }                   // 致命一击宝石：下次攻击技能 8% 必定暴击（opus1282111805906223128）
FX_ON(5301, H_ST_OUT) { if (b.st.src == me && b.st.tgt != me && b.st.pct > 50) { b.st.pct += 25; b.st_ign = 25; use_cnt(b, me, t); } }   // 秘咒宝石
FX_ON(5302, H_DOWN) { if (foe_atk(b, me)) b.cx.down += std::min<int>(t.a[1], t.a[0] * sum_down(b, opp(me))); }                               // 失力宝石
FX_ON(5303, H_NEW_END) { if (P(b, opp(me)).hp > 0) fix_dmg(b, me, opp(me), 50); }                                                            // 特质·切割
void gem_use(B& b, int me, int g, bool fx) {
  const int o = opp(me); Side& s = b.s[me];
  if (!fx) return;
  static const u8 ST[] = {ATK, SPA, DEF, SPD};
  switch (g) {
    case 1: inflict_dot(b, me, S_FROSTBITE, 30); break; case 2: inflict_dot(b, me, S_BURN, 30); break; case 3: inflict_dot(b, me, S_POISON, 30); break;
    case 4: if (chance(b, 95)) boost(b, me, SPEED, 1); break;
    case 5: case 6: case 7: case 8: if (chance(b, 95)) boost(b, me, ST[g - 5], 1); break;
    case 9: fix_dmg(b, me, o, 30); break;
    case 10: count_fx(b, me, X_GEM_CRIT, 1, {8}); break;
    case 11: inflict(b, me, o, S_TIRED, 20, 2); break; case 12: inflict(b, me, o, S_PARA, 20); break;
    case 102: if (chance(b, 20)) pp_sub_all(b, o, 1); break; case 103: if (chance(b, 20)) pp_add_all(b, me, 1); break;
    case 107: inflict(b, me, o, S_BLIND, 25); break; case 108: inflict(b, me, o, S_DAZE, 25); break;
    case 109: inflict(b, me, o, S_FREEZE, 20); break; case 110: inflict(b, me, o, S_ASH, 20); break; case 116: inflict(b, me, o, S_INFECT, 20); break;
    case 113: true_dmg(b, me, o, 50); break;
    case 120: add_fx(b, me, X_GEM_WEAKEN, 1, -1, TF_ROUND | TF_FOE, {4, 40}); break;
    case 122: add_shield(b, me, std::min(120, s.sh_last / 4)); break; case 123: add_cover(b, me, std::min(120, s.cv_last / 4)); break;
    default: break;
  }
}
void gem_hook(B& b, int me, int slot, int h) {
  Pet& p = P(b, me); const int g = p.gem[slot], o = opp(me); Use& c = b.cx;
  switch (h) {
    case H_PRE: if (g == 119) count_fx(b, me, X_GEM_CTRL, 1); break;                      // 秘咒：固有效果，使用技能时就生效，不受封效果影响，当次技能能吃到（opus1220702475174019110 说明原先吃不到是 bug）
    case H_PRIO: if ((g == 111 && p.hp < 150) || (g == 112 && P(b, o).hp < 150)) b.prio[me]++; break;
    case H_HIT: if (g == 114) { const int v = eff_stage(b, me, ACC); c.hit_mul = (i16)(c.hit_mul * 1.1f * (v < 0 ? acc_mul(std::min(0, v + 5)) / acc_mul(v) : 1.f)); } break;   // 真目
    case H_POWER: if (g == 13) c.pow_add += 30; else if (g == 105 && c.eff > 0 && c.eff < 1 && chance(b, 25)) c.eff = 1; break;                             // 威力、逆命
    case H_UP: if (c.cat == ATTR) break;
      if (g == 106 && c.eff > 1) c.up += 25; else if (g == 115 && has_up(b, me)) c.up += 25; else if (g == 118 && c.crit) c.up += 25;                       // 绝命、强能、爆伤
      else if (g == 117 && p.ppmax[slot] > 0) c.up += 8 * ((p.ppmax[slot] - p.pp[slot]) * 5 / p.ppmax[slot]);                                               // 竭力：按镶嵌的技能算
      break;
    case H_AFTER: if (g == 104 && c.cat != ATTR && fx_ok(b) && c.dealt <= 0) drain_pct(b, me, 20, 100); break;                                                // 追命
    default: break;
  }
}

// ───────── 特质（new_se.json kind=4）：401 重伤 402 绝命 403 切割 404 守护 405 偷袭 406 抵挡 407 异常翻倍 409 致命附加异常；408 净化、410 强化 PVP 无效 ─────────
void tz_hook(B& b, int me, int h) {
  Pet& p = P(b, me); const int z = p.tz, o = opp(me); Use& c = b.cx;
  switch (h) {
    case H_PRIO: if (z == 5 && chance(b, 3)) { b.prio[me]++; TR("    [%d] 特质·偷袭", me); } break;
    case H_POWER: if (z == 7 && has_st(b, o, p.tz_st) && chance(b, 5)) { c.power = (i16)(c.power * 2); TR("    [%d] 特质·威力翻倍", me); } break;
    case H_DMG_PRE:
      if (z == 2 && chance(b, 1)) fix_dmg(b, me, o, 500);
      else if (z == 3 && chance(b, 3)) turns_fx(b, me, X_TZ_CUT, 3);
      else if (z == 9 && c.crit) inflict(b, me, o, p.tz_st, 5);
      break;
    case H_UP: if (z == 1 && chance(b, 3)) { c.dmg *= 2; TR("    [%d] 特质·重伤", me); } break;
    case H_CAP: if (z == 4 && chance(b, 3)) dmg_cut(b, 50); else if (z == 6 && chance(b, 3)) { c.dmg = 0; TR("    [%d] 特质·抵挡", me); } break;
    default: break;
  }
}
}  // namespace seer
