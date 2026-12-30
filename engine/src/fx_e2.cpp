// 第 6 批 B 组：见 docs/分工/第6批_说明.md。依据不足的做法记在 docs/近似/e2.md
#include "seer.h"
namespace seer {
namespace {
// 本组私有编号段 5500～5599
enum : int {
  X_SINGULARITY = 5500,   // 未来奇点（下场保留）：a0 层数，最多 3
  X_PARSED = 5501,        // 被逐界苍星解析的技能（挂在苍星身上，下场即解放）：a0 技能表下标
  X_NO_DISPEL = 5502,     // 回合类：自身回合类效果无法被消除
  X_ENTER_HP = 5503, X_ENTER_PP = 5504,   // 己方下只出场精灵回满体力 / PP
  X_SWITCH_RAND = 5505,   // 1510：对手主动切换则回合开始后随机附加异常
  X_THUNDER = 5506, X_DRAGON = 5507,       // 箫澈：免疫下 1 次固定/百分比伤害、攻击伤害
  X_TO_SHIELD = 5508, X_TO_COVER = 5509,   // 箫澈：下 1 次伤害转化为护盾 / 护罩
  X_PRIO_NEXT = 5510,     // 星域之魂 1230：下 1 次自身技能先制 +a0
  X_CORPSE = 5511,        // 奈落伏尸（绑定己方）：a0 具数（上限 6）；a1 对当前对手造成过的伤害；a2 对手下场时待附加给下只的量
  X_POWER2 = 5512,        // 468：回合开始时解除过能力下降，本回合威力翻倍（a0 回合号）
  X_FLAME = 5513,         // 神惧劫炎（绑定自身，下场不保留，按回合，最高 8；不可消除）
  X_ST_BURN = 5514,       // 上古炎兽：下 1 次进入的异常状态转化为 2 回合烧伤
  X_BURN3 = 5515,         // 1268：下回合开始后附加异常（绑定己方）
  X_FIRST823 = 5516,     // 823：下回合必定先出手
  X_FORCE_E2 = 5517,     // 萨芙凯特：本次出手的“强制执行”哨兵（排在己方其它无效来源之后）
  X_SEALATTR_STAY = 5518, // 2111：绑定对手在场精灵，属性技能无效直到其下场
  X_CUT60 = 5519,        // 时空交错：己方下回合受到的攻击伤害减少 60%（绑定己方）
  X_BIND_TRAP = 5520,    // 2403：对手下场时对下只出战精灵执行束缚
  X_ENTER_ST = 5521,     // 2405：对方下只精灵登场时附加异常
  X_BLOCK1 = 5522,       // 1751：抵挡下次受到的攻击
  X_FEAR_COVER = 5523,   // 1809 效果：护罩消失时令对手异常
  X_PCTFIX = 5524,       // 793：下 n 回合出手时附加固定伤害
  X_EXEC = 5525,         // 处决印记：a0=层数（挂在对手精灵身上，场下保留）
  X_SWORD = 5526,        // 己方圣剑：a0=柄数，a1=圣剑重铸中
  X_EXEC_TRUE = 5527,    // 1757：免疫成功后回合结束时附加的真实伤害
  X_CRIT2 = 5528,        // 1851：下 n 次攻击必定打出致命一击
  X_PREY = 5529,         // 狩杀之的（挂在对手精灵身上）
  X_PREY_CUT = 5530,     // 狩杀之的被标记时的体力上限削减：a0=精灵位置，a1=削减量，回合结束后归还
  X_PREY_NEXT = 5531,    // 2279：对方下只出战精灵标记为狩杀之的
  X_PREY_DMG = 5532,     // 2279：下 1 次攻击伤害提升 a0%
  X_ATKPRIO = 5533,      // 481：下 n 回合攻击先制 +a0
  X_REPLAY = 5534,       // 1894：正在再现解析的技能（a0=1 攻击技能，0 属性技能）
  X_LINK_M = 5019,        // 斯布林蒂的“未来链接”（fx_c1）：计作奇点层数，但不能用来免疫异常
};
inline int own_qi(B& b, int me) { const Timed* t = find_fx(b, me, X_SINGULARITY); return t ? t->a[0] : 0; }
inline int qi(B& b, int me) { const Timed* l = find_fx(b, me, X_LINK_M); return std::min(3, own_qi(b, me) + (l ? l->a[0] : 0)); }   // 层数判定用
void qi_add(B& b, int me, int n) { mark_fx(b, me, X_SINGULARITY, TF_KEEP, {std::min(3, own_qi(b, me) + n)}); }
// 被解析的技能在对手当前精灵身上的技能位（没有为 -1）
int parsed_slot(B& b, int me) {
  const Timed* t = find_fx(b, me, X_PARSED); if (!t) return -1;
  for (int i = 0; i < 5; i++) if (P(b, opp(me)).sk[i] == t->a[0]) return i;
  return -1;
}
inline void parse(B& b, int me, const SkillDef* sk) { mark_fx(b, me, X_PARSED, 0, {(int)(sk - SK)}); }
// 奈落伏尸发动一次：吸取对手最大体力 1/6 给己方在场精灵并消耗 1 具；己方在场精灵 0 体力时不发动
void corpse(B& b, int me) {
  Timed* t = find_fx(b, me, X_CORPSE); if (!t || t->a[0] <= 0 || P(b, me).hp <= 0 || P(b, opp(me)).hp <= 0) return;
  t->a[0]--; const i32 before = P(b, opp(me)).hp; drain_pct(b, me, 1, 6);
  if ((t = find_fx(b, me, X_CORPSE))) t->a[1] = (i16)std::min(30000, t->a[1] + std::max<i32>(0, before - P(b, opp(me)).hp));
}
void corpse_fill(B& b, int me) { if (Timed* t = find_fx(b, me, X_CORPSE)) t->a[0] = 6; else add_fx(b, me, X_CORPSE, -1, -1, TF_SIDE | TF_MARK, {6, 0, 0}); }
// 神惧劫炎：没有则获得 turns 回合，已有则回合数 +add
void flame(B& b, int me, int turns, int add) {
  if (Timed* t = find_fx(b, me, X_FLAME)) t->turns = (i8)std::min(8, t->turns + add);
  else if (turns > 0) mark_fx(b, me, X_FLAME, 0).turns = (i8)std::min(8, turns);
}
}  // namespace

// ═════════ 3797 混沌魔眼耶里梅斯 ═════════
FX_USE(1181) { turns_fx(b, me, 1181, a[0], {a[1], a[2], a[3]}); }              // 3 回合内每回合使用技能 70% 害怕，未触发则全属性 -1
FX_ON(1181, H_DMG_PRE) { if (b.cx.atk == me && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) drop_all(b, me, opp(me), t.a[2]); }
FX_WHILE(505, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.crit && b.cx.dealt > 0) heal(b, me, b.cx.dealt * a[0] / 100, true); }

SOULMARK(1936, hooks({H_AFTER, H_HIT, H_PHASE, H_POWER, H_BATTLE_END}), sm_1936, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_AFTER: if (foe_atk(b, me) && b.cx.dealt > 0) drain_fix(b, me, 300); break;                                       // 0 体力时内核只结算伤害、不回血
    case H_HIT: if (foe_atk(b, me) && acted_first(b, me)) b.cx.dodge = 1; break;                                           // 自身先出手
    case H_PHASE: if (b.acting == me && acted_first(b, o)) add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {1}, 1936); break;       // 对手先出手：下回合先制 +1（魂印给的，不可消除）
    case H_POWER: if (my_atk(b, me) && acted_first(b, o)) b.cx.must_crit = 1; break;
    case H_BATTLE_END:
      if (P(b, me).hp <= 0) break;
      if (!b.s[me].atk_taken) inflict(b, me, o, S_CURSE, 50);
      if (acted_first(b, me) && !(b.s[o].acted && b.s[o].cat >= 0 && b.s[o].cat != ATTR)) drain_pct(b, me, 1, 3);
      break;
  }
}

// ═════════ 4450 逐界苍星 ═════════
FX_ON(X_SINGULARITY, H_ST_TRY) {                                                   // 未来奇点：受到异常时移除 1 层并免疫（术语表）
  if (b.st.immune || (ST_ATTACH >> b.st.id & 1) || t.a[0] <= 0) return;
  b.st.immune = 1;
  if (--t.a[0] <= 0) { del_fx(b, me, t); dispel(b, me, opp(me)); clear_up(b, me, opp(me)); }
}
FX_ON(X_NO_DISPEL, H_DISPEL_TRY) { b.deny = 1; }
FX_ON(X_ENTER_HP, H_ENTER) { del_fx(b, me, t); Pet& q = P(b, me); hp_add(b, me, q.hpmax - q.hp); }
FX_ON(X_ENTER_PP, H_ENTER) { del_fx(b, me, t); pp_add_all(b, me, 99); }

FX_WHILE(1887, H_PRIO) { if (qi(b, me) > 0) b.prio[me] += 1; }
FX_USE(1888) { qi_add(b, me, a[0]); }
FX_USE(1889) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) true_dmg(b, me, opp(me), a[2]); }
FX_MISS(1889) { if (b.cx.hit) return; inflict(b, me, opp(me), a[1], a[0]); true_dmg(b, me, opp(me), a[2] * 2); }
FX_USE(1884) { react_fx(b, me, 1884, a[0], {a[1]}); }
FX_ON(1884, H_PRE) { if (foe_atk(b, me)) pp_sub_all(b, opp(me), t.a[0]); }
FX_USE(1890) { add_fx(b, me, 1890, a[0], -1, TF_ROUND, {a[1], a[2]}); }            // 节点总表 02[45]：后出手不延续
FX_ON(1890, H_PRE) { if (b.cx.def == me && b.cx.cat == ATTR) { const int n2 = t.a[0], pct = t.a[1]; const i16 x[2] = {(i16)n2, (i16)pct}; EFF[1121].use(b, me, x, 2); } }
FX_USE(1891) { boost_all(b, me, a[0] * (parsed_slot(b, me) >= 0 ? 2 : 1)); }
FX_WHILE(1893, H_POWER) { if (b.cx.atk != me) return; static const float K[4] = {1.f, 1.25f, 1.5f, 2.f}; b.cx.eff = std::max(b.cx.eff, K[qi(b, me)]); }
FX_USE(1896) {
  const int o = opp(me), k = parsed_slot(b, me);
  if (k >= 0) pp_zero(b, me, o, k); else if (const SkillDef* sk = chosen(b, o)) parse(b, me, sk);
}
FX_USE(1811) { kill_fx(b, me, 1811, {a[0]}); }
FX_ON(1811, H_KILL) { add_fx(b, me, X_NO_DISPEL, t.a[0], -1, TF_ROUND); }

// 彼空·根源重释：换成所解析的技能（类型、属性、威力、命中、致命、效果全部用它的），先制在选择时已按本技能算好，所以它的先制效果无从生效
namespace { void no_replay(B& b, int me, const i16*, int) { true_dmg(b, me, opp(me), 300); heal(b, me, 300, true); } }
FX_WHILE(1894, H_PHASE) {
  Use& c = b.cx; const Timed* t = find_fx(b, me, X_PARSED); if (c.atk != me || !t || SK[t->a[0]].id == c.sk->id) return;
  const SkillDef& s = SK[t->a[0]]; c.sk = &s; c.cat = s.cat; c.type = s.type; c.power = s.power; c.hits = s.hits; c.crit16 = s.crit16;
  add_fx(b, me, X_REPLAY, -1, -1, TF_ONCE, {s.cat != ATTR}); TR("    再现 #%d", s.id);
}
FX_USE(1894) { no_replay(b, me, a, n); }                                                 // 还没解析或解析到同名技能；固有效果，没命中也执行
FX_MISS(1894) { no_replay(b, me, a, n); }
FX_ON(X_REPLAY, H_UP, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  if (h == H_UP) { if (t.a[0] && my_atk(b, me)) b.cx.up += 50; }
  else if (!t.a[0]) for (int i = 0; i < 5; i++) if (i != b.cx.slot && P(b, me).sk[i]) pp_add(b, me, i, 1);
}

// w0 本次登场已见过对手首次出手；w2 本回合星烁层数；w3 星辉（1 先制、2 加属性）
SOULMARK(1664, hooks({H_ROUND_START, H_PRIO, H_SPEED, H_PRE, H_POWER, H_USE_END, H_BATTLE_END, H_MASK, H_LEAVE}), sm_1664, 0, hooks({H_LEAVE, H_MASK})) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      p.w[2] = (i16)qi(b, me); p.w[3] = 0; b.s[o].sh_off = p.w[2] >= 2;                 // 当回合对手的护盾效果失效
      const u8 sv = b.ign_up[o]; if (p.w[2] >= 1) b.ign_up[o] |= 1 << SPEED;
      if (stat_val(b, me, SPEED) > stat_val(b, o, SPEED)) p.w[3] |= 1;
      b.ign_up[o] = sv;
      if (P(b, me).hp > P(b, o).hp) p.w[3] |= 2;
      break;
    }
    case H_PRIO: if (p.w[3] & 1) b.prio[me] += 1; break;
    case H_SPEED:
      if (p.w[2] >= 1) b.ign_up[o] |= 1 << SPEED;
      if (p.w[2] >= 3 && b.prio[o] > 3) b.prio[o] = 3;
      break;
    case H_PRE:
      if (p.w[2] >= 1) b.ign_up[o] |= 1 << SPEED;
      if (b.cx.atk == me) { if (p.w[2] >= 2) b.cx.no_pp = 1; }
      else if (!p.w[0]) { p.w[0] = 1; if (parsed_slot(b, me) < 0) { parse(b, me, b.cx.sk); qi_add(b, me, 1); } }
      break;
    case H_POWER: if (p.w[2] >= 1 && my_atk(b, me)) b.cx.stab = std::max(b.cx.stab, 1.5f); break;
    case H_USE_END: if (p.w[2] >= 3 && b.cx.atk == me) for (int i = 0; i < 4; i++) if (P(b, me).sk[i]) pp_add(b, me, i, 1); break;
    case H_BATTLE_END: if (p.w[3] & 2) boost_all(b, me, 1); break;
    case H_MASK: {
      const Timed* t = b.ev == o && P(b, me).hp > 0 ? find_fx(b, me, X_PARSED) : nullptr;
      if (t) for (int i = 0; i < 5; i++) if (P(b, o).sk[i] == t->a[0]) b.mk_seal[o] |= (u8)(1 << i);
      break;
    }
    case H_LEAVE: {                                                                // 星别：解放所解析的技能
      const Timed* t = find_fx(b, me, X_PARSED); if (!t) break;
      const bool attr = SK[t->a[0]].cat == ATTR;
      if (p.hp <= 0) { if (!bench_ally(b, me)) add_fx(b, me, attr ? X_ENTER_PP : X_ENTER_HP, -1, -1, TF_SIDE); }
      else if (attr) pp_add_all(b, me, 1); else heal_frac(b, me, 1, 3);
      break;
    }
  }
}

// ═════════ 4915 西曼德妮（魂印 2108） ═════════
FX_USE(1510) { add_fx(b, me, X_SWITCH_RAND, a[0] + 1, -1, TF_ROUND | TF_SIDE, {a[1], a[2]}); }   // 写法同 1600 的切换陷阱
FX_ON(X_SWITCH_RAND, H_ROUND_START) { if (b.s[opp(me)].switched) rand_st(b, me, t.a[1], t.a[0]); }
FX_WHILE(1956, H_PRIO) { if (!any_st(b, opp(me))) b.prio[me] += 1; }

// v0 记录的异常（编号+1）；v1 记录的技能类型（Cat+1）；v2 将受到致死伤害；v3 已退出事象观测
// w0 登场首回合；w1、w2 首回合已记到异常 / 对手技能类型；w3 “下回合使用技能时附加百分比伤害”的回合号
SOULMARK(2108, hooks({H_ROUND_START, H_APPEAR, H_LETHAL, H_HURT, H_DEATH, H_ST_IN, H_PRE, H_ONHIT, H_USE_END, H_BATTLE_END, H_NEW_END, H_TURN_END}), sm_2108, 0, 0) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.v[2] = 0; break;                                      // 上回合到 0 后又被别的效果奶回来：标记作废
    case H_APPEAR: p.w[0] = 1; p.w[1] = p.w[2] = 0; p.v[0] = p.v[1] = 0; break;   // 每次登场重新记录（魂印“自身登场之后，记录当回合…”；实战 ：换回场后没记到异常，不凝滞）
    case H_LETHAL: if (!p.v[3] && b.le.kind != K_KILL && b.le.kind != K_COST) p.v[2] = 1; break;
    case H_HURT: if (p.hp > 0) p.v[2] = 0; break;
    case H_DEATH:
      if (p.v[3] || !p.v[2] || p.hp > 0) { p.v[2] = 0; break; }               // 被别的效果先救活：标记作废，否则之后被秒杀会误复活
      p.v[3] = 1; p.v[2] = 0; clear_up(b, me, o); dispel(b, me, o); revive(b, me, p.hpmax, true);
      break;
    case H_ST_IN:
      if (p.v[3]) break;
      if (b.st.tgt == me) { if (p.w[0] && !p.w[1]) { p.w[1] = 1; p.v[0] = (i16)(b.st.id + 1); } }
      else if (!p.v[0]) p.v[0] = (i16)(b.st.id + 1);                    // 事象观测：没有记录时记对手进入的异常
      break;
    case H_PRE:
      if (b.cx.atk == o && p.w[0] && !p.w[2] && !p.v[3]) { p.w[2] = 1; p.v[1] = (i16)(b.cx.cat + 1); }
      if (b.cx.atk == me && p.w[3] == b.turn) pct_dmg(b, me, o, panel_val(b, me, SPA) * 60 / 100);
      break;
    case H_ONHIT:
      if (b.cx.atk != me) break;
      if (p.v[3]) break;                                                          // 退出事象观测后第二段（记录、附加、凝滞）整段失效，只剩第三段（opus1219811299519627270 评论 2026-07-01；）
      if (p.v[0] && !(p.v[1] == b.cx.cat + 1 && inflict(b, me, o, p.v[0] - 1) == INF_OK)) inflict(b, me, me, S_STAGNATE);   // 还没记到异常时不凝滞（，）
      break;
    case H_USE_END: if (b.cx.atk == me && !p.v[3]) p.v[1] = (i16)(b.cx.cat + 1); break;   // 实际为无条件记录（opus1219811299519627270）
    case H_BATTLE_END:
      if (p.hp <= 0) break;
      if (any_st(b, o)) { boost(b, me, SPA, 1); boost(b, me, SPEED, 1); p.w[3] = (i16)(b.turn + 1); }
      else { heal_frac(b, me, 1, 3); add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {1}, 2108); }
      break;
    case H_NEW_END: if (p.w[0] && p.w[1]) cure(b, me); break;
    case H_TURN_END: p.w[0] = 0; break;
  }
}

// ═════════ 4496 箫澈（魂印 1711） ═════════
FX_ON(X_THUNDER, H_PINK_IMM) { if (!b.pk.immune && !b.pk.reflect && b.pk.amt > 0) { b.pk.immune = 1; use_cnt(b, me, t); } }
FX_ON(X_DRAGON, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { block_dmg(b); use_cnt(b, me, t); } }
FX_USE(1768) { count_fx(b, me, X_TO_SHIELD, a[0], {a[1]}); }
FX_ON(X_TO_SHIELD, H_BLOCK, H_XDMG) {                                              // 节点总表 03[252]，响应属性伤害
  if (h == H_BLOCK) { if (!foe_atk(b, me) || b.cx.dmg <= 0) return; add_shield(b, me, std::min<i32>(b.cx.dmg, t.a[0])); block_dmg(b); }
  else { if (b.xd.tgt != me || b.xd.kind != K_TYPED || b.xd.amt <= 0) return; add_shield(b, me, std::min<i32>(b.xd.amt, t.a[0])); b.xd.amt = 0; }
  use_cnt(b, me, t);
}
FX_USE(1961) { count_fx(b, me, X_TO_COVER, a[0], {a[1]}); }
FX_ON(X_TO_COVER, H_PINK_IN) { if (b.pk.amt <= 0) return; add_cover(b, me, std::min<i32>(b.pk.amt, t.a[0])); b.pk.amt = 0; use_cnt(b, me, t); }
FX_USE(1835) { boost_all(b, opp(me), a[0]); }
FX_USE(1923) { react_fx(b, me, 4306, a[0], {}, 1923); }
FX_USE(847) { reshield(b, me, 847, a[0]); add_fx(b, me, 847, -1, -1, 0, {}); }
FX_ON(847, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_WHILE(1782, H_PRIO) { if (has_shield(b, me)) b.prio[me] += 2; }
FX_WHILE(1870, H_UP) { if (my_atk(b, me) && fx_ok(b) && has_cover(b, me)) dmg_up(b, 100); }

SOULMARK(1711, hooks({H_HURT, H_BATTLE_END}), sm_1711) {
  const int o = opp(me);
  if (p.hp <= 0) return;
  if (h == H_HURT) {
    if (b.hu.amt < 300) return;
    if (b.hu.kind == K_ATK) { count_fx(b, me, X_THUNDER, 1); pct_max(b, me, o, 1, 3); }                  // 哀霆之声
    else if (b.hu.kind == K_FIX || b.hu.kind == K_PCT) { count_fx(b, me, X_DRAGON, 1); heal_frac(b, me, 1, 3); }   // 悲龙之鸣
  } else {
    if (b.s[me].atk_taken || b.s[me].pink_taken) return;
    bool ok = dispel(b, me, o) > 0; ok |= clear_up(b, me, o) > 0;
    if (ok) inflict(b, me, o, rnd(b, 2) ? S_FEAR : S_PARA);
  }
}

// ═════════ 3430 星域之魂（魂印 744） ═════════
FX_USE(1230) { if (P(b, me).hp < P(b, opp(me)).hp) count_fx(b, me, X_PRIO_NEXT, a[0], {a[1]}); }
FX_ON(X_PRIO_NEXT, H_PRIO, H_PRE) { if (h == H_PRIO) b.prio[me] += t.a[0]; else if (b.cx.atk == me) use_cnt(b, me, t); }   // 在使用时（FX_USE 之前）消耗
FX_USE(853) { pct_dmg(b, me, opp(me), (P(b, me).hpmax + panel_val(b, me, SPEED)) * used_pct(b, me, a[0], a[1], a[2]) / 100); }

// w0 本回合回合开始时的判定（1 减伤 30、2 减伤 80、4 使用技能后秒杀、8 已使用技能）；w1 本回合用过的技能（1 攻击、2 属性），w2 本回合生效的免疫（1 物理、2 特殊）
SOULMARK(744, hooks({H_ROUND_START, H_VALID, H_DOWN, H_AFTER, H_ACT_END}), sm_744) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[2] = p.w[1]; p.w[1] = 0; p.w[0] = 0; if (!any_st(b, me)) break;
      p.w[0] = P(b, me).hp < P(b, o).hp ? 2 : 1; if (hp_below(b, me, 3, 10)) p.w[0] |= 4;
      break;
    case H_VALID:
      if (foe_atk(b, me) && !b.cx.invalid && ((b.cx.cat == PHY && (p.w[2] & 1)) || (b.cx.cat == SPE && (p.w[2] & 2)))) imm_attack(b);
      break;
    case H_DOWN: if (foe_atk(b, me) && (p.w[0] & 3)) b.cx.down += p.w[0] & 2 ? 80 : 30; break;
    case H_AFTER:
      if (b.cx.atk != me) break;
      p.w[1] |= b.cx.cat == ATTR ? 2 : 1;
      if (p.w[0] & 4) p.w[0] |= 8;
      break;
    case H_ACT_END:
      if (b.acting != me || !(p.w[0] & 8) || p.hp <= 0) break;
      p.w[0] &= ~12; kill(b, me, o);
      for (int i = 0; i < 5; i++) if (P(b, me).sk[i]) pp_zero(b, me, me, i);
      dispel(b, me, me);
      break;
  }
}

// ═════════ 3592 幽冥帝尊·修罗（魂印 2169） ═════════
FX_ON(X_CORPSE, H_PP_ZERO, H_OPP_ENTER, H_HURT) {
  const int o = opp(me);
  if (h == H_PP_ZERO) { if (b.ev2 == o) corpse(b, me); }
  else if (h == H_OPP_ENTER && t.a[1] > 0) {                                        // 对手换了精灵：之前每受到 1 点伏尸伤害，下只被吸取 1 点（附加百分比伤害）
    const i32 v = t.a[1]; t.a[1] = 0; const i32 before = P(b, o).hp; pct_dmg(b, me, o, v);
    if (P(b, me).hp > 0) heal(b, me, std::max<i32>(0, before - P(b, o).hp));                // 回给己方在场精灵，不限修罗（作者回答 2026-11-21）
  }
}
FX_USE(1024) { react_fx(b, me, 1024, a[0], {a[1], a[2], 0, 0}); }                   // a2 记录未挡下的攻击伤害量，a3 本次攻击是否未触发
FX_ON(1024, H_HIT, H_BLOCK, H_AFTER, H_NEW_END) {
  if (h == H_NEW_END) { if (t.a[2] > 0) { const int v = t.a[2]; t.a[2] = 0; pct_dmg(b, me, opp(me), v * t.a[1] / 100); } return; }
  if (!foe_atk(b, me)) return;
  if (h == H_HIT) t.a[3] = 1;
  else if (h == H_BLOCK) { if (b.cx.dmg > 0 && chance(b, t.a[0])) { block_dmg(b); t.a[3] = 0; } }
  else if (t.a[3] && b.cx.dealt > 0) { t.a[2] = (i16)std::min<i32>(30000, t.a[2] + b.cx.dealt); t.a[3] = 0; }
}
FX_WHILE(468, H_PRIO, H_POWER) {
  if (h == H_PRIO) { if (has_down(b, me) && clear_down(b, me) > 0) add_fx(b, me, X_POWER2, 1, -1, 0, {b.turn}); }
  else if (b.cx.atk == me) { const Timed* t = find_fx(b, me, X_POWER2); if (t && t->a[0] == b.turn) dbl_dmg(b); }
}

inline int lost_pct_steps(B& b, int me, int step) { const Pet& p = P(b, me); return (p.hpmax - p.hp) * 100 / std::max<int>(1, p.hpmax * step); }
SOULMARK(2169, hooks({H_GAME_START, H_APPEAR, H_PRIO, H_UP, H_DOWN, H_USE_END}), sm_2169, hooks({H_GAME_START}), 0) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: case H_APPEAR: corpse_fill(b, me); break;
    case H_PRIO: b.prio[me] += std::max(0, 3 - lost_pct_steps(b, me, 20)); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 30 + 30 * lost_pct_steps(b, me, 40); break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 30 + 30 * lost_pct_steps(b, me, 40); break;
    case H_USE_END: {
      if (b.cx.atk != me || p.hp <= 0) break;
      const i32 before = P(b, o).hp; corpse(b, me);
      if (P(b, o).hp >= before) inflict(b, me, o, S_PARA);
      break;
    }
  }
}

// ═════════ 4875 永烬劫炎·上古炎兽（魂印 2062） ═════════
FX_ON(X_FLAME, H_PRIO, H_UP, H_PRE, H_TURN_END) {
  const int o = opp(me);
  if (h == H_PRIO) b.prio[me] += 2;
  else if (h == H_UP) { if (my_atk(b, me)) b.cx.up += 100; }
  else if (h == H_PRE) {                                                            // 自身先出手时：回合数 -1、对手烧伤回合 +1
    if (b.cx.atk != me || !b.cx.acted_first) return;
    Pet& q = P(b, o); if (q.stmask >> S_BURN & 1) q.status[S_BURN] = (i8)std::min(127, q.status[S_BURN] + 1);
    if (--t.turns <= 0) del_fx(b, me, t);
  } else {                                                                          // 回合结束后：对手对应技能位的已损失 PP 调到与自身相同
    for (int i = 0; i < 5; i++) { const Pet& p = P(b, me); const Pet& q = P(b, o); if (!p.sk[i] || !q.sk[i]) continue; const int d = (p.ppmax[i] - p.pp[i]) - (q.ppmax[i] - q.pp[i]); if (d > 0) pp_sub(b, o, i, d); }
  }
}
FX_ON(X_ST_BURN, H_ST_IN) {
  if (b.st.tgt != me || (ST_ATTACH >> b.st.id & 1)) return;
  const int id = b.st.id; use_cnt(b, me, t); cure(b, me, bit(id)); b.st_conv = 1; put_st(b, me, S_BURN, 2);
}
SOULMARK(2062, hooks({H_PRE, H_BATTLE_END}), sm_2062) {
  const int o = opp(me);
  switch (h) {
    case H_PRE:
      if (!foe_atk(b, me)) break;
      if (inflict(b, me, o, S_BURN) != INF_OK) { dispel(b, me, o); if (!has_st(b, me, S_BURN)) count_fx(b, me, X_ST_BURN, 1); }   // cv45999138：整条只在烧伤未触发时有收益
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      if (has_st(b, o, S_BURN)) { flame(b, me, 3, 1); break; }
      const int got = heal_frac(b, me, 1, 3); const i32 before = P(b, o).hp; if (got > 0) pct_dmg(b, me, o, got);   // 实际恢复量类月亮（opus936805394643157064）
      if (P(b, o).hp >= before) add_shield(b, me, frac(b, me, 1, 3));
      break;
    }
  }
}
FX_USE(1606) { if (reverse_down(b, me)) drain_pct(b, me, 1, a[0]); }
FX_MISS(2418) { if (b.cx.hit) return; const int v = frac(b, opp(me), 1, 3); add_shield(b, me, v); add_cover(b, me, v); }
FX_USE(783) { react_fx(b, me, 783, a[0], {a[1]}); }
FX_ON(783, H_UP_LOST) { if (b.ev2 != 2) pct_max(b, me, opp(me), 1, t.a[0]); }
FX_USE(1676) { turns_fx(b, me, 1676, a[0], {a[1], a[2], a[3]}); }
FX_ON(1676, H_DMG_PRE) { if (b.cx.atk == me && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) boost_all(b, me, t.a[2]); }
FX_USE(2198) { if (has_shield(b, me) || has_shield(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(2199) { if (has_cover(b, me) || has_cover(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(909) { if (acted_first(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) fix_dmg(b, me, opp(me), a[2]); }
FX_USE(919) { if (!acted_first(b, me)) next_fx(b, me, E_SEAL_ATTR_T, a[0], {}, 919); }
FX_USE(1268) { kill_fx(b, me, 1268, {a[0]}); }
FX_ON(1268, H_KILL) { add_fx(b, me, X_BURN3, -1, -1, TF_SIDE, {t.a[0]}); }
FX_ON(X_BURN3, H_ROUND_START) {
  const int k = t.a[0]; del_fx(b, me, t); rand_st(b, me, k, 100, bit(S_BURN) | bit(S_FROSTBITE) | bit(S_POISON));
}
FX_USE(2419) {                                                                     // cv45999138：减疗比例 =（解除的异常数-其中烧伤）/解除的异常数
  int all = 0, other = 0, burn = 0;
  for (int s : {me, opp(me)}) {
    const u64 m = P(b, s).stmask & ~ST_ATTACH; const int bt = m >> S_BURN & 1 ? P(b, s).status[S_BURN] : 0;
    if (!cure(b, s, m)) continue;
    const u64 gone = m & ~P(b, s).stmask; all += __builtin_popcountll(gone); other += __builtin_popcountll(gone & ~bit(S_BURN)); if (gone >> S_BURN & 1) burn += bt;
  }
  if (!all) return;
  if (other) react_fx(b, me, 2419, 2, {other * 100 / all});
  if (burn) flame(b, me, burn, burn);
}
FX_ON(2419, H_HEAL_IN) { if (b.hl_tgt == opp(me)) heal_less(b, t.a[0]); }

// ═════════ 3665 厉魇魔王·咤克斯（魂印 951） ═════════
FX_USE(1361) {
  const int o = opp(me); const bool had = has_up(b, o);
  if (clear_up(b, me, o)) heal_frac(b, me, 1, 1);
  if (!had) react_fx(b, me, E_NO_SELF_HEAL, a[0], {}, 1361);
}
// v0 本场击败数（自身）
SOULMARK(951, hooks({H_PRE, H_AFTER, H_UP, H_DOWN, H_KILL}), sm_951) {
  const int o = opp(me), n = p.v[0];
  switch (h) {
    case H_PRE: if (foe_atk(b, me) && full_hp(b, me)) add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {3}, 951); break;   // 满体力受击：下回合先制 +3
    case H_AFTER:
      if (foe_atk(b, me) && b.cx.hit && p.hp > 0 && !full_hp(b, me)) heal_frac(b, me, 1, 3);               // 节点总表 04[55]：伤害后判定未满体力
      else if (my_atk(b, me) && b.cx.hit && P(b, o).hp > 0 && chance(b, 15 + 3 * n)) kill(b, me, o);
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 20 + 10 * n; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 20 + 10 * n; break;
    case H_KILL: p.v[0]++; break;
  }
}

// ═════════ 2887 雷神·雷伊（魂印 310） ═════════
FX_USE(823) { kill_fx(b, me, 823, {a[0]}); }
FX_ON(823, H_NOT_KILL) { next_fx(b, me, X_FIRST823, t.a[0]); }
FX_ON(X_FIRST823, H_FIRST) { if (b.s[me].chose) must_first(b, me, 8); }                    // 必先 8 级（docs/机制/02）
FX_USE(583) { pp_zero_rand(b, me, opp(me), a[0]); }
FX_USE(824) { if (!has_st(b, opp(me), a[0])) drain_pct(b, me, 1, a[1]); }
FX_WHILE(102, H_POWER) { if (b.cx.atk == me && has_st(b, opp(me), S_PARA)) dbl_dmg(b); }
SOULMARK(310, hooks({H_ONHIT, H_AFTER}), sm_310, 0, hooks({H_AFTER})) {
  if (h == H_ONHIT) { if (b.cx.atk == me) inflict(b, me, opp(me), S_PARA, 35); }
  else if (my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt / 4, true);
}

// ═════════ 3142 王·雷伊（魂印 527） ═════════
FX_USE(981) {
  int up = 0; for (int i = 0; i < 6; i++) up += P(b, me).stage[i] > 0;
  typed_dmg(b, me, opp(me), a[0] * (100 + a[1] * up) / 100, b.cx.type);
}
FX_USE(983) { kill_fx(b, me, 983, {a[0]}); }
FX_ON(983, H_NOT_KILL) { boost_all(b, me, t.a[0]); }
// 对手身上的回合类效果（含我方绑定到对手的）回合数改为 1
void round_to_one(B& b, int me) {
  for (int k = 0; k < 2; k++) {
    Side& s = b.s[k ? me : opp(me)];
    for (int i = 0; i < s.nfx; i++) { Timed& t = s.fx[i]; if (t.eid && (t.fl & TF_ROUND) && !!(t.fl & TF_FOE) == (k == 1) && (k == 1 || (t.fl & TF_SIDE) || t.who == s.act) && t.turns > 1) t.turns = 1; }
  }
}
// w0 本回合开始时的体力比较：1 高于对手，2 低于对手
SOULMARK(527, hooks({H_ROUND_START, H_TURN_END, H_DISPEL_TRY}), sm_527) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      steal_up(b, me, o); round_to_one(b, me);
      p.w[0] = P(b, me).hp > P(b, o).hp ? 1 : P(b, me).hp < P(b, o).hp ? 2 : 0;
      break;
    case H_TURN_END:                                                               // 节点总表 05[89]、05[91]：先加自身、后吸取
      if (p.hp <= 0) break;
      if (p.w[0] == 1) { boost(b, me, ATK, 2); boost(b, me, SPEED, 1); boost(b, me, ACC, 1); }
      steal_up(b, me, o);
      break;
    case H_DISPEL_TRY: if (p.w[0] == 2) b.deny = 1; break;
  }
}

// ═════════ 4604 萨芙凯特（魂印 1809） ═════════
NOOP(2111) NOOP(2112) NOOP(2113) NOOP(2114) NOOP(2115)      // 崩溃效果和“第五技能不崩溃”由魂印按技能效果号处理
FX_USE(1169) { if (any_st(b, me)) add_fx(b, me, 1169, -1, -1, 0, {a[0]}); }
FX_ON(1169, H_UP, H_TURN_END) {
  if (h == H_UP) { if (my_atk(b, me)) dmg_up(b, t.a[0]); }
  else { del_fx(b, me, t); cure(b, me); }                                          // 节点总表 05[93]
}
FX_USE(1832) { react_fx(b, me, 1832, a[0], {a[1]}); }
FX_WHILE(1832, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt > a[2]) if (Timed* t = find_fx(b, me, 1832)) t->turns = (i8)(t->turns + a[3]); }
FX_ON(1832, H_HIT) { if (foe_atk(b, me) && chance(b, t.a[0])) b.cx.dodge = 1; }
FX_ON(X_FORCE_E2, H_VALID) {
  if (b.cx.atk != me) return;
  if (b.cx.invalid || b.cx.fx_off || b.cx.no_atk) { b.force_hit(); P(b, me).w[0] = 1; TR("    [%d] 强制执行", me); }
  del_fx(b, me, t);
}
FX_ON(X_SEALATTR_STAY, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) invalid_skill(b); }

// 技能 s 崩溃：有未来指令则消耗 1 道抵消；否则本场不可再用，并触发它的崩溃效果
void crash(B& b, int me, Pet& p, int s) {
  if (p.v[0] > 0) { p.v[0]--; TR("    [%d] 未来指令抵消崩溃，剩 %d", me, p.v[0]); return; }
  p.v[1] |= (i16)(1 << s); TR("    [%d] 技能%d 崩溃", me, s + 1);
  const SkillDef& d = SK[p.sk[s]];
  for (int i = 0; i < d.ne; i++) switch (EU[d.e0 + i].eid) {
    case 2111: add_fx(b, me, X_SEALATTR_STAY, -1, -1, TF_FOE | TF_MARK); break;
    case 2112: p.v[2] |= 1; break;
    case 2113: p.v[2] |= 2; break;
    case 2114: p.v[0] = (i16)std::min(3, p.v[0] + 2); break;
    default: break;
  }
}
// 最终指令：自身消耗全部体力并消逝，消除对手回合类、能力提升，附加自身面板六项之和的伤害（“能力值”含体力、不计能力等级：BWIKI 对战机制 2026-12；无为觉者同口径）（打不死对手，留 1 点）
FX_ON(2115, H_ACT_END) {
  del_fx(b, me, t);
  if (P(b, opp(me)).hp <= 0) return;
  TR("    [%d] 额外行动：最终指令", me);
  const int o = opp(me); int sum = P(b, me).hpmax0; for (int i = 0; i < 5; i++) sum += P(b, me).st[i];
  hp_zero(b, me, me); vanish(b, me, b.s[me].act);
  dispel(b, me, o); clear_up(b, me, o);
  typed_dmg(b, me, o, sum, SK[skill_index(37114)].type, true);  // 固定为水·次元，克制和减免后留 1
}
// v0 未来指令道数；v1 已崩溃技能位；v2 崩溃得到的常驻效果（1 免控、2 先制+1）；v4、v5 最近两次使用的技能威力，v6、v7 各自累计到哪一回合
// w0 本次出手是强制执行
SOULMARK(1809, hooks({H_GAME_START, H_PRIO, H_PRE, H_VALID, H_POWER, H_UP, H_ONHIT, H_USE_END, H_MASK, H_ST_TRY}), sm_1809, hooks({H_GAME_START}), hooks({H_USE_END})) {
  const int o = opp(me);
  if (h == H_GAME_START) { p.v[0] = 3; return; }
  const Timed* link = find_fx(b, me, X_LINK_M); const int n = p.v[0] + (link ? link->a[0] : 0);      // 未来链接计作指令道数（不能抵消崩溃）
  switch (h) {
    case H_PRIO: if (p.v[2] & 2) b.prio[me] += 1; if (n >= 1 && stat_val(b, me, SPEED) > stat_val(b, o, SPEED)) b.prio[me] += 1; break;
    case H_PRE:
      if (b.cx.atk != me) break;
      p.w[0] = 0; b.cx.must_hit = 1;
      if (n >= 3 && b.cx.cat != ATTR) b.cx.ign_shield = 1;
      if (n >= 2) { b.ign_up[o] = 63; b.ign_dn[me] = 63; }
      break;
    case H_VALID: if (b.cx.atk == me) { if (Timed* t = find_fx(b, me, X_FORCE_E2)) del_fx(b, me, *t); add_fx(b, me, X_FORCE_E2, -1, -1, 0); } break;
    case H_POWER: if (my_atk(b, me) && n >= 3) b.cx.eff = std::max(b.cx.eff, 1.f); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 40 * __builtin_popcount((unsigned)p.v[1]); break;
    case H_ONHIT: if (b.cx.atk == me && (b.cx.fx_off || b.cx.no_atk)) { b.force_hit(); p.w[0] = 1; TR("    [%d] 强制执行", me); } break;
    case H_USE_END: {
      if (b.cx.atk != me) break;
      const int slot = b.cx.slot, power = std::max<int>(0, b.cx.sk->power);
      int amt = power; for (int k = 0; k < 2; k++) if (p.v[6 + k] >= b.turn && p.v[6 + k] < b.turn + 2) amt += p.v[4 + k];
      if (amt > 0) { const i32 before = P(b, o).hp; drain_fix(b, me, amt, true); if (b.hp_kept(o, before)) true_dmg(b, me, o, amt); }
      if (P(b, o).hp > 0) { p.v[4] = p.v[5]; p.v[6] = p.v[7]; p.v[5] = (i16)power; p.v[7] = (i16)(b.turn + 2); }      // 击败对手则本次不记
      if (!p.w[0] || slot < 0) break;
      p.w[0] = 0;
      bool fifth = false; for (int i = 0; i < b.cx.sk->ne; i++) fifth |= EU[b.cx.sk->e0 + i].eid == 2115;
      if (!fifth) { crash(b, me, p, slot); break; }
      int k = -1; for (int i = 0; i < 5 && k < 0; i++) if (i != slot && p.sk[i] && !(p.v[1] >> i & 1)) k = i;
      if (k >= 0) crash(b, me, p, k); else if (P(b, o).hp > 0 && p.hp > 0) add_fx(b, me, 2115, -1, -1, TF_ONCE);
      break;
    }
    case H_MASK: if (b.ev == me) { b.mk_seal[me] |= (u8)p.v[1]; if (n >= 1) b.mk_free[me] = 1; } break;
    case H_ST_TRY: if ((p.v[2] & 1) && (ST_CTRL >> b.st.id & 1)) b.st.immune = 1; break;
  }
}

// ═════════ 4865 超维·瑞泽（魂印 2050） ═════════
FX_ON(X_CUT60, H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }
SOULMARK(2050, hooks({H_PRE, H_AFTER, H_BATTLE_END, H_NEW_END}), sm_2050) {
  const int o = opp(me);
  switch (h) {
    case H_PRE:                                                                    // 时空加速：攻击时附加（cv44971395）
      if (!my_atk(b, me)) break;
      pct_dmg(b, me, o, panel_val(b, me, SPEED) * 60 / 100);
      if (b.pk.landed) p.w[0] = 1;                                                  // 时空交错的前提：本回合对手是否受到过时空加速
      add_fx(b, me, BK_PRIO, 2, -1, TF_DELAY, {1}, 2050 + (b.turn & 1));            // 两次触发的先制各算各的
      break;
    case H_AFTER: {                                                                 // 时空乱流
      if (!foe_atk(b, me) || b.cx.dealt <= 0) break;
      Side& f = b.s[o]; i32 sum = 0; for (int i = 0; i < f.n; i++) if (f.pet[i].dead && !f.pet[i].gone) sum += f.pet[i].hpmax;
      if ((i64)b.cx.dealt * 100 <= (i64)sum * 60) break;
      for (int i = 0; i < f.n; i++) if (f.pet[i].dead && !f.pet[i].gone && i != f.act) vanish(b, o, i);
      break;
    }
    case H_BATTLE_END: {                                                            // 时空折跃：0 体力不触发
      if (p.hp <= 0) break;
      const i32 v = heal(b, me, (p.hpmax - p.hp) * 60 / 100);
      if (v > 0) pct_dmg(b, me, o, v);
      if (v <= 200) { inflict(b, me, o, S_SHENYOU); cure(b, me); }
      break;
    }
    case H_NEW_END: {                                                               // 时空交错：按魂印原文，本回合受到过时空加速则不触发（cv44971395 记实机漏判为 bug，官方未见修复）
      const bool sped = p.w[0]; p.w[0] = 0;
      if (P(b, o).hp <= 0 || sped) break;
      const i32 cv = b.s[o].cover; i32 d = fix_free(b, me, o, 1000); d = b.pk.landed ? d - std::max(0, cv - b.s[o].cover) : 0; heal(b, me, 1000);      // 按结算出的数值判断，不按剩余体力截断：残血被打死也走“高于 400”，对手随即恢复（允许 0 血）
      if (d > 400) { fix_dmg(b, me, me, 1000); heal(b, o, 1000, true); }
      else if (d < 200) plain(bind_next(b, me, BK_NO_SWITCH, 2, {}, 2050));
      else add_fx(b, me, X_CUT60, 1, -1, TF_SIDE | TF_DELAY, {60});
      break;
    }
  }
}
FX_USE(579) { kill_fx(b, me, 579, {a[0]}); }
FX_ON(579, H_NOT_KILL) { heal_frac(b, me, 1, t.a[0]); }
FX_USE(54) { add_fx(b, me, 54, a[0] + 1, -1, TF_ROUND | TF_FOE, {a[1]}); }   // 不论先后出手都是当回合+下回合（rpid 280389651777）
FX_ON(54, H_DOWN) { if (foe_atk(b, me) && b.cx.dmg > 0) dmg_div(b, std::max<int>(1, t.a[0])); }
void bind_trap(B& b, int me, int pct, int st, int n) {
  if (inflict(b, me, opp(me), st, pct) == INF_OK) add_fx(b, me, X_BIND_TRAP, n, -1, TF_ROUND | TF_SIDE, {pct, st, n});
}
FX_USE(2403) { bind_trap(b, me, a[0], a[1], a[2] + late_use(b, me)); }
FX_ON(X_BIND_TRAP, H_OPP_ENTER) { const int pct = t.a[0], st = t.a[1], n = t.a[2]; del_fx(b, me, t); bind_trap(b, me, pct, st, n); }
FX_WHILE(2404, H_POWER) { if (b.cx.atk == me && (i32)P(b, opp(me)).hp * 100 > (i32)P(b, opp(me)).hpmax * a[0]) b.cx.power = (i16)(b.cx.power * (100 + a[1]) / 100); }
FX_USE(768) { const int k = __builtin_popcountll(P(b, opp(me)).stmask & ~ST_ATTACH); if (k) fix_dmg(b, me, opp(me), a[0] * k); }
FX_USE(2405) { if (!drop_all(b, me, opp(me), a[0])) add_fx(b, opp(me), X_ENTER_ST, -1, -1, TF_SIDE, {a[1], a[2], a[3]}); }
FX_ON(X_ENTER_ST, H_APPEAR) {                                                       // “登场时”：回合开始前的登场阶段，晚于出战时，登场首回合的免异常挡得住（术语表 355，2026-01-10）
  const int pct = t.a[0], x = t.a[1], y = t.a[2]; del_fx(b, me, t); inflict(b, opp(me), me, x, pct); inflict(b, opp(me), me, y, pct);
}
FX_USE(762) { turns_fx(b, me, 762, a[0], {a[1]}); }
FX_ON(762, H_AFTER) { if (b.cx.atk == me) { const Pet& q = P(b, me); heal(b, me, (q.hpmax - q.hp) * t.a[0] / 100, true); } }

// ═════════ 3623 鬼面幽蝶（魂印 917；觉醒形态 1863） ═════════
// 含光 / 暗影属性的属性编号（types 表）
bool type_in(int ty, std::initializer_list<int> l) { for (int x : l) if (x == ty) return true; return false; }
void light_dark(B& b, int me, int& light, int& dark) {
  light = dark = 0; const Pet& p = P(b, me);
  for (int i = 0; i < 5; i++) if (p.sk[i]) {
    const int ty = SK[p.sk[i]].type;
    light += type_in(ty, {12, 31, 44, 49, 52, 59, 64, 68, 69, 102, 130, 131});
    dark += type_in(ty, {13, 23, 25, 36, 42, 45, 48, 50, 55, 56, 69, 85, 92, 97, 101});
  }
}
FX_USE(622) {
  const int k = chance(b, a[6]) ? 2 : 1;
  for (int i = 0; i < 6; i++) if (a[i] > 0) boost(b, me, i, a[i] * k);
}
FX_WHILE(1349, H_POWER) { if (my_atk(b, me) && has_up(b, me) && chance(b, 80)) b.cx.must_crit = 1; }
FX_WHILE(628, H_AFTER) { if (!my_atk(b, me) || !fx_ok(b)) return; bool down = false; for (int i = 0; i < 6; i++) down |= P(b, opp(me)).stage[i] < 0; if (down && b.cx.dealt > 0) heal(b, me, b.cx.dealt * a[0] / 100, true); }
FX_USE(2201) { int l, d; light_dark(b, me, l, d); if (l > d) inflict(b, me, opp(me), S_TIRED, a[0]); else if (d > l) inflict(b, me, opp(me), S_FEAR, a[0]); }
FX_WHILE(1616, H_POWER) { if (b.cx.atk == me && b.cx.eff > 1) b.cx.stab = 1.5f; }
FX_WHILE(2202, H_POWER) { int l, d; light_dark(b, me, l, d); if (my_atk(b, me) && l >= d) b.cx.must_crit = 1; }
FX_USE(2202) { int l, d; light_dark(b, me, l, d); if (d >= l) drain_pct(b, me, 1, a[0]); }

// w0 本回合闪避率
SOULMARK(917, hooks({H_ROUND_START, H_HIT, H_DOWN}), sm_917) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      p.w[0] = P(b, me).hp < P(b, o).hp ? 80 : 50;
      const SkillDef* sk = chosen(b, me); if (!sk) break;
      if (sk->cat == ATTR) { add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {2}, 917); break; }
      int ix[6] = {0, 1, 2, 3, 4, 5}; bool spa = false;
      for (int i = 0; i < 2; i++) { const int j = i + rnd(b, 6 - i); std::swap(ix[i], ix[j]); boost(b, me, ix[i], 1); spa |= ix[i] == SPA; }
      if (spa) { boost(b, me, ATK, 2); boost(b, me, SPEED, 2); }
      break;
    }
    case H_HIT: if (foe_atk(b, me) && chance(b, p.w[0])) b.cx.dodge = 1; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 50; break;
  }
}
// w0 哪一回合“取消技能类型条件”
SOULMARK(1863, hooks({H_PRE, H_HIT, H_DOWN, H_USE_END}), sm_1863) {
  const int o = opp(me);
  switch (h) {
    case H_PRE: {
      if (b.cx.atk != me) break;
      int ix[6] = {0, 1, 2, 3, 4, 5};
      for (int i = 0; i < 3; i++) { const int j = i + rnd(b, 6 - i); std::swap(ix[i], ix[j]); boost(b, me, ix[i], 1); }
      const bool both = p.w[0] == b.turn;
      if (both || b.cx.cat != ATTR) { boost(b, me, ATK, 1); boost(b, me, SPEED, 1); }
      if (both || b.cx.cat == ATTR) plain(bind_next(b, me, BK_FOE_PRIO, 1, {2}, 1863));
      break;
    }
    case H_HIT: if (foe_atk(b, me) && chance(b, P(b, me).hp < P(b, o).hp ? 80 : 50)) b.cx.dodge = 1; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += P(b, me).hp > P(b, o).hp ? 60 : 50; break;
    case H_USE_END: if (b.cx.atk == me && (b.cx.invalid || b.cx.dodge)) p.w[0] = (i16)(b.turn + 1); break;
  }
}

// ═════════ 4541 莫塔里安（魂印 1751） ═════════
FX_ON(X_BLOCK1, H_BLOCK) { if (foe_atk(b, me)) { block_dmg(b); use_cnt(b, me, t); } }
FX_WHILE(531, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt < 280) inflict(b, me, opp(me), S_FEAR, (280 - b.cx.dealt) / 2); }
FX_USE(157) { react_fx(b, me, 157, a[0]); }
FX_ON(157, H_PRE) { if (foe_atk(b, me)) { const int o = opp(me); drop(b, me, o, DEF, 1); drop(b, me, o, SPD, 1); drop(b, me, o, ACC, 1); } }
FX_USE(1910) { boost_all(b, me, b.s[me].cover > 0 ? a[0] * 2 : a[0]); }
FX_USE(602) { turns_fx(b, me, 602, a[0], {a[3], a[4], a[5], a[6], a[7], a[8]}); }
FX_ON(602, H_AFTER) { if (my_atk(b, me)) for (int i = 0; i < 6; i++) if (t.a[i] < 0) drop(b, me, opp(me), i, -t.a[i]); }
FX_WHILE(1070, H_PRIO) { if (has_down(b, opp(me))) b.prio[me] += 1; }
FX_USE(951) { if (reverse_up(b, me, opp(me))) add_fx(b, me, 928, -1, a[0], TF_SIDE); }
FX_USE(1809) { add_cover(b, me, a[0]); add_fx(b, me, X_FEAR_COVER, -1, -1, 0, {a[1], a[2]}); }
FX_ON(X_FEAR_COVER, H_COVER_LOST) { const int pct = t.a[0], st = t.a[1]; del_fx(b, me, t); inflict(b, me, opp(me), st, pct); }
FX_WHILE(793, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt < a[0]) next_fx(b, me, X_PCTFIX, a[1], {a[2]}, 793); }
FX_ON(X_PCTFIX, H_USE_END) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), t.a[0]); }

SOULMARK(1751, hooks({H_APPEAR, H_ROUND_START, H_ST_TRY, H_AFTER, H_NOT_KILL, H_KILL, H_COVER_LOST}), sm_1751) {   // w0：护罩生效的回合  w1：魂印给的那层护罩的剩余量（护罩合成一池，按别的来源先被消耗）
  const auto renew = [&] { const int own = std::min<int>(p.w[1], b.s[me].cover); add_cover(b, me, 300 - own); p.w[1] = 300; };      // 同一来源的护罩不叠加，刷新到 300（opus1015549320716353536）
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = p.w[1] = 0; renew(); break;
    case H_COVER_LOST: p.w[1] = 0; break;
    case H_ROUND_START:
      p.w[1] = (i16)std::min<int>(p.w[1], b.s[me].cover); if (p.w[1] <= 0) break;
      p.w[0] = b.turn;
      if (has_round_fx(b, o)) boost_all(b, me, 1); else inflict(b, me, o, S_BIND);
      break;
    case H_ST_TRY: if (p.w[0] == b.turn) b.st.immune = 1; break;
    case H_AFTER: if (p.w[0] == b.turn && foe_atk(b, me)) drop(b, me, o, SPEED, 2); break;
    case H_NOT_KILL: if (has_down(b, o)) inflict(b, me, o, S_FEAR); break;
    case H_KILL: renew(); count_fx(b, me, X_BLOCK1, 1); break;
  }
}

// ═════════ 4321 至序圣华（魂印 1547） ═════════
// w0 被处决精灵位置+1  w1 处决剩余回合  w2 登场免疫持续到的回合  w3 回合类无法消除持续到的回合  w4 哪一回合重新裁决；v0 圣铸已用
constexpr int SM_SHENGHUA = 1547;
int exec_layers(B& b, int side, int i) { const Side& s = b.s[side]; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == X_EXEC && s.fx[k].who == i) return s.fx[k].a[0]; return 0; }
void exec_mark(B& b, int side, int i) { mark_at(b, side, i, X_EXEC, TF_KEEP | TF_MARK, {std::min(2, exec_layers(b, side, i) + 1)}); }
bool any_exec(B& b, int side) { for (int i = 0; i < b.s[side].n; i++) if (exec_layers(b, side, i)) return true; return false; }
// 裁决：对手场下体力最高的 1 只（并列随机）
void judge(B& b, int me, Pet& p) {
  const Side& f = b.s[opp(me)]; int best = -1, hp = 0, n = 0;
  for (int i = 0; i < f.n; i++) {
    const Pet& q = f.pet[i]; if (i == f.act || q.dead || q.gone || q.hp <= 0) continue;
    if (q.hp > hp) { hp = q.hp; best = i; n = 1; } else if (q.hp == hp && rnd(b, ++n) == 0) best = i;
  }
  if (best < 0) return;
  exec_mark(b, opp(me), best); p.w[0] = (i16)(best + 1); p.w[1] = 3;
}
// 当前被处决精灵（没有返回 nullptr）
const Pet* executed(B& b, int me) {
  const Pet& p = P(b, me); if (p.sm != SM_SHENGHUA || p.w[1] <= 0 || p.w[0] <= 0) return nullptr;
  const Pet& q = b.s[opp(me)].pet[p.w[0] - 1]; return q.dead || q.gone ? nullptr : &q;
}
void sword_add(B& b, int me, bool recast = false) {
  if (!recast) for (int i = 0; i < b.s[me].n; i++) if (const Pet& q = b.s[me].pet[i]; q.sm == SM_SHENGHUA && q.v[0]) return;       // 圣铸之后本场不再为己方附加圣剑
  Timed* t = find_fx(b, me, X_SWORD); if (!t) t = &add_fx(b, me, X_SWORD, -1, -1, TF_SIDE | TF_KEEP | TF_MARK, {0, 0});
  t->a[0] = (i16)std::min(3, t->a[0] + 1); if (recast) t->a[1] = 1;
  TR("    [%d] 圣剑 %d 柄", me, t->a[0]);
}
FX_ON(X_SWORD, H_PRIO, H_PRE, H_ROUND_START, H_KILL) {
  if (!t.a[1]) return;
  const int o = opp(me);
  switch (h) {
    case H_PRIO: b.prio[me] += 1; break;
    case H_PRE: {
      if (b.cx.atk != me || t.a[0] <= 0) break;
      const int lv = t.a[0]--;
      if (lv >= 2) { b.ign_up[o] = 63; b.ign_dn[me] = 63; }
      if (lv >= 3) b.cx.ign_imm = 1;
      true_dmg(b, me, o, 50 + 50 * lv);
      break;
    }
    case H_ROUND_START: if (t.a[0] <= 0) del_fx(b, me, t); break;
    case H_KILL: {
      Side& s = b.s[me];
      for (int i = 0; i < s.n; i++) {
        Pet& q = s.pet[i]; if (q.sm != SM_SHENGHUA || !q.dead || q.gone || q.hpmax0 <= 0) continue;
        q.dead = 0; q.hpmax = q.hpmax0; q.hp = q.hpmax; q.revived++; for (int j = 0; j < 5; j++) q.pp[j] = q.ppmax[j]; b.dirty = 1; TR("    [%d] 至序圣华复活", me); break;
      }
      break;
    }
  }
}
FX_USE(1247) { if (acted_first(b, me)) bind_fx(b, me, 679, 1); }
FX_USE(1757) { count_fx(b, me, 1757, a[0], {a[1]}); }
FX_ON(1757, H_ST_TRY) {
  if (b.st.immune) return;
  b.st.immune = 1; const int v = t.a[0]; use_cnt(b, me, t);
  if (Timed* q = find_fx(b, me, X_EXEC_TRUE)) q->a[0] = (i16)(q->a[0] + v); else add_fx(b, me, X_EXEC_TRUE, -1, -1, TF_SIDE, {v});
}
FX_ON(X_EXEC_TRUE, H_TURN_END) { const int v = t.a[0]; del_fx(b, me, t); true_dmg(b, me, opp(me), v); }
FX_USE(1758) { add_fx(b, me, 1758, a[0], -1, TF_ROUND, {a[1], a[2]}); }
FX_ON(1758, H_PRE) { if (foe_atk(b, me)) { pp_zero_rand(b, me, opp(me), t.a[0]); for (int i = 0; i < t.a[1]; i++) sword_add(b, me); } }
FX_USE(1759) { react_fx(b, me, 1759, a[0], {a[1]}); }
FX_ON(1759, H_PRE) {
  const Pet& p = P(b, me);
  if (b.cx.atk != opp(me) || b.cx.cat != ATTR || !executed(b, me)) return;
  for (int k = 0; k < 5; k++) bench_pp(b, opp(me), p.w[0] - 1, k, t.a[0]);
}
FX_USE(1760) { boost_all(b, me, any_exec(b, opp(me)) ? a[0] * 2 : a[0]); }
FX_WHILE(1360, H_UP) { if (my_atk(b, me) && P(b, me).hp > P(b, opp(me)).hp) b.cx.up += a[0]; }
FX_USE(1763) { const Pet* q = executed(b, me); if (q && q->hp * 2 > q->hpmax) sword_add(b, me); }
FX_USE(1764) { const Pet* q = executed(b, me); if ((!q || q->hp * 2 < q->hpmax) && P(b, me).sm == SM_SHENGHUA) P(b, me).w[4] = (i16)(b.turn + 1); }
FX_USE(1765) {
  const int o = opp(me), v = P(b, me).hpmax * a[0] / 100;
  if (any_exec(b, o)) true_dmg(b, me, o, v); else pct_dmg(b, me, o, v);
  heal(b, me, v);
}

SOULMARK(1547, hooks({H_APPEAR, H_ENTER, H_ROUND_START, H_OPP_ENTER, H_LEAVE, H_DEATH, H_ST_TRY, H_DROP_TRY, H_BATTLE_END, H_TURN_END, H_DISPEL_TRY}), sm_1547, hooks({H_ROUND_START}), hooks({H_ROUND_START})) {
  const int o = opp(me);
  if (&p != &P(b, me)) { if ((h == H_ROUND_START || h == H_DEATH) && p.dead && !p.gone && !p.v[0]) { p.v[0] = 1; sword_add(b, me, true); } return; }   // 场下死亡也算圣铸
  const auto keep_pp = [&] { for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] == 0 && p.hp > 0) pp_add(b, me, i, 1); };
  switch (h) {
    case H_APPEAR: {
      judge(b, me, p);
      bool two = false; for (int i = 0; i < b.s[o].n; i++) two |= exec_layers(b, o, i) >= 2;
      p.w[2] = (i16)(b.turn + (two ? 1 : 0)); keep_pp(); break;
    }
    case H_ENTER: keep_pp(); break;
    case H_ROUND_START:
      if (p.dead) break;
      if (p.w[4] == b.turn) judge(b, me, p);
      if (p.w[1] > 0 && p.w[0] > 0) {
        if (b.s[o].act == p.w[0] - 1) p.w[1] = 0;
        else { bench_hurt(b, me, o, p.w[0] - 1, 100); p.w[1]--; if (p.w[1] == 0) p.w[0] = 0; }
      }
      keep_pp(); break;
    case H_OPP_ENTER: if (p.w[0] > 0 && b.s[o].act == p.w[0] - 1) p.w[1] = 0; break;
    case H_LEAVE: p.w[1] = 0; p.w[0] = 0; if (P(b, o).hp > 0 && !bench_mute(b)) exec_mark(b, o, b.s[o].act); break;
    case H_DEATH: if (!p.v[0]) { p.v[0] = 1; sword_add(b, me, true); } break;
    case H_ST_TRY: if (p.w[2] >= b.turn) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.w[2] >= b.turn) b.deny = 1; break;
    case H_BATTLE_END:
      if (p.hp <= 0 || P(b, o).hp <= 0) break;
      if (P(b, o).hp * 2 > P(b, o).hpmax) plain(next_fx(b, me, BK_PRIO, 1, {1}, SM_SHENGHUA));
      if (p.hp * 2 < p.hpmax) p.w[3] = (i16)(b.turn + 1);
      break;
    case H_TURN_END: keep_pp(); break;
    case H_DISPEL_TRY: if (p.w[3] >= b.turn) b.deny = 1; break;
  }
}

// ═════════ 4333 哀·拉伯克（魂印 1851） ═════════
// 某个技能 PP 不高于最大 PP 的 1/3（向上取整）
bool pp_low(const Pet& q, int i) { return q.sk[i] && q.pp[i] <= (q.ppmax[i] + 2) / 3; }
FX_ON(X_CRIT2, H_POWER, H_AFTER) { if (!my_atk(b, me)) return; if (h == H_POWER) b.cx.must_crit = 1; else use_cnt(b, me, t); }
FX_USE(730) { next_fx(b, me, 730, a[0], {a[1], a[2], a[3], a[4], a[5], a[6]}); }
FX_ON(730, H_PRE) { if (b.cx.atk == me) for (int i = 0; i < 6; i++) if (t.a[i] > 0) boost(b, me, i, t.a[i]); }
// w0 命中效果失效持续到的回合  w1 本回合减伤减粉  w2 本回合结束后回血
SOULMARK(1851, hooks({H_APPEAR, H_ROUND_START, H_PRE, H_DOWN, H_PINK_IN, H_AFTER, H_TURN_END}), sm_1851, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = (i16)(b.turn + 1); break;
    case H_ROUND_START: {
      const Pet& q = P(b, o);
      if (q.fresh == 2) {                                                          // 对手本回合登场（含首发、死切、中切）
        pp_zero_rand(b, me, o, 1);
        Timed* t = find_fx(b, me, X_CRIT2); if (!t) t = &count_fx(b, me, X_CRIT2, 2); t->cnt = 2;
      }
      p.w[1] = p.w[2] = 0;
      for (int i = 0; i < 5; i++) if (pp_low(P(b, o), i)) p.w[SK[P(b, o).sk[i]].cat == ATTR ? 2 : 1] = (i16)b.turn;
      break;
    }
    case H_PRE: if (b.cx.atk == o && b.turn <= p.w[0] && b.cx.slot >= 0 && pp_low(P(b, o), b.cx.slot)) b.cx.fx_off = 1; break;
    case H_DOWN: if (p.w[1] == b.turn && foe_atk(b, me)) b.cx.down += 50; break;
    case H_PINK_IN: if (p.w[1] == b.turn && b.pk.kind == K_FIX) b.pk.amt /= 2; break;
    case H_AFTER: if (my_atk(b, me)) { if (b.cx.crit) { if (p.hp > 0) pp_zero_rand(b, me, o, 1); } else drain_pct(b, me, 1, 3, true); } break;
    case H_TURN_END: if (p.w[2] == b.turn && p.hp > 0) heal_frac(b, me, 1, 3); break;
  }
}

// ═════════ 4745 阿尔忒弥斯（魂印 1948） ═════════
constexpr int SM_ARTEMIS = 1948;
// 可被她借用“击败类效果”的魂印（opus1051587974715670533 的清单）
bool kill_sm(int sm) {
  for (int x : {697, 1113, 796, 886, 1157, 1561, 1315, 1562, 1617, 1645, 1677, 1733, 1779, 1805, 1870, 1886, 1892, 1912, 1946, 1751, 1910, 1739, 1939, 787, 1204, 1834, 574}) if (x == sm) return true;      // 牧魂祭司、混沌暗王、重生之翼：官方 2025-04-11 起也给狩杀之魂
  return false;
}
bool kill_own(int sm) { return sm == 787 || sm == 1204 || sm == 1834 || sm == 574; }      // 只给狩杀之魂：效果靠自己的印记触发，借不到
int prey_slot(B& b, int side) { const Side& s = b.s[side]; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == X_PREY) { const Pet& q = s.pet[s.fx[k].who]; if (!q.dead && !q.gone) return s.fx[k].who; } return -1; }
void mark_prey(B& b, int me, int i) {
  const int o = opp(me); Side& f = b.s[o];
  for (int k = 0; k < f.nfx; k++) if (f.fx[k].eid == X_PREY) del_fx(b, o, f.fx[k]);
  mark_at(b, o, i, X_PREY, TF_KEEP | TF_MARK);
  if (i != f.act) return;
  Pet& q = P(b, o); if (q.hp <= 0) return;                                          // 实时结算：上限-60% 到回合结束，再给等同体力的护盾、护罩
  const int d = q.hpmax * 60 / 100; add_hpmax(b, o, -d);
  add_fx(b, me, X_PREY_CUT, -1, -1, TF_SIDE, {i, d});
  add_shield(b, o, P(b, o).hp); add_cover(b, o, P(b, o).hp);
}
FX_ON(X_PREY_CUT, H_TURN_END) { const int i = t.a[0], d = t.a[1]; del_fx(b, me, t);
  Side& f = b.s[opp(me)]; if (f.act == i) { add_hpmax(b, opp(me), d); return; }
  Pet& q = f.pet[i]; if (!q.gone) q.hpmax = (i16)std::min<int>(q.hpmax0, q.hpmax + d);                       // 已经下场的也归还
}
FX_ON(X_PREY_NEXT, H_OPP_ENTER) { del_fx(b, me, t); mark_prey(b, me, b.s[opp(me)].act); }
FX_ON(X_PREY_DMG, H_UP, H_AFTER) { if (!my_atk(b, me)) return; if (h == H_UP) b.cx.up += t.a[0]; else use_cnt(b, me, t); }
FX_ON(X_ATKPRIO, H_PRIO) { const SkillDef* sk = chosen(b, me); if (sk && sk->cat != ATTR) b.prio[me] += t.a[0]; }
FX_USE(1445) {
  const int o = opp(me);
  if (!has_up(b, o)) next_fx(b, me, BK_PRIO, a[1], {a[2]}, 1445);
  else if (steal_up(b, me, o)) react_fx(b, me, 478, a[0]);
}
FX_USE(1293) { count_fx(b, me, 1293, a[0], {a[1]}); }
FX_ON(1293, H_VALID) { if (foe_atk(b, me) && imm_attack(b)) { const int v = t.a[0]; use_cnt(b, me, t); boost_all(b, me, v); } }
FX_USE(2276) {
  const Side& f = b.s[opp(me)]; const int cur = prey_slot(b, opp(me)); int best = -1; float e = -1;
  for (int i = 0; i < f.n; i++) { const Pet& q = f.pet[i]; if (i == f.act || i == cur || q.dead || q.gone) continue; const float m = type_mul(q.type, P(b, me).type); if (m > e) { e = m; best = i; } }
  if (best >= 0) mark_prey(b, me, best);
}
FX_USE(2277) {
  const Side& f = b.s[opp(me)]; const int cur = prey_slot(b, opp(me)); int best = -1; float e = 1e9f;
  for (int i = 0; i < f.n; i++) {
    const Pet& q = f.pet[i]; if (i == f.act || i == cur || q.dead || q.gone) continue;
    const float m = type_mul(q.type, P(b, me).type); if (m < e) { e = m; best = i; }
  }
  if (best >= 0) mark_prey(b, me, best);
}
FX_USE(2009) { if (any_st(b, opp(me))) react_fx(b, me, 478, a[0]); }
FX_USE(481) { next_fx(b, me, X_ATKPRIO, a[0], {a[1]}, 481); }
// 2278 a[0]=增伤 a[1]=百分比 a[2]=有狩杀之魂时的提升
int with_soul(B& b, int me, int v, int up) { return P(b, me).sm == SM_ARTEMIS && P(b, me).w[0] > 0 ? v * (100 + up) / 100 : v; }
bool vs_prey(B& b, int me) { return prey_slot(b, opp(me)) == b.s[opp(me)].act; }
FX_WHILE(2278, H_UP, H_BLOCK) {
  if (h == H_UP) { if (my_atk(b, me) && vs_prey(b, me)) b.cx.up += with_soul(b, me, a[0], a[2]); }
  else if (b.cx.atk == me && !vs_prey(b, me)) block_dmg(b);
}
FX_USE(2278) {
  const int i = prey_slot(b, opp(me)); if (vs_prey(b, me) || i < 0) return;
  pct_dmg(b, me, opp(me), b.s[opp(me)].pet[i].hp * with_soul(b, me, a[1], a[2]) / 100);
}
FX_USE(2275) { kill_fx(b, me, 2275); }
FX_ON(2275, H_NOT_KILL) { if (P(b, opp(me)).hp > 0) mark_prey(b, me, b.s[opp(me)].act); }
FX_USE(2279) { kill_fx(b, me, 2279, {a[0]}); }
FX_ON(2279, H_KILL) {
  const int o = opp(me); bool was = false; const Side& f = b.s[o];
  for (int k = 0; k < f.nfx; k++) was |= f.fx[k].eid == X_PREY && f.fx[k].who == f.act;
  if (!was) return;
  add_fx(b, me, X_PREY_NEXT, -1, -1, TF_SIDE);
  const int souls = P(b, me).sm == SM_ARTEMIS ? P(b, me).w[0] : 0;
  if (souls > 0) count_fx(b, me, X_PREY_DMG, 1, {t.a[0] * souls});
}
// w0 狩杀之魂  w1 本回合附加真实伤害  w2 本回合固定/百分比伤害提升  w3 本回合提升已生效
SOULMARK(1948, hooks({H_APPEAR, H_ROUND_START, H_PRE, H_PINK_OUT, H_ST_TRY, H_KILL, H_KILL2}), sm_1948) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      const Side& s = b.s[me]; int n = 0; int seen[6];
      for (int i = 0; i < s.n; i++) {
        const Pet& q = s.pet[i]; if (i == s.act || q.gone || !kill_sm(q.sm)) continue;
        bool dup = false; for (int k = 0; k < n; k++) dup |= seen[k] == q.sm;
        if (!dup) seen[n++] = q.sm;
      }
      p.w[0] = (i16)n;
      if (prey_slot(b, o) < 0 && P(b, o).hp > 0) mark_prey(b, me, b.s[o].act);
      break;
    }
    case H_ROUND_START: {
      p.w[1] = p.w[2] = p.w[3] = 0;
      const int i = prey_slot(b, o); if (p.w[0] <= 0 || i < 0) break;
      const int cur = P(b, o).hp, prey = b.s[o].pet[i].hp;
      if (cur >= prey) p.w[1] = (i16)b.turn;
      if (cur <= prey) p.w[2] = (i16)b.turn;
      break;
    }
    case H_PRE: {
      if (!my_atk(b, me) || p.w[0] <= 0 || (p.w[1] != b.turn && p.w[2] != b.turn)) break;
      if (p.w[1] != b.turn || p.w[2] != b.turn) p.w[0]--;
      if (p.w[2] == b.turn) p.w[3] = (i16)b.turn;
      if (p.w[1] == b.turn) {
        const int power = std::max<int>(0, b.cx.sk->power), i = prey_slot(b, o);
        true_dmg(b, me, o, power);
        if (i >= 0) bench_hurt(b, me, o, i, power);                                // 被标记者在场时受两次
      }
      break;
    }
    case H_PINK_OUT: if (p.w[3] == b.turn) b.pk.amt = b.pk.amt * 140 / 100; break;
    case H_ST_TRY: if (b.st.src == o && has_shield(b, o) && b.s[o].cover > 0 && vs_prey(b, me)) b.st.immune = 1; break;
    case H_KILL: case H_KILL2: {                                                    // 借用队友魂印的击败类效果
      Side& s = b.s[me]; int done[6], n = 0;
      for (int i = 0; i < s.n; i++) {
        Pet& q = s.pet[i]; if (i == s.act || q.gone || !kill_sm(q.sm)) continue;
        bool dup = false; for (int k = 0; k < n; k++) dup |= done[k] == q.sm;
        if (dup) continue;
        done[n++] = q.sm; if (kill_own(q.sm)) continue;
        if (q.sm == 1751) { if (h == H_KILL) { sm_1948(b, me, p, H_APPEAR); count_fx(b, me, X_BLOCK1, 1); } continue; }      // 重新触发的是她自己的登场效果（opus1051587974715670533）
        const SmDef& d = SM[q.sm]; if (d.fn && (d.hm & bit(h)) && !(d.bench & bit(h))) d.fn(b, me, q, h);
      }
      break;
    }
  }
}
}  // namespace seer
