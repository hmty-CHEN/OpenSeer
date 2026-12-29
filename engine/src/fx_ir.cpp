// 没有手写实现的魂印和技能效果：tools/soul_ir.py 把中文原文拆成条目（时机、条件、动作、数值），这里照条目执行。
// 目的是让少见精灵大体像样，不求逐句精确；看不懂的句子标成 UNKNOWN，不执行也不猜。有手写实现的编号一律以手写为准。
#include "seer.h"
namespace seer {
namespace {
#include "../gen/ir.inc"
enum Trig { T_ALWAYS, T_ROUND_START, T_BATTLE_END, T_USE_ATK, T_USE_ATTR, T_USE_ANY, T_HURT, T_APPEAR, T_FOE_ATTR, T_CRIT, T_KILL, T_ROUND_END, T_FOE_ANY, T_LETHAL, T_UP_LOST, T_FOE_ENTER, T_DEFEATED };
struct R { i16 trig, c1, p1, c2, p2, act, a, b, dur, pct, ref, step, top, lim; };    // 与 soul_ir.py 的列一致
static_assert(sizeof(R) == IRW * 2);
inline const R& row(int i) { return reinterpret_cast<const R&>(IRROW[i]); }
constexpr int X_MOD = 5900, X_PEND = 5970, MOD0 = 64, UNKNOWN = 127, N_MOD = 44;
std::vector<std::pair<int, int>> EU_AT;                                              // 参数位置 → 条目区间（没实现的技能效果）

int bits(u64 m) { return __builtin_popcountll(m); }
int n_stage(const Pet& p, int sg) { int n = 0; for (int i = 0; i < 6; i++) n += p.stage[i] * sg > 0; return n; }
int skill_cat(B& b, int me) { const SkillDef* s = chosen(b, me); return s ? s->cat : -1; }

int cond(B& b, int me, int c, int v) {                                               // 0 不满足；其余为倍数（“每处于 1 种…”）
  const int o = opp(me); const Pet &p = P(b, me), &q = P(b, o); const bool mine = b.cx.on && b.cx.atk == me;
  switch (c) {
    case C_NONE: return 1; case C_UP: return has_up(b, me); case C_NOUP: return !has_up(b, me); case C_FOE_UP: return has_up(b, o); case C_FOE_NOUP: return !has_up(b, o);
    case C_DOWN: return has_down(b, me); case C_NODOWN: return !has_down(b, me); case C_FOE_DOWN: return has_down(b, o); case C_FOE_NODOWN: return !has_down(b, o);
    case C_ST: return any_st(b, me); case C_NOST: return !any_st(b, me); case C_FOE_ST: return any_st(b, o); case C_FOE_NOST: return !any_st(b, o);
    case C_FOE_STID: return has_st(b, o, v); case C_STID: return has_st(b, me, v); case C_FOE_NOSTID: return !has_st(b, o, v); case C_NOSTID: return !has_st(b, me, v);
    case C_HP_GT: return p.hp > q.hp; case C_HP_LT: return p.hp < q.hp; case C_HP_ABOVE: return hp_above(b, me, v, 100); case C_HP_BELOW: return hp_below(b, me, v, 100);
    case C_FULL: return full_hp(b, me); case C_NOFULL: return !full_hp(b, me); case C_FOE_FULL: return full_hp(b, o); case C_FOE_NOFULL: return !full_hp(b, o);
    case C_FOE_ABOVE: return hp_above(b, o, v, 100); case C_FOE_BELOW: return hp_below(b, o, v, 100);
    case C_FIRST: return b.first == me; case C_SECOND: return b.first == o;
    case C_DEALT_GE: return (mine ? b.cx.dealt : b.s[me].atk_dealt) >= v; case C_DEALT_LT: return (mine ? b.cx.dealt : b.s[me].atk_dealt) < v;
    case C_TAKEN_GE: return b.s[me].atk_taken >= v; case C_TAKEN_LT: return b.s[me].atk_taken < v;
    case C_TAKEN_FR: return b.s[me].atk_taken > (i32)p.hpmax * v / 100; case C_DEALT_FR: return b.s[me].atk_dealt > (i32)q.hpmax * v / 100;
    case C_CONSEC_ATK: return b.s[me].last_cat >= 0 && b.s[me].last_cat != ATTR && skill_cat(b, me) != ATTR; case C_CONSEC_ATTR: return b.s[me].last_cat == ATTR && skill_cat(b, me) == ATTR;
    case C_FRESH: return p.fresh != 0; case C_NOT_HURT: return b.s[me].atk_taken == 0; case C_WAS_HURT: return b.s[me].atk_taken > 0;
    case C_FOE_MALE: return gender(b, o) == 1; case C_FOE_FEMALE: return gender(b, o) == 2; case C_HIT_CRIT: return mine && b.cx.crit; case C_NO_CRIT: return mine && !b.cx.crit;
    case C_FOE_FX: return has_round_fx(b, o); case C_FOE_NOFX: return !has_round_fx(b, o); case C_HAS_FX: return has_round_fx(b, me); case C_NO_FX: return !has_round_fx(b, me);
    case C_SHIELD: return has_shield(b, me); case C_NOSHIELD: return !has_shield(b, me); case C_COVERED: return has_cover(b, me); case C_NOCOVER: return !has_cover(b, me);
    case C_KILLED: return b.s[me].killed || q.hp <= 0; case C_NOKILL: return !b.s[me].killed && q.hp > 0;
    case C_USED_ATK: { const int k = skill_cat(b, me); return k >= 0 && k != ATTR; } case C_USED_ATTR: return skill_cat(b, me) == ATTR;
    case C_FOE_USED_ATK: { const int k = skill_cat(b, o); return k >= 0 && k != ATTR; } case C_FOE_USED_ATTR: return skill_cat(b, o) == ATTR;
    case C_MISSED: return mine && !b.cx.hit; case C_HIT: return mine && b.cx.hit; case C_WEAKTO: return type_mul(q.type, p.type) > 1; case C_STRONGTO: return type_mul(p.type, q.type) > 1;
    case C_N_FOE_ST: return bits(q.stmask & (ST_CTRL | ST_WEAK)); case C_N_ST: return bits(p.stmask & (ST_CTRL | ST_WEAK)); case C_N_UP: return n_stage(p, 1); case C_N_DOWN: return n_stage(p, -1); case C_N_FOE_UP: return n_stage(q, 1); case C_N_FOE_DOWN: return n_stage(q, -1);
  }
  return 0;                                                                          // UNKNOWN 等：不执行
}

// ───── 持续修正：在哪些时点起作用 ─────
u64 mod_hooks(int m) {
  switch (m) {
    case M_DMG_UP: case M_FOE_DMG_UP: return bit(H_UP); case M_POW_ADD: case M_MUST_CRIT: case M_CRIT_ADD: case M_NO_CRITTED: case M_IGN_DEF: return bit(H_POWER); case M_DMG_DOWN: return bit(H_DOWN); case M_FLAT_DOWN: return bit(H_FLAT);
    case M_IMM_ATK: case M_IMM_LOW: case M_CONVERT: return bit(H_BLOCK); case M_PINK_DOWN: return bit(H_PINK_IN); case M_PINK_UP: return bit(H_PINK_OUT); case M_PRIO: case M_PRIO_ATK: case M_PRIO_ATTR: case M_FOE_PRIO: return bit(H_PRIO);
    case M_MUST_HIT: case M_IGN_IMM: case M_IGN_UP: case M_IGN_COVER: case M_NO_PP: return bit(H_PRE); case M_DODGE: return bit(H_HIT); case M_IMM_DROP: case M_REFL_DROP: return bit(H_DROP_TRY); case M_IMM_ST: case M_REFL_ST: case M_IMM_STID: return bit(H_ST_TRY);
    case M_FOE_NO_HEAL: case M_HEAL_UP: return bit(H_HEAL_IN); case M_FOE_ATTR_OFF: case M_FOE_ATK_OFF: return bit(H_VALID); case M_FOE_NO_SWITCH: case M_FOE_NO_ATTR: case M_FOE_NO_ATK: return bit(H_MASK); case M_IMM_FIX: case M_IMM_PCT: return bit(H_PINK_IMM);
    case M_KEEP_FX: return bit(H_DISPEL_TRY); case M_KEEP_UP: return bit(H_UPLOSS_TRY); case M_FIRST_MOVE: return bit(H_FIRST);
  }
  return 0;
}
bool mod(B& b, int me, int m, int x, int y) {                                 // 返回是否用上了（次数类据此消耗）
  const int o = opp(me); const bool mine = b.cx.on && b.cx.atk == me, theirs = b.cx.on && b.cx.def == me;
  switch (m) {
    case M_DMG_UP: case M_FOE_DMG_UP: if (!my_atk(b, me)) return false; b.cx.up += x; return true;
    case M_POW_ADD: if (!my_atk(b, me)) return false; b.cx.power = (i16)std::min(2000, b.cx.power + x + b.cx.power * y / 100); return true;
    case M_MUST_CRIT: if (!my_atk(b, me)) return false; b.cx.must_crit = 1; return true; case M_CRIT_ADD: if (!my_atk(b, me)) return false; b.cx.crit_add = (i16)(b.cx.crit_add + x); return true;
    case M_NO_CRITTED: if (!foe_atk(b, me)) return false; b.cx.no_crit = 1; return true; case M_IGN_DEF: if (!my_atk(b, me)) return false; b.cx.def_cut = (i16)(b.cx.def_cut + x); return true;
    case M_DMG_DOWN: if (!foe_atk(b, me)) return false; b.cx.down += x; return true; case M_FLAT_DOWN: if (!foe_atk(b, me)) return false; b.cx.dmg = std::max(0, b.cx.dmg - x); return true;
    case M_IMM_ATK: return foe_atk(b, me) && imm_attack(b); case M_IMM_LOW: if (!foe_atk(b, me) || b.cx.dmg >= x) return false; block_dmg(b); return true;
    case M_CONVERT: { if (!foe_atk(b, me) || b.cx.dmg <= 0) return false; const i32 d = b.cx.dmg; if (!imm_attack(b)) return false; heal(b, me, d); return true; }
    case M_PINK_DOWN: if (b.pk.tgt != me) return false; b.pk.amt -= b.pk.amt * std::min(100, x) / 100; return true; case M_PINK_UP: if (b.pk.src != me || b.pk.tgt == me) return false; b.pk.amt += b.pk.amt * x / 100; return true;
    case M_PRIO: b.prio[me] = (i16)(b.prio[me] + x); return true; case M_PRIO_ATK: { const int k = skill_cat(b, me); if (k < 0 || k == ATTR) return false; b.prio[me] = (i16)(b.prio[me] + x); return true; }
    case M_PRIO_ATTR: if (skill_cat(b, me) != ATTR) return false; b.prio[me] = (i16)(b.prio[me] + x); return true; case M_FOE_PRIO: b.prio[o] = (i16)(b.prio[o] - x); return true;
    case M_MUST_HIT: if (!mine) return false; b.cx.must_hit = 1; return true; case M_IGN_IMM: if (!mine) return false; b.cx.ign_imm = 1; return true; case M_IGN_UP: if (!mine) return false; b.ign_up[o] = 63; return true;
    case M_IGN_COVER: if (!mine) return false; b.cx.ign_shield = 1; return true; case M_NO_PP: if (!mine) return false; b.cx.no_pp = 1; return true;
    case M_DODGE: if (!theirs || !chance(b, x)) return false; b.cx.dodge = 1; return true;
    case M_IMM_DROP: case M_REFL_DROP: case M_KEEP_FX: case M_KEEP_UP: b.deny = 1; return true;
    case M_IMM_ST: b.st.immune = 1; return true; case M_REFL_ST: b.st.reflect = 1; return true; case M_IMM_STID: if (b.st.id != x) return false; b.st.immune = 1; return true;
    case M_FOE_NO_HEAL: if (b.hl_tgt != o) return false; b.heal_block = 1; return true; case M_HEAL_UP: if (b.hl_tgt != me) return false; heal_more(b, x); return true;
    case M_FOE_ATTR_OFF: if (!theirs || b.cx.cat != ATTR) return false; b.cx.fx_off = 1; return true; case M_FOE_ATK_OFF: if (!foe_atk(b, me)) return false; b.cx.invalid = 1; return true;
    case M_FOE_NO_SWITCH: if (b.ev == o) b.mk_lock[o] = 1; return false;
    case M_FOE_NO_ATTR: case M_FOE_NO_ATK: if (b.ev == o) for (int i = 0; i < 5; i++) if (const int k = P(b, o).sk[i]; k && (SK[k].cat == ATTR) == (m == M_FOE_NO_ATTR)) b.mk_seal[o] |= (u8)(1 << i); return false;
    case M_IMM_FIX: if (b.pk.kind != K_FIX) return false; b.pk.immune = 1; return true; case M_IMM_PCT: if (b.pk.kind != K_PCT) return false; b.pk.immune = 1; return true;
    case M_FIRST_MOVE: if (!b.s[me].chose) return false; must_first(b, me, 4); return true;
  }
  return false;
}
bool on_foe(int m) { return m == M_FOE_PRIO || m == M_FOE_NO_HEAL || m == M_FOE_ATTR_OFF || m == M_FOE_ATK_OFF || m == M_FOE_NO_SWITCH || m == M_FOE_NO_ATTR || m == M_FOE_NO_ATK || m == M_FOE_DMG_UP; }
bool reactive(int m) { return m == M_DMG_DOWN || m == M_FLAT_DOWN || m == M_IMM_ATK || m == M_IMM_LOW || m == M_CONVERT || m == M_DODGE || m == M_NO_CRITTED || on_foe(m); }

thread_local i32 g_last;                                // “等量”“翻倍”：上一条实际造成、恢复的量
i32 seals(B& b, int o, int cat, int n) {                                            // 随机 n 个某类技能 PP 归零
  int l[5], k = 0; for (int i = 0; i < 5; i++) if (const int s = P(b, o).sk[i]; s && P(b, o).pp[i] > 0 && (SK[s].cat == ATTR) == (cat == ATTR)) l[k++] = i;
  int d = 0; while (k > 0 && n-- > 0) { const int j = rnd(b, k); d += pp_zero(b, opp(o), o, l[j]); l[j] = l[--k]; } return d;
}
i32 base_of(B& b, int me, int k) {
  const Pet& p = P(b, me);
  switch (k) { case 5: return 0; case 6: return p.hpmax; case 7: return panel_val(b, me, 1) + panel_val(b, me, 3); case 8: return panel_val(b, me, 0) + panel_val(b, me, 2); case 9: return p.hp; case 10: return p.hpmax - p.hp; }
  return k < 5 ? panel_val(b, me, k) : 0;
}
// 立即生效的动作。返回是否成功（“未触发则…”“触发则…”看它）
bool act(B& b, int me, const R& r, int k, int add) {
  const int o = opp(me), x = r.a, y = r.b; i32 v = 0; const i32 n = (x + add) * k; Pet& p = P(b, me); const bool dead = P(b, o).hp <= 0;
  switch (r.act) {
    case A_FIX: v = dead ? 0 : fix_dmg(b, me, o, n); break; case A_PCT: v = dead ? 0 : pct_max(b, me, o, x * k, y); break; case A_TRUE_: v = dead ? 0 : true_dmg(b, me, o, n); break;
    case A_TRUE_F: v = dead ? 0 : true_dmg(b, me, o, frac(b, o, x * k, y)); break; case A_FIX_F: v = dead ? 0 : fix_dmg(b, me, o, frac(b, o, x * k, y)); break;
    case A_HEAL: v = heal(b, me, n); break; case A_HEAL_F: v = heal_frac(b, me, x * k, y); break; case A_HEAL_LOST: v = heal(b, me, (i32)(p.hpmax - p.hp) * x / std::max(1, y)); break;
    case A_DRAIN: v = dead ? 0 : drain_fix(b, me, n); break; case A_DRAIN_F: v = dead ? 0 : drain_pct(b, me, x * k, y); break;
    case A_INFLICT: return !dead && inflict(b, me, o, x, 100, y) == INF_OK; case A_INFLICT_RAND: return !dead && rand_st(b, me, x) != 0;
    case A_CLEAR_UP: return clear_up(b, me, o) > 0; case A_REV_UP: return reverse_up(b, me, o) > 0; case A_STEAL_UP: return steal_up(b, me, o) > 0; case A_DISPEL: return dispel(b, me, o) > 0;
    case A_PP_SUB: return pp_sub_all(b, o, x) > 0; case A_PP_ZERO: return pp_zero_rand(b, me, o, x) > 0; case A_PP_ZERO_ATK: return seals(b, o, PHY, x) > 0; case A_PP_ZERO_ATTR: return seals(b, o, ATTR, x) > 0; case A_PP_ADD: pp_add_all(b, me, x); return true;
    case A_BOOST: return x < 6 && boost(b, me, x, y * k) > 0; case A_BOOST_ALL: return boost_all(b, me, x * k) > 0; case A_DROP: return x < 6 && drop(b, me, o, x, y * k) > 0; case A_DROP_ALL: return drop_all(b, me, o, x * k) > 0;
    case A_BOOST_RAND: case A_DROP_RAND: case A_STEAL_RAND: { int l[6] = {0, 1, 2, 3, 4, 5}, m = 6, d = 0; for (int i = 0; i < x && m > 0; i++) { const int j = rnd(b, m), s = l[j]; l[j] = l[--m]; if (r.act == A_BOOST_RAND) d += boost(b, me, s, y); else if (drop(b, me, o, s, y)) { d++; if (r.act == A_STEAL_RAND) boost(b, me, s, y); } } return d > 0; }
    case A_CLEAR_DOWN: return clear_down(b, me) > 0; case A_REV_DOWN: return reverse_down(b, me) > 0; case A_CURE: return cure(b, me) > 0; case A_COPY_UP: { int d = 0; for (int i = 0; i < 6; i++) if (P(b, o).stage[i] > 0) d += boost(b, me, i, P(b, o).stage[i]); return d > 0; }
    case A_SHIELD: shield_same(b, me, y ? (i32)p.hpmax * x / 100 : n, b.s[me].cover); return true; case A_COVER: shield_same(b, me, b.s[me].shield, y ? (i32)p.hpmax * x / 100 : n); return true;
    case A_HPMAX: add_hpmax(b, me, x); hp_add(b, me, x); return true; case A_CLEAR_SH: { const bool had = b.s[o].shield > 0; clear_shield(b, o); return had; } case A_CLEAR_COVER: { const bool had = b.s[o].cover > 0; b.s[o].cover = 0; return had; }
    case A_FIX_STAT: v = dead ? 0 : fix_dmg(b, me, o, base_of(b, me, x) * y / 100); break; case A_PCT_STAT: v = dead ? 0 : pct_dmg(b, me, o, base_of(b, me, x) * y / 100); break;
    case A_FIX_DEALT: v = dead ? 0 : fix_dmg(b, me, o, b.s[me].atk_dealt * (x + add) / 100); break; case A_PCT_DEALT: v = dead ? 0 : pct_dmg(b, me, o, b.s[me].atk_dealt * (x + add) / 100); break; case A_HEAL_DEALT: v = heal(b, me, b.s[me].atk_dealt * (x + add) / 100); break;
    case A_REFLECT: { if (dead) return false; const i32 d = (foe_atk(b, me) ? b.cx.dealt : b.s[me].atk_taken) * (x + add) / 100; if (d <= 0) return false; TR("    [%d] 反弹伤害 %d", me, d); v = y == 2 ? true_dmg(b, me, o, d) : y == 1 ? pct_dmg(b, me, o, d) : fix_dmg(b, me, o, d); break; }
    case A_SEAL_ATTR: seal_attr(b, o, x); return true; case A_SEAL_ATK: seal_atk(b, o, x); return true; case A_SEAL_ANY: seal_any(b, o, x); return true;
    case A_SAME_FIX: v = dead || g_last <= 0 ? 0 : fix_dmg(b, me, o, g_last); break; case A_SAME_PCT: v = dead || g_last <= 0 ? 0 : pct_dmg(b, me, o, g_last); break; case A_SAME_TRUE: v = dead || g_last <= 0 ? 0 : true_dmg(b, me, o, g_last); break; case A_SAME_HEAL: v = g_last > 0 ? heal(b, me, g_last) : 0; break;
    case A_SELF_PCT: return cost_hp(b, me, frac(b, me, x, y)) > 0; case A_SELF_FIX: return cost_hp(b, me, x) > 0;
    case A_BENCH_HURT: { int d = 0; for (int i = 0; i < b.s[o].n; i++) if (i != b.s[o].act && alive(b.s[o].pet[i])) d += bench_fix(b, me, o, i, x) > 0; return d > 0; } case A_BENCH_HEAL: for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act && alive(b.s[me].pet[i])) heal_bench(b, me, i, y ? (i32)b.s[me].pet[i].hpmax * x / y : x); return true;
    default: return false;
  }
  if (v > 0) g_last = v;
  return v > 0;
}

// 条目的时机对不对得上这个时点
bool when(B& b, int me, int t, int h) {
  const bool mine = b.cx.on && b.cx.atk == me, theirs = b.cx.on && b.cx.def == me;
  switch (t) {
    case T_ROUND_START: return h == H_ROUND_START; case T_BATTLE_END: return h == H_BATTLE_END; case T_ROUND_END: return h == H_NEW_END; case T_APPEAR: return h == H_APPEAR; case T_KILL: return h == H_KILL; case T_DEFEATED: return h == H_DEFEATED; case T_LETHAL: return h == H_LETHAL; case T_UP_LOST: return h == H_UP_LOST; case T_FOE_ENTER: return h == H_OPP_ENTER;
    case T_ALWAYS: case T_USE_ATK: return h == H_AFTER && mine && b.cx.cat != ATTR; case T_USE_ATTR: return h == H_AFTER && mine && b.cx.cat == ATTR; case T_USE_ANY: return h == H_AFTER && mine; case T_CRIT: return h == H_AFTER && mine && b.cx.crit;
    case T_HURT: return h == H_AFTER && theirs && b.cx.cat != ATTR && b.cx.hit; case T_FOE_ATTR: return h == H_AFTER && theirs && b.cx.cat == ATTR; case T_FOE_ANY: return h == H_AFTER && theirs;
  }
  return false;
}
bool direct(const R& r) { return r.act >= MOD0 && r.dur == 0 && (r.trig == T_ALWAYS || r.trig == T_USE_ATK || r.trig == T_USE_ATTR || r.trig == T_USE_ANY || r.trig == T_CRIT || r.trig == T_HURT || r.trig == T_FOE_ATTR || r.trig == T_FOE_ANY); }   // 不挂效果，到点直接算
bool side_ok(B& b, int me, int t) {                                                 // 直接算的修正：按时机筛掉不相干的一方和技能类别
  const bool on = b.cx.on, mine = on && b.cx.atk == me, theirs = on && b.cx.def == me;
  switch (t) { case T_USE_ATK: case T_CRIT: return !on || (mine && b.cx.cat != ATTR); case T_USE_ATTR: return on && mine && b.cx.cat == ATTR; case T_USE_ANY: return !on || mine; case T_HURT: return theirs && b.cx.cat != ATTR; case T_FOE_ATTR: return theirs && b.cx.cat == ATTR; case T_FOE_ANY: return theirs; }
  return true;
}
void hang(B& b, int me, int i, const R& r, int k, int add) {                       // 挂成持续效果：修正本身，或到时再执行的动作
  const bool m = r.act >= MOD0; const int e = m ? X_MOD + r.act - MOD0 : X_PEND, key = i + 1, d = r.dur, x = std::clamp((r.a + add) * k, -30000, 30000); const std::initializer_list<int> a = {x, r.b, r.act};
  const bool foe = m && on_foe(r.act - MOD0);
  if (d > 40) count_fx(b, me, e, d - 40, a, key);
  else if (d > 20) { if (foe) bind_next(b, me, e, d - 20, a, key); else next_fx(b, me, e, d - 20, a, key); }
  else if (d <= 1) { Timed& t = turns_fx(b, me, e, 1, a, key); t.turns = 1; plain(t); }
  else if (foe) bind_fx(b, me, e, d, a, key); else if (m && reactive(r.act - MOD0)) react_fx(b, me, e, d, a, key); else turns_fx(b, me, e, d, a, key);
}
// 依次执行一段条目。sm=魂印（次数、递增记在精灵身上），否则是技能效果
void run(B& b, int me, Pet* p, int lo, int n, int h, bool skill) {
  g_last = 0; i8 res[64]; const int m = std::min(n, 64); int nl = 0, ns = 0;                     // res：-1 没轮到，0 没成功，1 成功
  for (int i = 0; i < m; i++) {
    const R& r = row(lo + i); res[i] = -1; const int il = r.lim || r.act == A_REVIVE || r.act == A_KEEP_HP ? nl++ : -1, is = r.step ? ns++ : -1;
    if (r.act == UNKNOWN || r.act == A_NONE) continue;
    if (!skill && direct(r)) {
      if (!(mod_hooks(r.act - MOD0) >> h & 1) || !side_ok(b, me, r.trig)) continue;
      const int k = cond(b, me, r.c1, r.p1) * cond(b, me, r.c2, r.p2); if (k && chance(b, r.pct)) mod(b, me, r.act - MOD0, r.a * k, r.b);
      continue;
    }
    if (r.act == A_REVIVE || r.act == A_KEEP_HP) { if (h != (r.act == A_REVIVE ? H_DEATH : H_LETHAL) || skill) continue; } else if (!(skill ? r.trig == T_USE_ANY || r.trig == T_USE_ATK || r.trig == T_USE_ATTR || r.trig == T_ALWAYS : when(b, me, r.trig, h))) { if (skill) { hang(b, me, lo + i, r, 1, 0); res[i] = 1; } continue; }
    int k = 1;
    if (r.c1 == C_ELSE || r.c1 == C_THEN) { const int q = r.ref - 0; if (q < 0 || q >= i || res[q] < 0 || res[q] != (r.c1 == C_THEN)) continue; k = cond(b, me, r.c2, r.p2); }
    else k = cond(b, me, r.c1, r.p1) * cond(b, me, r.c2, r.p2);
    if (!k) continue;
    const int cap = r.lim ? r.lim : 1; if (il >= 0 && p && (il >= 6 || p->v[il] >= cap)) continue;
    int add = 0; if (is >= 0 && p && is < 4) { add = std::min<int>(r.step * p->w[is], std::max(0, r.top - r.a)); p->w[is] = (i16)std::min(p->w[is] + 1, 1000); }
    if (!chance(b, r.pct)) { res[i] = 0; continue; }
    if (r.act == A_REVIVE) { revive(b, me, r.b ? std::max(1, frac(b, me, r.a, r.b)) : r.a, true); res[i] = 1; }
    else if (r.act == A_KEEP_HP) { b.le.keep = (i16)std::max<int>(b.le.keep, r.a); res[i] = 1; }
    else if (r.act == A_AGAIN) { const int q = r.ref >= 0 ? r.ref : i - 1; if (q >= 0 && q < i && res[q] == 1) { const R& s = row(lo + q); if (s.act >= MOD0) hang(b, me, lo + i, R{s.trig, 0, 0, 0, 0, s.act, s.a, s.b, s.dur, 100, -1, 0, 0, 0}, 1, 0); else act(b, me, s, 1, 0); } res[i] = 1; }
    else if (r.act >= MOD0) {
      if (skill && r.dur == 0) { if (r.act - MOD0 == M_DMG_UP) b.cx.up0 += r.a * k; else mod(b, me, r.act - MOD0, r.a * k, r.b); } else hang(b, me, lo + i, r, k, add);
      res[i] = 1;
    } else if (r.dur > 0 && !(r.dur == 1 && r.trig != T_ROUND_START)) { hang(b, me, lo + i, r, k, add); res[i] = 1; }
    else res[i] = act(b, me, r, k, add);
    if (il >= 0 && p && res[i] == 1) p->v[il]++;
  }
}
void ir_sm(B& b, int me, Pet& p, int h) { const auto [lo, n] = SMIR[p.sm]; run(b, me, &p, lo, n, h, false); }
void ir_mod(B& b, int me, Timed& t, int) { if (mod(b, me, t.a[2] - MOD0, t.a[0], t.a[1]) && t.cnt > 0) use_cnt(b, me, t); }
void ir_pend(B& b, int me, Timed& t, int h) {                                       // “下回合攻击附加…”“n 回合内每回合…”：到时执行原条目
  const R& r = row(t.key - 1); const int tr = r.trig == T_ROUND_START || r.trig == T_BATTLE_END || r.trig == T_ROUND_END || r.trig == T_HURT || r.trig == T_FOE_ATTR || r.trig == T_FOE_ANY ? (r.dur > 1 ? r.trig : (int)T_USE_ANY) : (int)T_USE_ANY;
  if (!when(b, me, tr, h) || (tr == T_USE_ANY && !b.cx.hit)) return;
  R s = r; s.a = t.a[0]; g_last = 0; act(b, me, s, 1, 0); if (t.cnt > 0) use_cnt(b, me, t);
}
void ir_use(B& b, int me, const i16* a, int n) {
  const std::pair<int, int> q = n > 0 ? EU_AT[(size_t)(a - ARG)] : std::pair<int, int>{0, 0}; if (q.second) run(b, me, nullptr, q.first, q.second, H_N, true);
}
u64 trig_hook(int t) { switch (t) { case T_ROUND_START: return bit(H_ROUND_START); case T_BATTLE_END: return bit(H_BATTLE_END); case T_ROUND_END: return bit(H_NEW_END); case T_APPEAR: return bit(H_APPEAR); case T_KILL: return bit(H_KILL); case T_DEFEATED: return bit(H_DEFEATED); case T_LETHAL: return bit(H_LETHAL); case T_UP_LOST: return bit(H_UP_LOST); case T_FOE_ENTER: return bit(H_OPP_ENTER); } return bit(H_AFTER); }
}  // namespace

int ir_slots(int sm, int& steps) {                                                   // 用了几个次数槽（v）、递增槽（w）；没走条目的返回 0
  steps = 0; if (sm <= 0 || sm >= NSM || SM[sm].fn != ir_sm) return 0;
  int l = 0; for (int i = 0; i < SMIR[sm].second; i++) { const R& r = row(SMIR[sm].first + i); l += r.lim || r.act == A_REVIVE || r.act == A_KEEP_HP; steps += r.step != 0; }
  steps = std::min(steps, 4); return std::min(l, 6);
}
bool ir_sm_used(int sm) { return sm > 0 && sm < NSM && SM[sm].fn == ir_sm; }
void ir_init() {
  static const bool ok = [] {
    for (int s = 1; s < NSM; s++) {
      if (SM[s].fn || !SMIR[s].second) continue;
      u64 m = 0; for (int i = 0; i < SMIR[s].second; i++) { const R& r = row(SMIR[s].first + i); if (r.act == UNKNOWN || r.act == A_NONE) continue; m |= r.act == A_REVIVE ? bit(H_DEATH) : r.act == A_KEEP_HP ? bit(H_LETHAL) : direct(r) ? mod_hooks(r.act - MOD0) : trig_hook(r.trig); }
      if (m) SM[s] = {ir_sm, m, 0, m & (bit(H_DEFEATED))};
    }
    for (int k = 0; k < N_MOD; k++) if (const u64 m = mod_hooks(k)) EFF[X_MOD + k] = {nullptr, nullptr, nullptr, 0, ir_mod, m};
    EFF[X_PEND] = {nullptr, nullptr, nullptr, 0, ir_pend, hooks({H_AFTER, H_ROUND_START, H_BATTLE_END, H_NEW_END})};
    size_t top = 1; for (const auto& e : EUIR) top = std::max<size_t>(top, (size_t)e.off + 1); EU_AT.assign(top, {0, 0});
    for (const auto& e : EUIR) if (!EFF[e.eid].use && !EFF[e.eid].on && !EFF[e.eid].uh && !EFF[e.eid].miss) EU_AT[(size_t)e.off] = {e.lo, e.n};
    for (const auto& e : EUIR) if (!EFF[e.eid].use && !EFF[e.eid].on && !EFF[e.eid].uh && !EFF[e.eid].miss) EFF[e.eid].use = ir_use;
    return true;
  }();
  (void)ok;
}
}  // namespace seer
