// 第4批 A：觉醒形态的专属技能效果（柯尔霍德、莱茵哈特、圣光莫妮卡、芳馨·茉蕊儿、洪荒·列奥尼达、格劳恩斯）和格劳恩斯觉醒魂印 2093。
// 自定义编号 4800～4899。近似和未做到的内容见 docs/近似/a4.md。
#include "seer.h"
namespace seer {
namespace {
// ───── 别的文件里的编号（按原样重定义） ─────
enum : int {
  E_MOON = 4302,       // 没夜之月（fx_adv.cpp X_MOON；持有者=被附加方，turns=回合数）
  E_GU = 4301,         // 留魂之蛊（fx_adv.cpp X_GU；持有者=被种方，a0=只数，a1=本回合已触发）
  E_QIONGHUA = 4304,   // 琼华之庇（fx_adv.cpp X_QIONGHUA；who=精灵下标，a0=道数）
  E_ZHOUBIAN = 4540,   // 宙变之殢（fx_b2.cpp X_ZHOUBIAN；持有者=被附加方，cnt=层数，a0=对手本次出战的回合）
};
// ───── 本文件编号 ─────
enum : int {
  X_2504_USED = 4800,   // 2504 本次在场已失效（标记）
  X_SHIELD_SOAK = 4801, // 1626：记录当回合护盾承受的伤害
  X_1909 = 4802,        // 1909：回合结束后再次触发
  X_PP_NEXT = 4803,     // 2432：下只精灵出战时恢复 PP
  X_NOHARM = 4804,      // 2426：对方无法造成伤害、附加异常
  X_COVER = 4805,       // 2122：护罩消失监视
  X_UP_2396 = 4806,     // 2396：攻击伤害额外提升累积
  X_JIGUI = 4807,       // 2401：旧日之晷触发阈值降低
  X_JIU_NEXT = 4808,    // 九劫之痕（给下只精灵）
  X_BAI_NEXT = 4809,    // 百炼之炎（给下只精灵）
  X_FOE_ATTR = 4810,    // 2093：下 2 次属性技能先制-2 且无法附加异常
  X_ATK_ASH = 4811,     // 2093：下 2 次攻击技能先制+2 且使用后焚烬
  X_2481 = 4812,        // 2481：下次击败对手时
  X_2481_ENTER = 4813,  // 2481：对手下只精灵出战时
};
constexpr int SM_MIRROR = 2150, SM_GU = 1985, SM_LAW = 2072, SM_CORE = 1825, SM_GUI = 2051, SM_GRAUNS = 2093;
inline bool sm_is(B& b, int me, int sm) { return P(b, me).sm == sm; }
inline int popcnt(u64 m) { return __builtin_popcountll(m); }
inline bool mine(B& b, int me) { return b.cx.on && b.cx.atk == me; }
// 提升层数（自定义上限）
void layer_add(i16& v, int n, int cap) { v = (i16)std::min(cap, v + n); }

// ───── 异常回合数 -1：最多减到 1 回合；只剩 1 回合的不算触发成功（cv53263223） ─────
bool st_dec(B& b, int me) {
  Pet& p = P(b, me); if (p.hp <= 0 || !p.stmask || find_fx(b, me, E_ZHOUBIAN)) return false;   // 宙变之殢：回合数不会减少
  bool ok = false;
  for (u64 m = p.stmask; m; m &= m - 1) if (const int i = __builtin_ctzll(m); p.status[i] > 1) { p.status[i]--; ok = true; }
  return ok;
}
// 没夜之月：叠加回合数，最多 5 回合。新挂的当回合末照常扣 1，不多给（2026-12-28 实战 、等 10 多次）
void moon_add(B& b, int side, int n) {
  Timed* c = find_fx(b, side, E_MOON);
  add_fx(b, side, E_MOON, std::min(5, n + (c ? c->turns : 0)), -1, TF_MARK);                 // 绑定对手在场那只，下场或阵亡即清（2026-12-28 实战印记计数）
}
// 宙变之殢：与 fx_b2.cpp 的 zhoubian_add 一致
void zhoubian_add(B& b, int me, int n) {
  const int o = opp(me); if (P(b, o).hp <= 0) return;
  Timed* t = find_fx(b, o, E_ZHOUBIAN);
  const int since = sm_is(b, me, SM_GUI) ? (P(b, me).v[1] ? P(b, me).v[1] : 1) : b.turn;
  add_fx(b, o, E_ZHOUBIAN, -1, std::min(5, (t ? t->cnt : 0) + n), 0, {since});
}
// side 方是否处于“属性技能无效”的效果中（列出的是已实现的各类封属效果）
int attr_seal_kinds(B& b, int side) {
  int k = 0;
  for (int id : {int(BK_SEAL_ATTR), int(BK_SEAL_ANY), 4501, 4529, 4706}) k += find_fx(b, side, id) != nullptr;   // 挂在被封方
  for (int i = 0; i < b.s[side].nfx; i++) if (const Timed& t = b.s[side].fx[i]; t.eid == 4717 && t.a[0] == 1) { k++; break; }
  for (int id : {int(E_SEAL_ATTR_T), 4425, 1622, 914, 4163, 4215, 4221, 4613, 695, 5421, 5422, 5518, 2364, int(BK_FOE_SEAL_ANY), int(MK_RUNE)}) k += find_fx(b, opp(side), id) != nullptr;   // 挂在施加方；不论次数类还是概率类、触没触发都算（cv43019588）
  if (const Timed* t = find_fx(b, opp(side), 690); t && t->a[0]) k++;                    // 能力提升消失后才开始封
  return k + has_st(b, side, S_DAZE);                                                       // 5422=墨影星魂的封属；5518=崩溃；5454=符文咒印；失神也算
}
int n_gone(B& b) { int k = 0; for (const Side& s : b.s) for (int i = 0; i < s.n; i++) k += s.pet[i].gone; return k; }

// ───── 九劫之痕 / 百炼之炎 ─────
// 把 me 身上的弱化类异常改为雷解（九劫），或把对手身上的附属类异常改为烧伤（百炼）
constexpr u64 ST_ADDON = ST_ATTACH & ~bit(S_RESIST);                       // 异常抵抗不是“异常状态”效果
bool to_leijie(B& b, int me, int st) {
  if (!(ST_WEAK >> st & 1) || !has_st(b, me, st)) return false;
  cure(b, me, bit(st)); put_st(b, me, S_LEIJIE, 3); return true;
}
bool to_burn(B& b, int me, int st) {                                        // me=持有百炼之炎的一方
  const int o = opp(me);
  if (!(ST_ADDON >> st & 1) || !has_st(b, o, st)) return false;
  cure(b, o, bit(st)); put_st(b, o, S_BURN, 3); return true;
}
}  // namespace
bool is_attr_sealed(B& b, int side) { return attr_seal_kinds(b, side) > 0; }            // 供其他文件使用
int attr_seals(B& b, int side) { return attr_seal_kinds(b, side); }

// ═════════════════ 柯尔霍德·觉醒 ═════════════════
FX_USE(2579) {                                                              // [回合数, 概率1, 异常1, 概率2, 异常2]
  const int o = opp(me);
  const bool self = st_dec(b, me), foe = st_dec(b, o);
  if (self) inflict(b, me, o, a[2], a[1]);
  if (foe) inflict(b, me, o, a[4], a[3]);
  if (!self && !foe) moon_add(b, o, 1 + (sm_is(b, me, SM_MIRROR) ? P(b, me).v[0] : 0));
}
FX_USE(871) { next_fx(b, me, 871, a[0], {a[1]}); }
FX_ON(871, H_FLOOR) { if (my_atk(b, me)) b.cx.floor = std::max<i32>(b.cx.floor, t.a[0]); }
void take_opposing_moons(B& b, int me);  // fx_e1，血月、寒月
FX_USE(2578) {
  take_opposing_moons(b, me);
  const int o = opp(me);
  if (Timed* t = find_fx(b, o, E_MOON)) { const int n = t->turns; del_fx(b, o, *t); cure(b, o, bit(S_YANMEI)); moon_add(b, me, n); }
}
FX_WHILE(2504, H_SPEED, H_AFTER) {
  if (h == H_SPEED) { if (!find_fx(b, me, X_2504_USED)) prio_off(b, opp(me)); }
  else if (mine(b, me) && b.cx.hit) mark_fx(b, me, X_2504_USED);
}
FX_USE(2001) {                                                              // [概率, 异常, 回合]
  const int o = opp(me); if (!has_up(b, o)) return;
  dispel(b, me, o); inflict(b, me, o, a[1], a[0], a[2]);
}
// [魇昧, 冰封, 0]。绑定对手的在场精灵，断回合清不掉；只认冰封自然结束（解除、转移不算）；体力归 0 不算秒杀（cv53263223）
FX_USE(2577) { const int o = opp(me); if (has_st(b, o, a[0])) add_fx(b, o, 2577, 5 + late_use(b, me), -1, TF_LOCK, {a[1]}); }
FX_ON(2577, H_ST_END) { if (b.st.tgt == me && b.st.id == t.a[0]) hp_zero(b, opp(me), me); }
FX_USE(2590) {                                                              // [吸取百分比, 每面镜增加]
  const int pct = a[0] + a[1] * (sm_is(b, me, SM_MIRROR) ? P(b, me).v[0] : 0);
  drain_pct(b, me, pct, 100); b.cx.v[0] = (i16)pct;
}
FX_WHILE(2590, H_UP) { if (mine(b, me) && fx_ok(b)) dmg_up(b, b.cx.v[0]); }

// ═════════════════ 混沌地王莱茵哈特·觉醒 ═════════════════
FX_USE(2319) {                                                              // [双防百分比, 每只蛊增加]
  const int o = opp(me); Timed* g = find_fx(b, o, E_GU);
  const int pct = a[0] + a[1] * (g ? g->a[0] : 0);
  pct_dmg(b, me, o, (panel_val(b, me, DEF) + panel_val(b, me, SPD)) * pct / 100);
  if (!b.pk_miss() || !sm_is(b, me, SM_GU)) return;
  Pet& p = P(b, me); layer_add(p.v[0], 1, 4);
  if (P(b, o).hp <= 0 || !p.v[0]) return;
  if (Timed* t = find_fx(b, o, E_GU)) t->a[0] = (i16)std::min(4, t->a[0] + p.v[0]); else mark_fx(b, o, E_GU, TF_KEEP, {std::min<int>(4, p.v[0]), 0});
}
// 1626：本技能选定时开始记录当回合护盾承受的攻击伤害
FX_WHILE(1626, H_PRIO) { add_fx(b, me, X_SHIELD_SOAK, -1, -1, TF_ONCE, {0}); }
FX_ON(4801, H_AFTER) { if (foe_atk(b, me) && b.cx.hit) t.a[0] = (i16)std::min<i32>(30000, t.a[0] + std::max<i32>(0, b.cx.dmg - b.cx.dealt)); }
FX_USE(1626) {                                                              // [百分比]
  const Timed* t = find_fx(b, me, X_SHIELD_SOAK);
  if (!acted_first(b, me) && t && t->a[0] > 0) pct_dmg(b, me, opp(me), t->a[0] * a[0] / 100);
}
FX_USE(2318) {
  const int s = b.s[me].shield; if (s <= 0) return;
  b.sh_merge = 0; clear_shield(b, me, true);                                 // “以此法消耗的护盾视为被击破”
  const i32 burst = b.sh_merge; b.sh_merge = -1;                             // 击破粉和消盾粉视为一段（作者 2026-06-23、09-07）
  pct_dmg(b, me, opp(me), s + 40 * (s / 400) + burst);
}

// ═════════════════ 圣光莫妮卡·觉醒 ═════════════════
FX_USE(1485) {                                                              // [概率, 异常, 概率, 异常]
  const int o = opp(me);                                                   // 对手没有能力提升时整条不执行，也不算“未触发”（万籁悦性 41 次一次空定都没挂上）；“若未满足或未触发则”才包括条件不满足（1245）
  if (has_up(b, o) && inflict(b, me, o, a[1], a[0]) != INF_OK) inflict(b, me, o, a[3], a[2]);
}
FX_USE(2429) { const int o = opp(me); if (has_round_fx(b, o)) for (int k = 0; k < a[0] && k < 5; k++) pp_zero(b, me, o, k); }
FX_USE(2428) {
  if (!sm_is(b, me, SM_LAW)) return;
  const Side& s = b.s[me]; int q = 0;
  for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == E_QIONGHUA && s.fx[i].who >= 0 && alive(s.pet[s.fx[i].who])) q += s.fx[i].a[0];
  Pet& p = P(b, me); if (p.w[0] < q) layer_add(p.w[0], q, 5);
}
FX_USE(1558) { next_fx(b, me, 1558, a[0], {a[1]}); }
FX_ON(1558, H_UP) { if (my_atk(b, me) && b.cx.crit) b.cx.up += t.a[0]; }
FX_USE(2380) { count_fx(b, me, 2380, a[0]); }
// “致命一击视为命中”：只有出手前就能确定必定致命时，才能强制命中
FX_ON(2380, H_PRE, H_VALID, H_AFTER) {
  if (!my_atk(b, me)) return;
  if (h == H_PRE) {
    const Timed* x = find_fx(b, me, 58); const Timed* y = find_fx(b, me, 681);
    t.a[0] = b.cx.must_crit || b.cx.crit16 >= 16 || (x && !(x->fl & TF_DELAY)) || (y && !(y->fl & TF_DELAY));
    if (t.a[0]) {
      b.cx.must_hit = b.cx.must_crit = 1;
      const int c = t.cnt, will = t.a[0];                                    // 挪到效果表末尾，使 H_VALID 晚于己方身上的封技能效果
      del_fx(b, me, t); add_fx(b, me, 2380, -1, c, 0, {will});
    }
  } else if (h == H_VALID) { if (t.a[0]) b.force_hit(); }
  else if (b.cx.hit && b.cx.crit) use_cnt(b, me, t);
}
// 消耗一半宁界之律：消耗量向下取整；满 5 道时道数不再变化（glossary、cv46976002）
static void law_half(Pet& p) { if (p.w[0] < 5) p.w[0] = (i16)(p.w[0] - p.w[0] / 2); }
FX_USE(2427) {
  if (!sm_is(b, me, SM_LAW)) return;
  Pet& p = P(b, me); law_half(p);
  if (p.w[0] > 0) react_fx(b, me, BK_ATTR_FX_OFF, p.w[0], {}, 2427);
}
// 令体力“等于”最大体力的 n%：不是恢复（不受禁疗影响），没有公共操作，直接写 hp
static void hp_set(B& b, int me, int pct) {
  Pet& p = P(b, me); const int v = frac(b, me, pct, 100);
  if (p.hp > 0 && p.hp < v) { TR("    [%d] 体力变为 %d/%d", me, v, p.hpmax); p.hp = (i16)v; }
}
FX_USE(1909) {                                                              // [百分比, 阈值]
  const bool again = hp_above(b, me, a[1], 100);
  hp_set(b, me, a[0]);
  if (again) add_fx(b, me, X_1909, -1, -1, TF_ONCE, {a[0]});
}
FX_ON(4802, H_TURN_END) { hp_set(b, me, t.a[0]); }
FX_WHILE(2425, H_UP) {                                                      // [基础, 每几个, PP 上限, 每份提升]
  if (!mine(b, me) || !fx_ok(b)) return;
  int k = 0; for (int s = 0; s < 2; s++) { const Pet& p = P(b, s); for (int i = 0; i < 5; i++) k += p.sk[i] && p.pp[i] <= a[2]; }
  dmg_up(b, a[0] + a[3] * (k / std::max<int>(1, a[1])));
}
FX_WHILE(2432, H_AFTER) {                                                   // [每几次, PP]
  if (!mine(b, me) || !fx_ok(b) || b.cx.dealt <= 0) return;
  const Timed* t = find_fx(b, me, X_PP_NEXT);
  add_fx(b, me, X_PP_NEXT, -1, -1, TF_SIDE, {std::min(99, (t ? t->a[0] : 0) + a[1])});
}
FX_ON(4803, H_ENTER) {                                                      // 随机恢复，每次 1 点（cv46976002）
  int n = t.a[0]; del_fx(b, me, t);
  for (; n > 0; n--) {
    const Pet& p = P(b, me); int c[5], k = 0; for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] < p.ppmax[i]) c[k++] = i;
    if (!k) return;
    pp_add(b, me, c[k > 1 ? rnd(b, k) : 0], 1);
  }
}
FX_USE(2426) { kill_fx(b, me, 2426); }
FX_ON(2426, H_KILL) {
  if (!sm_is(b, me, SM_LAW)) return;
  Pet& p = P(b, me); law_half(p);
  if (p.w[0] > 0) add_fx(b, opp(me), X_NOHARM, p.w[0], -1, TF_SIDE);          // 绑定对方，对方换精灵也继承
}
FX_ON(4804, H_BLOCK, H_PINK_OUT, H_ST_OUT) {                                // 持有者=无法造成伤害的一方
  if (h == H_BLOCK) { if (my_atk(b, me)) block_dmg(b); }
  else if (h == H_PINK_OUT) { if (b.pk.src == me && b.pk.tgt != me) b.pk.barred = 1; }
  else if (b.st.src == me && b.st.tgt != me) b.st.pct = -1;
}

// ═════════════════ 芳馨·茉蕊儿·觉醒 ═════════════════
FX_USE(2122) {                                                              // [护罩点数, PP]
  const int own = cover_same(b, me, X_COVER, a[0]);
  if (b.s[me].cover > 0) add_fx(b, me, X_COVER, -1, -1, 0, {a[1]}).a[6] = (i16)own;
}
// 内核没有“护罩消失”时点：在各结算点检查
FX_ON(4805, H_PHASE, H_HURT, H_AFTER, H_USE_END, H_ACT_END, H_BATTLE_END, H_NEW_END, H_TURN_END, H_ROUND_START) {
  if (b.s[me].cover > 0) return;
  const int n = t.a[0]; del_fx(b, me, t); pp_add_all(b, me, n);
}
FX_USE(1726) {                                                              // [回合, 先制, 全属性]
  const int o = opp(me);
  if (!has_up(b, o)) drop_all(b, me, o, a[2]);
  else if (steal_up(b, me, o)) next_fx(b, me, BK_FOE_PRIO, a[0], {a[1]}, 1726);
}
FX_USE(2124) { if (chance(b, a[0] * (has_up(b, me) || has_down(b, opp(me)) ? 2 : 1))) dmg_up(b, 100); }
FX_USE(939) { if (!acted_first(b, me)) { const int v = frac(b, me, 1, a[0]); pct_dmg(b, me, opp(me), v); heal(b, me, v); } }
FX_USE(2123) {                                                              // [几分之一]
  const int o = opp(me);
  const bool gone = dispel(b, me, o) > 0;
  bool ok = gone && inflict(b, me, o, S_INFECT) == INF_OK;
  if (gone && sm_is(b, me, SM_CORE)) {
    static const u8 L[] = {S_POISON, S_SLEEP, S_PARASITE}; int tried = 0;
    for (int k = 0; k < P(b, me).v[0]; k++)
      for (int i = 0; i < 3; i++) if (!(tried >> i & 1) && !has_st(b, o, L[i])) { tried |= 1 << i; ok |= inflict(b, me, o, L[i]) == INF_OK; break; }
  }   // 感染被免疫、但后面的异常附上了，就不再吸取
  if (gone && !ok) drain_pct(b, me, 1, a[0]);
}

// ═════════════════ 洪荒·列奥尼达·觉醒 ═════════════════
FX_WHILE(2020, H_PRIO) { if (any_st(b, me)) b.prio[me] += 3; }
FX_USE(2398) {                                                              // [全属性, 几分之一]
  boost_all(b, me, a[0]);
  if (!any_st(b, me)) { zhoubian_add(b, me, 1); return; }
  const Side& s = b.s[me];
  if (s.prev >= 0 && s.prev != s.act) heal_bench(b, me, s.prev, s.pet[s.prev].hpmax / std::max<int>(1, a[1]));
}
FX_USE(2399) {
  const int o = opp(me); if (!attr_seal_kinds(b, me) && !attr_seal_kinds(b, o)) { if (!any_st(b, o)) zhoubian_add(b, me, 1); return; }
  if (has_st(b, o, S_WEAK)) put_st(b, o, S_WEAK, 1 + (sm_is(b, me, SM_GUI) ? P(b, me).v[0] : 0));
  if (!any_st(b, o)) zhoubian_add(b, me, 1);
}
FX_USE(2401) {
  if (sm_is(b, me, SM_GUI)) add_fx(b, me, X_JIGUI, -1, -1, TF_KEEP);
  if (const int n = n_gone(b)) drain_pct(b, me, n, 10);
}
FX_WHILE(2401, H_UP) { if (mine(b, me) && fx_ok(b)) b.cx.up += 30 * n_gone(b); }
FX_ON(4807, H_ROUND_START) {                                                // 在魂印 2051 的回满判定之后，按降低后的阈值补判
  const int n = n_gone(b); Pet& p = P(b, me); if (!n || p.sm != SM_GUI) return;
  int lost = 0; for (int i = 0; i < 5; i++) lost += p.ppmax[i] - p.pp[i];
  if (lost >= 12 - n && p.w[5] < p.v[0]) { p.w[5]++; p.w[4]++; heal(b, me, p.hpmax); pp_add_all(b, me, 99); }
}
FX_USE(2400) { kill_fx(b, me, 2400); }
FX_ON(2400, H_NOT_KILL) { if (sm_is(b, me, SM_GUI) || sm_is(b, me, 1356)) P(b, me).w[0] = 0; }    // 魂印 1356、2051 的 w[0]=上次使用技能类型+1
FX_WHILE(2396, H_USE_END) {
  if (!mine(b, me) || !fx_ok(b)) return;
  const Timed* t = find_fx(b, me, X_UP_2396);
  add_fx(b, me, X_UP_2396, -1, -1, 0, {std::min(120, (t ? t->a[0] : 0) + 30)});
}
FX_ON(4806, H_UP) { if (my_atk(b, me)) dmg_up(b, t.a[0]); }
FX_USE(2397) { kill_fx(b, me, 2397); }
FX_ON(2397, H_KILL) {
  const int o = opp(me); Timed* z = find_fx(b, o, E_ZHOUBIAN); if (!z) return;
  const int n = z->cnt; del_fx(b, o, *z);
  static const u8 STAR[] = {S_XINGCI, S_XINGZHE, S_XINGSHU};
  for (int k = 0; k < n && k < 3; k++) inflict(b, me, me, STAR[k]);
}

// ═════════════════ 格劳恩斯·觉醒 ═════════════════
FX_USE(2478) { if (P(b, me).hp < P(b, opp(me)).hp) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1229) { if (P(b, me).hp > P(b, opp(me)).hp) pct_dmg(b, me, opp(me), P(b, me).hp / std::max<int>(1, a[0])); }
FX_USE(2482) { for (int k = cure(b, me); k > 0; k--) heal(b, me, frac(b, me, a[1], 100)); }
FX_USE(2479) { add_fx(b, opp(me), 2479, a[0] + late_use(b, me), -1, 0, {a[1]}); }   // 绑定对手（cv49785949）
FX_ON(2479, H_SPEED) { const Pet& q = P(b, me); if ((i32)q.hp * 100 < (i32)q.hpmax * t.a[0]) prio_off(b, me); }
FX_WHILE(2484, H_PRIO) { b.prio[me] += popcnt(P(b, opp(me)).stmask); }
FX_USE(2485) {                                                              // [异常1, 异常2]
  const int o = opp(me); if (b.s[o].shield <= 0 || !has_cover(b, o)) return;
  clear_shield(b, o); clear_cover(b, o);
  inflict(b, me, o, a[0]); inflict(b, me, o, a[1]);
}
FX_WHILE(2486, H_UP) { if (mine(b, me) && fx_ok(b)) dmg_up(b, a[1] * (popcnt(P(b, opp(me)).stmask) / std::max<int>(1, a[0]))); }
FX_USE(2483) { const int k = popcnt(P(b, opp(me)).stmask) / std::max<int>(1, a[0]); if (k) pct_max(b, me, opp(me), k * a[1], 100); }
FX_USE(2480) { if (!any_st(b, opp(me))) pp_add_all(b, me, a[0]); }
// 九劫之痕、百炼之炎层数存在魂印 2093 的 p.v[0]、p.v[1]
FX_USE(2487) { kill_fx(b, me, 2487); }
FX_ON(2487, H_NOT_KILL) {
  if (!sm_is(b, me, SM_GRAUNS)) return;
  Pet& p = P(b, me); p.v[0] = p.v[1] = (i16)((p.v[0] + p.v[1]) / 2);   // 向下取整：总共 1 层时两边都清空（cv49785949）
}
FX_USE(2481) { mark_fx(b, me, X_2481, TF_KEEP); }
FX_ON(4812, H_KILL) {
  del_fx(b, me, t);
  if (!sm_is(b, me, SM_GRAUNS)) return;
  const int n = std::min(P(b, me).v[0], P(b, me).v[1]);
  if (n > 0) add_fx(b, opp(me), X_2481_ENTER, -1, -1, TF_SIDE, {n});
}
FX_ON(4813, H_ENTER) {                                                      // 持有者=新出战的一方
  const int n = t.a[0], src = opp(me); del_fx(b, me, t);
  static const u8 L[] = {S_BIND, S_PARA, S_ASH}; int tried = 0;
  for (int k = 0; k < n; k++) {
    for (int i = 0; i < 3; i++) if (!(tried >> i & 1) && !has_st(b, me, L[i])) { tried |= 1 << i; inflict(b, src, me, L[i]); break; }
    drain_pct(b, src, 1, 10);
  }
}
// 下只精灵的九劫之痕 / 百炼之炎（a0 防止互相转化时递归）
FX_ON(4808, H_ST_TRY, H_ST_IN, H_NEW_END) {
  if (h == H_ST_TRY) { if (b.st.id == S_PARA) b.st.immune = 1; return; }
  if (t.a[0]) return;
  t.a[0] = 1;
  if (h == H_ST_IN) { if (b.st.tgt == me && to_leijie(b, me, b.st.id)) t.a[1] = 1; }
  else {
    for (int i = 0; i < N_STATUS; i++) if (to_leijie(b, me, i)) t.a[1] = 1;
    if (t.a[1]) { put_st(b, me, S_LEIJIE, 3); t.a[1] = 0; }
  }
  t.a[0] = 0;
}
FX_ON(4809, H_ST_TRY, H_ST_IN, H_NEW_END) {
  if (h == H_ST_TRY) { if (b.st.id == S_ASH) b.st.immune = 1; return; }
  if (t.a[0]) return;
  t.a[0] = 1;
  if (h == H_ST_IN) { if (b.st.tgt == opp(me) && to_burn(b, me, b.st.id)) t.a[1] = 1; }
  else {
    for (int i = 0; i < N_STATUS; i++) if (to_burn(b, me, i)) t.a[1] = 1;
    if (t.a[1]) { put_st(b, opp(me), S_BURN, 3); t.a[1] = 0; }
  }
  t.a[0] = 0;
}
FX_ON(4810, H_PRIO, H_ST_OUT, H_USE_END) {                                  // 持有者=被限制方
  if (h == H_PRIO) { const SkillDef* s = chosen(b, me); if (s && s->cat == ATTR) b.prio[me] -= 2; return; }
  if (!mine(b, me) || b.cx.cat != ATTR) return;
  if (h == H_ST_OUT) { if (b.st.src == me && b.st.tgt != me) b.st.pct = -1; }
  else use_cnt(b, me, t);
}
FX_ON(4811, H_PRIO, H_USE_END) {
  if (h == H_PRIO) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.prio[me] += 2; return; }
  if (!mine(b, me) || b.cx.cat == ATTR) return;
  use_cnt(b, me, t); inflict(b, me, opp(me), S_ASH);
}

// ───── 觉醒魂印 2093 ─────
// 给自己挂雷解也走自身的免疫/反弹：自己开着弹控时雷解会弹给对手，算“未触发”（cv49785949）
static bool leijie_self(B& b, int me) {
  const auto sv = b.st; bool ok = false; const int o = opp(me);
  b.st = {(i8)me, (i8)me, (i8)S_LEIJIE, 3, 100, 0, 0}; fire1(b, H_ST_TRY, me);
  if (b.st.reflect) {
    b.st = {(i8)me, (i8)o, (i8)S_LEIJIE, (i8)rnd(b, 1, 3), 100, 0, 0}; fire1(b, H_ST_TRY, o);
    if (!b.st.immune && !b.st.reflect) put_st(b, o, S_LEIJIE, b.st.turns);
  } else if (!b.st.immune) { put_st(b, me, S_LEIJIE, 3); ok = has_st(b, me, S_LEIJIE); }
  b.st = sv; return ok;
}
// p.v：0 九劫之痕 1 百炼之炎（最高 3 层）  p.w：0 本回合开始时体力高于对手  1 位1=本回合有异常转成雷解 位2=有异常转成烧伤  2 转化中（防递归）
SOULMARK(2093, hooks({H_ROUND_START, H_PRIO, H_PRE, H_BATTLE_END, H_NEW_END, H_TURN_END, H_ST_TRY, H_ST_IN, H_LEAVE}), sm_2093) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = p.hp > P(b, o).hp; break;
    case H_PRIO: if (const SkillDef* s = chosen(b, me); p.w[0] && s && s->cat != ATTR) b.prio[me] += 1; break;
    case H_PRE:
      if (!p.w[0] || !my_atk(b, me)) break;
      if (leijie_self(b, me)) layer_add(p.v[0], 1, 3);
      else inflict(b, me, o, S_ASH, 100, 3);
      break;
    case H_BATTLE_END:
      if (p.hp >= P(b, o).hp || P(b, o).hp <= 0) break;
      if (inflict(b, me, o, S_PARA, 100, 3) == INF_OK) inflict(b, me, o, S_BURN, 100, 3);
      else layer_add(p.v[1], 1, 3);
      break;
    case H_ST_TRY: if ((b.st.id == S_PARA && p.v[0] > 0) || (b.st.id == S_ASH && p.v[1] > 0)) b.st.immune = 1; break;
    case H_ST_IN: {
      if (p.w[2]) break;
      p.w[2] = 1; const int id = b.st.id;
      if (b.st.tgt == me && p.v[0] > 0) { if (to_leijie(b, me, id)) p.w[1] |= 1; }
      else if (b.st.tgt == o && p.v[1] > 0) { if (to_burn(b, me, id)) p.w[1] |= 2; }
      p.w[2] = 0;
    } break;
    case H_NEW_END:                                                          // 先转化异常，再扣减回合数（cv49785949）
      p.w[2] = 1;
      if (p.v[0] > 0) { for (int i = 0; i < N_STATUS; i++) if (to_leijie(b, me, i)) p.w[1] |= 1; if (p.w[1] & 1) put_st(b, me, S_LEIJIE, 3); }
      if (p.v[1] > 0) { for (int i = 0; i < N_STATUS; i++) if (to_burn(b, me, i)) p.w[1] |= 2; if (p.w[1] & 2) put_st(b, o, S_BURN, 3); }
      p.w[1] = p.w[2] = 0;
      break;
    case H_TURN_END:
      if (any_st(b, me) || any_st(b, o)) heal_frac(b, me, 1, 3);
      if (P(b, o).hp <= 0) break;
      if (!has_st(b, me, S_LEIJIE) && p.hp > P(b, o).hp) count_fx(b, o, X_FOE_ATTR, 2);
      if (!has_st(b, o, S_BURN) && p.hp < P(b, o).hp) count_fx(b, me, X_ATK_ASH, 2);
      break;
    case H_LEAVE: {
      const int n = std::min(p.v[0], p.v[1]); p.v[0] = p.v[1] = (i16)n;
      if (n > 0) { add_fx(b, me, X_JIU_NEXT, n, -1, TF_SIDE); add_fx(b, me, X_BAI_NEXT, n, -1, TF_SIDE); }
    } break;
  }
}
}  // namespace seer
