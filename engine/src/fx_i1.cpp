
#include "fx_g.h"
namespace seer {
namespace {
enum : int {
  I_TALISMAN = 5540, I_NEXT_PRIO, I_HONU, I_MOON, I_DOUBLE, I_ATK_PRIO, I_CUT,
};
bool selected_attack(B& b, int me) {
  const SkillDef* s = chosen(b, me);
  return s && s->cat != ATTR;
}
int seals(B& b, int side) {
  const Timed* t = find_fx(b, side, I_TALISMAN);
  return t ? t->a[0] : 0;
}
void put_seal(B& b, int side, int n) {
  const int count = std::min(4, seals(b, side) + n);
  add_fx(b, side, I_TALISMAN, -1, -1, TF_KEEP | TF_MARK, {count});
}
bool release_seals(B& b, int side, int n) {
  Timed* t = find_fx(b, side, I_TALISMAN);
  if (!t || t->a[0] < n) return false;
  del_fx(b, side, *t);
  return true;
}
}  // namespace

// 龙焉。选择时推进轮舞，实际出手才影响下回合免控。冥龙之契由龙琰的 1914 负责。
SOULMARK(1598, hooks({H_ROUND_START, H_PRIO, H_ST_TRY, H_ST_REFL, H_UP, H_AFTER, H_BATTLE_END}), sm_1598) {
  switch (h) {
    case H_ROUND_START:
      p.w[2] = p.w[1] ? 0 : b.turn; p.w[1] = p.w[3] = 0;
      if (selected_attack(b, me)) p.w[0] ^= 1;
      break;
    case H_PRIO: if (selected_attack(b, me)) b.prio[me] += p.w[0] ? -1 : 1; break;
    case H_ST_TRY: if (p.w[2] == b.turn) { b.st.immune = 1; p.w[3]++; } break;
    case H_ST_REFL: if (p.w[2] == b.turn && p.w[3]) p.w[3]--; break;  // 反弹优先，不算通过免疫挡下
    case H_UP: if (my_atk(b, me) && p.w[0]) b.cx.up += 50; break;
    case H_AFTER:
      if (my_atk(b, me)) { p.w[1] = 1; if (!p.w[0]) drain_pct(b, me, 1, 3); }
      break;
    case H_BATTLE_END:
      if (p.w[2] != b.turn) break;
      if (p.w[3]) heal_frac(b, me, p.w[3], 3);
      else for (int i = 0; i < 5; i++) if (p.sk[i] && SK[p.sk[i]].cat != ATTR) pp_add(b, me, i, 2);
      break;
  }
}
FX_USE(1030) { if (send_down(b, me, 1)) inflict(b, me, opp(me), a[0]); }
FX_USE(1145) { boost_all(b, me, a[0]); boost_all(b, opp(me), a[0]); }
FX_USE(1059) {
  give_all(b, me); rand_st(b, me, a[1], a[0], ST_CTRL);
  add_fx(b, me, 1059, -1, -1, TF_SIDE, {a[2], a[3], a[4]});
}
FX_ON(1059, H_ENTER) {
  const int n = t.a[0], up = t.a[1], prio = t.a[2];
  del_fx(b, me, t);
  add_fx(b, me, 1010, n, -1, TF_ROUND, {up}, 1059);
  add_fx(b, me, BK_PRIO, n, -1, TF_ROUND, {prio}, 1059);
}

// 寂娆。PP 在回合开始时取值，防止技能中途被扣 PP 后同时拿到先制和免消耗。
SOULMARK(1783, hooks({H_ROUND_START, H_PRIO, H_PRE, H_UP, H_AFTER}), sm_1783) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = full_hp(b, me) ? (foe_nemesis(b, me) ? 2 : 1) : 0;
      p.w[1] = full_hp(b, o) ? (type_mul(p.type, P(b, o).type) > 1 ? 100 : 50) : 0;
      p.w[2] = 0;
      for (int i = 0; i < 5; i++) if (p.pp[i] == p.ppmax[i]) p.w[2] |= 1 << i;
      break;
    case H_PRIO: if (chosen(b, me) && (p.w[2] >> b.s[me].arg & 1)) b.prio[me]++; break;
    case H_PRE: if (b.cx.atk == me && b.cx.slot >= 0 && !(p.w[2] >> b.cx.slot & 1)) b.cx.no_pp = 1; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += p.w[1]; break;
    case H_AFTER: if (my_atk(b, me) && p.w[0]) drain_pct(b, me, p.w[0], 5); break;
  }
}
FX_USE(819) {
  if (!b.s[me].atk_taken) {
    const int v = panel_val(b, me, a[0]) * a[1] / 100;
    pct_dmg(b, me, opp(me), v); heal(b, me, v);
  }
}
FX_USE(1838) { if (any_st(b, opp(me))) bind_fx(b, me, BK_ATTR_FX_OFF, a[0], {}, 1838); }
FX_USE(1353) { turns_fx(b, me, 1353, a[0], {a[1], a[2]}); }
FX_ON(1353, H_DMG_PRE) {
  if (b.cx.atk == me && !(acted_first(b, me) && inflict(b, me, opp(me), t.a[1], t.a[0]) == INF_OK)) dispel(b, me, opp(me));
}
FX_USE(1286) { kill_fx(b, me, 1286); }
FX_ON(1286, H_KILL) { pp_add_all(b, me, 99); }

// 幽美。诡符绑定目标，离场保留。仅主动切换扣血，扣除不是伤害。
FX_ON(I_TALISMAN, H_LEAVE, H_POWER) {
  if (h == H_POWER) { if (foe_atk(b, me)) b.cx.crit_dmg += 15 * t.a[0]; }
  else if (voluntary(b, me)) cost_hp(b, me, 50 * t.a[0]);
}
SOULMARK(1747, hooks({H_APPEAR, H_ROUND_START, H_DOWN, H_BATTLE_END}), sm_1747) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      if (clear_up(b, me, o) && inflict(b, me, o, S_FEAR) != INF_OK) inflict(b, me, o, S_BIND);
      break;
    case H_ROUND_START: p.w[0] = !has_up(b, me); break;
    case H_DOWN: if (foe_atk(b, me) && p.w[0]) b.cx.down += 50; break;
    case H_BATTLE_END:
      if (p.fresh && b.s[o].switched) put_seal(b, o, 1);
      if (has_up(b, me)) heal_frac(b, me, 1, 3);
      break;
  }
}
FX_USE(2042) {
  const int o = opp(me);
  if (!has_round_fx(b, o)) put_seal(b, o, a[1]);
  else if (dispel(b, me, o)) inflict(b, me, o, a[0]);
}
FX_WHILE(2043, H_PRIO) { if (seals(b, opp(me)) >= 2) b.prio[me]++; }
FX_USE(2044) { if (!any_st(b, opp(me))) put_seal(b, opp(me), a[0]); }
FX_USE(2045) {
  const int count = seals(b, opp(me));
  if (!b.cx.crit && count) count_fx(b, me, I_NEXT_PRIO, a[0], {count * a[1]});
}
FX_ON(I_NEXT_PRIO, H_PRIO, H_PRE) {
  if (h == H_PRIO) { if (selected_attack(b, me)) b.prio[me] += t.a[0]; }
  else if (my_atk(b, me)) use_cnt(b, me, t);
}
FX_USE(2046) { if (b.cx.crit) heal_frac(b, me, seals(b, opp(me)) * a[0], a[1]); }
FX_USE(2047) { if (steal_up(b, me, opp(me))) bind_fx(b, me, BK_ATTR_FX_OFF, a[0], {}, 2047); }
FX_WHILE(2048, H_AFTER) {
  if (my_atk(b, me) && fx_ok(b) && b.cx.dealt < a[0]) {
    const int n = a[1] + (release_seals(b, opp(me), a[2]) ? a[3] : 0);
    add_fx(b, me, E_IMM_ST_SIDE, -1, n, TF_SIDE, {}, 2048);
  }
}
FX_WHILE(2049, H_AFTER) {
  if (my_atk(b, me) && fx_ok(b) && b.cx.dealt > a[0]) {
    if (release_seals(b, opp(me), a[2])) true_dmg(b, me, opp(me), a[1]);
    else fix_dmg(b, me, opp(me), a[1]);
  }
}

// 神裁·雷伊、神决·盖亚
SOULMARK(1968, hooks({H_AFTER}), sm_1968, 0, hooks({H_AFTER})) {
  if (!my_atk(b, me) || b.cx.dealt <= 0) return;
  if (full_hp(b, me)) inflict(b, me, opp(me), S_PARA, 30 + b.cx.dealt / 100 * 10);
  else heal(b, me, b.cx.dealt / 2, true);
}
SOULMARK(1969, hooks({H_ROUND_START, H_DMG_PRE, H_UP, H_NEW_END}), sm_1969) {
  switch (h) {
    case H_ROUND_START: p.w[0] = has_up(b, me) || has_down(b, me) || any_st(b, me) ? 2 : 1; break;
    case H_DMG_PRE: if (my_atk(b, me)) fix_dmg(b, me, opp(me), 100 * p.w[0]); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 25 * p.w[0]; break;
    case H_NEW_END: heal(b, me, 100 * p.w[0]); break;
  }
}

// 流荧·雪、金古德
SOULMARK(1663, hooks({H_AFTER, H_BATTLE_END}), sm_1663) {
  const int o = opp(me);
  const bool frozen = has_st(b, o, S_FROSTBITE);
  if (h == H_AFTER) { if (b.cx.atk == me && frozen) inflict(b, me, o, S_FREEZE, 50); }
  else {
    inflict(b, me, o, S_FROSTBITE);
    if (frozen) drop_all(b, me, o, 1);
  }
}
SOULMARK(1643, hooks({H_ROUND_START, H_UP, H_AFTER}), sm_1643) {
  if (h == H_ROUND_START) p.w[0] = !any_st(b, opp(me));
  else if (h == H_UP) { if (my_atk(b, me)) b.cx.up += 50; }
  else if (b.cx.atk == me && p.w[0]) inflict(b, me, opp(me), S_FEAR, b.cx.cat == ATTR ? 40 : 80);
}

// 霍努努。把触发伤害拆成两个 16 位参数，避免高伤害截断。
SOULMARK(2152, hooks({H_PRE, H_AFTER}), sm_2152) {
  if (b.cx.atk != me) return;
  if (h == H_PRE) {
    if (acted_first(b, me)) b.cx.must_crit = 1;
    else dispel(b, me, opp(me));
  } else if (my_atk(b, me) && b.cx.crit && b.cx.dealt > 0) {
    kill_fx(b, me, I_HONU, {b.cx.dealt & 32767, b.cx.dealt >> 15});
  }
}
FX_ON(I_HONU, H_KILL, H_ENTER) {
  const int lo = t.a[0], hi = t.a[1];
  if (h == H_KILL) add_fx(b, opp(me), I_HONU, -1, -1, TF_SIDE, {lo, hi}, 2152);
  else if (t.fl & TF_SIDE) { del_fx(b, me, t); fix_dmg(b, opp(me), me, hi * 32768 + lo); }
}

// 巨噬晶魔、巨爵·克雷特、月华
SOULMARK(1623, hooks({H_ROUND_START, H_BATTLE_END}), sm_1623) {
  const int o = opp(me);
  if (h == H_ROUND_START) { if (p.hp > P(b, o).hp) inflict(b, me, o, S_FEAR, 50); }
  else {
    pct_dmg(b, me, o, (p.hpmax - p.hp) / 2);
    if (p.hp > P(b, o).hp) heal_frac(b, me, 1, 3);
  }
}
SOULMARK(1721, hooks({H_PRE, H_BATTLE_END}), sm_1721) {
  if (h == H_PRE) { if (my_atk(b, me)) b.cx.no_pp = 1; }
  else if (any_st(b, me)) inflict(b, me, opp(me), S_FEAR, 50);
  else pp_add_all(b, me, 1);
}
SOULMARK(1674, hooks({H_APPEAR, H_LEAVE, H_UP}), sm_1674) {
  if (h == H_APPEAR) add_shield(b, me, 300);
  else if (h == H_LEAVE) { if (!bench_ally(b, me)) add_fx(b, me, I_MOON, -1, -1, TF_SIDE); }
  else if (my_atk(b, me)) b.cx.up += type_mul(p.type, P(b, opp(me)).type) > 1 ? 100 : 50;
}
FX_ON(I_MOON, H_APPEAR) { del_fx(b, me, t); add_cover(b, me, 300); }

// 亚巴兰托
SOULMARK(2148, hooks({H_ROUND_START, H_UP, H_BATTLE_END}), sm_2148) {
  const int o = opp(me);
  if (h == H_ROUND_START) {
    p.w[0] = has_st(b, o, S_BURN);
    if (!p.w[0]) boost_all(b, me, 1);
  } else if (h == H_UP) { if (my_atk(b, me) && p.w[0]) b.cx.up += 100; }
  else if (has_up(b, me) && inflict(b, me, o, S_BURN, 50) != INF_OK) inflict(b, me, o, S_ASH);
}

// 黛西。下回合判定用魂印状态，不挂可消除的技能效果。
SOULMARK(1131, hooks({H_DMG_PRE, H_AFTER, H_NOT_KILL}), sm_1131) {
  if (h == H_DMG_PRE) {
    if (my_atk(b, me)) {
      p.w[0] = b.turn;
      if (p.v[0] < 3) { p.v[0]++; fix_dmg(b, me, opp(me), p.hpmax / 3); }
    }
  } else if (h == H_AFTER) {
    if (foe_atk(b, me) && b.cx.dealt > 0) add_fx(b, me, I_DOUBLE, 1, -1, TF_DELAY);
  } else if (p.w[0] == b.turn) add_fx(b, me, 58, 1, -1, 0, {}, 1131);
}
FX_ON(I_DOUBLE, H_UP) { if (my_atk(b, me)) dmg_up(b, 100); }

// 马瑞娜、萨普戴伊、卡斯珀
SOULMARK(1109, hooks({H_ROUND_START, H_AFTER}), sm_1109) {
  const int o = opp(me);
  if (h == H_ROUND_START) {
    inflict(b, me, o, S_FROSTBITE, 50); inflict(b, me, me, S_FROSTBITE, 50);
  } else if (my_atk(b, me) && b.cx.hit) {
    if (has_st(b, o, S_FROSTBITE)) drop_all(b, me, o, 1);
    if (has_st(b, me, S_FROSTBITE)) { add_shield(b, me, 250); add_cover(b, me, 250); }
  }
}
SOULMARK(1641, hooks({H_PRE, H_DMG_PRE, H_UP}), sm_1641) {
  if (b.cx.atk != me) return;
  if (h == H_PRE) { if (p.v[0] < 10) p.v[0]++; }
  else if (my_atk(b, me)) {
    if (h == H_UP) b.cx.up += 20 * p.v[0];
    else fix_dmg(b, me, opp(me), 50 * p.v[0]);
  }
}
SOULMARK(1563, hooks({H_ROUND_START, H_ONHIT, H_UP, H_AFTER}), sm_1563) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = (p.hp > P(b, o).hp) - (p.hp < P(b, o).hp); break;
    case H_ONHIT: if (b.cx.atk == me && p.w[0] < 0) inflict(b, me, o, S_BLIND); break;
    case H_UP: if (my_atk(b, me) && p.w[0] > 0) b.cx.up += 50; break;
    case H_AFTER:
      if (my_atk(b, me) && b.cx.hit) {
        const int v = panel_val(b, me, ATK) / 2;
        pct_dmg(b, me, o, v); if (any_st(b, o)) heal(b, me, v);
      }
      break;
  }
}

// 奎因、德莱斯顿
SOULMARK(940, hooks({H_PRE, H_DMG_PRE}), sm_940) {
  if (b.cx.atk != me) return;
  if (acted_first(b, me)) {
    if (h == H_DMG_PRE) drain_pct(b, me, 1, hp_below(b, me, 1, 2) ? 3 : 4);
  } else if (h == H_PRE) {
    b.cx.must_crit = 1;
    add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {1}, 940);
  }
}
SOULMARK(1028, hooks({H_PRE, H_AFTER}), sm_1028) {
  if (!my_atk(b, me)) return;
  if (h == H_PRE) {
    if (chance(b, 100 - 25 * p.w[0])) b.cx.must_crit = 1;
    if (p.w[0] < 4) p.w[0]++;
  } else if (b.cx.crit) pp_zero_rand(b, me, opp(me), 1);
  else add_fx(b, me, I_ATK_PRIO, 1, -1, TF_DELAY);
}
FX_ON(I_ATK_PRIO, H_PRIO) { if (selected_attack(b, me)) b.prio[me]++; }

// 四九幻曦、凯布利
SOULMARK(873, hooks({H_ROUND_START, H_BATTLE_END}), sm_873) {
  if (h == H_ROUND_START) add_shield(b, me, std::max(0, 180 - b.s[me].shield));
  else if (has_shield(b, me)) add_fx(b, me, I_CUT, 1, -1, TF_DELAY, {27}, 873);
  else drain_fix(b, me, 180);
}
SOULMARK(1327, hooks({H_AFTER, H_BATTLE_END}), sm_1327) {
  if (h == H_AFTER) {
    if (foe_atk(b, me) && b.cx.dealt > 0 && b.cx.dealt * 4 < p.hpmax &&
        inflict(b, me, opp(me), S_STONE) != INF_OK) pp_sub_all(b, opp(me), 1);
  } else if (hp_above(b, me, 1, 2)) add_fx(b, me, E_IMM_ST, 1, -1, TF_DELAY, {}, 1327);
  else if (hp_below(b, me, 1, 2)) add_fx(b, me, I_CUT, 1, -1, TF_DELAY, {50}, 1327);
}
FX_ON(I_CUT, H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }
}  // namespace seer
