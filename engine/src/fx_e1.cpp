// 第 6 批 A 组：见 docs/分工/第6批_说明.md。自定义编号 5400～5499。依据和近似见 docs/近似/e1.md。
#include "seer.h"
namespace seer {
namespace {
enum : int {
  X_MOONCTL = 5400,    // 月亮控制器（两侧各一条，绑定己方、不随月冕离场）：a0 寒月、a1 血月到第几回合为止不再转移
  X_BLOOD = 5401,      // 血月（持有方己方印记）
  X_COLD = 5402,       // 寒月
  X_1212NEXT = 5403,   // 三藏：己方下只出战精灵获得下面两项
  X_SEALFOE = 5404,    // 绑定自身的次数类：对手下 n 次攻击技能无效
  X_1212UP = 5405,     // 回合类：攻击伤害额外提升 a0%
  X_CHARGE = 5406,     // 42：下 n 回合电系招式伤害×2
  X_CRIT461 = 5407,    // 461：下回合起必定致命一击（下场消失）
  X_BOND = 5408,       // 缔结印记（挂在缔笙对手的精灵上）：a0 层数，a1 有效到第几回合
  X_MUSTFIRST = 5409,  // 1817：下回合自身技能必定先手
  X_RESON = 5410,      // 赛博共振器（己方印记）：a0=1 开启
  X_MISTUP = 5411,     // 米斯蒂克：持有者下 1 次受到的攻击伤害增加 100%
  X_LXUP = 5412,       // 铃熙：下回合攻击伤害提升 100%
  X_LXFIX = 5413,      // 铃熙：下回合使用攻击技能后附加 300 固定伤害
  X_DODGE1 = 5414,     // 991：对方下 1 次攻击技能被己方闪避（次数类，绑定己方）
  X_SEAPRIO = 5415,    // 波塞冬：下次技能先制 +a0（a1=获得的回合）
  X_CRACKCTL = 5416,   // 弑序神罗一方：被击败时给对手附加致命裂痕（不随神罗离场、消逝）
  X_NODISPEL = 5417,   // 回合类效果无法被消除
  X_SEALMARK = 5418,   // 致命印记（挂在被印精灵上）：a0～a4 各技能位枚数，a5 本次出手触发的枚数
  X_CRACK = 5419,      // 致命裂痕（挂在被印精灵上）：a0 层数
  X_NOPINK = 5420,     // 本回合免疫固定、百分比伤害
  X_SEALFOEATTR = 5421, // 绑定自身的次数类：对手下 n 次属性技能无效
  X_MOYING_SEAL = 5422, // 墨影星魂魂印：对手在场精灵属性技能无效（绑定对手、不可断）
  X_MOONUP = 5423,     // 己方月照星魂造成的伤害提升 a0%
  X_IMMNEXT = 5424,    // 下只登场精灵免疫异常（a0 回合，月照星魂 a1 回合）
  X_HJ_DOWN = 5425,    // 阴灵魂姬：对方下只出战精灵进入能力下降（a0～a5 各项级数）
  X_HJ_FEAR = 5426,    // 对方下只出战精灵害怕
  X_HJ_FXOFF = 5427,   // 幽迹之秘：对手 1 回合内属性技能命中效果失效
  X_KUTAN_FXOFF = 5428, // 库坦：对手下回合使用的技能附加效果失效
  X_PPZERO_NEXT = 5429, // 对手下 n 次使用的技能 PP 归零
  X_BDW_FIELD = 5430,  // 贝狄薇尔领域：a0 1=机械 2=次元
  X_BDW_PPSNAP = 5431, // 对手出手前的 PP（用于挡技能回 PP）：a0～a4
  X_2229W = 5449,      // 贝狄薇尔 2229 的伴随记号（不可消除）
  X_BDW_FULL = 5432,   // 1635：到第 a0 回合行动结束时回满
  X_SHANQI = 5433,     // 乌瑞娅山祇恩怜：对手下次攻击伤害转化为体力（a0=登场回合号）
  X_ARC = 5434,        // 虚饰弧光（挂在对手精灵上，下场保留）：a0=累计值
  X_LOKI_IMM = 5435,   // 洛基：己方本回合免疫对手的攻击
  X_LOKI_CURSE = 5436, // 1798：a3=判定回合
  X_BOND_RECOIL = 5437, // 缔笙：被禁疗者下次实际行动结束时结算的真伤
  X_CUT_ONCE = 4700,   // fx_b3：下 n 次受到的攻击伤害减少 a0%
  X_NOATK = 4730,      // fx_b3：对手攻击技能无法造成伤害且命中效果失效
};
inline bool in_team(B& b, int me, std::initializer_list<int> ids) {
  const Side& s = b.s[me];
  for (int i = 0; i < s.n; i++) if (s.pet[i].def >= 0 && !s.pet[i].gone) for (int id : ids) if (s.pet[i].id == id) return true;
  return false;
}
inline bool stat_clear(B& b, int tgt, int st) {                                     // 只消除 tgt 某一项能力提升（响应照 clear_up）
  Pet& p = P(b, tgt); if (p.hp <= 0 || p.stage[st] <= 0) return false;
  const i16 s2 = b.ev2, s1 = b.ev; const u8 sd = b.deny; b.ev2 = 0; b.deny = 0; fire1(b, H_UPLOSS_TRY, tgt); const bool no = b.deny; b.deny = sd;
  if (!no) { p.stage[st] = 0; b.ev = 1; b.ev2 = 0; fire1(b, H_UP_LOST, tgt); }
  b.ev = s1; b.ev2 = s2; return !no;
}
inline Timed& side_mark(B& b, int side, int eid, int v = 0) { Timed& t = mark_fx(b, side, eid, TF_SIDE | TF_KEEP | TF_LOCK, {v}); return t; }
// 血月、寒月的持有方；-1 表示还不属于任何一方
inline int moon_of(B& b, int eid) { for (int s = 0; s < 2; s++) if (find_fx(b, s, eid)) return s; return -1; }
inline bool moon_has(B& b, int side, int eid) { return find_fx(b, side, eid) != nullptr; }
constexpr i16 MOON_LOCKED = 30000;
void moon_move(B& b, int eid, int to, bool direct = false) {
  const int from = moon_of(b, eid), w = eid == X_BLOOD; if (to < 0) to = from;
  const Timed* c = to < 0 ? nullptr : find_fx(b, to, X_MOONCTL);
  if (!c || c->a[w] == MOON_LOCKED) return;
  if (direct ? from != opp(to) : b.turn <= c->a[w]) return;
  if (from != to) { if (from >= 0) del_fx(b, from, *find_fx(b, from, eid)); side_mark(b, to, eid); TR("    [%d] 获得%s", to, w ? "血月" : "寒月"); }
  if (direct) return;  // 2578 只改归属，不受月亮自动转移的三回合暂停影响，也不重置其期限
  // “本条效果失效”：两个月亮各锁各的；每次执行完（没换边也算）只要在同一方，自己就停接下来 3 回合（2026-12-28 实战  全局 70 多步逐回合吻合）
  if (moon_has(b, to, X_BLOOD) && moon_has(b, to, X_COLD)) for (int s = 0; s < 2; s++) if (Timed* k = find_fx(b, s, X_MOONCTL)) k->a[w] = std::max<i16>(k->a[w], (i16)(b.turn + 3));
}
inline int pp_lost(B& b) {                                                           // 双方在场精灵当前已损失的技能 PP 总和
  int n = 0; for (int s = 0; s < 2; s++) for (int i = 0; i < 5; i++) { const Pet& q = P(b, s); if (q.sk[i]) n += std::max(0, q.ppmax[i] - q.pp[i]); }
  return n;
}
inline int crack_of(B& b, int side) { const Timed* t = find_fx(b, side, X_CRACK); return t ? t->a[0] : 0; }
void scatter(B& b, int side, int only, int n) {                                      // 给 side 方（only>=0 时只给第 only 只）的技能随机散布 n 枚致命印记：每只最多 5，每技能最多 3
  Side& s = b.s[side];
  for (; n > 0; n--) {
    Timed* mk[6] = {}; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == X_SEALMARK && s.fx[k].who >= 0 && s.fx[k].who < 6) mk[s.fx[k].who] = &s.fx[k];
    int l[30], m = 0;
    for (int i = 0; i < s.n && i < 6; i++) {
      const Pet& q = s.pet[i]; if (only >= 0 && i != only) continue;
      if (q.def < 0 || q.dead || q.gone || q.hp <= 0) continue;
      int sum = 0; if (mk[i]) for (int k = 0; k < 5; k++) sum += mk[i]->a[k];
      if (sum >= 5) continue;
      for (int k = 0; k < 5; k++) if (q.sk[k] && (!mk[i] || mk[i]->a[k] < 3)) l[m++] = i * 5 + k;
    }
    if (!m) return;
    const int x = l[rnd(b, m)], i = x / 5, k = x % 5;
    Timed* t = mk[i] ? mk[i] : &mark_at(b, side, i, X_SEALMARK, TF_KEEP);
    t->a[k]++; TR("    [%d] 第%d只技能%d 致命印记 %d 枚", side, i + 1, k + 1, t->a[k]);
  }
}
inline bool carries(B& b, int me, int skill_id) {                                    // 在场精灵是否带着这个技能
  const int k = skill_index(skill_id); if (!k) return false; const Pet& p = P(b, me); for (int i = 0; i < 5; i++) if (p.sk[i] == k) return true; return false;
}
}  // namespace

bool is_attr_sealed(B& b, int side);                                                   // fx_a4
// ═════════════════ 月冕 4147（魂印 2110；cv50899873） ═════════════════
void take_opposing_moons(B& b, int me) {
  moon_move(b, X_COLD, me, true);
  moon_move(b, X_BLOOD, me, true);
}
FX_ON(X_MOONCTL, H_ROUND_START, H_NEW_END, H_ST_OUT) {
  const int x = P(b, 0).hp, y = P(b, 1).hp;
  if (h == H_ROUND_START) moon_move(b, X_COLD, x == y ? -1 : x < y ? 0 : 1);              // 寒月：回合开始时到在场体力较低的一方
  else if (h == H_NEW_END) moon_move(b, X_BLOOD, x == y ? -1 : x > y ? 0 : 1);            // 血月：回合结束时到较高的一方
  else if (b.st.src == me && b.st.tgt != me && b.st.pct >= 0 && b.st.pct <= 50 && moon_has(b, me, X_COLD)) b.st.pct = 0;
}
SOULMARK(2110, hooks({H_GAME_START, H_PRIO, H_DOWN, H_AFTER, H_BATTLE_END}), sm_2110, hooks({H_GAME_START}), hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: for (int s = 0; s < 2; s++) if (!find_fx(b, s, X_MOONCTL)) side_mark(b, s, X_MOONCTL); break;
    case H_PRIO: {                                                                   // 没有寒月：对手先制属性技能的先制等级减半（向下取整）
      const SkillDef* k = chosen(b, o);
      if (!moon_has(b, me, X_COLD) && k && k->cat == ATTR && k->prio > 0) b.prio[o] -= (i16)(k->prio - k->prio / 2);
    } break;
    case H_DOWN: if (!moon_has(b, me, X_BLOOD) && foe_atk(b, me) && b.cx.sk && b.cx.sk->prio > 0) dmg_cut(b, 50); break;
    case H_AFTER:
      if (!my_atk(b, me)) break;
      if (moon_has(b, me, X_BLOOD)) drain_pct(b, me, 30, 100, true);                    // 0 体力也触发（官方 2026-10-30）
      if (p.hp > 0 && moon_has(b, me, X_COLD)) inflict(b, me, o, S_FREEZE);
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      const int was = b.s[me].snap.hp;
      if (p.hp > was) { cure(b, me); boost_all(b, me, 1); }
      else if (p.hp < was) { inflict(b, me, o, S_JIANDONG, 100, 1); plain(next_fx(b, me, BK_PRIO, 1, {1}, 2110)); }
      else pp_add_all(b, me, 1);
    } break;
  }
}
FX_USE(2507) { if (moon_has(b, opp(me), X_BLOOD) && moon_has(b, opp(me), X_COLD)) for (int s = 0; s < 2; s++) if (Timed* k = find_fx(b, s, X_MOONCTL)) k->a[0] = k->a[1] = MOON_LOCKED; }   // 本场战斗不再转移
FX_WHILE(539, H_PRIO, H_POWER) { if (!has_up(b, opp(me))) return; if (h == H_PRIO) b.prio[me] += 1; else if (b.cx.atk == me) b.cx.power = (i16)(b.cx.power * 2); }
FX_USE(1633) {                                                                        // 体力百分比对调；对调后自身较高则令对手异常 a1
  const int o = opp(me); Pet& x = P(b, me); Pet& y = P(b, o);
  if (x.hp > 0 && y.hp > 0 && !hp_guard(b, o)) {
    const i32 nx = (i32)x.hpmax * y.hp / y.hpmax, ny = (i32)y.hpmax * x.hp / x.hpmax;
    x.hp = (i16)std::max<i32>(1, nx); y.hp = (i16)std::max<i32>(1, ny); TR("    [%d] 体力百分比对调 %d / %d", me, x.hp, y.hp);
  }
  if ((i32)x.hp * y.hpmax > (i32)y.hp * x.hpmax) inflict(b, me, o, a[1], a[0]);
}
FX_WHILE(188, H_POWER) { if (b.cx.atk == me && any_st(b, opp(me))) dbl_dmg(b); }
FX_USE(188) { if (any_st(b, opp(me)) && stat_clear(b, opp(me), b.cx.cat == SPE ? SPD : DEF)) redo_base(b); }

// ═════════════════ 昭烈帝刘备 2512（魂印 306；cv19211266） ═════════════════
SOULMARK(306, hooks({H_NEW_END}), sm_306) {
  if (p.hp <= 0) return;
  const int k = in_team(b, me, {1941, 2512, 3074}) + in_team(b, me, {1929, 2520, 3087}) + in_team(b, me, {1970, 2530, 3060});
  if (k) heal(b, me, 15 * k);
}
FX_USE(617) {                                                                       // 固定伤害 a0～a1；超过对手体力时对手留 1
  const int o = opp(me); if (P(b, me).hp > 0) lose_hp(b, me, P(b, me).hp, me, K_COST);
  fix_keep_one(b, me, o, rnd(b, a[0], a[1]));
}
FX_USE(22) { inflict(b, me, opp(me), S_TIRED, a[0], a[1] + 1); }  // 枚举 18 从 0 开始，1 表示 2 回合
FX_USE(533) { const int o = opp(me); clear_up(b, me, me); clear_up(b, me, o); clear_down(b, me); clear_down(b, o); }

// ═════════════════ 三藏 3409（魂印 723） ═════════════════
SOULMARK(723, hooks({H_UP}), sm_723, hooks({H_UP}), hooks({H_UP})) {
  if (!my_atk(b, me)) return;                                                          // 魂印不受命中效果失效影响（cv34855856）
  if (&p != &P(b, me) && bench_ally(b, me)) return;
  if (chance(b, 25)) b.cx.up += 50; else drain_fix(b, me, rnd(b, 1, 100), true);
}
FX_USE(614) { react_fx(b, me, 614, a[0], {a[1]}); }
FX_ON(614, H_PRE) { if (foe_atk(b, me)) inflict(b, me, opp(me), t.a[0]); }                       // 02[51] 命中前
FX_USE(1212) {
  add_fx(b, me, X_1212NEXT, -1, -1, TF_SIDE, {a[0], a[1], a[2]});
  if (P(b, me).hp > 0) lose_hp(b, me, P(b, me).hp, me, K_COST);
}
FX_ON(X_1212NEXT, H_ENTER) {
  const int n = t.a[0], k = t.a[1], v = t.a[2]; del_fx(b, me, t);
  count_fx(b, me, X_SEALFOE, n); add_fx(b, me, X_1212UP, k, -1, TF_ROUND, {v});
}
FX_ON(X_SEALFOE, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) { invalid_skill(b); use_cnt(b, me, t); } }
FX_ON(X_1212UP, H_UP) { if (my_atk(b, me)) dmg_up(b, t.a[0]); }

// ═════════════════ 雷神雷伊 2394 ═════════════════
FX_USE(42) { next_fx(b, me, X_CHARGE, a[0]); }
FX_ON(X_CHARGE, H_UP) { if (my_atk(b, me) && (TYPE[b.cx.type].a == 5 || TYPE[b.cx.type].b == 5)) dmg_up(b, 100); }
FX_USE(461) { if (hp_below(b, me, 1, a[0]) && !find_fx(b, me, X_CRIT461)) add_fx(b, me, X_CRIT461, 120, -1, TF_DELAY); }   // 回合数只是为了让“下回合起”生效，实际持续到下场
FX_ON(X_CRIT461, H_POWER) { if (my_atk(b, me)) b.cx.must_crit = 1; }

// ═════════════════ 缔笙 4386（魂印 1605；opus892753688858198024、术语表） ═════════════════
// p.v[0..5]：本个 10 回合窗口内对手各精灵在场回合数；p.w[0]=回合开始满体力的回合号，p.w[1]=未满的回合号，p.w[2]=回合开始时对手在场精灵的缔结层数
SOULMARK(1605, hooks({H_ROUND_START, H_PRE, H_DOWN, H_PINK_IN, H_HEAL_IN, H_ST_TRY, H_BATTLE_END}), sm_1605, hooks({H_ROUND_START})) {
  const int o = opp(me); Side& q = b.s[o];
  const bool on = &p == &P(b, me);
  switch (h) {
    case H_ROUND_START: {
      if (b.turn > 1 && (b.turn - 1) % 10 == 0) {                                        // 幻境浪潮：上 10 回合每在场 1 回合附加 1 层，持续 10 回合
        for (int i = 0; i < q.n && i < 6; i++) if (p.v[i] > 0 && q.pet[i].def >= 0 && !q.pet[i].gone) mark_at(b, o, i, X_BOND, TF_KEEP, {std::min<int>(p.v[i], 10), b.turn + 9});
        for (int i = 0; i < 6; i++) p.v[i] = 0;
      }
      if (q.act < 6) p.v[q.act]++;
      if (!on) break;
      p.w[0] = full_hp(b, me) ? b.turn : 0; p.w[1] = full_hp(b, me) ? 0 : b.turn;
      const Timed* m = find_fx(b, o, X_BOND); p.w[2] = m && m->a[1] >= b.turn ? m->a[0] : 0;
      if (p.w[2] >= 1) bind_fx(b, me, 440, 1, {2});
    } break;
    case H_PRE: if (on && my_atk(b, me) && p.w[1] == b.turn) b.ign_up[o] |= 1 << DEF | 1 << SPD; break;
    case H_DOWN: if (on && p.w[2] >= 3 && foe_atk(b, me)) dmg_cut(b, 30); break;
    case H_PINK_IN: if (on && p.w[2] >= 5 && b.pk.src == o) b.pk.amt -= b.pk.amt * 30 / 100; break;
    case H_HEAL_IN:                                                                     // opus892753688858198024、作者 237427624848：封至回合扣减点
      if (on && b.hl_tgt == o && p.w[2] >= 7 && !b.ticked && (p.w[0] == b.turn || p.w[1] == b.turn)) {
        b.heal_block = 1;
        if (b.ev >= 3) {
          Timed* t = find_fx(b, o, X_BOND_RECOIL);
          if (!t) t = &mark_fx(b, o, X_BOND_RECOIL, TF_KEEP);
          t->a[0] = (i16)std::min(30000, t->a[0] + b.ev / 3);
        }
      }
      break;
    case H_ST_TRY: if (on && p.w[0] == b.turn) b.st.immune = 1; break;
    case H_BATTLE_END: {
      if (!on || p.hp <= 0) break;
      const int was = q.snap.hp, now = P(b, o).hp;
      if (now <= was) plain(next_fx(b, me, BK_PRIO, 1, {1}, 1605));
      if (now >= was) heal_frac(b, me, 1, 3);
    } break;
  }
}
// 被控、用药和跳过也会收到 H_ACT_END，只有实际出手才结算。记录跟着被禁疗者。
FX_ON(X_BOND_RECOIL, H_ACT_END) {
  if (!b.s[me].acted) return;
  const int amount = t.a[0];
  del_fx(b, me, t);
  true_dmg(b, opp(me), me, amount);
}
FX_USE(1817) { if (dispel(b, me, opp(me))) next_fx(b, me, X_MUSTFIRST, 1); }
FX_ON(X_MUSTFIRST, H_FIRST) { if (b.s[me].chose) must_first(b, me, 2); }
FX_USE(1819) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) count_fx(b, me, E_IMM_ST_N, a[2]); }
FX_WHILE(1820, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt < a[0]) true_dmg(b, me, opp(me), a[1]); }

// ═════════════════ 几米 3582（魂印 884） ═════════════════
SOULMARK(884, hooks({H_ROUND_START, H_DOWN}), sm_884) {
  if (h == H_DOWN) { if (foe_atk(b, me) && any_st(b, me)) b.cx.down += 60; return; }
  const int k = has_up(b, me) ? 2 : 1; boost(b, me, DEF, k); boost(b, me, SPD, k);
}
FX_USE(1316) {                                                                       // 先出手时随机 a0 项 +a1
  if (!acted_first(b, me)) return;
  int l[6] = {0, 1, 2, 3, 4, 5}, m = 6;
  for (int i = 0; i < a[0] && m > 0; i++) { const int j = rnd(b, m); boost(b, me, l[j], a[1]); l[j] = l[--m]; }
}
FX_USE(1026) { next_fx(b, me, BK_FOE_PRIO, a[0], {a[1]}, 1026); }

// ═════════════════ 伊芙 4816（魂印 2008；opus1116844427906646021、术语表） ═════════════════
static void reson_set(B& b, int me, int on) { if (Timed* t = find_fx(b, me, X_RESON)) { t->a[0] = (i16)on; TR("    [%d] 赛博共振器%s", me, on ? "开启" : "关闭"); } }
FX_ON(X_RESON, H_PRE, H_VALID, H_NEW_END) {
  if (!t.a[0]) return;
  if (h == H_PRE) { if (b.cx.slot == 4) reson_set(b, me, 0); return; }               // 任意一方使用第五技能：立即关闭，本次第五可生效
  if (h == H_VALID) { if (b.cx.slot != 4) invalid_skill(b); return; }                 // 开启时双方非第五技能无效
  Pet& p = P(b, me); if (p.sm != 2008 || p.hp <= 0) return;
  int n = 0; bool z = false;
  for (int k = 0; k < 5; k++) if (p.sk[k] && p.pp[k] == 0) { z = true; n += p.ppmax[k]; pp_add(b, me, k, 99); }
  if (!z) return;
  reverse_up(b, me, opp(me));
  const int got = drain_fix(b, me, 50 * n); add_shield(b, me, got); add_cover(b, me, got);
}
SOULMARK(2008, hooks({H_GAME_START, H_APPEAR, H_ROUND_START, H_BATTLE_END, H_LEAVE, H_DEFEATED}), sm_2008, hooks({H_GAME_START})) {
  switch (h) {
    case H_GAME_START: if (!find_fx(b, me, X_RESON)) side_mark(b, me, X_RESON); break;
    case H_APPEAR: reson_set(b, me, 1); break;
    case H_ROUND_START: {
      const Timed* t = find_fx(b, me, X_RESON); if (!t || !t->a[0] || p.hp <= 0) break;
      if (has_st(b, me, S_BOIL)) p.status[S_BOIL] = (i8)std::min(127, p.status[S_BOIL] + 2); else inflict(b, me, me, S_BOIL, 100, 2);
      p.w[0] = has_st(b, me, S_BOIL) && p.status[S_BOIL] > 3 ? b.turn : 0;
    } break;
    case H_BATTLE_END: if (p.w[0] == b.turn && p.hp > 0) true_dmg(b, me, me, 300); break;
    case H_LEAVE: case H_DEFEATED: reson_set(b, me, 0); break;
  }
}
FX_USE(1344) { boost_all(b, me, a[0] * (acted_first(b, me) ? 1 : 2)); }
FX_WHILE(2204, H_POWER) { if (b.cx.atk == me) b.cx.power = (i16)(b.cx.power * (any_st(b, opp(me)) ? 100 + a[1] : 100 - a[0]) / 100); }
FX_USE(2341) { kill_fx(b, me, 2341); }
FX_ON(2341, H_NOT_KILL) { reson_set(b, me, 1); }
static bool foe_picked_non5(B& b, int me) { const Side& q = b.s[opp(me)]; return q.chose && q.arg != 4; }
FX_WHILE(2339, H_PRIO, H_FLOOR) {
  if (!foe_picked_non5(b, me)) return;
  if (h == H_PRIO) b.prio[me] -= 3; else if (b.cx.atk == me) b.cx.floor = std::max<i32>(b.cx.floor, 3 * b.s[me].atk_taken);
}
FX_USE(2339) { if (!foe_picked_non5(b, me)) heal_frac(b, me, 1, 3); }
FX_USE(2340) {
  const int o = opp(me); const u64 m = P(b, me).stmask;
  if (!m) return;
  for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) inflict(b, me, o, i);
  cure(b, me, m);
}
FX_USE(2052) { bind_fx(b, me, 2052, a[0]); }
FX_ON(2052, H_POWER) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) b.cx.must_crit = 1; }
FX_USE(675) { next_fx(b, me, 675, a[0]); }
FX_ON(675, H_ONHIT) {
  if (!foe_atk(b, me) || !b.cx.crit || b.cx.sk->must || b.cx.must_hit) return;
  cancel_crit(b); b.cx.invalid = 1; b.cx.hit = 0; b.s[opp(me)].hit = 0; TR("    [%d] 致命一击的非必中技能无效", opp(me));
}

// ═════════════════ 米斯蒂克 3082（魂印 424；节点 03[216]） ═════════════════
// p.v[0]=已触发封属次数；p.w[0]=“对手用属性则附加”的有效末回合
SOULMARK(424, hooks({H_APPEAR, H_ROUND_START, H_AFTER}), sm_424) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: if (p.v[0] < 2) { p.v[0]++; plain(bind_fx(b, me, E_SEAL_ATTR_T, 2, {}, 424)); } p.w[0] = b.turn + 1; break;
    case H_ROUND_START: {
      int l[6] = {0, 1, 2, 3, 4, 5}, m = 6;
      for (int i = 0; i < 2; i++) { const int j = rnd(b, m); drop(b, me, o, l[j], 1); l[j] = l[--m]; }
    } break;
    case H_AFTER:
      if (b.cx.atk == o && b.cx.cat == ATTR && p.w[0] >= b.turn) { fix_dmg(b, me, o, 350); add_fx(b, o, X_MISTUP, -1, 1, 0); }
      break;
  }
}
FX_ON(X_MISTUP, H_UP) { if (foe_atk(b, me) && b.cx.dmg > 0) { b.cx.up += 100; use_cnt(b, me, t); } }
FX_USE(912) { if (has_down(b, opp(me))) pp_zero_rand(b, me, opp(me), a[0]); }

// ═════════════════ 西楚霸王·项羽 3564（魂印 912） ═════════════════
// p.w[0]=本回合先制+1 的回合号
SOULMARK(912, hooks({H_ROUND_START, H_PRIO, H_UP}), sm_912) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      if (has_up(b, o)) { clear_up(b, me, o); inflict(b, me, o, S_ASH, 70); p.w[0] = 0; } else p.w[0] = b.turn;
      break;
    case H_PRIO: if (p.w[0] == b.turn) b.prio[me] += 1; break;
    case H_UP:
      if (!my_atk(b, me)) break;
      if (chance(b, 40)) b.cx.up += 150; else plain(bind_fx(b, me, BK_ATTR_FX_OFF, 2, {}, 912));
      break;
  }
}
FX_USE(957) { const bool fear = has_st(b, opp(me), a[1]); drop_all(b, me, opp(me), a[0]); if (fear) boost_all(b, me, a[2]); }
FX_USE(1049) { kill_fx(b, me, 1049, {a[0]}); }
FX_ON(1049, H_KILL) { boost_all(b, me, t.a[0]); }

// ═════════════════ 幻境界皇 3460（魂印 777） ═════════════════
// p.w[0]=本次在场经过的回合数
SOULMARK(777, hooks({H_ROUND_START, H_DOWN, H_AFTER}), sm_777, 0, hooks({H_AFTER})) {
  switch (h) {
    case H_ROUND_START: if (p.w[0] < 100) p.w[0]++; break;
    case H_DOWN: if (foe_atk(b, me)) dmg_cut(b, std::min(65, 35 + 15 * std::max(0, p.w[0] - 1))); break;
    case H_AFTER: if (my_atk(b, me) && b.cx.hit && b.cx.dealt > 0) heal(b, me, b.cx.dealt * (b.cx.crit ? 100 : 50) / 100, true); break;
  }
}

// ═════════════════ 铃熙 4517（魂印 1729） ═════════════════
SOULMARK(1729, hooks({H_ROUND_START, H_BATTLE_END}), sm_1729) {
  const int o = opp(me);
  if (h == H_ROUND_START) {
    pp_sub_all(b, me, 1); pp_sub_all(b, o, 1);
    const int v = 5 * pp_lost(b); Side& s = b.s[me];
    // 同一来源的护盾、护罩是换成新值，不叠在旧的上面（：盾 85→140、140→195，引擎叠成 225、335）
    if (const int n = std::min(v, 500); n > 0 && p.hp > 0) { s.shield = s.cover = 0; add_shield(b, me, n); add_cover(b, me, n); }
    return;
  }
  if (p.hp <= 0) return;
  const bool burn = has_st(b, o, S_BURN), bleed = has_st(b, o, S_BLEED);
  if (burn) plain(next_fx(b, me, X_LXUP, 1));
  if (bleed) plain(next_fx(b, me, X_LXFIX, 1));
  if (!burn && !bleed) { bind_fx(b, me, E_NO_SELF_HEAL, 2); boost(b, o, DEF, 1); boost(b, o, SPD, 1); boost(b, o, SPEED, 1); }   // 结构化描述：“令对手”防御、特防、速度+1
}
FX_ON(X_LXUP, H_UP) { if (my_atk(b, me)) b.cx.up += 100; }
FX_ON(X_LXFIX, H_AFTER) { if (my_atk(b, me)) fix_dmg(b, me, opp(me), 300); }
FX_USE(2022) { if (has_st(b, opp(me), a[1])) bind_fx(b, me, BK_ATTR_FX_OFF, a[0], {}, 2022); }
FX_USE(1981) { if (has_st(b, opp(me), a[0])) bind_fx(b, me, X_NOATK, a[1]); }
FX_USE(1875) { turns_fx(b, me, 1875, a[0], {a[1], a[2]}); }
FX_ON(1875, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const int base = frac(b, me, 1, t.a[0]);
  const int got = heal(b, me, hp_below(b, me, 1, t.a[1]) ? 2 * base : base);
  if (got > 0) pct_dmg(b, me, opp(me), std::min(base, got));   // 与 1065 只差“和百分比伤害”：低体只翻倍恢复，伤害不超过未翻倍值，也不超过实际恢复量
}
FX_USE(1660) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pp_sub_all(b, opp(me), a[2]); }
FX_USE(991) { kill_fx(b, me, 991, {a[0], a[1]}); }
FX_ON(991, H_NOT_KILL) { add_fx(b, me, X_DODGE1, -1, t.a[0], TF_SIDE, {t.a[1]}); }
FX_ON(X_DODGE1, H_HIT) { if (foe_atk(b, me)) { if (chance(b, t.a[0])) b.cx.dodge = 1; use_cnt(b, me, t); } }
FX_WHILE(2023, H_UP) { if (my_atk(b, me) && fx_ok(b)) b.cx.up += a[1] * pp_lost(b) / std::max<int>(1, a[0]); }
FX_USE(2024) { fix_dmg(b, me, opp(me), a[0] * pp_lost(b)); }

// ═════════════════ 星礼 4338（魂印 1564；opus1140179345993629701） ═════════════════
// p.w[0]=本回合攻击无视对手能力提升的回合号
SOULMARK(1564, hooks({H_ROUND_START, H_PRE, H_UP, H_DOWN, H_BATTLE_END}), sm_1564) {
  const int o = opp(me);
  const int k = type_mul(P(b, o).type, p.type) < 1.f || type_mul(p.type, P(b, o).type) > 1.f ? 2 : 1;   // 实时结算
  switch (h) {
    case H_ROUND_START: {
      bool all = true; for (int i = 0; i < 6; i++) all &= p.stage[i] > 0;
      if (all) p.w[0] = b.turn; else boost_all(b, me, 1);
    } break;
    case H_PRE: if (p.w[0] == b.turn && my_atk(b, me)) b.ign_up[o] |= 0x3f; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 15 * k; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 15 * k; break;
    case H_BATTLE_END: if (p.hp > 0) heal_frac(b, me, 15 * k, 100); break;
  }
}
FX_WHILE(828, H_PRIO) { if (has_up(b, me)) b.prio[me] += 1; }

// ═════════════════ 惊涛海皇·波塞冬 3506（魂印 819；觉醒 1685。节点 04[57]、04[78]） ═════════════════
// p.w[0]=回合开始时体力高于对手的回合号，p.w[1]=低于对手的回合号
static void sea_king(B& b, int me, Pet& p, int h, int plus, bool adv) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = p.hp > P(b, o).hp ? b.turn : 0; p.w[1] = p.hp < P(b, o).hp ? b.turn : 0; break;
    case H_PRE: if (adv && p.w[0] == b.turn && my_atk(b, me)) b.ign_up[o] |= 0x3f; break;
    case H_UP: if (p.w[0] == b.turn && my_atk(b, me)) b.cx.up += 100; break;
    case H_DOWN: if (p.w[1] == b.turn && foe_atk(b, me)) b.cx.down += 50; break;
    case H_AFTER:
      if (p.hp > 0 && foe_atk(b, me) && b.cx.dealt > 300) inflict(b, me, o, S_FREEZE);
      if (my_atk(b, me) && b.cx.dealt > 300) count_fx(b, me, X_SEAPRIO, 1, {plus, b.turn});
      if (b.cx.atk == me && p.w[1] == b.turn) drain_pct(b, me, 1, 3, true);
      break;
  }
}
SOULMARK(819, hooks({H_ROUND_START, H_UP, H_DOWN, H_AFTER}), sm_819, 0, hooks({H_AFTER})) { sea_king(b, me, p, h, 2, false); }
SOULMARK(1685, hooks({H_ROUND_START, H_PRE, H_UP, H_DOWN, H_AFTER}), sm_1685, 0, hooks({H_AFTER})) { sea_king(b, me, p, h, 3, true); }
FX_ON(X_SEAPRIO, H_PRIO, H_USE_END) {
  if (h == H_PRIO) b.prio[me] += t.a[0];
  else if (b.cx.atk == me && t.a[1] != b.turn) use_cnt(b, me, t);
}
FX_USE(786) { rand_st(b, me, a[0]); }
FX_USE(1929) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) rand_st(b, me, a[2]); }

// ═════════════════ 弑序神罗 4169（魂印 1394；cv35190141） ═════════════════
FX_ON(X_SEALMARK, H_PRE, H_USE_END, H_DEFEATED) {                                     // me 为被印方
  if (h == H_DEFEATED) { del_fx(b, me, t); return; }
  if (b.cx.atk != me || b.cx.slot < 0 || b.cx.slot > 4) return;
  const int k = b.cx.slot;
  if (h == H_PRE) { t.a[5] = t.a[k]; if (t.a[k] >= 3) b.cx.fx_off = 1; return; }
  const int n = t.a[5]; t.a[5] = 0; if (n <= 0) return;
  t.a[k] = (i16)std::max(0, t.a[k] - n);
  if (n == 2) pp_sub(b, me, k, 1);
  true_dmg(b, opp(me), me, P(b, me).hpmax / (7 - std::min(n, 3)));                    // 1/6、1/5、1/4（按被印精灵最大体力）
}
FX_ON(X_CRACK, H_UP, H_DOWN, H_PINK_IN, H_PINK_OUT, H_PRIO, H_DEFEATED) {             // me 为被印方
  const int lv = t.a[0];
  switch (h) {
    case H_UP: if (lv >= 1 && foe_atk(b, me)) dmg_up(b, 25); break;
    case H_DOWN: if (lv >= 2 && my_atk(b, me)) dmg_cut(b, 25); break;
    case H_PINK_IN: if (lv >= 1) b.pk.amt += b.pk.amt * 25 / 100; break;
    case H_PINK_OUT: if (lv >= 2 && b.pk.src == me && b.pk.tgt != me) b.pk.amt -= b.pk.amt * 25 / 100; break;
    case H_PRIO: if (lv >= 3) b.prio[me] -= 1; break;
    case H_DEFEATED: del_fx(b, me, t); break;
  }
}
FX_ON(X_CRACKCTL, H_DEFEATED) {
  if (P(b, me).sm == 1394 || P(b, opp(me)).hp <= 0 || bench_mute(b)) return;              // 薇尔诗在时场下神罗的裂缝失效（cv50104526）
  bool held = false; for (int i = 0; i < b.s[me].n; i++) held |= b.s[me].pet[i].sm == 1394 && !b.s[me].pet[i].gone; if (!held) return;
  Timed* q = find_fx(b, opp(me), X_CRACK); if (!q) q = &mark_fx(b, opp(me), X_CRACK, TF_KEEP, {0});
  q->a[0] = (i16)std::min(3, q->a[0] + 1); TR("    [%d] 致命裂痕 %d 层", opp(me), q->a[0]);
}
SOULMARK(1394, hooks({H_GAME_START, H_ENTER, H_APPEAR, H_ST_TRY, H_DROP_TRY, H_BLOCK, H_VALID, H_BATTLE_END}), sm_1394, hooks({H_GAME_START})) {
  const int o = opp(me); const bool now = p.w[0] == b.turn;
  switch (h) {
    case H_GAME_START: if (!find_fx(b, me, X_CRACKCTL)) side_mark(b, me, X_CRACKCTL); break;
    case H_APPEAR:
      p.w[0] = b.turn; p.w[1] = (i16)crack_of(b, o);
      break;
    case H_ENTER:                                                           // 文本写“首次登场”，实际是出战效果（rpid 279601532385）
      if (&p == &P(b, me) && !p.v[0]) { p.v[0] = 1; scatter(b, o, -1, n_alive(b, o) > 3 ? 15 : 5); }
      break;
    case H_ST_TRY: if (now) b.st.immune = 1; break;
    case H_DROP_TRY: if (now) b.deny = 1; break;
    case H_VALID: if (now && p.w[1] >= 3 && foe_atk(b, me)) invalid_skill(b); break;
    case H_BLOCK:
      if (now && foe_atk(b, me) && b.cx.dmg > 0 && !b.cx.ign_block && (p.w[1] >= 2 || (p.w[1] >= 1 && b.cx.crit))) block_dmg(b);
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      const int was = b.s[me].snap.hp;
      if (p.hp > was) add_fx(b, me, X_NODISPEL, 2, -1, 0);
      else if (p.hp < was) plain(next_fx(b, me, BK_PRIO, 1, {1}, 1394));
      if (hp_below(b, me, 1, 2)) add_fx(b, me, X_NOPINK, 1, -1, TF_DELAY);
    } break;
  }
}
FX_ON(X_NODISPEL, H_DISPEL_TRY) { b.deny = 1; }
FX_ON(X_NOPINK, H_PINK_IMM) { b.pk.immune = 1; }
FX_USE(1642) { if (clear_up(b, me, opp(me)) && chance(b, a[0])) scatter(b, opp(me), b.s[opp(me)].act, a[1]); }
FX_USE(1643) { if (const int n = crack_of(b, opp(me))) true_dmg(b, me, opp(me), a[0] * n); }
FX_USE(1644) { add_fx(b, me, 1644, a[0], -1, TF_ROUND | TF_FOE, {a[1], a[2]}); }          // 02[12]：后出手不延续
FX_ON(1644, H_PRE) {
  if (!foe_atk(b, me)) return;
  if (!rand_st(b, me, t.a[0])) scatter(b, opp(me), b.s[opp(me)].act, t.a[1]);
}
FX_USE(1645) { react_fx(b, me, 1645, a[0], {a[1], a[2]}); }
FX_ON(1645, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) count_fx(b, me, X_CUT_ONCE, t.a[0], {t.a[1]}, 1645); }
FX_USE(1646) { boost_all(b, me, a[0] * (crack_of(b, opp(me)) ? 2 : 1)); }
FX_USE(1648) {
  const int v = frac(b, me, a[0], 100);
  if (crack_of(b, opp(me))) true_dmg(b, me, opp(me), v); else pct_dmg(b, me, opp(me), v);
  heal(b, me, v);
}
FX_USE(1649) {
  if (chance(b, a[0] + a[2] * crack_of(b, opp(me)))) dmg_up(b, (a[1] - 1) * 100);
  else react_fx(b, me, E_SEAL_ATTR_T, a[3]);
}
FX_USE(1650) {
  if (!chance(b, a[0])) return;
  scatter(b, opp(me), b.s[opp(me)].act, a[1] + (crack_of(b, opp(me)) >= a[2] ? a[3] : 0));
}

// ═════════════════ 圣战瑞尔斯 3482（魂印 792；cv43019588：次封绑定自己） ═════════════════
// p.w[0]=用过属性技能的回合号，p.w[1]=回合开始时高于对手的回合号，p.w[2]=低于对手的回合号
FX_ON(X_SEALFOEATTR, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) { invalid_skill(b); use_cnt(b, me, t); } }
SOULMARK(792, hooks({H_ROUND_START, H_UP, H_AFTER, H_BATTLE_END}), sm_792) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[1] = p.hp > P(b, o).hp ? b.turn : 0; p.w[2] = p.hp < P(b, o).hp ? b.turn : 0; break;
    case H_UP: if (p.w[1] == b.turn && my_atk(b, me)) dmg_up(b, 100); break;  // “翻倍”独立乘算
    case H_AFTER:
      if (b.cx.atk == me) { if (b.cx.cat == ATTR) p.w[0] = b.turn; else count_fx(b, me, X_SEALFOEATTR, 1); }
      else if (foe_atk(b, me) && b.cx.dealt > 0) { pct_dmg(b, me, o, b.cx.dealt / 4); if (b.pk.dealt > 100) boost_all(b, me, 1); }
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      if (p.w[0] == b.turn) { const int v = frac(b, me, 1, 3) * (hp_below(b, me, 1, 2) ? 2 : 1), got = heal(b, me, v); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      if (p.w[2] == b.turn && b.s[me].atk_dealt > 0) { const int got = heal(b, me, b.s[me].atk_dealt); if (got > 0) pct_dmg(b, me, o, got); }
    } break;
  }
}

// ═════════════════ 墨影星魂 3932（魂印 1436） ═════════════════
constexpr int ID_YUEZHAO = 3866;
FX_ON(X_MOYING_SEAL, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) invalid_skill(b); }
FX_ON(X_MOONUP, H_UP) { if (my_atk(b, me) && P(b, me).id == ID_YUEZHAO) b.cx.up += t.a[0]; }
FX_ON(X_IMMNEXT, H_ENTER) {
  const int n = P(b, me).id == ID_YUEZHAO ? t.a[1] : t.a[0]; del_fx(b, me, t);
  add_fx(b, me, E_IMM_ST, n, -1, TF_ROUND, {}, 1493);
}
// p.w[0]=回合开始时对手体力低于 300 的回合号，p.w[1]=高于 300 的回合号
SOULMARK(1436, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_POWER, H_AFTER}), sm_1436, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      add_fx(b, me, X_MOYING_SEAL, 2, -1, TF_ROUND | TF_FOE | TF_LOCK);
      Timed* t = find_fx(b, me, X_MOONUP); const int v = std::min(50, (t ? t->a[0] : 0) + 10); side_mark(b, me, X_MOONUP, v);
    } break;
    case H_ROUND_START: p.w[0] = P(b, o).hp < 300 ? b.turn : 0; p.w[1] = P(b, o).hp > 300 ? b.turn : 0; break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR && p.w[0] == b.turn) b.prio[me] += 2; } break;
    case H_POWER: if (my_atk(b, me) && p.w[0] == b.turn) b.cx.must_crit = 1; break;
    case H_AFTER: if (my_atk(b, me) && b.cx.hit && p.w[1] == b.turn) drain_fix(b, me, 350, true); break;
  }
}
FX_USE(1483) { if (b.cx.crit) react_fx(b, me, 478, a[0]); }
FX_USE(940) { boost_all(b, me, a[0]); if (is_attr_sealed(b, opp(me))) boost(b, me, 0, a[1]); }
FX_USE(1493) { if (P(b, me).hp > 0) lose_hp(b, me, P(b, me).hp, me, K_COST);   /* 消耗全部体力，口径同 fx_a3 */ add_fx(b, me, X_IMMNEXT, -1, -1, TF_SIDE, {3, 5}); }

// ═════════════════ 阴灵魂姬 3488（魂印 796；技能 2545 的两个形态） ═════════════════
constexpr int SK_FANGHUA = 25803, SK_GUIJIA = 25415, SK_DAO = 31391, SK_JITIAN = 38462, SK_FUXIN = 38463, TYO_MYSTIC = 14, TYO_EVIL = 19;
static u8 type_of_official(int id) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == id) return (u8)i; return 0; }
static void soulgirl_form(B& b, int me, Pet& p) {                                     // 2545 与“冥妖之悼/幽迹之秘”的登场部分
  if (!p.v[1]) {
    const int fh = skill_index(SK_FANGHUA), gj = skill_index(SK_GUIJIA); bool a = false, c = false, form = false;
    for (int i = 0; i < 5; i++) { a |= fh && p.sk[i] == fh; c |= gj && p.sk[i] == gj; form |= p.sk[i] == skill_index(29402); }
    if (!form || a == c) return;
    p.v[1] = a ? 1 : 2; p.type = type_of_official(a ? TYO_EVIL : TYO_MYSTIC);
    const int from = skill_index(SK_DAO), to = skill_index(a ? SK_JITIAN : SK_FUXIN);
    for (int i = 0; i < 5; i++) if (p.sk[i] == from && to) { p.sk[i] = (i16)to; p.ppmax[i] = SK[to].pp; p.pp[i] = std::min(p.pp[i], p.ppmax[i]); }
    TR("    [%d] %s", me, a ? "冥妖之悼" : "幽迹之秘");
  }
  if (p.v[1] == 1) {
    pp_add_all(b, me, 1); bool full = true;
    for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] < p.ppmax[i]) full = false;
    if (full) { heal(b, me, 100); for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, 100); }
  } else add_fx(b, me, X_HJ_FXOFF, 1, -1, TF_ROUND | TF_FOE);
}
FX_ON(X_HJ_FXOFF, H_PRE) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) b.cx.fx_off = 1; }
// p.v[0]=已用过首次吸取，p.v[1]=形态；p.w[0]=最近使用技能的回合号，p.w[1]=本次登场后用过技能
SOULMARK(796, hooks({H_APPEAR, H_PRE, H_PRIO, H_KILL}), sm_796) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[1] = 0; soulgirl_form(b, me, p); break;
    case H_PRIO: { const SkillDef* s = chosen(b, me); if (s && p.v[1] && s->id == (p.v[1] == 1 ? SK_FANGHUA : SK_GUIJIA)) b.prio[me] += 1; } break;
    case H_PRE:
      if (b.cx.atk != me) break;
      p.w[0] = b.turn; p.w[1] = 1; drain_fix(b, me, p.v[0] ? 250 : 150); p.v[0] = 1; break;
    case H_KILL: {
      if (p.w[0] == b.turn) p.v[0] = 0;
      if (!p.w[1]) break;
      Pet& d = P(b, o); int n[6] = {}; bool ok = false;
      for (int i = 0; i < 6; i++) if (d.stage[i] > 0) { n[i] = d.stage[i]; if (boost(b, me, i, n[i]) > 0) ok = true; }
      if (ok) { for (int i = 0; i < 6; i++) if (d.stage[i] > 0) d.stage[i] = 0;
                add_fx(b, me, X_HJ_DOWN, -1, -1, TF_SIDE, {n[0], n[1], n[2], n[3], n[4], n[5]}); }
      else add_fx(b, me, X_HJ_FEAR, -1, -1, TF_SIDE);
    } break;
  }
}
FX_ON(X_HJ_DOWN, H_OPP_ENTER) { int n[6]; for (int i = 0; i < 6; i++) n[i] = t.a[i]; del_fx(b, me, t); for (int i = 0; i < 6; i++) if (n[i] > 0) drop(b, me, opp(me), i, n[i]); }
FX_ON(X_HJ_FEAR, H_OPP_ENTER) { del_fx(b, me, t); inflict(b, me, opp(me), S_FEAR); }
FX_USE(2545) {}                                                                       // “自身登场时”的部分见 soulgirl_form
FX_USE(1270) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) seal_any(b, opp(me), a[2]); }
FX_USE(839) { const int v = frac(b, me, a[0], 100); pct_dmg(b, me, opp(me), v); heal(b, me, v); }
FX_WHILE(2389, H_POWER) { if (b.cx.atk == me && b.cx.eff < 1.f && has_up(b, me)) b.cx.eff = 1.f; }

// ═════════════════ 坦普瑞 4387（魂印 1606） ═════════════════
// p.w[0]=回合开始时对手处于异常的回合号
SOULMARK(1606, hooks({H_ROUND_START, H_PRIO, H_NEW_END}), sm_1606) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      if (any_st(b, o)) p.w[0] = b.turn; else { p.w[0] = 0; if (P(b, o).hp > 0) pp_sub_all(b, o, 1); }
      break;
    case H_PRIO: if (p.w[0] == b.turn) b.prio[me] += 1; break;
    case H_NEW_END: {
      if (p.hp <= 0) break;
      int z = 0; for (int i = 0; i < 5; i++) z += p.sk[i] && !p.pp[i];
      if (!z) break;
      pp_add_all(b, me, 1); const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got);   // 实际恢复量类月亮（opus936805394643157064）
      if (z >= 3) { dispel(b, me, o); inflict(b, me, o, S_SILENCE); }
    } break;
  }
}
FX_USE(1631) { add_fx(b, me, 1631, a[0] + 1, -1, TF_ROUND, {a[1]}); }                      // 回合数在“回合结束后”之前扣，多记 1 回合正好结算 a0 次
FX_ON(1631, H_TURN_END, H_DEFEATED) {                                        // 阵亡者收不到 H_TURN_END，借被击败时点补上（同一回合只会走到其中一个）
  if (!b.s[me].atk_taken && P(b, opp(me)).hp > 0) pct_dmg(b, me, opp(me), frac(b, opp(me), 1, t.a[0])); }

// ═════════════════ 库坦 4503（魂印 1717） ═════════════════
FX_ON(X_KUTAN_FXOFF, H_PRE) { if (b.cx.atk == opp(me)) b.cx.fx_off = 1; }
FX_ON(X_PPZERO_NEXT, H_USE_END) { if (b.cx.atk == opp(me) && b.cx.slot >= 0) { pp_zero(b, me, opp(me), b.cx.slot); use_cnt(b, me, t); } }
SOULMARK(1717, hooks({H_ROUND_START, H_USE_END, H_BATTLE_END}), sm_1717) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: boost(b, me, 0, 2); boost(b, me, 1, 2); break;
    case H_BATTLE_END: if (p.hp > 0 && !has_up(b, me)) plain(bind_next(b, me, BK_NO_SWITCH, 1, {}, 1717)); break;
    case H_USE_END: {
      if (p.hp <= 0) break;
      bool z = false; for (int i = 0; i < 5; i++) z |= p.sk[i] && !p.pp[i];
      if (!z || inflict(b, me, o, S_BLEED) == INF_OK) break;
      pp_add_all(b, me, 99); plain(bind_next(b, me, X_KUTAN_FXOFF, 1));
    } break;
  }
}
FX_USE(1775) { count_fx(b, me, X_PPZERO_NEXT, a[0]); }

// ═════════════════ 贝狄薇尔 4184（魂印 1580） ═════════════════
constexpr int SK_LIUHU = 38461;                                                     // 流弧幻迹：唯一带 2539 的技能
static int bdw_field(B& b, int me) { const Timed* t = find_fx(b, me, X_BDW_FIELD); return t ? t->a[0] : 0; }
// p.w[0]=对手 PP 消耗 20 倍生效的回合号，p.w[1]=本次登场为切换登场
static void bdw_appear(B& b, int me, Pet& p) {
  const int k = P(b, opp(me)).hp > 500 ? 1 : 2;
  add_fx(b, me, X_BDW_FIELD, 3, -1, TF_ROUND | TF_LOCK | TF_MARK, {k});
  TR("    [%d] 激活%s领域", me, k == 1 ? "机械" : "次元");
  if (p.w[1]) p.w[0] = b.turn;
}
SOULMARK(1580, hooks({H_APPEAR, H_PRE, H_USE_END, H_CAP, H_HEAL_IN, H_BATTLE_END}), sm_1580, 0, hooks({H_HEAL_IN})) {   // 次元领域在它被打倒的那一下仍挡住吸血（ 第 1 局第 13 步）
  const int o = opp(me); const int f = bdw_field(b, me);
  switch (h) {
    case H_APPEAR: p.w[1] = b.s[me].switched; bdw_appear(b, me, p); break;
    case H_PRE: {
      if (b.cx.atk == me) { if (acted_first(b, me)) pp_sub_all(b, o, 2); else pp_zero_rand(b, me, o, 1); }
      else if (b.cx.atk == o && f && carries(b, me, SK_LIUHU)) { const Pet& q = P(b, o); add_fx(b, me, X_BDW_PPSNAP, -1, -1, TF_MARK, {q.pp[0], q.pp[1], q.pp[2], q.pp[3], q.pp[4]}); }
    } break;
    case H_USE_END:
      if (b.cx.atk != o) break;
      if (Timed* t = find_fx(b, me, X_BDW_PPSNAP)) {          // 领域内对手无法通过技能恢复 PP：出手后把涨回来的部分扣掉
        Pet& q = P(b, o); for (int i = 0; i < 5; i++) if (q.pp[i] > t->a[i]) q.pp[i] = (i8)t->a[i];
        del_fx(b, me, *t);
      }
      if (p.w[0] == b.turn && b.cx.slot >= 0) pp_sub(b, o, b.cx.slot, 19);
      break;
    case H_CAP: if (f == 1 && foe_atk(b, me)) dmg_cap(b, p.hpmax * 40 / 100); break;
    case H_HEAL_IN: if (f == 2 && b.hl_tgt == o && b.cx.on && b.cx.atk == o) b.heal_block = 1; break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      const Timed* t = find_fx(b, me, X_BDW_FIELD); if (!t) break;
      if (b.s[me].atk_taken > 0) { if (f == 1) plain(next_fx(b, me, BK_PRIO, 1, {2}, 1580)); else drain_pct(b, me, 1, 3); }
      if (t->turns == 1) { add_shield(b, me, 500); add_cover(b, me, 500); }
    } break;
  }
}
FX_WHILE(2539, H_MASK) { if (b.ev == me && bdw_field(b, me)) b.mk_free[me] = 1; }
FX_USE(2539) {}                                                                       // 被动部分见上与魂印 1580
FX_WHILE(1666, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], bdw_field(b, me) ? a[2] : a[1]); } }
FX_USE(2540) {
  const int k = (b.prio[me] == a[0]) + (b.prio[opp(me)] == a[0]);
  if (k) next_fx(b, me, BK_FOE_PRIO, a[1], {k * a[2]}, 2540);
}
FX_USE(2229) { turns_fx(b, me, 2229, a[0]); if (Timed* k = find_fx(b, me, X_2229W)) del_fx(b, me, *k); add_fx(b, me, X_2229W, a[0], -1, 0); }
FX_ON(2229, H_DMG_PRE) { if (b.cx.atk == me) boost_all(b, me, 1); }
FX_ON(X_2229W, H_DISPELLED, H_UP_LOST) {                                               // 被消除的那一下 2229 自己也没了，所以由不可消除的伴随记号来触发，之后随它一起消失
  if (h == H_DISPELLED && !find_fx(b, me, 2229)) del_fx(b, me, t);
  if (h == H_UP_LOST && b.ev2 > 1) return;                                            // 反转不算
  Pet& p = P(b, me); if (p.hp > 0 && p.sm == 1580) bdw_appear(b, me, p);
}
FX_USE(1635) { heal(b, me, a[0]); add_fx(b, me, X_BDW_FULL, -1, -1, 0, {b.turn + a[1]}); }
FX_ON(X_BDW_FULL, H_ACT_END) { if (b.turn >= t.a[0]) { del_fx(b, me, t); heal_frac(b, me, 1, 1); } }
FX_USE(948) { if (steal_up(b, me, opp(me))) inflict(b, me, opp(me), a[0]); }
FX_USE(1667) { inflict(b, me, opp(me), S_BIND); bind_next(b, me, BK_NO_SWITCH, 2, {}, 1667); }

// ═════════════════ 乌瑞娅 3763（魂印 1816；cv32344346） ═════════════════
// p.v[0]=1：之后登场不再触发山祇恩怜（登场首回合转化成功则清回 0）
FX_ON(X_SHANQI, H_BLOCK) {
  if (!foe_atk(b, me) || b.cx.dmg <= 0) return;
  const int v = b.cx.dmg; block_dmg(b); heal(b, me, v); if (b.turn == t.a[0]) P(b, me).v[0] = 0; del_fx(b, me, t);
}
SOULMARK(1816, hooks({H_APPEAR, H_UP, H_HIT, H_BATTLE_END}), sm_1816) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      if (p.v[0]) add_shield(b, me, 300);
      else {
        p.v[0] = 1;
        add_fx(b, me, E_REFLECT_ST, 1, -1, TF_ROUND | TF_LOCK, {}, 1816);
        add_fx(b, me, X_SHANQI, -1, -1, 0, {b.turn});
      }
      break;
    case H_UP: {
      if (!my_atk(b, me)) break;
      int n = 0; const Side& sd = b.s[me]; for (int i = 0; i < sd.n; i++) n += i != sd.act && sd.pet[i].def >= 0 && !sd.pet[i].gone && !sd.pet[i].dead && sd.pet[i].hp > 0;
      b.cx.up += 20 * n;
    } break;
    case H_HIT: {
      if (!foe_atk(b, me)) break;
      int n = 0; const Side& sd = b.s[o]; for (int i = 0; i < sd.n; i++) n += i != sd.act && sd.pet[i].def >= 0 && !sd.pet[i].gone && (sd.pet[i].dead || sd.pet[i].hp <= 0);
      if (n && chance(b, 20 * n)) b.cx.dodge = 1;
    } break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      const int extra = p.v[0] ? b.s[me].shield + b.s[me].cover : 0;                  // 恩怜用尽后护盾、护罩计入体力与上限
      if (p.hp + extra > P(b, o).hp) add_fx(b, me, E_REFLECT_ST, 2, -1, TF_ROUND | TF_LOCK, {}, 1816);
      else if (p.hp + extra < P(b, o).hp) { const int got = heal(b, me, (p.hpmax + extra) / 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
    } break;
  }
}
FX_USE(1422) { add_cover(b, me, a[0]); add_fx(b, me, 1422, -1, -1, 0, {a[1]}); }
FX_ON(1422, H_COVER_LOST) { const int v = t.a[0]; del_fx(b, me, t); heal(b, me, v); }

// ═════════════════ 爵刻·黑沃德 4454（魂印 1668） ═════════════════
// p.v[0]=爵刻枚数（下场保留）；p.w[0]=本次出手未触发增伤的回合号，p.w[1]=出手时爵刻在身的回合号
SOULMARK(1668, hooks({H_APPEAR, H_PRIO, H_PRE, H_UP, H_USE_END}), sm_1668, 0, hooks({H_USE_END})) {
  switch (h) {
    case H_APPEAR: {
      int n = 1; const Side& sd = b.s[me]; for (int i = 0; i < sd.n; i++) n += i != sd.act && sd.pet[i].def >= 0 && !sd.pet[i].gone && (sd.pet[i].dead || sd.pet[i].hp < sd.pet[i].hpmax);
      p.v[0] = (i16)std::min(6, p.v[0] + n); TR("    [%d] 爵刻 %d 枚", me, p.v[0]);
      inflict(b, me, me, S_BLEED, 100, n);
    } break;
    case H_PRIO: if (p.v[0] > 0) b.prio[me] += 1; break;
    case H_PRE: if (b.cx.atk == me) { p.w[0] = 0; p.w[1] = p.v[0] > 0 ? b.turn : 0; } break;
    case H_UP: if (my_atk(b, me)) { if (chance(b, 40)) b.cx.up += 100; else p.w[0] = b.turn; } break;
    case H_USE_END:
      if (b.cx.atk != me) break;
      if (b.cx.cat != ATTR && p.w[0] == b.turn) { p.w[0] = 0; drain_fix(b, me, rnd(b, 200, 400), true); }
      if (p.w[1] == b.turn && p.v[0] > 0) {
        p.w[1] = 0; drain_pct(b, me, 1, 3, true);
        for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, 100);
        p.v[0]--;
      }
      break;
  }
}
FX_USE(547) { inflict(b, me, opp(me), a[0], 100, a[1]); mark_st(b, me, a[0], a[1]); }      // 自己那一份也过自己的免疫、反弹：有免疫时没有（，），有反弹时弹给对手、回合数重新随机

// ═════════════════ 洛基 4361（魂印 2055；cv45123376） ═════════════════
// p.v[0]=堕恶神祇层数（下场保留），p.v[1]=重置层数；p.w[0]=回合盔检测的最后回合号，p.w[1]=异常转流血生效的回合号
static void loki_narrate(B& b, int me, Pet& p) {                                      // 神诗叙诡（对手攻击结束后）
  const int o = opp(me); if (P(b, o).hp <= 0) return;
  const int v = p.st[SPA] * 20 / 100;
  if (v >= P(b, o).hp) true_dmg(b, me, o, v);
  else if (v > 0) {
    Timed* t = find_fx(b, o, X_ARC); if (!t) t = &mark_fx(b, o, X_ARC, TF_KEEP, {0});
    t->a[0] = (i16)std::min(30000, t->a[0] + v); TR("    [%d] 虚饰弧光 %d", o, t->a[0]);
  }
  Pet& me_on = P(b, me); const int slot = b.cx.slot; if (me_on.hp <= 0 || slot < 0 || slot > 4) return;
  int z[5], n = 0; for (int i = 0; i < 5; i++) if (me_on.sk[i] && !me_on.pp[i]) z[n++] = i;
  if (!n) return;
  const int got = pp_sub(b, o, slot, P(b, o).pp[slot]);
  for (int k = 0; k < n; k++) pp_add(b, me, z[k], got / n + (k < got % n));
}
SOULMARK(2055, hooks({H_APPEAR, H_ROUND_START, H_AFTER, H_BATTLE_END, H_ST_IN}), sm_2055, hooks({H_AFTER})) {
  const bool on = &p == &P(b, me);
  switch (h) {
    case H_AFTER:
      if (!on && p.hp > 0 && b.cx.atk == opp(me) && b.cx.cat != ATTR && p.v[0] < 3) { p.v[0]++; TR("    [%d] 堕恶神祇 %d 层", me, p.v[0]); if (!bench_mute(b)) loki_narrate(b, me, p); }
      break;
    case H_APPEAR:
      p.w[0] = 0; p.w[1] = 0;
      if (p.v[0] > 0) { add_shield(b, me, 100 * p.v[0]); add_cover(b, me, 100 * p.v[0]); }
      if (p.v[0] >= 3) p.w[0] = (i16)(b.turn + 1);
      break;
    case H_ROUND_START: if (p.v[0] > 0 && has_shield(b, me) && b.s[me].cover > 0) p.w[1] = b.turn; break;
    case H_ST_IN:
      if (on && b.st.tgt == me && p.w[1] == b.turn && b.st.id != S_BLEED && !(ST_ATTACH >> b.st.id & 1)) { cure(b, me, bit(b.st.id)); b.st_conv = 1; put_st(b, me, S_BLEED, rnd(b, 2, 3)); }
      break;
    case H_BATTLE_END:
      if (p.hp > 0 && p.w[0] && b.turn <= p.w[0] && ((b.s[me].shield <= 0 && !shield_off(b, me)) || b.s[me].cover <= 0))      // 护盾“消失时”也是护盾额外效果，3 滴蚀砚之泪时失效（术语表、官方 2026-01-16）
        add_fx(b, me, X_LOKI_IMM, 1, -1, TF_ROUND | TF_DELAY | TF_SIDE | TF_LOCK);
      break;
  }
}
FX_ON(X_ARC, H_AFTER, H_DEFEATED) {                                                   // me 为被挂方
  if (h == H_DEFEATED) return;
  if (b.cx.def != me || b.cx.cat == ATTR || b.cx.dealt <= 0) return;
  Pet& q = P(b, me); if (q.hp <= 0 || q.hp >= t.a[0]) return;
  del_fx(b, me, t); TR("    [%d] 虚饰弧光斩杀", me); lose_hp(b, me, q.hp, me, K_COST);
}
FX_ON(X_LOKI_IMM, H_VALID) {
  if (!foe_atk(b, me) || b.cx.invalid || !imm_attack(b)) return;
  const int o = opp(me);
  for (int i = 0; i < b.s[o].nfx; i++) if (b.s[o].fx[i].eid == X_ARC) del_fx(b, o, b.s[o].fx[i]);
  Side& sd = b.s[me]; for (int i = 0; i < sd.n; i++) if (i != sd.act && sd.pet[i].sm == 2055) sd.pet[i].v[0] = sd.pet[i].v[1];
}
FX_WHILE(1795, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)(a[0] + a[1] * P(b, me).v[0]); } }
FX_USE(1796) { const int v = frac(b, opp(me), a[0], 100); if (P(b, me).v[0] >= a[1]) true_dmg(b, me, opp(me), v); else pct_dmg(b, me, opp(me), v); }
FX_USE(1797) { kill_fx(b, me, 1797, {a[0]}); }
FX_ON(1797, H_KILL) { Pet& p = P(b, me); p.v[1] = (i16)std::min(3, p.v[1] + t.a[0]); }
FX_USE(1798) { add_fx(b, me, X_LOKI_CURSE, -1, -1, TF_SIDE, {a[0], a[1], a[2], b.turn + 1}); }
FX_ON(X_LOKI_CURSE, H_NEW_END) {
  if (b.turn < t.a[3]) return;
  const int pct = t.a[0], st = t.a[1], n = t.a[2]; del_fx(b, me, t);
  const int o = opp(me); const bool atk = b.s[o].cat == PHY || b.s[o].cat == SPE;           // 对手用了攻击技能同样算“未触发”（术语表 319；回合流程总表留档 [49]“否则令对手下次属性无效”）
  if (atk || inflict(b, me, o, st, pct) != INF_OK) seal_attr(b, o, n);
}
}  // namespace seer
