// 第3批 B：杰特洛、星光·鲁斯王、上古魔尊·库贝萨、赤胆游龙·赵云、闪光皮神、灵巢之主·索杰德尔、环·源、乌拉诺斯、
// 琉梦、梦天睡神·修普诺斯、不灭战魂·盖亚、霞冠·星礼。近似和未做到的内容见 docs/近似/b3.md。
#include "seer.h"
namespace seer {
namespace {
// ───── 自定义编号 4700～4799 ─────
enum : int {
  X_CUT_ONCE = 4700,    // 下 n 次受到的攻击伤害额外减少 a0%（1794）
  X_FLAT_FOE = 4701,    // 1717：持有者造成的攻击伤害减少 a0 点
  X_CAP_FOE = 4702,     // 1897：持有者造成的攻击伤害不超过 a0 点
  X_HEALCUT = 4703,     // 1897：持有者体力恢复效果减少 a0%
  X_MISS_T = 4704,      // 950：对手攻击技能 MISS
  X_XINGHUO = 4705,     // 星火之灼（具名标记，施加者不在本批）
  X_XINGHAI = 4706,     // 星海之浸
  X_1400W = 4707,       // 1400 的监视器
  X_PRIO_DOWN = 4708,   // 持有者自身先制 -a0
  X_PRIO_WAIT = 4709,   // 934：对手下只出场精灵先制 -
  X_NOATK_T = 4710,     // 1867：持有者受到的攻击伤害归零（本回合）
  X_CRIT_SIDE = 4711,   // 933：己方下 n 次攻击必定致命
  X_1719UP = 4712,      // 1719：下 n 回合攻击伤害提升
  X_1779 = 4713,        // 对手下 n 次换人时吸取
  X_LEAVE_IMM = 4714,   // 索杰德尔：免疫上只精灵下场时的异常
  X_2006 = 4715,        // 免疫下 1 次对手攻击，成功则对手全属性+1
  X_2108 = 4716,        // 下次攻击威力/先制
  X_BENGHUAI = 4717,    // 源式崩坏（绑定对方）：a0=0 攻击技能无效 1 属性技能无效
  X_EXEC_IMM = 4732,    // 环·源执行者给的同类伤害免疫：a0 位掩码
  X_BUWU = 4718,        // 不武（绑定己方）：a0 分数 a1 待结算
  X_NOACT = 4719,       // 持有者无法行动
  X_HURT2BODY = 4720,   // 1043：受到的攻击伤害转化为体力
  X_REFLECT = 4721,     // 864：反弹受到伤害的 1/a0
  X_NEXT_UP = 4722,     // 1179：下 n 次攻击伤害额外 +a0%
  X_PEND = 4723,        // 乌拉诺斯：己方下只出战精灵获得 a0(位 1 血契 2 血盾)
  X_XUEQI = 4724,       // 神王血契
  X_XUEDUN = 4725,      // 神王血盾
  X_67 = 4726,          // 对手下次出战精灵最大体力减少 1/a0
  X_2305USED = 4727,    // 琉梦第五第一条已生效（挂在 0 号方，双方共用）
  X_FLOWER = 4728,      // 希望之花/希望：a0 成长 a1 危机感 a2 状态(0 花 1 希望 2 摧毁) a3 希望本回合已触发 a4 本方精灵被秒杀
  X_DRAGON_IMM = 4729,  // 龙胆：免疫异常
  X_1776 = 4730,        // 对手攻击技能无法造成伤害且命中效果失效
  X_SHARED_IMM = 4731,  // 928 积木的 key（索杰德尔命起魂落相等）
};

// ───── 小工具 ─────
int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
constexpr int TY_GRASS = 1, TY_SAMSARA = 224;
inline bool late(B& b, int me) { return b.cx.on && b.stepno == 1 && b.acting == me; }   // 本回合后出手时附加
inline bool restrains(B& b, int x, int y) { return type_mul(P(b, x).type, P(b, y).type) > 1.f; }   // x 为 y 的天敌
inline bool sm_is(B& b, int me, int sm) { return P(b, me).sm == sm; }

// ───── 命起、魂落（索杰德尔）p.v[0]=命起相对 2 的增减 ─────
inline int mingqi(const Pet& p) { return 2 + p.v[0]; }
inline void set_mingqi(Pet& p, int n) { p.v[0] = (i16)(std::clamp(n, 0, 4) - 2); }

// ───── 执行者（环·源）p.v[0]=架数 v[1]=已加的能力值 v[2]=下次可补充的回合 v[3]=补充次数 ─────
void exec_sync(Pet& p) {                                     // 能力值没有公共操作，直接改面板
  const int want = 8 * p.v[0], d = want - p.v[1];
  if (d) { for (int i = 0; i < 5; i++) p.st[i] = (i16)std::max(1, p.st[i] + d); p.v[1] = (i16)want; }
}

// ───── 琉梦 ─────
const i16 KILL_SM[] = {127, 206, 208, 247, 248, 249, 519, 705, 708, 731, 744, 863, 951, 961, 1166, 1333, 1388, 1450, 1901, 1940, 1973, 1975, 1987, 2142, 2144};   // 魂印描述含“秒杀/瞬杀”（不含琉梦 1972）
bool mentions_kill(const Pet& p) {
  if ((p.trait & 255) == TR_KILL) return true;
  for (i16 s : KILL_SM) if (p.sm == s) return true;
  return false;
}
inline int curse_layers(const Pet& p) { return p.sm == 1972 ? p.v[6] : 0; }

// ───── 龙胆（赵云）p.v[0]=层数 ─────
void dragon_gain(B& b, int me) { Pet& p = P(b, me); p.v[0] = (i16)std::min(7, p.v[0] + 1); p.w[2] = 1; TR("    [%d] 龙胆 %d 层", me, p.v[0]); }

// ───── 不武 ─────
int buwu(B& b, int side) { Timed* t = find_fx(b, side, X_BUWU); return t ? t->a[0] : 0; }
void buwu_add(B& b, int side, int d) {
  Timed* t = find_fx(b, side, X_BUWU);
  if (!t) { if (d > 0) add_fx(b, side, X_BUWU, -1, -1, TF_SIDE, {std::min(d, 4), 1}); return; }
  t->a[0] = (i16)std::clamp(t->a[0] + d, 0, 4); if (d > 0) t->a[1] = 1;
}

// ───── 乌拉诺斯 血契/血盾 ─────
void grant_king(B& b, int me, int bits, int speed = 0) {
  if (bits & 1) add_fx(b, me, X_XUEQI, 3, -1, 0, {b.turn, speed * 70 / 100});
  if (bits & 2) add_fx(b, me, X_XUEDUN, -1, -1, 0, {b.turn, (i16)rnd(b, 25, 50)});
}
}  // namespace

// ═════════════════ 通用：自定义持续效果 ═════════════════
FX_ON(4700, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) { dmg_cut(b, t.a[0]); use_cnt(b, me, t); } }
FX_ON(4701, H_FLAT) { if (my_atk(b, me)) b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]); }
FX_ON(4702, H_CAP) { if (my_atk(b, me)) dmg_cap(b, t.a[0]); }
FX_ON(4703, H_HEAL_IN) { if (b.hl_tgt == me) heal_less(b, t.a[0]); }
FX_ON(4704, H_HIT) { if (foe_atk(b, me)) b.cx.dodge = 1; }
FX_ON(4708, H_PRIO) { b.prio[me] -= t.a[0]; }
FX_ON(4710, H_BLOCK) { if (foe_atk(b, me)) block_dmg(b); }
FX_ON(4719, H_PHASE) { if (b.acting == me) b.no_act = 1; }
FX_ON(4730, H_PRE, H_BLOCK) { if (!foe_atk(b, me)) return; if (h == H_PRE) b.cx.fx_off = 1; else block_dmg(b); }

// ═════════════════ 杰特洛 ═════════════════
FX_USE(1398) { if (clear_up(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) inflict(b, me, opp(me), a[3], a[2]); }
FX_USE(1747) { if (dispel(b, me, opp(me))) count_fx(b, me, E_IMM_ST_N, a[0]); }
FX_USE(99) { inflict(b, me, opp(me), S_CONFUSE, a[0]); }
FX_USE(1140) { react_fx(b, me, 1140, a[0], {a[1]}); }
FX_ON(1140, H_PRE) { if (foe_atk(b, me)) inflict(b, me, opp(me), t.a[0]); }
// “若对手使用属性技能则……”是挂在对手在场精灵身上的回合类效果（2505 增益列表 721）：施加者换下仍在，对手换下或被消回合类效果才没有；触发一次即移除
FX_USE(1717) { bind_fx(b, me, 1717, a[0], {a[1], a[2]}); }
FX_ON(1717, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) { const int n = t.a[0], v = t.a[1]; del_fx(b, me, t); add_fx(b, opp(me), X_FLAT_FOE, n, -1, TF_DELAY, {v}); } }
FX_USE(1284) { if (acted_first(b, me)) react_fx(b, me, E_SEAL_ATTR_T, a[0]); }
FX_USE(1083) { if (!acted_first(b, me)) dispel(b, me, opp(me)); }
FX_MISS(1794) { if (b.cx.invalid || b.cx.dodge) { heal_frac(b, me, 1, a[0]); count_fx(b, me, X_CUT_ONCE, a[1], {a[2]}); } }
FX_WHILE(1243, H_PRIO) { if (has_down(b, opp(me))) b.prio[me] += 1; }
FX_WHILE(1439, H_UP) { if (fx_ok(b) && has_down(b, opp(me))) b.cx.up += a[0]; }
FX_USE(1772) { fix_dmg(b, me, opp(me), sum_down(b, opp(me)) * a[0]); }

SOULMARK(1905, hooks({H_ROUND_START, H_PRIO, H_UP, H_CUT, H_BATTLE_END}), sm_1905) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      const Pet& q = P(b, o); int fail = 0;
      const auto v = [&](int i, int k) { return panel_val(b, i, k); };      // 比的是面板值：不算能力等级，体力按上限（实战 41 个回合逐一核对，含等级的读法有 20 多个对不上）
      const bool c1 = p.hpmax + v(me, SPEED) < q.hpmax + v(o, SPEED);
      if (!c1 || !(drop(b, me, o, SPEED, 1) + drop(b, me, o, ACC, 1))) fail++;
      const bool c2 = v(me, ATK) + v(me, SPA) < v(o, ATK) + v(o, SPA);
      if (!c2 || !(drop(b, me, o, ATK, 1) + drop(b, me, o, SPA, 1))) fail++;
      const bool c3 = v(me, DEF) + v(me, SPD) < v(o, DEF) + v(o, SPD);
      if (!c3 || !(drop(b, me, o, DEF, 1) + drop(b, me, o, SPD, 1))) fail++;
      p.w[0] = (i16)fail; p.w[1] = b.turn;
      if (fail >= 3) { dispel(b, me, o); if (b.s[o].in_turn != b.turn) for (int i = 0; i < 5; i++)     /* 对手这回合刚换上来时没有吸到 PP：、 */ { const int d = pp_sub(b, o, i, 1); if (d) pp_add(b, me, i, d); } }
    } break;
    case H_PRIO: if (p.w[1] == b.turn && p.w[0] >= 2) b.prio[me] += p.w[0]; break;
    case H_UP: if (my_atk(b, me) && restrains(b, o, me)) b.cx.dmg = (i32)(b.cx.dmg * std::min(2.f, type_mul(P(b, o).type, p.type))); break;
    case H_CUT: if (foe_atk(b, me) && restrains(b, me, o)) dmg_div(b, std::min(2.f, type_mul(p.type, P(b, o).type))); break;   // “伤害除以 m”不被“无视伤害减少”无视
    case H_BATTLE_END: if (p.w[1] == b.turn) for (int i = 0; i < p.w[0]; i++) heal_frac(b, me, 1, 5); break;
  }
}

// ═════════════════ 星光·鲁斯王 ═════════════════
FX_USE(1897) {
  const int o = opp(me), turns = a[0] + late(b, me);
  if (has_up(b, o)) { if (clear_up(b, me, o)) add_fx(b, o, X_CAP_FOE, turns, -1, 0, {a[1]}); }
  else add_fx(b, o, X_HEALCUT, a[2] + late(b, me), -1, 0, {a[3]});
}
FX_USE(1166) { if (clear_down(b, me)) next_fx(b, me, BK_PRIO, a[0], {a[1]}, 1166); }
FX_USE(937) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) bind_next(b, me, BK_FOE_PRIO, a[2], {a[3]}, 937); }
FX_WHILE(1172, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[1], a[2]); } }
FX_USE(1172) {                                                             // a[3]=概率，a[4..9]=六项提升量
  const int hits = b.cx.hits;
  for (int k = 0; k < hits; k++) if (chance(b, a[3])) for (int i = 0; i < 6 && 4 + i < n; i++) if (a[4 + i]) boost(b, me, i, a[4 + i]);
}
FX_USE(950) { if (dispel(b, me, opp(me))) bind_fx(b, me, X_MISS_T, a[0]); }
FX_WHILE(2179, H_UP) { if (fx_ok(b) && find_fx(b, opp(me), X_XINGHUO)) b.cx.up += a[0] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1); }
FX_USE(1206) { pct_dmg(b, me, opp(me), frac(b, me, used_pct(b, me, a[0], a[1], a[2]), 100)); }
FX_ON(4706, H_VALID, H_AFTER) {                                            // 星海之浸，持有者=被附加方
  if (h == H_VALID) { if (b.cx.atk == me && b.cx.cat == ATTR && !b.cx.invalid) invalid_skill(b); return; }
  if (!foe_atk(b, me) || !b.cx.hit || b.cx.dealt <= 0) return;
  const int d = b.cx.dealt;
  pct_dmg(b, opp(me), me, d / 2);
  if (has_type(b, opp(me), TY_GRASS)) { del_fx(b, me, t); true_dmg(b, opp(me), me, d); }         // 对手=打过来的一方（名词解释 269），见 fx_c2 的星芳之缠
}
SOULMARK(1848, hooks({H_APPEAR, H_AFTER, H_POWER, H_LETHAL, H_HURT}), sm_1848) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: if (restrains(b, me, o)) add_fx(b, o, X_XINGHAI, 3, -1, TF_MARK); break;
    case H_AFTER: if (my_atk(b, me) && P(b, o).hp > 0) add_fx(b, o, X_XINGHAI, 3, -1, TF_MARK); break;
    case H_POWER: if (my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_LETHAL: if (!p.v[0] && b.le.kind != K_KILL) { p.v[0] = 1; p.w[0] = 1; b.le.keep = 1; } break;
    case H_HURT: {
      if (!p.w[0]) break;
      p.w[0] = 0;
      clear_up(b, me, o); dispel(b, me, o); heal(b, me, p.hpmax); pp_add_all(b, me, 99);
      add_shield(b, me, p.hp); add_cover(b, me, p.hp);
    } break;
  }
}

// ═════════════════ 上古魔尊·库贝萨 ═════════════════
FX_USE(1180) { if (steal_up(b, me, opp(me))) next_fx(b, me, 58, a[0]); }
FX_USE(479) { cost_hp(b, me, a[0]); fix_dmg(b, me, opp(me), a[1]); }
FX_USE(1394) { react_fx(b, me, 1394, a[0], {a[1]}); }
FX_ON(1394, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) rand_st(b, me, t.a[0]); }
FX_USE(1400) {
  const Timed& t = react_fx(b, me, 1400, a[0], {a[1], a[2]});
  add_fx(b, me, X_1400W, t.turns, -1, 0, {a[1], a[2]});
}
FX_ON(1400, H_EXPIRE) {}
FX_ON(4707, H_DISPELLED) {
  const int pct = t.a[0], st = t.a[1];
  if (!find_fx(b, me, 1400)) del_fx(b, me, t);                             // 1400 本身被消除：这次仍触发，之后失效
  inflict(b, me, opp(me), st, pct);
}
FX_WHILE(1412, H_FIRST) { if (P(b, me).hp < 300) must_first(b, me, 11); }
FX_USE(1393) { turns_fx(b, me, 1393, a[0], {a[1], a[2], a[3]}); }
FX_ON(1393, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const int k = drop(b, me, opp(me), DEF, t.a[0]) + drop(b, me, opp(me), SPEED, t.a[1]);
  if (!k) pct_max(b, me, opp(me), 1, t.a[2]);
}
// p.w: 0 保命触发的回合；1 回合开始时的状态位（1 处于异常 2 体力高于对手 4 体力低于对手）；2、3 实时判定时最近一次高于、低于对手的回合
// “实时判定”只属于带了新技能荒予咒缚（效果 2395：移除魂印中的“回合开始时”）的库贝萨（opus1158365547515084803、opus1158470117083840548）；没带就按描述在回合开始时判定。
// 实时判定时一旦满足就“获得当回合 xxx 的效果”，之后体力高低反转也不收回，所以能同时拿到两套
SOULMARK(1016, hooks({H_ROUND_START, H_LETHAL, H_UP, H_USE_END, H_DOWN, H_BATTLE_END, H_PRE, H_AFTER, H_HURT, H_HEALED}), sm_1016) {
  const int o = opp(me); bool rt = false; for (int i = 0; i < 5; i++) rt |= p.sk[i] && has_eff(&SK[p.sk[i]], 2395);
  if (rt && p.hp != P(b, o).hp) p.w[p.hp > P(b, o).hp ? 2 : 3] = b.turn;
  if (h == H_ROUND_START) { p.w[1] = (i16)((any_st(b, me) ? 1 : 0) | (p.hp > P(b, o).hp ? 2 : p.hp < P(b, o).hp ? 4 : 0)); return; }
  const bool hi = rt ? p.w[2] == b.turn : p.w[1] & 2, lo = rt ? p.w[3] == b.turn : p.w[1] & 4;
  switch (h) {
    case H_LETHAL:                                         // 保命到回合结束时为止（opus1158729146565656579）；秒杀不算致死伤害
      if (b.le.kind != K_KILL && ((rt ? any_st(b, me) : (p.w[1] & 1) && b.stepno < 2) || (p.w[0] == b.turn && b.stepno < 2))) { p.w[0] = b.turn; b.le.keep = 1; cure(b, me); }
      break;
    case H_UP: if (my_atk(b, me) && hi) b.cx.up += 50; break;
    case H_USE_END:
      if (b.cx.atk == me && hi && P(b, o).hp > 0) { const Pet& q = P(b, o); pct_dmg(b, me, o, (q.hpmax - q.hp) * rnd(b, 20, 40) / 100); }
      break;
    case H_DOWN: if (foe_atk(b, me) && lo) b.cx.down += 50; break;
    case H_BATTLE_END: if (lo) heal(b, me, rnd(b, 200, 400)); break;
  }
}

// ═════════════════ 赤胆游龙·赵云 ═════════════════
FX_USE(1441) { if (clear_down(b, me)) pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(1123) { if (steal_up(b, me, opp(me))) next_fx(b, me, BK_PRIO, a[0], {a[1]}, 1123); }
FX_USE(1858) {
  int k = __builtin_popcountll(P(b, me).stmask & ~ST_ATTACH);
  for (int i = 0; i < 6; i++) k += P(b, me).stage[i] != 0;
  if (sm_is(b, me, 1638)) k = std::max<int>(k, P(b, me).v[0]);
  if (k) fix_dmg(b, me, opp(me), k * a[0]);
}
FX_USE(1821) { kill_fx(b, me, 1821, {a[0]}); }
FX_ON(1821, H_NOT_KILL) { pp_add_all(b, me, t.a[0]); }
FX_USE(784) { kill_fx(b, me, 784); }
FX_ON(784, H_KILL) { for (int i = 0; i < 6; i++) { const int v = P(b, opp(me)).stage[i]; if (v > 0) boost(b, me, i, v); } }
FX_USE(709) { kill_fx(b, me, 709); }
FX_ON(709, H_KILL) { for (int i = 0; i < 6; i++) { const int v = P(b, me).stage[i]; if (v > 0) boost(b, me, i, v); } }
FX_USE(934) { kill_fx(b, me, 934, {a[0], a[1]}); }
FX_ON(934, H_KILL) { add_fx(b, me, X_PRIO_WAIT, -1, -1, TF_SIDE, {t.a[0], t.a[1]}); }
FX_ON(4709, H_OPP_ENTER) { const int n = t.a[0], v = t.a[1]; del_fx(b, me, t); add_fx(b, opp(me), X_PRIO_DOWN, n, -1, 0, {v}); }
FX_USE(1859) { const bool ok = dispel(b, me, opp(me)) > 0; if (ok || (sm_is(b, me, 1638) && P(b, me).v[0] >= 7)) true_dmg(b, me, opp(me), a[0]); }
FX_USE(1867) { if (acted_first(b, me)) { drain_pct(b, me, 1, a[0]); add_fx(b, me, X_NOATK_T, 1, -1, 0); } }
FX_USE(1736) { const int o = opp(me); if (!acted_first(b, me) && b.s[o].acted && b.s[o].chose) pp_sub(b, o, b.s[o].arg, a[0]); }
FX_ON(4729, H_ST_TRY) { b.st.immune = 1; }

// p.v: 0 龙胆层数；p.w: 0 登场回合 1 先制回合 2 本回合得过龙胆 3 降 6 项的回合 4 战阶结束待翻倍提升的回合 5 出手前该技能有 PP
SOULMARK(1638, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_ST_TRY, H_PRE, H_ONHIT, H_BATTLE_END, H_USE_END, H_MASK, H_TURN_END}), sm_1638, hooks({H_TURN_END})) {
  const int o = opp(me);
  if (&p != &P(b, me)) { if (h == H_TURN_END && p.v[0] > 0) p.v[0]--; return; }   // 下场后每回合减 1 层
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; break;
    case H_ROUND_START: if (has_up(b, me) || has_down(b, me) || any_st(b, me)) p.w[1] = b.turn; break;
    case H_PRIO: if (p.w[1] == b.turn) b.prio[me] += 2; break;
    case H_ST_TRY: if (p.w[0] == b.turn || p.v[0] >= 7) b.st.immune = 1; break;
    case H_PRE:
      if (p.w[0] == b.turn && foe_atk(b, me)) b.cx.fx_off = 1;
      if (b.cx.atk == me) p.w[5] = b.cx.slot >= 0 && p.pp[b.cx.slot] > 0;
      break;
    case H_USE_END: if (b.cx.atk == me && p.v[0] >= 7 && p.w[5] && b.cx.slot >= 0) pp_add(b, me, b.cx.slot, 1); break;   // 不消耗 PP：扣后补回
    case H_MASK: if (b.ev == me && p.v[0] >= 7) b.mk_free[me] = 1; break;
    case H_ONHIT: {
      if (b.cx.atk != me || P(b, o).hp <= 0) break;
      int ix[6] = {0, 1, 2, 3, 4, 5}; const int cnt = p.w[3] == b.turn ? 6 : 3; int got = 0;
      for (int k = 0; k < cnt; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); if (drop(b, me, o, ix[k], 1)) { got++; boost(b, me, ix[k], 1); } }
      if (!got) p.w[4] = b.turn;
      const bool up = has_up(b, me), dn = has_down(b, me), st = any_st(b, me);
      if (up) dragon_gain(b, me);
      if (dn) { int k = 0; for (int i = 0; i < 6; i++) k += p.stage[i] < 0; true_dmg(b, me, o, 30 * k); p.w[3] = b.turn + 1; }
      if (st) drain_pct(b, me, 1, 4);
    } break;
    case H_BATTLE_END:
      if (p.w[4] == b.turn) for (int i = 0; i < 6; i++) if (p.stage[i] < 0) boost(b, me, i, -2 * p.stage[i]);
      if (p.w[2]) { p.w[2] = 0; add_fx(b, me, X_DRAGON_IMM, 2, -1, 0); }
      break;
  }
}

// ═════════════════ 闪光皮神 ═════════════════
FX_USE(624) { if (clear_up(b, me, opp(me))) react_fx(b, me, 624, a[0], {a[1]}); }
FX_ON(624, H_FLAT) { if (foe_atk(b, me)) b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]); }
FX_USE(933) { kill_fx(b, me, 933, {a[0]}); }
FX_ON(933, H_NOT_KILL) { add_fx(b, me, X_CRIT_SIDE, -1, t.a[0], TF_SIDE); }
FX_ON(4711, H_POWER) { if (my_atk(b, me)) { b.cx.must_crit = 1; use_cnt(b, me, t); } }
FX_USE(1719) { kill_fx(b, me, 1719, {a[0], a[1], a[2], 0}); }
FX_WHILE(1719, H_AFTER) { if (fx_ok(b) && P(b, opp(me)).hp <= 0 && b.cx.crit) if (Timed* t = find_fx(b, me, 1719)) t->a[3] = 1; }
FX_ON(1719, H_KILL) { next_fx(b, me, X_1719UP, t.a[0], {t.a[1] + (t.a[3] ? t.a[2] : 0)}); }
FX_ON(4712, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }
FX_USE(1279) { if (reverse_down(b, me)) seal_any(b, opp(me), a[0]); }
FX_USE(820) { kill_fx(b, me, 820, {a[0], a[1]}); }
FX_ON(820, H_NOT_KILL) { next_fx(b, me, BK_PRIO, t.a[0], {t.a[1]}, 820); }
FX_WHILE(553, H_AFTER) { if (fx_ok(b) && b.cx.crit) inflict(b, me, opp(me), a[1], a[0]); }   // 放在伤害后：内核攻击伤害会唤醒睡眠

// p.v: 0 已用掉的神羽数
SOULMARK(1930, hooks({H_UP, H_DOWN, H_AFTER, H_NEW_END, H_TURN_END}), sm_1930, hooks({H_TURN_END}), hooks({H_AFTER})) {
  const bool on = &p == &P(b, me);
  const int feathers = 7 - p.v[0];
  if (!on) {                                                               // 场下：给在场队友补体力
    if (h != H_TURN_END || feathers <= 0) return;
    bench_point(b, me);                          // “回合结束后”，晚于“回合结束时”（rpid 267346667473）
    Pet& q = P(b, me);
    if (q.hp > 0 && q.hp * 2 < q.hpmax && q.hp < p.hp && !bench_ally(b, me)) {
      q.hp = (i16)std::min<int>(q.hpmax, p.hp); p.v[0]++;                  // “体力增加”不是恢复，不受封回复影响，直接写体力
      TR("    [%d] 神羽：体力增加至 %d，剩 %d 片", me, q.hp, feathers - 1);
    }
    return;
  }
  int sum = 0;                                                             // 每只其他存活队友的百分比之和
  for (int i = 0; i < b.s[me].n; i++) {
    const Pet& q = b.s[me].pet[i]; if (i == b.s[me].act || !alive(q) || q.hp <= 0) continue;
    sum += q.id == 10 || q.id == 3295 ? 10 : q.id == 11 ? 11 : q.id == 12 ? 12 : 5;
  }
  switch (h) {
    case H_UP: if (my_atk(b, me)) dmg_up(b, sum); break;
    case H_DOWN: if (foe_atk(b, me)) dmg_cut(b, sum); break;
    case H_AFTER:
      if (!my_atk(b, me)) break;
      if (b.cx.hit && sum) heal(b, me, b.cx.dealt * sum / 100, true);
      if (p.hp <= 0) break;
      if (feathers <= 0 && P(b, opp(me)).hp > 0) inflict(b, me, opp(me), S_SLEEP);
      break;
    case H_NEW_END: if (feathers > 0) heal(b, me, 50 * feathers); break;
  }
}

// ═════════════════ 灵巢之主·索杰德尔 ═════════════════
FX_USE(2106) {
  if (!sm_is(b, me, 1805)) return;
  Pet& p = P(b, me); set_mingqi(p, mingqi(p) + 1);
  if (mingqi(p) > 4 - mingqi(p)) heal_hit(b, me, frac(b, me, 1, a[0]));
}
FX_USE(1779) { add_fx(b, me, X_1779, -1, a[0], TF_SIDE, {a[1]}); }
FX_ON(4713, H_OPP_ENTER) {   // 只认“主动切换或死亡切换”：被驱逐换上的不算，玄武在包时主动下场视为驱逐（cv53161127）
  const Side& s = b.s[opp(me)];
  const bool died = s.prev >= 0 && s.pet[s.prev].dead, active = voluntary(b, opp(me));
  if (!died && !active) return;
  const int den = t.a[0]; use_cnt(b, me, t); drain_pct(b, me, 1, den);
}
FX_USE(2107) {
  if (!sm_is(b, me, 1805)) return;
  Pet& p = P(b, me); set_mingqi(p, mingqi(p) - 1);
  if (4 - mingqi(p) <= mingqi(p)) return;
  const int o = opp(me); bool any = false;
  for (int i = 0; i < b.s[o].n; i++) { const Pet& q = b.s[o].pet[i]; if (i != b.s[o].act && q.dead && !q.gone && q.def >= 0) { vanish(b, o, i); any = true; } }
  if (!any) typed_dmg(b, me, o, a[0], tix(TY_SAMSARA));
}
FX_WHILE(1952, H_PRE) { if (b.cx.atk == me && has_up(b, opp(me))) b.ign_up[opp(me)] = 63; }
FX_USE(1952) { if (has_up(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
FX_WHILE(2079, H_PRIO, H_PRE) {
  if (!has_shield(b, opp(me))) return;
  if (h == H_PRIO) b.prio[me] += 1; else if (b.cx.atk == me) b.cx.ign_shield = 1;
}
FX_MISS(2006) { if (b.cx.invalid || b.cx.dodge) count_fx(b, me, X_2006, 1); }
FX_ON(4715, H_VALID) {
  if (!foe_atk(b, me) || b.cx.invalid) return;
  const bool ok = imm_attack(b); use_cnt(b, me, t);
  if (ok) boost_all(b, opp(me), 1);
}
FX_USE(2108) {
  if (!sm_is(b, me, 1805)) return;
  Pet& p = P(b, me); set_mingqi(p, 4 - mingqi(p));
  kill_fx(b, me, 2108, {a[0], a[1]});
}
FX_ON(2108, H_NOT_KILL) {
  const int m = mingqi(P(b, me));
  count_fx(b, me, X_2108, 1, {t.a[0] * m, t.a[1] * (4 - m)});
}
FX_ON(4716, H_PRIO, H_POWER, H_AFTER) {
  if (h == H_PRIO) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.prio[me] += t.a[1]; return; }
  if (!my_atk(b, me)) return;
  if (h == H_POWER) b.cx.varied = 1;
  if (h == H_POWER) b.cx.power = (i16)(b.cx.power + t.a[0]); else use_cnt(b, me, t);
}
FX_ON(4714, H_ST_TRY) { if (b.st.id < 16 * 3 && ((u16)t.a[b.st.id / 16] >> (b.st.id % 16) & 1)) b.st.immune = 1; }

// p.v: 0 命起-2 2..4 上只精灵下场时的异常位 5..11 待转移异常(编号*128+回合) 12、13 待转移能力下降
SOULMARK(1805, hooks({H_ENTER, H_VALID, H_AFTER, H_NOT_KILL, H_KILL, H_OPP_ENTER}), sm_1805, hooks({H_LEAVE, H_OPP_ENTER})) {
  const int o = opp(me); const bool on = &p == &P(b, me);
  if (h == H_LEAVE) {
    if (on) return;
    const u64 m = P(b, me).stmask & ~ST_ATTACH; for (int i = 0; i < 3; i++) p.v[2 + i] = (i16)(u16)(m >> (16 * i));
    return;
  }
  if (h == H_OPP_ENTER) {                                                  // 转移异常和弱化：不是“附加”，不过免疫和抗性
    Pet& q = P(b, o); if (q.hp <= 0) return;
    for (int i = 5; i < 12; i++) if (p.v[i]) { put_st(b, o, p.v[i] / 128, p.v[i] % 128); p.v[i] = 0; }
    for (int i = 0; i < 6; i++) { const int v = (p.v[12 + i / 3] >> (3 * (i % 3))) & 7; if (v) q.stage[i] = (i8)std::max(-6, q.stage[i] - v); }   // drop() 会触发免弱，故直接写
    p.v[12] = p.v[13] = 0; return;
  }
  if (!on) return;
  switch (h) {
    case H_ENTER: {
      u64 m = 0; for (int i = 0; i < 3; i++) m |= (u64)(u16)p.v[2 + i] << (16 * i);
      if (!m) break;
      const bool all = __builtin_popcountll(m) >= 4;
      add_fx(b, me, X_LEAVE_IMM, 2, -1, 0, {(i16)(u16)(all ? ~0ull : m), (i16)(u16)(all ? ~0ull : m >> 16), (i16)(u16)(all ? ~0ull : m >> 32)});
    } break;
    case H_VALID: {
      if (!foe_atk(b, me) || b.cx.invalid || b.cx.power > 40 * mingqi(p)) break;
      set_mingqi(p, mingqi(p) - 1);
      if (inflict(b, me, o, S_SLEEP) != INF_OK) imm_attack(b);
    } break;
    case H_AFTER: {
      if (!my_atk(b, me) || b.cx.power > 40 * (4 - mingqi(p))) break;
      set_mingqi(p, mingqi(p) + 1);                                        // 魂落 -1
      if (inflict(b, me, o, S_SLEEP) != INF_OK) pct_max(b, me, o, 1, 3);
    } break;
    case H_NOT_KILL: {
      const int m = mingqi(p), f = 4 - m;
      if (m >= f) heal_frac(b, me, 1, 4);
      if (f >= m) pp_add_all(b, me, 1);
      if (m == f) add_fx(b, me, E_IMM_ST_SIDE, -1, 1, TF_SIDE, {}, X_SHARED_IMM);
    } break;
    case H_KILL: {
      const Pet& q = P(b, o); int k = 5;
      for (int i = 0; i < N_STATUS && k < 12; i++) if ((q.stmask & ~ST_ATTACH) >> i & 1) p.v[k++] = (i16)(i * 128 + q.status[i]);
      p.v[12] = p.v[13] = 0;
      for (int i = 0; i < 6; i++) if (q.stage[i] < 0) p.v[12 + i / 3] |= (i16)((-q.stage[i]) << (3 * (i % 3)));
    } break;
  }
}

// ═════════════════ 环·源 ═════════════════
FX_USE(1122) { if (!drop_all(b, me, opp(me), a[0])) inflict(b, me, opp(me), a[1]); }
FX_USE(164) { react_fx(b, me, 164, a[0], {a[1], a[2]}); }
FX_ON(164, H_AFTER) { if (foe_atk(b, me) && b.cx.hit) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(716) { react_fx(b, me, 716, a[0], {a[1]}); }
FX_ON(716, H_AFTER) { if (foe_atk(b, me)) pp_zero_rand(b, me, opp(me), t.a[0]); }
FX_WHILE(494, H_PRE) { if (b.cx.atk == me) b.ign_up[opp(me)] = 63; }
FX_USE(1295) { if (acted_first(b, me) || cond_free(b, me)) react_fx(b, me, E_REFLECT_ST, a[0]); }
FX_WHILE(1718, H_UP) {
  if (!fx_ok(b) || (b.cx.acted_first && !cond_free(b, me))) return;
  b.cx.up += a[0]; if (P(b, opp(me)).hp > P(b, me).hp) dmg_up(b, a[1]);
}
FX_ON(4717, H_VALID) { if (b.cx.atk == me && !b.cx.invalid && (b.cx.cat == ATTR) == (t.a[0] == 1)) invalid_skill(b); }

// 执行者能认出的伤害免疫（cv52709819、opus1241548781869072393）：对手魂印、衍生标记、特性里写着“免疫固定伤害/百分比伤害/攻击伤害”或“抵挡”的；
// 免疫攻击（盔）、归零、减伤 100%、转化体力不算；按次数的也算（起初认不出沧岚、萨瑞卡是 bug，官方 2026-09-11 已修；红色龙鳞 2026-09-04 已修）；虚无的说明里写了抵挡，会被误认。返回位：1 固伤 2 百分比 4 攻击伤害
int dmg_imm_kind(const Pet& q) {
  int k = 0;
  switch (q.sm) {
    case 574: k = 1; break;
    case 2146: k = 2; break;
    case 1061: case 1764: case 849: case 622: case 2098: k = 3; break;
    case 1967: case 2147: case 2090: case 2005: case 1959: case 2085:
    case 1014: case 1932: case 1474: case 728: case 2149: case 1751:
    case 1257: case 1951: case 2018: case 2084: case 1864: k = 4; break;
    case 2144: case 1724: case 2162: case 1394: case 1711: k = 7; break;
  }
  return k | ((q.trait & 255) == TR_VOID ? 4 : 0);
}
FX_ON(4732, H_PINK_IMM, H_BLOCK) {                                          // 执行者给的同类免疫：本回合有效，可断
  if (h == H_PINK_IMM) { if (t.a[0] & (b.pk.kind == K_FIX ? 1 : 2)) b.pk.immune = 1; }
  else if (t.a[0] & 4 && foe_atk(b, me) && b.cx.dmg > 0) block_dmg(b);
}
// p.v: 0 执行者数 1 已加能力值 2 阵列下次可用回合 3 阵列触发次数 4 本回合结束时摧毁 1 架；p.w: 0 本回合结束后回复 PP
SOULMARK(2139, hooks({H_GAME_START, H_PRE, H_AFTER, H_TURN_END, H_LEAVE, H_ROUND_START}), sm_2139, hooks({H_GAME_START, H_ROUND_START, H_TURN_END}), hooks({H_AFTER, H_ROUND_START, H_TURN_END})) {
  const int o = opp(me);
  if (h == H_GAME_START) { p.v[0] = 5; exec_sync(p); return; }
  const bool on = &p == &P(b, me);
  if (h == H_ROUND_START) {                                                // 执行者：给己方在场精灵免疫（环·源在场下存活、阵亡后都给，作者回答 2026-08-31）；架数大于 1 才触发
    if (p.v[0] > 1 && P(b, me).hp > 0) if (const int k = dmg_imm_kind(P(b, o))) { plain(react_fx(b, me, X_EXEC_IMM, 1, {k})); p.v[4] = 1; }
    return;
  }
  if (h == H_TURN_END && p.v[4]) { p.v[4] = 0; p.v[0]--; exec_sync(p); TR("    [%d] 摧毁 1 架执行者，剩 %d 架", me, p.v[0]); }
  if (!on || (h == H_TURN_END && p.hp <= 0)) return;
  switch (h) {
    case H_PRE: if (my_atk(b, me) && p.v[0] > 0) b.cx.must_hit = 1; break;
    case H_AFTER:
      if (b.cx.atk == me) {                                                // 源式崩坏：使用技能即触发，不需命中，属性技能走低伤一侧（cv52709819）
        const int d = b.cx.dealt * 40 / 100, kind = b.cx.dealt > 300 ? 0 : 1;
        if (d > 0) { true_dmg(b, me, o, d); heal(b, me, 2 * d, true); }      // 0 血也触发（opus1253455135549423620）
        if (p.hp <= 0) break;
        add_fx(b, o, X_BENGHUAI, 2, -1, 0, {kind}, 4717 + kind);                // 盔和封属各算各的，可以并存；2026-09-04 削弱后只绑定在场精灵，换下即失效（opus1244081579910758407）
      } else if (p.hp > 0) {                                               // 源式光垒：同上
        if (b.cx.dealt <= 300) p.w[0] = 1; else bind_next(b, me, BK_FOE_PRIO, 1, {1});           // 回合类，绑定对手（官方 2026-11-13：此前误做成次数）
      }
      break;
    case H_TURN_END:
      if (p.w[0]) { p.w[0] = 0; for (int i = 0; i < 5; i++) pp_add(b, me, i, p.ppmax[i] * 40 / 100); }
      if ((!b.s[me].acted || !b.s[o].acted) && b.turn >= p.v[2]) {         // 源式阵列
        p.v[0] = (i16)std::min(5, p.v[0] + 1); exec_sync(p);
        p.v[3] = (i16)std::min(4, p.v[3] + 1); p.v[2] = (i16)(b.turn + p.v[3] + 1);
        TR("    [%d] 源式阵列：执行者 %d 架", me, p.v[0]);
      }
      break;
    case H_LEAVE: p.v[2] = p.v[3] = 0; break;                                // 阵列的无效回合下场重置（rpid 312081280145）。执行者不算进 50 回合人头（rpid 312112092033）
  }
}

// ═════════════════ 乌拉诺斯 ═════════════════
FX_USE(834) { react_fx(b, me, 834, a[0], {a[1]}); }
FX_ON(834, H_UP_LOST) {
  if (b.ev2 == 2) return;                                                  // 只认消除、吸取，反转不算
  const bool acted = b.cx.on && b.stepno == 1 && b.acting == opp(me);      // 对手后手消强：本回合已来不及，回合数+1
  add_fx(b, me, E_SEAL_ATTR_T, t.a[0] + (acted || late(b, me)), -1, TF_ROUND | TF_FOE);
}
FX_USE(1607) { kill_fx(b, me, 1607, {a[0]}); }
FX_ON(1607, H_TURN_END) { if (!b.s[opp(me)].died && P(b, opp(me)).hp > 0) pct_dmg(b, me, opp(me), frac(b, me, 1, t.a[0])); }
FX_WHILE(67, H_AFTER) { if (fx_ok(b) && P(b, opp(me)).hp <= 0) add_fx(b, opp(me), X_67, -1, -1, TF_SIDE, {a[0]}); }
FX_ON(4726, H_ENTER) { const int den = t.a[0]; del_fx(b, me, t); add_hpmax(b, me, -frac(b, me, 1, den)); }
FX_USE(1399) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[0]) != INF_OK) count_fx(b, me, E_IMM_ST_N, a[1]); }
FX_USE(869) { pct_dmg(b, me, opp(me), panel_val(b, me, SPEED) * used_pct(b, me, a[0], a[1], a[2]) / 100); }

FX_ON(4723, H_ENTER) { const int bits = t.a[0], speed = t.a[1]; del_fx(b, me, t); grant_king(b, me, bits, speed); }
FX_ON(4724, H_ST_TRY, H_PRIO, H_AFTER) {                                   // 神王血契
  if (h == H_ST_TRY) { if (b.turn == t.a[0]) b.st.immune = 1; return; }
  if (h == H_PRIO) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.prio[me] += 2; return; }
  if (b.cx.atk != me) return;
  if (b.cx.cat != ATTR) pct_dmg(b, me, opp(me), t.a[1]);
  else { pp_zero_rand(b, me, opp(me), 1); heal(b, me, t.a[1]); }
}
FX_ON(4725, H_DOWN) { if (foe_atk(b, me) && b.turn == t.a[0]) b.cx.down += t.a[1]; }

// p.w: 0 本回合命中后附加百分比 1 先制回合
SOULMARK(1357, hooks({H_ROUND_START, H_AFTER, H_BATTLE_END, H_PRIO, H_LEAVE, H_ENTER}), sm_1357) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = has_st(b, o, S_PARA); break;
    case H_AFTER: if (p.w[0] && my_atk(b, me) && b.cx.hit) pct_max(b, me, o, 1, 3); break;
    case H_BATTLE_END: if (!has_st(b, o, S_PARA)) p.w[1] = b.turn + 1; break;
    case H_PRIO: if (p.w[1] == b.turn) b.prio[me] += 1; break;
    case H_LEAVE: {
      const bool died = p.hp <= 0 || p.dead;
      const bool active = voluntary(b, me);
      // 术语 118、魂印 1357：取下场的乌拉诺斯本身的基础速度值，不含能力等级。
      if (died || (active && !bench_ally(b, me))) add_fx(b, me, X_PEND, -1, -1, TF_SIDE, {died ? 3 : 1, panel_val(b, me, SPEED)});
    } break;
    case H_ENTER: if (voluntary(b, me)) grant_king(b, me, 2); break;
  }
}

// ═════════════════ 琉梦 ═════════════════
FX_WHILE(2200, H_AFTER) {                                                  // 放在伤害后：内核攻击伤害会唤醒睡眠
  if (!fx_ok(b)) return;
  const bool x = inflict(b, me, me, a[0]) == INF_OK, y = inflict(b, me, opp(me), a[0]) == INF_OK;
  if (!x || !y) inflict(b, me, opp(me), a[1]);
}
FX_USE(1687) { react_fx(b, me, 1687, a[0]); }
FX_ON(1687, H_ST_TRY) { if (ST_CTRL >> b.st.id & 1) b.st.reflect = 1; }
FX_USE(2173) {                                                             // 转移不过免疫和抗性
  const u64 m = P(b, opp(me)).stmask & ~ST_ATTACH; int k = 0;
  for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) { const int turns = P(b, opp(me)).status[i]; cure(b, opp(me), bit(i)); put_st(b, me, i, turns); k++; }
  if (k) pp_zero_rand(b, me, opp(me), k * a[0]);
}
FX_USE(2158) { if (cure(b, me, ~ST_ATTACH)) inflict(b, me, opp(me), a[0]); }
FX_USE(1414) { const int x = dispel(b, me, opp(me)), y = dispel(b, me, me); if (x + y) { inflict(b, me, me, a[0]); inflict(b, me, opp(me), a[0]); } }
FX_USE(1785) { turns_fx(b, me, 1785, a[0], {a[1], a[2]}); }
FX_ON(1785, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const bool f = full_hp(b, me); drain_pct(b, me, 1, t.a[0]);
  if (f) for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, t.a[1]);
}
FX_MISS(2304) {
  if (!(b.cx.invalid || b.cx.dodge)) return;
  dispel(b, me, opp(me));
  const Timed* f = find_fx(b, me, X_FLOWER); const int k = f ? f->a[1] : 0;
  if (__builtin_popcountll(rand_st(b, me, k, 100, ST_CTRL)) < k) {
    bind_fx(b, me, E_SEAL_ATTR_T, 1, {}, 2304);                                             // 绑定对手（cv41927195）
    if (sm_is(b, me, 1972)) { P(b, me).w[0] = b.turn + late(b, me); P(b, me).w[1] = 0; }
  }
}
FX_USE(2305) {
  if (find_fx(b, 0, X_2305USED)) return;
  Timed* f = find_fx(b, me, X_FLOWER); if (!f) return;
  add_fx(b, 0, X_2305USED, -1, -1, TF_SIDE | TF_MARK);
  if (f->a[2] == 0) { f->a[1]++; lose_hp(b, me, P(b, me).hp, me, K_COST); }                  // “消耗自身全部体力”
  else if (f->a[2] == 2 && sm_is(b, me, 1972)) P(b, me).v[6] = 10;
}
FX_USE(1756) { const int o = opp(me); const bool had = has_round_fx(b, o); b.cx.v[2] = dispel(b, me, o) > 0 ? 1 : had ? 2 : 0; }
FX_WHILE(1756, H_AFTER) { if (fx_ok(b) && b.cx.v[2] && !(b.cx.v[2] == 1 && inflict(b, me, opp(me), a[1], a[0]) == INF_OK)) seal_attr(b, opp(me), a[2]); }   // 睡眠放在伤害后。封属性只在“消掉了但没睡着”或“有回合类却消不掉”时有；对手本来就没有回合类时什么都不给（2026-12-28 实战两次）
FX_ON(4728, H_TURN_END, H_DOWN, H_PINK_IN, H_ST_IN, H_ST_REFL, H_LETHAL, H_DEATH) {   // 希望之花/希望
  switch (h) {
    case H_TURN_END:
      if (t.a[2] == 0) { t.a[0] = (i16)std::min(100, t.a[0] + 2 * t.a[1]); if (t.a[0] >= 100) { t.a[2] = 1; TR("    [%d] 希望之花成长为希望", me); } }
      break;
    case H_DOWN: if (t.a[2] == 1 && foe_atk(b, me)) dmg_cut(b, 25); break;
    case H_PINK_IN: if (t.a[2] == 1) b.pk.amt -= b.pk.amt * 25 / 100; break;
    case H_ST_REFL: case H_ST_IN:                                          // “受到异常”：进入、反弹、抵抗、转化都算，唯独免疫不算（opus1094388659561431047）
      if (t.a[2] == 1 && (h == H_ST_REFL || b.st.tgt == me) && t.a[3] != b.turn) { t.a[3] = b.turn; dispel(b, me, opp(me)); } break;
    case H_LETHAL:
      if (b.le.kind != K_KILL) break;
      if (t.a[2] == 1) b.le.keep = P(b, me).hp;                             // 希望：免疫秒杀
      else t.a[4] = 1;
      break;
    case H_DEATH:
      if (t.a[4] && t.a[2] == 0) { t.a[2] = 2; for (int i = 0; i < 5; i++) pp_zero(b, me, opp(me), i); }
      t.a[4] = 0; break;
  }
}
// p.v: 6 魔王咒怨层数；p.w: 0 登场效果生效回合 1 期间免疫过异常 2 回合开始减伤回合 3 回合开始先制回合
SOULMARK(1972, hooks({H_GAME_START, H_APPEAR, H_ROUND_START, H_PRIO, H_ST_TRY, H_BATTLE_END, H_DOWN, H_UP, H_CAP}), sm_1972, hooks({H_GAME_START})) {
  const int o = opp(me);
  if (h == H_GAME_START) {
    int crisis = 1; for (int i = 0; i < b.s[o].n; i++) crisis += mentions_kill(b.s[o].pet[i]);
    if (!find_fx(b, me, X_FLOWER)) add_fx(b, me, X_FLOWER, -1, -1, TF_SIDE, {1, crisis, 0, 0, 0});
    return;
  }
  if (&p != &P(b, me)) return;
  const int layers = curse_layers(p);
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; p.w[1] = 0; break;
    case H_ROUND_START:
      if (restrains(b, o, me)) p.w[2] = b.turn;
      if (restrains(b, me, o)) { pp_add_all(b, me, 1); p.w[3] = b.turn; }
      break;
    case H_PRIO: if (p.w[3] == b.turn) b.prio[me] += 1; break;
    case H_ST_TRY:
      if (layers >= 10 && (ST_CTRL >> b.st.id & 1)) b.st.immune = 1;
      if (p.w[0] == b.turn) { b.st.reflect = 1; p.w[1] = 1; }
      break;
    case H_BATTLE_END: if (p.w[0] == b.turn && !p.w[1]) heal_frac(b, me, 1, 3); break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += (p.w[2] == b.turn ? 50 : 0) + 5 * layers; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 5 * layers; break;
    case H_CAP: if (my_atk(b, me) && layers && chance(b, 3 * layers)) b.cx.dmg = std::max<i32>(b.cx.dmg, P(b, o).hpmax); break;
  }
}

// ═════════════════ 梦天睡神·修普诺斯 ═════════════════
FX_USE(1116) { if (!rand_st(b, me, a[0])) dispel(b, me, opp(me)); }
FX_USE(516) { const int k = hp_below(b, me, 1, a[6]) ? 2 : 1; for (int i = 0; i < 6; i++) if (a[i] > 0) boost(b, me, i, a[i] * k); }
FX_USE(1137) { if (hp_below(b, me, 1, a[0])) drain_pct(b, me, 1, a[1]); }
FX_USE(1146) { int k = 0; for (int s = 0; s < 2; s++) for (int i = 0; i < 6; i++) k += P(b, s).stage[i] > 0; if (k) fix_dmg(b, me, opp(me), k / std::max<int>(1, a[0]) * a[1]); }
FX_WHILE(989, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) fix_dmg(b, me, opp(me), a[1] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1)); }

// p.w: 0 本回合状态(1 低体 2 高体) 1 减伤前伤害低于 300 2 本次在场减伤已改为增伤 3 正在反弹睡眠或疲惫。2、3 只在携带零时诳语（2441）时出现；反弹后对手真的进入异常才算成功（opus1192137669886345241）
SOULMARK(1736, hooks({H_ROUND_START, H_VALID, H_BATTLE_END, H_DOWN, H_UP, H_AFTER, H_ST_TRY, H_ST_OUT, H_ST_REFL, H_ST_IN}), sm_1736) {
  const int o = opp(me); const bool lie = b.st.id == S_SLEEP || b.st.id == S_TIRED;
  switch (h) {
    case H_ST_TRY: if (lie && carries(p, 2441)) b.st.reflect = 1; break;
    case H_ST_OUT: p.w[3] = 0; break;
    case H_ST_REFL: p.w[3] = lie && carries(p, 2441); break;
    case H_ST_IN: if (p.w[3] && b.st.tgt == o) { p.w[3] = 0; p.w[2] = 1; TR("    [%d] 减伤改为增伤", me); } break;
    case H_UP: if (p.w[2] && p.w[0] == 2 && my_atk(b, me)) b.cx.up += 75; break;
    case H_ROUND_START: p.w[0] = hp_below(b, me, 1, 3) ? 1 : hp_above(b, me, 1, 3) ? 2 : 0; break;
    case H_VALID: if (p.w[0] == 1 && foe_atk(b, me)) invalid_skill(b); break;
    case H_BATTLE_END: if (p.w[0] == 1) drain_fix(b, me, 300); break;
    case H_DOWN: if (p.w[0] == 2 && foe_atk(b, me)) { p.w[1] = b.cx.dmg < 300; if (!p.w[2]) b.cx.down += 75; } break;
    case H_AFTER: if (p.w[1] && foe_atk(b, me)) { p.w[1] = 0; if (b.cx.hit) inflict(b, me, o, S_SLEEP); } break;
  }
}

// ═════════════════ 不灭战魂·盖亚 ═════════════════
FX_USE(1179) { if (dispel(b, me, opp(me))) count_fx(b, me, X_NEXT_UP, a[0], {a[1], b.turn * 4 + b.stepno}); }
FX_ON(4722, H_UP) { if (my_atk(b, me) && t.a[1] != b.turn * 4 + b.stepno) { dmg_up(b, t.a[0]); use_cnt(b, me, t); } }   // “下1次”不含本次
FX_USE(1265) { count_fx(b, me, X_CUT_ONCE, a[0], {a[1]}, 1265); }
FX_USE(1147) { kill_fx(b, me, 1147); }
FX_ON(1147, H_NOT_KILL) { clear_up(b, me, opp(me)); }
FX_USE(2575) {
  const int o = opp(me); if (!sm_is(b, me, 2147) || !P(b, me).v[0]) return;                       // 没有武道时整条不生效，“无法行动”只在衰弱没挂上时给（作者 2026-09-24、09-25）
  buwu_add(b, o, -4); if (P(b, o).sm == 1967) P(b, o).v[0] = 3;      // 灭战神决·盖亚的武道被关闭，直到下次登场（opus1251117037011337217）
  if (inflict(b, me, o, S_WEAK, 100, a[0]) != INF_OK) add_fx(b, o, X_NOACT, a[1] + late(b, me), -1, 0);
}
FX_USE(1043) { if (reverse_down(b, me)) react_fx(b, me, X_HURT2BODY, a[0]); }
FX_ON(4720, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); heal(b, me, v); } }
FX_USE(864) { kill_fx(b, me, 864, {a[0], a[1]}); }
FX_ON(864, H_NOT_KILL) { next_fx(b, me, X_REFLECT, t.a[0], {t.a[1]}); }
FX_ON(4721, H_HURT) { if (b.hu.src == opp(me) && b.hu.amt > 0) true_dmg(b, me, opp(me), b.hu.amt / std::max<int>(1, t.a[0])); }
FX_USE(1776) { if (steal_up(b, me, opp(me))) bind_fx(b, me, X_1776, a[0]); }

FX_ON(4718, H_TURN_END) {                                                  // 不武：获得的当回合结束后结算
  if (!t.a[1]) return;
  t.a[1] = 0;
  dispel(b, opp(me), me); clear_up(b, opp(me), me); inflict(b, opp(me), me, S_FEAR);
}
void low_odds(B& b, int side) {                                            // 执行特性时不论是否触发都给 1 层（opus1251514686552145937）
  const Side& s = b.s[opp(side)]; for (int i = 0; i < s.n; i++) if (i != s.act && s.pet[i].sm == 2147 && alive(s.pet[i])) buwu_add(b, side, 1);
}
// p.v: 0 胜之道 1 记录伤害 2 记录生效回合；p.w: 0 攻击先制回合 1 减伤截止回合 2 回复截止回合
SOULMARK(2147, hooks({H_ROUND_START, H_PRIO, H_PRE, H_AFTER, H_DOWN, H_BLOCK, H_BATTLE_END, H_DMG_PRE, H_UP, H_LEAVE}), sm_2147, hooks({H_ST_IN})) {
  const int o = opp(me); const bool on = &p == &P(b, me);
  if (h == H_ST_IN) {                                                      // 场下：对手触发 ≤10% 的抗性
    if (on || b.st.id != S_RESIST || b.st.tgt != o) return;
    if (b.res_v > 0 && b.res_v <= 10) buwu_add(b, o, 1);
    return;
  }
  if (!on) return;
  const bool foe_wudao = buwu(b, o) > 0 || (P(b, o).sm == 1967 && P(b, o).v[0] != 3);
  switch (h) {
    case H_LEAVE: p.v[0] = 0; break;                                        // 胜之道换下就没了（、的印记 204）
    case H_ROUND_START:
      if (any_st(b, me)) p.w[1] = b.turn + 1; else p.w[2] = b.turn + 1;
      if (foe_wudao || p.v[0]) { p.v[0] = 1; buwu_add(b, o, -1); }
      break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (p.w[0] == b.turn && s && s->cat != ATTR) b.prio[me] += 2; } break;
    case H_PRE: if (my_atk(b, me)) { b.ign_up[o] = 63; if (!has_up(b, o)) p.w[0] = b.turn + 1; } break;
    case H_DMG_PRE: if (my_atk(b, me) && p.v[2] == b.turn && p.v[1] > 1) pct_dmg(b, me, o, p.v[1] / 2); break;
    case H_UP: if (my_atk(b, me) && p.v[2] == b.turn && p.v[1] < 200) b.cx.up += 100; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[1] >= b.turn) b.cx.down += 50; break;
    case H_BLOCK: if (foe_atk(b, me) && b.cx.dmg > 0 && p.v[0] && foe_wudao) { block_dmg(b); p.v[0] = 0; } break;
    case H_BATTLE_END:
      if (p.w[2] >= b.turn) heal_frac(b, me, 30, 100);
      if (b.s[me].cat == PHY || b.s[me].cat == SPE || b.s[o].cat == PHY || b.s[o].cat == SPE) {
        p.v[1] = (i16)std::min<i32>(30000, b.s[me].atk_dealt + b.s[o].atk_dealt); p.v[2] = b.turn + 1;
      }
      break;
  }
}

// ═════════════════ 霞冠·星礼 ═════════════════
FX_USE(1317) { if (!acted_first(b, me)) heal_frac(b, me, 1, a[0]); }
FX_WHILE(1487, H_PRIO) { if (has_shield(b, me)) b.prio[me] += 1; }
FX_WHILE(2100, H_UP) { if (fx_ok(b) && has_shield(b, me)) dmg_up(b, 100); }
FX_USE(1092) { if (!acted_first(b, me) && inflict(b, me, opp(me), a[0]) != INF_OK) pct_dmg(b, me, opp(me), P(b, me).hp / std::max<int>(1, a[1])); }
// 盾量跟吸取量走：百分比伤害被对手反弹时照样回血，护盾也照给（实战 ：回 362，盾 368→730）
FX_WHILE(1327, H_AFTER) { if (fx_ok(b) && b.cx.dealt < a[0]) { const i32 v = frac(b, opp(me), 1, a[1]); drain_pct(b, me, 1, a[1]); add_shield(b, me, v); } }

// p.w: 0 回合结束回 PP 的回合 1 强化不可消除的回合
SOULMARK(2033, hooks({H_ROUND_START, H_UP, H_DOWN, H_BATTLE_END, H_ST_TRY, H_UPLOSS_TRY, H_PRE}), sm_2033) {
  const int o = opp(me);
  bool low = false;                                                        // 任意一方有技能 PP≤1 时效果翻倍
  for (int s = 0; s < 2; s++) for (int i = 0; i < 5; i++) low |= P(b, s).sk[i] && P(b, s).pp[i] <= 1;
  const int k = low ? 2 : 1;
  switch (h) {
    case H_ROUND_START: {
      bool all = true; for (int i = 0; i < 6; i++) all &= p.stage[i] > 0;
      if (all) p.w[1] = b.turn; else { boost_all(b, me, 1); p.w[0] = b.turn; }
    } break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 15 * k; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 15 * k; break;
    case H_BATTLE_END: heal_frac(b, me, 15 * k, 100); if (p.w[0] == b.turn) pp_add_all(b, me, 1); break;
    case H_ST_TRY: if (low) b.st.immune = 1; break;
    case H_UPLOSS_TRY: if (p.w[1] == b.turn && b.ev2 == 0) b.deny = 1; break;   // 只免消除：仍可被吸取（opus1140179345993629701）；反转按术语表属于附加能力下降，也不在内
    case H_PRE: if (p.w[1] == b.turn && my_atk(b, me)) { dispel(b, me, o); steal_up(b, me, o); } break;
  }
}
}  // namespace seer
