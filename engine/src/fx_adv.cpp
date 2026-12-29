
#include "seer.h"
namespace seer {
namespace {
enum : int { X_HALF_NEXT = 4300, X_GU = 4301, X_MOON = 4302, X_BEST_TYPE = 4303, X_QIONGHUA = 4304, X_NO_PRIO = 4305 };
i32 round_pct(i32 v, i32 hp) { return hp > 0 ? std::min<i32>(50, (i32)((long long)v * 100 / hp)) : 50; }   // “每有自身体力值的 1%…，最高 50%”
int popcnt(u64 m) { return __builtin_popcountll(m); }
}  // namespace

// ───── 柯尔霍德·觉醒 2150。p.v[0] 弥沦之镜面数，v[1] 累计点数；p.w[0] 1=低血强化 2=高血反馈 ─────
static void mirror_add(B& b, int me, Pet& p, i32 n) {
  i32 t = p.v[1] + n; while (t >= 500) { t -= 500; if (p.v[0] < 4) p.v[0]++; } p.v[1] = (i16)t; b.s[me].mirror = (u8)p.v[0]; TR("    [%d] 弥沦之镜 %d 面，累计 %d", me, p.v[0], p.v[1]);
}
SOULMARK(2150, hooks({H_ENTER, H_ROUND_START, H_PRIO, H_UP, H_DOWN, H_AFTER, H_BATTLE_END, H_NEW_END}), sm_2150, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_ENTER: b.s[me].mirror = (u8)p.v[0]; break;
    case H_ROUND_START: p.w[0] = hp_below(b, me, 1, 2) ? 1 : hp_above(b, me, 1, 2) ? 2 : 0; break;
    case H_PRIO: if (p.w[0] == 1) b.prio[me] += 1; break;
    case H_UP: if (p.w[0] == 1 && my_atk(b, me)) b.cx.up += 100; break;
    case H_DOWN: if (foe_atk(b, me) && b.cx.dmg > 0 && !b.cx.ign_down) {   // “无视伤害减少类效果”对它有效（官方修复记录 opus1277912831159697447，2026-12-04）
      const i32 x = b.cx.dmg; dmg_cut(b, round_pct(x, p.hp)); p.w[1] = (i16)std::min<i32>(30000, x - b.cx.dmg); p.w[2] = (i16)std::min<i32>(30000, b.cx.dmg); } break;
    case H_AFTER:

      if (foe_atk(b, me) && p.w[1] > 0 && b.cx.dmg > 0) mirror_add(b, me, p, (i32)((long long)p.w[1] * b.cx.dmg / std::max<int>(1, p.w[2])));
      p.w[1] = p.w[2] = 0;
      if (my_atk(b, me) && b.cx.dealt > 0) { const i32 g = hp_add(b, me, b.cx.dealt * round_pct(b.cx.dealt, std::max<int>(1, p.hp)) / 100, true);  if (g > 0) mirror_add(b, me, p, g); } break;
    case H_BATTLE_END: {                                     // 附属类异常：有镜时逐种转移到自身，否则直接解除
      Pet& q = P(b, o); u64 m = q.stmask & ST_ATTACH; if (!m || q.hp <= 0) break;
      if (!p.v[0]) { cure(b, o, m); break; }
      for (int k = 0; k < p.v[0] && m; k++) {
        int n = rnd(b, popcnt(m)); u64 t = m; while (n-- > 0) t &= t - 1; const int st = __builtin_ctzll(t); m &= ~bit(st);
        const int tr = q.status[st]; cure(b, o, bit(st)); put_st(b, me, st, tr); heal_frac(b, me, 3, 10); pp_add_all(b, me, 1);
      }
    } break;
    case H_NEW_END: {
      if (p.w[0] != 2) break;
      const u64 t = b.s[o].st_try; if (!t) break;
      for (u64 m = t; m; m &= m - 1) inflict(b, me, o, __builtin_ctzll(m));
      if (popcnt(p.stmask) == popcnt(P(b, o).stmask) || !p.stmask) break;
      const int k = cure(b, me); if (!k) break;
      Timed* c = find_fx(b, o, X_MOON);
      add_fx(b, o, X_MOON, std::min(5, 2 * k + (c ? c->turns : 0)), -1, TF_MARK);
    } break;
  }
}
FX_ON(4302, H_ROUND_START, H_ST_TRY, H_ST_OUT, H_EXPIRE) {                                                 // 没夜之月：持有者为对手一方
  if (h == H_ROUND_START) mark_st(b, me, S_YANMEI, std::min<int>(5, t.turns));                             // 每有 1 回合附加 1 回合，最多 5；会被异常免疫挡下，遇到反弹则弹回
  else if (h == H_EXPIRE) cure(b, me, bit(S_YANMEI));
  else if (h == H_ST_OUT && b.st.src == me && b.st.tgt != me && P(b, opp(me)).sm == 2150 && !(ST_LIMIT >> b.st.id & 1)) b.st.pct = -1;
}

// ───── 混沌地王莱茵哈特·觉醒 1985。p.v[0] 封邪之嶂层数；p.w[0] 本回合战斗阶段结束时吸取 ─────
// 护盾分来源：1 吸取来的（最高 400）、2 回合开始给的（补到 400）、3 其余（技能、被消强、别的精灵给的），不同来源可以叠加（cv42367142）；

SOULMARK(1985, hooks({H_ROUND_START, H_BATTLE_END, H_SHIELD_LOST, H_UP_LOST, H_HURT, H_AFTER, H_USE_END}), sm_1985) {
  Side& s = b.s[me]; const int o = opp(me);
  auto fresh = [&](int k) { int r = k, m = 4; for (int x = p.w[3]; x; x /= 4) if (x % 4 != k) { r += x % 4 * m; m *= 4; } p.w[3] = (i16)r; };
  auto sync = [&] {
    const int d = s.shield - p.w[4]; if (d > 0) fresh(3);
    int left = -d, other = p.w[4] - p.w[1] - p.w[2];
    for (int x = p.w[3]; x && left > 0; x /= 4) {
      const int c = x % 4, k = std::min<int>(left, c == 3 ? other : p.w[c]); left -= k;
      if (c == 3) other -= k; else p.w[c] = (i16)(p.w[c] - k);
    }
    p.w[4] = s.shield;
  };
  auto gain = [&](int k, int amt) {                                                    // 加到第 k 个来源，最高 400；已满也算刷新
    const int old = s.shield; add_shield(b, me, std::min(amt, 400 - p.w[k])); p.w[k] = (i16)(p.w[k] + s.shield - old); p.w[4] = s.shield; fresh(k);
  };
  sync();
  switch (h) {
    case H_SHIELD_LOST: if (!b.sh_broken) break; /* 被消除不算击破 */ count_fx(b, me, X_HALF_NEXT, 1); if (b.sh_merge >= 0) b.sh_merge += frac(b, o, 1, 3); else pct_max(b, me, o, 1, 3); break;
    case H_UP_LOST: if (b.ev2 == 2) break; /* 反转不算 */ if (p.v[0] < 4) p.v[0]++; add_shield(b, me, 400); sync(); break;
    case H_HURT:
      if (P(b, o).sm == 2162 && P(b, o).hp > 0 && b.hu.src == o) break;                 // 灵神SP 的伤害视为致死：结算时按 0 血看，这类实时续航不触发（opus1267679594811490309，2026-11-06，点名“混地”）
      if ((b.hu.kind == K_FIX || b.hu.kind == K_PCT) && b.hu.amt * 3 > p.hpmax) heal(b, me, s.shield);
      break;
    case H_AFTER: if (foe_atk(b, me) && b.cx.hit && p.v[0] > 0 && b.s[o].shield > s.shield) clear_shield(b, o); break;
    case H_ROUND_START: p.w[0] = 0; if (has_up(b, me)) gain(2, 400); else p.w[0] = 1; break;
    case H_BATTLE_END:
      if (p.w[0] && P(b, o).hp > 0) { const i32 raw = frac(b, o, 1, 3); drain_pct(b, me, 1, 3); gain(1, raw); }
      if (s.shield > 0 && s.shield % 400 == 0 && P(b, o).hp > 0) { Timed* t = find_fx(b, o, X_GU); if (t) t->a[0] = (i16)std::min(4, t->a[0] + 1); else mark_fx(b, o, X_GU, TF_KEEP, {1, 0}); TR("    [%d] 种下留魂之蛊", o); }
      break;
  }
}
FX_ON(4300, H_DOWN, H_AFTER) { if (foe_atk(b, me) && b.cx.hit) { if (h == H_DOWN) { if (b.cx.dmg > 0) { dmg_cut(b, 50); t.a[0] = 1; } } else if (t.a[0]) use_cnt(b, me, t); } }
FX_ON(4301, H_NEW_END, H_HEALED) {                                                                     // 留魂之蛊：a0 只数，a1 本回合已触发次数
  if (h == H_NEW_END) { t.a[1] = 0; return; }                                                              // 回合结束后的恢复计入下回合的次数
  if (t.a[1] >= t.a[0]) return;
  t.a[1]++; true_dmg(b, opp(me), me, 40); if (P(b, opp(me)).sm == 1985) heal(b, opp(me), 40);
  const Side& q = b.s[opp(me)]; bool gone = false; for (int i = 0; i < q.n; i++) gone |= q.pet[i].sm == 1985 && q.pet[i].hp <= 0;
  if (gone && --t.a[0] <= 0) del_fx(b, me, t);
}

static float best_eff(int atk, int def, float e, bool hi) {                       // 整体系别和各子系别中克制最高／最低的
  auto f = [&](int ty) { const float m = type_mul(atk, ty); e = hi ? std::max(e, m) : std::min(e, m); };
  f(def); for (int i = 1; i < N_TYPE; i++) if (!TYPE[i].b && (TYPE[i].a == TYPE[def].a || TYPE[i].a == TYPE[def].b)) f(i);
  return e;
}
// ───── 圣光莫妮卡·觉醒 2072。p.w[0] 宁界之律道数；p.v[0] 1=曾满 5 道，下场保留 ─────
SOULMARK(2072, hooks({H_ENTER, H_LEAVE, H_MASK, H_PRIO, H_ST_TRY, H_VALID, H_POWER, H_DOWN, H_NEW_END}), sm_2072) {
  Side& s = b.s[me]; const int n = p.w[0], o = opp(me);
  switch (h) {
    case H_ENTER: {
      p.w[0] = p.v[0] ? 5 : 4;
      const int q = s.prev; if (q < 0 || q == s.act || !alive(s.pet[q])) break;
      Pet& x = s.pet[q]; bool ok = false;
      for (int k = 0; k < 5; k++) if (x.sk[k] && x.pp[k] == 0) { x.pp[k] = x.ppmax[k]; p.pp[k] = 0; ok = true; }   // 只消耗上只精灵 PP 为 0 的技能对应位置（cv46976002）；消耗不算“清除”
      if (!ok) break;
      for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == X_QIONGHUA && s.fx[i].who == q) { s.fx[i].a[0] = (i16)std::min(4, s.fx[i].a[0] + 1); return; }
      mark_at(b, me, q, X_QIONGHUA, TF_KEEP, {1});
    } break;
    case H_LEAVE: p.v[0] = n >= 5; break;
    case H_POWER:                                                               // 满 5 道：受攻击时按整体/子系别中克制最低的算；对手同时取最高则两边都不生效（cv46976002）
      if (n >= 5 && foe_atk(b, me) && !find_fx(b, o, X_BEST_TYPE)) b.cx.eff = best_eff(b.cx.type, p.type, b.cx.eff, false);
      break;
    case H_MASK: if (b.ev == me && n > 0) b.mk_free[me] = 1; break;
    case H_PRIO: { const SkillDef* c = chosen(b, me); if (c && c->cat != ATTR) b.prio[me] += n; } break;
    case H_ST_TRY: if (chance(b, 25 * n)) b.st.immune = 1; break;
    case H_VALID: if (foe_atk(b, me) && !b.cx.invalid && b.cx.sk->cat != ATTR && b.cx.sk->type != P(b, o).type && chance(b, 25 * n)) imm_attack(b); break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 8 * n; break;
    // 同系：技能系别与精灵系别完全相同才算；属性技能转化成的攻击算同系，薇尔诗的神灵结算不算（cv46976002、cv50104526）
    case H_NEW_END:
      if (n <= 0) break;
      if (!b.s[o].chose) { if (n < 5) p.w[0]--; if (inflict(b, me, o, S_SILENCE, 100, n == 5 ? 3 : 2) == INF_OK) break; }
      add_fx(b, me, X_BEST_TYPE, n == 5 ? 3 : 2, -1, 0);                        // 从当回合算起：实际管下回合（5 道时下 2 回合）（cv46976002）
      break;
  }
}
float best_type_eff(B& b, int me, int ty, float e) {                                                      // me 带着“最优系别”时，ty 系技能打对手的系数；没带就原样返回
  const Side& q = b.s[opp(me)]; if (!find_fx(b, me, 4303) || (q.P().sm == 2072 && q.P().w[0] >= 5)) return e;
  e = best_eff(ty, q.P().type, e, true); return q.prev >= 0 && alive(q.pet[q.prev]) ? best_eff(ty, q.pet[q.prev].type, e, true) : e;
}
FX_ON(4303, H_POWER) {
  if (!my_atk(b, me)) return;
  const Side& q = b.s[opp(me)]; if (q.P().sm == 2072 && q.P().w[0] >= 5) return;
  b.cx.eff = best_type_eff(b, me, b.cx.type, b.cx.eff);
}
FX_ON(4304, H_PP_ZERO, H_UP, H_DOWN) {                                                                     // 琼华之庇：a0 道数，a1 已触发次数
  Pet& p = P(b, me); int z = 0; for (int k = 0; k < 5; k++) z += p.sk[k] && p.pp[k] == 0;
  if (h == H_PP_ZERO) { if (b.ev2 == me) { p.pp[b.ev] = 1; add_fx(b, opp(me), X_NO_PRIO, 2, -1, 0); } }
  else if (h == H_UP) { if (my_atk(b, me)) dmg_up(b, 8 * z); }
  else if (foe_atk(b, me)) dmg_cut(b, 4 * z);
}
FX_ON(4305, H_SPEED) { prio_off(b, me); }                                                                 // 先制效果失效（持有者自身）

// ───── 镇世·乔特鲁德·觉醒 2028。p.v[0] 1=已初始化 v[1] 金祖已死 v[2] 玄源已死；p.w[0] 本次登场可得护盾 ─────
static bool dragon(const Pet& p) { const TypeDef& d = TYPE[p.type]; return d.a == 15 || d.b == 15; }
// 免控对己方所有精灵生效，只看金祖、玄源存活，与本体是否存活无关（cv43726667）
SOULMARK(2028, hooks({H_APPEAR, H_UP, H_DMG_PRE, H_DEALT, H_TURN_END, H_LETHAL, H_DOWN, H_PINK_IN, H_XDMG, H_ST_TRY}), sm_2028, hooks({H_ST_TRY}), hooks({H_ST_TRY})) {
  Side& s = b.s[me]; const int o = opp(me);
  auto drain = [&] {                                                            // 吸取对手所有技能 1 点 PP；有技能因此归 0 则对手 1 回合内攻击技能无效
    Pet& q = P(b, o); bool z = false; for (int k = 0; k < 5; k++) { const int d = pp_sub(b, o, k, 1); if (d) pp_add(b, me, k, d); z |= d && q.pp[k] == 0; }
    if (z) add_fx(b, me, 4306, 1 + (b.stepno >= 1), -1, TF_FOE);
  };
  switch (h) {
    case H_APPEAR: { int k = 2; for (int i = 0; i < s.n; i++) k += !s.pet[i].gone && (alive(s.pet[i]) || dragon(s.pet[i])); p.w[0] = (i16)(100 * k); add_shield(b, me, 100 * k); } break;
    case H_UP: if (my_atk(b, me)) { int k = 2; for (int i = 0; i < s.n; i++) k += !s.pet[i].gone && (!alive(s.pet[i]) || dragon(s.pet[i])); b.cx.up += 10 * k; } break;
    case H_DMG_PRE: {                                                           // “被攻击时”：早于本次伤害；对手正在用的技能 PP 只剩 1 时被吸到 0，本次攻击就无效
      if (!foe_atk(b, me) || !b.cx.hit || s.st_in) break;
      const int k = b.cx.slot; const bool one = k >= 0 && P(b, o).pp[k] == 1;
      pct_max(b, me, o, 1, 5); drain(); if (one && P(b, o).pp[k] == 0) b.cx.no_atk = 1;
    } break;
    case H_DEALT:                                                               // 每造成一段非致死伤害都检测；是“消耗体力”，免秒杀、免死都挡不住
      if (b.hu.kind == K_COST || b.hu.kind == K_KILL || p.v[2] || p.hp <= 0 || P(b, o).hp <= 0 || P(b, o).hp * 5 >= p.hpmax) break;
      p.v[2] = 1; TR("    [%d] 玄源之㡣阵亡，消耗对手全部体力", me); hp_zero(b, me, o); add_hpmax(b, me, p.hpmax0 / 5);
      break;
    case H_TURN_END: if (s.st_in) { heal_frac(b, me, 1, 5); drain(); } break;
    case H_LETHAL: if (!p.v[1] && b.le.kind != K_KILL && b.le.amt > p.w[0]) { p.v[1] = 1; b.le.keep = (i16)(p.hpmax / 5); TR("    [%d] 金祖之龍阵亡，保留体力", me); } break;
    case H_DOWN: if (p.v[1] && foe_atk(b, me)) b.cx.down += 20; break;
    case H_PINK_IN: if (p.v[1]) b.pk.amt -= b.pk.amt / 5; break;
    case H_XDMG: if (p.v[1] && b.xd.tgt == me) b.xd.amt -= b.xd.amt / 5; break;  // 非真实伤害
    case H_ST_TRY: { const u64 m = b.s[o].st_try | b.s[o].st_carry; if ((!p.v[1] && (m >> S_SUBMIT & 1)) || (!p.v[2] && (m >> S_TIRED & 1))) b.st.immune = 1; } break;   // 回合结束时及之后受到的延续到下回合
  }
}
FX_ON(4306, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) invalid_skill(b); }
}  // namespace seer
