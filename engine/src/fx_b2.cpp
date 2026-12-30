// 第2批 B：神觉·米斯蒂克、魔灵王·斯摩亚蒂、魂帝·天循道、蓓丽安特、镇世神岳·玄武、混沌魔君索伦森、洪荒·列奥尼达、
// 卫岳、希拓、圣灵守护奥斯卡、玛洛迪斯、瀚宇星皇。近似和未做到的内容见 docs/近似/b2.md。
// 增减伤口径：“提升/减少 x%”进通用区 cx.up / cx.down（只在 H_UP / H_DOWN 里加才有效）；“额外、翻倍、减半”用 dmg_up / dmg_cut。
#include "seer.h"
#include "hero_vow.h"
namespace seer {
namespace {
// ───── 自定义编号 4500～4599 ─────
enum : int {
  X_LOCK = 4500,        // 蚩庸之锁（挂在被锁精灵上，cnt=层数）
  X_SEALBIND,           // 4501 米斯蒂克登场：被封方 2 回合属性技能无效、攻击技能无法附加异常
  X_GUARD_M,            // 4502 米斯蒂克方：挡住被锁/被封对手的攻击技能附加弱化
  X_M_HALF,             // 4503 当回合受到的攻击/固定/百分比伤害 -50%
  X_M_NEXT,             // 4504 下回合先制+1 且必中
  X_M_VULN,             // 4505 对手下次受到的攻击伤害 +100%
  X_VOID_ATK,           // 4506 斯摩亚蒂：无效对手下次攻击技能
  X_CUT_PTS,            // 4507 下 n 次受到的攻击伤害 -a0 点
  X_BUF1620,            // 4508 天循道：下回合先制+1、增伤
  X_STRIP,              // 4509 被剥离系别（a0=原系别），下场恢复
  X_SOUL,               // 4510 咒骸魂契（key=系别下标）
  X_XINGZHI,            // 4511 星执（a0=记录的异常，对手从开局就看得到）
  X_KEEPER,             // 4512 星执者（a0=能量）
  X_PRIO_SK,            // 4513 下 n 次技能先制 +a0
  X_HURT_HEAL,          // 4514 下 n 次受到的攻击伤害转化为体力
  X_ENTER_HEAL,         // 4515 己方下只出战恢复 a0 体力
  X_FIRSTOFF,           // 4516 对手下只精灵首次使用的技能附加效果失效
  X_ZW,                 // 4517 八方真武帝（限时）
  X_FORCE,              // 4518 八方真武帝的强制执行
  X_CRIT_N,             // 4519 下 n 次攻击必定致命一击
  X_SEAL_ATK_T,         // 4520 回合类：对手的攻击技能无效
  X_NOUP,               // 4521 索伦森：对手无法处于能力提升状态
  X_ALLY_ATK, X_ALLY_PINK, X_ALLY_NOHEAL,   // 4522～4524 卫岳解放
  X_CUTPCT,             // 4525 下 n 次受到的攻击伤害减少 a0%
  X_PINK_HALF,          // 4526 下 n 次受到的固定/百分比伤害减少 a0%
  X_CONSEC,             // 4527 “连续使用”记录上次技能位
  X_ENTER_FULL,         // 4528 1979：下只出战恢复（a0 位：1 体力 2 PP）
  X_SEALATTR_T,         // 4529 回合类：持有者属性技能无效（玛洛迪斯重生失败）
  X_M_CRIT,             // 4530 下回合攻击必定致命一击
  X_NATURE,             // 4531 自然庇佑（记号；回血在 1296 里做）
  X_GIFT, X_BLESS,      // 4532、4533 星皇之赐 / 星皇之佑
  X_R20, X_RX2,         // 4534、4535 星皇之怒概率 +20% / 翻倍
  X_RFULL,              // 4536 下 n 次星皇之怒威力不减
  X_RHALF,              // 4537 下 n 次受到的攻击伤害额外减半
  X_RPRIO,              // 4538 下 n 次攻击技能先制+2
  X_SEAL_NEXT,          // 4539 下一回合持有者攻击技能无效
  X_ZHOUBIAN,           // 4540 宙变之殢（挂在对手身上，cnt=层数，下场清除）
};

int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
constexpr int TY_FIRE = 3, TY_NORMAL = 8;
inline bool mine(B& b, int me) { return b.cx.on && b.cx.atk == me; }                    // 我方正在使用技能（含属性）
inline bool theirs(B& b, int me) { return b.cx.on && b.cx.atk == opp(me); }
inline bool live_fx(const Timed* t) { return t && !(t->fl & TF_DELAY); }
inline bool is_invalid(B& b) { return b.cx.invalid || b.cx.dodge; }                    // 名词解释：被闪避也计为无效
inline int staged(int base, int v) { return v >= 0 ? base * (2 + v) / 2 : base * 2 / (2 - v); }
bool team_has(B& b, int side, int sm) { for (int i = 0; i < b.s[side].n; i++) if (alive(b.s[side].pet[i]) && b.s[side].pet[i].sm == sm) return true; return false; }
inline bool xuanwu_in_bag(B& b) { return team_has(b, 0, 2144) || team_has(b, 1, 2144); }

// 能力提升被“消除/吸取”（反转不算）：UPLOSS_TRY 记下提升项，UP_LOST 时看有没有变成负数

// ───── 蚩庸之锁 ─────
bool add_lock(B& b, int me, int n) {                                                    // me=米斯蒂克方；返回是否超过上限
  const int o = opp(me); if (P(b, o).hp <= 0) return false;
  Timed* t = find_fx(b, o, X_LOCK); const int old = t ? t->cnt : 0;
  add_fx(b, o, X_LOCK, -1, std::min(3, old + n), TF_MARK);
  if (!find_fx(b, me, X_GUARD_M)) add_fx(b, me, X_GUARD_M, -1, -1, TF_SIDE | TF_MARK);
  return old + n > 3;
}
inline bool mystic_on(B& b, int side) { return P(b, side).sm == 1878 && P(b, side).hp > 0; }

// ───── 拥君之盾(1) / 绝缘之罩(2)：p.w[2]=持有位 ─────
inline int held(B& b, int me) { return P(b, me).sm == 1723 ? P(b, me).w[2] : 0; }
void open_guard(B& b, int me, int bits) {
  Pet& p = P(b, me); if (p.sm != 1723 || p.hp <= 0) return;
  if ((bits & 1) && !(p.w[2] & 1)) { p.w[2] |= 1; TR("    [%d] 开启拥君之盾", me); add_shield(b, me, 300); }
  if ((bits & 2) && !(p.w[2] & 2)) { p.w[2] |= 2; TR("    [%d] 开启绝缘之罩", me); add_cover(b, me, 300); }
}

// ───── 星执 ─────
void xz_give(B& b, int me, const Pet& p) {
  if (find_fx(b, me, X_KEEPER)) return;
  const int k = unique_resist_slot(p);
  // a1：对手已经知道记录的是哪种异常（看到过它被转成星赐）；重新登场、记录没变就保留
  if (k >= 0) { const Timed* t = find_fx(b, me, X_XINGZHI); const int known = t && t->a[0] == p.rs_id[k] ? t->a[1] : 0; add_fx(b, me, X_XINGZHI, -1, -1, TF_SIDE | TF_MARK, {p.rs_id[k], known}); }
  else if (Timed* t = find_fx(b, me, X_XINGZHI)) del_fx(b, me, *t);   // 并列无星执（cv35429299）
}
int my_record(B& b, int me) {
  const Timed* t = find_fx(b, me, X_XINGZHI);
  return t && P(b, me).sm == 1844 ? t->a[0] : -1;
}
int keeper_spend(B& b, int me, Timed& t) {                                              // 消耗 15% 能量，至少 150
  const int e = t.a[0], c = std::min(e, std::max(150, e * 15 / 100));
  t.a[0] = (i16)(e - c); if (t.a[0] <= 0) del_fx(b, me, t); return c;
}

// ───── 星皇之怒 ─────（p.w[0]=本次行动待触发 p.w[1]=本次威力不减）
void rage_queue(B& b, int me, bool gem = true) {                                        // p.w[0]：1=技能生效时触发，2=本体无效时触发
  Pet& p = P(b, me); if (p.hp <= 0) return;                                            // 自己已经倒下（反噬等）就不再触发
  p.w[0] = gem ? 1 : 2;
  Timed* t = find_fx(b, me, X_RFULL); p.w[1] = t != nullptr; if (t) use_cnt(b, me, *t);
}
void rage_roll(B& b, int me) {                                                          // 技能效果里的 50%
  if (P(b, me).sm != 622) return;
  int pct = 50;
  if (live_fx(find_fx(b, me, X_R20))) pct += 20;
  if (Timed* t = find_fx(b, me, X_RX2)) { pct *= 2; use_cnt(b, me, *t); }
  if (chance(b, pct)) rage_queue(b, me);
}
void rage_effect(B& b, int me, int eid) {
  const int o = opp(me), late = b.stepno == 1 ? 1 : 0;                                  // 后出手则回合类多延续 1 回合
  switch (eid) {
    case 1094: if (!has_up(b, o)) pct_max(b, me, o, 1, 3); break;
    case 1095: add_fx(b, me, 821, 2 + late, -1, TF_ROUND, {}, 1095); next_fx(b, me, 843, 2, {2}, 1095); break;
    case 1096: next_fx(b, me, 776, 2, {}, 1096); count_fx(b, me, X_RHALF, 2); break;
    case 1097: { b.st_pierce = 1; const int r = inflict(b, me, o, S_BLIND, 50); b.st_pierce = 0;    // 二段失明无视异常抗性（作者 2026-09-14）
      if (r != INF_OK) add_fx(b, me, 478, 2 + late, -1, TF_ROUND, {}, 1097); } break;
    case 1098: count_fx(b, me, X_RPRIO, 2); break;
  }
}

// ───── 八方真武帝 ─────
bool zw_on(B& b, int me) { const Pet& p = P(b, me); return p.sm == 2144 && (p.v[3] || find_fx(b, me, X_ZW)); }
void zw_give(B& b, int me, int turns) { TR("    [%d] 获得八方真武帝 %d 回合", me, turns); add_fx(b, me, X_ZW, turns, -1, 0); }

// 法则级压制（索伦森）：任何效果都不能免疫，直接改等级
void suppress(B& b, int me) {
  Pet& q = P(b, opp(me)); if (q.hp <= 0) return;
  for (int i = 0; i < 6; i++) if (q.stage[i] > P(b, me).stage[i]) q.stage[i] = P(b, me).stage[i];
}
}  // namespace

// ═════════════════ 神觉·米斯蒂克（1878） ═════════════════
FX_ON(4500, H_VALID, H_HIT, H_ST_OUT, H_TURN_END) {                                     // 蚩庸之锁：me 为被锁方
  const bool m = mystic_on(b, opp(me));
  if (h == H_TURN_END) { if (P(b, opp(me)).sm != 1878 && --t.cnt <= 0) del_fx(b, me, t); return; }                // 米斯蒂克阵亡的当回合还算在场，不减（2026-12-28 实战）
  if (h == H_HIT) {
    if (!m || !mine(b, me)) return;
    static const float AM[] = {.25f, .35f, .45f, .55f, .7f, .85f, 1.f, 1.5f, 2.f, 2.5f, 3.f, 3.5f, 4.f};
    const int v = eff_stage(b, me, ACC), w = std::max(-6, v - t.cnt);
    b.cx.hit_mul = (i16)(b.cx.hit_mul * AM[w + 6] / AM[v + 6]);
    return;
  }
  if (m) return;
  if (h == H_VALID) { if (mine(b, me) && b.cx.cat == ATTR) invalid_skill(b); }
  else if (b.st.src == me && mine(b, me) && b.cx.cat != ATTR) b.st.pct = -1;
}
FX_ON(4501, H_VALID, H_ST_OUT) {                                                        // me 为被封方
  if (h == H_VALID) { if (mine(b, me) && b.cx.cat == ATTR) invalid_skill(b); }
  else if (b.st.src == me && mine(b, me) && b.cx.cat != ATTR) b.st.pct = -1;
}
FX_ON(4502, H_DROP_TRY) {
  if (!theirs(b, me) || b.cx.cat == ATTR) return;
  const bool window = t.a[0] == b.s[opp(me)].act + 1 && b.turn <= t.a[1];
  if (window || (find_fx(b, opp(me), X_LOCK) && !mystic_on(b, me))) b.deny = 1;
}
FX_ON(4503, H_DOWN, H_PINK_IN) { if (h == H_DOWN) { if (foe_atk(b, me)) b.cx.down += 50; } else b.pk.amt -= b.pk.amt / 2; }
FX_ON(4504, H_PRIO, H_PRE) { if (h == H_PRIO) b.prio[me] += 1; else if (mine(b, me)) b.cx.must_hit = 1; }
FX_ON(4505, H_UP, H_AFTER) {                                                          // 被米斯蒂克的属性技能命中也消耗（opus981776506821804033）
  if (h == H_UP) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.up += 100; use_cnt(b, me, t); } }
  else if (theirs(b, me) && b.cx.cat == ATTR && b.cx.hit) use_cnt(b, me, t);
}

SOULMARK(1878, hooks({H_APPEAR, H_PRE, H_TURN_END}), sm_1878) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      p.w[0] = b.turn;
      add_fx(b, o, X_SEALBIND, 2, -1, 0);
      add_fx(b, me, X_GUARD_M, -1, -1, TF_SIDE | TF_MARK, {b.s[o].act + 1, b.turn + 1});
      break;
    case H_PRE: {
      if (!theirs(b, me)) break;
      const int s1 = rnd(b, 6); int s2 = rnd(b, 5); if (s2 >= s1) s2++;
      int k = drop(b, me, o, s1, 1); k += drop(b, me, o, s2, 1);
      if (!k) add_fx(b, me, X_M_HALF, 1, -1, 0);
      if (b.cx.cat != ATTR) add_fx(b, me, X_M_NEXT, 1, -1, TF_DELAY);
      else { pct_max(b, me, o, 1, 3); count_fx(b, o, X_M_VULN, 1); }
    } break;
    case H_TURN_END: if (p.w[0] == b.turn && !b.s[o].acted) add_lock(b, me, 2); break;
  }
}

FX_USE(1471) { if (clear_up(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) heal_frac(b, me, 1, a[2]); }
FX_USE(2212) { add_fx(b, me, 2212, a[0], -1, TF_ROUND, {a[1], a[2]}); }                 // 后出手不延续（总表 02[14]）
FX_ON(2212, H_PRE, H_BLOCK) {
  if (!foe_atk(b, me)) return;
  if (h == H_PRE) { if (b.cx.power <= t.a[0] && inflict(b, me, opp(me), t.a[1]) != INF_OK) { t.a[3] = b.turn; t.a[4] = b.out_n; } }
  else if (t.a[3] == b.turn && t.a[4] == b.out_n) block_dmg(b);
}
FX_WHILE(1848, H_PRIO) { if (has_down(b, opp(me))) b.prio[me] += 2; }
FX_USE(449) { if (has_down(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1428) { if (chance(b, a[0])) drop_all(b, me, opp(me), 1); turns_fx(b, me, 1428, a[1], {a[2], a[3], a[4], a[5], a[6], a[7]}); }
FX_ON(1428, H_NEW_END) { for (int i = 0; i < 6; i++) if (t.a[i] < 0) drop(b, me, opp(me), i, -t.a[i]); }
FX_USE(1338) { boost_all(b, me, has_down(b, opp(me)) ? a[0] * 2 : a[0]); }
FX_USE(2076) { turns_fx(b, me, 2076, a[0], {a[1], a[2], a[3]}); }
FX_ON(2076, H_DMG_PRE) {
  if (!mine(b, me)) return;
  const int o = opp(me), before = P(b, o).hp;
  drain_pct(b, me, hp_below(b, me, 1, t.a[1]) ? 2 : 1, t.a[0]);
  if (b.hp_kept(o, before)) for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, t.a[2]);
}
FX_USE(2211) { if (add_lock(b, me, a[0])) bind_next(b, me, BK_FOE_PRIO, a[1], {a[2]}, 2211); }
FX_USE(2213) {
  const int v = P(b, me).hp; if (v <= 0) return;
  lose_hp(b, me, v, me, K_COST);
  add_fx(b, me, 2213, -1, -1, TF_SIDE, {v * a[0] / 100});
}
FX_ON(2213, H_ENTER) { const int v = t.a[0]; del_fx(b, me, t); add_shield(b, me, v); add_cover(b, me, v); }
FX_USE(2214) {
  const int o = opp(me); Timed* t = find_fx(b, o, X_LOCK); const int k = t ? t->cnt : 0;
  int l[5], m = 0; for (int i = 0; i < 5; i++) { const Pet& q = P(b, o); if (q.sk[i] && SK[q.sk[i]].cat != ATTR && q.pp[i] > 0) l[m++] = i; }
  if (m < k) b.cx.v[2] = 1;
  for (int i = 0; i < k && m > 0; i++) { const int j = rnd(b, m); pp_zero(b, me, o, l[j]); l[j] = l[--m]; }
}
FX_WHILE(2214, H_UP) { if (my_atk(b, me) && b.cx.v[2]) b.cx.up += a[0]; }
FX_USE(1827) { kill_fx(b, me, 1827, {a[0]}); }
FX_ON(1827, H_KILL) { add_fx(b, opp(me), BK_SEAL_ATTR, -1, t.a[0], TF_SIDE); }

// ═════════════════ 魔灵王·斯摩亚蒂（847） ═════════════════
FX_ON(4506, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) { invalid_skill(b); use_cnt(b, me, t); } }
FX_ON(4507, H_FLAT) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]); use_cnt(b, me, t); } }
SOULMARK(847, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_BATTLE_END}), sm_847) {
  switch (h) {
    case H_APPEAR:
      if (p.enters != 1) break;
      count_fx(b, me, X_VOID_ATK, 1);
      if (dispel(b, me, opp(me))) p.w[0] = 1;
      break;
    case H_ROUND_START:
      if (p.w[0]) { p.w[0] = 0; inflict(b, me, opp(me), S_FEAR); }
      if (hp_above(b, me, 1, 2)) add_fx(b, me, 821, 1, -1, TF_ROUND, {}, 847);
      p.w[1] = hp_below(b, me, 1, 2);
      break;
    case H_PRIO: if (p.w[1]) b.prio[me] += 1; break;
    case H_BATTLE_END: if (p.w[1]) heal_frac(b, me, 1, 3); break;
  }
}
FX_USE(1162) { turns_fx(b, me, 1162, a[0], {a[1], a[2], a[4], a[5]}); }
FX_ON(1162, H_DMG_PRE) { if (mine(b, me) && b.cx.hit && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) count_fx(b, me, X_CUT_PTS, t.a[2], {t.a[3]}); }
FX_USE(1085) { react_fx(b, me, 1085, a[0], {a[1], a[2]}); }
FX_ON(1085, H_AFTER) { if (foe_atk(b, me) && b.cx.hit && b.cx.dealt < t.a[0]) fix_dmg(b, me, opp(me), t.a[1]); }
FX_USE(571) { add_fx(b, me, 571, a[0] + 1, -1, TF_ROUND, {a[1]}); }    // 当回合加下 2 回合，最后一回合自身出手时结算。再次使用重新计时。
FX_ON(571, H_DMG_PRE) { if (mine(b, me) && t.turns == 1) { const int v = t.a[0]; del_fx(b, me, t); fix_dmg(b, me, opp(me), v); } }
FX_USE(1010) { if (clear_up(b, me, opp(me))) next_fx(b, me, 1010, a[0], {a[1]}); }
FX_ON(1010, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }

// ═════════════════ 魂帝·天循道（1620） ═════════════════
FX_ON(4508, H_PRIO, H_UP) { if (h == H_PRIO) b.prio[me] += 1; else if (my_atk(b, me)) b.cx.up += 100; }
FX_ON(4509, H_LEAVE) { P(b, me).type = (u8)t.a[0]; }
FX_ON(4510, H_ACT_END) {
  if (b.acting != me || t.a[1] == b.turn || P(b, opp(me)).hp <= 0) return;
  // 放出的当次行动就算第 1 次，每次行动结束后只做 1 次额外行动（实战 每步正好 1 个 350）：同侧的魂契一起记下本回合已做过
  for (int i = 0; i < b.s[me].nfx; i++) if (b.s[me].fx[i].eid == X_SOUL) b.s[me].fx[i].a[1] = (i16)b.turn;
  const int ty = t.a[0], v = t.a[2] + corpse_bonus(b, me); use_cnt(b, me, t); typed_dmg(b, me, opp(me), v, ty);
}
SOULMARK(1620, hooks({H_ROUND_START, H_AFTER, H_ACT_END}), sm_1620, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  if (h == H_ACT_END) { if (b.acting == me) corpse_exec(b, me); return; }
  if (h == H_ROUND_START) { p.w[0] = any_st(b, o); return; }
  if (mine(b, me)) { if (p.w[0] && my_atk(b, me) && b.cx.hit) drain_pct(b, me, 1, 3, true); return; }   // 0 血也触发（opus1223689822495834144）
  if (!foe_atk(b, me)) return;
  const int d = b.cx.hit ? b.cx.dealt : 0;
  if (p.hp <= 0 && d <= 300) return;                                                   // 被这一击打死，超过 300 的消除与反弹照样发生
  if (d > 300) { dispel(b, me, o); pct_dmg(b, me, o, d); inflict(b, me, o, S_TIRED); }
  else if (d < 300) add_fx(b, me, X_BUF1620, 1, -1, TF_DELAY);
}
FX_WHILE(2058, H_PRIO) { if (type_mul(P(b, me).type, P(b, opp(me)).type) > 1.f) b.prio[me] += 1; }   // 自身为对手天敌：自身属性克制对手
FX_USE(2057) { boost_all(b, me, type_mul(P(b, me).type, P(b, opp(me)).type) > 1.f ? a[0] * 2 : a[0]); }
FX_USE(2284) {
  const int o = opp(me); Pet& q = P(b, o); const TypeDef d = TYPE[q.type];
  if (q.hp <= 0 || (d.a == TY_NORMAL && !d.b) || (team_has(b, o, 2144) && !ally_mute(b, o))) return;          // 玄武：己方系别无法被剥离
  if (!find_fx(b, o, X_STRIP)) add_fx(b, o, X_STRIP, -1, -1, TF_MARK, {q.type});
  q.type = (u8)tix(TY_NORMAL); TR("    [%d] 系别被剥离", o);
  const bool orc = side_has(b, me, MK_ORACLE);                                         // 堕灵神谕：改从诅咒类里随机，且多附加 1 种（多出的一种未触发时按第一个被剥系别算）
  u64 pool = orc ? bit(S_CURSE) | bit(S_CURSE_FIRE) | bit(S_CURSE_DEATH) | bit(S_CURSE_WEAK) : ST_CTRL; int cnt = 0;
  for (int ty : {int(d.a), int(d.b), orc ? int(d.a) : 0}) {
    if (!ty) continue;
    if (cnt++ < 1 + !!d.b) corpse_strip(b, me);
    if (inflict(b, me, o, st_draw(b, pool)) != INF_OK) { const int ix = tix(ty); add_fx(b, me, X_SOUL, -1, a[0], 0, {ix, 0, a[1]}, ix); }
  }
}
FX_USE(1199) { if (steal_up(b, me, opp(me))) bind_fx(b, me, 679, a[0]); }
FX_USE(1427) { react_fx(b, me, 1427, a[0], {a[1], a[2]}); }
FX_ON(1427, H_HIT, H_DOWN) {
  if (!foe_atk(b, me)) return;
  if (h == H_DOWN) { if (t.a[3] == b.turn) b.cx.down += t.a[1]; return; }
  if (chance(b, t.a[0]) && !(b.cx.must_hit || b.cx.sk->must)) b.cx.dodge = 1; else t.a[3] = b.turn;
}
FX_USE(1151) { react_fx(b, me, 1151, a[0], {a[1]}); }
FX_ON(1151, H_PRE) { if (foe_atk(b, me)) boost_all(b, me, t.a[0]); }                    // 命中前（总表 02[44]）
FX_USE(573) { react_fx(b, me, 573, a[0], {a[1], a[2], a[3]}); }
FX_ON(573, H_UP_LOST) { if (b.ev2 != 2) inflict(b, me, opp(me), t.a[1], t.a[0], t.a[2]); }
FX_USE(1423) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) heal_frac(b, me, 1, a[2]); }

// ═════════════════ 蓓丽安特（1844） ═════════════════
FX_ON(4511, H_ST_IN) {                                                                  // 星执：记录的异常 → 3 回合星赐
  if (b.st.tgt != me || b.st.id != t.a[0]) return;
  cure(b, me, bit(t.a[0])); put_st(b, me, S_XINGCI, 3); b.st_conv = 1;
}
FX_ON(4512, H_ST_IN, H_AFTER, H_TURN_END, H_DEFEATED) {                                 // 星执者
  Pet& p = P(b, me);
  switch (h) {
    case H_ST_IN: { const int id = b.st.id; if (b.st.tgt == me && ((ST_CTRL | ST_WEAK) >> id & 1)) { cure(b, me, bit(id)); put_st(b, me, S_XINGCI, 3); b.st_conv = 1; } } break;   // 转化后按“未触发”算（cv35429299）
    case H_AFTER: if (mine(b, me) && P(b, opp(me)).hp > 0) { const int c = keeper_spend(b, me, t); true_dmg(b, me, opp(me), c); } break;
    case H_TURN_END: if (p.hp > 0) { const int c = keeper_spend(b, me, t); heal(b, me, c); } break;
    case H_DEFEATED: if (p.sm != 1844) t.a[0] = (i16)std::min(30000, t.a[0] + 300); break;
  }
}
SOULMARK(1844, hooks({H_GAME_START, H_APPEAR, H_DEFEATED}), sm_1844, hooks({H_GAME_START})) {
  switch (h) {
    case H_GAME_START: xz_give(b, me, p); break;
    case H_APPEAR: p.v[1] = p.hpmax; xz_give(b, me, p); break;
    case H_DEFEATED: {
      if (Timed* t = find_fx(b, me, X_XINGZHI)) del_fx(b, me, *t);
      vanish(b, me, (int)(&p - b.s[me].pet));
      add_fx(b, me, X_KEEPER, -1, -1, TF_SIDE | TF_MARK, {p.v[1] ? p.v[1] : p.hpmax});
    } break;
  }
}
FX_WHILE(1203, H_AFTER) { if (fx_ok(b) && b.cx.atk == me && b.cx.dealt < a[0]) count_fx(b, me, X_PRIO_SK, a[1], {a[2]}); }
FX_ON(4513, H_PRIO, H_AFTER) { if (h == H_PRIO) b.prio[me] += t.a[0]; else if (mine(b, me)) use_cnt(b, me, t); }
FX_USE(1314) { count_fx(b, me, X_HURT_HEAL, a[0]); }
FX_ON(4514, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); use_cnt(b, me, t); heal(b, me, v); } }
FX_USE(2168) { turns_fx(b, me, 2168, a[0], {a[1]}); }
FX_ON(2168, H_DMG_PRE) {
  if (!mine(b, me)) return;
  const int rec = my_record(b, me), v = t.a[0];
  if (rec >= 0 && !(ST_CTRL >> rec & 1)) true_dmg(b, me, opp(me), v);
  else { fix_dmg(b, me, opp(me), v); if (rec >= 0) heal(b, me, v); }
}
FX_USE(2169) {
  const int rec = my_record(b, me); const bool ctrl = rec >= 0 && (ST_CTRL >> rec & 1);
  boost_all(b, me, ctrl ? a[0] * 2 : a[0]);
  if (rec >= 0 && !ctrl) react_fx(b, me, 1683, a[1]);
}
FX_USE(931) { if (steal_up(b, me, opp(me))) pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(1702) { add_fx(b, me, 1702, -1, -1, 0, {a[0]}); }
FX_ON(1702, H_LEAVE) {                                                                  // 只认主动切换（回合开头、己方操作为切换）
  if (voluntary(b, me)) add_fx(b, me, X_ENTER_HEAL, -1, -1, TF_SIDE, {t.a[0]});
}
FX_ON(4515, H_ENTER) { const int v = t.a[0]; del_fx(b, me, t); heal(b, me, v); }
FX_USE(2167) {
  const int rec = my_record(b, me), o = opp(me); if (rec < 0) return;
  if (P(b, o).stmask & (ST_CTRL | ST_WEAK)) {
    const int turns = rnd(b, b.cfg.st_min, b.cfg.st_max);
    cure(b, o, ST_CTRL | ST_WEAK); put_st(b, o, rec, turns);
  }
  if (ST_CTRL >> rec & 1) drain_pct(b, me, 1, a[0]); else react_fx(b, me, 478, a[1]);
}
FX_USE(2102) { turns_fx(b, me, 2102, a[0], {a[1], a[2]}); }
FX_ON(2102, H_AFTER) { if (mine(b, me)) for (int i = 0; i < t.a[1]; i++) rand_st(b, me, 1, t.a[0], ST_WEAK); }
FX_USE(1654) { kill_fx(b, me, 1654, {a[0]}); }
FX_ON(1654, H_KILL) { add_fx(b, opp(me), X_FIRSTOFF, -1, t.a[0], TF_SIDE); }
FX_ON(4516, H_PRE) { if (mine(b, me)) { b.cx.fx_off = 1; use_cnt(b, me, t); } }

// ═════════════════ 镇世神岳·玄武（2144） ═════════════════
// p.v：0 已提升能力 1 气吞山河层数 2 本层获得回合 3 永久真武帝；p.w[0]=免疫秒杀的回合
FX_ON(4517, H_HIT) { (void)me; (void)t; (void)h; (void)b; }                             // 限时真武帝只作记号，效果由魂印结算
FX_ON(4518, H_VALID) {                                                         // 强制执行：排在最后结算，撤销无效/失效，但无效的攻击伤害仍归 0
  if (!mine(b, me) || !zw_on(b, me)) return;
  if (b.cx.invalid) { b.cx.invalid = 0; b.cx.forced = 1; }
  b.cx.fx_off = 0;
}
SOULMARK(2144, hooks({H_GAME_START, H_ROUND_START, H_LETHAL, H_ST_OUT, H_DOWN, H_UP, H_BLOCK, H_PINK_IMM, H_XDMG, H_PRE, H_USE_END}), sm_2144, hooks({H_GAME_START, H_ROUND_START}), hooks({H_USE_END})) {
  const bool on = &p == &P(b, me); const int o = opp(me);
  if (h == H_GAME_START) {
    if (p.v[0]) return;
    p.v[0] = 1;
    const int up = (p.st[DEF] + p.st[SPD]) * 15 / 100;                                  // 无公共操作：除速度外 5 项能力值直接改字段
    for (int i : {ATK, DEF, SPA, SPD}) p.st[i] = (i16)(p.st[i] + up);
    p.hpmax0 = (i16)(p.hpmax0 + up); p.hpmax = (i16)(p.hpmax + up); p.hp = (i16)(p.hp + up);
    return;
  }
  if (h == H_ROUND_START) {
    if (on && !has_up(b, me)) { add_fx(b, me, E_IMM_ST_SIDE, -1, 1, TF_SIDE, {}, 2144); p.w[0] = b.turn; }
    return;
  }
  if (!on) return;
  switch (h) {
    case H_LETHAL: if (b.le.kind == K_KILL && p.w[0] == b.turn) b.le.keep = p.hp; break;
    case H_ST_OUT:
      if (b.st.src != o || b.st.pct <= 0 || b.st.pct >= 100 || p.v[2] == b.turn || p.v[1] >= 5) break;
      p.v[2] = b.turn; p.v[1]++; TR("    [%d] 气吞山河 %d 层", me, p.v[1]);
      if (p.v[1] >= 5) p.v[3] = 1;
      break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 20 * p.v[1]; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 20 * p.v[1]; break;
    case H_BLOCK: if (foe_atk(b, me) && zw_on(b, me)) block_dmg(b); break;
    case H_PINK_IMM: if (zw_on(b, me)) b.pk.immune = 1; break;
    case H_XDMG: if (b.xd.tgt == me && zw_on(b, me)) b.xd.amt = 0; break;                    // 名词解释：免疫攻击伤害、属性伤害、固定伤害、百分比伤害
    case H_PRE: {
      if (mine(b, me) && zw_on(b, me)) {
        b.cx.must_hit = 1;
        if (Timed* t = find_fx(b, me, X_FORCE)) del_fx(b, me, *t);
        add_fx(b, me, X_FORCE, 1, -1, 0);
      }
      if (!b.cx.acted_first || P(b, o).hp <= 0) break;                                  // 任意一方先出手
      int k = -1; for (int i = 0; i < 5; i++) if (P(b, o).sk[i] && (k < 0 || P(b, o).pp[i] < P(b, o).pp[k])) k = i;
      if (k < 0) break;
      pp_sub(b, o, k, 1);
      if (P(b, o).pp[k] <= 0) { pp_add_all(b, me, 99); zw_give(b, me, 2); }
    } break;
    case H_USE_END: {
      if (b.cx.acted_first || (p.hp <= 0 && b.cx.atk != me)) break;                     // 任意一方后出手；0 血时只有自身后手的这份续航会触发（cv53161127）
      const int v = (panel_val(b, me, DEF) + panel_val(b, me, SPD)) * 25 / 100;
      heal(b, me, v, true); pct_dmg(b, me, o, v);
      if (b.pk.immune) { inflict(b, me, o, S_STONE); zw_give(b, me, 3); }               // 回合末获得：当回合+下 2 回合
    } break;
  }
}
FX_USE(856) { if (dispel(b, me, opp(me))) heal_frac(b, me, 1, a[0]); }
FX_USE(1119) { int k = clear_up(b, me, opp(me)); k += clear_up(b, me, me); if (k) next_fx(b, me, BK_PRIO, a[0], {a[1]}, 1119); }
FX_WHILE(1120, H_AFTER) { if (fx_ok(b) && b.cx.atk == me && b.cx.dealt < a[0]) add_shield(b, me, a[1]); }
FX_MISS(2593) { if (is_invalid(b)) { dispel(b, me, opp(me)); inflict(b, me, opp(me), S_STONE); } }
FX_USE(1852) { if (has_up(b, me)) clear_up(b, me, me); else boost_all(b, me, a[0]); }
FX_USE(1856) {
  i8 old[6]; memcpy(old, P(b, me).stage, 6);
  boost_all(b, me, a[0]);
  for (int i = 0; i < 6; i++) if (old[i] < 0) boost(b, me, i, -old[i]);
}
FX_USE(165) { turns_fx(b, me, 165, a[0], {a[1]}); }
FX_ON(165, H_NEW_END) { boost(b, me, DEF, t.a[0]); boost(b, me, SPD, t.a[0]); }
FX_USE(2271) { react_fx(b, me, 2271, a[0], {a[1], a[2], a[3]}); }
FX_ON(2271, H_UP_LOST) {                                                              // b.ev2：0 消除 1 吸取 2 反转
  if (b.ev2 != 2 && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) count_fx(b, me, X_CRIT_N, t.a[2]);
}
FX_ON(4519, H_POWER, H_AFTER) { if (my_atk(b, me)) { if (h == H_POWER) b.cx.must_crit = 1; else use_cnt(b, me, t); } }
FX_WHILE(2157, H_POWER) {                                                               // 防御/特防的提升并入攻击/特攻的提升
  if (b.cx.atk != me) return;
  const int s = b.cx.cat == PHY ? ATK : SPA, d = b.cx.cat == PHY ? DEF : SPD;
  const int up = std::max(0, eff_stage(b, me, d));
  if (up) b.cx.atk_val = std::max(1, staged(P(b, me).st[s], std::min(6, eff_stage(b, me, s) + up)));
}
FX_WHILE(2422, H_POWER) {
  if (b.cx.atk != me) return;
  const int s = b.cx.cat == PHY ? ATK : SPA;
  b.cx.atk_val = (b.cx.atk_val ? b.cx.atk_val : stat_val(b, me, s)) + b.s[me].shield;
}
FX_WHILE(645, H_POWER) { if (b.cx.atk == me && hp_below(b, me, 1, a[0])) b.cx.power = (i16)std::min(30000, b.cx.power * a[1]); }
FX_USE(1447) { if (hp_above(b, me, 1, a[0])) inflict(b, me, opp(me), a[2], a[1]); }
FX_WHILE(2592, H_AFTER) { if (b.cx.atk == me && b.cx.dealt <= 0) fix_dmg(b, me, opp(me), panel_val(b, me, a[1])); }   // 固有：被免疫攻击、命中效果失效时也附加（rpid 315252703281，2026-09-27）
FX_USE(2012) { kill_fx(b, me, 2012); }
FX_ON(2012, H_KILL2) { react_fx(b, me, X_SEAL_ATK_T, 1); }    // 图标 627 挂在使用者身上，是能被消掉的回合类效果（被圣战祝福消掉）
FX_ON(4520, H_VALID) { if (foe_atk(b, me)) invalid_skill(b); }

// ═════════════════ 混沌魔君索伦森（728） ═════════════════
FX_ON(4521, H_UP_TRY) { if (b.sg_tgt == opp(me)) b.deny = 1; }
SOULMARK(728, hooks({H_APPEAR, H_ROUND_START, H_PRE, H_USE_END, H_BATTLE_END, H_BLOCK, H_DOWN}), sm_728) {
  switch (h) {
    case H_APPEAR:
      if (clear_up(b, me, opp(me))) { add_fx(b, me, X_NOUP, 2, -1, TF_ROUND); count_fx(b, me, BK_FOE_SEAL_ANY, 1, {1}, 728); }   // 图标 2797 挂在索伦森身上，它阵亡就没了（2026-12-28 实战录像）
      break;
    case H_ROUND_START:
      suppress(b, me);
      p.w[1] = 0;
      if (!has_up(b, me) && chance(b, 50)) p.w[0] = 1; else p.w[1] = 1;   // 处于提升状态＝前置不成立，也走“未触发则”的减伤（2026-12-28 实战录像）
      break;
    case H_PRE: suppress(b, me); break;
    case H_USE_END: if (theirs(b, me)) p.w[0] = 0; suppress(b, me); break;
    case H_BLOCK: if (p.w[0] && foe_atk(b, me)) block_dmg(b); break;
    case H_DOWN: if (p.w[1] && foe_atk(b, me)) b.cx.down += 50; break;
    case H_BATTLE_END:
      suppress(b, me);
      if (has_up(b, me)) { const int v = std::min(p.hpmax / 3, p.hpmax - p.hp); if (v > 0) { heal(b, me, v); pct_dmg(b, me, opp(me), v); } }
      break;
  }
}
FX_USE(1215) {
  const int o = opp(me); if (b.s[o].shield <= 0) return;
  clear_shield(b, o); drop_all(b, me, o, P(b, me).hp < P(b, o).hp ? a[0] * 2 : a[0]);
}
FX_WHILE(1021, H_UP) {  // cv54329890 确认格劳瑞第五独立乘算，同效果号沿用同一算法
  if (fx_ok(b) && my_atk(b, me) && !has_up(b, opp(me))) dmg_up(b, a[0]);
}
FX_USE(1216) { if (reverse_up(b, me, opp(me))) { heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); } }
FX_USE(1133) {
  int k = 0; for (int i = 0; i < 6; i++) k += P(b, opp(me)).stage[i] == P(b, me).stage[i];
  if (k >= a[0]) fix_dmg(b, me, opp(me), k / a[0] * a[1]);
}

// ═════════════════ 洪荒·列奥尼达（1356） ═════════════════
// p.w：0 上次技能类型+1  1 本次 1 同类型 2 不同类型  2 战斗阶段结束时吸取的回合
SOULMARK(1356, hooks({H_ROUND_START, H_PRIO, H_PRE, H_DMG_PRE, H_UP, H_BATTLE_END}), sm_1356) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      if (any_st(b, me) || any_st(b, o)) { shield_same(b, me, frac(b, me, 1, 3)); pp_zero_rand(b, me, o, 1); }
      break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (s && p.w[0] == s->cat + 1) b.prio[me] += 1; } break;
    case H_PRE:
      if (!mine(b, me)) break;
      p.w[1] = !p.w[0] ? 0 : p.w[0] == b.cx.sk->cat + 1 ? 1 : 2;
      p.w[0] = (i16)(b.cx.sk->cat + 1);
      break;
    case H_DMG_PRE:
      if (!mine(b, me) || !p.w[1]) break;
      if (p.w[1] == 2) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      if (!rand_st(b, me, 1)) p.w[2] = b.turn;                                        // 普通形态没写“非限制类”，觉醒 2051 才写
      break;
    case H_UP: if (p.w[1] == 1 && my_atk(b, me)) b.cx.up += rnd(b, 50, 100); break;
    case H_BATTLE_END: if (p.w[2] == b.turn) drain_pct(b, me, 1, 3); break;
  }
}
FX_WHILE(1508, H_PRE) { if (b.cx.atk == me && b.cx.acted_first) b.cx.ign_imm = 1; }
FX_USE(1621) { if (chance(b, a[0])) pp_sub_all(b, opp(me), full_hp(b, me) ? a[1] * 2 : a[1]); }
FX_USE(1622) { react_fx(b, me, 1622, a[0], {a[1], a[2], a[3]}); }
FX_ON(1622, H_VALID) {
  if (!theirs(b, me) || b.cx.cat != ATTR || b.cx.invalid) return;
  if (chance(b, t.a[0])) invalid_skill(b); else count_fx(b, me, X_CUTPCT, t.a[1], {t.a[2]});
}
FX_ON(4525, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.down += t.a[0]; use_cnt(b, me, t); } }
FX_USE(1121) { count_fx(b, me, X_PINK_HALF, a[0], {a[1]}); }
FX_ON(4526, H_PINK_IN) { b.pk.amt -= b.pk.amt * t.a[0] / 100; use_cnt(b, me, t); }
FX_USE(1089) { react_fx(b, me, 1089, a[0], {a[1]}); }
FX_ON(1089, H_AFTER) {
  if (!foe_atk(b, me)) return;
  rand_st(b, me, t.a[0]);
}
FX_WHILE(1080, H_PRIO, H_USE_END) {
  if (h == H_PRIO) { const Timed* t = find_fx(b, me, X_CONSEC); if (t && t->a[0] == b.s[me].arg) b.prio[me] += 1; }
  else if (b.cx.atk == me && b.cx.slot >= 0) add_fx(b, me, X_CONSEC, -1, -1, 0, {b.cx.slot});
}
FX_ON(4527, H_USE_END) { if (mine(b, me) && b.cx.slot != t.a[0]) del_fx(b, me, t); }      // 换了别的技能即中断
FX_USE(1131) { const bool up = has_up(b, me); fix_dmg(b, me, opp(me), rnd(b, up ? a[2] : a[0], up ? a[3] : a[1])); }
FX_USE(1132) { const bool up = has_up(b, me); heal(b, me, rnd(b, up ? a[0] : a[2], up ? a[1] : a[3])); }
FX_WHILE(1249, H_AFTER) {
  if (!fx_ok(b) || b.cx.atk != me || b.cx.dealt <= 0) return;
  const int v = b.cx.dealt * a[0] / 100; heal(b, me, v, true); if (any_st(b, opp(me))) pct_dmg(b, me, opp(me), v);
}

// ───── 觉醒魂印 2051 ─────
// p.v：0 旧日之晷层数（下场保留） 1 对手本次出战的回合（0=开局）
// p.w：0 上次技能类型+1  1 本次 0 无上述效果 1 同类型 2 不同类型  2 回合末回复护盾值的回合  3 本次在场已无效次数  4 额外无效次数  5 本次在场已回满次数  6 本次在场得过日晷  7 回合末附加衰弱的回合
namespace {
void zhoubian_add(B& b, int me, int n) {
  const int o = opp(me); if (P(b, o).hp <= 0) return;
  Timed* t = find_fx(b, o, X_ZHOUBIAN);
  add_fx(b, o, X_ZHOUBIAN, -1, std::min(5, (t ? t->cnt : 0) + n), 0, {P(b, me).v[1] ? P(b, me).v[1] : 1});
}
}  // namespace
FX_ON(4540, H_NEW_END, H_DOWN, H_PINK_OUT, H_XDMG) {                                         // me=被附加方
  Pet& p = P(b, me);
  if (h == H_NEW_END) {                                                                 // 异常回合数不减少：扣减前先 +1
    for (int i = 0; i < N_STATUS; i++) if (p.stmask >> i & 1) p.status[i] = (i8)std::min(127, p.status[i] + 1);
    return;
  }
  if (b.turn - t.a[0] >= t.cnt) return;                                                 // 只影响本次在场的前 cnt 回合
  if (h == H_DOWN) { if (b.cx.atk == me) dmg_cut(b, 50); }
  else if (h == H_XDMG) { if (b.xd.src == me) b.xd.amt /= 2; }                           // 非真实伤害也含属性直接伤害（作者点名“古王”，rpid 304950047729，2026-07-05）
  else b.pk.amt /= 2;
}
SOULMARK(2051, hooks({H_OPP_ENTER, H_ROUND_START, H_PRIO, H_PRE, H_UP, H_VALID, H_AFTER, H_BATTLE_END}), sm_2051, hooks({H_OPP_ENTER})) {
  const int o = opp(me);
  if (h == H_OPP_ENTER) { p.v[1] = b.turn; return; }
  switch (h) {
    case H_ROUND_START: {
      int lost = 0; for (int i = 0; i < 5; i++) lost += p.ppmax[i] - p.pp[i];
      if (lost >= 12 && p.w[5] < p.v[0]) { p.w[5]++; p.w[4]++; heal(b, me, p.hpmax); pp_add_all(b, me, 99); }
      if (!p.w[6]) p.w[7] = b.turn;
      if (any_st(b, me) || any_st(b, o)) { shield_same(b, me, frac(b, me, 1, 3)); zhoubian_add(b, me, 1); }
      else p.w[2] = b.turn;
    } break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (s && p.w[0] == s->cat + 1) b.prio[me] += 1; } break;
    case H_PRE:
      if (!mine(b, me)) break;
      p.w[1] = !p.w[0] ? 0 : p.w[0] == b.cx.sk->cat + 1 ? 1 : 2;
      p.w[0] = (i16)(b.cx.sk->cat + 1);
      break;
    case H_UP: if (p.w[1] == 1 && my_atk(b, me)) b.cx.up += 50; break;
    case H_VALID: {                                                                     // 旧日之晷：无效对手 PP 为 1 或与之同类型的技能
      if (!theirs(b, me) || b.cx.invalid || !p.v[0] || p.w[3] >= p.v[0] + p.w[4]) break;
      const Pet& q = P(b, o); bool match = false;
      for (int i = 0; i < 5; i++) if (q.sk[i] && q.pp[i] == 1 && (i == b.cx.slot || SK[q.sk[i]].cat == b.cx.cat)) match = true;
      if (match) { p.w[3]++; invalid_skill(b); }
    } break;
    case H_AFTER:
      if (!mine(b, me)) break;
      if (!p.w[1]) { if (p.v[0] < 5) { p.v[0]++; p.w[6] = 1; TR("    [%d] 旧日之晷 %d 层", me, p.v[0]); } break; }
      if (p.w[1] == 2) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      if (!rand_st(b, me, 1, 100, ST_RAND_NL)) drain_pct(b, me, 1, 3);
      break;
    case H_BATTLE_END:
      if (p.w[2] == b.turn) { const int v = b.s[me].shield + b.s[o].shield; if (v > 0) heal(b, me, v); }
      if (p.w[7] == b.turn && inflict(b, me, o, S_WEAK, 100, 1) != INF_OK) zhoubian_add(b, me, 3);
      break;
  }
}

// ═════════════════ 卫岳（1723） ═════════════════
// p.v：0/1 原防御/特防  2 已改；p.w：0 登场回合  1 下回合双开  2 持有位
FX_ON(4522, H_UP) { if (my_atk(b, me)) b.cx.up += 100; }
FX_ON(4523, H_PINK_OUT) { b.pk.amt += b.pk.amt / 2; }
FX_ON(4524, H_HEAL_IN) { if (b.hl_tgt == opp(me)) heal_less(b, 100); }
SOULMARK(1723, hooks({H_ENTER, H_LEAVE, H_HEAL_IN, H_APPEAR, H_PRE, H_TURN_END, H_ROUND_START, H_ST_TRY, H_UP, H_PINK_OUT, H_DEFEATED}), sm_1723) {
  const int o = opp(me);
  switch (h) {
    case H_ENTER:
      if (!p.v[2]) { p.v[0] = p.st[DEF]; p.v[1] = p.st[SPD]; p.v[2] = 1; }              // 无公共操作：直接改面板，下场恢复
      p.st[DEF] = p.st[SPD] = std::min(p.st[ATK], p.st[SPA]);
      break;
    case H_LEAVE: if (p.v[2]) { p.st[DEF] = p.v[0]; p.st[SPD] = p.v[1]; p.v[2] = 0; } break;
    case H_HEAL_IN: if (b.hl_tgt == o) heal_less(b, 50); break;
    case H_APPEAR: p.w[0] = b.turn; break;
    case H_PRE: if (theirs(b, me) && p.w[0] == b.turn) open_guard(b, me, b.cx.cat != ATTR ? 1 : 2); break;
    case H_TURN_END: if (p.w[0] == b.turn && !b.s[o].acted) p.w[1] = 1; break;
    case H_ROUND_START: if (p.w[1]) { p.w[1] = 0; open_guard(b, me, 3); } break;
    case H_ST_TRY: if ((b.st.id == S_SUBMIT && (p.w[2] & 1)) || (b.st.id == S_PARA && (p.w[2] & 2))) b.st.immune = 1; break;
    case H_UP: if ((p.w[2] & 1) && my_atk(b, me)) b.cx.up += 50; break;
    case H_PINK_OUT: if (p.w[2] & 2) b.pk.amt += b.pk.amt / 4; break;
    case H_DEFEATED:
      if (p.w[2] & 1) add_fx(b, me, X_ALLY_ATK, 2, -1, TF_SIDE);
      if (p.w[2] & 2) add_fx(b, me, X_ALLY_PINK, 2, -1, TF_SIDE);
      if ((p.w[2] & 3) == 3) add_fx(b, me, X_ALLY_NOHEAL, 2, -1, TF_SIDE);
      p.w[2] = 0;
      break;
  }
}
FX_USE(1935) { count_fx(b, me, 1935, a[0]); }
FX_ON(1935, H_ST_TRY) { if (!b.st.reflect) { b.st.reflect = 1; use_cnt(b, me, t); } }
FX_USE(1973) { open_guard(b, me, 3); }
FX_USE(1974) { if (clear_up(b, me, opp(me))) pp_add_all(b, me, 99); }
FX_USE(717) { turns_fx(b, me, 717, a[0], {a[1], a[2]}); }
FX_ON(717, H_DMG_PRE) {
  if (!mine(b, me)) return;
  const int v = frac(b, opp(me), 1, t.a[0]), k = hp_below(b, me, 1, t.a[1]) ? 2 : 1;
  pct_dmg(b, me, opp(me), v); heal(b, me, v * k);
}
FX_USE(1975) { react_fx(b, me, 1975, a[0], {a[1], a[2], a[3]}); }
FX_ON(1975, H_HIT, H_ONHIT) {
  if (!foe_atk(b, me)) return;
  if (h == H_HIT) { if (chance(b, t.a[0])) b.cx.dodge = 1; }
  else inflict(b, me, opp(me), rnd(b, 2) ? t.a[2] : t.a[1]);
}
FX_WHILE(1976, H_PRIO, H_UP) {
  if (!(held(b, me) & 1)) return;
  if (h == H_PRIO) b.prio[me] += 1; else if (fx_ok(b) && b.cx.atk == me) dmg_up(b, 100);
}
FX_WHILE(1977, H_PRIO) { if (held(b, me) & 2) b.prio[me] += 1; }
FX_USE(1977) { if (held(b, me) & 2) pct_dmg(b, me, opp(me), frac(b, me, 1, a[0])); }
FX_USE(1978) { if (clear_up(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pct_dmg(b, me, opp(me), frac(b, me, 1, a[2])); }
FX_USE(1979) {
  Pet& p = P(b, me); if (p.hp > 0) lose_hp(b, me, p.hp, me, K_COST);
  int k = 0;
  if (dispel(b, me, opp(me))) k |= 1;
  if (clear_up(b, me, opp(me))) k |= 2;
  if (k) add_fx(b, me, X_ENTER_FULL, -1, -1, TF_SIDE, {k});
}
FX_ON(4528, H_ENTER) { const int k = t.a[0]; del_fx(b, me, t); if (k & 1) heal_frac(b, me, 1, 1); if (k & 2) pp_add_all(b, me, 99); }

// ═════════════════ 希拓（1829） ═════════════════
// p.v：0 战意层数  1 命运庇护
SOULMARK(1829, hooks({H_ROUND_START, H_HEAL_IN, H_TURN_END, H_PINK_IN, H_UP}), sm_1829) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: inflict(b, me, o, S_BURN, 100); break;
    case H_HEAL_IN: if (b.hl_tgt == o && has_st(b, o, S_BURN)) b.heal_block = 1; break;
    case H_TURN_END: {
      if (has_st(b, o, S_BURN) && p.v[0] > 0) true_dmg(b, me, o, 10 * p.v[0]);
      int gain = 2;
      for (int i = 0; i < b.s[me].n; i++) {
        const Pet& q = b.s[me].pet[i];
        if (i != b.s[me].act && alive(q) && (TYPE[q.type].a == TY_FIRE || TYPE[q.type].b == TY_FIRE)) gain++;
      }
      p.v[0] = (i16)std::min(20, p.v[0] + gain); TR("    [%d] 战意 %d", me, p.v[0]);
      if (p.v[0] >= 10 && !p.v[1]) {                                                    // 命运庇护：有抗性的类别提到 100，失去全免抗性（无公共操作）
        p.v[1] = 1; if (p.r_ctl > 0) p.r_ctl = 100; if (p.r_weak > 0) p.r_weak = 100; p.r_all = 0;
        for (int i = 0; i < 6; i++) if (p.rs_v[i] > 0) p.rs_v[i] = 100;                  // 单独列出的控制类、弱化类抗性同样提到 100（opus919544075657412611）
      }
    } break;
    case H_PINK_IN: b.pk.amt -= b.pk.amt * std::min(100, 4 * p.v[0]) / 100; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 5 * p.v[0]; break;
  }
}
FX_WHILE(2000, H_PRIO, H_PRE) {
  if (!has_up(b, opp(me))) return;
  if (h == H_PRIO) b.prio[me] += 1; else if (b.cx.atk == me) b.cx.must_hit = 1;
}
FX_USE(1287) { if (steal_up(b, me, opp(me))) count_fx(b, me, X_CUTPCT, a[0], {a[1]}); }
FX_MISS(2126) { if (is_invalid(b)) { dispel(b, me, opp(me)); clear_up(b, me, opp(me)); inflict(b, me, opp(me), S_ASH); } }
FX_USE(1187) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) dispel(b, me, opp(me)); }
FX_USE(1604) { if (chance(b, a[0])) pp_add_all(b, me, a[1]); }
FX_USE(1960) { kill_fx(b, me, 1960, {a[0]}); }
FX_ON(1960, H_KILL) { add_fx(b, me, 1683, t.a[0], -1, TF_ROUND, {}, 1960); }

// ═════════════════ 圣灵守护奥斯卡（1030） ═════════════════
// p.w：0 翻倍回合  1 下一次属性技能必定失效
SOULMARK(1030, hooks({H_VALID, H_UP, H_AFTER}), sm_1030, 0, hooks({H_AFTER})) {
  switch (h) {
    case H_VALID:
      if (!theirs(b, me) || b.cx.cat != ATTR || b.cx.invalid) break;
      if (p.w[1] || chance(b, carries(p, 2125) ? 100 : 50)) { p.w[1] = 0; invalid_skill(b); } else p.w[1] = 1;
      break;
    case H_UP: if (p.w[0] == b.turn && my_atk(b, me)) b.cx.up += 100; break;
    case H_AFTER:
      if (!my_atk(b, me) || !b.cx.hit) break;
      if (heal(b, me, b.cx.dealt * (p.w[0] == b.turn ? 100 : 50) / 100, true) < 300) p.w[0] = (i16)(b.turn + 1);
      break;
  }
}
FX_USE(514) { const Pet& q = P(b, opp(me)); pct_dmg(b, me, opp(me), (q.hpmax - q.hp) * a[0] / 100); }
FX_USE(1226) { add_fx(b, me, 1226, a[0], -1, TF_ROUND, {a[1], a[2]}); }                 // 后出手不延长（、图标 3→2）
FX_ON(1226, H_FLAT, H_NEW_END) {
  if (h == H_FLAT) { if (foe_atk(b, me)) b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]); }
  else if (b.s[me].atk_taken == 0) drain_fix(b, me, t.a[1]);
}
FX_USE(877) { if (acted_first(b, me)) boost_all(b, me, a[0]); }
FX_USE(792) { if (acted_first(b, me)) add_fx(b, me, 792, 1, -1, 0); }
FX_ON(792, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) invalid_skill(b); }

// ═════════════════ 玛洛迪斯（1017） ═════════════════
// p.v[0]=重生机会已用；p.w[0]=死在对手的行动阶段内（cv53878763：不看是不是致死伤害，秒杀、换血也能重生；死在自己行动或回合结束后不重生）；p.w[1]=本次攻击挡伤前的伤害
FX_ON(4529, H_VALID) { if (mine(b, me) && b.cx.cat == ATTR) invalid_skill(b); }
FX_ON(4530, H_POWER) { if (my_atk(b, me)) b.cx.must_crit = 1; }
SOULMARK(1017, hooks({H_APPEAR, H_DEATH, H_CAP, H_AFTER, H_PHASE, H_USE_END, H_ROUND_START, H_NEW_END, H_TURN_END}), sm_1017, hooks({H_USE_END, H_NEW_END, H_TURN_END}), hooks({H_PHASE, H_USE_END, H_TURN_END})) {
  const int o = opp(me);
  if (h == H_APPEAR || h == H_USE_END || h == H_NEW_END || h == H_TURN_END) tree(b, me, p, h);
  if (&p != &P(b, me)) return;
  switch (h) {
    case H_DEATH:
      if (p.v[0] || p.hp > 0 || !p.w[0]) break;
      p.v[0] = 1;
      if (chance(b, 50)) { revive(b, me, p.hpmax, true); clear_up(b, me, o); dispel(b, me, o); }
      else add_fx(b, o, X_SEALATTR_T, 3, -1, 0);
      break;
    case H_ROUND_START: p.w[0] = 0; break;
    case H_PHASE: if (b.acting == o && p.hp <= 0) p.w[0] = 1; break;                       // 对手行动开始时的持续扣血
    case H_USE_END: if (b.cx.atk == o && p.hp <= 0) p.w[0] = 1; break;
    case H_CAP: if (my_atk(b, me)) p.w[1] = (i16)std::clamp<i32>(b.cx.dmg, 0, 30000); break;
    case H_AFTER: {
      if (!mine(b, me)) break;
      const int d = b.cx.cat != ATTR && b.cx.hit ? p.w[1] : 0; p.w[1] = 0;                // 属性技能按 0 伤判定
      if (d > 300) drain_fix(b, me, 300);
      else if (d < 300) add_fx(b, me, X_M_CRIT, 1, -1, TF_DELAY);
    } break;
  }
}
FX_USE(1296) { react_fx(b, me, 1296, a[0], {a[1]}); }
FX_ON(1296, H_AFTER) {   // 进入自然庇佑：50% 回 200、30% 回 300、20% 回 400，死亡时不回（opus501830859405807432 效果 1296）
  if (!(foe_atk(b, me) && b.cx.hit && chance(b, t.a[0]))) return;
  mark_fx(b, me, X_NATURE);
  if (P(b, me).hp > 0) { const int r = rnd(b, 100); heal(b, me, r < 50 ? 200 : r < 80 ? 300 : 400); }
}
FX_ON(4531, H_HIT) { (void)me; (void)t; (void)h; (void)b; }                             // 自然庇佑记号
FX_WHILE(1357, H_UP) { if (fx_ok(b) && b.cx.atk == me && !b.cx.acted_first) b.cx.up += a[0]; }
FX_USE(1401) { if (!acted_first(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) next_fx(b, me, 58, a[2]); }
FX_WHILE(1323, H_AFTER) {
  if (!fx_ok(b) || b.cx.atk != me || b.cx.dealt <= 0) return;
  const int got = heal(b, me, b.cx.dealt * a[0] / 100, true); if (b.cx.crit && got > 0) pct_dmg(b, me, opp(me), got);   // 实际恢复量类月亮（opus936805394643157064）
}

// ═════════════════ 瀚宇星皇（622） ═════════════════
// 帝皇之戎（2149）副位没有空缺时：赐、佑只能给它自己，赐翻倍，佑的回合数不减（魂印原文；cv53160604：始终如此，不看它在不在场）
static bool rong_whole(const Pet& p) { return p.sm == 2149 && alive(p) && !p.v[1]; }
// “战斗中的”连对方的帝皇之戎也算：对面有副位完整的戎时，这边的赐、佑谁也给不了（ 全局不回 1/8：5 次换人、2 次攻击回合；）
static bool rong_only(const B& b, int) { for (const Side& s : b.s) for (int i = 0; i < s.n; i++) if (rong_whole(s.pet[i])) return true; return false; }
FX_ON(4532, H_ACT_END, H_TURN_END) {                                                  // 星皇之赐：薇尔诗在时只有星皇自己能用（cv50104526）
  // a0=1 是额外精灵那只星皇：它和出战背包里的星皇一样每回合末指定一次在场精灵（击败加入后，对面帝皇铠甲给我方挂的水之掩藏此后四十步每回合都刷回 5）
  if (h == H_TURN_END) { if (t.a[0]) bench_point(b, me); return; }
  const Pet& p = P(b, me); if (b.acting != me || p.hp <= 0) return;
  const bool rong = rong_whole(p); if (!rong && rong_only(b, me)) return;
  if (p.sm == 622 || !bench_ally(b, me)) heal_frac(b, me, 1, rong ? 4 : 8);
}
FX_ON(4533, H_ST_TRY, H_DROP_TRY, H_NEW_END) {                                        // 星皇之佑
  if (h == H_ST_TRY) b.st.immune = 1; else if (h == H_DROP_TRY) b.deny = 1; else if (rong_whole(P(b, me)) && t.turns > 0) t.turns++;      // 抵掉接下来的扣减
}
SOULMARK(622, hooks({H_GAME_START, H_PINK_IMM, H_DROP_TRY, H_USE_END, H_ACT_END, H_TURN_END}), sm_622, hooks({H_GAME_START, H_TURN_END})) {
  const bool on = &p == &P(b, me);
  if (h == H_GAME_START) {
    p.r_fix = p.r_pct = 100;                                                            // 抗性视为 100%（无公共操作）
    add_fx(b, me, X_GIFT, -1, -1, TF_SIDE | TF_MARK);
    if (rong_whole(b.s[me].pet[0]) || !rong_only(b, me)) add_fx(b, me, X_BLESS, 3, -1, 0);      // 此时在场下标为 0，即首发
    return;
  }
  if (!on) { if (h == H_TURN_END) bench_point(b, me); return; }
  switch (h) {
    case H_PINK_IMM: b.pk.immune = 1; break;
    case H_DROP_TRY: b.deny = 1; break;
    case H_USE_END: if (mine(b, me) && is_invalid(b) && hero_roll(b, p, 50)) rage_queue(b, me, false); break;
    case H_TURN_END: p.w[0] = p.w[1] = 0; break;                                      // 行动没走完（一方中途倒下）：这次的怒作废，不留到以后
    case H_ACT_END: {
      if (b.acting != me || !p.w[0]) break;
      const bool full = p.w[1], gem = p.w[0] == 1; p.w[0] = p.w[1] = 0;
      const int slot = b.s[me].arg; if (P(b, opp(me)).hp <= 0 || slot < 0 || slot >= 5) break;
      const SkillDef& sk = SK[p.sk[slot]];
      TR("    [%d] 星皇之怒", me);
      b.s[me].pierce = 1;                                                              // 从自身行动结束到回合结束后，无视对手免粉、减粉和护罩（opus1054548263708917763）
      if (sk.cat != ATTR) extra_hit(b, me, full ? sk.power : sk.power / 2, sk.cat, sk.type, false, slot, gem);   // 半威力不受烧伤影响
      if (P(b, opp(me)).hp <= 0) { b.s[opp(me)].mute_def = 1; if (Pet& q = P(b, opp(me)); q.sm == 1809) q.v[1] = 0; else if (q.sm == 1678) q.v[3] = 0; break; }      // 因此归 0 的对手不触发被击败效果；被它打死再复活的萨芙凯特，崩溃的技能解锁，嬴政第五同理（cv31328898）
      for (int i = 0; i < sk.ne; i++) { const int e = EU[sk.e0 + i].eid; if (e >= 1094 && e <= 1098) rage_effect(b, me, e); }
    } break;
  }
}
FX_ON(4534, H_HIT) { (void)me; (void)t; (void)h; (void)b; }                             // 怒概率 +20% 记号
FX_ON(4535, H_HIT) { (void)me; (void)t; (void)h; (void)b; }                             // 怒概率翻倍记号
FX_ON(4536, H_HIT) { (void)me; (void)t; (void)h; (void)b; }                             // 怒威力不减记号
FX_ON(4537, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) { dmg_cut(b, 50); use_cnt(b, me, t); } }
FX_ON(4538, H_PRIO, H_AFTER) {
  if (h == H_PRIO) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.prio[me] += 2; }
  else if (my_atk(b, me)) use_cnt(b, me, t);
}
FX_MISS(1094) { if (!is_invalid(b)) rage_roll(b, me); }                                  // 单纯未命中也照常出二段；无效、被闪避由魂印的 50% 处理
FX_MISS(1095) { if (!is_invalid(b)) rage_roll(b, me); }
FX_MISS(1096) { if (!is_invalid(b)) rage_roll(b, me); }
FX_MISS(1097) { if (!is_invalid(b)) rage_roll(b, me); }
FX_MISS(1098) { if (!is_invalid(b)) rage_roll(b, me); }
FX_USE(1094) {
  if (dispel(b, me, opp(me))) pp_zero_rand(b, me, opp(me), 2);
  const bool up = clear_up(b, me, opp(me)) > 0;
  rage_roll(b, me);
  if (up) next_fx(b, me, X_R20, 2);
}
FX_USE(1095) {
  react_fx(b, me, 1095, 3);
  add_fx(b, me, E_IMM_ST_SIDE, -1, 2, TF_SIDE, {}, 1095);
  rage_roll(b, me);
}
FX_ON(1095, H_PRE, H_AFTER) {
  (void)t;
  if (!theirs(b, me)) return;
  if (h == H_PRE) { if (b.cx.cat == ATTR) for (int i = 0; i < 5; i++) pp_sub(b, opp(me), i, rnd(b, 1, 3)); }
  else if (b.cx.cat != ATTR) pct_max(b, me, opp(me), 1, 3);
}
FX_USE(1096) {
  boost_all(b, me, hp_below(b, me, 1, 2) ? 2 : 1);
  turns_fx(b, me, 971, 4, {3, 2});
  rage_roll(b, me);
  count_fx(b, me, X_RX2, 2);
}
FX_USE(1097) { kill_fx(b, me, 1097); rage_roll(b, me); }
FX_WHILE(1097, H_AFTER) { if (fx_ok(b) && b.cx.atk == me && b.cx.dealt < 280) inflict(b, me, opp(me), S_TIRED); }
FX_ON(1097, H_NOT_KILL) { (void)t; add_fx(b, opp(me), X_SEAL_NEXT, 1, -1, TF_DELAY); }
FX_ON(4539, H_VALID) { (void)t; if (mine(b, me) && b.cx.cat != ATTR) invalid_skill(b); }
FX_WHILE(1098, H_POWER, H_AFTER) {
  if (b.cx.atk != me) return;
  if (h == H_POWER) b.cx.crit_add += used_pct(b, me, 20, 20, 100);
  else if (fx_ok(b) && b.cx.crit) count_fx(b, me, X_RFULL, 2);
}
FX_USE(1098) { rage_roll(b, me); }
}  // namespace seer
