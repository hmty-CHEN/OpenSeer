// 第3批 A：星光·艾欧丽娅、终末大天使、原始黑洞·尤纳斯、无限·欧根尼克、龙琰、无为觉者、帝皇之御、格劳恩斯、
// 修罗铠甲、枫眠、克雷弗德、尤莉米特。近似和未做到的内容见 docs/近似/a3.md。
#include "seer.h"
namespace seer {
namespace {
// ───── 自定义编号 4600～4699 ─────
enum : int {
  X_DUEL = 4600,      // 骑士决斗：a0=下次技能待转化 a1=转化前的技能位（-1 无）
  X_LOSE = 4601,      // 骑士决斗·落败
  X_CAP = 4602,       // 回合类：攻击伤害不超过 a0（766、125）
  X_IMM_BIG = 4603,   // 741：免疫大于 a0 的攻击伤害
  X_ATK0 = 4604,      // 诫罚之刻：攻击、特攻变为 0
  X_SILENCE_HEAL = 4605,
  X_VOID_UP = 4606,   // 2254 累积的攻击增伤
  X_ADD_FIX = 4607,   // 1036：下 n 次攻击附加固定伤害
  X_SWITCH_ST = 4608, // 1562/1600：对手主动切换后附加异常
  X_TYPE_BACK = 4609, // 2255：下场时还原系别
  X_NOACT = 4610,     // 39：当回合对手无法行动
  X_NEXT_ST = 4611,   // 185：对方下只出战精灵附加异常
  X_CONVERT = 4612,   // 1219：受到的伤害转化为体力
  X_NO_ATTR = 4613,   // 753
  X_FIRST_PEND = 4614, X_FIRST = 4615,   // 1275
  X_KING_PEND = 4616, X_KING_DEF = 4617, // 帝皇之御被击败
  X_GL = 4618,        // 格劳恩斯：下 2 次攻击
  X_FXOFF = 4619,     // 2145
  X_SEAL_ATK_T = 4620,// 1058
  X_HALF_CUT = 4621,  // 897：下 n 次受到的攻击伤害额外减少
  X_HALF_DOWN = 4622, // 2150：下 1 次受到的攻击伤害减少（通用减伤）
  X_PINK_RED = 4623,  // 1800
  X_NULL_ATK = 4624,  // 1090
  X_NO_PRIO = 4625,   // 群辉加护消耗
  X_BLOOM_DMG = 4626, // 群芳加护消耗
  X_NODEC = 4627,     // 2555
  X_GL_SHIELD = 4628, // 冥龙之契：a0=持有者位掩码
  X_FORCE = 4629,     // 无为：强制执行命中效果
};

int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
inline bool sm_is(B& b, int me, int sm) { return P(b, me).sm == sm; }
inline bool attr_by_foe(B& b, int me) { return b.cx.on && b.cx.atk == opp(me) && b.cx.cat == ATTR; }
// 消耗自身全部体力（可致死，不走致死伤害时点）
i32 sacrifice(B& b, int me) { const i32 v = P(b, me).hp; if (v > 0) lose_hp(b, me, v, me, K_COST); return v; }
// 后出手附加“对手使用技能时”类效果时回合数 +1（与 react_fx 一致）
inline int late(B& b, int me) { return b.stepno == 1 && b.acting == me && b.cx.on; }

// ───── 骑士决斗 ─────
bool in_duel(B& b, int me) { return find_fx(b, me, X_DUEL) || find_fx(b, me, X_LOSE); }
bool no_fifth(B& b, int me) { const Pet& p = P(b, me); return !p.sk[4] || (p.pp[4] <= 0 && !b.mk_free[me]) || (b.mk_seal[me] >> 4 & 1); }
void duel_end(B& b, int me, bool lose) {            // me 方精灵的决斗结束；lose=挂上落败
  if (Timed* t = find_fx(b, me, X_DUEL)) del_fx(b, me, *t);
  if (Timed* t = find_fx(b, opp(me), X_DUEL)) del_fx(b, opp(me), *t);
  if (!lose || find_fx(b, me, X_LOSE)) return;
  add_fx(b, me, X_LOSE, sm_is(b, me, 2097) ? 4 : -1, -1, TF_KEEP, {P(b, me).hp <= 0 ? b.turn + 1 : 0});     // a0：因阵亡刚挂上的那一回合
  if (Timed* f = find_fx(b, me, 4728)) f->a[1]++;                                  // 落败：己方危机感+1（术语 525；危机感存在琉梦的 4728 里）
}

// ───── 终末大天使 ─────  p.w[0]：1 本回合已触发诫罚 2 本回合已触发宽恕
void punish(B& b, int me, Pet& p, int turns) {
  if (p.w[0] & 1) return;
  p.w[0] |= 1; const int o = opp(me); TR("    [%d] 诫罚之刻", me);
  if (const int s = b.s[o].shield; s > 0) { clear_shield(b, o); add_shield(b, me, s); }
  if (const int c = b.s[o].cover; c > 0) { clear_cover(b, o); add_cover(b, me, c); }
  if (has_up(b, o)) {
    int k = drop(b, me, o, DEF, 2); k += drop(b, me, o, SPD, 2);
    if (!k && clear_up(b, me, o)) add_fx(b, o, X_ATK0, turns, -1, 0);
  }
}
void forgive(B& b, int me, Pet& p, bool zero_ok) {
  if (p.w[0] & 2) return;
  p.w[0] |= 2; TR("    [%d] 宽恕之刻", me);
  const bool st = any_st(b, me);
  if (st) cure(b, me, bit(S_FEAR) | bit(S_TIRED));
  heal(b, me, frac(b, me, 1, 3) * (st ? 2 : 1), zero_ok);
}

// ───── 无为觉者 ─────  p.v[2] 万相乖离层数（0～6）
inline bool freed(B& b, int me, int k) { return sm_is(b, me, 1862) && b.cx.slot == 4 && P(b, me).v[2] >= k; }
void wuwei(B& b, int me) {                           // 无为效果
  Pet& p = P(b, me); const int o = opp(me);
  for (int i = 0; i < 5; i++) {
    if (!p.sk[i]) continue;
    const SkillDef& sk = SK[p.sk[i]];
    for (int j = 0; j < sk.ne; j++) {
      const EffUse& e = EU[sk.e0 + j];
      if (e.eid != 2190 || p.pp[i] <= 0) continue;
      const int k = ARG[e.off];
      const bool ok = k == 3 ? any_st(b, me) : k == 4 ? !b.s[o].acted : k == 5 ? has_up(b, o) : k == 6 ? !full_hp(b, me) : false;
      if (!ok) continue;
      TR("    [%d] 无为 %d", me, k);
      pp_sub(b, me, i, p.pp[i]);
      if (k == 3) bind_next(b, me, BK_NO_SWITCH, 1, {}, 2190);
      else if (k == 4) pp_sub_all(b, o, 2);
      else if (k == 5) dispel(b, me, o);
      else next_fx(b, me, BK_FOE_PRIO, 1, {2}, 2190);
    }
  }
}

// ───── 修罗铠甲 ─────  p.v: 0 状态(1正气 2邪气) 1 信仰自身的位掩码 2 法之意念 3 待附加固定伤害；w[0] 当回合增减伤点数
bool faith_hp(B& b, int me, const Pet& p, i32& hp, i32& mx) {
  hp = mx = 0; const Side& s = b.s[me];
  for (int i = 0; i < s.n; i++) if ((p.v[1] >> i & 1) && !s.pet[i].gone) { hp += std::max<int>(0, s.pet[i].hp); mx += s.pet[i].hpmax; }
  return mx > 0;
}
inline void add_i16(i16& x, i32 n) { x = (i16)std::min<i32>(30000, x + n); }

// ───── 德莱赫默 ─────  p.w: 0 构造位 1 回合开始时状态(1守备 2激发) 2 回合开始时构造数 3 待额外行动
inline int n_con(const Pet& p) { return __builtin_popcount((unsigned)p.w[0]); }
inline void construct(B& b, int me, int k) { if (sm_is(b, me, 1845)) P(b, me).w[0] |= (i16)(1 << k); }
void drehmer(B& b, int me, Pet& p) {
  const int o = opp(me); if (p.hp <= 0 || P(b, o).hp <= 0) return;
  if (n_con(p) >= 2) {                                // 核威强袭
    int best = tix(5); for (int id : {6, 122}) { const int t = tix(id); if (type_mul(t, P(b, o).type) > type_mul(best, P(b, o).type)) best = t; }
    TR("    [%d] 德莱赫默·核威强袭", me); typed_dmg(b, me, o, 300, best);
  } else { TR("    [%d] 德莱赫默·激鸣雷封", me); inflict(b, me, o, S_PARA); add_shield(b, me, 300); }
}

// ───── 尤莉米特 ─────  p.v: 0 群辉消耗时记录的伤害 1 群芳层数；p.w: 0 本次在场闪避成功次数 1 攻击增伤层 2 固百增伤层 3 上回合是否受到攻击伤害 4 是否有群辉加护 5 当次致死的攻击伤害
inline int bloom_layers(B& b, int me) { return sm_is(b, me, 2080) ? P(b, me).v[1] : 0; }
}  // namespace

// 阵亡的那只本身还没计入存活数，判“己方最后一只”时补回来
// 这次阵亡才刚挂上的“落败”管不到这次击败：对手的击败类效果照样触发（ 第 1 局第 2 步，图标 860）
bool duel_mute(B& b, int me) { const Timed* t = find_fx(b, me, X_LOSE); return t && t->a[0] != b.turn + 1 && n_alive(b, me) + P(b, me).dead > 1; }

// ═════════════════ 积木 ═════════════════
FX_ON(X_DUEL, H_PHASE, H_PRE, H_USE_END, H_LEAVE, H_DEATH) {
  Side& s = b.s[me];
  if (h == H_PHASE) {
    if (b.acting != me || !t.a[0] || !s.chose || is_ctrl(b, me)) return;
    if (no_fifth(b, me)) b.no_act = 1;
    else if (s.arg != 4) { t.a[1] = s.arg; s.arg = 4; }
  } else if (h == H_PRE) {
    if (b.cx.atk == me) t.a[0] = 0;
  } else if (h == H_USE_END) {
    if (b.cx.atk == me && t.a[1] >= 0) { pp_add(b, me, 4, 1); pp_sub(b, me, t.a[1], 1); t.a[1] = -1; }
  } else if (h == H_LEAVE) {
    // 只有主动切换或阵亡才转为落败；被强制换下时双方的决斗一起解除
    duel_end(b, me, voluntary(b, me) || P(b, me).hp <= 0);
  } else if (P(b, me).hp <= 0) duel_end(b, me, true);
}
FX_ON(X_LOSE, H_PHASE) {
  if (n_alive(b, me) <= 1) return;                    // 己方最后一只时失效
  if (b.acting == me && b.s[me].chose && sm_is(b, opp(me), 2097) && no_fifth(b, me)) b.no_act = 1;
}
FX_ON(X_CAP, H_CAP) { if (foe_atk(b, me)) dmg_cap(b, t.a[0]); }
FX_ON(X_IMM_BIG, H_CUT) { if (foe_atk(b, me) && b.cx.dmg > t.a[0] && !b.cx.ign_block) block_dmg(b); }
FX_ON(X_ATK0, H_POWER) { if (my_atk(b, me)) b.cx.atk_val = 1; }
FX_ON(X_SILENCE_HEAL, H_TURN_END) { if (!has_st(b, me, t.a[0])) { del_fx(b, me, t); heal_frac(b, me, 1, 1); } }
FX_ON(X_VOID_UP, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }
FX_ON(X_ADD_FIX, H_AFTER) { if (my_atk(b, me) && b.cx.hit) { const int v = t.a[0]; use_cnt(b, me, t); fix_dmg(b, me, opp(me), v); } }
FX_ON(X_SWITCH_ST, H_ROUND_START) { if (b.s[opp(me)].switched) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_ON(X_TYPE_BACK, H_LEAVE) { P(b, me).type = P(b, me).type0; }
FX_ON(X_NOACT, H_PHASE) { if (b.acting == opp(me)) b.no_act = 1; }
FX_ON(X_NEXT_ST, H_OPP_ENTER) { const int st = t.a[0]; del_fx(b, me, t); inflict(b, me, opp(me), st); }
FX_ON(X_CONVERT, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); heal(b, me, v); } }
FX_ON(X_NO_ATTR, H_VALID) { if (attr_by_foe(b, me) && !b.cx.invalid) invalid_skill(b); }
FX_ON(X_FIRST_PEND, H_ENTER) { const int n = t.a[0]; del_fx(b, me, t); count_fx(b, me, X_FIRST, n); }
FX_ON(X_FIRST, H_FIRST, H_POWER, H_USE_END) {
  if (h == H_FIRST) { if (b.s[me].chose) must_first(b, me, 3); }
  else if (h == H_POWER) { if (my_atk(b, me)) b.cx.must_crit = 1; }
  else if (b.cx.atk == me) use_cnt(b, me, t);
}
FX_ON(X_KING_PEND, H_ENTER) { del_fx(b, me, t); add_fx(b, me, X_KING_DEF, 2, -1, TF_ROUND); }
FX_ON(X_KING_DEF, H_DOWN, H_PINK_IN) {
  if (h == H_DOWN) { if (foe_atk(b, me)) b.cx.down += 50; }
  else if (b.pk.kind == K_FIX) b.pk.amt -= b.pk.amt / 2;
}
FX_ON(X_GL, H_PRIO, H_AFTER) {
  if (h == H_PRIO) { if (const SkillDef* s = chosen(b, me); s && s->cat != ATTR) b.prio[me] += 2; }
  else if (my_atk(b, me)) { use_cnt(b, me, t); if (b.cx.hit) inflict(b, me, opp(me), S_ASH, 80); }
}
FX_ON(X_FXOFF, H_VALID) { if (b.cx.atk == opp(me)) b.cx.fx_off = 1; }
FX_ON(X_SEAL_ATK_T, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) invalid_skill(b); }
FX_ON(X_HALF_CUT, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) { dmg_cut(b, t.a[0]); use_cnt(b, me, t); } }
FX_ON(X_HALF_DOWN, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.down += t.a[0]; use_cnt(b, me, t); } }
FX_ON(X_PINK_RED, H_PINK_IN) { const int v = t.a[0]; use_cnt(b, me, t); b.pk.amt -= b.pk.amt * std::min(v, 100) / 100; }
FX_ON(X_NULL_ATK, H_VALID) { if (foe_atk(b, me)) b.cx.no_atk = b.cx.fx_off = 1; }
FX_ON(X_NO_PRIO, H_SPEED) { if (b.prio[opp(me)] > 0) b.prio[opp(me)] = 0; }
FX_ON(X_BLOOM_DMG, H_DMG_PRE) { if (b.cx.atk == me) { const int v = t.a[0]; del_fx(b, me, t); pct_dmg(b, me, opp(me), v); } }
FX_ON(X_NODEC, H_MASK) {}                              // 只作标记（回合类，可被消除）
FX_ON(X_GL_SHIELD, H_PRE) { if (my_atk(b, me) && (t.a[0] >> b.s[me].act & 1)) b.cx.ign_shield = 1; }
FX_ON(X_FORCE, H_VALID) { if (b.cx.atk == me) { b.force_hit(); if (b.cx.slot == 4 && P(b, me).sm == 1862 && P(b, me).v[2] > 0 && b.cx.forced == 1) b.cx.forced = 0; del_fx(b, me, t); } }   // 第五被魂印加了威力时属于变威力，无效也照样打出伤害（cv36867540）

// ═════════════════ 星光·艾欧丽娅 ═════════════════
FX_USE(766) { if (clear_up(b, me, opp(me))) bind_fx(b, me, X_CAP, a[0], {a[1]}, a[1]); }
FX_USE(741) { react_fx(b, me, X_IMM_BIG, a[0], {a[1]}); }
FX_USE(1613) { if (has_up(b, me)) return; drain_fix(b, me, a[0]); if (acted_first(b, me)) drain_fix(b, me, a[1]); }
FX_USE(2176) {
  if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK) return;
  const Pet& q = P(b, opp(me)); int best = -1, pw = -1;
  for (int i = 0; i < 5; i++) if (q.sk[i] && SK[q.sk[i]].cat != ATTR && SK[q.sk[i]].power > pw) { pw = SK[q.sk[i]].power; best = i; }
  if (best >= 0) pp_zero(b, me, opp(me), best);
}
FX_USE(2039) { react_fx(b, me, 2039, a[0], {a[1], a[2], a[3]}); }
FX_ON(2039, H_UP_LOST) { if (b.ev2 == 2) return; const int p = t.a[0], st = t.a[1], n = t.a[2]; if (inflict(b, me, opp(me), st, p) != INF_OK) imm_atk_n(b, me, n); }
FX_WHILE(2247, H_PRIO) { if (n_alive(b, me) == 1) b.prio[me] += 1; }
FX_WHILE(2142, H_SPEED) { if (b.prio[opp(me)] > 0) b.prio[opp(me)] = 0; }
// 艾欧丽娅的无视减伤含所有百分比和点数减伤，只有坚硬除外（作者回答 read/cv50462359#reply309286610833、opus/1212937741234339858#reply302471317345）。
// 放在 H_UP：坚硬在此之前已经扣过，之后的通用、非通用、点数减伤全部还原
FX_WHILE(2503, H_UP) { if (b.cx.atk == me && in_duel(b, opp(me))) b.cx.ign_down = 2; }
FX_USE(1099) { if (clear_up(b, me, opp(me))) count_fx(b, me, E_IMM_ST_N, a[0]); }
FX_USE(1515) { if (P(b, opp(me)).hpmax < a[2]) pct_dmg(b, me, opp(me), panel_val(b, me, a[3]) * a[4] / 100); }
FX_WHILE(1515, H_UP) { if (fx_ok(b) && P(b, opp(me)).hpmax > a[0]) b.cx.up += a[1]; }
FX_USE(2505) {
  Pet& p = P(b, me); const int lim = panel_val(b, me, a[2]) / std::max<int>(1, a[1]) * a[3];
  if (p.w[1] >= lim) return;
  p.w[1]++; inflict(b, me, opp(me), a[0]);
}

SOULMARK(2097, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_SPEED, H_PRE, H_LETHAL}), sm_2097) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      if (in_duel(b, me) || in_duel(b, o) || P(b, o).hp <= 0) break;
      for (int s : {me, o}) { cure(b, s); add_fx(b, s, X_DUEL, -1, -1, 0, {1, -1}); }
      break;
    case H_ROUND_START:
      p.w[0] = 0;
      if (P(b, me).hp > P(b, o).hp) { boost_all(b, me, 1); pp_add_all(b, me, 4); }
      else if (P(b, me).hp < P(b, o).hp) p.w[0] = 1;
      break;
    case H_PRIO: if (p.w[0]) b.prio[me] += 1; break;
    case H_SPEED: if (p.w[0]) b.ign_up[o] = 63; break;
    case H_PRE: if (p.w[0] && b.cx.atk == me) b.ign_up[o] = 63; break;
    case H_LETHAL:
      if (b.le.kind == K_KILL) break;                        // 秒杀不算致死伤害
      if (n_alive(b, me) == 1 && p.st[SPEED] > 0) { b.le.keep = 1; p.st[SPEED] = (i16)std::max(0, p.st[SPEED] - 170); }   // 直接改速度：没有公共操作
      break;
  }
}

// ═════════════════ 终末大天使 ═════════════════
FX_USE(1791) {
  const int total = b.s[0].shield + b.s[1].shield;
  clear_shield(b, me); clear_shield(b, opp(me));
  if (total > 0) pct_dmg(b, me, opp(me), total * (total > a[1] ? a[2] : a[0]) / 100);
}
FX_USE(1209) {
  const int o = opp(me), before = sum_up(b, me) + sum_down(b, me) + sum_up(b, o) + sum_down(b, o);
  clear_up(b, me, me); clear_down(b, me); clear_up(b, me, o); clear_down(b, o);
  const int k = before - (sum_up(b, me) + sum_down(b, me) + sum_up(b, o) + sum_down(b, o));
  if (k > 0) fix_dmg(b, me, o, k * a[0]);
}
FX_WHILE(954, H_PRIO) { if (P(b, me).hp < P(b, opp(me)).hp) b.prio[me] += 1; }
FX_USE(1695) { turns_fx(b, me, 1695, a[0], {a[1], a[2]}); }
FX_ON(1695, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  if (full_hp(b, me)) pct_dmg(b, me, opp(me), frac(b, me, 1, t.a[1]));
  else heal_hit(b, me, frac(b, me, 1, t.a[0]));
}
FX_USE(1792) {
  const int v = a[0] * (has_shield(b, me) ? 1 : 2);
  typed_dmg(b, me, opp(me), v, tix(69 /*光 暗影*/));
  if (v > b.s[me].shield) add_shield(b, me, v - b.s[me].shield);     // 不可叠加
}
FX_USE(855) { count_fx(b, me, 855, 1, {a[0]}); }
FX_ON(855, H_HURT, H_LETHAL) {
  const bool le = h == H_LETHAL;
  const int kind = le ? b.le.kind : b.hu.kind, amt = le ? b.le.amt : b.hu.amt, pct = t.a[0];
  if ((kind != K_ATK && kind != K_TYPED) || (le && (b.le.keep || b.le.virt))) return;
  use_cnt(b, me, t); true_dmg(b, me, opp(me), amt * pct / 100);
}
void zero_reflect(B& b, int me, i32 amt) {                                            // 伤害前效果已把体力打到 0，攻击伤害照样打出、照样反馈（ 第 1 局第 43 步：435 反馈 870）
  if (Timed* t = find_fx(b, me, 855)) { const int pct = t->a[0]; use_cnt(b, me, *t); true_dmg(b, me, opp(me), amt * pct / 100); }
}
FX_USE(1793) { count_fx(b, me, 1793, a[0], {a[1]}); }
FX_ON(1793, H_AFTER) { if (foe_atk(b, me) && b.cx.dealt > 0) { const int lim = t.a[0]; use_cnt(b, me, t); if (b.cx.dealt > lim) heal(b, me, P(b, me).hpmax, true); } }   // 0 血也回（rpid 286005752353）
FX_USE(1138) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) inflict(b, me, opp(me), a[3], a[2]); }

SOULMARK(1579, hooks({H_ROUND_START, H_PRIO, H_HIT, H_PRE, H_ONHIT, H_BATTLE_END}), sm_1579) {
  switch (h) {
    case H_ROUND_START: p.w[0] = 0; break;
    case H_PRIO: if (hp_below(b, me, 1, 2)) b.prio[me] += 2; break;
    case H_HIT: if (foe_atk(b, me) && !has_up(b, me)) b.cx.dodge = 1; break;
    case H_PRE: if (foe_atk(b, me) && !has_up(b, me)) punish(b, me, p, 1); break;
    case H_ONHIT: if (foe_atk(b, me) && hp_below(b, me, 1, 2)) forgive(b, me, p, true); break;
    case H_BATTLE_END:
      if (!has_up(b, me)) punish(b, me, p, 2);
      if (hp_below(b, me, 1, 2)) forgive(b, me, p, false);
      break;
  }
}

// ═════════════════ 原始黑洞·尤纳斯 ═════════════════
FX_USE(1139) {
  dispel(b, me, me); dispel(b, me, opp(me));
  inflict(b, me, opp(me), a[2], 100, a[0]); inflict(b, me, me, a[2], 100, a[0]);
  if (has_st(b, me, a[2])) add_fx(b, me, X_SILENCE_HEAL, -1, -1, 0, {a[2]});
}
FX_USE(2253) { typed_dmg(b, me, opp(me), std::abs(P(b, me).hp - P(b, opp(me)).hp) * a[0] / 100, tix(a[1])); }
FX_USE(2254) {
  const int cut = P(b, me).hpmax * a[0] / 100, k = cut / std::max<int>(1, a[1]) * a[2];      // 减的是体力上限，当前体力不扣，只会被新上限压住（ 第 4 局第 36 步：1153→1038）
  if (k <= 0) return;
  add_hpmax(b, me, -cut);
  Timed* t = find_fx(b, me, X_VOID_UP);
  if (t) add_i16(t->a[0], k); else add_fx(b, me, X_VOID_UP, -1, -1, TF_KEEP, {k});
}
FX_USE(2240) { if (cure(b, me) || cond_free(b, me)) set_power(b, b.cx.power * (100 + a[0]) / 100); }
FX_USE(448) { turns_fx(b, me, 448, a[0], {a[1], a[2], a[3], a[4], a[5], a[6]}); }
FX_ON(448, H_DMG_PRE) { if (b.cx.atk == me) for (int i = 0; i < 6; i++) if (t.a[i] < 0) drop(b, me, opp(me), i, -t.a[i]); }

SOULMARK(1919, hooks({H_ROUND_START, H_VALID, H_AFTER, H_HURT}), sm_1919) {       // v[0]：已失去免疫
  switch (h) {
    case H_ROUND_START: {
      if (!p.v[0]) {
        i32 sum = 0; for (int i = 0; i < b.s[me].n; i++) if (!b.s[me].pet[i].gone) sum += b.s[me].pet[i].hpmax;
        if (p.hpmax * 2 >= sum) p.v[0] = 1;
      }
      if (p.v[0]) add_hpmax(b, me, -(p.hpmax / 10));
      else add_hpmax(b, me, p.hpmax / 100);   // 只加上限，不加当前体力（实战 ：1016-510=506； 同）
      break;
    }
    case H_VALID: if (!p.v[0] && foe_atk(b, me) && !b.cx.invalid) imm_attack(b); break;
    case H_AFTER: if (foe_atk(b, me) && b.cx.dealt > 0) p.v[0] = 1; break;
    case H_HURT: if (b.hu.kind == K_TYPED && b.cx.on) p.v[0] = 1; break;            // 技能里的属性直接伤害才算；克雷弗德、空元、星魂的额外行动不算（cv40529899）
  }
}

// ═════════════════ 无限·欧根尼克 ═════════════════
FX_WHILE(594, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) inflict(b, me, opp(me), a[2], a[1]); }
FX_USE(440) { add_fx(b, me, 440, a[0], -1, TF_ROUND | TF_FOE, {a[1]}); }                  // 后出手挂上也不多给一回合：图标 74 当回合末就 3→2（实战 ，第 5、8 步我 PP 只扣 1）
FX_ON(440, H_USE_END) { if (b.cx.atk == opp(me) && b.cx.slot >= 0) pp_sub(b, opp(me), b.cx.slot, t.a[0] - 1); }
FX_USE(125) { react_fx(b, me, X_CAP, a[0], {a[1]}, a[1]); }
FX_USE(2060) { react_fx(b, me, 2060, a[0], {a[1], a[2], a[3]}); }
FX_ON(2060, H_AFTER) {
  if (!attr_by_foe(b, me)) return;
  const int p = t.a[0], st = t.a[1], den = t.a[2];
  if (inflict(b, me, opp(me), st, p) != INF_OK) heal_hit(b, me, frac(b, me, 1, den));
}
static void switch_trap(B& b, int me, int window, int pct, int st) { add_fx(b, me, X_SWITCH_ST, window + 1, -1, TF_ROUND | TF_SIDE, {pct, st}, st); }
FX_USE(1562) { if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK) switch_trap(b, me, a[2], a[3], a[4]); }
FX_USE(1036) { if (dispel(b, me, opp(me))) count_fx(b, me, X_ADD_FIX, a[0], {a[1]}); }
FX_USE(200) { if (has_up(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }

SOULMARK(1810, hooks({H_ROUND_START, H_PRIO, H_SPEED, H_PRE, H_POWER, H_PINK_IN, H_PINK_OUT}), sm_1810) {   // w[0] 视强为弱 w[1] 减固百 w[2] 增固百
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = !has_up(b, me);
      p.w[1] = !has_down(b, me) && P(b, me).hp < P(b, o).hp;
      p.w[2] = !has_down(b, me) && P(b, me).hp > P(b, o).hp;
      break;
    case H_PRIO: b.prio[me] += b.turn / 10; break;
    case H_SPEED: if (p.w[0]) b.inv_up[o] = 63; break;
    case H_PRE: if (p.w[0] && b.cx.atk == me) b.inv_up[o] = 63; break;
    case H_POWER: if (my_atk(b, me)) b.cx.power += 5 * b.turn; break;
    case H_PINK_IN: if (p.w[1]) b.pk.amt -= b.pk.amt * 60 / 100; break;
    case H_PINK_OUT: if (p.w[2]) b.pk.amt += b.pk.amt * 30 / 100; break;
  }
}

// ═════════════════ 龙琰 ═════════════════
FX_USE(1878) { if (has_round_fx(b, opp(me))) dispel(b, me, opp(me)); else drain_pct(b, me, 1, a[0]); }
FX_USE(805) { if (clear_up(b, me, opp(me))) pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(966) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) boost_all(b, me, a[2]); }
FX_USE(1842) { turns_fx(b, me, 1842, a[0], {a[1], a[2]}); }
FX_ON(1842, H_DMG_PRE) { if (b.cx.atk == me) drain_fix(b, me, P(b, me).hp < P(b, opp(me)).hp ? t.a[1] : t.a[0]); }
FX_USE(1762) { if (P(b, me).hp < P(b, opp(me)).hp && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) next_fx(b, me, BK_PRIO, 1, {a[2]}, 1762); }
FX_USE(1348) { react_fx(b, me, 1348, a[0], {a[1]}); }
FX_ON(1348, H_DMG_PRE) {
  if (!attr_by_foe(b, me)) return;
  if (!rand_st(b, me, t.a[0])) dispel(b, me, opp(me));
}
FX_USE(2255) {
  const int o = opp(me); const bool had = has_type(b, o, a[0]);
  if (const int t = tix(a[0])) { P(b, o).type = (u8)t; add_fx(b, o, X_TYPE_BACK, -1, -1, 0); }   // 改系别：没有公共操作
  if (had) seal_any(b, o, 1);
}

SOULMARK(1914, hooks({H_GAME_START, H_APPEAR, H_ROUND_START, H_PRE, H_DMG_PRE, H_ST_TRY, H_TURN_END}), sm_1914, hooks({H_GAME_START})) {
  // v[0] 上回合开始体力；w[0] 本次在场属性技能次数 w[1] 古咒 w[2] 本次在场已有回合开始记录 w[3] 本回合免控回血
  switch (h) {
    case H_GAME_START: {
      int mask = 0; Side& s = b.s[me];
      for (int i = 0; i < s.n; i++) {
        Pet& q = s.pet[i]; if (q.id != 4373) continue;                 // 龙焉
        mask |= 1 << i; q.hpmax0 += 70; q.hpmax += 70; q.hp += 70; for (i16& v : q.st) v += 70;   // 全能力+70：没有公共操作
      }
      if (mask) add_fx(b, me, X_GL_SHIELD, -1, -1, TF_SIDE | TF_LOCK, {mask});
      break;
    }
    case H_APPEAR: p.w[1] = 1; break;
    case H_ROUND_START:
      p.w[3] = !p.w[2] || p.hp <= p.v[0];
      p.w[2] = 1; p.v[0] = p.hp;
      break;
    case H_PRE:
      if (p.w[1] && b.cx.atk == me && b.cx.cat == ATTR) { if (++p.w[0] & 1) dispel(b, me, opp(me)); else clear_up(b, me, opp(me)); }
      break;
    case H_DMG_PRE:
      if (p.w[1] && b.cx.atk == me && b.cx.cat == ATTR && p.w[0]) typed_dmg(b, me, opp(me), 250, tix(p.w[0] & 1 ? 15 : 19));
      break;
    case H_ST_TRY: if (p.w[3]) b.st.immune = 1; break;
    case H_TURN_END: if (p.w[3]) heal_frac(b, me, 1, 3); break;
  }
}

// ═════════════════ 无为觉者 ═════════════════
FX_USE(2163) { if (has_round_fx(b, opp(me)) && !dispel(b, me, opp(me))) { if (a[0] >= 5) for (int i = 0; i < 5; i++) pp_zero(b, me, opp(me), i); else pp_zero_rand(b, me, opp(me), a[0]); } }
FX_USE(39) {
  const int o = opp(me);
  if (!chance(b, a[0])) return;
  pp_sub_all(b, o, a[1]);
  if (b.s[o].chose && P(b, o).pp[b.s[o].arg] <= 0) add_fx(b, me, X_NOACT, 1, -1, 0);
}
NOOP(2190)   // 无为：不随命中生效，由魂印在战斗阶段结束时执行
FX_USE(1711) { if (clear_down(b, me)) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1868) { if (b.s[opp(me)].switched && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) inflict(b, me, opp(me), a[3], a[2]); }
FX_USE(185) { kill_fx(b, me, 185, {a[0]}); }
FX_ON(185, H_KILL) { if (has_st(b, opp(me), t.a[0])) add_fx(b, me, X_NEXT_ST, -1, -1, TF_SIDE, {t.a[0]}); }
FX_USE(179) { if (freed(b, me, 1) || (sm_is(b, me, 1862) && P(b, me).w[2]) || P(b, me).type == P(b, opp(me)).type) set_power(b, b.cx.power + a[0]); }
FX_USE(700) {
  if (acted_first(b, me) || freed(b, me, 2)) pp_sub_all(b, opp(me), a[0]);
  if (freed(b, me, 3) && acted_first(b, me)) dispel(b, me, opp(me));     // 紧随其后的 1083 只处理后出手
}
FX_USE(1257) { if (freed(b, me, 4) || !any_st(b, opp(me))) drain_pct(b, me, 1, a[0]); }
FX_USE(1248) {
  if (freed(b, me, 5) || any_st(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]);
  if (freed(b, me, 6)) kill(b, me, opp(me));                             // 456 的体力条件取消
}

SOULMARK(1862, hooks({H_GAME_START, H_MASK, H_PRE, H_POWER, H_DMG_PRE, H_USE_END, H_BATTLE_END, H_KILL2}), sm_1862, hooks({H_GAME_START})) {
  // v[2] 万相乖离层数；w[1] 本次出手前的 PP w[2] 本次用的是 PP 为 0 的技能
  switch (h) {
    case H_GAME_START: {
      i32 sum = p.hpmax; for (i16 v : p.st) sum += v;
      const i16 v = (i16)std::min<i32>(30000, sum / 2);                  // 能力值改写：没有公共操作
      p.hp = p.hpmax = p.hpmax0 = v; for (i16& s : p.st) s = v;
      break;
    }
    case H_MASK: if (b.ev == me) b.mk_free[me] = 1; break;
    case H_PRE:
      if (b.cx.atk != me || b.cx.slot < 0) break;
      p.w[1] = p.pp[b.cx.slot]; p.w[2] = p.w[1] <= 0; p.w[3] = 0;
      if (p.w[2]) { b.cx.must_hit = 1; add_fx(b, me, X_FORCE, -1, -1, 0); }
      else { cure(b, me); count_fx(b, me, E_IMM_ST_N, 1); }
      break;
    case H_POWER: if (b.cx.atk == me && b.cx.slot == 4) b.cx.power += 50 * p.v[2]; break;
    case H_DMG_PRE: if (b.cx.atk == me) if (Timed* t = find_fx(b, me, X_FORCE)) del_fx(b, me, *t); break;
    case H_USE_END:
      if (b.cx.atk != me || b.cx.slot < 0) break;
      p.pp[b.cx.slot] = (i8)std::max(0, p.ppmax[b.cx.slot] - p.w[1]);    // PP 反转：没有公共操作
      if (p.w[2] && p.v[2] < 6) { p.v[2]++; TR("    [%d] 万相乖离 %d", me, p.v[2]); }
      p.w[3] = p.w[2]; p.w[2] = 0;
      break;
    case H_BATTLE_END: if (!b.s[me].acted) wuwei(b, me); break;
    case H_KILL2:
      p.v[2] = p.w[3];                                                    // 先重置、再算“使用后触发”的这一层（ 0PP 击杀，第 76 步第五已不看属性）
      for (int i = 0; i < b.s[opp(me)].n; i++) if (b.s[opp(me)].pet[i].dead) vanish(b, opp(me), i);
      break;
  }
}

// ═════════════════ 帝皇之御 ═════════════════
FX_USE(1219) { if (dispel(b, me, opp(me))) next_fx(b, me, X_CONVERT, 1); }
FX_USE(995) { if (clear_up(b, me, opp(me))) drain_pct(b, me, 1, a[0]); }
FX_WHILE(1117, H_PRIO) { if (hp_below(b, me, 1, 2)) b.prio[me] += 2; }
FX_USE(753) { sacrifice(b, me); add_fx(b, me, X_NO_ATTR, a[0] + late(b, me), -1, TF_ROUND | TF_SIDE); }
FX_USE(1275) { sacrifice(b, me); add_fx(b, me, X_FIRST_PEND, -1, -1, TF_SIDE, {a[0]}); }
FX_USE(1276) { const int v = sacrifice(b, me); pct_dmg(b, me, opp(me), v / std::max<int>(1, a[0])); }
FX_USE(1277) {
  const int mine = P(b, me).hp, his = P(b, opp(me)).hp;
  if (mine > his) { if (mine > 1) lose_hp(b, me, mine - 1, me, K_COST); fix_dmg(b, me, opp(me), rnd(b, 350, 550)); }
  else if (mine < his) {
    const int v = sacrifice(b, me);
    fix_dmg(b, me, opp(me), std::min(v, P(b, opp(me)).hp - 1));          // 致命时对手残留 1 点
    inflict(b, me, opp(me), S_PALSY, 100, 2);
  }
}

SOULMARK(821, hooks({H_APPEAR, H_PRIO, H_ST_TRY, H_LETHAL, H_DEFEATED}), sm_821) {   // v[0]：首次登场的回合
  const bool on = p.v[0] && b.turn < p.v[0] + 2;
  switch (h) {
    case H_APPEAR: if (!p.v[0]) p.v[0] = b.turn; break;
    case H_PRIO: if (on) b.prio[me] += 2; break;
    case H_ST_TRY: if (on) b.st.immune = 1; break;
    case H_LETHAL:
      if (!on || !(b.le.kind == K_ATK || b.le.kind == K_FIX || b.le.kind == K_PCT)) break;   // 只认红伤和可被抗性响应的粉伤（opus935258334518312960）
      if (b.le.kind == K_ATK) fix_dmg(b, me, opp(me), b.le.amt);
      b.le.keep = 1;
      break;
    case H_DEFEATED: add_fx(b, me, X_KING_PEND, -1, -1, TF_SIDE); break;
  }
}

// ═════════════════ 格劳恩斯 ═════════════════
FX_USE(1210) { inflict(b, me, opp(me), a[1], a[0] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1)); }
FX_USE(469) { react_fx(b, me, 469, a[0], {a[1], a[2]}); }
FX_ON(469, H_AFTER) { if (attr_by_foe(b, me)) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(552) { if (any_st(b, opp(me)) && chance(b, a[0])) fix_dmg(b, me, opp(me), a[1]); }

SOULMARK(722, hooks({H_ROUND_START, H_PRIO, H_UP, H_BATTLE_END}), sm_722) {      // w[0] 高体 w[1] 对手异常
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = P(b, me).hp > P(b, o).hp; p.w[1] = any_st(b, o); break;
    case H_PRIO: if (const SkillDef* s = chosen(b, me); p.w[0] && s && s->cat != ATTR) b.prio[me] += 1; break;
    case H_UP: if (p.w[0] && my_atk(b, me)) b.cx.up += 50; break;
    case H_BATTLE_END:
      if (P(b, me).hp < P(b, o).hp && P(b, o).hp > 0) {
        if (inflict(b, me, o, S_PARA, 100, 2) == INF_OK) inflict(b, me, o, S_BURN, 100, 3);
        else count_fx(b, me, X_GL, 2);
      }
      if (p.w[1]) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      break;
  }
}

// ═════════════════ 修罗铠甲 ═════════════════
FX_WHILE(2554, H_POWER) { if (b.cx.atk == me) b.cx.atk_val = stat_val(b, me, ATK) + stat_val(b, me, SPA); }
FX_WHILE(2302, H_PRIO) { const Pet& q = P(b, opp(me)); for (int i = 0; i < 5; i++) if (q.sk[i] && q.pp[i] < 3) b.prio[me] += 1; }
FX_WHILE(2028, H_PRE) { if (b.cx.atk == me && type_mul(P(b, me).type, P(b, opp(me)).type) > 1.f) b.cx.must_hit = 1; }
FX_USE(2145) {
  const u64 m = P(b, me).stmask; bool any = false;
  for (int i = 0; i < N_STATUS; i++) {
    if (!(m >> i & 1)) continue;
    const int turns = P(b, me).status[i];
    if (!cure(b, me, bit(i))) continue;
    any = true; inflict(b, me, opp(me), i, 100, turns);
  }
  if (any) react_fx(b, me, X_FXOFF, a[0]);
}
FX_USE(1058) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) bind_fx(b, me, X_SEAL_ATK_T, a[2]); }
FX_USE(1855) { turns_fx(b, me, 1855, a[0], {a[1], a[2]}); }
FX_ON(1855, H_DMG_PRE) { if (b.cx.atk != me) return; heal_frac(b, me, 1, t.a[0]); if (!has_up(b, me)) pct_max(b, me, opp(me), 1, t.a[1]); }
FX_USE(1771) { if (reverse_up(b, me, opp(me))) bind_fx(b, me, 1684, a[0]); }
FX_USE(1477) { int k = clear_up(b, me, me); k += clear_up(b, me, opp(me)); if (k) drain_pct(b, me, 1, a[0]); }
FX_USE(2555) { kill_fx(b, me, 2555, {a[0]}); }
FX_ON(2555, H_KILL) { add_fx(b, me, X_NODEC, t.a[0], -1, TF_ROUND | TF_KEEP); }

SOULMARK(2128, hooks({H_GAME_START, H_APPEAR, H_ROUND_START, H_UP, H_DOWN, H_AFTER, H_NEW_END}), sm_2128, hooks({H_GAME_START})) {
  switch (h) {
    case H_GAME_START: p.v[0] = p.st[ATK] > p.st[SPA] ? 1 : p.st[SPA] > p.st[ATK] ? 2 : 0; break;
    case H_APPEAR: {
      if (!p.v[0]) break;
      Side& s = b.s[me]; const int bits = p.v[0] == 1 ? (1 << s.n) - 1 : 1 << s.act;
      for (int i = 0; i < s.n; i++) if (s.pet[i].sm == 2128) s.pet[i].v[1] &= (i16)~bits;   // 信仰对象唯一
      p.v[1] |= (i16)bits;
      break;
    }
    case H_ROUND_START: {
      const int y = p.v[2]; if (y <= 0) break;
      if (p.v[0] == 1) {
        Side& s = b.s[me]; int n = 0;
        for (int i = 0; i < s.n; i++) n += (p.v[1] >> i & 1) && !s.pet[i].gone;   // 满血和阵亡的信仰对象都参与均分（rpid 310648522865）
        if (n) for (int i = 0; i < s.n; i++) if ((p.v[1] >> i & 1) && alive(s.pet[i]) && s.pet[i].hp > 0) { if (i == s.act) heal(b, me, y / n); else heal_bench(b, me, i, y / n); }
      } else p.v[3] = (i16)y;
      if (!find_fx(b, me, X_NODEC)) p.v[2] = 0;
      break;
    }
    case H_UP: case H_DOWN: {
      i32 hp, mx;
      if (!(h == H_UP ? my_atk(b, me) : foe_atk(b, me)) || !faith_hp(b, me, p, hp, mx)) break;
      const i32 before = b.cx.dmg;
      if (h == H_UP) dmg_up(b, 15 * ((mx - hp) * 10 / mx)); else dmg_cut(b, 10 * (hp * 100 / (mx * 15)));
      add_i16(p.w[0], std::abs(b.cx.dmg - before));
      break;
    }
    case H_AFTER: if (p.v[3] > 0 && my_atk(b, me) && b.cx.hit) { const int v = p.v[3]; p.v[3] = 0; fix_dmg(b, me, opp(me), v); } break;
    case H_NEW_END: add_i16(p.v[2], p.w[0]); p.w[0] = 0; break;
  }
}

// ═════════════════ 枫眠 ═════════════════
FX_WHILE(572, H_AFTER) { if (fx_ok(b) && has_st(b, opp(me), a[0])) inflict(b, me, opp(me), a[2], a[1]); }
FX_USE(1084) { fix_dmg(b, me, opp(me), a[0] * (any_st(b, opp(me)) ? 2 : 1)); }
FX_USE(703) { react_fx(b, me, 703, a[0], {a[1]}); }
FX_ON(703, H_AFTER) { if (attr_by_foe(b, me) && b.cx.hit) pct_max(b, me, opp(me), 1, t.a[0]); }
FX_WHILE(836, H_PRIO) { if (P(b, me).hp > P(b, opp(me)).hp) b.prio[me] += a[0]; }
FX_USE(587) { react_fx(b, me, 587, a[0] + 1, {a[1]}); }              // 回合数先于击败系时点扣减，多给 1
FX_ON(587, H_DEFEATED) { const int v = std::min<int>(t.a[0], P(b, opp(me)).hp - 1); if (v > 0) true_dmg(b, me, opp(me), v); }
FX_USE(897) { kill_fx(b, me, 897, {a[0], a[1]}); }
FX_ON(897, H_NOT_KILL) { count_fx(b, me, X_HALF_CUT, t.a[0], {t.a[1]}); }

SOULMARK(1218, hooks({H_ROUND_START, H_POWER, H_BATTLE_END}), sm_1218, 0, hooks({H_BATTLE_END})) {   // 体力为 0 也触发（cv34789644）
           // w[0]：当回合必暴
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = !has_up(b, o);
      if (!p.w[0] && clear_up(b, me, o)) inflict(b, me, o, S_BURN);
      break;
    case H_POWER: if (p.w[0] && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_BATTLE_END: if (any_st(b, me) || any_st(b, o)) pp_sub_all(b, o, 2); break;
  }
}

// ═════════════════ 克雷弗德 ═════════════════
FX_USE(2149) { construct(b, me, 0); if (acted_first(b, me)) dispel(b, me, opp(me)); }
FX_USE(2150) { construct(b, me, 1); if (acted_first(b, me)) count_fx(b, me, X_HALF_DOWN, 1, {50}); }
FX_USE(2151) { construct(b, me, 2); }
FX_WHILE(2151, H_USE_END) { if (b.cx.atk == me && fx_ok(b) && acted_first(b, me) && b.cx.slot >= 0) pp_add(b, me, b.cx.slot, 1); }
FX_USE(2152) { construct(b, me, 3); }
FX_WHILE(2152, H_UP) { if (b.cx.atk == me && fx_ok(b) && acted_first(b, me)) b.cx.up += 50; }
FX_USE(2153) {
  if (!sm_is(b, me, 1845)) return;
  const int k = P(b, me).w[0];
  if (k & 1) dispel(b, me, opp(me));
  if (k & 2) count_fx(b, me, X_HALF_DOWN, 1, {50});
  if (k & 8) b.cx.up0 += 50;
}
FX_WHILE(2153, H_USE_END) { if (b.cx.atk == me && fx_ok(b) && sm_is(b, me, 1845) && (P(b, me).w[0] & 4) && b.cx.slot >= 0) pp_add(b, me, b.cx.slot, 1); }
FX_USE(1876) {
  if (!has_down(b, me)) return;
  i8 u[6]; memcpy(u, P(b, me).stage, 6); bool ok = false;
  for (int i = 0; i < 6; i++) if (u[i] < 0) ok |= drop(b, me, opp(me), i, -u[i]) > 0;
  clear_down(b, me);
  if (ok) seal_any(b, opp(me), a[0]);
}
FX_USE(1600) { if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK) switch_trap(b, me, a[3], a[4], a[5]); else next_fx(b, me, 58, a[2]); }
FX_WHILE(2155, H_PRIO, H_SPEED, H_PRE) {
  if (!sm_is(b, me, 1845)) return;
  if (h == H_PRIO) { if (n_con(P(b, me)) < 2) b.prio[me] -= 1; }
  else if (n_con(P(b, me)) >= 2 && (h == H_SPEED || b.cx.atk == me)) { b.ign_dn[me] = 63; b.ign_up[opp(me)] = 63; }
}
FX_USE(2155) { if (sm_is(b, me, 1845) && n_con(P(b, me)) < 2) drain_pct(b, me, 1, 3); }
FX_USE(2154) { if (sm_is(b, me, 1845)) P(b, me).w[3] = 1; }

SOULMARK(1845, hooks({H_ROUND_START, H_PRIO, H_UP, H_DOWN, H_ACT_END, H_TURN_END}), sm_1845) {
  switch (h) {
    case H_ROUND_START: p.w[2] = (i16)n_con(p); p.w[1] = p.w[2] >= 2 ? 2 : 1; break;
    case H_PRIO: if (const SkillDef* s = chosen(b, me); p.w[1] == 2 && s && s->cat != ATTR) b.prio[me] += 1; break;
    case H_UP: if (p.w[1] == 2 && my_atk(b, me)) b.cx.up += 15 * p.w[2]; break;
    case H_DOWN: if (p.w[1] == 1 && foe_atk(b, me)) b.cx.down += 10 * (4 - p.w[2]); break;
    case H_TURN_END: if (p.w[1] == 1) for (int i = 0; i < 5; i++) if (p.sk[i] && SK[p.sk[i]].cat != ATTR) pp_add(b, me, i, 1); break;
    case H_ACT_END: {
      if (b.acting != me) break;
      const bool blocked = b.s[me].chose && !b.s[me].acted && (is_ctrl(b, me) || b.no_act);
      if (blocked || p.w[3]) { p.w[3] = 0; drehmer(b, me, p); }
      break;
    }
  }
}

// ═════════════════ 尤莉米特 ═════════════════
FX_USE(1381) { if (dispel(b, me, opp(me))) react_fx(b, me, E_REFLECT_ST, a[0]); }
FX_USE(1800) {
  const int layers = bloom_layers(b, me), live = n_alive(b, me) - 1, gone = n_dead(b, me);
  const int cut = live * a[0] + layers * a[1], v = gone * a[2] + layers * a[3];
  if (cut > 0) count_fx(b, me, X_PINK_RED, 1, {cut});
  if (v > 0) drain_fix(b, me, v);
}
FX_USE(1801) { if (b.s[me].atk_last <= 0) pct_max(b, me, opp(me), 1, a[0]); }
FX_USE(1708) { const Side& s = b.s[me]; if (!s.atk_taken && !s.pink_taken && !s.true_taken) bind_next(b, me, BK_FOE_PRIO, a[0], {a[1]}, 1708); }
FX_USE(1090) { kill_fx(b, me, 1090, {a[0]}); }
FX_ON(1090, H_KILL2) { add_fx(b, me, X_NULL_ATK, t.a[0], -1, TF_ROUND | TF_SIDE); }

SOULMARK(2080, hooks({H_ENTER, H_HIT, H_AFTER, H_USE_END, H_UP, H_PINK_OUT, H_LETHAL, H_DEFEATED}), sm_2080, hooks({H_ENTER})) {
  const int o = opp(me);
  const auto fade = [&](i32 dmg) {                     // 被攻击技能命中后失去群辉加护：对手下回合先制效果失效、不能主动切换。两个都绑对手，自己倒下也照样生效；官方只写锁切换“以回合类效果形式”
    p.w[4] = 0; p.v[0] = (i16)std::min<i32>(30000, dmg);
    plain(bind_next(b, me, X_NO_PRIO, 1)); bind_next(b, me, BK_NO_SWITCH, 1, {}, 2080);
  };
  if (&p != &P(b, me)) {                              // 场下：己方其他精灵首次出战时获得群芳加护
    if (h == H_ENTER && P(b, me).enters == 1 && p.v[1] < 5) p.v[1]++;
    return;
  }
  switch (h) {
    case H_ENTER: p.w[4] = 1; break;
    case H_HIT: if (p.w[4] && b.cx.atk == o && has_round_fx(b, o)) b.cx.dodge = 1; break;
    case H_AFTER: {
      p.w[5] = 0;                                      // 挨了致死伤害但没倒下
      if (p.w[4] && b.cx.atk == o && b.cx.hit) {
        const SkillDef* s = b.cx.sk; const Pet& q = P(b, o); int k = 0;
        for (int i = 0; i < 5; i++) k += q.sk[i] && SK[q.sk[i]].cat != s->cat;
        if (k) heal(b, me, 120 * k);
        if (b.cx.cat != ATTR) fade(b.cx.dealt);
      }
      if (p.v[1] > 0 && P(b, me).hp > 0 && P(b, o).hp > 0) {
        const int h0 = P(b, o).hp, h1 = P(b, me).hp;
        fix_dmg(b, me, me, 1); fix_dmg(b, me, o, 1);
        if (P(b, o).hp >= h0 && p.w[1] < p.v[1]) p.w[1]++;
        if (P(b, me).hp >= h1 && p.w[2] < p.v[1]) p.w[2]++;
      }
      break;
    }
    case H_USE_END:
      if (p.w[4] && b.cx.atk == o && !b.cx.hit && b.cx.dodge && !b.cx.invalid) { p.w[0]++; drain_fix(b, me, 120 * p.w[0]); }
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 20 * p.w[1]; break;
    case H_PINK_OUT: b.pk.amt += b.pk.amt * 20 * p.w[2] / 100; break;
    case H_LETHAL: if (p.w[4] && b.le.kind == K_ATK && b.le.src == o) p.w[5] = (i16)std::min<i32>(30000, b.le.amt); break;
    case H_DEFEATED: {
      if (p.w[4] && p.w[5]) fade(p.w[5]);              // 这一击直接打倒也算（：1465 → 图标 3873、829，下一只的 3874 = 1465×20%×4 层 = 1172）
      p.w[5] = 0;
      const int n = p.v[1]; if (!n) break;
      Side& s = b.s[me];
      for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) {      // 场下回 PP：没有公共操作
        Pet& q = s.pet[i];
        for (int k = 0; k < 5; k++) if (q.sk[k]) q.pp[k] = (i8)std::min<int>(q.ppmax[k], q.pp[k] + n);
      }
      if (p.v[0] > 0) add_fx(b, me, X_BLOOM_DMG, -1, -1, TF_SIDE, {std::min(30000, p.v[0] * 20 * n / 100)});
      p.v[1] = 0;
      break;
    }
  }
}
}  // namespace seer
