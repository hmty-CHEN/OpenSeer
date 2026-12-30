// 1.2.0 第 1 组（j1）。自定义编号 5600～5699。原文歧义及取舍见 docs/近似/j1.md。
#include "fx_g.h"
namespace seer {
namespace {
enum : int {
  J_SETBACK = 5600,   // 挫折预言（挂在对手在场精灵身上）
  J_LOST,             // 迷失预言
  J_PROPHECY_USED,    // 两种预言的消耗记录，a0 位 0 挫折、位 1 迷失
  J_TRIUMPH,          // 凯旋预言（下场保留）
  J_NEXT_ATK_PRIO,    // 下回合攻击技能先制 +a0
  J_NEXT_ATTR_PRIO,   // 下回合属性技能先制 +a0
  J_BH,               // 八荒之力（回合类）
  J_BH_INF,           // 无尽的八荒之力（直到下场）
  J_BH_PIERCE,        // 2177 第二次：无视攻击免疫、能力提升
  J_1965,             // 当回合击败对手后救场下
  J_STEAL_GIVE,       // 帝天战佛：吸来的能力提升给下一只出战精灵，a0..a5
  J_GUARD_HALF,       // 下回合受到的攻击伤害减少 a0%
  J_IGN_DEF,          // 御象灵尊：当回合无视对手双防能力提升
  J_ATKUP,            // 下 1 次攻击技能伤害提升 a0%
  J_SEAL_ATK_T,       // 绑定对手：回合内对手攻击技能无效
  J_SEA,              // 天烬海，a0 层数
  J_SPRING,           // 万里春啼：对手下回合出战时受异常，a0 种数 a1 触发回合
  J_FXOFF,            // 绑定对手：回合内对手技能命中效果失效
  J_SHADOW,           // 暗影魔盾
  J_NETHER,           // 幽冥魔盾
  J_CUBE_PASS,        // 库比：异常记录转给下只出战精灵
  J_QIONG,            // 琼花仙荼（挂在承受方身上），a0 上次首次恢复的回合
  J_LOWDEF,           // 2368：下 n 次攻击用自身较低的防御值当对手防御，a1 未造成伤害附加的异常
  J_STONE_NEXT,       // 坤：下次攻击后令对手石化
  J_MIRACLE,          // 奇迹之力（次数），挂在持有精灵身上
  J_MIRACLE_T,        // 奇迹之力（回合类）
  J_MIRACLE_NEXT,     // 下只出场精灵获得奇迹之力，a0 次数
  J_FOE_CRIT,         // 绑定对手：对手下 1 次攻击必定致命
  J_TYPE_COPY,        // 属性复制的还原检查
  J_FOE_PRIO0,        // 对手先制等级归 0
  J_FOE_ATTR_PRIO,    // 回合类，持有者=施加方：对手属性技能先制 -a0
  J_DMG_NEXT,         // 下 n 回合攻击伤害提高 a0%
};

// ───── 公共小件 ─────
int type_ix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
void cut_max(B& b, int tgt, int n) {   // “本场战斗中削减体力上限”：临时上限和原上限一起减
  Pet& p = P(b, tgt); if (n <= 0) return; add_hpmax(b, tgt, -n); p.hpmax0 = (i16)std::max(1, p.hpmax0 - n);
}
void xin_cut(B& b, int me, int n) {    // 辛触发的削减：回合开始时体力低于对手则当回合 +25%
  const Pet& p = P(b, me); if (p.sm == 1229 && p.w[3] == b.turn) n = n * 125 / 100; cut_max(b, opp(me), n);
}
int dead_count(const B& b) { int n = 0; for (int k = 0; k < 2; k++) for (int i = 0; i < b.s[k].n; i++) n += b.s[k].pet[i].dead && !b.s[k].pet[i].gone; return n; }   // 消逝就不算有这只精灵了（作者 2026-09-05）
int sea_layers(B& b, int side) { const Timed* t = find_fx(b, side, J_SEA); return t ? t->a[0] : 0; }
void sea_add(B& b, int side, int n) { const int v = std::min(127, sea_layers(b, side) + n); add_fx(b, side, J_SEA, -1, -1, TF_SIDE | TF_MARK, {v}); }
void ash_gain(B& b, int me, Pet& p) {                     // 渐烬 +1；燃尽火系后改为 2 层天烬海；免死后上限为 0
  if (p.v[3]) return;
  if (p.v[2]) sea_add(b, me, 2); else p.v[0] = (i16)std::max<int>(p.v[0], std::min(p.v[0] + 1, 5 + 5 * dead_count(b)));
}
}  // namespace

// ═════════ 4498 天后·弗丽嘉 ═════════
// w[0]=要做解除的回合号，w[1]=先制+1 的回合号
SOULMARK(1713, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_BATTLE_END}), sm_1713) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      if (Timed* t = find_fx(b, o, J_PROPHECY_USED)) del_fx(b, o, *t);
      mark_fx(b, o, J_SETBACK, TF_MARK); mark_fx(b, o, J_LOST, TF_MARK);
      break;
    case H_ROUND_START:
      if (p.w[0] == b.turn) { const bool st = cure(b, me) > 0, dn = clear_down(b, me) > 0; if (st || dn) p.w[1] = b.turn; }
      if (hp_above(b, me, 1, 2)) p.w[0] = (i16)(b.turn + 1);
      break;
    case H_PRIO: if (p.w[1] == b.turn && chosen(b, me)) b.prio[me]++; break;
    case H_BATTLE_END:
      if (const Timed* t = find_fx(b, o, J_PROPHECY_USED); t && t->a[0] == 3) mark_fx(b, me, J_TRIUMPH, TF_KEEP);
      if (hp_below(b, me, 1, 2)) {
        Side& s = b.s[me]; int best = -1;
        for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i]) && (best < 0 || s.pet[i].hp > s.pet[best].hp)) best = i;
        if (best >= 0 && !(std::max<int>(1, std::min(s.pet[best].hpmax, p.hp)) < s.pet[best].hp && bench_imm(b, me, best)) && !hp_guard(b, me)) {   // 场下那只体力会下降且受场下体力保护时不交换
          Pet& q = s.pet[best]; const i16 mine = p.hp, his = q.hp;
          p.hp = std::min(p.hpmax, his); q.hp = (i16)std::max<int>(1, std::min(q.hpmax, mine));
          TR("    [%d] 与第%d只交换体力", me, best + 1);
        }
        pp_add_all(b, me, 1);
      }
      break;
  }
}
namespace {
void used_prophecy(B& b, int me, int bit_) {
  const Timed* u = find_fx(b, me, J_PROPHECY_USED); const int v = (u ? u->a[0] : 0) | bit_;
  add_fx(b, me, J_PROPHECY_USED, -1, -1, TF_MARK, {v});
}
}
FX_ON(J_SETBACK, H_POWER, H_AFTER) {
  if (b.cx.atk != me || b.cx.cat == ATTR) return;
  if (h == H_POWER) { b.cx.eff = 1.f; b.cx.stab = 1.f; return; }
  del_fx(b, me, t); used_prophecy(b, me, 1); true_dmg(b, opp(me), me, 150);
}
FX_ON(J_LOST, H_AFTER) {
  if (b.cx.atk != me || b.cx.cat != ATTR) return;
  del_fx(b, me, t); used_prophecy(b, me, 2);
  if (b.cx.slot >= 0 && !b.cx.no_pp) pp_sub(b, me, b.cx.slot, 1);
  inflict(b, opp(me), me, S_CONFUSE, 100, 3);
}
FX_ON(J_TRIUMPH, H_KILL) { del_fx(b, me, t); heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); }

FX_WHILE(105, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt > 0) heal(b, me, b.cx.dealt / std::max<int>(1, n > 0 ? a[0] : 2), true); }
FX_USE(878) { next_fx(b, me, 878, a[0], {a[1]}, a[1]); }
FX_ON(878, H_DMG_PRE) { if (b.cx.atk == me && acted_first(b, me)) inflict(b, me, opp(me), t.a[0]); }
FX_USE(1520) {
  if (gender(b, opp(me)) != 1) return;
  pct_dmg(b, me, opp(me), frac(b, me, 1, a[0])); next_fx(b, me, J_NEXT_ATK_PRIO, 1, {a[1]});
}
FX_USE(1521) {
  if (gender(b, opp(me)) != 2) return;
  heal_frac(b, me, 1, a[0]); next_fx(b, me, J_NEXT_ATTR_PRIO, 1, {a[1]});
}
FX_ON(J_NEXT_ATK_PRIO, H_PRIO) { const SkillDef* k = chosen(b, me); if (k && k->cat != ATTR) b.prio[me] += t.a[0]; }
FX_ON(J_NEXT_ATTR_PRIO, H_PRIO) { const SkillDef* k = chosen(b, me); if (k && k->cat == ATTR) b.prio[me] += t.a[0]; }
FX_WHILE(1934, H_UP) {
  if (!my_atk(b, me) || !fx_ok(b)) return;
  int k = 0; for (int i = 0; i < b.s[me].n; i++) k += i != b.s[me].act && b.s[me].pet[i].dead && !b.s[me].pet[i].gone;
  b.cx.up += a[0] * k;
}
FX_WHILE(1964, H_PRIO) { if (find_fx(b, me, J_TRIUMPH)) b.prio[me]++; }
FX_USE(1965) {
  Side& s = b.s[me]; int lost = 0;
  for (int i = 0; i < s.n; i++) if (alive(s.pet[i])) lost += std::max(0, s.pet[i].hpmax - s.pet[i].hp);
  const int v = lost * a[0] / 100;
  if (find_fx(b, me, J_TRIUMPH)) { true_dmg(b, me, opp(me), v); add_fx(b, me, J_1965, -1, -1, TF_ROUND | TF_ONCE); }
  else pct_dmg(b, me, opp(me), v);
}
FX_ON(J_1965, H_KILL2) {
  del_fx(b, me, t); Side& s = b.s[me]; int low = -1;
  for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i]) && (low < 0 || s.pet[i].hp < s.pet[low].hp)) low = i;
  if (low < 0) return;
  Pet& q = s.pet[low]; heal_bench(b, me, low, q.hpmax); for (int k = 0; k < 5; k++) if (q.sk[k]) q.pp[k] = q.ppmax[k];
}

// ═════════ 3033 帝天战佛 ═════════
SOULMARK(393, hooks({H_DEFEATED2}), sm_393) {
  const int o = opp(me);
  if (P(b, o).hp <= 0) return;
  for (int i = 0; i < 5; i++) pp_zero(b, me, o, i);              // 实际顺序：先清 PP 后吸强（cv40572317）
  i16 u[6]; for (int i = 0; i < 6; i++) u[i] = (i16)std::max<int>(0, P(b, o).stage[i]);
  if (steal_up(b, me, o) > 0) add_fx(b, me, J_STEAL_GIVE, -1, -1, TF_SIDE, {u[0], u[1], u[2], u[3], u[4], u[5]});
  dispel(b, me, o);
}
FX_ON(J_STEAL_GIVE, H_ENTER) {
  int u[6]; for (int i = 0; i < 6; i++) u[i] = t.a[i];
  del_fx(b, me, t); for (int i = 0; i < 6; i++) if (u[i] > 0) boost(b, me, i, u[i]);
}

// ═════════ 3964 辛 ═════════
// v[0]=已首次登场；w[0]=登场回合号，w[1]=本次削减量，w[2]=体力高于对手的回合号，w[3]=体力低于对手的回合号
SOULMARK(1229, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_AFTER}), sm_1229) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; p.w[1] = p.v[0] ? 80 : 100; p.v[0] = 1; break;
    case H_ROUND_START:
      if (p.hp > P(b, o).hp) p.w[2] = b.turn;
      else if (p.hp < P(b, o).hp) p.w[3] = b.turn;
      break;
    case H_PRIO: if (p.w[3] == b.turn && chosen(b, me)) b.prio[me]++; break;
    case H_AFTER:
      if (b.cx.atk == me && p.w[0] == b.turn) xin_cut(b, me, p.w[1]);
      if (foe_atk(b, me) && b.cx.hit && p.w[2] == b.turn) inflict(b, me, o, S_FEAR);
      break;
  }
}
namespace {
void bahuang(B& b, int me, int h) {
  const SkillDef* k = h == H_PRIO ? chosen(b, me) : nullptr;
  if (h == H_PRIO) { if (k && k->cat != ATTR) b.prio[me]++; return; }
  if (!my_atk(b, me)) return;
  if (h == H_UP) b.cx.up += 50;
  else if (b.cx.hit && !b.cx.no_atk) xin_cut(b, me, 20);
}
}
FX_USE(1516) { next_fx(b, me, J_BH, 3); }
FX_ON(J_BH, H_PRIO, H_UP, H_AFTER) { bahuang(b, me, h); }
FX_ON(J_BH_INF, H_PRIO, H_UP, H_AFTER) { const Timed* r = find_fx(b, me, J_BH); if (!r || (r->fl & TF_DELAY)) bahuang(b, me, h); }
FX_USE(1518) { give_all(b, me); xin_cut(b, me, a[0]); }
FX_USE(2177) { if (find_fx(b, me, J_BH_INF)) mark_fx(b, me, J_BH_PIERCE); else mark_fx(b, me, J_BH_INF); }
FX_ON(J_BH_PIERCE, H_PRE) { if (b.cx.atk == me) { b.cx.ign_imm = 1; b.ign_up[opp(me)] = 63; } }
FX_USE(2232) { next_fx(b, me, 2232, a[0]); }
FX_ON(2232, H_MASK) { b.mk_free[me] = 1; }
FX_USE(2286) { add_fx(b, opp(me), 2286, -1, a[0], 0, {a[1]}); }            // 记在对手身上
FX_ON(2286, H_DISPELLED, H_UP_LOST) {
  if (h == H_UP_LOST && b.ev2 != 0) return;                                 // 只算“消除”
  const int v = t.a[0]; use_cnt(b, me, t); xin_cut(b, opp(me), v);
}

// ═════════ 4105 沉睡之眼 ═════════
// w[0]=回合开始时的判定回合号，w[1]=1 有强化 2 无强化，w[2]=增伤生效回合号，w[3]=增伤百分比
SOULMARK(1340, hooks({H_ROUND_START, H_PRIO, H_DOWN, H_UP, H_AFTER, H_BATTLE_END}), sm_1340) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = b.turn; p.w[1] = has_up(b, me) ? 1 : 2; break;
    case H_PRIO: { const SkillDef* k = chosen(b, me); if (p.w[0] == b.turn && p.w[1] == 2 && k && k->cat != ATTR) b.prio[me]++; break; }
    case H_DOWN: if (foe_atk(b, me) && p.w[0] == b.turn && p.w[1] == 1) b.cx.down += 50; break;
    case H_UP: if (my_atk(b, me) && p.w[2] == b.turn) b.cx.up += p.w[3]; break;
    case H_AFTER: if (my_atk(b, me) && b.cx.hit && p.w[0] == b.turn && p.w[1] == 2) fix_dmg(b, me, o, P(b, o).hp / 4); break;
    case H_BATTLE_END:
      if (reverse_down(b, me)) plain(next_fx(b, me, E_REFLECT_ST, 1));
      if (!has_down(b, me)) { p.w[2] = (i16)(b.turn + 1); p.w[3] = (i16)rnd(b, 50, 100); }
      break;
  }
}
FX_USE(517) {
  const Pet& p = P(b, me); const int lost = (p.hpmax - p.hp) * 100 / std::max<int>(1, p.hpmax);
  inflict(b, me, opp(me), S_FEAR, a[0] + lost / std::max<int>(1, a[1]) * a[2]);
}
FX_WHILE(1141, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], a[1]); } }
FX_USE(1141) {
  const int hits = std::max<int>(1, b.cx.hits), pct = hits < a[4] ? a[5] : a[2], st = hits < a[4] ? a[6] : a[3];
  for (int i = 0; i < hits; i++) if (inflict(b, me, opp(me), st, pct) != INF_NOROLL) break;      // 只判定一次，免疫、抵抗后不再重掷（rpid 274621581281）
}
FX_USE(1612) { react_fx(b, me, 1612, a[0], {a[1], a[2], a[3], a[4]}); }
FX_ON(1612, H_AFTER) {
  if (!foe_atk(b, me) || !b.cx.hit || b.cx.dealt <= 0) return;
  const int limit = t.a[0], pct = t.a[1], st = t.a[2], fix = t.a[3];
  if (b.cx.dealt < limit && inflict(b, me, opp(me), st, pct) == INF_OK) return;
  fix_dmg(b, me, opp(me), fix);
}
FX_WHILE(2313, H_PRE, H_AFTER) {
  if (b.cx.atk != me) return;
  if (h == H_PRE) b.cx.ign_imm = 1;
  else if (fx_ok(b) && !b.cx.immune_hit) drain_pct(b, me, 1, a[0], true);
}

// ═════════ 4002 御象灵尊 ═════════
// v[0]=蓄力层数，v[1]=免异常的回合号；w[0]=全技能先制+1 的回合号，w[4]=本回合扣过层的回合号，w[5]=1543 生效回合号
SOULMARK(1258, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_UP, H_AFTER, H_ST_TRY, H_TURN_END, H_DEFEATED}), sm_1258, hooks({H_TURN_END}), hooks({H_DEFEATED})) {
  if (&p != &P(b, me)) { if (h == H_TURN_END && alive(p) && p.v[0] < 9) p.v[0]++; return; }
  switch (h) {
    case H_APPEAR: if (p.v[0] >= 6) p.v[1] = b.turn; break;
    case H_ST_TRY: if (p.v[1] == b.turn) b.st.immune = 1; break;
    case H_ROUND_START:
      if (const SkillDef* k = chosen(b, me); k && k->cat != ATTR) turns_fx(b, me, J_IGN_DEF, 1);
      break;
    case H_PRIO: if (p.w[0] == b.turn && chosen(b, me)) b.prio[me]++; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 30 * p.v[0]; break;
    case H_AFTER:
      if (!my_atk(b, me)) break;
      if (b.cx.hit && b.cx.dealt > 0 && b.cx.dealt < 300) p.w[0] = (i16)(b.turn + 1);
      if (p.v[0] > 0) { p.v[0]--; p.w[4] = b.turn; if (has_eff(b.cx.sk, 1543) && fx_ok(b)) kill_fx(b, me, 1543); pct_dmg(b, me, opp(me), frac(b, me, 1, 4)); }
      break;
    case H_DEFEATED: p.v[0] = 0; break;
  }
}
FX_ON(J_IGN_DEF, H_PRE) { if (b.cx.atk == me) b.ign_up[opp(me)] |= 1 << DEF | 1 << SPD; }
NOOP(1543)
FX_ON(1543, H_KILL) { Pet& p = P(b, me); if (p.sm == 1258 && p.w[4] == b.turn && p.v[0] < 9) p.v[0]++; }
FX_USE(1053) { react_fx(b, me, 1053, a[0], {a[1], a[2]}); }
FX_ON(1053, H_AFTER) {
  if (b.cx.atk != opp(me) || b.cx.cat == ATTR) return;
  const int st = t.a[0], den = t.a[1];
  if (inflict(b, me, opp(me), st) != INF_OK) heal_frac(b, me, 1, den);
}
FX_WHILE(1544, H_PRIO) { if (has_shield(b, opp(me))) b.prio[me]++; }
FX_WHILE(1546, H_POWER) {
  if (b.cx.atk != me) return;
  const int layers = P(b, me).sm == 1258 ? P(b, me).v[0] : 0;
  b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], std::min<int>(120, a[1] + a[2] * layers));
}
FX_WHILE(1547, H_PRIO) { if (P(b, me).sm == 1258) b.prio[me] += P(b, me).v[0] / 3; }
FX_USE(1548) { kill_fx(b, me, 1548, {a[0]}); }
FX_ON(1548, H_NOT_KILL) { next_fx(b, me, J_GUARD_HALF, 1, {t.a[0]}); }
FX_ON(J_GUARD_HALF, H_DOWN, H_XDMG) {
  if (h == H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }
  else if (b.xd.tgt == me) b.xd.amt -= b.xd.amt * t.a[0] / 100;
}
FX_USE(1550) {
  const Pet& p = P(b, me); int v = p.hpmax / 2;
  if (!(p.sm == 1258 && p.v[0] >= 8)) v = cost_hp(b, me, v);
  true_dmg(b, me, opp(me), v * 2 / 3);
}

// ═════════ 4505 婕克拉德 ═════════
// w[0]=n≥12 生效回合号，w[1]=当回合重置的级数
SOULMARK(1719, hooks({H_ROUND_START, H_AFTER, H_BATTLE_END}), sm_1719) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      drop(b, me, o, ACC, 2);
      int sum = 0; bool all_up = true, all_dn = true;
      for (int i = 0; i < 6; i++) { const int v = P(b, o).stage[i]; sum += v; all_up &= v > 0; all_dn &= v < 0; }
      const int k = sum < 0 ? -sum : sum; p.w[1] = 0;
      if (k >= 2) inflict(b, me, o, S_PARASITE);
      if (k >= 6 && (all_up || all_dn)) {
        if (all_up) boost_all(b, o, 1); else drop_all(b, me, o, 1);
        for (int i = 0; i < 6; i++) { const int v = P(b, o).stage[i], mine = P(b, me).stage[i]; if (v > mine) boost(b, me, i, v - mine); else if (v < mine) P(b, me).stage[i] = (i8)v; }
      }
      if (k >= 12) p.w[0] = b.turn;
      break;
    }
    case H_AFTER:
      if (p.w[0] != b.turn) break;
      for (int i = 0; i < 6; i++) { i8& v = P(b, o).stage[i]; p.w[1] = (i16)(p.w[1] + (v < 0 ? -v : v)); v = 0; }
      break;
    case H_BATTLE_END: if (p.w[0] == b.turn && p.w[1] > 0) { drain_fix(b, me, 100 * p.w[1]); p.w[1] = 0; } break;
  }
}
FX_USE(1467) {
  int l[6] = {0, 1, 2, 3, 4, 5}, m = 6; const int add = a[1] * (acted_first(b, me) ? 2 : 1);
  for (int k = 0; k < a[0] && m > 0; k++) { const int i = b.cfg.det ? 0 : rnd(b, m); boost(b, me, l[i], add); for (int j = i; j < m - 1; j++) l[j] = l[j + 1]; m--; }
}
FX_USE(1566) { turns_fx(b, me, 1566, a[0]); }
FX_ON(1566, H_NEW_END) { reverse_up(b, me, opp(me)); }
FX_USE(1569) {                                                              // [几率, 异常, 次数?, 异常, 次数?]
  if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK) count_fx(b, me, J_ATKUP, a[2], {100});
  else { inflict(b, me, me, a[3]); imm_atk_n(b, me, a[4]); }
}
FX_ON(J_ATKUP, H_UP, H_AFTER) {
  if (!my_atk(b, me)) return;
  if (h == H_UP) b.cx.up += t.a[0]; else use_cnt(b, me, t);
}
FX_WHILE(1881, H_PRE) { if (b.cx.atk == me && any_st(b, opp(me))) b.inv_up[opp(me)] = 63; }
FX_WHILE(1982, H_UP) {
  if (!my_atk(b, me) || !fx_ok(b)) return;
  for (int i = 0; i < 6; i++) if (P(b, me).stage[i] != P(b, opp(me)).stage[i]) return;
  dmg_up(b, 100);
}
FX_USE(1983) { turns_fx(b, me, 1983, a[0], {a[1]}); }
FX_ON(1983, H_DMG_PRE) { if (b.cx.atk == me) drain_fix(b, me, t.a[0], true); }

// ═════════ 4208 锢灵·舞 ═════════
// w[0]=回合开始时 1 体力过半 2 体力低于一半，w[1]=该判定的回合号
SOULMARK(1427, hooks({H_ROUND_START, H_AFTER, H_BATTLE_END}), sm_1427) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = hp_above(b, me, 1, 2) ? 1 : hp_below(b, me, 1, 2) ? 2 : 0; p.w[1] = b.turn; break;
    case H_AFTER:
      if (foe_atk(b, me) && b.cx.dealt > 0) {
        if (b.cx.dealt < 400) plain(bind_next(b, me, E_SEAL_ATTR_T, 1, {}, 1427));
        else if (b.cx.dealt > 400) plain(bind_next(b, me, J_SEAL_ATK_T, 1));
      }
      if (my_atk(b, me) && p.w[1] == b.turn && p.w[0] == 1 && inflict(b, me, o, S_BIND) != INF_OK) pct_max(b, me, o, 1, 3);
      break;
    case H_BATTLE_END:
      if (p.w[1] == b.turn && p.w[0] == 2) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }
      break;
  }
}
FX_ON(J_SEAL_ATK_T, H_VALID) { if (foe_atk(b, me)) invalid_skill(b); }
FX_USE(1062) { if (steal_up(b, me, opp(me)) > 0) drain_pct(b, me, 1, a[0], true); }
FX_USE(1158) {
  int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0;
  if (k) fix_dmg(b, me, opp(me), k / std::max<int>(1, a[0]) * a[1] * (foe_nemesis(b, me) ? 2 : 1));
}

// ═════════ 4632 卡威治 ═════════
// v[0]=已触发次数
SOULMARK(1838, hooks({H_ROUND_START, H_AFTER}), sm_1838) {
  const int o = opp(me);
  if (h == H_ROUND_START) {
    if (p.v[0] < 4 && any_st(b, me) && cure(b, me) > 0) {
      p.v[0]++; add_hpmax(b, me, p.hpmax0 / 10); boost_all(b, me, 1);
    }
    return;
  }
  if (b.cx.atk != me) return;
  const int d = P(b, me).hp - P(b, o).hp;
  if (d > 0) pct_dmg(b, me, o, d * 30 / 100);
  else if (d < 0) rand_st(b, me, 1, 100, bit(S_BURN) | bit(S_FROSTBITE) | bit(S_POISON));
}
FX_WHILE(1081, H_PRIO) { if (has_up(b, opp(me))) b.prio[me]++; }
FX_WHILE(1744, H_UP) {
  if (!my_atk(b, me) || !fx_ok(b)) return;
  for (i16 k : P(b, opp(me)).sk) if (k && SK[k].id <= STONE0) return;
  b.cx.up += a[0];
}

// ═════════ 4912 生之焰·灰蛾 ═════════
// v[0]=渐烬，v[1]=首次效果已无视时点，v[2]=已燃尽火系，v[3]=免死已用（渐烬上限 0）；w[0]=本次在场己方出过攻击，w[1]=对手首次攻击的回合号，w[2]=对手首次攻击已出现
SOULMARK(2099, hooks({H_PRIO, H_PRE, H_DMG_PRE, H_UP, H_DOWN, H_AFTER, H_LETHAL}), sm_2099, 0, hooks({H_LETHAL})) {
  const int o = opp(me);
  switch (h) {
    case H_PRIO: if (chosen(b, me)) b.prio[me] += p.v[0] / 5; break;
    case H_PRE: if (foe_atk(b, me) && !p.w[2]) { p.w[2] = 1; p.w[1] = b.turn; } break;
    case H_DMG_PRE:
      if (!my_atk(b, me)) break;
      if (!p.w[0] || p.v[1]) { ash_gain(b, me, p); drain_pct(b, me, 1, 3, true); if (b.pk.immune) p.v[1] = 1; }
      p.w[0] = 1;
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 10 * p.v[0]; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[1] == b.turn) b.cx.down += 50; break;
    case H_AFTER: if (foe_atk(b, me) && p.w[1] == b.turn && b.cx.eff > 0 && b.cx.eff < 1) seal_attr(b, o, 1); break;
    case H_LETHAL: {
      if (b.le.kind == K_KILL || b.le.kind == K_COST || b.le.keep || p.v[0] <= 0) break;
      const int layers = p.v[0]; p.v[0] = 0;
      const int before = p.hp; heal(b, me, p.hpmax, true);
      if (p.hp <= before && before < p.hpmax) break;                  // 恢复被禁止：层数照扣
      b.le.keep = p.hp; p.v[3] = 1; cure(b, me); clear_down(b, me); imm_atk_n(b, me, 1); sea_add(b, me, layers);
      break;
    }
  }
}
FX_ON(J_SEA, H_ROUND_START, H_NEW_END, H_TURN_END, H_DEFEATED2, H_KILL2) {
  switch (h) {
    case H_NEW_END: for (int i = 0; i < 2; i++) if (real_st(b, i, S_BURN) && P(b, i).status[S_BURN] < 127) P(b, i).status[S_BURN]++; break;
    case H_TURN_END: if (P(b, me).sm != 2099 && --t.a[0] <= 0) del_fx(b, me, t); break;
    case H_DEFEATED2: if (P(b, me).dead) vanish(b, me, b.s[me].act); break;
    case H_KILL2: if (P(b, opp(me)).dead) vanish(b, opp(me), b.s[opp(me)].act); break;
    case H_ROUND_START: for (int k = 0; k < 2; k++) for (int i = 0; i < b.s[k].n; i++) if (b.s[k].pet[i].dead && !b.s[k].pet[i].gone) vanish(b, k, i); break;
  }
}
FX_WHILE(758, H_POWER) { if (b.cx.atk == me && (has_st(b, me, S_BURN) || has_st(b, opp(me), S_BURN))) b.cx.power = (i16)(b.cx.power * a[0]); }
FX_USE(1675) { if (reverse_up(b, me, opp(me))) react_fx(b, me, E_NO_SELF_HEAL, a[0]); }
FX_USE(2248) {
  if (b.cx.slot < 0) return;
  const int v = P(b, me).pp[b.cx.slot] * a[0] / 100;
  for (int i = 0; i < 5; i++) if (i != b.cx.slot) pp_add(b, me, i, v);
}
FX_USE(2297) { if (reverse_down(b, me)) boost_all(b, me, a[0]); }
FX_USE(2506) {
  Pet& p = P(b, me); const TypeDef d = TYPE[p.type]; constexpr int FIRE = 3, NORMAL = 8;
  if (d.a != FIRE && d.b != FIRE) return;
  const int rest = d.a == FIRE ? d.b : d.a; p.type = p.type0 = (u8)type_ix(rest ? rest : NORMAL);
  if (p.sm == 2099) p.v[2] = 1;
}

// ═════════ 4553 万里春·北鸟 ═════════
// v[0]=记录的异常编号+1；w[0]=等待记录下一个异常
SOULMARK(1763, hooks({H_APPEAR, H_ST_IN, H_DOWN, H_AFTER, H_BATTLE_END}), sm_1763) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      p.w[0] = 0; inflict(b, me, o, S_CONFUSE, 100, 2); inflict(b, me, me, S_CONFUSE, 100, 2); p.w[0] = 1;
      break;
    case H_ST_IN: {
      if (b.st.tgt != me || !p.w[0]) break;
      const int id = b.st.id; p.w[0] = 0; p.v[0] = (i16)(id + 1);
      if (id != S_CONFUSE) { cure(b, me, bit(id)); b.st_conv = 1; }
      put_st(b, me, S_CONFUSE, 3);
      break;
    }
    case H_DOWN: if (foe_atk(b, me) && !p.v[0]) b.cx.down += 30; break;
    case H_AFTER:
      if (my_atk(b, me) && p.v[0] && inflict(b, me, o, p.v[0] - 1) != INF_OK) plain(bind_fx(b, me, E_SEAL_ATTR_T, 2, {}, 1763));
      break;
    case H_BATTLE_END: {
      int total = 0; for (int k = 0; k < 2; k++) for (int i = 0; i < N_STATUS; i++) if (P(b, k).stmask >> i & 1) total += P(b, k).status[i];
      if (total <= 0) break;
      heal(b, me, 60 * total);
      if (total <= 5) break;
      const int n = cure(b, me) + cure(b, o);
      for (int i = 0; i < n; i++) drop_all(b, me, o, 1);
      if (n > 0) add_fx(b, me, J_SPRING, -1, -1, TF_SIDE, {n, b.turn});
      break;
    }
  }
}
FX_ON(J_SPRING, H_OPP_ENTER, H_TURN_END) {
  if (h == H_TURN_END) { if (b.turn > t.a[1]) del_fx(b, me, t); return; }
  if (b.turn > t.a[1] + 1) { del_fx(b, me, t); return; }
  const int n = t.a[0];
  if (rand_st(b, me, n, 100, ST_RAND_NL) && P(b, me).sm == 1763 && P(b, me).v[0]) {
    const int st = P(b, me).v[0] - 1; P(b, me).v[0] = 0; inflict(b, me, opp(me), st);
  }
  del_fx(b, me, t);
}
FX_WHILE(2072, H_PRIO, H_PRE) {
  if (!any_st(b, me)) return;
  if (h == H_PRIO) b.prio[me]++; else if (b.cx.atk == me) b.cx.must_hit = 1;
}
FX_USE(1734) {
  if (has_round_fx(b, opp(me))) { if (dispel(b, me, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
  else b.cx.up0 += a[2];
}

// ═════════ 4511 不破帝·南霜 ═════════
// w[0]=本次出手复制了对手的能力提升 2 / 仅等级不同 1；w[1]=增伤生效回合号，w[2]=增伤百分比；w[3]=不破诛罚生效到的回合号
SOULMARK(1725, hooks({H_APPEAR, H_PRE, H_UP, H_AFTER, H_BATTLE_END, H_SPEED, H_ST_TRY}), sm_1725) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: boost_all(b, me, 1); boost_all(b, o, 1); break;
    case H_PRE: {
      if (b.cx.atk != me) break;
      p.w[0] = 0;
      if (p.w[3] == b.turn) b.inv_up[o] = 63;
      if (b.cx.cat == ATTR) break;
      bool differ = false; for (int i = 0; i < 6; i++) differ |= P(b, me).stage[i] != P(b, o).stage[i];
      if (!differ) break;
      int got = 0; for (int i = 0; i < 6; i++) { const int v = P(b, o).stage[i], mine = P(b, me).stage[i]; if (v > 0 && v > mine) got += boost(b, me, i, v - mine); }
      p.w[0] = got ? 2 : 1;
      break;
    }
    case H_UP: if (my_atk(b, me) && p.w[1] == b.turn) b.cx.up += p.w[2]; break;
    case H_AFTER:
      if (b.cx.atk != me || !p.w[0]) break;
      add_cover(b, me, sum_up(b, o) * 60);
      if (p.w[0] == 2) { inflict(b, me, o, S_STAGNATE); inflict(b, me, me, S_STAGNATE); }
      p.w[0] = 0;
      break;
    case H_SPEED: if (p.w[3] == b.turn && b.prio[o] > b.prio[me]) b.prio[o] = b.prio[me]; break;
    case H_ST_TRY: if (b.turn <= p.w[3] && (ST_CTRL >> b.st.id & 1)) b.st.immune = 1; break;
    case H_BATTLE_END: {
      const int v = b.s[o].shield; if (v < 30) break;
      p.w[1] = (i16)(b.turn + 1); p.w[2] = (i16)std::min(30000, 6 * (v / 30));
      if (v < 300) break;
      clear_shield(b, o);
      if (b.s[o].shield > 0) break;                 // 护盾无法被消除
      add_shield(b, o, v - 300); cure(b, me, ST_CTRL); p.w[3] = (i16)(b.turn + 1);
      break;
    }
  }
}
FX_USE(825) { if (has_up(b, opp(me))) pct_max(b, me, opp(me), 1, a[0]); }
FX_USE(1828) {
  const int o = opp(me), before = b.s[o].shield + b.s[o].cover;
  clear_shield(b, o); clear_cover(b, o);
  const int gone = before - b.s[o].shield - b.s[o].cover;
  if (gone > 0) pct_dmg(b, me, o, gone * a[0] / 100);
}
FX_USE(1933) { kill_fx(b, me, 1933, {a[0], a[1]}); }
FX_ON(1933, H_KILL) { inflict(b, me, me, t.a[1], t.a[0]); }
FX_USE(2002) { if (!has_up(b, opp(me)) && dispel(b, me, opp(me))) inflict(b, me, opp(me), a[0]); }
FX_WHILE(2003, H_UP) { if (my_atk(b, me) && fx_ok(b) && has_up(b, opp(me))) b.cx.up += a[0] * (b.cx.acted_first ? 2 : 1); }
FX_USE(2004) { if (!has_up(b, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(2005) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) add_shield(b, opp(me), a[2]); }
FX_USE(2007) { turns_fx(b, me, 2007, a[0], {a[1], a[2]}); }
FX_ON(2007, H_DMG_PRE, H_NEW_END) {
  if (h == H_DMG_PRE) { if (b.cx.atk == me) heal_frac(b, me, 1, std::max<int>(1, t.a[0])); return; }
  if (!has_up(b, opp(me))) return;
  const int n = t.a[1]; drain_fix(b, me, n); add_shield(b, opp(me), n);
}
FX_USE(2008) { react_fx(b, me, 2008, a[0], {a[1]}); }
FX_ON(2008, H_UP_LOST) { if (b.ev2 != 2) count_fx(b, me, E_IMM_ST_N, t.a[0]); }
FX_USE(2010) { b.cx.up0 += a[1] * 100 * (b.s[opp(me)].shield / std::max<int>(1, a[0])); }   // 列在 1828 之前，读消除前的护盾

// ═════════ 3434 天父·奥丁 ═════════
// w[0]=随机异常未触发的回合号，w[1]=先制+1 的回合号
SOULMARK(750, hooks({H_ROUND_START, H_PRIO, H_DMG_PRE, H_BATTLE_END}), sm_750) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: if (!rand_st(b, me, 1, 50)) p.w[0] = b.turn; break;
    case H_PRIO: if (p.w[1] == b.turn && chosen(b, me)) b.prio[me]++; break;
    case H_DMG_PRE:
      if (my_atk(b, me)) { const int n = __builtin_popcountll(P(b, o).stmask); if (n) drain_fix(b, me, 150 * n, true); }
      break;
    case H_BATTLE_END:
      if (p.w[0] == b.turn) { heal_frac(b, me, 1, 3); p.w[1] = (i16)(b.turn + 1); }
      if (p.hp > P(b, o).hp) for (int i = 0; i < N_STATUS; i++) if (P(b, o).stmask >> i & 1) P(b, o).status[i] = 3;
      break;
  }
}

// ═════════ 4332 鲍尔斯 ═════════
// w[0]=回合开始时处于异常的回合号
SOULMARK(1904, hooks({H_ROUND_START, H_HIT, H_DOWN, H_BATTLE_END}), sm_1904) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: if (any_st(b, me)) p.w[0] = b.turn; break;
    case H_HIT: if (foe_atk(b, me) && p.w[0] == b.turn) b.cx.dodge = 1; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[0] == b.turn) b.cx.down += 50; break;
    case H_BATTLE_END:
      if (any_st(b, me) || any_st(b, o)) inflict(b, me, o, S_PARA);
      if (!any_st(b, me) || !any_st(b, o)) heal_frac(b, me, 1, 3);
      break;
  }
}
FX_USE(439) { react_fx(b, me, 439, a[0], {a[1]}); }
FX_ON(439, H_USE_END) { if (b.cx.atk == opp(me) && (has_down(b, me) || any_st(b, me))) fix_dmg(b, me, opp(me), t.a[0]); }
FX_USE(719) { kill_fx(b, me, 719, {a[0], a[1]}); }
FX_ON(719, H_NOT_KILL) { inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(2460) {
  const int o = opp(me); u64 m = P(b, o).stmask; i8 left[N_STATUS]; memcpy(left, P(b, o).status, sizeof left);
  m &= ~bit(S_RESIST);
  if (m) { cure(b, o, m); for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) put_st(b, me, i, left[i]); }
  const u64 mine = P(b, me).stmask & ~bit(S_RESIST);
  const bool aux = mine & ~(ST_CTRL | ST_WEAK);
  if (aux || (mine & ST_CTRL)) bind_fx(b, me, J_FXOFF, 1);
  if (aux || (mine & ST_WEAK)) P(b, me).w[1] = b.turn;
}
FX_WHILE(2460, H_UP) { if (my_atk(b, me) && P(b, me).w[1] == b.turn) dmg_up(b, 100); }
FX_ON(J_FXOFF, H_VALID) { if (b.cx.atk == opp(me)) b.cx.fx_off = 1; }

// ═════════ 3716 该洛西斯 ═════════
namespace {
void magic_shield(B& b, int me) { plain(react_fx(b, me, b.cx.cat != ATTR ? J_SHADOW : J_NETHER, 2)); }
}
FX_ON(J_SHADOW, H_HIT) { if (foe_atk(b, me) && b.cx.cat == PHY) b.cx.dodge = 1; }
FX_ON(J_NETHER, H_HIT) { if (foe_atk(b, me) && b.cx.cat == SPE) b.cx.dodge = 1; }
SOULMARK(993, hooks({H_AFTER, H_BATTLE_END}), sm_993) {
  const int o = opp(me);
  if (h == H_AFTER) { if (b.cx.atk == me) magic_shield(b, me); return; }
  const int got = heal_frac(b, me, 1, 3);   // 实际恢复量类月亮（opus936805394643157064）
  if (p.hp < P(b, o).hp && got > 0) pct_dmg(b, me, o, got);
}
SOULMARK(1769, hooks({H_ST_TRY, H_UP, H_DOWN, H_PINK_IN, H_AFTER, H_BATTLE_END}), sm_1769) {
  const int o = opp(me);
  const bool behind = b.s[me].shield < b.s[o].shield;
  switch (h) {
    case H_ST_TRY: if (b.st.id == S_STONE) b.st.immune = 1; break;
    case H_UP: if (my_atk(b, me) && b.s[me].shield > b.s[o].shield) b.cx.up += 50; break;
    case H_DOWN: if (foe_atk(b, me) && behind) b.cx.down += 50; break;
    case H_PINK_IN: if (behind) b.pk.amt -= b.pk.amt / 2; break;
    case H_AFTER:
      if (b.cx.atk != me) break;
      magic_shield(b, me);
      if (find_fx(b, me, J_SHADOW) && find_fx(b, me, J_NETHER)) inflict(b, me, o, S_TIRED);
      break;
    case H_BATTLE_END:
      if (p.hp > P(b, o).hp) shield_same(b, me, frac(b, me, 1, 3));
      else if (p.hp < P(b, o).hp) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      break;
  }
}
FX_USE(1661) { reshield(b, me, 1661, a[0]); add_fx(b, me, 1661, -1, -1, 0, {a[1], a[2]}, a[2]); }
FX_ON(1661, H_SHIELD_LOST) { const int pct = t.a[0], st = t.a[1]; del_fx(b, me, t); inflict(b, me, opp(me), st, pct); }
FX_USE(1662) {
  const int v = b.s[me].shield, o = opp(me); if (v <= 0) return;
  clear_shield(b, me); const int before = P(b, o).hp; fix_dmg(b, me, o, v);
  if (b.hp_kept(o, before)) heal(b, me, v);
}
FX_USE(1938) { add_shield(b, opp(me), a[0]); }
FX_WHILE(2080, H_POWER) { if (b.cx.atk == me && has_shield(b, me)) b.cx.power = (i16)(b.cx.power * (100 + a[0]) / 100); }

// ═════════ 4658 仿生兽·库比 ═════════
namespace { thread_local bool cube_conv = false; }      // 转成的沉默不再被记录
// w[0]=登场回合号，w[1..4]=异常记录（编号+1，按先后）
SOULMARK(1860, hooks({H_APPEAR, H_ST_IN, H_UP, H_AFTER, H_TURN_END, H_LEAVE}), sm_1860) {
  int n = 0; for (int i = 1; i <= 4; i++) n += p.w[i] != 0;
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; break;
    case H_ST_IN: {
      if (b.st.tgt != me || cube_conv || !p.w[0] || b.turn >= p.w[0] + 3) break;
      const int id = b.st.id; if (n < 4) p.w[1 + n] = (i16)(id + 1);
      if (id != S_SILENCE) { cure(b, me, bit(id)); b.st_conv = 1; }
      cube_conv = true; put_st(b, me, S_SILENCE, 3); cube_conv = false;
      break;
    }
    case H_UP: if (my_atk(b, me)) b.cx.up += 30 * n; break;
    case H_AFTER:
      if (!my_atk(b, me) || !n || b.turn < p.w[0] + 3) break;
      for (int i = 1; i < 4; i++) p.w[i] = p.w[i + 1];
      p.w[4] = 0; drain_pct(b, me, 1, 3, true);
      break;
    case H_TURN_END: if (n) heal(b, me, p.hpmax * 15 / 100 * n); break;
    case H_LEAVE: if (n && !bench_ally(b, me)) add_fx(b, me, J_CUBE_PASS, -1, -1, TF_SIDE, {p.w[1], p.w[2], p.w[3], p.w[4]}); break;
  }
}
FX_ON(J_CUBE_PASS, H_ENTER) {
  int v[4]; for (int i = 0; i < 4; i++) v[i] = t.a[i];
  del_fx(b, me, t); for (int i = 0; i < 4; i++) if (v[i]) inflict(b, me, me, v[i] - 1);
}

// ═════════ 4750 云境归真·始祖灵兽 ═════════
namespace {
// 琼花仙荼的三条效果。tgt=承受方，src=施加方；last=上次“首次恢复”的回合号
void qiong(B& b, int src, int tgt, int h, i16& last) {
  if (h == H_PHASE) { if (b.acting == src) true_dmg(b, src, tgt, frac(b, tgt, 1, 6)); return; }
  if (b.hl_tgt != tgt || b.heal_block || b.ev <= 0) return;
  if (b.potion) { b.heal_block = 1; cost_hp(b, tgt, b.ev); return; }
  if (last != b.turn) { last = b.turn; inflict(b, src, tgt, S_POISON, 100, 2); }
}
}
// v[0]=对手中毒改为琼花仙荼时，上次“首次恢复”的回合号
SOULMARK(1954, hooks({H_BATTLE_END, H_NOT_KILL, H_PHASE, H_HEAL_IN}), sm_1954, hooks({H_PHASE, H_HEAL_IN})) {
  const int o = opp(me);
  if (h == H_PHASE || h == H_HEAL_IN) {
    if (find_fx(b, o, J_QIONG) || !real_st(b, o, S_POISON)) return;
    qiong(b, me, o, h, p.v[0]);
    return;
  }
  if (h == H_BATTLE_END) {
    if (p.hp > b.s[me].snap.hp) {
      boost_all(b, me, 1); boost(b, me, DEF, 2); boost(b, me, SPD, 2);
      if (hp_above(b, me, 1, 2)) add_fx(b, o, J_QIONG, 3, -1, TF_MARK, {0});
    } else {
      const bool low = hp_below(b, me, 1, 2); const int got = heal(b, me, frac(b, me, 1, 3) * (low ? 2 : 1));
      if (low && got > 0) pct_dmg(b, me, o, got);
    }
    return;
  }
  if (!b.s[me].acted || b.s[me].cat < 0 || b.s[me].cat == ATTR) return;
  if (P(b, o).hp < b.s[o].snap.hp) plain(turns_fx(b, me, 58, 2));
  else plain(bind_fx(b, me, BK_NO_SWITCH, 1, {}, 1954));
}
FX_ON(J_QIONG, H_PHASE, H_HEAL_IN) { qiong(b, opp(me), me, h, t.a[0]); }
FX_MISS(2288) { if (b.cx.invalid || b.cx.dodge) add_fx(b, opp(me), J_QIONG, 3, -1, TF_MARK, {0}); }

// ═════════ 4629 霜之荆棘·蒙鲁特 ═════════
// v[0]=固有霜棘已失去；w[0]=下回合得霜棘的技能位+1，w[1]=它生效的回合号，w[2]=减伤生效回合号
namespace {
bool frost(const B& b, const Pet& p, int slot) { return (slot == 0 && !p.v[0]) || (p.w[1] == b.turn && p.w[0] == slot + 1); }
}
SOULMARK(1836, hooks({H_TURN_END, H_PRIO, H_PRE, H_AFTER, H_DOWN, H_USE_END}), sm_1836, 0, hooks({H_USE_END})) {
  const int o = opp(me);
  switch (h) {
    case H_TURN_END: {
      int best = -1, high = 0, ties = 0;
      for (int i = 0; i < 5; i++) if (p.sk[i]) {
        p.pp[i] = (i8)std::min<int>(rnd(b, 1, 5), p.ppmax[i]);
        if (p.pp[i] > high) { high = p.pp[i]; best = i; ties = 1; } else if (p.pp[i] == high) ties++;
      }
      p.w[0] = 0;
      if (ties == 1) { p.w[0] = (i16)(best + 1); p.w[1] = (i16)(b.turn + 1); } else p.w[2] = (i16)(b.turn + 1);
      break;
    }
    case H_PRIO: if (chosen(b, me) && frost(b, p, b.s[me].arg)) b.prio[me]++; break;
    case H_PRE: if (b.cx.atk == me && b.cx.slot >= 0 && frost(b, p, b.cx.slot)) { b.cx.must_hit = 1; b.cx.ign_imm = 1; b.cx.ign_cap = 1; } break;
    case H_AFTER:
      if (b.cx.atk == me && b.cx.slot >= 0 && frost(b, p, b.cx.slot) && inflict(b, me, o, S_FROSTBITE) != INF_OK) inflict(b, me, o, S_BIND);
      break;
    case H_DOWN: if (foe_atk(b, me) && p.w[2] == b.turn) b.cx.down += 25; break;
    case H_USE_END: if (b.cx.atk == o && p.hp <= 0 && !p.v[0]) { p.v[0] = 1; p.hp = 1; cure(b, me); } break;
  }
}
FX_USE(670) { turns_fx(b, me, 670, a[0], {a[3], a[2]}); }
FX_ON(670, H_NEW_END) { pct_dmg(b, me, opp(me), panel_val(b, me, t.a[1]) * t.a[0] / 100); }
FX_USE(680) { if (acted_first(b, me)) inflict(b, me, opp(me), a[1], a[0], a[2]); }
FX_WHILE(1486, H_UP) { if (my_atk(b, me) && fx_ok(b) && chance(b, a[0] * (has_shield(b, me) ? 2 : 1))) dmg_up(b, 100); }
FX_USE(1777) {
  if (has_round_fx(b, opp(me))) dispel(b, me, opp(me));
  else inflict(b, me, opp(me), a[1], a[0]);
}
FX_USE(2156) {
  const int o = opp(me);
  if (b.s[o].shield <= 0) return;
  clear_shield(b, o); if (b.s[o].shield > 0 || inflict(b, me, o, a[1], a[0]) == INF_OK) return;
  reshield(b, me, 2156, a[2]); add_fx(b, me, 2156, -1, -1, 0, {});
}
FX_ON(2156, H_SHIELD_LOST) { del_fx(b, me, t); }

// ═════════ 3983 灵·辰坤星魂 ═════════
// v[0]=已重生；w[0]=辰星石护盾还在，w[1]=护盾消失的回合号，w[2]=本回合按异常减伤的回合号，w[3]=本回合护罩值，w[4]=护罩分支回合号
SOULMARK(2030, hooks({H_APPEAR, H_SHIELD_LOST, H_ROUND_START, H_BATTLE_END, H_LETHAL, H_DOWN, H_PINK_IN, H_XDMG, H_HURT}), sm_2030, 0, hooks({H_LETHAL})) {
  const int o = opp(me); const bool re = p.v[0];
  const int guard = std::max<int>(1, p.st[DEF] + p.st[SPD]), num = re ? 60 : 50;
  switch (h) {
    case H_APPEAR: if (!re) { p.w[0] = 1; add_shield(b, me, frac(b, me, 1, 3)); } break;
    case H_SHIELD_LOST: if (p.w[0]) { p.w[0] = 0; p.w[1] = b.turn; } break;
    case H_ROUND_START: {
      if (p.w[0] && !re && b.s[me].shield > 0 && !(P(b, o).fresh == 2 && inflict(b, me, o, S_XINGSHU, 100, 3) == INF_OK)) inflict(b, me, me, S_DILI, 100, 3);
      const bool sick = any_st(b, me) || (re && any_st(b, o)), clean = !any_st(b, me) || (re && !any_st(b, o));
      if (sick) p.w[2] = b.turn;
      if (clean) {
        int lost = 0; const Pet& q = P(b, o); for (int i = 0; i < 5; i++) if (q.sk[i]) lost += q.ppmax[i] - q.pp[i];
        const int v = std::min(30000, lost * q.hpmax / (re ? 50 : 100) + p.hpmax / (re ? 2 : 3));
        p.w[3] = (i16)v; p.w[4] = b.turn; add_cover(b, me, v);
      }
      break;
    }
    case H_BATTLE_END:
      if (p.w[1] == b.turn) pp_add_all(b, me, 99);
      if (p.w[2] == b.turn && inflict(b, me, o, S_XINGSHU) != INF_OK) count_fx(b, me, J_STONE_NEXT, 1);
      break;
    case H_LETHAL:
      if (re || !p.w[0] || b.s[me].shield <= 0 || b.le.kind == K_KILL || b.le.kind == K_COST || b.le.keep) break;
      p.v[0] = 1; p.w[0] = 0; for (int i = 0; i < 5; i++) p.st[i] = (i16)std::max(1, p.st[i] - p.st[i] / 2);
      b.le.keep = p.hpmax; if (p.revived < 255) p.revived++; pp_add_all(b, me, 99); TR("    [%d] 消耗能力值重生", me);
      break;
    case H_DOWN: if (foe_atk(b, me) && p.w[2] == b.turn) b.cx.down += std::min(100, num * guard / std::max<int>(1, p.hpmax)); break;
    case H_PINK_IN: if (p.w[2] == b.turn) b.pk.amt -= b.pk.amt * std::min(100, num * p.hpmax / guard) / 100; break;
    case H_XDMG: if (b.xd.tgt == me && p.w[2] == b.turn) b.xd.amt -= b.xd.amt * std::min(100, num * p.hpmax / guard) / 100; break;
    case H_HURT:
      if (b.hu.kind == K_TRUE && p.hp > 0 && p.w[4] == b.turn) { heal(b, me, p.w[3]); if (reverse_up(b, me, o)) inflict(b, me, o, S_DILI); }
      break;
  }
}
FX_ON(J_STONE_NEXT, H_AFTER) { if (my_atk(b, me)) { use_cnt(b, me, t); inflict(b, me, opp(me), S_STONE); } }
FX_WHILE(61, H_POWER) { if (b.cx.atk == me) set_power(b, rnd(b, 50, 150)); }
FX_USE(1537) {
  const int c = b.s[me].cover; if (c <= 0) return;
  clear_cover(b, me); fix_dmg(b, me, opp(me), c < a[0] ? c * 2 : c);
}
FX_USE(2368) { count_fx(b, me, J_LOWDEF, a[0], {a[1]}); }
FX_ON(J_LOWDEF, H_POWER, H_AFTER) {
  if (!my_atk(b, me)) return;
  if (h == H_POWER) { b.cx.def_val = std::min(stat_val(b, me, DEF), stat_val(b, me, SPD)); return; }
  const int st = t.a[0], dealt = b.cx.dealt; use_cnt(b, me, t);
  if (dealt <= 0) inflict(b, me, opp(me), st);
}
FX_USE(2369) {
  if (acted_first(b, me)) return;
  const int k = dispel(b, me, opp(me)) + dispel(b, me, me);
  if (k) bind_next(b, me, E_SEAL_ATTR_T, a[0], {}, 2369);
}
FX_USE(2370) { heal_frac(b, me, 1, std::max<int>(1, a[0])); }
FX_MISS(2370) { if (b.cx.invalid || b.cx.dodge) { heal_frac(b, me, 1, 3); inflict(b, me, opp(me), S_STONE); } }

// ═════════ 3631 跃迁狂剑·兰斯洛特 ═════════
// w[0]=回合开始时有能力提升的回合号，w[1]=本次挡下的致命伤害，w[2]=先制+3 的回合号
SOULMARK(1581, hooks({H_ROUND_START, H_PRIO, H_BLOCK, H_AFTER, H_DMG_PRE, H_UP_LOST}), sm_1581) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: if (has_up(b, me)) p.w[0] = b.turn; break;
    case H_PRIO: if (p.w[2] == b.turn && chosen(b, me)) b.prio[me] += 3; break;
    case H_BLOCK: if (foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0) { p.w[1] = (i16)std::min(30000, b.cx.dmg); block_dmg(b); } break;
    case H_AFTER:
      if (!foe_atk(b, me) || !p.w[1]) break;
      { const int v = p.w[1]; p.w[1] = 0; pct_dmg(b, me, o, v); }
      true_dmg(b, me, o, 300); heal(b, me, 300); p.w[2] = (i16)(b.turn + 1);
      break;
    case H_DMG_PRE: if (my_atk(b, me) && p.w[0] == b.turn) drain_pct(b, me, 1, 3); break;
    case H_UP_LOST:
      if (b.ev2 == 2) break;
      if (inflict(b, me, o, S_PALSY) != INF_OK) { dispel(b, me, o); add_fx(b, me, J_FOE_CRIT, -1, 1, TF_FOE); }
      break;
  }
}
FX_ON(J_FOE_CRIT, H_PRE) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) { b.cx.must_crit = 1; use_cnt(b, me, t); } }
FX_USE(434) { if (has_up(b, me)) inflict(b, me, opp(me), a[1], a[0]); }

// ═════════ 4507 拉托奥 ═════════
// w[0]=下回合增伤+瘫痪的回合号，w[1]=下回合先制+吸取的回合号
SOULMARK(1720, hooks({H_APPEAR, H_PRIO, H_UP, H_AFTER}), sm_1720) {
  switch (h) {
    case H_APPEAR: if (p.hp >= p.hpmax) plain(turns_fx(b, me, E_IMM_ST, 2)); else heal_frac(b, me, 1, 3); break;
    case H_PRIO: if (p.w[1] == b.turn && chosen(b, me) && chosen(b, me)->cat != ATTR) b.prio[me]++; break;
    case H_UP: if (my_atk(b, me) && p.w[0] == b.turn) b.cx.up += 100; break;
    case H_AFTER: {
      if (b.cx.atk != me || b.cx.cat == ATTR) break;
      const int dealt = b.cx.dealt; const bool pal = p.w[0] == b.turn, dr = p.w[1] == b.turn;
      if (pal) inflict(b, me, opp(me), S_PALSY);
      if (dr) drain_fix(b, me, 250);
      p.w[dealt < 250 ? 0 : 1] = (i16)(b.turn + 1);
      break;
    }
  }
}
FX_USE(56) {
  Pet& p = P(b, me); p.type = P(b, opp(me)).type;
  turns_fx(b, me, 56, a[0]); add_fx(b, me, J_TYPE_COPY, -1, -1, 0, {});
}
FX_ON(56, H_EXPIRE) { P(b, me).type = P(b, me).type0; }
FX_ON(J_TYPE_COPY, H_ROUND_START, H_LEAVE) {
  if (h == H_ROUND_START && find_fx(b, me, 56)) return;
  P(b, me).type = P(b, me).type0; del_fx(b, me, t);
}
FX_USE(1173) { add_fx(b, me, 1173, -1, -1, TF_ONCE, {a[0]}); }
FX_ON(1173, H_NEW_END) { if (P(b, opp(me)).hp > 0) pct_max(b, me, opp(me), 1, std::max<int>(1, t.a[0])); }
FX_USE(1927) { turns_fx(b, me, 1927, a[0], {a[1], a[2]}); }
FX_ON(1927, H_DMG_PRE) { if (b.cx.atk == me) drain_fix(b, me, t.a[0] * (hp_below(b, me, 1, 2) ? t.a[1] : 1)); }

// ═════════ 4716 赫尔卡长老 ═════════
namespace {
// 神祭：消耗该技能 1 点 PP，成功后按已损失 PP 判定麻痹
bool rite(B& b, int me, int slot) {
  Pet& p = P(b, me); if (p.pp[slot] <= 0 || p.hp <= 0) return false;
  p.pp[slot]--;
  if (!chance(b, std::min(100, 20 * (p.ppmax[slot] - p.pp[slot])))) return true;
  if (has_st(b, me, S_PARA)) put_st(b, me, S_PARA, p.status[S_PARA] + 1); else inflict(b, me, me, S_PARA, 100, 3);
  if (inflict(b, me, opp(me), S_PARA, 100, 3) != INF_OK) fix_dmg(b, me, opp(me), 70);
  return true;
}
}
// v[0]=场下恢复 PP 的剩余回合；w[0]=先制+1 到第几回合
SOULMARK(1920, hooks({H_APPEAR, H_PRIO, H_PINK_IN, H_LEAVE, H_AFTER, H_TURN_END}), sm_1920, hooks({H_TURN_END})) {
  switch (h) {
    case H_APPEAR: {
      int n = 0; for (int i = 0; i < 5; i++) n += p.sk[i] && p.pp[i] >= p.ppmax[i];
      p.w[0] = n ? (i16)(b.turn + n - 1) : 0;
      break;
    }
    case H_PRIO: if (b.turn <= p.w[0] && chosen(b, me)) b.prio[me]++; break;
    case H_PINK_IN: if (p.fresh) b.pk.amt = std::min<i32>(b.pk.amt, 70); break;
    case H_LEAVE: {
      if (!voluntary(b, me) || p.hp <= 0) break;                         // 只算主动下场（玄武在场时主动下场视为驱逐）
      heal(b, me, b.s[me].shield + b.s[me].cover);
      int n = 0; for (int i = 0; i < 5; i++) n += p.sk[i] && p.pp[i] <= 0;
      p.v[0] = (i16)n;
      break;
    }
    case H_AFTER: {
      if (b.cx.atk != me || !b.cx.hit || b.cx.slot < 0 || b.cx.slot >= 5) break;
      const int slot = b.cx.slot;
      if (find_fx(b, me, 2256) && has_st(b, me, S_OVERCLOCK)) { for (int i = 0; i < 40 && rite(b, me, slot); i++) {} }
      else rite(b, me, slot);
      break;
    }
    case H_TURN_END: {
      if (&p != &P(b, me)) {                                            // 场下
        if (p.v[0] > 0) { p.v[0]--; for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] < p.ppmax[i]) p.pp[i]++; }
        break;
      }
      if (p.hp <= 0 || !(has_st(b, me, S_PARA) || has_st(b, me, S_OVERCLOCK))) break;
      int total = 0;
      for (int i = 0; i < N_STATUS; i++) if (i != S_RESIST && (p.stmask >> i & 1)) { total += p.status[i]; p.stmask &= ~bit(i); p.status[i] = 0; }
      put_st(b, me, S_OVERCLOCK, std::min(127, total));
      if (const int d = std::min<int>(70 * total, p.hp - 1); d > 0) true_dmg(b, me, me, d);
      break;
    }
  }
}
FX_USE(1753) { reshield(b, me, 1753, a[0]); add_fx(b, me, 1753, -1, -1, 0, {a[1]}); }
FX_ON(1753, H_SHIELD_LOST) { const int d = t.a[0]; del_fx(b, me, t); heal_frac(b, me, 1, std::max(1, d)); }
FX_USE(2174) {
  const int o = opp(me); int zero = 0;
  for (int k : {me, o}) for (int i = 0; i < 5; i++) zero += P(b, k).sk[i] && P(b, k).pp[i] <= 0;
  if (!zero) return;
  drain_fix(b, me, a[0] * zero);
  if (b.pk_miss()) true_dmg(b, me, o, a[0] * zero);
}
FX_WHILE(2137, H_UP) {
  if (!my_atk(b, me) || !fx_ok(b)) return;
  const Pet& p = P(b, me); int sum = 0; for (int i = 0; i < N_STATUS; i++) if (i != S_RESIST && (p.stmask >> i & 1)) sum += p.status[i];
  b.cx.up += std::min<int>(a[1], a[0] * sum);
}
FX_USE(2256) { if (has_st(b, me, S_OVERCLOCK)) turns_fx(b, me, 2256, a[0] + P(b, me).status[S_OVERCLOCK] - 1); }
FX_USE(2261) {
  const Pet& q = P(b, opp(me)); int lost = 0; for (int i = 0; i < 5; i++) if (q.sk[i]) lost += q.ppmax[i] - q.pp[i];
  if (lost > 0) fix_dmg(b, me, opp(me), lost * a[0]);
}
FX_ON(2256, H_EXPIRE) {}                                             // 只作标记，神祭在魂印里判断
FX_WHILE(2258, H_SPEED) { if (has_st(b, me, S_OVERCLOCK)) b.prio[me] *= 2; }
FX_WHILE(2259, H_PRIO) { if (b.s[me].cover > 0) b.prio[me] += 2; }

// ═════════ 4376 圣谕之风·岚 ═════════
// w[0]=上次使用技能的回合号，w[1]=那次是 1 攻击 2 属性，w[2]=减伤先制生效回合号，w[3]=本回合要附加真伤的回合号
SOULMARK(1600, hooks({H_DROP_TRY, H_PRE, H_BLOCK, H_POWER, H_PRIO, H_DOWN, H_PINK_IN, H_AFTER, H_BATTLE_END}), sm_1600) {
  const int o = opp(me);
  switch (h) {
    case H_DROP_TRY: b.deny = 1; break;
    case H_PRE: if (b.cx.atk == me) b.cx.no_pp = 1; break;
    case H_BLOCK: {
      if (!foe_atk(b, me) || b.cx.dmg <= 0) break;
      const u8 t = P(b, o).type; const TypeDef& pt = TYPE[t];                                     // “非本系”看出招精灵自己的系别，和岚的系别无关（cv40566800，2025-01-31）
      auto own = [&](u8 s) { return s == t || (!TYPE[s].b && (TYPE[s].a == pt.a || TYPE[s].a == pt.b)); };
      if (!own(b.cx.sk->type) && !own(b.cx.type) && !glory_god(b, o)) block_dmg(b);                // 技能改系别不影响检测；灵神SP 变神灵系后不拦（官方 2026-11-27 修复）
      break;
    }
    case H_POWER: if (my_atk(b, me) && b.cx.stab < 1.5f) b.cx.stab = 1.5f; break;
    case H_PRIO: if (p.w[2] == b.turn && chosen(b, me)) b.prio[me]++; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[2] == b.turn) b.cx.down += 50; break;
    case H_PINK_IN: if (p.w[2] == b.turn) b.pk.amt -= b.pk.amt / 2; break;
    case H_AFTER: {
      if (b.cx.atk != me) break;
      const int kind = b.cx.cat == ATTR ? 2 : 1;
      const bool again = p.w[0] && p.w[0] == b.turn - 1 && p.w[1] == kind;
      p.w[0] = b.turn; p.w[1] = (i16)kind;
      if (!again) { p.w[3] = b.turn; break; }
      if (kind == 2) p.w[2] = (i16)(b.turn + 1);
      else if (inflict(b, me, o, S_SLEEP) != INF_OK) { dispel(b, me, o); drain_fix(b, me, 300); }
      break;
    }
    case H_BATTLE_END: if (p.w[3] == b.turn) true_dmg(b, me, o, 100); break;
  }
}
FX_WHILE(1810, H_PRIO) { if (foe_nemesis(b, me)) b.prio[me] += 3; }

// ═════════ 3554 风殇影翼·飞镰 ═════════
// w[0]=先制+3 的回合号，w[1]=免疫攻击伤害的回合号，w[2]=本次挡下的攻击伤害（38186 的 2190[10] 用）
SOULMARK(856, hooks({H_ROUND_START, H_PRIO, H_BLOCK, H_AFTER, H_TURN_END}), sm_856) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: drop(b, me, o, SPEED, 1); drop(b, me, o, ACC, 1); break;
    case H_PRIO: if (p.w[0] == b.turn && chosen(b, me)) b.prio[me] += 3; break;
    case H_BLOCK: if (foe_atk(b, me) && p.w[1] == b.turn && b.cx.dmg > 0) { if (carries(p, 2190)) p.w[2] = (i16)std::min(30000, b.cx.dmg); block_dmg(b); } break;
    case H_AFTER:   // 诉与孤风：免疫攻击伤害后恢复等量体力并解除异常
      if (foe_atk(b, me) && p.w[2]) { const int v = p.w[2]; p.w[2] = 0; heal(b, me, v); cure(b, me); }
      break;
    case H_TURN_END: p.w[b.s[me].atk_taken ? 1 : 0] = (i16)(b.turn + 1); break;
  }
}
FX_USE(644) { kill_fx(b, me, 644, {a[0]}); }
FX_ON(644, H_NOT_KILL) { pct_dmg(b, me, opp(me), P(b, opp(me)).hp / std::max<int>(1, t.a[0])); }
FX_USE(1153) { if (clear_down(b, me)) next_fx(b, me, 1153, a[0], {a[1]}); }
FX_ON(1153, H_FLAT, H_PINK_IN, H_XDMG) {
  if (h == H_FLAT) { if (foe_atk(b, me)) b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]); }
  else if (h == H_PINK_IN) b.pk.amt = std::max(0, b.pk.amt - t.a[0]);
  else if (b.xd.tgt == me) b.xd.amt = std::max(0, b.xd.amt - t.a[0]);
}
FX_USE(1387) { reshield(b, me, 1387, a[0]); add_fx(b, me, 1387, -1, -1, 0, {a[1]}); }
FX_ON(1387, H_SHIELD_LOST) { const int d = t.a[0]; del_fx(b, me, t); fix_dmg(b, me, opp(me), d); }
FX_USE(2381) {
  const int o = opp(me), v = P(b, o).hpmax * a[0] / 100;
  if (b.s[me].shield > 0 || b.s[me].cover > 0) { clear_shield(b, me); clear_cover(b, me); true_dmg(b, me, o, v); heal(b, me, v); }
  else drain_pct(b, me, a[0], 100);
}

// ═════════ 3383 无限自由 ═════════
SOULMARK(697, hooks({H_ROUND_START, H_KILL}), sm_697) {
  if (h == H_KILL) { heal(b, me, p.hpmax); pp_add_all(b, me, 99); return; }
  if (p.hp < P(b, opp(me)).hp && dispel(b, me, opp(me))) count_fx(b, me, E_IMM_ST_N, 2);
}
namespace {
void miracle(B& b, int me, int h) {                 // 奇迹之力：所有技能先制+1；附带最大体力 1/3 固定伤害；攻击 50% 伤害翻倍
  if (h == H_PRIO) { if (chosen(b, me)) b.prio[me]++; }
  else if (h == H_DMG_PRE) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), frac(b, me, 1, 3)); }
  else if (my_atk(b, me) && chance(b, 50)) dmg_up(b, 100);
}
}
FX_ON(J_MIRACLE, H_PRIO, H_DMG_PRE, H_UP, H_AFTER) {
  if (h == H_AFTER) { if (b.cx.atk == me) use_cnt(b, me, t); return; }
  miracle(b, me, h);
}
FX_ON(J_MIRACLE_T, H_PRIO, H_DMG_PRE, H_UP) { miracle(b, me, h); }
FX_ON(J_MIRACLE_NEXT, H_ENTER) { const int n = t.a[0]; del_fx(b, me, t); count_fx(b, me, J_MIRACLE, n); }
FX_USE(1184) { next_fx(b, me, J_MIRACLE_T, a[0]); }
FX_WHILE(1182, H_USE_END) {
  if (b.cx.atk != me || b.cx.invalid || P(b, me).hp <= 0) return;
  const int o = opp(me);
  add_fx(b, me, J_MIRACLE_NEXT, -1, -1, TF_SIDE, {a[1]});
  if (P(b, o).hp > 1) lose_hp(b, o, P(b, o).hp - 1, me, K_COST);
  hp_zero(b, me, me);
}

// ═════════ 4646 时钟试炼官·极 ═════════
// v[0]=保底层数（每层 150）；w[0]=免弱化的回合号，w[1]=免异常且减伤的回合号
SOULMARK(1846, hooks({H_ROUND_START, H_ST_TRY, H_SPEED, H_DOWN, H_PINK_IN, H_XDMG, H_AFTER, H_FLOOR, H_ACT_END}), sm_1846) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      if (p.hp > P(b, o).hp) p.w[0] = b.turn; else if (p.hp < P(b, o).hp) p.w[1] = b.turn;
      break;
    case H_ST_TRY: if (b.st.tgt == me && (p.w[1] == b.turn || (p.w[0] == b.turn && (ST_WEAK >> b.st.id & 1)))) b.st.immune = 1; break;
    case H_SPEED: if (p.w[0] == b.turn) b.prio[o]--; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[1] == b.turn) b.cx.down += 30; break;
    case H_PINK_IN: if (p.w[1] == b.turn) b.pk.amt -= b.pk.amt * 30 / 100; break;
    case H_XDMG: if (b.xd.tgt == me && p.w[1] == b.turn) b.xd.amt -= b.xd.amt * 30 / 100; break;
    case H_AFTER: if (my_atk(b, me) && b.cx.dealt > 300) plain(next_fx(b, me, 2232, 1)); break;
    case H_FLOOR: if (my_atk(b, me) && p.v[0]) b.cx.floor = std::max<i32>(b.cx.floor, 150 * p.v[0]); break;
    case H_ACT_END:
      if (b.s[me].acted && b.cx.atk == me && b.cx.slot >= 0 && b.cx.slot < 5 && p.pp[b.cx.slot] <= 0) p.v[0] = (i16)std::min(4, p.v[0] + 1);
      break;
  }
}
FX_USE(742) { react_fx(b, me, 742, a[0], {a[1], a[2]}); }
FX_ON(742, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.dealt < t.a[0]) inflict(b, me, opp(me), t.a[1]); }
FX_USE(998) { react_fx(b, me, 998, a[0], {a[1]}); }
FX_ON(998, H_UP_LOST) { if (b.ev2 != 2) bind_fx(b, me, BK_ATTR_FX_OFF, t.a[0], {}, 998); }
FX_USE(1008) { react_fx(b, me, 1008, 1, {a[0], a[1]}); }
FX_USE(1341) { react_fx(b, me, 1341, 1, {a[0], a[1]}); }
FX_ON(1008, H_AFTER) { if (my_atk(b, me)) { if (b.cx.dealt > t.a[0]) add_shield(b, me, t.a[1]); del_fx(b, me, t); } }
FX_ON(1341, H_AFTER) { if (my_atk(b, me)) { if (b.cx.dealt > t.a[0]) heal_frac(b, me, 1, std::max<int>(1, t.a[1])); del_fx(b, me, t); } }
FX_USE(2181) { cure(b, me); }
FX_USE(2182) { count_fx(b, me, 2182, a[0], {a[2]}); }
FX_ON(2182, H_POWER, H_AFTER) {
  if (b.cx.atk != me || b.cx.cat == ATTR || !b.cx.hit || b.cx.slot < 0 || b.cx.slot >= 5) return;
  Pet& p = P(b, me);
  if (h == H_POWER) { b.cx.power = (i16)std::min(30000, b.cx.power * (100 + t.a[0] * std::max<int>(0, p.pp[b.cx.slot])) / 100); return; }
  p.pp[b.cx.slot] = 0; use_cnt(b, me, t);
}

// ═════════ 4682 空洄星徒 ═════════
// w[0]=体力奇数回合号，w[1]=体力偶数回合号
SOULMARK(1881, hooks({H_ROUND_START, H_UP, H_VALID, H_AFTER}), sm_1881) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[p.hp & 1 ? 0 : 1] = b.turn; break;
    case H_UP: if (my_atk(b, me) && p.w[0] == b.turn) b.cx.up += 50; break;
    case H_VALID: if (foe_atk(b, me) && p.w[1] == b.turn) b.cx.fx_off = 1; break;
    case H_AFTER:
      if (b.cx.dealt > 0) break;
      if (b.cx.atk == me) pct_max(b, me, o, 1, 3); else pp_zero_rand(b, me, o, 1);
      break;
  }
}
FX_USE(455) { const Pet& p = P(b, me); const int lost = p.hpmax - p.hp; if (lost > 0) fix_dmg(b, me, opp(me), lost * a[1] / std::max<int>(1, a[0])); }
FX_WHILE(829, H_AFTER) {
  if (!my_atk(b, me) || !fx_ok(b) || b.cx.dealt <= 0) return;
  int v = b.cx.dealt / std::max<int>(1, a[1]); if (const Timed* t = find_fx(b, me, 829)) v += t->a[0];
  add_fx(b, me, 829, a[0], -1, TF_ROUND, {std::min(v, 30000), b.turn});
}
FX_ON(829, H_NEW_END) { if (b.turn > t.a[1]) pct_dmg(b, me, opp(me), t.a[0]); }
FX_USE(1100) { react_fx(b, me, 1100, a[0], {a[1], a[2], 0}); }
FX_ON(1100, H_AFTER, H_EXPIRE) {
  if (h == H_EXPIRE) { if (!t.a[2]) next_fx(b, me, J_DMG_NEXT, t.a[0], {t.a[1]}); return; }
  if (b.cx.atk != opp(me) || b.cx.cat != ATTR) return;
  static constexpr int POOL[] = {S_BURN, S_FROSTBITE, S_POISON, S_PARA, S_FEAR, S_SLEEP};
  t.a[2] = 1; inflict(b, me, opp(me), POOL[rnd(b, 6)]);
}
FX_ON(J_DMG_NEXT, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }
FX_USE(2221) { react_fx(b, me, 2221, a[0], {a[1], a[2]}); }
FX_ON(2221, H_HIT, H_AFTER) {
  if (!foe_atk(b, me)) return;
  if (h == H_HIT) { if (chance(b, t.a[0])) b.cx.dodge = 1; }
  else if (b.cx.hit) pp_zero_rand(b, me, opp(me), t.a[1]);
}

// ═════════ 4887 托勒斯 ═════════
SOULMARK(2103, hooks({H_SPEED, H_CAP, H_AFTER, H_FLOOR, H_DEFEATED}), sm_2103) {
  const int o = opp(me), lv = std::abs((int)b.prio[o]);
  const int cap = std::max(0, 80 - 15 * lv), floor_ = 40 + 5 * lv;
  switch (h) {
    case H_SPEED: if (b.prio[me] > 0) b.prio[me] = 0; break;
    case H_CAP: if (foe_atk(b, me)) dmg_cap(b, p.hpmax * cap / 100); break;
    case H_FLOOR: if (my_atk(b, me)) b.cx.floor = std::max<i32>(b.cx.floor, P(b, o).hpmax * floor_ / 100); break;
    case H_AFTER:
      if (foe_atk(b, me)) { if (b.cx.hit && b.cx.dealt > 0) heal(b, me, 200 * (200 - cap) / 100); }
      else if (my_atk(b, me) && b.cx.dealt > 0) fix_dmg(b, me, o, 500 * floor_ / 100);
      break;
    case H_DEFEATED: plain(add_fx(b, me, J_FOE_PRIO0, 1, -1, TF_SIDE | TF_ROUND | TF_DELAY)); break;
  }
}
FX_ON(J_FOE_PRIO0, H_SPEED) { b.prio[opp(me)] = 0; }
FX_USE(528) { if (acted_first(b, me)) react_fx(b, me, E_IMM_DROP, a[0]); }
FX_USE(1637) { bind_fx(b, me, 1637, a[0], {a[1]}); }                                // 和 738 同一句式：挂在对手身上、触发一次即移除
FX_ON(1637, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) { const int n = t.a[0]; del_fx(b, me, t); bind_next(b, me, BK_ATTR_FX_OFF, n, {}, 1637); } }
FX_USE(1778) { add_fx(b, me, 1778, -1, -1, TF_ONCE, {a[0], a[1]}); }
FX_ON(1778, H_NEW_END) { if (!(b.s[opp(me)].acted && b.s[opp(me)].cat != ATTR && b.s[opp(me)].hit)) bind_next(b, me, J_FOE_ATTR_PRIO, t.a[0], {t.a[1]}, 1778); }
FX_ON(J_FOE_ATTR_PRIO, H_PRIO) { const SkillDef* sk = chosen(b, opp(me)); if (sk && sk->cat == ATTR) b.prio[opp(me)] -= t.a[0]; }
}  // namespace seer
