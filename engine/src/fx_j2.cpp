// 1.2.0 第 2 组。自定义编号 5700～5799；歧义与取舍见 docs/近似/j2.md
#include "fx_g.h"
namespace seer {
namespace {
enum : int {
  J_956NEXT = 5700,   // 956 未击败：下回合使用技能后附加固定伤害
  J_601,              // 601 绑定对方：下回合对方在场精灵能力下降
  J_915,              // 915 下 n 回合攻击附加异常
  J_2071,             // 2071 挂在自己身上，被击败后生效
  J_HEALCUT,          // 对方下 n 次体力恢复减少 a0%
  J_NEXTUP,           // 下 n 次攻击伤害提升 a0%
  J_SMUP,             // 1067 下回合伤害提升
  J_WARD,             // 2463 缚神结界（挂在被施加方）
  J_1074,             // 1074 下 n 回合攻击附加异常
  J_1143,             // 1143 下回合使用技能随机附加异常
  J_SNOW,             // 暖雪（己方），a0 片数
  J_IMMFIRE,          // 免疫下次对手的攻击，对手使用火系攻击时失效
  J_FEARNEXT,         // 对手下只出场精灵害怕
  J_1329,             // 对手使用攻击技能则自身获得邪龙之噬
  J_SOUL,             // 战魂附体
  J_SOULPINK,         // 战魂附体：免疫下 1 次固定 / 百分比伤害（key=Kind）
  J_2038,             // 异常解除后恢复全部体力（a0=异常编号）
  J_2120E,            // 下 1 次受到攻击的伤害减少 a0%
  J_2121,             // 未击败时的吸取顺延到下回合
  J_SEALNEXT,         // 对手下只出场精灵下 1 次属性技能无效
  J_PP3,              // 对手下 n 次使用技能 PP 消耗为 3 倍
  J_HANDST,           // 1912：异常转移给对方下只出场精灵（a0..a3=异常位，
};
inline bool my_hit(B& b, int me) { return my_atk(b, me) && fx_ok(b); }
inline bool nemesis(B& b, int me) { return type_mul(P(b, opp(me)).type, P(b, me).type) > 1.f; }   // 对手为自身天敌
inline int pp_total(B& b, int me) { int k = 0; const Pet& p = P(b, me); for (int i = 0; i < 5; i++) if (p.sk[i]) k += p.pp[i]; return k; }
int down_items(B& b, int me) { int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] < 0; return k; }
// 随机 k 项能力（不重复）
int pick_stats(B& b, int k, int* out) {
  u64 pool = 63; int n = 0;
  for (int s; n < k && (s = st_draw(b, pool)) >= 0;) out[n++] = s;
  return n;
}
}  // namespace

// ═════════ 3697 擎空·凡尔斯 ═════════
// 976。“速度的刻印、学习力同时应用于体力”属于养成面板，引擎直接收面板。p.w[0]：当回合 1 免异常 2 减伤；p.w[1]：它的回合号
SOULMARK(976, hooks({H_ROUND_START, H_PRIO, H_ST_TRY, H_DOWN, H_PINK_IN}), sm_976) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      p.w[0] = 0; p.w[1] = b.turn;
      const int mine = p.hp, foe = P(b, o).hp;
      if (mine > foe) { p.w[0] = 1; if (chance(b, 50)) drop_all(b, me, o, 1); }
      else if (mine < foe) { p.w[0] = 2; drop_all(b, me, o, 1); }
      break;
    }
    case H_PRIO: b.prio[me] += std::min(5, n_dead(b, me, true)); break;
    case H_ST_TRY: if (p.w[0] == 1 && p.w[1] == b.turn) b.st.immune = 1; break;
    case H_DOWN: if (p.w[0] == 2 && foe_atk(b, me)) b.cx.down += 50; break;
    case H_PINK_IN: if (p.w[0] == 2 && p.w[1] == b.turn && b.pk.kind == K_FIX) b.pk.amt -= b.pk.amt / 2; break;
  }
}
FX_USE(1274) { inflict(b, me, opp(me), a[1], a[0] * (has_down(b, opp(me)) ? 2 : 1)); }

// ═════════ 4657 浮掠双刃·卓尔布 ═════════
// 1859。p.w[0]：当回合霜浮之刃减伤；p.w[1]：当回合灼掠之刃增伤
// 携带类改概率（按加减算）：2424 两刃各 +50；2190[1] 灼掠 +50、霜浮 -50；2190[2] 相反
static int blade_odds(const Pet& p, bool frost) {
  int v = carries(p, 2424) ? 100 : 50;
  for (i16 k : p.sk) if (k) for (int i = 0; i < SK[k].ne; i++) if (const EffUse& e = EU[SK[k].e0 + i]; e.eid == 2190) v += (ARG[e.off] == 2) == frost ? 50 : -50;
  return v;
}
SOULMARK(1859, hooks({H_APPEAR, H_ROUND_START, H_VALID, H_DOWN, H_UP, H_AFTER}), sm_1859) {
  const int o = opp(me); Side& s = b.s[me]; Side& f = b.s[o];
  switch (h) {
    case H_APPEAR: {
      const int sh = f.shield, cv = f.cover;
      clear_shield(b, o); clear_cover(b, o); add_shield(b, me, sh); add_cover(b, me, cv);
      break;
    }
    case H_ROUND_START:
      p.w[0] = p.w[1] = 0;
      if (carries(p, 2424) && p.hp > 0) {
        const int n = p.hpmax / 100;
        add_hpmax(b, me, -n); add_shield(b, me, n); add_cover(b, me, n);
        Timed* t = find_fx(b, me, J_SNOW); const int had = t ? t->a[0] : 0;
        add_fx(b, me, J_SNOW, -1, -1, TF_SIDE | TF_KEEP | TF_MARK, {std::min(30000, had + n)});
      }
      break;
    case H_VALID: {                                           // 晚于 H_PRE：技能效果给出的“必定命中”（2197 等）已经算上
      if (b.cx.cat == ATTR || !(b.cx.sk->must || b.cx.must_hit)) break;
      if (b.cx.def == me && s.cover > 0 && chance(b, blade_odds(p, true))) { inflict(b, me, o, S_FREEZE); p.w[0] = 1; }
      if (b.cx.atk == me && has_shield(b, me) && chance(b, blade_odds(p, false))) { inflict(b, me, o, S_ASH); p.w[1] = 1; }
      break;
    }
    case H_DOWN: if (p.w[0] && foe_atk(b, me)) b.cx.down += 50; break;
    case H_UP: if (p.w[1] && my_atk(b, me)) b.cx.up += 50; break;
    case H_AFTER:
      if (my_atk(b, me) && any_st(b, o)) {
        const int n = s.shield + s.cover;
        if (n > 0) { clear_shield(b, me); clear_cover(b, me); fix_dmg(b, me, o, n); }
      }
      break;
  }
}
FX_ON(J_SNOW, H_ST_TRY) {
  constexpr u64 COLD = bit(S_BURN) | bit(S_ASH) | bit(S_FROSTBITE) | bit(S_FREEZE);
  if (!(COLD >> b.st.id & 1) || t.a[0] <= 0 || b.st.immune) return;
  b.st.immune = 1; t.a[0] = (i16)std::max(0, t.a[0] - 50);
}
FX_USE(1143) {
  if (any_st(b, opp(me))) fix_dmg(b, me, opp(me), a[0]);
  else next_fx(b, me, J_1143, a[1], {a[2]});
}
FX_ON(J_1143, H_DMG_PRE) { if (b.cx.atk == me) rand_st(b, me, t.a[0], 100, bit(S_BURN) | bit(S_FROSTBITE) | bit(S_FREEZE) | bit(S_ASH)); }
FX_USE(2128) { if (!any_st(b, opp(me))) bind_fx(b, me, 761, a[0], {a[1]}, 2128); }
FX_WHILE(2197, H_PRE) { if (b.cx.atk == me && has_cover(b, me)) b.cx.must_hit = 1; }
NOOP(2424)   // 实现在魂印 1859（携带类）

// ═════════ 3670 圣耀之光·黄金天马 ═════════
// p.w[0]：当回合标志（1 必定致命 2 攻击后附加百分比伤害）；p.w[1]：1 圣辉之羽 2 圣雷华冠
static void pegasus(B& b, int me, Pet& p, int h, bool awake) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = 0;
      if (awake ? !has_up(b, me) : chance(b, 50)) { boost_all(b, me, 1); if (awake) p.w[0] |= 2; }
      else { drop_all(b, me, o, 1); p.w[0] |= 1; }
      break;
    case H_PRE: if (b.cx.atk == me && b.cx.cat != ATTR && (p.w[0] & 1)) b.cx.must_crit = 1; break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (p.w[1] == 2 && s && s->cat != ATTR) b.prio[me]++; break; }
    case H_UP: if (p.w[1] == 2 && my_atk(b, me) && any_st(b, o)) b.cx.up += 50; break;
    case H_AFTER: if ((p.w[0] & 2) && my_atk(b, me)) pct_dmg(b, me, o, frac(b, me, 1, 3)); break;
    case H_ST_TRY: if (p.w[1] == 1) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.w[1] == 1) b.deny = 1; break;
    case H_BLOCK:
      if (p.w[1] == 1 && foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); heal(b, me, v); }
      break;
    case H_NOT_DEFEATED: {
      bool raised = false;
      for (int i = 0; i < 6; i++) raised |= P(b, o).stage[i] > b.s[o].snap.stage[i];
      p.w[1] = raised ? 1 : awake ? 2 : 0;
      break;
    }
  }
}
SOULMARK(956, hooks({H_ROUND_START, H_PRE, H_ST_TRY, H_DROP_TRY, H_BLOCK, H_NOT_DEFEATED}), sm_956) { pegasus(b, me, p, h, false); }
SOULMARK(1710, hooks({H_ROUND_START, H_PRE, H_PRIO, H_UP, H_AFTER, H_ST_TRY, H_DROP_TRY, H_BLOCK, H_NOT_DEFEATED}), sm_1710) { pegasus(b, me, p, h, true); }
FX_USE(50) { react_fx(b, me, 50, a[0]); }
FX_ON(50, H_DOWN) { if (foe_atk(b, me) && b.cx.cat == PHY) b.cx.down += 50; }
FX_WHILE(70, H_POWER) { if (b.cx.atk == me) b.cx.power = (i16)rnd(b, 150, 220); }
FX_USE(713) { const int k = sum_up(b, me); if (k) fix_dmg(b, me, opp(me), k * a[0]); }
FX_USE(827) { if (clear_up(b, me, opp(me))) next_fx(b, me, 827, a[0]); }
FX_ON(827, H_FIRST, H_UP) {
  if (h == H_FIRST) { if (b.s[me].chose) must_first(b, me, 4); }
  else if (my_atk(b, me)) dmg_up(b, 100);
}
FX_USE(956) { kill_fx(b, me, 956, {a[0]}); }
FX_ON(956, H_NOT_KILL) { next_fx(b, me, J_956NEXT, 1, {t.a[0]}); }
FX_ON(J_956NEXT, H_AFTER) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), t.a[0] * (nemesis(b, me) ? 2 : 1)); }
FX_USE(1957) { if (P(b, me).w[1] == 1 && (P(b, me).sm == 956 || P(b, me).sm == 1710)) heal(b, me, P(b, me).hpmax, true); }
FX_WHILE(1958, H_UP) { if (my_hit(b, me) && P(b, me).w[1] == 2 && P(b, me).sm == 1710) dmg_up(b, 100); }

// ═════════ 3156 路希菲尔德 ═════════
SOULMARK(497, hooks({H_ROUND_START, H_USE_END}), sm_497) {
  const int o = opp(me);
  if (h == H_USE_END) {
    if (foe_atk(b, me) && b.cx.dealt > 0) { int s[3]; const int n = pick_stats(b, 3, s); for (int i = 0; i < n; i++) drop(b, me, o, s[i], 1); }
  } else if (down_items(b, o) == 6) { dispel(b, me, o); inflict(b, me, o, S_FEAR); }
}
// 1819。p.v[0..5]：在场下时记下刚离场队友的能力等级，出战时转给自己
SOULMARK(1819, hooks({H_ENTER, H_ROUND_START}), sm_1819, hooks({H_LEAVE})) {
  const int o = opp(me);
  switch (h) {
    case H_LEAVE:
      if (&p != &P(b, me)) for (int i = 0; i < 6; i++) p.v[i] = P(b, me).stage[i];
      break;
    case H_ENTER:
      for (int i = 0; i < 6; i++) { if (p.v[i]) p.stage[i] = (i8)p.v[i]; p.v[i] = 0; }
      break;
    case H_ROUND_START: {
      int s[3]; const int n = pick_stats(b, 3, s); for (int i = 0; i < n; i++) drop(b, me, o, s[i], 1);
      bool done = false;
      if (down_items(b, me) + down_items(b, o) >= 6) { dispel(b, me, o); done = inflict(b, me, o, S_FEAR) == INF_OK; }
      if (!done) {
        inflict(b, me, o, S_SILENCE);
        const int k = (clear_down(b, me) > 0) + (clear_down(b, o) > 0);
        if (k) count_fx(b, me, 5141, k);                  // “抵挡”对手的攻击（fx_c2 X_BLOCKN）：只挡伤害，不使技能无效
      }
      break;
    }
  }
}
FX_USE(158) { kill_fx(b, me, 158, {a[0], a[1], a[2]}); }
FX_ON(158, H_KILL) { if (chance(b, t.a[1])) boost(b, me, t.a[0], t.a[2]); }
FX_USE(601) { kill_fx(b, me, 601, {a[0], a[1], a[2], a[3], a[4], a[5]}); }
FX_ON(601, H_KILL) { add_fx(b, opp(me), J_601, -1, -1, TF_SIDE, {t.a[0], t.a[1], t.a[2], t.a[3], t.a[4], t.a[5]}); }
FX_ON(J_601, H_ROUND_START) {                                  // 挂在被降方：下一个回合开始时对其在场精灵生效
  const Timed c = t; del_fx(b, me, t);
  for (int i = 0; i < 6; i++) if (c.a[i] > 0) drop(b, opp(me), me, i, c.a[i]);
}
FX_USE(915) { if (dispel(b, me, opp(me))) next_fx(b, me, J_915, a[0], {a[1], a[2]}); }
FX_ON(J_915, H_AFTER) { if (my_hit(b, me)) inflict(b, me, opp(me), t.a[1], t.a[0]); }

// ═════════ 4671 噬夜疾袭·库拉塔克 ═════════
// 1873。p.w[0]：当回合模式（1 先制+1 必中；2 使用技能后吸血）；p.w[1]：上回合开始时的体力
SOULMARK(1873, hooks({H_ROUND_START, H_PRIO, H_PRE, H_ONHIT, H_AFTER}), sm_1873) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = p.hp >= p.w[1] ? 1 : 2; p.w[1] = p.hp; break;
    case H_PRIO: if (p.w[0] == 1 && chosen(b, me)) b.prio[me]++; break;
    case H_PRE: if (p.w[0] == 1 && b.cx.atk == me) b.cx.must_hit = 1; break;
    case H_ONHIT:
      if (b.cx.atk != me) break;
      if (b.cx.cat != ATTR) {
        int s[4]; const int n = pick_stats(b, 4, s);
        for (int i = 0; i < n; i++) if (drop(b, me, o, s[i], 1)) boost(b, me, s[i], 1);
      } else {
        int got = 0; for (int k = 0; k < 5; k++) got += pp_sub(b, o, k, 2);
        if (got && b.cx.slot >= 0) pp_add(b, me, b.cx.slot, got);
      }
      break;
    case H_AFTER: if (p.w[0] == 2 && b.cx.atk == me) drain_pct(b, me, 1, 3, true); break;
  }
}
FX_WHILE(431, H_POWER) { if (b.cx.atk == me && has_down(b, opp(me))) dbl_dmg(b); }
FX_USE(2071) { count_fx(b, me, J_2071, 1, {a[0], a[1]}); }
FX_ON(J_2071, H_DEFEATED2) { add_fx(b, opp(me), J_HEALCUT, -1, t.a[0], TF_SIDE, {t.a[1]}); }
FX_ON(J_HEALCUT, H_HEAL_IN) { if (b.hl_tgt == me && b.ev > 0) { heal_less(b, t.a[0]); use_cnt(b, me, t); } }
FX_USE(2161) { turns_fx(b, me, 2161, a[0], {a[1], a[2], a[3], a[4], a[5], a[6], a[8] * 10 + a[7]}); }
FX_ON(2161, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const Timed c = t; bool ok = false;
  for (int i = 0; i < 6; i++) if (c.a[i] < 0) ok |= drop(b, me, opp(me), i, -c.a[i]) > 0;
  if (!ok) count_fx(b, me, J_NEXTUP, c.a[6] % 10, {c.a[6] / 10});
}
FX_ON(J_NEXTUP, H_PRE, H_UP, H_AFTER) {                     // a1：本次攻击开始时已经持有（本次攻击中新加的留给下一次）
  if (!my_atk(b, me)) return;
  if (h == H_PRE) t.a[1] = 1;
  else if (!t.a[1]) return;
  else if (h == H_UP) b.cx.up += t.a[0];                    // 原文没有“额外”，与 1850、1569 同为通用增伤，彼此加算
  else { t.a[1] = 0; if (b.cx.hit) use_cnt(b, me, t); }
}
FX_USE(2189) { if (pp_total(b, me) > pp_total(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }

// ═════════ 3396 灾厄女神潘多拉 ═════════
// 2170。p.w[0]：本次在场 1=免能力下降且对手下降无法解除反转 2=最优系别
SOULMARK(2170, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_UP, H_POWER, H_BATTLE_END, H_DROP_TRY, H_DOWNLOSS_TRY}), sm_2170) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = drop_all(b, me, o, 1) ? 1 : 2; break;
    case H_DROP_TRY: if (p.w[0] == 1) b.deny = 1; break;
    case H_DOWNLOSS_TRY: if (p.w[0] == 1 && b.sg_tgt == o) b.deny = 1; break;
    case H_POWER:
      if (p.w[0] != 2) break;
      if (my_atk(b, me)) b.cx.eff = std::max(b.cx.eff, best_mul(b.cx.type, P(b, o).type));
      else if (foe_atk(b, me)) b.cx.eff = std::min(b.cx.eff, worst_mul(b.cx.type, p.type));
      break;
    case H_ROUND_START: p.w[1] = p.hp > P(b, o).hp; break;
    case H_PRIO: if (p.w[1] && chosen(b, me)) b.prio[me]++; break;
    case H_UP: if (p.w[1] && my_atk(b, me)) b.cx.up += 50; break;
    case H_BATTLE_END:
      if (p.hp > 0 && p.hp * 2 < b.s[me].snap.hp) { const int n = heal_frac(b, me, 1, 3); if (n > 0) pct_dmg(b, me, o, n); }
      break;
  }
}
FX_USE(621) { if (clear_up(b, me, opp(me))) drop(b, me, opp(me), a[0], -a[1]); }
FX_USE(625) {
  const int k = (P(b, opp(me)).stmask & ST_WEAK) ? 2 : 1;
  for (int i = 0; i < 6; i++) if (a[i] < 0) drop(b, me, opp(me), i, -a[i] * k);
}
FX_USE(848) { const int k = down_items(b, opp(me)); if (k) fix_dmg(b, me, opp(me), k * a[0]); }
FX_USE(1196) { react_fx(b, me, 1196, a[0], {a[1], a[2]}); }
FX_ON(1196, H_VALID) {
  if (!foe_atk(b, me) || b.cx.invalid) return;
  if (chance(b, t.a[0])) invalid_skill(b);
  else seal_attr(b, opp(me), t.a[1]);
}
FX_USE(2622) { turns_fx(b, me, 2622, a[0], {a[2]}); }
FX_ON(2622, H_DMG_PRE) { if (my_atk(b, me)) drop_all(b, me, opp(me), t.a[0]); }
FX_USE(2623) { turns_fx(b, me, 2623, a[0], {a[2]}); }
FX_ON(2623, H_DMG_PRE) { if (b.cx.atk == me && b.cx.cat == ATTR) boost_all(b, me, t.a[0]); }

// ═════════ 3791 邪魂大祭司 ═════════
// 1067。p.w[0]：攻击技能次数；p.w[1]：属性技能次数
static void priest_drain(B& b, int me, Pet& p) { drain_pct(b, me, std::min(30, 20 + 5 * p.w[0]), 100, true); p.w[0] = std::min(2, p.w[0] + 1); }
static void priest_up(B& b, int me, Pet& p) { plain(next_fx(b, me, J_SMUP, 1, {std::min(50, 30 + 10 * p.w[1])})); p.w[1] = std::min(2, p.w[1] + 1); }
static void priest_fall(B& b, int me) {
  if (clear_up(b, me, opp(me)) && inflict(b, me, opp(me), S_FEAR) != INF_OK) fix_dmg(b, me, opp(me), frac(b, me, 1, 3));
}
SOULMARK(1067, hooks({H_DMG_PRE, H_DEFEATED, H_BATTLE_END}), sm_1067, 0, hooks({H_DEFEATED})) {
  switch (h) {
    case H_DMG_PRE: if (b.cx.atk == me) { if (b.cx.cat != ATTR) priest_drain(b, me, p); else priest_up(b, me, p); } break;
    case H_DEFEATED: priest_fall(b, me); break;
    case H_BATTLE_END:                                        // 2463：当回合未使用技能则触发魂印全部效果
      if (carries(p, 2463) && p.hp > 0 && !(b.s[me].kind == 0 && b.s[me].acted)) { priest_drain(b, me, p); priest_up(b, me, p); priest_fall(b, me); }
      break;
  }
}
FX_ON(J_SMUP, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }
FX_WHILE(2463, H_GAME_START) {
  int dark = 0, evil = 0;                                     // 单系下标：暗影、邪灵
  for (int i = 1; i < N_TYPE; i++) { if (TYPE[i].b) continue; if (TYPE[i].a == 13) dark = i; if (TYPE[i].a == 19) evil = i; }
  Pet& p = b.s[me].pet[b.ev2];
  if (dark && evil && TYPE[p.type].b) p.type = p.type0 = (u8)dark;
  add_fx(b, opp(me), J_WARD, -1, -1, TF_SIDE | TF_KEEP | TF_LOCK | TF_MARK);
}
FX_ON(J_WARD, H_ST_IN) {                                       // 非唯一最高项的单项抗性抵抗后：改为诅咒 2 回合，该项抗性 -10
  if (b.st.id != S_RESIST || b.st.tgt != me) return;
  Pet& p = P(b, me); const int top = unique_resist_slot(p), v = b.res_v;
  if (b.res_k >= 0 && b.res_k == top) return;
  i8* r = b.res_k >= 0 ? &p.rs_v[b.res_k] : nullptr;                                             // 常见配置有四项同为 10%，按位置认，不按数值认
  if (!r) r = p.r_all == v ? &p.r_all : p.r_ctl == v ? &p.r_ctl : &p.r_weak;
  *r = (i8)std::max(0, *r - 10);
  cure(b, me, bit(S_RESIST)); put_st(b, me, S_CURSE, 2);
}
FX_WHILE(1074, H_AFTER) {
  if (!my_hit(b, me)) return;
  if (b.cx.dealt > a[0] && inflict(b, me, opp(me), a[2], a[1]) != INF_OK) next_fx(b, me, J_1074, a[3], {a[4], a[5]});
}
FX_ON(J_1074, H_AFTER) { if (my_hit(b, me)) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(1205) { if (!acted_first(b, me)) boost_all(b, me, a[0]); }
FX_WHILE(2307, H_AFTER) {
  if (!my_hit(b, me) || b.cx.dealt >= a[0]) return;
  int v = a[1];
  if (b.cx.eff > 0 && b.cx.eff < 1.f) v = (int)(v / b.cx.eff);
  fix_dmg(b, me, opp(me), v);
}

// ═════════ 4215 撼地之力·坎贝尔 ═════════
// 1433。p.w[0]：登场首回合待判定；p.w[1]：护盾或护罩已消失；p.w[2]：必定致命到第几回合
SOULMARK(1433, hooks({H_APPEAR, H_PRE, H_BATTLE_END, H_SHIELD_LOST, H_COVER_LOST}), sm_1433) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      const bool full = full_hp(b, me);
      p.w[1] = 0; add_shield(b, me, 300); add_cover(b, me, 300); p.w[0] = 1;
      if (full) drop_all(b, me, o, 1); else heal_frac(b, me, 1, 3);
      break;
    }
    case H_SHIELD_LOST: case H_COVER_LOST: if (p.w[0]) p.w[1] = 1; break;
    case H_BATTLE_END:
      if (p.w[0] && p.w[1]) inflict(b, me, o, S_ASH);
      p.w[0] = p.w[1] = 0;
      break;
    case H_PRE:
      if (b.cx.atk == o && b.cx.sk->power > 120 && b.cx.cat != ATTR) {
        p.w[2] = (i16)(b.turn + 1);
        if (inflict(b, me, o, S_BURN) != INF_OK && b.cx.slot >= 0) pp_sub(b, o, b.cx.slot, 1);
      } else if (my_atk(b, me) && p.w[2] >= b.turn) b.cx.must_crit = 1;
      break;
  }
}
FX_USE(1495) { if (reverse_up(b, me, opp(me)) && chance(b, a[0])) pp_zero_rand(b, me, opp(me), a[1]); }
FX_WHILE(2308, H_AFTER) { if (my_hit(b, me) && b.cx.crit) pp_zero_rand(b, me, opp(me), a[0]); }

// ═════════ 4353 花寅 ═════════
// 1577。p.w[0]：对手先出手的次回合号；p.w[1]：先制+1 生效的回合号
SOULMARK(1577, hooks({H_PRIO, H_SPEED, H_PRE, H_UP, H_USE_END, H_BATTLE_END}), sm_1577) {
  const int o = opp(me);
  switch (h) {
    case H_USE_END: if (b.cx.atk == o && acted_first(b, o)) p.w[0] = (i16)(b.turn + 1); break;
    case H_SPEED: { const SkillDef* s = chosen(b, o); if (p.w[0] == b.turn && s && s->cat != ATTR) prio_off(b, o); break; }
    case H_PRE: if (b.cx.atk == me && acted_first(b, me) && hp_above(b, o, 1, 2)) drain_pct(b, me, 1, 3); break;
    case H_UP: if (my_atk(b, me) && acted_first(b, me)) b.cx.up += 100; break;
    case H_BATTLE_END: if (p.hp > 0 && p.hp < P(b, o).hp) { boost_all(b, me, 1); p.w[1] = (i16)(b.turn + 1); } break;
    case H_PRIO: if (p.w[1] == b.turn && chosen(b, me)) b.prio[me]++; break;
  }
}
FX_USE(1057) { turns_fx(b, me, 1057, a[0]); }
FX_ON(1057, H_UP_LOST) { dispel(b, me, opp(me)); }

// ═════════ 3816 噬梦魔灵 ═════════
// 1091。p.w[0]：攻击技能使用次数；p.w[1] / p.w[2]：自身 / 对手使用攻击技能时睡眠未触发次数
SOULMARK(1091, hooks({H_PRE, H_USE_END}), sm_1091) {
  const int o = opp(me);
  if (h == H_PRE) {
    if (b.cx.atk == me && b.cx.cat != ATTR) { if (chance(b, std::min(80, 40 + 10 * p.w[0]))) b.cx.must_crit = 1; p.w[0] = std::min(4, p.w[0] + 1); }
    return;
  }
  if (!b.cx.on || b.cx.cat == ATTR) return;
  const bool own = b.cx.atk == me; i16& miss = p.w[own ? 1 : 2];
  if (inflict(b, me, o, S_SLEEP, std::min(100, 50 + 15 * miss)) == INF_OK) miss = 0;
  else { miss = (i16)std::min(4, miss + 1); if (own) drain_pct(b, me, 1, 3); else drop_all(b, me, o, 1); }
}
FX_WHILE(2129, H_AFTER) {
  if (!my_hit(b, me) || b.cx.dealt <= 0) return;
  i32 v = b.cx.dealt * a[0] / 100;
  if (acted_first(b, me)) v = v * (100 + a[1]) / 100;
  const int before = P(b, opp(me)).hp;
  pct_dmg(b, me, opp(me), v);
  if (b.hp_kept(opp(me), before)) true_dmg(b, me, opp(me), v);
}
FX_WHILE(555, H_AFTER) { if (my_hit(b, me) && b.cx.crit) react_fx(b, me, 48, a[0]); }

// ═════════ 4693 星光·蘑菇怪 ═════════
// 1895。p.v[0]：已首次登场；p.v[1]：已增加体力上限次数；p.w[0]：当回合对手异常种数
static int n_status(B& b, int me) { return __builtin_popcountll(P(b, me).stmask & ST_RAND); }
SOULMARK(1895, hooks({H_APPEAR, H_ROUND_START, H_DOWN}), sm_1895) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: if (!p.v[0]) { p.v[0] = 1; count_fx(b, me, J_IMMFIRE, 1); } break;
    case H_ROUND_START: {
      p.w[0] = (i16)std::min(3, n_status(b, o));
      const int n = std::min(3, n_status(b, me));
      const bool ok = n && rand_st(b, me, n, 100, bit(S_POISON) | bit(S_PARASITE) | bit(S_INFECT));
      if (!ok && p.v[1] < 10 && p.hp > 0) { p.v[1]++; add_hpmax(b, me, 100); }   // 只加上限不加体力（实战 ：917-127=790，上限 1017）
      break;
    }
    case H_DOWN: if (p.w[0] && foe_atk(b, me)) b.cx.down += 33 * p.w[0]; break;
  }
}
FX_ON(J_IMMFIRE, H_VALID) {
  if (!foe_atk(b, me) || b.cx.invalid) return;
  const TypeDef& ty = TYPE[b.cx.type];
  if (ty.a == 3 || ty.b == 3) { del_fx(b, me, t); return; }
  if (imm_attack(b)) use_cnt(b, me, t);
}
FX_USE(2239) { count_fx(b, me, J_IMMFIRE, a[0]); }
FX_USE(1459) { if (acted_first(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) react_fx(b, me, 478, a[2]); }
FX_USE(960) { turns_fx(b, me, 960, a[0], {a[1], a[2]}); }
FX_ON(960, H_DMG_PRE) { if (b.cx.atk == me && has_up(b, me)) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_WHILE(134, H_AFTER) { if (my_hit(b, me) && b.cx.dealt < a[0]) pp_add_all(b, me, a[1]); }

// ═════════ 4925 米罗博士 ═════════
// 2120。p.v[0]：睡眠回合减少量；p.v[1]：已见过的复活精灵数；p.w[0]：当回合自身处于异常；p.w[1]：下回合先制+1；p.w[2]：本回合先制+1
SOULMARK(2120, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_BATTLE_END, H_TURN_END}), sm_2120, hooks({H_ROUND_START, H_TURN_END})) {
  const int o = opp(me);
  const bool active = &p == &P(b, me);
  if (h == H_ROUND_START || h == H_TURN_END) {
    int n = 0; for (int sd = 0; sd < 2; sd++) for (int i = 0; i < b.s[sd].n; i++) n += b.s[sd].pet[i].revived;
    if (n > p.v[1]) { p.v[1] = (i16)n; p.v[0] = 0; }                      // “位于出战背包”含在场
  }
  if (!active) return;
  switch (h) {
    case H_APPEAR:
      if (clear_up(b, me, o) && inflict(b, me, o, S_SLEEP, 100, std::max(1, 3 - p.v[0])) == INF_OK) p.v[0] = std::min(2, p.v[0] + 1);
      break;
    case H_ROUND_START:
      p.w[0] = any_st(b, me);
      p.w[2] = p.w[1]; p.w[1] = !p.w[0];
      break;
    case H_PRIO: if (p.w[2] && chosen(b, me)) b.prio[me]++; break;
    case H_BATTLE_END: {
      if (!p.w[0]) break;
      const u64 own = p.stmask & ST_RAND;
      for (int i = 0; i < N_STATUS; i++) if (own >> i & 1) inflict(b, me, o, i, 100, 2);
      break;
    }
  }
}
FX_USE(2547) { if (!has_round_fx(b, me) && !has_up(b, me)) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(2546) {
  Side& s = b.s[me]; const u8 act = s.act;
  hp_zero(b, me, me); vanish(b, me, act);
  for (int i = 0; i < s.n; i++) {
    Pet& q = s.pet[i];
    if (i == act || !q.dead || q.gone || q.def < 0) continue;
    revive_bench(b, me, i, 1);
    break;
  }
}

// ═════════ 3575 终末之灭·天邪龙王 ═════════
// 875。p.v[0]：龙鳞（1 蓝 2 金 4 玄）；p.v[1]：本回合已触发待消失的龙鳞
// p.w[0]：当回合体力高于对手；p.w[1]：邪龙之噬层数；p.w[2]：下次攻击无视减伤的层数；p.w[3]：当回合转化；p.w[4]：玄色龙鳞的临时上限；p.w[5]：减伤前伤害
SOULMARK(875, hooks({H_ROUND_START, H_PRIO, H_DMG_PRE, H_UP, H_CUT, H_FLAT, H_BLOCK, H_AFTER, H_BATTLE_END, H_NOT_DEFEATED, H_DROP_TRY, H_LEAVE}), sm_875) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = p.hp > P(b, o).hp; p.w[3] = chance(b, 40); break;
    case H_PRIO: { const SkillDef* k = chosen(b, me); if (k && k->cat != ATTR) b.prio[me] += (p.w[0] != 0) + (p.w[1] > 0); break; }
    case H_DMG_PRE: if (b.cx.atk == me && b.cx.cat != ATTR && p.w[1] > 0) { p.w[1]--; drain_fix(b, me, rnd(b, 150, 300)); } break;
    case H_UP: if (p.w[0] && my_atk(b, me)) b.cx.up += 50; break;
    case H_CUT: if (p.w[2] && my_atk(b, me)) p.w[5] = (i16)std::min<i32>(30000, b.cx.dmg); break;
    case H_FLAT: if (p.w[2] && my_atk(b, me) && p.w[5] > b.cx.dmg) b.cx.dmg += (p.w[5] - b.cx.dmg) * 25 * p.w[2] / 100; break;
    case H_AFTER: if (b.cx.atk == me && b.cx.cat != ATTR) p.w[2] = 0; break;
    case H_BLOCK: {
      if (!foe_atk(b, me) || b.cx.dmg <= 0) break;
      const i32 v = b.cx.dmg;
      const int scale = v > p.hpmax ? 2 : v < p.hpmax ? 4 : 0;
      if (p.v[0] & scale) { block_dmg(b); p.v[1] |= scale; }
      else if (p.w[3]) { block_dmg(b); heal(b, me, v); }
      break;
    }
    case H_DROP_TRY: if (p.v[0] & 1) { b.deny = 1; p.v[1] |= 1; } break;
    case H_BATTLE_END: if (!p.w[3] && b.s[me].atk_taken > 0) fix_dmg(b, me, o, b.s[me].atk_taken); break;
    case H_NOT_DEFEATED: {
      const int used = p.v[1] & p.v[0]; p.v[1] = 0; p.v[0] &= ~used;
      if (used & 1) { clear_shield(b, o); clear_cover(b, o); }
      if (used & 2) heal(b, me, p.hpmax / 5);
      if (used & 4) { const int n = p.hpmax / 5; p.w[4] = (i16)(p.w[4] + n); add_hpmax(b, me, n); hp_add(b, me, n); }
      break;
    }
    case H_LEAVE: if (p.w[4]) add_hpmax(b, me, -p.w[4]); p.w[4] = 0; break;
  }
}
static void gnaw(B& b, int me, int n) { P(b, me).w[1] = (i16)std::min(2, P(b, me).w[1] + n); }
FX_USE(1329) { react_fx(b, me, J_1329, a[0], {a[1]}); }
FX_ON(J_1329, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) gnaw(b, me, t.a[0]); }
FX_USE(1330) { gnaw(b, me, a[0]); }
FX_USE(1331) { kill_fx(b, me, 1331, {a[0], a[1]}); }
FX_ON(1331, H_KILL) { add_fx(b, me, J_FEARNEXT, -1, -1, TF_SIDE | TF_KEEP, {t.a[0]}); gnaw(b, me, t.a[1]); }
FX_ON(J_FEARNEXT, H_OPP_ENTER) { const int st = t.a[0]; del_fx(b, me, t); inflict(b, me, opp(me), st); }
FX_USE(1864) { if (clear_up(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) inflict(b, me, me, a[3], a[2]); }
FX_USE(2462) {
  Pet& p = P(b, me); if (p.sm != 875) return;
  for (int n = p.w[1]; n > 0; n--) for (int bit_ : {1, 2, 4}) if (!(p.v[0] & bit_)) { p.v[0] |= (i16)bit_; break; }
  p.w[1] = 0; p.w[2] = (i16)__builtin_popcount(p.v[0]);
}

// ═════════ 4445 古温婆婆 ═════════
SOULMARK(1660, hooks({H_ROUND_START, H_BATTLE_END}), sm_1660) {
  const int o = opp(me);
  if (h == H_ROUND_START) { if (inflict(b, me, o, S_POISON) != INF_OK) { cure(b, me); heal(b, me, 360); } }
  else if (has_st(b, o, S_POISON)) inflict(b, me, o, S_PARASITE);
  else dispel(b, me, o);
}
FX_WHILE(1292, H_PRIO) { if (P(b, me).hp < P(b, opp(me)).hp) b.prio[me] += a[0]; }
FX_USE(791) { turns_fx(b, me, 791, a[0], {a[1]}); }
FX_ON(791, H_DMG_PRE) { if (b.cx.atk == me) heal(b, me, frac(b, me, 1, t.a[0]) * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1)); }

// ═════════ 4394 祭空墟祖 ═════════
// 1612。p.w[0]：满体力生效的回合号
SOULMARK(1612, hooks({H_ROUND_START, H_ST_TRY, H_UP, H_BATTLE_END}), sm_1612) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = full_hp(b, me) ? b.turn : 0; break;
    case H_ST_TRY: if (p.w[0] == b.turn) b.st.immune = 1; break;
    case H_UP: if (p.w[0] == b.turn && my_atk(b, me)) b.cx.up += 100; break;
    case H_BATTLE_END:
      if (any_st(b, me)) { drain_pct(b, me, 1, 3); plain(next_fx(b, me, 478, 1)); }
      else pct_dmg(b, me, o, frac(b, me, 1, 3));
      break;
  }
}

// ═════════ 4509 梅林 ═════════
SOULMARK(1722, hooks({H_BATTLE_END}), sm_1722) {
  const int o = opp(me); const Pet& q = P(b, o);
  if ((int)q.hp * p.hpmax > (int)p.hp * q.hpmax) drain_pct(b, me, 1, 3);
  bool higher = false; for (int i = 0; i < 6; i++) higher |= P(b, o).stage[i] > p.stage[i];
  if (higher) { boost_all(b, me, 1); drop_all(b, me, o, 1); }
  if (b.s[o].atk_dealt > b.s[me].atk_dealt) rand_st(b, me, 2);
}
FX_USE(1833) { bind_fx(b, me, 1833, a[0], {a[1]}); }                                              // 触发一次就没了，同 1165
FX_ON(1833, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) { const int n = t.a[0]; del_fx(b, me, t); bind_next(b, me, 4104 /* 738 的同一效果 */, n); } }
FX_USE(642) { bind_fx(b, me, 642, a[0], {a[1], a[2]}); }
FX_ON(642, H_AFTER) { if (foe_atk(b, me) && b.cx.hit && P(b, me).hp > 0 && chance(b, t.a[0])) fix_dmg(b, me, opp(me), 50 * (t.a[1] + 1)); }

// ═════════ 4327 极战·阿尔斯兰 ═════════
// 1553。p.v[0]：增伤百分比；p.w[0]：当回合攻击值高于对手
static void war_soul(B& b, int me) { count_fx(b, me, J_SOUL, 1); }
SOULMARK(1553, hooks({H_ROUND_START, H_PRIO, H_UP, H_AFTER, H_BATTLE_END}), sm_1553) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = stat_val(b, me, ATK) > stat_val(b, o, ATK);
      if (!p.fresh) p.v[0] = std::min(100, p.v[0] + 20);
      break;
    case H_PRIO: if (p.w[0] && chosen(b, me)) b.prio[me]++; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += p.v[0]; break;
    case H_AFTER: if (my_atk(b, me) && b.cx.dealt < 300) true_dmg(b, me, o, panel_val(b, me, ATK) * 30 / 100); break;
    case H_BATTLE_END:
      if (p.hp > 0 && any_st(b, me)) { if (p.hp * 5 < p.hpmax * 3) dispel(b, me, o); war_soul(b, me); }
      break;
  }
}
FX_USE(1770) { war_soul(b, me); }
FX_ON(J_SOUL, H_BLOCK) {
  if (!foe_atk(b, me) || b.cx.dmg <= 0) return;
  block_dmg(b);
  const Pet& q = P(b, opp(me)); const int k = b.cx.slot;
  if (k >= 0 && q.pp[k] >= q.ppmax[k]) { count_fx(b, me, J_SOULPINK, 1, {K_FIX}, K_FIX); count_fx(b, me, J_SOULPINK, 1, {K_PCT}, K_PCT); }
  if (Timed* s = find_fx(b, me, J_SOUL)) use_cnt(b, me, *s);
}
FX_ON(J_SOULPINK, H_PINK_IN) { if (b.pk.kind == t.a[0] && !b.pk.immune) { b.pk.immune = 1; use_cnt(b, me, t); } }

// ═════════ 3584 燃魂巨兽 ═════════
// 885。p.w[0]：当回合害怕未触发次数
SOULMARK(885, hooks({H_GAME_START, H_ROUND_START, H_DMG_PRE, H_BATTLE_END}), sm_885, hooks({H_GAME_START})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: p.hpmax0 += 200; p.hpmax += 200; p.hp += 200; break;
    case H_ROUND_START: p.w[0] = 0; break;
    case H_DMG_PRE: if (b.cx.cat != ATTR && inflict(b, me, o, S_FEAR, 50) != INF_OK) p.w[0]++; break;
    case H_BATTLE_END: for (int i = 0; i < p.w[0]; i++) pct_dmg(b, me, o, frac(b, me, 1, 3)); p.w[0] = 0; break;
  }
}
FX_USE(1073) { react_fx(b, me, 1073, a[0], {a[1]}); }
FX_ON(1073, H_AFTER) {
  if (!foe_atk(b, me) || b.cx.dealt <= t.a[0] || P(b, me).hp <= 0) return;
  const i32 n = heal(b, me, P(b, me).hpmax);
  if (n > 0) fix_dmg(b, me, opp(me), n);
}

// ═════════ 4246 墨纪拉 ═════════
// 1761。p.w[0]：当回合任一方处于回合类效果
SOULMARK(1761, hooks({H_ROUND_START, H_PRIO, H_DOWN, H_USE_END, H_TURN_END}), sm_1761) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = has_round_fx(b, me) || has_round_fx(b, o); break;
    case H_PRIO: if (p.w[0] && chosen(b, me)) b.prio[me]++; break;
    case H_DOWN: if (is_first(b, me) && b.s[me].acted && foe_atk(b, me)) b.cx.down += 50; break;
    case H_USE_END:
      if (p.w[0] && b.cx.on && b.cx.atk == me && inflict(b, me, o, S_ASH, 80) != INF_OK) plain(bind_fx(b, me, 679, 2));
      break;
    case H_TURN_END: if (is_first(b, me)) drain_pct(b, me, 1, 3); break;
  }
}

// ═════════ 3567 魔钰 ═════════
// 871。p.w[0]：本次攻击增伤；p.w[1]：战斗阶段结束时吸取
SOULMARK(871, hooks({H_ROUND_START, H_PRE, H_UP, H_BATTLE_END}), sm_871) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = p.w[1] = 0; if (p.hp < P(b, o).hp) drop_all(b, me, o, 1); break;
    case H_PRE: if (b.cx.atk == me && b.cx.cat != ATTR) { p.w[0] = has_down(b, o); if (!p.w[0]) p.w[1] = 1; } break;
    case H_UP: if (p.w[0] && my_atk(b, me)) b.cx.up += 100; break;
    case H_BATTLE_END: if (p.w[1]) drain_pct(b, me, 1, 3); p.w[1] = 0; break;
  }
}
FX_WHILE(1251, H_FIRST) { if (b.s[me].chose && P(b, me).hp < 200) must_first(b, me, 9); }
FX_WHILE(1325, H_PRE) { if (b.cx.atk == me && !has_down(b, opp(me))) b.cx.must_crit = 1; }

// ═════════ 4635 枫落殇·西叶 ═════════
// 1842。p.w[0]：枫落殇思生效的回合号；p.w[1]：本次在场已登场结算
SOULMARK(1842, hooks({H_APPEAR, H_DOWN, H_PINK_IN, H_BATTLE_END, H_MASK, H_PRE}), sm_1842) {
  const int o = opp(me);
  const auto cut = [&] { return std::min(100, 20 * __builtin_popcountll(p.stmask & (ST_RAND | bit(S_XINGCI) | bit(S_XINGZHE)))); };
  switch (h) {
    case H_APPEAR: {
      p.w[1] = 1;
      const int turns = 2 + b.s[0].deaths + b.s[1].deaths;
      inflict(b, me, me, S_PARASITE, 100, turns); inflict(b, me, me, S_BLEED, 100, turns);
      for (int sd : {me, o}) {
        Pet& q = P(b, sd); int back = 0;
        for (int i = 0; i < 5; i++) if (q.sk[i]) back += q.ppmax[i] - q.pp[i];
        if (back > 0) { pp_add_all(b, sd, 99); heal(b, sd, back * 50); }
      }
      break;
    }
    case H_DOWN: if (p.w[1] && foe_atk(b, me)) b.cx.down += cut(); break;
    case H_PINK_IN: if (p.w[1]) b.pk.amt -= b.pk.amt * cut() / 100; break;
    case H_BATTLE_END: {
      int weak = __builtin_popcountll(p.stmask & ST_WEAK);
      if (weak) for (int i = 0; i < N_STATUS; i++) if ((ST_CTRL >> i & 1) && p.status[i] > 1) p.status[i] = (i8)std::max(1, p.status[i] - weak);
      if (p.hp > 0 && __builtin_popcountll(p.stmask & (ST_RAND | bit(S_XINGCI) | bit(S_XINGZHE))) >= 4) { dispel(b, me, o); cure(b, me); p.w[0] = (i16)(b.turn + 1); }
      break;
    }
    case H_MASK: if (b.ev == me && p.w[0] == b.turn) b.mk_free[me] = 1; break;
    case H_PRE: if (p.w[0] == b.turn && my_atk(b, me)) { b.cx.ign_imm = 1; b.cx.ign_cap = 1; } break;
  }
}
FX_WHILE(2170, H_PRIO, H_PRE) {
  if (h == H_PRIO) { if (!any_st(b, opp(me))) b.prio[me]++; }
  else if (b.cx.atk == me && !any_st(b, opp(me))) b.cx.must_hit = 1;
}
FX_USE(2172) { if (!full_hp(b, me)) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(2160) { turns_fx(b, me, 2160, a[0], {a[1]}); }
FX_ON(2160, H_DMG_PRE) { if (b.cx.atk == me) rand_st(b, me, t.a[0], 100, ST_RAND_NL); }
FX_USE(1866) {
  u64 pool = 0; for (int i = 0; i + 1 < n; i++) pool |= bit(a[i]);
  for (int k = 0, st; k < a[n - 1] && (st = st_draw(b, pool)) >= 0; k++) inflict(b, me, me, st);
}
FX_USE(1091) { kill_fx(b, me, 1091, {a[0]}); }
FX_ON(1091, H_NOT_KILL) { next_fx(b, me, 191, t.a[0]); }

// ═════════ 4663 凌虎·关银屏 ═════════
// 1867。p.v[0]：焚烬概率加成档数；p.w[0]：攻击增伤层数；p.w[1]：下回合先制+1与烧伤；p.w[2]：本回合生效
SOULMARK(1867, hooks({H_ROUND_START, H_PRIO, H_PRE, H_UP, H_DMG_PRE, H_BATTLE_END}), sm_1867) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[2] = p.w[1]; p.w[1] = 0; break;
    case H_PRIO: if (p.w[2] && chosen(b, me)) b.prio[me]++; break;
    case H_PRE:
      if (b.cx.atk == me && b.cx.cat != ATTR) { if (p.w[0] >= 3) p.v[0] = std::min(5, p.v[0] + 1); else p.w[0]++; }
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 40 * p.w[0]; break;
    case H_DMG_PRE: if (p.w[2] && b.cx.atk == me && b.cx.cat != ATTR) inflict(b, me, o, S_BURN); break;
    case H_BATTLE_END:
      if (!(b.s[o].atk_taken == 0 && inflict(b, me, o, S_ASH, 50 + 10 * p.v[0]) == INF_OK)) p.w[1] = 1;
      break;
  }
}
FX_USE(1392) { if (clear_down(b, me)) dispel(b, me, opp(me)); }
FX_USE(1320) { react_fx(b, me, 1320, a[0], {a[1], 0}); }
FX_ON(1320, H_AFTER, H_TURN_END) {
  if (h == H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR && !b.cx.hit) t.a[1] = 1; }
  else if (t.a[1]) { t.a[1] = 0; drain_pct(b, me, 1, t.a[0]); }
}

// ═════════ 4620 孤烛灯使 ═════════
// 1826。p.w[0]：烛点燃
static int pp_extreme(const Pet& p, bool low) {                       // 非 0 最低 / 最高 PP 的技能位掩码
  int best = -1, mask = 0;
  for (int i = 0; i < 5; i++) {
    if (!p.sk[i] || (low && p.pp[i] <= 0)) continue;
    const int v = p.pp[i];
    if (best < 0 || (low ? v < best : v > best)) { best = v; mask = 1 << i; } else if (v == best) mask |= 1 << i;
  }
  return mask;
}
SOULMARK(1826, hooks({H_APPEAR, H_SPEED, H_PRE, H_POWER, H_TURN_END}), sm_1826) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      p.w[0] = 1;
      int got = 0; for (int i = 0; i < 5; i++) got += pp_sub(b, o, i, 2);
      const int prev = b.s[me].prev;
      if (prev >= 0 && got) { Pet& q = b.s[me].pet[prev]; int left = got; for (int i = 0; i < 5 && left > 0; i++) { const int d = std::min<int>(left, q.ppmax[i] - q.pp[i]); if (q.sk[i] && d > 0) { q.pp[i] += (i8)d; left -= d; } } }
      if (got >= 10) { pp_add_all(b, me, 99); pp_add_all(b, o, 99); break; }
      for (int i = 0; i < 5; i++) if (P(b, o).sk[i] && P(b, o).pp[i] > 1) pp_sub(b, o, i, P(b, o).pp[i] - 1);
      inflict(b, me, o, S_BURN);
      break;
    }
    case H_SPEED:
      if (p.w[0] && b.s[o].chose && (pp_extreme(P(b, o), true) >> b.s[o].arg & 1)) prio_off(b, o);
      break;
    case H_PRE:
      if (b.cx.slot < 0) break;
      if (p.w[0]) { if (b.cx.atk == o && (pp_extreme(P(b, o), false) >> b.cx.slot & 1)) b.cx.fx_off = 1; }
      else if (b.cx.atk == me) {
        if (pp_extreme(p, true) >> b.cx.slot & 1) { b.ign_up[o] = 63; b.cx.ign_imm = 1; }
        if (pp_extreme(p, false) >> b.cx.slot & 1) b.cx.ign_shield = 1;
      }
      break;
    case H_POWER: if (!p.w[0] && b.cx.atk == me && b.cx.cat != ATTR && b.cx.slot >= 0 && (pp_extreme(p, false) >> b.cx.slot & 1)) b.cx.power *= 2; break;
    case H_TURN_END:
      if (p.w[0] && has_st(b, o, S_BURN)) {
        const int turns = P(b, o).status[S_BURN];
        p.w[0] = 0; cure(b, o, bit(S_BURN)); put_st(b, o, S_ASH, turns);
      }
      break;
  }
}
FX_USE(2118) {
  Pet& p = P(b, me);
  if (p.sm == 1826 && p.w[0]) { p.w[0] = 0; react_fx(b, me, 478, a[0]); } else drain_pct(b, me, 1, a[1]);
}
FX_USE(2119) { if (cure(b, me) > 0) { if (P(b, me).sm == 1826) P(b, me).w[0] = 1; next_fx(b, me, 693, a[0], {a[1]}, 2119); } }
FX_WHILE(2030, H_PRIO) { const SkillDef* k = chosen(b, me); if (k && type_mul(k->type, P(b, opp(me)).type) < 1.f) b.prio[me]++; }
FX_USE(1559) { turns_fx(b, me, 1559, a[0], {a[1]}); }
FX_ON(1559, H_PRE) { if (b.cx.atk == me && chance(b, t.a[0])) b.cx.no_pp = 1; }
FX_USE(2038) {
  const bool had = has_round_fx(b, opp(me));
  if (dispel(b, me, opp(me))) inflict(b, me, opp(me), a[0]);
  else if (!had && inflict(b, me, me, a[1]) == INF_OK) add_fx(b, me, J_2038, -1, -1, 0, {a[2]});
}
FX_ON(J_2038, H_ACT_END, H_TURN_END) {
  if (P(b, me).hp <= 0 || has_st(b, me, t.a[0])) return;
  del_fx(b, me, t); heal(b, me, P(b, me).hpmax);
}
FX_USE(2120) { if (type_mul(P(b, me).type, P(b, opp(me)).type) > 1.f) count_fx(b, me, J_2120E, a[0], {a[1]}); }
FX_ON(J_2120E, H_DOWN, H_AFTER) {
  if (!foe_atk(b, me)) return;
  if (h == H_DOWN) b.cx.down += t.a[0]; else if (b.cx.hit) use_cnt(b, me, t);
}
static void take_2121(B& b, int me, int pct) {
  if (P(b, me).hp <= 0) return;
  const int o = opp(me), before = P(b, o).hp;
  drain_pct(b, me, pct, 100);
  if (b.hp_kept(o, before)) add_fx(b, me, J_2121, -1, -1, TF_SIDE, {pct});   // 挂到下一个未击败时点，不随回合数扣减
}
FX_USE(2121) { kill_fx(b, me, 2121, {a[0]}); }
FX_ON(2121, H_NOT_KILL) { take_2121(b, me, t.a[0]); }
FX_ON(J_2121, H_NOT_KILL) { const int pct = t.a[0]; del_fx(b, me, t); take_2121(b, me, pct); }

// ═════════ 3627 不羁·弗里德 ═════════
// 921。p.w[0]：当回合免异常、减伤；p.w[1]：当回合免能力下降、增伤
SOULMARK(921, hooks({H_ROUND_START, H_PRE, H_ST_TRY, H_DOWN, H_DROP_TRY, H_UP, H_TURN_END}), sm_921) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: case H_TURN_END: p.w[0] = p.w[1] = 0; break;
    case H_PRE:
      if (b.cx.atk == o) { if (acted_first(b, o)) p.w[0] = 1; break; }
      if (b.cx.atk != me) break;
      if (acted_first(b, me)) p.w[1] = 1;
      if (b.cx.cat != ATTR) dispel(b, me, o);
      break;
    case H_ST_TRY: if (p.w[0]) b.st.immune = 1; break;
    case H_DOWN: if (p.w[0] && foe_atk(b, me)) b.cx.down += 50; break;
    case H_DROP_TRY: if (p.w[1]) b.deny = 1; break;
    case H_UP: if (p.w[1] && my_atk(b, me)) b.cx.up += 50; break;
  }
}
static void double_up(B& b, int me) { for (int i = 0; i < 6; i++) if (P(b, me).stage[i] > 0) boost(b, me, i, P(b, me).stage[i]); }
FX_USE(1253) { kill_fx(b, me, 1253); }
FX_ON(1253, H_KILL) { double_up(b, me); }

// ═════════ 4974 髓影·多尔西斯 ═════════
// 2175。p.w[0]：当回合减伤；p.w[1]：瘫痪已改为 2 回合
SOULMARK(2175, hooks({H_ROUND_START, H_PRE, H_DOWN, H_USE_END, H_BATTLE_END}), sm_2175) {
  const int o = opp(me);
  const int turns = p.w[1] ? 2 : 1;
  switch (h) {
    case H_ROUND_START: p.w[0] = 0; break;
    case H_PRE: if (b.cx.atk == o && b.cx.cat != ATTR) p.w[0] = 1; break;
    case H_DOWN: if (p.w[0] && foe_atk(b, me)) b.cx.down += 25; break;
    case H_USE_END:
      if (!b.cx.on || b.cx.atk != o || p.hp <= 0) break;
      if (b.cx.cat != ATTR) {
        if (b.s[me].atk_taken > 300) inflict(b, me, o, S_PALSY, 100, turns);
        else if (b.s[me].atk_taken < 300) heal_frac(b, me, 1, 4);
      } else if (inflict(b, me, o, S_PALSY, 100, turns) != INF_OK) { dispel(b, me, o); inflict(b, me, o, S_CONFUSE); }
      break;
    case H_BATTLE_END:
      if (p.hp > 0 && has_st(b, me, S_PALSY)) {
        const int n = p.status[S_PALSY] * 2;
        cure(b, me, bit(S_PALSY));
        if (put_st(b, me, S_OVERCLOCK, n)) p.w[1] = 1;
      }
      break;
  }
}
FX_USE(1157) {
  const int o = opp(me);
  int k = clear_up(b, me, o); k += clear_up(b, me, me); k += clear_down(b, me); k += clear_down(b, o);
  if (k) seal_any(b, o, a[0]);
}

// ═════════ 4430 极光仙子 ═════════
// 1645。p.w[0]：当回合附加威力；p.w[1]：本回合使用过攻击技能
SOULMARK(1645, hooks({H_ROUND_START, H_POWER, H_AFTER, H_NOT_KILL, H_KILL}), sm_1645) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = p.hp < P(b, o).hp ? (i16)std::min(200, std::abs(P(b, o).hpmax - p.hpmax)) : 0; p.w[1] = 0; break;
    case H_POWER: if (p.w[0] && b.cx.atk == me && b.cx.cat != ATTR) b.cx.power = (i16)(b.cx.power + p.w[0]); break;
    case H_AFTER: if (b.cx.atk == me && b.cx.cat != ATTR) { p.w[1] = 1; if (b.cx.dealt > 0) heal(b, me, b.cx.dealt / 2); } break;
    case H_NOT_KILL: if (p.w[1]) boost(b, me, SPA, 2); break;
    case H_KILL: if (p.w[1]) add_fx(b, me, J_SEALNEXT, -1, -1, TF_SIDE | TF_KEEP); break;
  }
}
FX_ON(J_SEALNEXT, H_OPP_ENTER) { del_fx(b, me, t); seal_attr(b, opp(me), 1); }
FX_USE(1177) { double_up(b, me); }
FX_USE(1333) { if (has_up(b, me)) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1871) { if (P(b, me).hp < P(b, opp(me)).hp) { reshield(b, me, 1871, std::abs(P(b, opp(me)).hpmax - P(b, me).hpmax)); add_fx(b, me, 1871, -1, -1, 0, {}); } }
FX_ON(1871, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_WHILE(1590, H_PRE) { if (b.cx.atk == me && P(b, me).hp < P(b, opp(me)).hp) b.cx.must_crit = 1; }

// ═════════ 4709 原始预言·吉尼亚斯 ═════════
// 1912。p.w[0]：当回合体力低于 1/2
SOULMARK(1912, hooks({H_ROUND_START, H_DMG_PRE, H_KILL}), sm_1912) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = hp_below(b, me, 1, 2); break;
    case H_DMG_PRE:
      if (!p.w[0] || b.cx.atk != me) break;
      if (inflict(b, me, o, S_PARA) != INF_OK && P(b, o).hp > 0 && !hp_guard(b, o)) {
        Pet& y = P(b, o);
        const i32 hx = std::max<i32>(1, (i32)p.hpmax * y.hp / y.hpmax), hy = std::max<i32>(1, (i32)y.hpmax * p.hp / p.hpmax); p.hp = (i16)hx; y.hp = (i16)hy;
        TR("    体力百分比对调：[%d] %d，[%d] %d", me, hx, o, hy);
      }
      break;
    case H_KILL:
      if (has_st(b, o, S_PARA)) {
        const u64 m = P(b, o).stmask & ST_RAND;
        add_fx(b, me, J_HANDST, -1, -1, TF_SIDE | TF_KEEP, {(int)(m & 0x7fff), (int)(m >> 15 & 0x7fff), (int)(m >> 30 & 0x7fff), (int)(m >> 45 & 0x7fff)});
      }
      break;
  }
}
FX_ON(J_HANDST, H_OPP_ENTER) {
  u64 m = 0; for (int i = 0; i < 4; i++) m |= (u64)(u16)t.a[i] << (15 * i);
  del_fx(b, me, t);
  for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) inflict(b, me, opp(me), i);
}
FX_USE(631) { if (a[0] ? clear_down(b, me) : clear_up(b, me, opp(me))) next_fx(b, me, 1010, 1, {a[1]}); }
FX_WHILE(415, H_AFTER) { if (my_hit(b, me) && b.cx.dealt > a[0]) heal(b, me, a[1]); }
FX_USE(2196) { inflict(b, me, me, a[1], a[0]); }
FX_USE(997) { if (hp_below(b, me, 1, a[0])) heal_hit(b, me, frac(b, me, 1, a[1])); }
FX_USE(1836) { turns_fx(b, me, 1836, a[0], {a[1], a[2]}); }
FX_ON(1836, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  if (hp_below(b, me, 1, t.a[1])) pct_max(b, me, opp(me), 2, t.a[0]); else drain_pct(b, me, 1, t.a[0]);
}

// ═════════ 可学技能补充 ═════════
FX_USE(21) { react_fx(b, me, 21, rnd(b, a[0], a[1]), {a[2]}); }
FX_ON(21, H_AFTER) { if (foe_atk(b, me) && b.cx.dealt > 0 && P(b, me).hp > 0) fix_dmg(b, me, opp(me), b.cx.dealt / t.a[0]); }
FX_USE(45) { react_fx(b, me, 45, a[0]); }
FX_ON(45, H_POWER) { if (foe_atk(b, me) && b.cx.cat == PHY) b.cx.def_val = stat_val(b, opp(me), DEF); }
FX_USE(51) { turns_fx(b, me, 51, a[0]); }
FX_ON(51, H_POWER) { if (my_atk(b, me) && b.cx.cat == PHY) b.cx.atk_val = stat_val(b, opp(me), ATK); }
FX_USE(535) { react_fx(b, me, 535, a[0]); }
FX_ON(535, H_AFTER) { if (foe_atk(b, me) && b.cx.hit) { boost(b, me, DEF, 1); boost(b, me, SPD, 1); } }
FX_USE(595) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) for (int i = 0; i < 6; i++) if (a[2 + i] < 0) drop(b, me, opp(me), i, -a[2 + i]); }
FX_USE(676) { next_fx(b, me, 676, a[0], {a[1]}); }
FX_ON(676, H_DMG_PRE) { if (my_atk(b, me)) pct_dmg(b, me, opp(me), (panel_val(b, me, DEF) + panel_val(b, me, SPD)) * t.a[0] / 100); }
FX_WHILE(918, H_AFTER) { if (my_hit(b, me) && b.cx.dealt < a[0]) count_fx(b, me, J_NEXTUP, a[1], {a[2]}); }
FX_USE(965) { turns_fx(b, me, 965, a[0], {a[1]}); }
FX_ON(965, H_AFTER) { if (my_atk(b, me) && b.cx.hit) drop_all(b, me, opp(me), t.a[0]); }
FX_WHILE(1006, H_AFTER) { if (my_hit(b, me) && b.cx.dealt > a[0]) next_fx(b, me, 48, a[1]); }
FX_USE(1144) { const int v = rnd(b, a[0], a[1]); fix_dmg(b, me, opp(me), v); heal(b, me, v); }
FX_USE(1345) {
  hp_zero(b, me, me);
  if (!rand_st(b, me, a[1], a[0], ST_CTRL)) pct_max(b, me, opp(me), 1, a[2]);
}
FX_USE(1509) { drop_all(b, me, opp(me), a[0]); pp_zero_rand(b, me, opp(me), a[1]); }
FX_MISS(1509) {
  hp_zero(b, me, me); drop_all(b, me, opp(me), 1);
  add_fx(b, opp(me), J_PP3, -1, 3, TF_SIDE);
}
FX_ON(J_PP3, H_USE_END) {
  if (b.cx.atk != me) return;
  if (b.cx.slot >= 0) pp_sub(b, me, b.cx.slot, 2);
  use_cnt(b, me, t);
}
FX_USE(2233) { react_fx(b, me, 2233, a[0], {a[1], a[2]}); }
FX_ON(2233, H_USE_END) {
  const int o = opp(me);
  if (b.cx.atk != o) return;
  const int k = __builtin_popcountll(P(b, o).stmask & ST_RAND) / std::max<int>(1, t.a[0]);
  if (k) fix_dmg(b, me, o, k * t.a[1]);
}
}  // namespace seer
