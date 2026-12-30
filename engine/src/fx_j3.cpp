// 第 3 组（j3）27 只精灵的魂印和技能效果。依据不足、内核缺口记在 docs/近似/j3.md
#include "fx_g.h"
namespace seer {
namespace {

enum MarkJ3 : int {
  X_HUOYAO = 5800,   // 己方：佑灵灼火，a0 层数
  X_STIMM = 5801,    // 己方：当回合免疫异常
  X_UPNEXT = 5802,   // 下回合造成的攻击伤害提升 a0%
  X_DODGE = 5803,    // 闪避对手攻击，a0=概率
  X_SURGEHIT = 5804, // 下一次攻击获得奔涌之潮
  X_SURGE = 5805,    // 当回合攻击带奔涌之潮
  X_NODISPEL = 5806, // 回合类效果无法被消除
  X_PRION = 5807,    // 下 a0 次技能先制 +a1；a2=获得时的回合
  X_ASHIF = 5808,    // 本回合结束时“免疫下 1 次攻击”还没用掉则令对手焚烬
  X_PEACE = 5809,    // 己方：和平对抗
  X_PEACEEND = 5810, // 己方：和平对抗本回合结束
  X_NOPOT = 5811,    // 己方：体力药剂增血失效
  X_NEXTDODGE = 5812,// 己方下只出场精灵 a0 回合内 a1% 闪避对手攻击技能
  X_MAZE = 5813,     // 持有者陷入失心迷阵
  X_MAZEEND = 5814,  // 失心迷阵解除后的下一回合
  X_BLOCKATK = 5818, // 免疫下 n 次攻击伤害
  X_NEXTCURSE = 5819,// 己方下只出战精灵进入诅咒
  X_NEXTUPS = 5820,  // 己方下只出场精灵获得能力提升 a0～a5
  X_NEXTFEAR = 5821, // 对方下只出战精灵：3766 击败时效果。挂在 3766 一方，a0=1 害怕、2 全属性-1
  X_NEXTFEARA = 5822,// 同上（觉醒形态）：未害怕则吸取能力并延续
};

int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
void full_reset(B& b, int me) { Pet& p = P(b, me); p.hp = p.hpmax; pp_add_all(b, me, 99); cure(b, me); }
bool is_robo(int id) { return (id >= 4825 && id <= 4831) || id == 4833; }   // 铁甲小宝联动
u64 curse_bits(B& b, int me) { return P(b, me).stmask & (bit(S_CURSE) | bit(S_CURSE_FIRE) | bit(S_CURSE_DEATH) | bit(S_CURSE_WEAK)); }
void add_layers(B& b, int side, int n) { if (n <= 0) return; Timed* t = find_fx(b, side, X_HUOYAO); if (!t) t = &mark_fx(b, side, X_HUOYAO, TF_SIDE | TF_KEEP, {0}); t->a[0] = (i16)std::min(7, t->a[0] + n); }
bool all_faith(B& b, int side) { Side& s = b.s[side]; for (int i = 0; i < s.n; i++) if (alive(s.pet[i]) && !faith(b, side, i)) return false; return true; }
bool only_faith(B& b, int side, bool has) { Side& s = b.s[side]; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i]) && (faith(b, side, i) != 0) == has) return false; return true; }
int mousi(B& b, int side, int i) { const Timed* t = pet_mark(b, side, i, X_MOUSI); return t ? t->a[0] : 0; }
void set_mousi(B& b, int side, int i, int m) { if (Timed* t = pet_mark(b, side, i, X_MOUSI)) t->a[0] = (i16)m; else mark_at(b, side, i, X_MOUSI, TF_KEEP, {m}); }
void qi_own(B& b, int me, int k) { if (k == 0) count_fx(b, me, E_IMM_ST_N, 1); else if (k == 1) count_fx(b, me, X_BLOCKATK, 1); else if (k == 2) imm_atk_n(b, me, 1); }
int qi_stage(B& b, int me) { const Timed* t = find_fx(b, me, X_QI); return t ? t->a[0] : 0; }

}  // namespace

// ═════════ 4627 赫斯提亚 ═════════
// w0 当回合“使用技能后令对手束缚并特防、速度-1”的回合号
SOULMARK(1833, hooks({H_HIT, H_APPEAR, H_ROUND_START, H_AFTER, H_DEFEATED2}), sm_1833) {
  const int o = opp(me);
  switch (h) {
    case H_HIT:
      if (!foe_atk(b, me)) break;
      if (has_st(b, me, S_BURN)) {
        if (chance(b, 70)) { b.cx.dodge = 1; if (real_st(b, me, S_BURN)) p.status[S_BURN] = (i8)std::max<int>(p.status[S_BURN], std::min(7, p.status[S_BURN] + 2)); }
      } else { inflict(b, me, me, S_BURN, 100, 3); inflict(b, me, o, S_BURN, 100, 3); }
      break;
    case H_ROUND_START:
      if (has_st(b, me, S_BURN)) { const int n = real_st(b, me, S_BURN) ? p.status[S_BURN] : 1; boost(b, me, SPA, n); boost(b, me, SPEED, n); }
      p.w[0] = has_st(b, o, S_BURN) ? 0 : b.turn;
      break;
    case H_AFTER:
      if (b.cx.atk == me && p.w[0] == b.turn) { inflict(b, me, o, S_BIND); drop(b, me, o, SPD, 1); drop(b, me, o, SPEED, 1); }
      break;
    case H_DEFEATED2: {                                     // 炙光火种：对手击败赫斯提亚后
      if (P(b, o).hp <= 0) break;
      dispel(b, me, o); inflict(b, me, o, S_ASH);
      if (real_st(b, me, S_BURN)) { const int n = p.status[S_BURN]; cure(b, me, bit(S_BURN)); add_layers(b, me, n); }
      break;
    }
  }
}
FX_ON(X_HUOYAO, H_VALID) {                                  // 对手对赫斯提亚以外的精灵使用攻击技能时消耗 1 层
  if (!foe_atk(b, me) || P(b, me).sm == 1833 || t.a[0] <= 0) return;
  t.a[0]--; add_fx(b, me, X_STIMM, 1, -1, 0); inflict(b, me, opp(me), S_BURN);
}
FX_ON(X_STIMM, H_ST_TRY) { b.st.immune = 1; }
FX_USE(2081) { if (!any_st(b, opp(me))) pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(2146) {
  const int o = opp(me); const int mine = real_st(b, me, S_BURN) ? P(b, me).status[S_BURN] : 0, his = real_st(b, o, S_BURN) ? P(b, o).status[S_BURN] : 0;
  cure(b, me, bit(S_BURN)); cure(b, o, bit(S_BURN));
  add_layers(b, me, mine * a[0]);
  if (his) next_fx(b, me, X_UPNEXT, 1, {his * a[1]});
}
FX_ON(X_UPNEXT, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }
FX_USE(2147) {
  const int o = opp(me); Timed* t = find_fx(b, me, X_HUOYAO); const int layers = t ? t->a[0] : 0; if (!layers) return;
  t->a[0] = 0; const bool burned = has_st(b, o, S_BURN);
  for (int i = 0; i < layers && P(b, o).hp > 0; i++) {
    if (burned) { const u8 keep = b.dot; b.dot = 1; lose_hp(b, o, P(b, o).hpmax / 8, me, K_TRUE); b.dot = keep; }   // 与异常扣血同一路径（core st_dot）
    else drain_pct(b, me, 1, 8, true);
  }
}
FX_USE(1582) {
  const bool x = inflict(b, me, opp(me), S_BURN) == INF_OK, y = inflict(b, me, me, S_BURN) == INF_OK;
  if (!x && !y) { reshield(b, me, 1582, 300); add_fx(b, me, 1582, -1, -1, 0, {}); }
}
FX_ON(1582, H_SHIELD_LOST) { del_fx(b, me, t); }

// ═════════ 4525 二郎神 ═════════
// v0 害怕阈值（0～300）v1 限定法天象地已用 v2 阈值满 300 已触发；w0 法天象地·君持续到第几回合 w1 当回合对手属性技能无效
static void junjun(B& b, int me, Pet& p, int last) { full_reset(b, me); p.w[0] = (i16)(b.turn + last); TR("    [%d] 法天象地·君", me); }
SOULMARK(1939, hooks({H_PRE, H_PRIO, H_ROUND_START, H_VALID, H_POWER, H_AFTER, H_ST_TRY, H_KILL}), sm_1939, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_PRE: if (b.cx.atk == me) b.cx.must_hit = 1; break;
    case H_PRIO: if (p.w[0] && b.turn <= p.w[0]) b.prio[me]++; break;
    case H_ST_TRY: if (p.w[0] && b.turn <= p.w[0]) b.st.immune = 1; break;
    case H_ROUND_START: p.w[1] = has_up(b, me) ? b.turn : 0; p.w[2] = has_up(b, me) ? 0 : b.turn; break;
    case H_VALID:
      if (p.w[1] == b.turn && b.cx.atk == o && b.cx.cat == ATTR && !b.cx.invalid) { invalid_skill(b); if (b.cx.slot >= 0) pp_zero(b, me, o, b.cx.slot); }
      break;
    case H_POWER:
      if (p.w[2] == b.turn && my_atk(b, me)) b.cx.atk_val = stat_val(b, me, b.cx.cat == PHY ? ATK : SPA) + P(b, o).st[b.cx.cat == PHY ? DEF : SPD];
      break;
    case H_AFTER: {
      if (!my_atk(b, me) || !b.cx.hit) break;
      if (p.w[0] && b.turn <= p.w[0]) drain_fix(b, me, 300, true);
      const int got = heal(b, me, b.cx.dealt, true);
      if (got <= p.v[0] && inflict(b, me, o, S_FEAR) == INF_OK) break;
      p.v[0] = (i16)std::min(300, p.v[0] + 100);
      if (p.v[0] >= 300 && !p.v[2] && p.hp > 0) { p.v[2] = 1; boost_all(b, me, 1); junjun(b, me, p, 2); }        // 含当回合
      break;
    }
    case H_KILL: if (!p.v[1] && p.hp > 0) { p.v[1] = 1; junjun(b, me, p, 3); } break;   // 击败时点在回合末：覆盖之后的 3 回合
  }
}
FX_USE(775) { react_fx(b, me, 775, a[0], {a[1]}); }
FX_ON(775, H_HURT) { if (b.hu.amt > t.a[0] && b.hu.src != me && P(b, me).hp > 0) heal(b, me, P(b, me).hpmax); }
FX_USE(1424) { inflict(b, me, opp(me), a[1] ? (int)a[1] : (int)S_PARA, has_up(b, me) ? a[0] * 2 : a[0]); }
FX_USE(1462) { turns_fx(b, me, 1462, a[0], {a[1]}); }
FX_ON(1462, H_DMG_PRE) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), has_up(b, me) ? t.a[0] : t.a[0] * 2); }
FX_WHILE(1577, H_POWER) {                                   // 参数：1、最少、最多、PP 阈值、低 PP 时的上限
  if (b.cx.atk != me || b.cx.slot < 0 || n < 5) return;
  b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[1], P(b, me).pp[b.cx.slot] < a[3] ? a[4] : a[2]);
}

// ═════════ 4001 无上·万魔天尊 ═════════
// w0 出手时体力百分比 w1 本回合结束后挂“下回合闪避”的回合号
SOULMARK(1257, hooks({H_PRE, H_ONHIT, H_BLOCK, H_ST_TRY}), sm_1257) {
  const int o = opp(me);
  switch (h) {
    case H_ST_TRY: if (b.st.id == S_FEAR) b.st.immune = 1; break;
    case H_PRE: if (my_atk(b, me)) p.w[0] = (i16)((i32)p.hp * 100 / std::max<int>(1, p.hpmax)); break;
    case H_BLOCK:
      if (!foe_atk(b, me) || b.cx.dmg <= 0) break;
      { const bool mo = b.cx.crit && carries(p, 2190);       // 噬古魔怀：被致命一击时免疫概率 +50、反弹比例 -50（按加减算，推定）
        if (chance(b, mo ? 100 : 50)) { const i32 v = b.cx.dmg; block_dmg(b); if (!mo) fix_dmg(b, me, o, v / 2); }
        else plain(next_fx(b, me, X_DODGE, 1, {100})); }
      break;
    case H_ONHIT:
      if (my_atk(b, me) && inflict(b, me, o, S_FEAR, p.w[0]) != INF_OK) { heal_frac(b, me, 1, 3); plain(next_fx(b, me, BK_PRIO, 1, {1})); }
      break;
  }
}
FX_ON(X_DODGE, H_HIT) { if (foe_atk(b, me) && chance(b, t.a[0])) b.cx.dodge = 1; }
FX_USE(941) { inflict(b, me, opp(me), a[0], (i32)P(b, me).hp * 100 / std::max<int>(1, P(b, me).hpmax)); }
FX_USE(1244) { const bool d = has_down(b, opp(me)); fix_dmg(b, me, opp(me), rnd(b, d ? a[2] : a[0], d ? a[3] : a[1])); }
FX_USE(1542) {
  const int o = opp(me);
  if (has_up(b, o)) { if (steal_up(b, me, o) > 0) inflict(b, me, o, a[0]); } else drop_all(b, me, o, a[1]);
}

// ═════════ 3806 葬生魔莲 ═════════
// v0 已首次登场；v1 当前残留概率的档数（4=100%） v2 已判定的回合号 v3 判定结果；w0 对手异常 w1 对手无异常（记回合号）
SOULMARK(1081, hooks({H_ENTER, H_LETHAL, H_ROUND_START, H_PRIO, H_ONHIT, H_TURN_END}), sm_1081) {
  const int o = opp(me);
  switch (h) {
    case H_ENTER: if (!p.v[0]) { p.v[0] = 1; p.v[1] = 4; } break;
    case H_TURN_END: if (p.v[1] > 0) p.v[1]--; break;
    case H_LETHAL:
      if (b.le.kind == K_COST) break;
      if (p.v[2] != b.turn) { p.v[2] = b.turn; p.v[3] = p.v[1] > 0 && chance(b, p.v[1] * 25); }
      if (p.v[3]) b.le.keep = std::max<i16>(b.le.keep, 1);
      break;
    case H_ROUND_START: p.w[0] = any_st(b, o) ? b.turn : 0; p.w[1] = any_st(b, o) ? 0 : b.turn; break;
    case H_PRIO: if (p.w[1] == b.turn) b.prio[me]++; break;
    case H_ONHIT:
      if (b.cx.atk != me) break;
      if (p.w[0] == b.turn && b.cx.cat != ATTR) drain_pct(b, me, 1, 3, true);
      else if (p.w[1] == b.turn) inflict(b, me, o, S_FEAR, 50);
      break;
  }
}
FX_USE(1022) { if (steal_up(b, me, opp(me)) > 0) drain_fix(b, me, a[0], true); }

// ═════════ 4521 涡锋 ═════════
// v0 击败异常对手的层数（先制）；w0 害怕概率翻倍 w1 冰封概率翻倍
SOULMARK(1733, hooks({H_UP, H_PRIO, H_KILL}), sm_1733) {
  const int o = opp(me);
  switch (h) {
    case H_PRIO: b.prio[me] += p.v[0]; break;
    case H_KILL: if (P(b, o).stmask) p.v[0] = (i16)std::min(10, p.v[0] + 1); break;
    case H_UP:
      if (b.cx.extra) break;
      if (my_atk(b, me)) {
        if (inflict(b, me, o, S_FEAR, p.w[0] ? 100 : 50) == INF_OK) p.w[0] = 0; else { p.w[0] = 1; b.cx.up += 100; }
      } else if (foe_atk(b, me)) {
        if (inflict(b, me, o, S_FREEZE, p.w[1] ? 100 : 50) == INF_OK) p.w[1] = 0; else { p.w[1] = 1; drain_pct(b, me, 1, 3); }
      }
      break;
  }
}
FX_WHILE(1413, H_POWER) { if (b.cx.atk == me && chance(b, a[0])) { b.cx.must_crit = 1; b.cx.v[3] = 1; } }
FX_USE(1413) { if (!b.cx.v[3]) next_fx(b, me, BK_PRIO, a[1], {a[2]}); }
FX_USE(1924) { turns_fx(b, me, 1924, a[0], {a[1]}); }
FX_ON(1924, H_DMG_PRE) { if (b.cx.atk == me) { const int got = heal(b, me, t.a[0], true); if (got > 0) fix_dmg(b, me, opp(me), got); } }
FX_USE(1972) { fix_dmg(b, me, opp(me), a[0] * n_dead(b, opp(me))); }
FX_USE(2032) { boost_all(b, me, chance(b, 50 * n_dead(b, opp(me))) ? a[0] * 2 : a[0]); }
FX_USE(2033) { kill_fx(b, me, 2033, {a[0]}); }
FX_ON(2033, H_NOT_KILL) { pp_sub_all(b, opp(me), t.a[0]); }

// ═════════ 3529 幻世·海瑟薇 ═════════
// w0 体力低于 1/2（回合号） w1 体力高于 1/2 w2 回合开始时满体力 w3 本回合结束后把对手体力扣到 350（节点 05[20]，rpid 255947864305、257113499697）
SOULMARK(836, hooks({H_ROUND_START, H_PRIO, H_DOWN, H_AFTER, H_BATTLE_END, H_POST}), sm_836) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = hp_below(b, me, 1, 2) ? b.turn : 0; p.w[1] = hp_above(b, me, 1, 2) ? b.turn : 0; p.w[2] = full_hp(b, me) ? b.turn : 0; break;
    case H_PRIO: if (p.w[1] == b.turn && chosen(b, me) && chosen(b, me)->cat == ATTR) b.prio[me]++; break;
    case H_DOWN: if (p.w[1] == b.turn && foe_atk(b, me)) b.cx.down += p.w[2] == b.turn ? 50 : 35; break;
    case H_AFTER: if (p.w[0] == b.turn && my_atk(b, me) && b.cx.hit) drain_pct(b, me, 1, 3); break;
    case H_BATTLE_END: p.w[3] = p.hp < P(b, o).hp && P(b, o).hp > 350 ? b.turn : 0; break;
    case H_POST: if (p.w[3] == b.turn && P(b, o).hp > 350) lose_hp(b, o, P(b, o).hp - 350, me, K_COST); break;   // 旧版回合结束后（后回合），早于闪光皮神的神羽
  }
}
FX_USE(1051) { const int o = opp(me); if (P(b, o).hp > a[0]) lose_hp(b, o, P(b, o).hp - a[0], me, K_COST); }
FX_USE(1118) { react_fx(b, me, 1118, a[0], {a[1], a[2], a[3]}); }
FX_ON(1118, H_AFTER) {
  if (b.cx.atk != opp(me)) return;
  if (b.cx.cat != ATTR) inflict(b, me, opp(me), t.a[1], t.a[0]); else drop_all(b, me, opp(me), t.a[2]);
}

// ═════════ 4408 派利尔 ═════════
// w0 减伤生效的回合号（下回合）
SOULMARK(1626, hooks({H_BATTLE_END, H_PRIO, H_DOWN, H_PINK_IN}), sm_1626) {
  const int o = opp(me);
  switch (h) {
    case H_BATTLE_END: {
      Pet& q = P(b, o); if (q.hp <= 0 || p.hp <= 0) break;
      if (!hp_guard(b, o)) { const int x = p.hp, y = q.hp; p.hp = (i16)std::min<int>(y, p.hpmax); q.hp = (i16)std::min<int>(x, q.hpmax); }
      if (p.hp > q.hp) { inflict(b, me, o, S_SILENCE); cure(b, me); } else if (p.hp < q.hp) p.w[0] = (i16)(b.turn + 1);
      break;
    }
    case H_PRIO: if (p.w[0] == b.turn && chosen(b, me) && chosen(b, me)->cat != ATTR) b.prio[me]++; break;
    case H_DOWN: if (p.w[0] == b.turn && foe_atk(b, me)) b.cx.down += 50; break;
    case H_PINK_IN: if (p.w[0] == b.turn) b.pk.amt -= b.pk.amt / 2; break;
  }
}
FX_USE(990) { if (dispel(b, me, opp(me))) fix_dmg(b, me, opp(me), a[0]); }
FX_WHILE(1465, H_POWER) { if (b.cx.atk == me && b.cx.acted_first && chance(b, 50)) { b.cx.must_crit = 1; b.cx.v[3] = 1; } }
FX_USE(1465) { if (b.cx.acted_first && !b.cx.v[3]) drop_all(b, me, opp(me), a[0]); }
FX_USE(1844) { const Pet& q = P(b, opp(me)); pct_dmg(b, me, opp(me), (q.hpmax - q.hp) * a[0] / 100); }

// ═════════ 4814 娜诺 ═════════
// w0 减粉百分数 w1 记录回合号
SOULMARK(2006, hooks({H_ROUND_START, H_PINK_IN, H_POWER, H_BATTLE_END, H_AFTER, H_TURN_END}), sm_2006) {
  const int o = opp(me);
  const float mine = type_mul(p.type, P(b, o).type);
  switch (h) {
    case H_ROUND_START: p.w[0] = gender(b, o) == 2 ? 0 : has_up(b, o) ? 60 : 30; p.w[1] = b.turn; break;
    case H_PINK_IN: if (p.w[1] == b.turn) b.pk.amt -= b.pk.amt * p.w[0] / 100; break;
    case H_POWER: if (foe_atk(b, me) && mine < 1 && b.cx.eff > 0) b.cx.eff = 1.f / b.cx.eff; break;
    case H_BATTLE_END: if (mine > 1) { pp_add_all(b, me, 2); reverse_up(b, me, o); } break;
    case H_AFTER: if (b.cx.atk == me && mine == 1.f && inflict(b, me, o, S_BLEED) != INF_OK) dispel(b, me, o); break;
    case H_TURN_END: if (mine < 1) heal_frac(b, me, 1, 3); break;
  }
}
FX_USE(522) { react_fx(b, me, 522, a[0], {a[1]}); }
FX_ON(522, H_FLAT, H_PINK_IN) {
  if (!any_st(b, me)) return;
  if (h == H_PINK_IN) b.pk.amt = std::max(0, b.pk.amt - t.a[0]); else if (foe_atk(b, me)) b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]);
}
FX_WHILE(2205, H_POWER) { if (b.cx.atk == me && any_st(b, me)) b.cx.eff = std::max(b.cx.eff, type_mul(P(b, opp(me)).type, P(b, me).type)); }
FX_USE(2338) { if (!b.cx.acted_first) pct_dmg(b, me, opp(me), b.s[me].atk_taken * a[0] / 100); }

// ═════════ 4956 珀萝 ═════════
// w0 当回合按最优系别计算的回合号
SOULMARK(2153, hooks({H_GAME_START, H_ROUND_START, H_POWER, H_DOWN, H_AFTER, H_BATTLE_END}), sm_2153, hooks({H_GAME_START})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: if (!find_fx(b, me, X_QI)) mark_fx(b, me, X_QI, TF_SIDE | TF_KEEP, {0}); break;
    case H_ROUND_START: p.w[0] = mousi(b, o, b.s[o].act) ? b.turn : 0; break;
    case H_POWER:
      if (p.w[0] != b.turn) break;
      if (my_atk(b, me)) b.cx.eff = std::max(b.cx.eff, best_mul(p.type, P(b, o).type));
      else if (foe_atk(b, me)) b.cx.eff = std::min(b.cx.eff, worst_mul(b.cx.type, p.type));
      break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 10 * std::min(4, qi_stage(b, me)); break;
    case H_AFTER: {                                          // 致死（真正致死或谋死条件成立）时起→承→转→合→无人生还
      if (b.cx.atk != me || !b.cx.hit || b.cx.slot < 0) break;
      const int k = qi_stage(b, me); if (k > 3 || !(mousi(b, o, b.s[o].act) >> k & 1)) break;
      const i32 sid = b.cx.sk->id; Pet& q = P(b, o);
      const bool virt = k == 0 ? sid == 38592 && real_st(b, o, S_FEAR) : k == 1 ? sid == 38597 && real_st(b, o, S_BLEED) : k == 2 ? sid == 38598 && real_st(b, o, S_CURSE) : any_st(b, o);
      if (!virt && q.hp > 0) break;
      if (virt && q.hp > 0) { auto sv = b.le; b.le = {(i8)me, (u8)K_ATK, std::max<i32>(1, b.cx.dealt), 0, 1}; fire1(b, H_LETHAL, o); b.le = sv; }
      if (Timed* t = find_fx(b, me, X_QI)) t->a[0] = (i16)(k + 1);
      qi_own(b, me, k);
      break;
    }
    case H_BATTLE_END:
      if (p.w[0] != b.turn && dispel(b, me, o)) {
        for (int i = 0; i < N_STATUS; i++) if (p.stmask >> i & 1) { inflict(b, me, o, i, 100, p.status[i]); cure(b, me, bit(i)); }
      }
      break;
  }
}
FX_ON(X_BLOCKATK, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { block_dmg(b); use_cnt(b, me, t); } }
FX_WHILE(154, H_AFTER) { if (b.cx.atk == me && b.cx.hit && real_st(b, opp(me), S_BLEED)) heal(b, me, b.cx.dealt, true); }
FX_USE(2600) {
  const int o = opp(me), k = qi_stage(b, me); if (k > 3) return;
  Side& s = b.s[o]; const int cur = mousi(b, o, s.act);
  bool other = false; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) other |= (mousi(b, o, i) >> k & 1) != 0;
  if (!other || cur) { set_mousi(b, o, s.act, cur | 1 << k); return; }
  int who[24], let[24], m = 0;
  for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) for (int j = 0; j < 4; j++) if (mousi(b, o, i) >> j & 1) { who[m] = i; let[m] = j; m++; }
  const int c = rnd(b, m), j = let[c]; set_mousi(b, o, who[c], mousi(b, o, who[c]) & ~(1 << j)); set_mousi(b, o, s.act, 1 << j);
  int top = 0; for (int i = 0; i < s.n; i++) if (alive(s.pet[i])) for (int x = 0; x < 4; x++) if (mousi(b, o, i) >> x & 1) top = std::max(top, x);
  if (j >= top) for (int x = 0; x <= std::min(k, 2); x++) qi_own(b, me, x);
}
FX_USE(2601) { const SkillDef* c = chosen(b, opp(me)); if (c && b.cx.sk && c->power > b.cx.sk->power) inflict(b, me, opp(me), a[2], a[1]); }

// ═════════ 4829 卡布达超级形态 ═════════
// w0 麻痹免疫到第几回合 w1 回合开始条件（1 增伤 2 先制） w2 回合号 w3 免疫、转化异常次数 w4 刚记过次的异常（编号+1）
// 次数在尝试附加时先记上，异常真的进入了再退回：决策时 w3 就是实际次数，不留观测看不到的待结算状态
static void robo_flush(Pet& p) { p.w[4] = 0; }
SOULMARK(2019, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_UP, H_AFTER, H_ACT_END, H_BATTLE_END, H_TURN_END, H_ST_TRY, H_ST_IN}), sm_2019) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: { const int n = (i32)p.hp * 10 / (std::max<int>(1, p.hpmax) * 3); p.w[0] = n ? (i16)(b.turn + n - 1) : 0; break; }
    case H_ST_TRY:
      robo_flush(p);
      if (p.w[3] >= 4) b.st.immune = 1;
      if (b.st.id == S_PARA && p.w[0] && b.turn <= p.w[0]) { b.st.immune = 1; dispel(b, me, o); clear_up(b, me, o); }
      if (p.w[3] < 4) { p.w[3]++; p.w[4] = (i16)(b.st.id + 1); }
      break;
    case H_ST_IN: if (b.st.tgt == me && p.w[4] == b.st.id + 1) { p.w[4] = 0; p.w[3]--; } break;
    case H_ROUND_START: { robo_flush(p); p.w[1] = (i16)((has_up(b, o) ? 0 : 1) | (has_round_fx(b, o) ? 0 : 2)); p.w[2] = b.turn; break; }
    case H_PRIO: if (p.w[2] == b.turn && (p.w[1] & 2)) b.prio[me]++; break;
    case H_UP: if (p.w[2] == b.turn && (p.w[1] & 1) && my_atk(b, me)) b.cx.up += 50; break;
    case H_AFTER: robo_flush(p); if (my_atk(b, me)) drain_pct(b, me, 20 + 10 * p.w[3], 100, true); break;
    case H_ACT_END: case H_TURN_END: robo_flush(p); break;
    case H_BATTLE_END: if (p.w[2] == b.turn && p.w[1] == 3) heal_frac(b, me, 1, 3); break;
  }
}

// ═════════ 4524 孙悟空 ═════════
// v0 法天象地·圣已用；w0 当回合对手体力条件（1 高于半 2 低于半） w1 法天象地持续到第几回合 w2 回合号
SOULMARK(1738, hooks({H_DROP_TRY, H_ST_TRY, H_ROUND_START, H_PRIO, H_POWER, H_UP, H_AFTER}), sm_1738) {
  const int o = opp(me); const bool st = p.w[1] && b.turn <= p.w[1];
  switch (h) {
    case H_DROP_TRY: b.deny = 1; break;
    case H_ST_TRY: if (st || b.st.id == S_ASH || b.st.id == S_BURN) b.st.immune = 1; break;
    case H_ROUND_START:
      p.w[0] = hp_above(b, o, 1, 2) ? 1 : hp_below(b, o, 1, 2) ? 2 : 0; p.w[2] = b.turn;
      if (!p.v[0] && any_st(b, me) && hp_below(b, me, 1, 2)) { p.v[0] = 1; full_reset(b, me); p.w[1] = (i16)(b.turn + 2); TR("    [%d] 法天象地·圣", me); }
      break;
    case H_PRIO: if (st) b.prio[me]++; if (p.w[2] == b.turn && p.w[0] == 2) b.prio[me]++; break;
    case H_POWER: if (st && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_UP: if (p.w[2] == b.turn && p.w[0] == 1 && my_atk(b, me)) b.cx.up += b.cx.crit ? 100 : 50; break;
    case H_AFTER: if (p.w[2] == b.turn && p.w[0] == 2 && b.cx.atk == me) pct_max(b, me, o, 1, 3); break;
  }
}
FX_USE(1288) { imm_atk_n(b, me, a[0]); add_fx(b, me, X_ASHIF, -1, -1, TF_ONCE, {a[1], a[2]}); }
FX_ON(X_ASHIF, H_TURN_END) { if (find_fx(b, me, E_IMM_ATK_N)) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(1586) {
  const int o = opp(me);
  if (real_st(b, o, a[1])) P(b, o).status[a[1]] = (i8)a[3]; else inflict(b, me, o, a[1], a[0]);
}
FX_USE(1846) { if (!b.cx.crit) add_fx(b, me, X_PRION, -1, a[0], 0, {a[0], a[1], b.turn}); }
FX_ON(X_PRION, H_PRIO, H_AFTER) { if (h == H_PRIO) b.prio[me] += t.a[1]; else if (b.cx.atk == me && t.a[2] != b.turn) use_cnt(b, me, t); }

// ═════════ 4748 超算鲁比克 ═════════
static int rubik(const Pet& p) { if (!p.pp[0] && !p.pp[1] && !p.pp[2] && !p.pp[3]) return 0; return p.pp[0] * p.pp[3] - p.pp[1] * p.pp[2] ? 2 : 1; }
SOULMARK(1951, hooks({H_ST_TRY, H_BLOCK, H_BATTLE_END, H_DOWN, H_UP, H_PRE}), sm_1951) {
  const int o = opp(me); const int r = rubik(p);
  switch (h) {
    case H_ST_TRY: if (r == 0) b.st.reflect = b.st.immune = 1; break;
    case H_BLOCK: if (r == 0 && foe_atk(b, me) && b.cx.dmg > 0) { const i32 v = b.cx.dmg; block_dmg(b); fix_dmg(b, me, o, v); } break;
    case H_DOWN: if (r == 1 && foe_atk(b, me)) b.cx.down += 50; break;
    case H_UP: if (r == 2 && my_atk(b, me)) b.cx.up += 100; break;
    case H_PRE: if (r == 2 && my_atk(b, me)) b.cx.ign_imm = 1; break;
    case H_BATTLE_END:
      if (r == 0) { heal(b, me, p.hpmax); pp_add_all(b, me, 99); } else if (r == 1) pp_zero_rand(b, me, o, 1);
      break;
  }
}
FX_USE(1583) { if (!b.cx.acted_first) fix_dmg(b, me, opp(me), b.turn * a[0]); }

// ═════════ 4680 贝利亚奥特曼 ═════════
// w0 当回合有诅咒的回合号 w1 无诅咒的回合号；v0 下回合攻击 +100% 的回合号
static void spread_curse(B& b, int me) {
  const u64 m = curse_bits(b, me); for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) inflict(b, me, opp(me), i, 100, P(b, me).status[i]);
}
SOULMARK(1886, hooks({H_APPEAR, H_ST_IN, H_ROUND_START, H_DMG_PRE, H_DOWN, H_UP, H_TURN_END, H_KILL}), sm_1886) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: for (int s : {S_CURSE_FIRE, S_CURSE_DEATH, S_CURSE_WEAK}) inflict(b, me, me, s, 100, 3); break;
    case H_ST_IN:
      if (b.st.tgt == me && b.st.id != S_CURSE && (ST_CTRL >> b.st.id & 1)) { const int s = b.st.id; cure(b, me, bit(s)); put_st(b, me, S_CURSE, 2); b.st_conv = 1; }
      break;
    case H_ROUND_START: p.w[0] = curse_bits(b, me) ? b.turn : 0; p.w[1] = curse_bits(b, me) ? 0 : b.turn; break;
    case H_DMG_PRE: if (p.w[0] == b.turn) spread_curse(b, me); break;
    case H_DOWN: if (p.w[1] == b.turn && foe_atk(b, me)) b.cx.down += 50; break;
    case H_UP: if (p.v[0] == b.turn && my_atk(b, me)) b.cx.up += 100; break;
    case H_TURN_END: {
      const int k = __builtin_popcountll(curse_bits(b, o)); if (!k || P(b, o).hp <= 0) break;
      for (int i = 0; i < k; i++) heal(b, me, 200);
      if (full_hp(b, me)) p.v[0] = (i16)(b.turn + 1);
      break;
    }
    case H_KILL: {
      const int k = __builtin_popcountll(curse_bits(b, o)); if (!k) break;
      add_hpmax(b, me, 50 * k); mark_fx(b, o, X_NEXTCURSE, TF_SIDE);
      break;
    }
  }
}
FX_ON(X_NEXTCURSE, H_ENTER) { del_fx(b, me, t); inflict(b, opp(me), me, S_CURSE); }
FX_USE(1460) { const int v = panel_val(b, a[0] ? opp(me) : me, a[1]) * a[2] / 100; pct_dmg(b, me, opp(me), b.cx.acted_first ? v * 2 : v); }

// ═════════ 3705 守护者·艾里克 ═════════
// 原版：w0 本次随机到的效果（出手内临时量）
SOULMARK(984, hooks({H_PHASE, H_PRE, H_POWER, H_DMG_PRE}), sm_984) {
  const int o = opp(me);
  switch (h) {
    case H_PHASE:
      if (b.acting != me || !b.s[me].chose) break;
      if (b.stepno == 0) pct_dmg(b, me, o, panel_val(b, me, SPEED) / 2); else plain(next_fx(b, me, BK_PRIO, 1, {2}));
      break;
    case H_PRE: if (b.cx.atk == me) p.w[0] = (i16)rnd(b, 5); break;
    case H_POWER: if (b.cx.atk == me && p.w[0] == 4) b.cx.must_crit = 1; break;
    case H_DMG_PRE:
      if (b.cx.atk != me) break;
      if (p.w[0] == 0) drop_all(b, me, o, 1); else if (p.w[0] == 1) boost_all(b, me, 1); else if (p.w[0] == 2) inflict(b, me, o, S_FEAR, 60); else if (p.w[0] == 3) shield_same(b, me, 300);
      break;
  }
}
// 觉醒：w0 本回合生效的千灭雷翼条目（位） w1 回合号
SOULMARK(1781, hooks({H_PHASE, H_ROUND_START, H_POWER, H_DMG_PRE, H_AFTER}), sm_1781) {
  const int o = opp(me); const int f = p.w[1] == b.turn ? p.w[0] : 0;
  switch (h) {
    case H_PHASE:
      if (b.acting != me || !b.s[me].chose) break;
      if (b.stepno == 0) drain_fix(b, me, panel_val(b, me, SPEED) / 2, true); else plain(next_fx(b, me, BK_PRIO, 1, {2}));
      break;
    case H_ROUND_START: {
      const bool c[5] = {full_hp(b, me), p.hp < P(b, o).hp, has_up(b, me), any_st(b, o), has_down(b, o)};
      const int dead = n_dead(b, me); int m = 0; for (int i = 0; i < 5; i++) if (i < dead || c[i]) m |= 1 << i;
      p.w[0] = (i16)m; p.w[1] = b.turn; break;
    }
    case H_POWER: if ((f & 1) && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_DMG_PRE:
      if (b.cx.atk != me) break;
      if (f & 2) shield_same(b, me, 300);
      if (f & 4) boost_all(b, me, 1);
      if (f & 8) drop_all(b, me, o, 1);
      break;
    case H_AFTER: if (b.cx.atk == me && ((f & 16) || has_down(b, o))) inflict(b, me, o, S_FEAR); break;   // 从上到下依次结算：前一条刚附加的弱化也算（作者 2026-10-24）
  }
}
FX_USE(804) { react_fx(b, me, 804, a[0], {a[1]}); }
FX_ON(804, H_UP_LOST) { if (b.ev2 < 2) drop_all(b, me, opp(me), t.a[0]); }
FX_USE(1376) { turns_fx(b, me, 1376, a[0], {a[1], a[2], a[3]}); }
FX_ON(1376, H_AFTER) { if (my_atk(b, me) && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) drain_pct(b, me, 1, t.a[2], true); }
FX_WHILE(1425, H_AFTER) { if (b.cx.atk == me && b.cx.hit && b.cx.dealt < a[0]) for (int i = 0; i < 6 && i + 1 < n; i++) if (a[i + 1] > 0) boost(b, me, i, a[i + 1]); }

// ═════════ 3766 黑翼天马·克萨雷恩 ═════════
// 原版 w0 害怕概率加成
SOULMARK(1045, hooks({H_AFTER, H_KILL}), sm_1045, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  if (h == H_AFTER) {
    if (!my_atk(b, me) || !b.cx.hit) return;
    if (inflict(b, me, o, S_FEAR, 50 + p.w[0]) != INF_OK) { drain_pct(b, me, 1, 4, true); p.w[0] = (i16)std::min(50, p.w[0] + 10); } else p.w[0] = 0;
  } else if (chance(b, 50)) add_fx(b, me, X_NEXTFEAR, -1, -1, TF_SIDE | TF_KEEP, {1});
  else { boost_all(b, me, 1); add_fx(b, me, X_NEXTFEAR, -1, -1, TF_SIDE | TF_KEEP, {2}); }
}
FX_ON(X_NEXTFEAR, H_OPP_ENTER) { const int k = t.a[0]; del_fx(b, me, t); if (k == 1) inflict(b, me, opp(me), S_FEAR); else drop_all(b, me, opp(me), 1); }
// 觉醒 w0 下次害怕概率翻倍
SOULMARK(1952, hooks({H_AFTER, H_KILL}), sm_1952, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  if (h == H_KILL) { add_fx(b, me, X_NEXTFEARA, -1, -1, TF_SIDE | TF_KEEP, {0}); return; }
  if (!b.cx.on || !b.cx.hit) return;
  if (my_atk(b, me)) {
    if (inflict(b, me, o, S_FEAR, p.w[0] ? 100 : 50) != INF_OK) { drain_pct(b, me, 1, 3, true); p.w[0] = 1; } else p.w[0] = 0;
  } else if (b.cx.atk == o && b.cx.def == me && p.hp > 0 && steal_up(b, me, o) > 0) count_fx(b, me, X_BLOCKATK, 1);
}
FX_ON(X_NEXTFEARA, H_OPP_ENTER) {
  const int o = opp(me);
  const bool third = t.a[0];                                  // a0=1：再下一只，只延续害怕
  if (inflict(b, me, o, S_FEAR) == INF_OK || third) { del_fx(b, me, t); return; }
  t.a[0] = 1;
  for (int i = 0; i < 6; i++) { drop(b, me, o, i, 1); boost(b, me, i, 1); }
}
FX_USE(745) { const int m = any_st(b, opp(me)) ? 2 : 1; for (int i = 0; i < 6 && i < n; i++) if (a[i] < 0) drop(b, me, opp(me), i, -a[i] * m); }
FX_USE(1069) { if (reverse_down(b, me) > 0) react_fx(b, me, X_DODGE, a[0], {100}); }

// ═════════ 3840 战争猎魔 ═════════
// v0 对手已死亡，下只登场时结算
SOULMARK(1113, hooks({H_TURN_END, H_OPP_ENTER}), sm_1113) {
  const int o = opp(me);
  if (h == H_OPP_ENTER) { if (p.v[0]) { p.v[0] = 0; drain_pct(b, me, 1, 3); boost_all(b, me, 1); } return; }
  if (P(b, o).hp <= 0) { p.v[0] = 1; return; }
  int pool[6] = {0, 1, 2, 3, 4, 5}; for (int k = 0; k < 3; k++) { const int j = k + rnd(b, 6 - k); std::swap(pool[k], pool[j]); boost(b, me, pool[k], 1); }
  if (inflict(b, me, o, S_FEAR, 50) != INF_OK) inflict(b, me, o, S_PALSY, 50);
}

// ═════════ 3686 妖族元皇·兰蒂斯 ═════════
SOULMARK(969, hooks({H_PRE, H_UP, H_AFTER, H_PHASE}), sm_969, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_PRE: if (my_atk(b, me) && b.cx.cat == SPE) b.cx.must_hit = 1; break;
    case H_UP: if (my_atk(b, me) && b.cx.acted_first) b.cx.up += p.hp < P(b, o).hp ? 100 : 50; break;
    case H_AFTER: if (my_atk(b, me) && b.cx.cat == SPE && b.cx.dealt > 0) heal(b, me, b.cx.dealt / 2, true); break;
    case H_PHASE:
      if (b.acting != o || !b.s[o].chose) break;
      if (p.hp < P(b, o).hp) boost_all(b, me, 1);
      if (b.stepno == 0) { pct_max(b, me, o, 1, 3); if (P(b, o).hp <= 0) dispel(b, me, o); }
      break;
  }
}
FX_USE(729) { turns_fx(b, me, 729, a[0], {a[1], a[2], a[3]}); }
FX_ON(729, H_AFTER) { if (my_atk(b, me) && b.cx.dealt > t.a[0]) inflict(b, me, opp(me), t.a[2], t.a[1]); }
FX_USE(740) { turns_fx(b, me, 740, a[0]); }
FX_ON(740, H_DMG_PRE) { if (b.cx.atk == me) send_down(b, me, 1); }
FX_USE(2385) {
  const int o = opp(me);
  if (has_up(b, o)) { if (steal_up(b, me, o) > 0) count_fx(b, me, E_IMM_ST_N, a[0]); } else dispel(b, me, o);
}
FX_USE(2386) { drain_pct(b, me, 1, a[0], true); if (b.pk.immune) b.cx.up0 += a[1]; }
FX_USE(2387) { const Pet& q = P(b, opp(me)); set_power(b, b.cx.power * (100 + (i32)q.hp * 100 / std::max<int>(1, q.hpmax) / a[0] * a[1]) / 100); }

// ═════════ 4239 浩渺之源·努恩 ═════════
// w0 本回合护盾或护罩消失（回合号） w1 下回合选攻击技能时获得奔涌之潮（回合号）
SOULMARK(1458, hooks({H_SHIELD_LOST, H_COVER_LOST, H_BATTLE_END, H_ROUND_START}), sm_1458) {
  const int o = opp(me);
  switch (h) {
    case H_SHIELD_LOST: case H_COVER_LOST: p.w[0] = b.turn; break;
    case H_BATTLE_END: if (p.w[0] == b.turn) { count_fx(b, me, E_IMM_ST_N, 1); p.w[1] = (i16)(b.turn + 1); } break;
    case H_ROUND_START:
      if (p.w[1] == b.turn && chosen(b, me) && chosen(b, me)->cat != ATTR) add_fx(b, me, X_SURGE, 1, -1, 0);
      if (b.s[me].shield <= 0) { add_shield(b, me, p.hpmax / 3); pp_add_all(b, me, 1); }
      else { if (b.s[me].cover <= 0) add_cover(b, me, P(b, o).hpmax / 3); pp_sub_all(b, o, 1); }
      break;
  }
}
FX_ON(X_SURGEHIT, H_PRE) { if (my_atk(b, me)) { use_cnt(b, me, t); add_fx(b, me, X_SURGE, 1, -1, 0); } }
FX_ON(X_SURGE, H_PRE, H_AFTER) {
  if (!my_atk(b, me)) return;
  if (h == H_PRE) { b.ign_up[opp(me)] = 0x3f; return; }
  const int sh = has_shield(b, me) ? b.s[me].shield : 0, cv = b.s[me].cover;
  pct_dmg(b, me, opp(me), sh / 2); heal(b, me, cv, true);
}
FX_USE(1602) { turns_fx(b, me, 1602, a[0], {a[1], a[2]}); }
FX_ON(1602, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  if (full_hp(b, me)) { Side& s = b.s[me]; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) heal_bench(b, me, i, t.a[1]); }
  else heal_frac(b, me, 1, t.a[0]);
}
FX_USE(1698) {
  const int o = opp(me); give_all(b, me);
  if (inflict(b, me, o, a[1], a[0]) != INF_OK) { pct_dmg(b, me, o, frac(b, me, 1, a[2])); react_fx(b, me, E_NO_SELF_HEAL, a[3]); }
}
FX_USE(1699) { count_fx(b, me, X_SURGEHIT, a[0]); }
FX_USE(2282) { turns_fx(b, me, 2282, a[0], {a[1], a[2]}); }
FX_ON(2282, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const int o = opp(me), got = heal(b, me, frac(b, me, 1, t.a[0]), true);
  if (got <= 0) return;
  pct_dmg(b, me, o, got);
  if (b.pk.immune) true_dmg(b, me, o, frac(b, me, t.a[1], 100));
}
FX_USE(2283) {
  const int o = opp(me); Side& s = b.s[me]; const int sum = s.shield + s.cover; if (sum <= 0) return;
  const int spent = cost_hp(b, me, sum);
  int k = 0; for (int i = 0; i < s.n; i++) k += i != s.act && alive(s.pet[i]) && s.pet[i].hp > 0;
  if (k) for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) heal_bench(b, me, i, spent / k);
  if (spent <= a[0]) return;
  const int gone = s.shield + s.cover + b.s[o].shield + b.s[o].cover;
  clear_shield(b, me); clear_cover(b, me); clear_shield(b, o); clear_cover(b, o);
  Pet& p = P(b, me); const int room = p.hpmax0 * a[2] / 100 - (p.hpmax - p.hpmax0);
  if (room > 0) add_hpmax(b, me, std::min(room, gone * a[1] / 100));
}

// ═════════ 4345 圣心女皇·卡托娜 ═════════
// w0 本回合对手使用了攻击技能（回合号） w1 下回合属性技能先制+2（回合号）
SOULMARK(1570, hooks({H_AFTER, H_BATTLE_END, H_PRIO, H_LEAVE}), sm_1570) {
  const int o = opp(me);
  switch (h) {
    case H_AFTER: if (b.cx.atk == o && b.cx.cat != ATTR) p.w[0] = b.turn; break;
    case H_PRIO: if (p.w[1] == b.turn && chosen(b, me) && chosen(b, me)->cat == ATTR) b.prio[me] += 2; break;
    case H_BATTLE_END:
      if (p.w[0] == b.turn) { if (b.s[me].shield <= 0) add_shield(b, me, p.hpmax / 3); heal(b, me, p.hpmax / 3); p.w[1] = (i16)(b.turn + 1); }
      else {
        if (b.s[me].shield <= 0) add_shield(b, me, P(b, o).hpmax / 3);
        boost(b, me, DEF, 1); boost(b, me, SPD, 1); plain(bind_next(b, me, E_SEAL_ATTR_T, 1, {}, 1570));
      }
      break;
    case H_LEAVE:
      if (voluntary(b, me) && p.hp > 0 && b.s[me].shield > 600 && has_up(b, me) && !bench_ally(b, me)) {
        int v[6]; for (int i = 0; i < 6; i++) v[i] = std::max<int>(0, p.stage[i]);
        add_fx(b, me, X_NEXTUPS, -1, -1, TF_SIDE, {v[0], v[1], v[2], v[3], v[4], v[5]});
      }
      break;
  }
}
FX_ON(X_NEXTUPS, H_ENTER) { i16 v[6]; memcpy(v, t.a, sizeof v); del_fx(b, me, t); for (int i = 0; i < 6; i++) if (v[i] > 0) boost(b, me, i, v[i]); }
FX_USE(739) { kill_fx(b, me, 739, {a[0]}); }
FX_ON(739, H_NOT_KILL) { if (chance(b, t.a[0])) for (int i = 0; i < 5; i++) pp_zero(b, me, opp(me), i); }
FX_USE(1075) { if (hp_below(b, me, 1, a[1])) heal(b, me, P(b, me).hpmax); else heal_frac(b, me, 1, a[0]); }
FX_USE(1497) { heal(b, me, b.s[me].shield + b.s[opp(me)].shield); }
FX_USE(1781) { if (b.s[me].shield > a[0]) next_fx(b, me, X_NODISPEL, a[1]); }
FX_ON(X_NODISPEL, H_DISPEL_TRY) { b.deny = 1; }
FX_USE(1783) {
  const int o = opp(me); const bool h1 = has_round_fx(b, o); const int r1 = dispel(b, me, o); const bool h2 = has_round_fx(b, me); const int r2 = dispel(b, me, me);
  if (r1 || r2) { inflict(b, me, o, a[0]); inflict(b, me, me, a[0]); }
  if ((h1 && !r1) || (h2 && !r2)) bind_next(b, me, BK_NO_SWITCH, a[1]);
}

// ═════════ 4871 嘲风 ═════════
// v0 风龙结数量 v1 已变为龙系；w0 下回合开始反转（回合号） w1 当回合受粉伤-50%（回合号）
static void knots(B& b, int me, Pet& p, int add, int pct) {
  p.v[0] = (i16)std::min(1000, (p.v[0] + add) * 100 / std::max(1, pct));
  if (p.v[0] >= 1000 && !has_type(b, me, 15)) { p.v[0] = 0; p.v[1] = 1; p.type = p.type0 = (u8)tix(15); heal(b, me, p.hpmax); pp_add_all(b, me, 99); TR("    [%d] 变为龙系", me); }
}
SOULMARK(2058, hooks({H_GAME_START, H_ST_OUT, H_ACT_END, H_DOWN, H_ROUND_START, H_PINK_IN, H_BATTLE_END}), sm_2058, hooks({H_GAME_START})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: p.v[0] = 1; break;
    case H_ST_OUT: if (b.st.src == o && b.st.pct > 0) { knots(b, me, p, 50, b.st.pct); if (p.v[0] > 500) p.w[2] = 1; } break;
    case H_ACT_END: if (p.w[2]) { p.w[2] = 0; cure(b, me); } break;
    case H_DOWN: if (foe_atk(b, me) && has_type(b, me, 15) && foe_nemesis(b, me)) b.cx.down += 50; break;
    case H_ROUND_START:
      if (p.w[0] == b.turn) { if (reverse_up(b, me, o) > 0) p.w[1] = b.turn; else plain(bind_fx(b, me, BK_NO_SWITCH, 2)); }
      p.w[0] = hp_above(b, me, 1, 2) ? (i16)(b.turn + 1) : 0;
      break;
    case H_PINK_IN: if (p.w[1] == b.turn) b.pk.amt -= b.pk.amt / 2; break;
    case H_BATTLE_END:
      if (hp_below(b, me, 1, 2)) { knots(b, me, p, 50, 100); drain_fix(b, me, 500); if (b.pk_miss()) inflict(b, me, o, S_ASH); }
      break;
  }
}
FX_USE(743) { if (reverse_up(b, me, opp(me)) > 0) next_fx(b, me, BK_PRIO, a[0], {a[1]}); }
FX_USE(2029) { if (foe_nemesis(b, opp(me))) count_fx(b, me, 2029, 1); }
FX_ON(2029, H_HIT) { if (foe_atk(b, me)) { b.cx.dodge = 1; use_cnt(b, me, t); } }
FX_WHILE(2417, H_MASK) { if (b.ev == me && !has_type(b, me, 15)) b.mk_seal[me] |= (u8)(1 << b.ev2); }

// ═════════ 4372 幻魅灵狐·苏璃 ═════════
// w0 本次登场首次技能已结算 w1 对手有迷阵（回合号） w2 对手无迷阵（回合号）
static void maze_on(B& b, int me) { if (!find_fx(b, opp(me), X_MAZE)) mark_fx(b, opp(me), X_MAZE); }
SOULMARK(1597, hooks({H_APPEAR, H_ONHIT, H_ROUND_START, H_DOWN, H_UP}), sm_1597) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: if (gender(b, o) == 1) maze_on(b, me); break;
    case H_ONHIT:
      if (b.cx.atk != me || p.w[0]) break;
      p.w[0] = 1; if (inflict(b, me, o, S_SLEEP) != INF_OK) dispel(b, me, o);
      break;
    case H_ROUND_START:
      if (find_fx(b, o, X_MAZE)) { boost(b, me, DEF, 1); boost(b, me, SPD, 1); boost(b, me, ACC, 1); p.w[1] = b.turn; }
      else { drop(b, me, o, DEF, 1); drop(b, me, o, SPD, 1); drop(b, me, o, ACC, 1); p.w[2] = b.turn; }
      break;
    case H_DOWN: if (p.w[1] == b.turn && foe_atk(b, me)) b.cx.down += 30; break;
    case H_UP: if (p.w[2] == b.turn && my_atk(b, me)) b.cx.up += 30; break;
  }
}
FX_ON(X_MAZE, H_HEAL_IN, H_TURN_END) {                       // 持有者是陷入迷阵的一方
  if (h == H_HEAL_IN) { if (b.potion && b.hl_tgt == me && !b.heal_block) { b.heal_block = 1; cost_hp(b, me, b.ev); } return; }
  const int o = opp(me);
  if (has_up(b, me) || has_down(b, me) || has_up(b, o) || has_down(b, o)) return;
  del_fx(b, me, t); add_fx(b, me, X_MAZEEND, 1, -1, 0);
}
FX_ON(X_MAZEEND, H_MASK, H_SPEED, H_UP) {
  if (h == H_MASK) { if (b.ev == me) b.mk_lock[me] = 1; }
  else if (h == H_SPEED) prio_off(b, me);
  else if (foe_atk(b, me)) dmg_up(b, 120);
}
FX_WHILE(1805, H_POWER) { if (b.cx.atk == me && !any_st(b, opp(me))) b.cx.v[2] = 1; }
FX_USE(1805) { if (b.cx.v[2]) b.cx.up0 += 100; }
FX_USE(1806) {
  if (gender(b, opp(me)) != 1) { heal(b, me, P(b, me).hpmax, true); return; }
  if (find_fx(b, opp(me), X_MAZE)) b.cx.no_pp = 1; else maze_on(b, me);
}

// ═════════ 3880 伽玛·千花 ═════════
// w0 本回合护盾或护罩消失（回合号）
SOULMARK(1149, hooks({H_DOWN, H_UP, H_ROUND_START, H_SHIELD_LOST, H_COVER_LOST, H_USE_END}), sm_1149, 0, hooks({H_USE_END})) {
  const int o = opp(me);
  switch (h) {
    case H_DOWN: if (foe_atk(b, me) && foe_nemesis(b, me)) b.cx.down += 25; break;
    case H_UP: if (my_atk(b, me) && foe_nemesis(b, o)) b.cx.up += 50; break;
    case H_ROUND_START: shield_same(b, me, 300, 300); break;
    case H_SHIELD_LOST: case H_COVER_LOST: p.w[0] = b.turn; break;
    case H_USE_END: if (b.cx.atk == o && p.w[0] == b.turn) { p.w[0] = 0; const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); } break;   // 实际恢复量类月亮（opus936805394643157064）
  }
}

// ═════════ 4932 工程型TOH ═════════
// w0 对手用过药剂的回合号 w1 药剂的体力增加量 w2 触发登场效果的回合号
static void toh_appear(B& b, int me, Pet& p) { add_fx(b, opp(me), X_NOPOT, 5, -1, TF_SIDE); p.w[2] = b.turn; }
SOULMARK(2127, hooks({H_APPEAR, H_HEAL_IN, H_BATTLE_END, H_KILL, H_DEFEATED}), sm_2127, 0, hooks({H_DEFEATED})) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: toh_appear(b, me, p); break;
    case H_KILL: case H_DEFEATED: toh_appear(b, me, p); break;
    case H_HEAL_IN: if (b.potion && b.hl_tgt == o) { p.w[0] = b.turn; p.w[1] = b.ev; } break;
    case H_BATTLE_END: if (p.w[2] == b.turn && p.w[0] == b.turn) true_dmg(b, me, o, p.w[1] * 2); break;
  }
}
FX_ON(X_NOPOT, H_HEAL_IN) { if (b.potion && b.hl_tgt == me) b.heal_block = 1; }
FX_USE(1416) {
  const int o = opp(me); give_all(b, me); pct_dmg(b, me, o, frac(b, me, 1, a[1]));
  add_fx(b, me, X_NEXTDODGE, -1, -1, TF_SIDE | TF_KEEP, {a[0], a[2]});
}
FX_ON(X_NEXTDODGE, H_ENTER) { const int n2 = t.a[0], pct = t.a[1]; del_fx(b, me, t); plain(add_fx(b, me, X_DODGE, n2, -1, TF_ROUND, {pct})); }

// ═════════ 4828 蜻蜓队长 ═════════
SOULMARK(2018, hooks({H_BLOCK, H_APPEAR, H_HURT}), sm_2018) {
  const int o = opp(me);
  switch (h) {
    case H_BLOCK: if (foe_atk(b, me) && is_robo(P(b, o).id) && b.cx.dmg > 0) block_dmg(b); break;
    case H_APPEAR: add_fx(b, me, X_PEACE, 4, -1, TF_SIDE); add_fx(b, o, X_PEACE, 4, -1, TF_SIDE); break;
    case H_HURT:
      if (b.hu.kind == K_TRUE && p.hp > 0 && b.hu.amt > 0) { const int v = b.hu.amt; add_shield(b, me, v); add_cover(b, me, v); pp_zero_rand(b, me, o, 2); }
      break;
  }
}
FX_ON(X_PEACE, H_ST_TRY, H_EXPIRE) {
  if (h == H_ST_TRY) { b.st.immune = 1; if (t.turns > 1) t.turns--; }
  else add_fx(b, me, X_PEACEEND, -1, -1, TF_SIDE | TF_ONCE);
}
FX_ON(X_PEACEEND, H_TURN_END) {
  const int o = opp(me); if (!side_has(b, o, X_PEACE)) return;
  true_dmg(b, o, me, 300);
  Side& s = b.s[me]; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) bench_hurt(b, o, me, i, 300, 1);
}
FX_WHILE(947, H_AFTER) { if (b.cx.atk == me && b.cx.hit && b.cx.dealt < a[0]) drain_pct(b, me, 1, a[1], true); }
FX_WHILE(1223, H_AFTER) { if (b.cx.atk == me && b.cx.hit && b.cx.dealt > a[0]) next_fx(b, me, BK_PRIO, a[1], {a[2]}); }
FX_USE(2357) { kill_fx(b, me, 2357); }
FX_ON(2357, H_KILL) {
  heal(b, me, P(b, me).hpmax);
  if (Timed* q = find_fx(b, me, X_PEACE)) { int k = 1; Side& s = b.s[me]; for (int i = 0; i < s.n; i++) k += alive(s.pet[i]) && is_robo(s.pet[i].id); q->turns = (i8)std::min(127, q->turns + k); }
}

// ═════════ 4589 曜焰万象·文森特 ═════════
SOULMARK(1864, hooks({H_APPEAR, H_UPLOSS_TRY, H_BLOCK, H_AFTER}), sm_1864, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      const Pet& q = P(b, o); if (q.hp <= 0 || q.hp < q.hpmax) break;
      int turns = 1; for (int i = 0; i < 5; i++) turns += q.sk[i] && q.pp[i] >= q.ppmax[i];
      inflict(b, me, o, S_BURN, 100, turns); break;
    }
    case H_UPLOSS_TRY: if (b.ev2 < 2 && has_st(b, o, S_BURN)) b.deny = 1; break;
    case H_BLOCK:
      if (foe_atk(b, me) && b.cx.dmg > 0 && has_st(b, me, S_BURN)) { const i32 v = b.cx.dmg; block_dmg(b); if (p.hp < P(b, o).hp) heal(b, me, v, true); }
      break;
    case H_AFTER: {
      if (!my_atk(b, me)) break;
      inflict(b, me, o, has_st(b, o, S_BURN) ? S_BLIND : S_BURN);
      if (b.cx.dealt <= 0 || has_st(b, me, S_BURN)) inflict(b, me, o, S_ASH);
      const int k = __builtin_popcountll(P(b, o).stmask); for (int i = 0; i < k; i++) drain_fix(b, me, 200, true);
      break;
    }
  }
}

// ═════════ 4834 重装·派鲁基达 ═════════
// w0 当回合有强化（回合号） w1 当回合无强化（回合号）
SOULMARK(2024, hooks({H_ROUND_START, H_POWER, H_PINK_IN, H_NEW_END, H_AFTER}), sm_2024, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: boost(b, me, ATK, 1); boost(b, me, ACC, 1); p.w[0] = has_up(b, me) ? b.turn : 0; p.w[1] = has_up(b, me) ? 0 : b.turn; break;
    case H_POWER: if (p.w[0] == b.turn && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_PINK_IN: if (p.w[1] == b.turn) b.pk.amt -= b.pk.amt * 7 / 10; break;
    case H_NEW_END: if (p.w[1] == b.turn) heal_frac(b, me, 1, 3); break;
    case H_AFTER: {
      if (!my_atk(b, me) || !b.cx.crit) break;
      const bool nul = b.cx.invalid || b.cx.dealt <= 0;
      drain_pct(b, me, nul ? 2 : 1, 3, true); if (nul) seal_atk(b, o, 1);
      break;
    }
  }
}
FX_USE(615) { turns_fx(b, me, 615, a[0], {a[1], a[2]}); }
FX_ON(615, H_DMG_PRE) { if (b.cx.atk == me) heal(b, me, hp_below(b, me, 1, t.a[1]) ? P(b, me).hpmax : t.a[0], true); }
FX_USE(1041) {}
FX_WHILE(1041, H_AFTER) { if (b.cx.atk == me && b.cx.hit && b.cx.dealt < a[0]) seal_atk(b, opp(me), a[1]); }
FX_USE(1390) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) react_fx(b, me, X_DODGE, a[2], {a[3]}); }
FX_USE(1879) {
  const int o = opp(me); add_cover(b, me, a[0]);
  if (stat_val(b, me, DEF) + stat_val(b, me, SPD) > stat_val(b, o, DEF) + stat_val(b, o, SPD)) add_cover(b, me, a[1]);
  mark_fx(b, me, 1879, 0, {a[2], a[3]});
}
FX_ON(1879, H_COVER_LOST) { const int pct = t.a[0], st = t.a[1]; del_fx(b, me, t); inflict(b, me, opp(me), st, pct); }
FX_USE(2363) { const int o = opp(me); if (has_up(b, o)) clear_up(b, me, o); else dispel(b, me, o); }
FX_USE(2364) { react_fx(b, me, 2364, a[0], {a[1]}); }
FX_ON(2364, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) { invalid_skill(b); imm_atk_n(b, me, t.a[0]); } }
FX_WHILE(2366, H_AFTER) { if (b.cx.atk == me && b.cx.hit && b.cx.dealt > a[0]) bind_fx(b, me, 2366, a[1], {a[2]}); }
FX_ON(2366, H_HEAL_IN) { if (b.hl_tgt == opp(me)) heal_less(b, t.a[0]); }

// ═════════ 4898 教皇 ═════════
// v0 对方全部信仰自己（永久免疫）；w0 抵挡致命的回合号 w1 抵挡量 w2 对手本回合打出过致命一击的回合号
static int believers(B& b, int me) { Side& s = b.s[opp(me)]; int k = 0; for (int i = 0; i < s.n; i++) k += s.pet[i].def >= 0 && !s.pet[i].gone && faith(b, opp(me), i) == 1; return k; }   // 阵亡的记录保留，消逝才不算（rpid 297930986801）
SOULMARK(2084, hooks({H_UP, H_DOWN, H_ROUND_START, H_ST_TRY, H_DROP_TRY, H_PINK_IMM, H_BLOCK, H_AFTER, H_BATTLE_END}), sm_2084) {
  const int o = opp(me); const bool on = &p == &P(b, me);
  if (!on) return;
  switch (h) {
    case H_UP: if (my_atk(b, me)) b.cx.up += 20 * believers(b, me); break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 10 * believers(b, me); break;
    case H_ROUND_START: {
      Side& s = b.s[o]; bool all = true; for (int i = 0; i < s.n; i++) if (s.pet[i].def >= 0 && !s.pet[i].gone) all &= faith(b, o, i) == 1;
      if (all) p.v[0] = 1;
      break;
    }
    case H_ST_TRY: if (p.v[0]) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.v[0]) b.deny = 1; break;
    case H_PINK_IMM: if (p.v[0]) b.pk.immune = 1; break;
    case H_BLOCK:
      if (const Timed* f = pet_mark(b, o, b.s[o].act, X_FAITH); foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0 && faith(b, o, b.s[o].act) != 1
          && !(f && f->a[1] == 7 + b.s[o].act)) {                          // 已经信仰自己的不再抵挡（rpid 297900263249）
        p.w[1] = (i16)std::min<i32>(30000, (p.w[0] == b.turn ? p.w[1] : 0) + b.cx.dmg); p.w[0] = b.turn; block_dmg(b); set_faith(b, o, b.s[o].act, 2, 7 + b.s[o].act);
      }
      break;
    case H_AFTER: if (foe_atk(b, me) && b.cx.crit && b.cx.hit) p.w[2] = b.turn; break;
    case H_BATTLE_END:
      if (p.w[0] == b.turn) pct_dmg(b, me, o, p.w[1]);
      if (p.w[2] != b.turn) heal_frac(b, me, 1, 4);
      break;
  }
}
FX_USE(2464) {
  const int o = opp(me); if (faith(b, o, b.s[o].act)) return;
  if (only_faith(b, o, false)) kill(b, me, o); else set_power(b, b.cx.power * (100 + a[0]) / 100);
}
FX_USE(2465) {
  const int o = opp(me); if (!faith(b, o, b.s[o].act)) return;
  if (only_faith(b, o, true)) kill(b, me, o); else drain_pct(b, me, 1, a[0], true);
}
FX_USE(2466) { if (b.cx.crit) { dispel(b, me, opp(me)); clear_up(b, me, opp(me)); } }
FX_USE(2467) { if (!any_st(b, opp(me))) react_fx(b, me, E_SEAL_ATTR_T, a[0]); }
FX_WHILE(2474, H_VALID) { if (b.cx.atk == me && all_faith(b, opp(me))) { b.force_hit(); b.cx.must_hit = 1; } }
FX_USE(2475) {
  const int o = opp(me); if (!all_faith(b, o)) return;
  Side& s = b.s[o];
  for (int i = 0; i < s.n; i++) if (alive(s.pet[i])) {
    if (i == s.act) { heal(b, o, 404); fix_dmg(b, me, o, 404); } else { heal_bench(b, o, i, 404); bench_fix(b, me, o, i, 404); }
  }
  int lost[6]; bool in[6] = {false}, any = false;
  for (int i = 0; i < s.n; i++) lost[i] = s.pet[i].hpmax - s.pet[i].hp;
  for (int i = 0; i < s.n; i++) for (int k = 0; k < s.n; k++) if (i != k && alive(s.pet[i]) && alive(s.pet[k]) && s.pet[i].hp > 0 && s.pet[k].hp > 0 && lost[i] == lost[k]) in[i] = any = true;
  if (!any) return;
  for (int i = 0; i < s.n; i++) if (!in[i] && alive(s.pet[i]) && s.pet[i].hp > 0) { if (i == s.act) kill(b, me, o); else if (!bench_imm(b, o, i)) bench_down(b, o, i); }
}

}  // namespace seer
