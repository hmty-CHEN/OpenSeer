// 第1批 B：灭战神决·盖亚、柯尔霍德、镇世·乔特鲁德、混元天尊、光之惩戒·英卡洛斯、圣甲·盖亚、混沌地王莱茵哈特、
// 圣光莫妮卡、薇尔诗、极渊DS-001、武心婵、帝录天锋、狂沙之主·萨特。近似和未做到的内容见 docs/近似/b1.md。
#include "seer.h"
#include "hero_vow.h"
namespace seer {
namespace {
// ───── 自定义编号 4200～4299 ─────
enum : int {
  X_GRACE_748 = 4210,   // 柯尔霍德：2 回合免异常并反弹
  X_XIN_SEAL = 4211,    // 辛之印记
  X_DMG2 = 4212,        // 789：下 2 回合攻击伤害翻倍
  X_HALF_ONCE = 4213,   // 1434：下 1 次受到的攻击伤害减半
  X_NEXT_UP = 4214,     // 1256：下 1 次攻击伤害额外 +100%
  X_SEAL_ATTR_NEXT = 4215, X_CRIT_NEXT = 4216,   // 英卡洛斯魂印：下回合
  X_BLESS_UP = 4217,    // 圣光祝福：下 3 次攻击 +150%
  X_RAND_ST = 4218,     // 826：下回合开始后附加异常
  X_SHIELD_BROKEN = 4219,   // 莱茵哈特：护盾被击破后减伤 1 次
  X_SHIELD_1752 = 4220,
  X_SEAL_ALL_T = 4221,  // 1087：对手下 1 回合技能无效
  X_GOLDEN = 4222,      // 黄金万象（a0=持有者位掩码）
  X_PINK_DOWN = 4223,   // 2228
  X_IMM_NEXT_V = 4224,  // 薇尔诗登场：免疫下 1 次异常
  X_IMM_KIND_V = 4225,  // 2497：己方本场免疫某异常
  X_UP_NEXT = 4226,     // 1880
  X_NO_DOWNFIX = 4227,  // 2075
  X_SEAL_ATK_T = 4228,  // 2320 补偿
  X_GUARD100 = 4229,    // 1984
  X_STREAK = 4230,      // “连续使用”计数
  X_NO_PRIO = 4231,     // 1994：对手先制效果失效
  X_NEXT_DRAGON = 4232, // 1995 白龙鳞：下 1 次攻击 +100%
  X_TIANFENG = 4233,    // 天锋登场效果
  X_COST_HIT = 4234,    // 2231
  X_SAND = 4235,        // 黯天之尘
  X_WATCH_DISPEL = 4236, X_FX_OFF_ATK = 4237,   // 1786
  X_FIRST694 = 4239,
};

// ───── 小工具 ─────
int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
constexpr int TY_ICE = 9, TY_PSY = 10, TY_LIGHT = 12, TY_DRAGON = 15, TY_NATURE = 20, TY_CHAOS = 222, TY_GOD = 223;
inline bool sm_is(B& b, int me, int sm) { return P(b, me).sm == sm; }
inline bool nemesis(B& b, int me) { return type_mul(P(b, opp(me)).type, P(b, me).type) > 1.f; }   // 对手为自身天敌：对手属性克制自身
inline int sat_shift(int base, int k) { return (int)std::min<long long>(30000, (long long)base << std::clamp(k, 0, 8)); }
inline void hurt_up(B& b, int pct) { b.cx.up += pct; }                                            // 通用增伤
inline void drink(B& b, int me, i32 amt) { true_dmg(b, me, opp(me), amt); heal(b, me, amt); }      // 汲取：真实伤害 + 恢复

// ───── 武道（盖亚，魂印 1967） p.v: 0 当前道(0血 1邪 2天) 1 逆转 2 正转期间抵挡量 3 衍化次数在周期中 4 下次衍化强化次数 6 在场回合数 7 对手标识 8 对手在场回合数
void evolve(B& b, int me) {
  if (!sm_is(b, me, 1967)) return;
  Pet& p = P(b, me); if (p.v[0] == 3) return;                                                     // 3=武道已被消除（2575），下次登场才重开
  p.v[0] = (i16)((p.v[0] + (p.v[1] ? 2 : 1)) % 3);                      // 轨迹逆转时倒序 血→天→邪（术语表“轨迹”默认正序；opus1070172637509976069“逆向循环”）
  TR("    [%d] 武道衍化 → %d", me, p.v[0]);
  if (p.v[4] > 0) { p.v[4]--; boost_all(b, me, 1); }
  if (++p.v[3] >= 3) { p.v[3] = 0; pp_add_all(b, me, 99); }
}

void evolve_leave(Pet& p) { for (int i = 0; i < 5; i++) p.v[i] = 0; }                             // 武道下场不保留，重新登场从血之道正向开始（opus1070172637509976069）；在场回合数 v[6] 保留

// ───── 辛（混元天尊，魂印 1061） p.v: 0 辛体力 1 死亡回合 2 已召唤 3 死亡标记 5 印记已用
inline bool xin_alive(const Pet& p) { return p.sm == 1061 && p.v[2] && p.v[0] > 0; }
inline bool xin_dead(const Pet& p) { return p.sm == 1061 && p.v[2] && p.v[0] <= 0; }
i32 xin_absorb(B& b, int me, Pet& p, i32 amt) {
  i32 x = (i32)((long long)amt * 60 / 100); if (x <= 0) return amt;
  p.v[0] = (i16)std::max<i32>(0, p.v[0] - x); TR("    [%d] 辛承受 %d，辛剩 %d", me, x, p.v[0]);
  if (p.v[0] == 0) { p.v[1] = b.turn; p.v[3] = 1; TR("    [%d] 辛死亡", me); expel(b, opp(me)); }
  return amt - x;
}
inline bool xin_immune(B& b, const Pet& p) { return p.v[3] && (b.turn > p.v[1] || b.ticked); }     // 荒神融合：当回合结束后起

// ───── 自然祝福（莫妮卡 987） p.v[0] 层数
void blessing(B& b, int me, int n) { if (sm_is(b, me, 987)) { Pet& p = P(b, me); p.v[0] = (i16)std::clamp(p.v[0] + n, 0, 4); TR("    [%d] 自然祝福 %d 层", me, p.v[0]); } }

// ───── 龙鳞（武心婵 1724） p.v: 0 持有(1红 2黄 4蓝) 1 本回合已触发 2 白鳞已用(第五解封) 3 已获得过；w: 0 白鳞剩余回合 1 本回合免疫项目
enum { SC_RED = 1, SC_YEL = 2, SC_BLUE = 4 };
enum { IM_ATK = 1, IM_FIX = 2, IM_PCT = 4, IM_ST = 8, IM_DROP = 16 };
inline int scales(B& b, int me) { return sm_is(b, me, 1724) ? P(b, me).v[0] : 0; }
inline bool white(B& b, int me) { return sm_is(b, me, 1724) && P(b, me).w[0] > 0; }

// ───── 天锋登场效果 ─────
void tianfeng_buff(B& b, int me) {
  Pet& p = P(b, me); p.v[0]++;
  add_fx(b, me, X_TIANFENG, 2, -1, 0, {std::min<int>(p.enters, 6)});
}

// ───── 黯穹之尘（萨特 2079） p.v[0] 持有
void dust_gain(B& b, int me) { Pet& p = P(b, me); p.v[0] = 1; TR("    [%d] 获得黯穹之尘", me); if (hp_below(b, me, 1, 2)) dispel(b, me, opp(me)); }

// ───── “连续使用”计数：返回此前连续使用本技能的次数 ─────
int streak(B& b, int me) {
  if (b.cx.slot < 0) return 0;
  Side& s = b.s[me]; const int key = b.cx.slot + 1;
  for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == X_STREAK && s.fx[i].key == key && s.fx[i].who == s.act) return s.fx[i].a[0];
  add_fx(b, me, X_STREAK, -1, -1, 0, {0}, key); return 0;
}

// ───── 薇尔诗队列位置 ─────
struct Around { bool live, dead; };
Around around(B& b, int me, int d, int at = -1) {                       // 与当前精灵相距 d 位的队友；消逝的精灵不占位置，顺延到下一个（cv50104526）
  Side& s = b.s[me]; Around r{false, false};
  for (int step : {-1, 1}) {
    int k = at < 0 ? s.act : at, left = d; while (left > 0) { k += step; if (k < 0 || k >= s.n) break; if (!s.pet[k].gone) left--; }
    if (left == 0) { if (alive(s.pet[k])) r.live = true; else r.dead = true; }
  }
  return r;
}
int end_slot(B& b, int me, bool last) {                    // 首位／末位（跳过消逝的）
  const Side& s = b.s[me]; for (int i = 0; i < s.n; i++) { const int k = last ? s.n - 1 - i : i; if (!s.pet[k].gone) return k; }
  return s.act;
}
int team_lost(B& b, int me) {                              // 己方已损失体力百分比：全队剩余体力 / 全队最大体力（cv50104526），消逝的不算
  i32 hp = 0, mx = 0; const Side& s = b.s[me]; for (int i = 0; i < s.n; i++) if (!s.pet[i].gone) { hp += std::max<i32>(0, s.pet[i].hp); mx += s.pet[i].hpmax; }
  return mx ? (int)((mx - hp) * 100 / mx) : 0;
}
inline bool slot_dead(B& b, int me, int k) { return !alive(b.s[me].pet[k]); }
enum { VERA_ADJ = 1, VERA_GAP = 2, VERA_FIRST = 4, VERA_LAST = 8 };      // 薇尔诗 p.v[6]：因队友阵亡已拿到的本场战斗效果，队友之后消逝或复活都不收回（cv50104526）
int vera_got(B& b, int side, int i) {
  return b.s[side].pet[i].v[6] | around(b, side, 1, i).dead * VERA_ADJ | around(b, side, 2, i).dead * VERA_GAP | slot_dead(b, side, end_slot(b, side, false)) * VERA_FIRST | slot_dead(b, side, end_slot(b, side, true)) * VERA_LAST;
}

// 2488～2491：满足条件时先制 +3、本系加成、神灵系结算
bool god_cond(B& b, int me, int eid, const SkillDef* sk) {
  const Pet& p = P(b, me); const bool v = p.sm == 2098;
  switch (eid) {
    case 2488: return v && p.v[0];
    case 2489: return any_st(b, me) || any_st(b, opp(me));
    case 2490: return sk && type_mul(sk->type, P(b, opp(me)).type) < 1.f;
    default: return v && p.v[2];
  }
}
void god_hook(B& b, int me, int eid, int h) {
  if (h == H_PRIO) { if (god_cond(b, me, eid, chosen(b, me))) b.prio[me] += 3; return; }
  if (b.cx.atk != me) return;
  if (h == H_PRE) { if (god_cond(b, me, eid, b.cx.sk)) b.cx.type = (u8)tix(TY_GOD); }
  else if (h == H_POWER && b.cx.type == tix(TY_GOD)) { b.cx.stab = 1.5f; b.cx.eff = type_mul(b.cx.type, P(b, b.cx.def).type); }
}
}  // namespace

// ═════════════════ 盖亚 ═════════════════
FX_USE(2299) { if (dispel(b, me, opp(me))) { const Pet& o = P(b, opp(me)); for (int i = 0; i < 5; i++) if (o.sk[i] && SK[o.sk[i]].cat != ATTR) pp_zero(b, me, opp(me), i); } }
FX_WHILE(2294, H_AFTER) { if (fx_ok(b) && b.cx.atk == me) evolve(b, me); }      // 伤害按衍化前的武道算，打完才衍化（、的图标和伤害）
FX_USE(2301) { react_fx(b, me, 2301, a[0]); }
FX_ON(2301, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) imm_attack(b); }
FX_USE(1693) { turns_fx(b, me, 1693, a[0], {a[1], a[2]}); }
FX_ON(1693, H_DMG_PRE) { if (b.cx.atk != me) return; pct_max(b, me, opp(me), 1, t.a[0]); if (b.pk.immune) true_dmg(b, me, opp(me), t.a[1]); }
FX_USE(2293) { if (sm_is(b, me, 1967)) { P(b, me).v[1] = 0; P(b, me).v[4] = a[0]; } }
FX_USE(2292) {
  if (!sm_is(b, me, 1967)) return;
  Pet& p = P(b, me); p.v[1] = 1; const i32 v = std::min<i32>(p.v[2], (i32)p.hpmax * a[0] / 100); p.v[2] = 0; if (v > 0) fix_dmg(b, me, opp(me), v);
}
FX_WHILE(567, H_UP) { if (fx_ok(b) && nemesis(b, me)) dmg_up(b, 100); }
FX_WHILE(779, H_PRIO) { if (has_up(b, opp(me))) b.prio[me] += 2; }
FX_WHILE(2298, H_PRIO) { if (!has_up(b, me)) b.prio[me] += 2; }
FX_WHILE(2300, H_FLAT, H_CAP, H_AFTER) {
  if (b.cx.atk != me) return;
  if (h == H_FLAT) { b.cx.v[0] = (i16)std::min<i32>(b.cx.dmg, 30000); b.cx.v[1] = 0; }
  else if (h == H_CAP) b.cx.v[1] = std::min<i32>(b.cx.dmg, 30000) < b.cx.v[0];
  else if (fx_ok(b) && b.cx.v[1]) inflict(b, me, opp(me), a[1], a[0]);
}
FX_USE(2291) { if (sm_is(b, me, 1967) && P(b, me).v[1]) bind_fx(b, me, 2291, a[1], {a[2]}); else bind_fx(b, me, 679, a[0]); }
FX_ON(2291, H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }

SOULMARK(1967, hooks({H_ROUND_START, H_BATTLE_END, H_POWER, H_ONHIT, H_DMG_PRE, H_UP, H_BLOCK, H_AFTER, H_LEAVE}), sm_1967, hooks({H_ROUND_START})) {
  const bool on = &p == &P(b, me);
  if (h == H_ROUND_START) {                                                 // 记录对手当前精灵连续在场回合数
    const Pet& o = P(b, opp(me)); const i16 id = (i16)(b.s[opp(me)].act * 16 + o.enters + 1);
    if (p.v[7] != id) { p.v[7] = id; p.v[8] = 0; }
    p.v[8]++;
    if (on) p.v[6]++;
    return;
  }
  if (!on) return;
  auto guard = [&] { return p.v[0] == 0 ? p.v[6] <= 10 : p.v[0] == 1 ? p.v[8] > 2 : p.v[0] == 2 && !b.cx.crit; };
  switch (h) {
    case H_LEAVE: evolve_leave(p); break;
    case H_AFTER: if (foe_atk(b, me) && b.cx.helm && guard()) evolve(b, me); break;        // 对手攻击打在盔上不影响衍化
    case H_BATTLE_END: heal_frac(b, me, p.v[0] == 0 ? 2 : 1, 6); break;
    case H_POWER: case H_ONHIT: case H_DMG_PRE:                                                       // “使用技能时附加”早于技能效果：先被对手的弹粉弹回来，自己的消回合才把它消掉；也早于对手“命中时令其臣服”（ 第 1 局第 25 步）；没命中的在后一个点补
      if (b.cx.atk == me && h == (!b.cx.hit ? H_DMG_PRE : b.cx.cat == ATTR ? H_ONHIT : H_POWER)) pct_max(b, me, opp(me), p.v[0] == 1 ? 2 : 1, 6);
      break;
    case H_UP: if (my_atk(b, me)) hurt_up(b, p.v[0] == 2 ? 100 : 50); break;
    case H_BLOCK: {
      if (!foe_atk(b, me) || b.cx.dmg <= 0 || !guard()) break;
      const i32 v = b.cx.dmg; if (!p.v[1]) block_dmg(b);   // 逆转轨迹下抵挡“改为”反弹：伤害照常受到（实战 体力 416，对上）
      if (p.v[1]) pct_dmg(b, me, opp(me), v); else p.v[2] = (i16)std::min<i32>(30000, p.v[2] + v);
      evolve(b, me);
    } break;
  }
}

// ═════════════════ 柯尔霍德 ═════════════════
FX_USE(1231) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pct_max(b, me, opp(me), 1, a[2]); }
FX_USE(1233) { drain_pct(b, me, used_pct(b, me, a[0], a[1], a[2]), 100); }
FX_ON(4210, H_ST_TRY) { b.st.reflect = 1; }
SOULMARK(748, hooks({H_ROUND_START, H_PRIO, H_UP, H_AFTER, H_DOWN, H_NEW_END}), sm_748, 0, hooks({H_AFTER})) {
  switch (h) {
    case H_ROUND_START: p.w[0] = hp_below(b, me, 1, 2); break;
    case H_PRIO: if (p.w[0]) b.prio[me] += 1; break;
    case H_UP: if (p.w[0] && my_atk(b, me)) hurt_up(b, 100); break;
    case H_AFTER: if (p.w[0] && my_atk(b, me) && b.cx.hit) heal(b, me, b.cx.dealt / 2, true); break;   // 主动的伤害后续航 0 血也触发（opus1253455135549423620）
    case H_DOWN: if (foe_atk(b, me) && !b.cx.ign_down && b.cx.dmg * 2 > p.hp) dmg_cut(b, 50); break;   // 可被“无视伤害减少”无视（opus1277912831159697447，2026-12-04）  // “自身体力”取受击时当前值，同觉醒 2150
    case H_NEW_END: if (hp_above(b, me, 1, 2)) add_fx(b, me, X_GRACE_748, 2, -1, TF_ROUND); break;
  }
}

// ═════════════════ 镇世·乔特鲁德 ═════════════════
FX_USE(1672) { if (!full_hp(b, me)) drain_fix(b, me, a[0]); }
FX_WHILE(1155, H_PRE) { if (b.cx.atk == me) streak(b, me); }
FX_USE(1155) { const int k = streak(b, me); pct_dmg(b, me, opp(me), frac(b, me, std::min<int>(a[2], a[0] + a[1] * k), 100)); }
FX_ON(4230, H_USE_END) { if (b.cx.atk == me) t.a[0] = (i16)(b.cx.slot + 1 == t.key ? std::min(t.a[0] + 1, 100) : 0); }
FX_USE(813) { for (int i = 0; i < 6; i++) { const int v = P(b, me).stage[i]; if (v < 0) drop(b, me, opp(me), i, -v * 2); } clear_down(b, me); }
FX_WHILE(1640, H_POWER) { if (b.cx.atk == me && full_hp(b, me)) b.cx.must_crit = 1; }
FX_WHILE(1443, H_PRE, H_POWER) {
  if (b.cx.atk != me) return;
  const int k = streak(b, me); if (h == H_POWER) b.cx.power = (i16)(b.cx.power * (100 + std::min<int>(a[1], a[0] * k)) / 100);
}
FX_USE(1670) { if (inflict(b, me, opp(me), a[1], a[0] + (nemesis(b, me) ? a[2] : 0)) != INF_OK) dispel(b, me, opp(me)); }

SOULMARK(1409, hooks({H_APPEAR, H_ROUND_START, H_POWER, H_BATTLE_END, H_AFTER, H_PINK_IN}), sm_1409) {
  switch (h) {
    case H_APPEAR: {
      const int others = n_alive(b, me) - 1; add_shield(b, me, 250 + 100 * others);
      if (others == 0 && n_dead(b, me, true) > 0) p.v[0] = 1;
    } break;
    case H_ROUND_START: p.w[0] = any_st(b, me) ? 1 : 2; break;
    case H_POWER: if (p.w[0] == 1 && foe_atk(b, me)) b.cx.eff = std::min(b.cx.eff, 2.f); break;
    case H_BATTLE_END: if (p.w[0] == 1) heal_frac(b, me, 1, 3); break;
    case H_AFTER:
      if (p.w[0] != 2 || !foe_atk(b, me) || !b.cx.hit) break;
      if (chance(b, 50)) fix_dmg(b, me, opp(me), rnd(b, 150, 300));
      else { const int n = rnd(b, 1, 2); pp_sub_all(b, opp(me), n); }
      break;
    case H_PINK_IN: if (p.v[0]) b.pk.amt -= b.pk.amt * 25 / 100; break;
  }
}

// ═════════════════ 混元天尊 ═════════════════
FX_USE(789) { if (dispel(b, me, opp(me))) next_fx(b, me, X_DMG2, a[0]); }
FX_ON(4212, H_UP) { if (my_atk(b, me)) dmg_up(b, 100); }
FX_WHILE(1431, H_PRIO, H_POWER) {
  if (!xin_dead(P(b, me))) return;
  if (h == H_PRIO) b.prio[me] += 1; else if (b.cx.atk == me && chance(b, 25)) b.cx.must_crit = 1;
}
FX_USE(1269) { react_fx(b, me, 1269, a[0], {a[1]}); }
FX_ON(1269, H_PRE) { if (foe_atk(b, me)) drain_pct(b, me, 1, t.a[0]); }
FX_USE(861) { add_fx(b, me, 861, a[0], -1, TF_ROUND, {a[1]}); }                                           // 后出手不延长（图标 243，2026-12-28 实战 12 次；同一招的 1269、1165 照样延长）
FX_ON(861, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) pp_sub_all(b, opp(me), t.a[0]); }
FX_USE(1432) { const int pct = xin_alive(P(b, me)) ? 50 : xin_dead(P(b, me)) ? 100 : 0; if (chance(b, pct)) react_fx(b, me, 821, 2); }
FX_USE(1397) { boost_all(b, me, hp_below(b, me, 1, a[1]) ? a[0] * 2 : a[0]); }
FX_USE(1434) { if (xin_dead(P(b, me))) count_fx(b, me, X_HALF_ONCE, 1); }
FX_ON(4213, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.down += 50; use_cnt(b, me, t); } }
FX_WHILE(1256, H_AFTER) {
  if (!fx_ok(b)) return;
  if (b.cx.dealt < a[0] && inflict(b, me, opp(me), a[1]) != INF_OK) count_fx(b, me, X_NEXT_UP, a[2], {a[3]});   // 伤害 ≥300 时整条不执行：图标 410 只在“低于 300 而疲惫没挂上”时出现（2026-12-28 实战，≥300 的 15 次一次都没有）
}
FX_ON(4214, H_UP) { if (my_atk(b, me)) { dmg_up(b, t.a[0]); use_cnt(b, me, t); } }
FX_USE(1435) { if (xin_alive(P(b, me)) && reverse_down(b, me)) react_fx(b, me, 478, 2); }
FX_USE(1436) { kill_fx(b, me, 1436, {a[0], a[1]}); }
FX_ON(1436, H_KILL) { if (chance(b, t.a[0])) heal_frac(b, me, 1, 1); else boost_all(b, me, t.a[1]); }   // 整句以击败为前提：没击败时什么都没有（2026-12-28 实战 4 次没加、击败 1 次加了）
FX_WHILE(1437, H_AFTER, H_UP) {
  if (!fx_ok(b) || b.cx.atk != me) return;
  if (h == H_AFTER) { if (xin_alive(P(b, me))) heal(b, me, b.cx.dealt / 2, true); }
  else if (xin_dead(P(b, me))) dmg_up(b, 50);
}
FX_ON(4211, H_ST_TRY, H_PINK_IMM, H_DROP_TRY, H_POWER) {
  if (h == H_ST_TRY) b.st.immune = 1; else if (h == H_PINK_IMM) b.pk.immune = 1; else if (h == H_DROP_TRY) b.deny = 1; else if (my_atk(b, me)) b.cx.must_crit = 1;
}

SOULMARK(1061, hooks({H_XDMG, H_ENTER, H_ROUND_START, H_UP, H_BLOCK, H_PINK_IMM, H_PINK_IN, H_DROP_TRY, H_BATTLE_END, H_HIT, H_DEFEATED2}), sm_1061) {
  switch (h) {
    case H_ENTER:
      if (p.enters != 1) break;
      if (b.s[me].act == 0) { add_fx(b, me, BK_NO_SWITCH, 1, -1, 0, {}, 1061); if (hero_roll(b, p, 50)) expel(b, opp(me)); }
      p.v[2] = 1; p.v[0] = p.hpmax; break;
    case H_ROUND_START:
      p.w[0] = 0; p.w[1] = 0;
      if (!xin_alive(p)) break;
      p.w[0] = (i16)(10 * ((p.hpmax - std::min(p.v[0], p.hpmax)) * 5 / p.hpmax));
      if (any_st(b, me)) pp_zero_rand(b, me, opp(me), 1);
      p.w[1] = has_down(b, me);
      break;
    case H_UP: if (my_atk(b, me)) hurt_up(b, p.w[0]); break;
    case H_BLOCK: if (foe_atk(b, me) && xin_alive(p) && b.cx.dmg > 0) b.cx.dmg = xin_absorb(b, me, p, b.cx.dmg); break;
    case H_XDMG: if (b.xd.tgt == me && xin_alive(p) && b.xd.amt > 0) b.xd.amt = xin_absorb(b, me, p, b.xd.amt); break;   // 属性直接伤害和额外行动伤害同样由辛承受 60%（opus881360154234191936、opus1228100161218019337）
    case H_PINK_IMM: if (xin_immune(b, p)) b.pk.immune = 1; break;
    case H_PINK_IN: if (xin_alive(p) && b.pk.amt > 0) b.pk.amt = xin_absorb(b, me, p, b.pk.amt); break;
    case H_DROP_TRY: if (xin_immune(b, p)) b.deny = 1; break;
    case H_BATTLE_END: if (p.w[1]) pct_max(b, me, opp(me), 1, 4); break;
    case H_HIT: {
      if (b.cx.def != me) break;
      const int pct = (hero_member(P(b, opp(me)).id) ? 12 : 6) * n_dead(b, me);
      if (hero_roll(b, p, pct)) b.cx.dodge = 1;
    } break;
    case H_DEFEATED2:
      if (xin_alive(p)) { p.v[0] = 0; p.v[1] = b.turn; p.v[3] = 1; TR("    [%d] 辛随天尊死亡", me); expel(b, opp(me)); }     // 天尊被击败时辛体力归 0，辛死亡并驱逐对手（术语表“辛”，2026-01-10；opus1150573561999523865）
      p.v[0] = 0;
      if (!p.v[5]) { p.v[5] = 1; add_fx(b, me, X_XIN_SEAL, 3, -1, TF_SIDE | TF_MARK); }
      break;
  }
}

// ═════════════════ 光之惩戒·英卡洛斯 ═════════════════
FX_USE(1255) { turns_fx(b, me, 1255, a[0], {a[1], a[2], a[3]}); }
FX_ON(1255, H_DMG_PRE) { if (b.cx.atk == me && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) pct_max(b, me, opp(me), 1, t.a[2]); }
FX_USE(694) { next_fx(b, me, 694, a[0]); }
FX_ON(694, H_FIRST) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) must_first(b, me, 7); }
FX_WHILE(769, H_UP) { if (fx_ok(b) && !any_st(b, opp(me))) dmg_up(b, a[0]); }
FX_WHILE(1258, H_AFTER) { if (fx_ok(b) && b.cx.dealt > a[0]) count_fx(b, me, 1440, a[1]); }
FX_USE(905) { if (clear_up(b, me, opp(me))) bind_fx(b, me, 679, a[0]); }
FX_USE(1040) { kill_fx(b, me, 1040, {a[0], a[1], a[2]}); }
FX_ON(1040, H_KILL, H_NOT_KILL) { if (h == H_NOT_KILL && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) boost_all(b, me, t.a[2]); }   // 整句以未击败为前提；没掷中、免疫、抵抗、反弹都算未触发（2026-12-28 实战录像，作者 rpid 322062156481）
FX_ON(4215, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) invalid_skill(b); }
FX_ON(4216, H_POWER) { if (my_atk(b, me)) b.cx.must_crit = 1; }
FX_ON(4217, H_UP) { if (my_atk(b, me)) { hurt_up(b, 150); use_cnt(b, me, t); } }

SOULMARK(881, hooks({H_PRIO, H_DROP_TRY, H_POWER, H_USE_END, H_LETHAL, H_BATTLE_END}), sm_881, 0, hooks({H_USE_END})) {   // v0 免死已触发 w0 免死有效到第几回合 w1 哪个回合保留过体力
  switch (h) {
    case H_PRIO: b.prio[me] += 1; break;
    case H_DROP_TRY: b.deny = 1; break;
    case H_POWER: if (my_atk(b, me)) b.cx.eff = std::max(b.cx.eff, 2.f); break;
    case H_USE_END:
      if (old_guard_zero(b, me, p.v[0], p.w[0], 1)) p.w[1] = b.turn;
      if (p.hp <= 0 || !my_atk(b, me) || !b.cx.hit) break;
      if (b.cx.dealt > 280) { pct_max(b, me, opp(me), 1, 3); add_fx(b, me, X_SEAL_ATTR_NEXT, 1, -1, TF_DELAY); }   // 挂在自己身上，对手换人也管用（2026-12-28 实战两次）
      else if (b.cx.dealt < 280) { drain_pct(b, me, 1, 3); add_fx(b, me, X_CRIT_NEXT, 1, -1, TF_DELAY); }
      break;
    case H_LETHAL:
      if (old_guard(b, p.v[0], p.w[0], 1)) p.w[1] = b.turn;
      break;
    case H_BATTLE_END: if (p.w[1] == b.turn && p.hp > 0) { cure(b, me); count_fx(b, me, X_BLESS_UP, 3); } break;     // 每次保留 1 点体力都触发，不限次数；时点被跳过就没有
  }
}

// ═════════════════ 圣甲·盖亚 ═════════════════
FX_USE(859) { if (steal_up(b, me, opp(me))) pct_max(b, me, opp(me), 1, a[0]); }
FX_USE(60) { turns_fx(b, me, 60, a[0], {a[1]}); }
FX_ON(60, H_DMG_PRE) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), t.a[0]); }
FX_USE(806) { react_fx(b, me, 806, a[0], {a[1]}); }
FX_ON(806, H_AFTER) { if (foe_atk(b, me)) boost_all(b, me, t.a[0]); }
FX_USE(826) { kill_fx(b, me, 826, {a[0]}); }
FX_ON(826, H_KILL) { add_fx(b, me, X_RAND_ST, -1, -1, TF_SIDE, {t.a[0]}); }
FX_ON(4218, H_ROUND_START) { const int k = t.a[0]; del_fx(b, me, t); rand_st(b, me, k); }
FX_USE(456) { if (P(b, opp(me)).hp < a[0]) kill(b, me, opp(me)); }
FX_USE(901) { if (dispel(b, me, opp(me))) for (int i = 0; i < 6 && i < n; i++) if (a[i] > 0) boost(b, me, i, a[i]); }
FX_WHILE(422, H_AFTER) { if (fx_ok(b) && b.cx.dealt > 0) fix_dmg(b, me, opp(me), b.cx.dealt * a[0] / 100); }
void old_regen(B& b, int me) { Pet& p = P(b, me); if (p.sm == 410 && p.w[0] && p.hp > 0) heal_frac(b, me, 1, 3); }      // 圣甲·盖亚的续航属于旧魂印，排在所有“回合结束后”之后（节点总表 05[97]；：神羽先补满，再回 1/3）
SOULMARK(410, hooks({H_ROUND_START, H_HURT, H_USE_END, H_DEATH}), sm_410, 0, hooks({H_HURT, H_USE_END})) {   // p.w：0 出过手 1 死于对手出手流程内 2 本回合受到的属性直接伤害
  switch (h) {
    case H_ROUND_START: p.w[1] = p.w[2] = 0; break;
    case H_HURT: if (b.hu.kind == K_TYPED && b.cx.on && b.cx.atk == opp(me)) p.w[2] = (i16)std::min<i32>(30000, p.w[2] + b.hu.amt); break;
    case H_USE_END: if (b.cx.atk == me) p.w[0] = 1; else if (p.hp <= 0) p.w[1] = 1; break;
    case H_DEATH:
      if (p.w[1] && b.s[me].atk_taken + p.w[2] > 0 && p.hp <= 0) {               // 晚于对手出手流程的伤害击杀不弹（opus965872689626480658）
        p.w[1] = 0; true_dmg(b, me, opp(me), b.s[me].atk_taken + p.w[2]);
        if (P(b, opp(me)).hp <= 0) heal(b, me, 1, true);
      }
      break;
  }
}

// ═════════════════ 混沌地王莱茵哈特 ═════════════════
FX_USE(1052) { if (clear_up(b, me, opp(me))) boost_all(b, me, a[0]); }
FX_USE(1752) { reshield(b, me, X_SHIELD_1752, a[0]); add_fx(b, me, X_SHIELD_1752, -1, -1, 0, {a[1], a[2]}); }
FX_ON(4220, H_SHIELD_LOST) { const int d = t.a[0], k = t.a[1]; del_fx(b, me, t); drain_fix(b, me, d); pp_zero_rand(b, me, opp(me), k); }
FX_USE(1087) { if (reverse_down(b, me)) bind_next(b, me, X_SEAL_ALL_T, a[0]); }
FX_ON(4221, H_VALID) { if (b.cx.atk == opp(me) && !b.cx.invalid) invalid_skill(b); }
FX_USE(1280) { pct_dmg(b, me, opp(me), P(b, me).hp * used_pct(b, me, a[0], a[1], a[2]) / 100); }
FX_USE(1281) {
  const int v = b.s[me].shield; if (v <= 0) return;
  clear_shield(b, me); fix_dmg(b, me, opp(me), v);
  if (v > 300) pct_dmg(b, me, opp(me), frac(b, me, 1, 3));
  else if (v < 300) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, opp(me), got); }
}
FX_ON(4219, H_PRE, H_DOWN) {
  if (h == H_PRE) { if (foe_atk(b, me) && !t.a[0]) t.a[0] = b.turn; }
  else if (foe_atk(b, me) && t.a[0] == b.turn) { b.cx.down += 50; use_cnt(b, me, t); }
}
SOULMARK(828, hooks({H_ROUND_START, H_BATTLE_END, H_USE_END}), sm_828) {   // p.w：0 本回合战斗阶段结束时吸取 1 持有魂印给的护盾（cv41864298）
  Side& s = b.s[me];
  auto grant = [&](int amt, int cap) { add_shield(b, me, std::min(amt, cap - (p.w[1] ? (int)s.shield : 0))); p.w[1] = 1; };   // 同源不叠加，和其他来源的护盾可以叠加
  switch (h) {
    case H_ROUND_START: if (s.shield <= 0) p.w[1] = 0; p.w[0] = !has_up(b, me); if (!p.w[0]) grant(300, 300); break;
    case H_BATTLE_END: if (p.w[0]) { const int x = frac(b, opp(me), 1, 3); drain_pct(b, me, 1, 3); grant(x, 400); } break;
    case H_USE_END:                                                          // 对手用过攻击技能（含未命中）后，上述护盾已经不在就触发，不论是怎么没的
      if (!foe_atk(b, me) || !p.w[1] || s.shield > 0 || shield_off(b, me)) break;
      p.w[1] = 0; pct_max(b, me, opp(me), 1, 3); count_fx(b, me, X_SHIELD_BROKEN, 1, {0});
      break;
  }
}

// ═════════════════ 圣光莫妮卡 ═════════════════
FX_USE(736) { if (clear_up(b, me, opp(me))) react_fx(b, me, 478, a[0]); }
FX_WHILE(1382, H_AFTER) { if (fx_ok(b)) blessing(b, me, a[0] + (b.cx.dealt > a[1] ? a[2] : 0)); }
FX_USE(1383) { boost_all(b, me, sm_is(b, me, 987) && P(b, me).v[0] > 0 ? a[0] * 2 : a[0]); }
FX_USE(1384) { blessing(b, me, a[0]); }
FX_USE(1385) { if (sm_is(b, me, 987)) { const int k = P(b, me).v[0]; P(b, me).v[0] = 0; if (k) pp_zero_rand(b, me, opp(me), k); } }
FX_WHILE(1152, H_UP) { if (fx_ok(b) && !has_up(b, me)) hurt_up(b, a[0]); }
FX_USE(1386) { kill_fx(b, me, 1386, {a[0]}); }
FX_ON(1386, H_KILL) { blessing(b, me, -t.a[0]); }
SOULMARK(987, hooks({H_LEAVE, H_APPEAR, H_BATTLE_END, H_ST_TRY, H_PRIO, H_DOWN}), sm_987) {
  switch (h) {
    case H_LEAVE: p.v[0] = 0; break;                                        // 层数下场清零（opus900590311955234824），“首次”标记保留
    case H_APPEAR: blessing(b, me, p.v[1] ? 2 : 4); p.v[1] = 1; break;
    case H_BATTLE_END: blessing(b, me, b.s[me].acted ? -1 : 1); break;
    case H_ST_TRY: if (p.v[0] > 0 && chance(b, 25 * p.v[0])) b.st.immune = 1; break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.prio[me] += p.v[0]; } break;
    case H_DOWN: if (foe_atk(b, me) && b.cx.dmg > 0) b.cx.down += 8 * p.v[0]; break;
  }
}

// ═════════════════ 薇尔诗 ═════════════════
FX_WHILE(2488, H_PRIO, H_PRE, H_POWER) { god_hook(b, me, 2488, h); }
FX_WHILE(2489, H_PRIO, H_PRE, H_POWER) { god_hook(b, me, 2489, h); }
FX_WHILE(2490, H_PRIO, H_PRE, H_POWER) { god_hook(b, me, 2490, h); }
FX_WHILE(2491, H_PRIO, H_PRE, H_POWER) { god_hook(b, me, 2491, h); }
FX_USE(2498) {
  if (dispel(b, me, opp(me)) <= 0) return;
  int miss = 0;
  for (int i = 0; i < 2; i++) if (inflict(b, me, opp(me), a[i]) != INF_OK) miss++;
  for (int i = 0; i < miss / a[2] * a[3]; i++) dmg_up(b, 100);
}
FX_USE(2492) {
  const int sh = b.s[0].shield + b.s[1].shield, cv = b.s[0].cover + b.s[1].cover;
  for (int i = 0; i < 2; i++) { clear_shield(b, i); clear_cover(b, i); }
  if (sh > 0 && sh == cv) { bind_next(b, me, BK_NO_SWITCH, a[0], {}, 2492); bind_fx(b, me, 478, a[0], {}, 2492); }
}
FX_USE(2228) { bind_fx(b, me, X_PINK_DOWN, a[0], {a[1]}); }
FX_ON(4223, H_PINK_IN) { b.pk.amt -= b.pk.amt * std::min<int>(100, t.a[0]) / 100; }
FX_USE(2494) {
  const Pet& p = P(b, me); if (p.sm != 2098 || !p.v[1]) return;
  const int type = b.cx.type == tix(TY_GOD) ? tix(TY_GOD) : tix(a[1]);
  typed_dmg(b, me, opp(me), sat_shift(a[0], p.v[4] / a[2] * a[3]), type);
}
FX_USE(2495) { const Pet& p = P(b, me); if (p.sm == 2098 && !p.v[1]) { const int v = frac(b, me, a[0], 100); reshield(b, me, 2495, v, v); add_fx(b, me, 2495, -1, -1, 0, {}); } }
FX_ON(2495, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_USE(2497) {
  const u64 m = P(b, me).stmask; const int rec = sm_is(b, me, 2098) ? P(b, me).v[5] - 1 : -1;
  cure(b, me);
  if (rec >= 0 && (m >> rec & 1)) add_fx(b, me, X_IMM_KIND_V, -1, -1, TF_SIDE, {rec});
}
FX_ON(4225, H_ST_TRY) { if (b.st.id == t.a[0]) b.st.immune = 1; }
FX_ON(4224, H_ST_TRY) {
  if (b.st.immune) return;
  b.st.immune = 1; if (sm_is(b, me, 2098)) P(b, me).v[5] = (i16)(b.st.id + 1);
  use_cnt(b, me, t);
}
FX_MISS(2501) {
  if (!(b.cx.invalid || b.cx.dodge) || b.cx.cat == ATTR) return;   // 被闪避计为无效（术语表“闪避”）
  extra_hit(b, me, sat_shift(b.cx.power, panel_val(b, me, SPA) / 260), b.cx.cat, b.cx.type);
}
FX_USE(2493) {
  const Pet& p = P(b, me); int before = 0, after = 0;
  for (int i = 0; i < 5; i++) before += p.pp[i];
  pp_add_all(b, me, a[0]);
  for (int i = 0; i < 5; i++) after += p.pp[i];
  const int got = (after - before) / a[1]; if (got <= 0) return;
  drink(b, me, sat_shift(got * a[2], std::max<int>(0, b.prio[me]) / a[3] * a[4]));
}
FX_WHILE(2500, H_POWER) {
  if (b.cx.atk != me) return;
  float best = 0; for (int ty : {TY_NATURE, TY_LIGHT, TY_ICE, TY_PSY, TY_GOD}) best = std::max(best, type_mul(tix(ty), P(b, b.cx.def).type));
  b.cx.eff = best;
}
FX_USE(1922) { if (dispel(b, me, opp(me))) bind_fx(b, me, BK_ATTR_FX_OFF, a[0], {}, 1922); }
FX_USE(1880) {
  const bool up = has_up(b, opp(me));
  if (steal_up(b, me, opp(me))) next_fx(b, me, X_UP_NEXT, a[0], {a[1]});
  if (!up) next_fx(b, me, BK_PRIO, a[2], {a[3]}, 1880);
}
FX_ON(4226, H_UP) { if (my_atk(b, me)) hurt_up(b, t.a[0]); }
FX_USE(2075) { kill_fx(b, me, 2075, {a[0]}); }
FX_ON(2075, H_NOT_KILL) { next_fx(b, me, X_NO_DOWNFIX, t.a[0]); }
FX_ON(4227, H_DOWNLOSS_TRY) { if (b.sg_tgt == opp(me)) b.deny = 1; }
FX_ON(4222, H_APPEAR) {                                                     // 黄金万象
  const int bitm = 1 << b.s[me].act; if (!(t.a[0] & bitm)) return;
  t.a[0] &= (i16)~bitm;
  int k = dispel(b, me, opp(me)); k += clear_up(b, me, opp(me));
  if (k) add_fx(b, me, E_IMM_ST, 1, -1, TF_ROUND, {}, 4222);
}

void vera_note(B& b, int side) { Side& s = b.s[side]; for (int i = 0; i < s.n; i++) if (s.pet[i].sm == 2098) s.pet[i].v[6] = (i16)vera_got(b, side, i); }
SOULMARK(2098, hooks({H_APPEAR, H_AFTER, H_UP, H_DROP_TRY, H_ST_TRY, H_PINK_IMM, H_TURN_END, H_PP_ZERO, H_DEFEATED}), sm_2098, hooks({H_TURN_END})) {
  const bool on = &p == &P(b, me);
  if (h == H_TURN_END) {
    p.v[6] = (i16)vera_got(b, me, (int)(&p - b.s[me].pet));                 // 记录“上回合”：0 任一方受过真伤 1 受过攻击伤害 2 被清过 PP
    p.v[0] = b.s[0].true_taken > 0 || b.s[1].true_taken > 0;
    p.v[1] = on && b.s[me].atk_taken > 0;
    p.v[2] = on && p.v[3]; p.v[3] = 0;
    return;
  }
  if (!on) return;
  const int first = end_slot(b, me, false), last = end_slot(b, me, true), got = vera_got(b, me, b.s[me].act);
  switch (h) {
    case H_PP_ZERO: if (b.ev2 == me) p.v[3] = 1; break;
    case H_APPEAR: if (around(b, me, 2).live) for (int i = 0; i < 2; i++) add_fx(b, i, X_IMM_NEXT_V, -1, 1, TF_KEEP, {}, 2098); break;
    case H_AFTER:
      if (foe_atk(b, me) && b.cx.hit) {
        p.v[4] = P(b, opp(me)).st[b.cx.cat == PHY ? ATK : SPA];               // 不受能力等级影响（2026-06-05 热修，opus1210393020390703123）
        if (b.cx.dealt > 0 && p.hp > 0 && around(b, me, 1).live) {
          const int x = frac(b, me, 1, 3), over = x - (p.hpmax - p.hp);
          heal(b, me, x); if (over > 0) true_dmg(b, me, opp(me), over * 26 / 100);
        }
      }
      if (b.cx.atk == opp(me) && !slot_dead(b, me, last)) pp_add_all(b, me, 1);
      break;
    case H_UP: if (my_atk(b, me) && !slot_dead(b, me, first)) hurt_up(b, team_lost(b, me)); break;
    case H_DROP_TRY: if (got & VERA_ADJ) b.deny = 1; break;
    case H_ST_TRY: if (got & VERA_GAP) b.st.immune = 1; break;
    case H_PINK_IMM: if (got & (b.pk.kind == K_PCT ? VERA_FIRST : b.pk.kind == K_FIX ? VERA_LAST : 0)) b.pk.immune = 1; break;
    case H_DEFEATED: {
      int m = 0; for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act && alive(b.s[me].pet[i])) m |= 1 << i;
      if (m) { add_fx(b, me, X_GOLDEN, -1, -1, TF_SIDE | TF_MARK, {m}); }                          // 胜负结算中视为存活：core.cpp 的 golden
    } break;
  }
}

// ═════════════════ 极渊DS-001 ═════════════════
FX_USE(867) { if (dispel(b, me, opp(me))) next_fx(b, me, BK_FOE_PRIO, 1, {a[0]}, 867); }
FX_USE(1220) { if (clear_up(b, me, opp(me))) next_fx(b, me, 58, a[0]); }
FX_USE(2117) { if (real_st(b, opp(me), a[0])) { cure(b, opp(me), bit(a[0])); put_st(b, opp(me), a[1], rnd(b, b.cfg.st_min, b.cfg.st_max)); } }
FX_WHILE(2321, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) react_fx(b, me, 478, a[1]); }
FX_USE(2303) {
  if (full_hp(b, me)) { cost_hp(b, me, frac(b, me, 1, a[0])); inflict(b, me, opp(me), a[1]); }
  else { drain_pct(b, me, 1, a[2]); pp_sub_all(b, opp(me), a[3]); }
}
FX_USE(2245) { const int k = n_dead(b, me); if (k > 0) { reshield(b, me, 2245, a[0] * k, a[1] * k); add_fx(b, me, 2245, -1, -1, 0, {}); } }
FX_ON(2245, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_USE(1012) { if (steal_up(b, me, opp(me))) { reshield(b, me, 1012, a[0]); add_fx(b, me, 1012, -1, -1, 0, {}); } }
FX_ON(1012, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_WHILE(1679, H_AFTER) { if (fx_ok(b) && b.cx.dealt > a[0] && inflict(b, me, opp(me), a[2], a[1]) != INF_OK) drain_pct(b, me, 1, a[3]);   /* 没到伤害门槛时整条不执行（实战 ：打 131、78 都没吸取） */ }
FX_WHILE(2322, H_PRE, H_BLOCK) {
  if (b.cx.atk != me) return;
  if (h == H_PRE) cure(b, me);
  else if (sm_is(b, me, 1987) && P(b, me).w[0]) b.cx.dmg = 0;
}
FX_USE(1237) {
  for (int s : {me, opp(me)}) for (int i = 0; i < 5; i++) pp_zero(b, me, s, i);                       // 按相对次序，结果与坐哪边无关
  for (int s : {me, opp(me)}) { clear_up(b, me, s); clear_down(b, s); }
  dispel(b, me, opp(me)); dispel(b, me, me);
}
FX_USE(1814) { turns_fx(b, me, 1814, a[0], {a[1], a[2], a[3]}); }
FX_ON(1814, H_DMG_PRE) { if (b.cx.atk == me && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) drain_pct(b, me, 1, t.a[2]); }
FX_USE(2320) { turns_fx(b, me, 2320, a[0], {a[1], a[2], a[3], a[4], a[5], a[6], a[7]}); }
FX_ON(2320, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  int k = 0; for (int i = 0; i < 6; i++) if (t.a[i] < 0) k += drop(b, me, opp(me), i, -t.a[i]);
  if (!k) bind_next(b, me, X_SEAL_ATK_T, t.a[6]);
}
FX_ON(4228, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR && !b.cx.invalid) invalid_skill(b); }
static constexpr u32 DS_LIMIT = 1u << TR_KILL | 1u << TR_REFILL | 1u << TR_TOUGH;   // 算力限制：瞬杀、回神、顽强
SOULMARK(1987, hooks({H_APPEAR, H_ROUND_START, H_NEW_END}), sm_1987) {
  auto shared = [&](int k) { const Side& q = b.s[opp(me)]; for (int i = 0; i < q.n; i++) if (!q.pet[i].gone && (q.pet[i].trait & 255) == k) return true; return false; };   // 对方全队任意一只（cv42524972）
  auto roll = [&] { return p.tr_sure || chance(b, 20); };                       // 算力乱流的回合这 5 条也必定触发
  switch (h) {
    case H_APPEAR: p.v[0] = (i16)std::min(30000, p.v[0] + 100); p.w[0] = 1; p.tr_off |= DS_LIMIT; break;   // w0=算力限制中
    case H_ROUND_START: {
      if (p.v[0] >= 50) { p.v[0] -= 50; p.tr_sure = 1; }                           // 算力乱流
      const int k = p.trait & 255;
      if (p.w[0] && (DS_LIMIT >> k & 1) && shared(k)) {     // 算力共振：本次在场解除限制，体力上限 +10%（下场时内核复原）
        p.w[0] = 0; p.tr_off &= ~DS_LIMIT;
        const int up = p.hpmax / 10; add_hpmax(b, me, up); p.hp = (i16)std::min<int>(p.hpmax, p.hp + up);
      }
    } break;
    case H_NEW_END: {
      bool any = false;
      if (roll()) { any = true; cure(b, me); }
      if (roll()) { any = true; pp_add_all(b, me, 1); }
      if (roll()) { any = true; pp_sub_all(b, opp(me), 1); }
      if (roll()) { any = true; boost_all(b, me, 1); }
      if (roll()) { any = true; if (const i32 v = heal(b, me, 200)) fix_dmg(b, me, opp(me), v); }      // “等量”=实际恢复的量，满体力时没有伤害（实战 ，，；没满时照常 200）
      if (!any) p.v[0] = (i16)std::min(30000, p.v[0] + 20);
    } break;
  }
}

// ═════════════════ 武心婵 ═════════════════
FX_USE(1984) { react_fx(b, me, X_GUARD100, a[0], {a[1]}); }
FX_ON(4229, H_DOWN) { if (foe_atk(b, me)) dmg_cut(b, t.a[0]); }
static int red_or_white(B& b, int me) { return (scales(b, me) & SC_RED) || white(b, me) ? 2 : 1; }
FX_WHILE(1985, H_UP) { if (fx_ok(b)) hurt_up(b, a[0] * red_or_white(b, me)); }
FX_USE(1986) { fix_dmg(b, me, opp(me), a[0] * red_or_white(b, me)); }
FX_USE(1987) { pct_dmg(b, me, opp(me), frac(b, me, a[0] * red_or_white(b, me), 100)); }
FX_USE(1988) {
  rand_st(b, me, a[0], 100, (scales(b, me) & SC_YEL) || white(b, me) ? ST_CTRL : ST_RAND);
}
FX_USE(1989) { clear_shield(b, opp(me)); clear_cover(b, opp(me)); }
FX_USE(1990) { drop_all(b, me, opp(me), (scales(b, me) & SC_BLUE) || white(b, me) ? a[0] * 2 : a[0]); }
FX_USE(1991) { boost_all(b, me, scales(b, me) || white(b, me) ? a[0] * 2 : a[0]); }
static void one_scale(B& b, int me, int k) { if (sm_is(b, me, 1724) && !white(b, me)) { P(b, me).v[0] |= (i16)k; P(b, me).v[1] &= (i16)~k; P(b, me).v[3] = 1; } }
FX_USE(1996) { one_scale(b, me, SC_RED); }
FX_USE(1997) { one_scale(b, me, SC_YEL); }
FX_USE(1998) { one_scale(b, me, SC_BLUE); }
FX_USE(1992) { if (sm_is(b, me, 1724) && !scales(b, me) && !white(b, me)) { P(b, me).v[0] = 7; P(b, me).v[1] = 0; P(b, me).v[3] = 1; } }
FX_USE(1993) {
  turns_fx(b, me, 1993, a[0], {a[1]});
  // 附加真伤结算在“使用技能恢复”（57）之前：真伤引来的消回合会把还没轮到的恢复一起消掉（实战 ，）
  Timed *h = find_fx(b, me, 57), *d = find_fx(b, me, 1993);
  if (h && d && h < d) std::swap(*h, *d);
}
FX_ON(1993, H_DMG_PRE) { if (b.cx.atk == me) true_dmg(b, me, opp(me), t.a[0]); }
FX_USE(1994) {
  const int m = scales(b, me), k = !!(m & SC_RED) + !!(m & SC_YEL) + !!(m & SC_BLUE);
  if (k) next_fx(b, me, BK_PRIO, a[0], {k * a[1]}, 1994);
  if (white(b, me)) { bind_next(b, me, BK_NO_SWITCH, a[2], {}, 1994); bind_next(b, me, X_NO_PRIO, a[2]); }
}
FX_ON(4231, H_SPEED) { prio_off(b, opp(me)); }
FX_USE(1995) {                                                              // 解放＝龙鳞消失，“消失时消除……”照样触发（白鳞见 2026-12-28 实战录像；三色按同一句式）
  if (!sm_is(b, me, 1724)) return;
  Pet& p = P(b, me); const int o = opp(me), m = p.w[0] > 0 ? 7 : p.v[0];
  if (m & SC_RED) dispel(b, me, o);
  if (m & SC_YEL) clear_up(b, me, o);
  if (m & SC_BLUE) { clear_shield(b, o); clear_cover(b, o); }
  if (p.v[0]) { p.v[0] = 0; p.v[1] = 0; react_fx(b, me, 821, 1); react_fx(b, me, 1683, 1); react_fx(b, me, 1684, 1); }
  if (p.w[0] > 0) {
    p.w[0] = 0; count_fx(b, me, X_NEXT_DRAGON, 1, {0});
    fix_dmg(b, me, opp(me), 300); pct_dmg(b, me, opp(me), frac(b, me, 30, 100));
    rand_st(b, me, 2, 100, ST_CTRL); drop_all(b, me, opp(me), 2);
  }
}
FX_ON(4232, H_UP) { if (my_atk(b, me)) { hurt_up(b, 100); use_cnt(b, me, t); } }
FX_USE(87) { pp_add_all(b, me, 99); }

SOULMARK(1724, hooks({H_APPEAR, H_MASK, H_POWER, H_BLOCK, H_PINK_IMM, H_ST_TRY, H_DROP_TRY, H_BATTLE_END, H_TURN_END}), sm_1724) {
  const bool wh = p.w[0] > 0;
  auto immune = [&](int color, int item) -> bool {
    if (wh) { p.w[1] |= (i16)item; return true; }
    if (p.v[0] & color) { p.v[1] |= (i16)color; return true; }
    return false;
  };
  switch (h) {
    case H_APPEAR: if (!p.v[3]) { p.v[3] = 1; p.v[0] = 7; } break;
    case H_MASK: if (b.ev == me && !p.v[2]) b.mk_seal[me] |= 1 << 4; break;
    case H_POWER: { const int d = tix(TY_DRAGON); const TypeDef& ty = TYPE[b.cx.type]; if (my_atk(b, me) && (ty.a == d || ty.b == d)) b.cx.stab = 1.5f; } break;
    case H_BLOCK: if (foe_atk(b, me) && b.cx.dmg > 0 && immune(SC_RED, IM_ATK)) block_dmg(b); break;
    case H_PINK_IMM: if ((b.pk.kind == K_FIX ? p.r_fix : p.r_pct) < 100 && immune(SC_RED, b.pk.kind == K_FIX ? IM_FIX : IM_PCT)) b.pk.immune = 1; break;   // 伤害本来就是 0 时不消耗红鳞（opus1245947219193888816）
    case H_ST_TRY: if (immune(SC_YEL, IM_ST)) b.st.immune = 1; break;
    case H_DROP_TRY: if (immune(SC_BLUE, IM_DROP)) b.deny = 1; break;
    case H_BATTLE_END: {
      if (!wh) break;
      const int m = p.w[1]; p.w[1] = 0;
      if (m & IM_ATK) count_fx(b, me, X_NEXT_DRAGON, 1, {0});
      if (m & IM_FIX) fix_dmg(b, me, opp(me), 300);
      if (m & IM_PCT) pct_dmg(b, me, opp(me), frac(b, me, 30, 100));
      if (m & IM_ST) rand_st(b, me, 2, 100, ST_CTRL);
      if (m & IM_DROP) drop_all(b, me, opp(me), 2);
    } break;
    case H_TURN_END: {
      if (p.hp <= 0) break;
      if (wh) {
        p.w[1] = 0;
        if (--p.w[0] == 0) { dispel(b, me, opp(me)); clear_up(b, me, opp(me)); clear_shield(b, opp(me)); clear_cover(b, opp(me)); }
        break;
      }
      const int used = p.v[1] & p.v[0]; p.v[1] = 0; p.v[0] &= (i16)~used;
      if (used & SC_RED) dispel(b, me, opp(me));
      if (used & SC_YEL) clear_up(b, me, opp(me));
      if (used & SC_BLUE) { clear_shield(b, opp(me)); clear_cover(b, opp(me)); }
      if (p.v[3] && !p.v[0] && !p.v[2]) { p.v[2] = 1; p.w[0] = 3; TR("    [%d] 获得白色龙鳞", me); }
    } break;
  }
}

// ═════════════════ 帝录天锋 ═════════════════
FX_USE(1655) { turns_fx(b, me, 1655, a[0], {a[1], a[2]}); }
FX_ON(1655, H_NEW_END) { if (t.a[0] > 0) pp_sub_all(b, opp(me), t.a[0]); pp_add_all(b, me, t.a[1]); }     // a0=0：只恢复自身
FX_USE(1469) { turns_fx(b, me, 1469, a[0], {a[1]}); }
FX_ON(1469, H_PINK_OUT) { b.pk.amt += b.pk.amt * t.a[0] / 100; }
static int fifth_pp_lead(B& b, int me) { return std::max(0, P(b, me).pp[4] - P(b, opp(me)).pp[4]); }
FX_WHILE(2476, H_PRIO) { b.prio[me] += fifth_pp_lead(b, me) / a[0]; }
FX_USE(2476) {
  const int k = std::min(6, fifth_pp_lead(b, me) / a[0]); bool hit = false;
  u8 l[6]; for (int i = 0; i < 6; i++) l[i] = (u8)a[1 + i];
  int left = 6; for (int i = 0; i < k * a[7] && left > 0; i++) { const int j = rnd(b, left); hit |= inflict(b, me, opp(me), l[j], 100, a[8]) == INF_OK; l[j] = l[--left]; }
  if (!hit) dispel(b, me, opp(me));
}
FX_USE(2477) {
  const Pet& o = P(b, opp(me)); int turns = 0; for (int i = 0; i < N_STATUS; i++) if (o.stmask >> i & 1) turns += o.status[i];
  const int k = turns / a[0]; if (k) drain_fix(b, me, k * a[1] * (b.prio[me] > a[2] ? 2 : 1));
}
FX_USE(2231) { next_fx(b, me, X_COST_HIT, a[0], {a[1]}); }
FX_ON(4234, H_ONHIT) { if (my_atk(b, me)) { const i32 c = cost_hp(b, me, P(b, me).hp / t.a[0]); pct_dmg(b, me, opp(me), c); } }
FX_MISS(2269) { if (b.cx.invalid || b.cx.dodge) { dispel(b, me, opp(me)); imm_atk_n(b, me, 1); } }
FX_ON(4233, H_CAP, H_XDMG, H_UP, H_BLOCK, H_HEAL_IN, H_NEW_END, H_PINK_OUT) {
  const int k = t.a[0];
  switch (h) {
    case H_CAP: if (k >= 1 && foe_atk(b, me)) dmg_cap(b, frac(b, me, 1, 4)); break;
    case H_XDMG: if (k >= 1 && b.xd.tgt == me) b.xd.amt = std::min<i32>(b.xd.amt, frac(b, me, 1, 4)); break;              // “技能伤害”：攻击伤害和属性直接伤害都锁
    case H_UP: if (k >= 2 && my_atk(b, me)) hurt_up(b, 100); break;
    case H_BLOCK: if (k >= 3 && foe_atk(b, me) && b.cx.crit) block_dmg(b); break;
    case H_HEAL_IN: if (k >= 4 && b.hl_tgt == opp(me)) heal_less(b, 50); break;
    case H_NEW_END: if (k >= 5) { pp_sub_all(b, opp(me), 1); pp_add_all(b, me, 1); } break;
    case H_PINK_OUT: if (k >= 6) b.pk.amt += b.pk.amt * 30 / 100; break;
  }
}
SOULMARK(2090, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_POWER, H_AFTER, H_BATTLE_END}), sm_2090) {
  switch (h) {
    case H_APPEAR: if (p.v[0] != 6) tianfeng_buff(b, me); break;            // 只有恰为 6 次时不触发（opus1202514542788083721）
    case H_ROUND_START:
      if (hp_above(b, me, 1, 2)) {
        int k = drop(b, me, opp(me), ATK, 1); k += drop(b, me, opp(me), SPA, 1); k += drop(b, me, opp(me), SPEED, 1);
        if (!k) { tianfeng_buff(b, me); cure(b, me); }
      }
      break;
    case H_PRIO: if (hp_below(b, me, 1, 2)) b.prio[me] += 1; break;
    case H_POWER: if (my_atk(b, me) && hp_below(b, me, 1, 2)) b.cx.power = (i16)std::min(30000, b.cx.power * 2); break;
    case H_AFTER:
      if (!my_atk(b, me)) break;
      if (b.cx.hit && b.cx.dealt > 300) { p.w[0] = b.turn; drain_pct(b, me, 1, 3); }
      if ((!b.cx.hit || b.cx.dealt == 0) && hp_below(b, me, 1, 2)) { const i32 v = P(b, opp(me)).hp; if (v > 0) { pct_dmg(b, me, opp(me), v); heal(b, me, v); } }      // 原文没写“最大体力”的都按当前体力（官方 2026-05-22；作者 2026-05-16）
      break;
    case H_BATTLE_END: if (p.w[0] != b.turn) { boost(b, me, SPA, 1); boost(b, me, SPEED, 1); } break;
  }
}

// ═════════════════ 狂沙之主·萨特 ═════════════════
FX_USE(1110) { if (reverse_up(b, me, opp(me))) seal_attr(b, opp(me), a[0]); else clear_up(b, me, opp(me)); }
FX_USE(977) { drain_pct(b, me, hp_below(b, me, 1, a[1]) ? 2 : 1, a[0]); }
FX_USE(1786) { react_fx(b, me, X_WATCH_DISPEL, a[0], {a[1]}); }
FX_ON(4236, H_DISPEL_TRY) { if (!b.deny) count_fx(b, me, X_FX_OFF_ATK, t.a[0]); }
FX_ON(4237, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) { b.cx.fx_off = 1; use_cnt(b, me, t); } }
FX_WHILE(2352, H_UP) { if (fx_ok(b)) hurt_up(b, any_st(b, opp(me)) ? a[0] * 2 : a[0]); }
FX_USE(2354) { if (any_st(b, opp(me))) drain_fix(b, me, a[0]); else drink(b, me, a[0]); }
FX_USE(1787) { count_fx(b, me, X_SAND, a[0], {0}); }
FX_ON(4235, H_PRIO, H_PRE, H_UP, H_AFTER) {                                 // 黯天之尘：a0=本次攻击已生效
  if (h == H_PRIO) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.prio[me] += 1; return; }
  if (!my_atk(b, me)) return;
  if (h == H_PRE) { t.a[0] = 1; pp_add_all(b, me, 2); }
  else if (t.a[0] && h == H_UP) hurt_up(b, 80);
  else if (t.a[0] && h == H_AFTER) { t.a[0] = 0; use_cnt(b, me, t); }
}
FX_USE(1788) {
  if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK) return;
  const int v = frac(b, me, a[2], 100); pct_dmg(b, me, opp(me), v); if (b.pk.immune || b.pk.barred) true_dmg(b, me, opp(me), v);      // 自己臣服、打不出百分比伤害时同样转为真实伤害（：都是 301）
}
// w: 0 对手上次技能类型+1 1 战斗阶段结束时获得尘 2 本回合尘增伤 3 回合状态(1 高于半血 2 低于半血) 4 限制后回血
FX_USE(2439) { dust_gain(b, me); }
FX_USE(2438) { if (dispel(b, me, opp(me)) || hp_below(b, me, a[4], 100)) { inflict(b, me, opp(me), a[1], a[0]); inflict(b, me, opp(me), a[3], a[2]); } }
SOULMARK(2079, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_PRE, H_ONHIT, H_UP, H_CAP, H_XDMG, H_HURT, H_BATTLE_END}), sm_2079) {
  auto fifth = [&](int own, int foe) {                                        // own 的第五技能对 foe 的克制系数；没有第五或第五是属性技能时没有系数，返回 0，必定比它大（cv47679171）
    const Pet& q = P(b, own); const SkillDef* s = q.sk[4] ? &SK[q.sk[4]] : nullptr; if (!s) return 0.f;
    // 属性第五转化为本系攻击时（奥菲压轴、星赐/星哲）按转化后的系别算（rpid 297416668177、297622060305）
    const bool conv = (q.sm == 1940 && q.v[4]) || (has_eff(s, 2210) && has_st(b, own, S_XINGCI) != has_st(b, own, S_XINGZHE));
    if (s->cat == ATTR && !conv) return 0.f;
    const int ty = conv ? q.type : q.sm == 2059 && q.w[2] ? tix(q.w[2] == 1 ? TY_LIGHT : TY_CHAOS) : s->type;   // 妙时天女两态下攻击整体换系，第五也跟着换（2026-12-28 实战：同系的第四、第五按 1/2 锁）
    float e = type_mul(ty, P(b, foe).type);                                       // 精灵王式第五“微弱变普通”（760）只改它自己打出的那一下，比的时候按原系数（ 第 1 局第 14、17、19、20 步：都锁 1/4）
    if (e > 0) e = best_type_eff(b, own, ty, e);                                 // 对手正在按“最优系别”攻击时，它的第五也按最优系别算（ 第 4 局第 21 步）
    return e;
  };
  auto lock = [&](float eff, i32 dmg, bool typed) -> i32 {                    // 锁伤：返回封顶后的伤害；锁到 1/4 时回血，红伤早于扣血，属性直接伤害晚于扣血（rpid 295998677409）
    const bool strong = eff > fifth(opp(me), me); const int lim = frac(b, me, 1, strong ? 4 : 2);
    if (dmg <= lim) return dmg;
    if (strong) { if (typed) p.w[4] = 1; else heal_frac(b, me, 1, 2); }
    return lim;
  };
  switch (h) {
    case H_APPEAR: dust_gain(b, me); break;
    case H_ROUND_START:
      p.w[2] = 0; p.w[3] = hp_above(b, me, 1, 2) ? 1 : hp_below(b, me, 1, 2) ? 2 : 0;
      if (p.w[3] == 2 && type_mul(p.type, P(b, opp(me)).type) > fifth(me, me)) cure(b, me);
      break;
    case H_PRIO: {
      if (p.w[3] == 2) b.prio[me] += 2;
      const SkillDef* s = chosen(b, me); if (p.v[0] && s && s->cat != ATTR) b.prio[me] += (int)type_mul(s->type, P(b, opp(me)).type);
    } break;
    case H_PRE:
      if (p.v[0] && my_atk(b, me)) pp_add_all(b, me, 2);
      if (b.cx.atk == opp(me)) {                                              // 次免在对手使用技能时就获得，能挡当次控场
        const int ty = b.cx.cat + 1;
        if (p.w[0]) { if (p.w[0] == ty) count_fx(b, me, E_IMM_ST_N, 1); else p.w[1] = 1; }
        p.w[0] = (i16)ty;
      }
      break;
    case H_ONHIT: if (p.v[0] && my_atk(b, me)) { p.v[0] = 0; p.w[2] = 1; } break;
    case H_UP: if (p.w[2] && my_atk(b, me)) dmg_up(b, 80); break;
    case H_CAP: if (p.w[3] == 1 && foe_atk(b, me) && !b.cx.ign_cap) b.cx.dmg = lock(b.cx.eff, b.cx.dmg, false); break;
    case H_XDMG: if (p.w[3] == 1 && b.xd.tgt == me && b.xd.kind == K_TYPED) b.xd.amt = lock(b.xd.eff, b.xd.amt, true); break;   // 属性直接伤害也锁
    case H_HURT: if (p.w[4] && b.hu.kind == K_TYPED) { p.w[4] = 0; heal_frac(b, me, 1, 2); } break;
    case H_BATTLE_END: if (p.w[1]) { p.w[1] = 0; dust_gain(b, me); } break;
  }
}
}  // namespace seer

// ═════════════════ 圣地卡修斯 ═════════════════
namespace seer {
// 此前走中文条目解释器，“护盾消失时……同时使对手随机2个技能PP归零”被拆成无条件执行（实战 我方 PP 被清而对方护盾完好）
SOULMARK(870, hooks({H_APPEAR, H_PRIO, H_ST_TRY, H_SHIELD_LOST}), sm_870) {
  switch (h) {
    case H_APPEAR: add_shield(b, me, p.hpmax / 2); break;
    case H_PRIO: if (has_shield(b, me)) if (const SkillDef* s = chosen(b, me); s && s->cat != ATTR) b.prio[me]++; break;
    case H_ST_TRY: if (b.st.tgt == me && b.turn == b.s[me].in_turn) b.st.immune = 1; break;   // 登场当回合免疫异常
    case H_SHIELD_LOST: dispel(b, me, opp(me)); clear_up(b, me, opp(me)); pp_zero_rand(b, me, opp(me), 2); break;
  }
}
}
