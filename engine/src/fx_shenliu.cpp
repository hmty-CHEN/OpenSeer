// 神流（按 2026 年 12 月官方前瞻长图推演）。规则假设见 docs/shenliu.md。
#include "seer.h"
namespace seer {
namespace {
constexpr int SM_SL = 2399;
enum : int {
  E_SHIELD = 5752, E_WATER = 5753, E_NOFIRE = 5754, E_ATKDOT = 5755, E_ATTRDOT = 5756, E_GRASS = 5757,
  E_DRAIN = 5760, E_DODGE = 5761, E_CURE = 5762, E_RITE = 5763, E_BURNASH = 5764, E_FIRE = 5765,
  E_MISSHEAL = 5766, E_NOELEM = 5767, E_PURGE = 5768, E_KILL = 5769, E_LIVES = 5770,
  X_EXPEL_TO = 5751,                                  // 己方：下次被驱逐时指定换上第 a0 只（core.cpp expel_to 读它）
  R_HEXIE = 5772, R_PIANGUANG = 5773, R_YUANZHI = 5774,      // 己方：仪式，剩余回合
  G_HEXIE = 5775, G_PIANGUANG = 5776, G_YUANZHI = 5777,      // 己方：神迹（5777 也由 core.cpp bench_mute 读）
  X_STATE = 5780,                                     // 神流身上：a0～a2 元素队列（1 水 2 火 3 草，先得的在前），a3 队友救场已用，a4 登场消除 0 未开启 1 待发 2 已成功，a5 自身受到致死伤害，a6 队友受到致死伤害
  X_WATER = 5781, X_FIRE = 5782, X_GRASS = 5783       // 神流身上：各元素点数（cnt），给观测看
};

int idx_of(const B& b, int side, const Pet& p) { return (int)(&p - b.s[side].pet); }
Timed& state(B& b, int side, int i) {
  if (Timed* t = pet_mark(b, side, i, X_STATE)) return *t;
  return mark_at(b, side, i, X_STATE, TF_KEEP | TF_LOCK);
}
int elems(B& b, int side, int i, int kind) {          // kind=0：总点数
  const Timed* t = pet_mark(b, side, i, X_STATE); if (!t) return 0;
  int n = 0; for (int k = 0; k < 3; k++) n += kind ? t->a[k] == kind : t->a[k] != 0;
  return n;
}
void elem_stat(Pet& p, int kind, int sign) {
  if (kind == 1) { p.st[ATK] += (i16)(40 * sign); p.st[DEF] += (i16)(40 * sign); }
  else if (kind == 2) { p.st[SPA] += (i16)(40 * sign); p.st[SPD] += (i16)(40 * sign); }
  else if (kind == 3) {                                // 上限跟着基础上限走，换下场不丢
    p.hpmax0 += (i16)(60 * sign); p.hpmax += (i16)(60 * sign);
    if (sign > 0 && p.hp > 0) p.hp += 60;
    p.hp = std::min(p.hp, p.hpmax);
  }
}
void elem_marks(B& b, int side, int i) {
  for (int k = 0; k < 3; k++) {
    const int n = elems(b, side, i, k + 1); Timed* t = pet_mark(b, side, i, X_WATER + k);
    if (n) { if (!t) t = &mark_at(b, side, i, X_WATER + k, TF_KEEP | TF_LOCK); t->cnt = (i8)n; }
    else if (t) del_fx(b, side, *t);
  }
}
void elem_gain(B& b, int side, int i, int kind) {
  Pet& p = b.s[side].pet[i]; Timed& t = state(b, side, i);
  int n = 0; while (n < 3 && t.a[n]) n++;
  if (n == 3) { elem_stat(p, t.a[0], -1); t.a[0] = t.a[1]; t.a[1] = t.a[2]; n = 2; }
  t.a[n] = (i16)kind; elem_stat(p, kind, 1);
  TR("    [%d] 获得神代元素·%s", side, kind == 1 ? "水" : kind == 2 ? "火" : "草");
  elem_marks(b, side, i);
}
void elem_clear(B& b, int side, int i) {
  Pet& p = b.s[side].pet[i]; Timed& t = state(b, side, i);
  for (int k = 0; k < 3; k++) { if (t.a[k]) elem_stat(p, t.a[k], -1); t.a[k] = 0; }
  elem_marks(b, side, i);
}
int my_elems(B& b, int me, int kind) { return elems(b, me, b.s[me].act, kind); }

bool miracle(B& b, int me) { return find_fx(b, me, G_HEXIE) || find_fx(b, me, G_PIANGUANG) || find_fx(b, me, G_YUANZHI); }
bool rite_open(B& b, int me) { return find_fx(b, me, R_HEXIE) || find_fx(b, me, R_PIANGUANG) || find_fx(b, me, R_YUANZHI); }
void open_rites(B& b, int me, bool refresh) {         // refresh：登场时把开着的也重置回 4 回合
  for (int k = 0; k < 3; k++)
    if (!find_fx(b, me, G_HEXIE + k) && (refresh || !find_fx(b, me, R_HEXIE + k))) add_fx(b, me, R_HEXIE + k, 4, -1, TF_SIDE | TF_MARK | TF_LOCK);
}
void grant(B& b, int me, int k) {
  if (Timed* r = find_fx(b, me, R_HEXIE + k)) del_fx(b, me, *r);
  if (!find_fx(b, me, G_HEXIE + k)) { mark_fx(b, me, G_HEXIE + k, TF_SIDE | TF_LOCK); TR("    [%d] 完成仪式，获得神迹 %d", me, k); }
}
void settle_rite(B& b, int me, int i) {                // 回合结束时：3 种/2 种/1 种元素共 3 点，分别完成和谐/偏光/源质
  if (elems(b, me, i, 0) < 3) return;
  int kinds = 0; for (int k = 1; k <= 3; k++) kinds += elems(b, me, i, k) > 0;
  const int r = 3 - kinds;                              // 3 种→0 和谐，2 种→1 偏光，1 种→2 源质
  if (!find_fx(b, me, R_HEXIE + r)) return;
  elem_clear(b, me, i); grant(b, me, r);
}
bool damage_lethal(const B& b) { return b.le.kind != K_KILL && b.le.kind != K_COST; }

// ───── 魂印 ─────
void sm_shenliu(B& b, int me, Pet& p, int h) {
  const int i = idx_of(b, me, p); const bool field = i == b.s[me].act; const int o = opp(me);
  Use& c = b.cx;
  switch (h) {
    case H_APPEAR: {
      open_rites(b, me, true);
      if (state(b, me, i).a[4] == 1) {
        const int up = clear_up(b, me, o), dis = dispel(b, me, o);
        if (up || dis) { state(b, me, i).a[4] = 2; for (int k = 0; k < 3; k++) grant(b, me, k); plain(react_fx(b, me, 48, 3, {}, SM_SL)); }
      }
      break;
    }
    case H_ROUND_START: {
      Timed& t = state(b, me, i); t.a[5] = t.a[6] = 0;
      if (Timed* x = find_fx(b, me, X_EXPEL_TO); x && !b.s[me].expel) del_fx(b, me, *x);
      break;
    }
    case H_PRE:
      if (field && c.atk == me && c.acted_first) plain(react_fx(b, me, E_SEAL_ATTR_T, miracle(b, me) ? 2 : 1, {}, SM_SL));
      break;
    case H_UP:
      if (field && c.atk == me && !c.acted_first) c.up += miracle(b, me) ? 150 : 75;
      break;
    case H_ONHIT:
      if (field && c.atk == me && c.slot >= 0 && !has_eff(c.sk, E_NOELEM)) elem_gain(b, me, i, c.cat == PHY ? 1 : c.cat == SPE ? 2 : 3);
      break;
    case H_BATTLE_END: {
      if (!field || p.hp <= 0 || !b.s[me].chose || b.s[me].acted) break;
      const SkillDef* k = chosen(b, me); if (!k) break;
      const int kind = has_eff(k, E_WATER) ? 1 : has_eff(k, E_FIRE) ? 2 : has_eff(k, E_GRASS) || has_eff(k, E_CURE) ? 3 : 0;
      if (!kind) break;
      elem_gain(b, me, i, kind); heal_frac(b, me, 1, 3);
      if (my_elems(b, me, 0) >= 3) cure(b, me);
      break;
    }
    case H_LETHAL:
      if (!damage_lethal(b)) break;
      if (field) state(b, me, i).a[5] = 1;
      else if (Timed& t = state(b, me, i); !t.a[3]) t.a[6] = 1;
      break;
    case H_DEATH: {
      Timed& t = state(b, me, i);
      if (field) {                                                       // 自身受到致死伤害后
        if (!t.a[5]) break;
        t.a[5] = 0;
        if (Timed* l = find_fx(b, me, E_LIVES)) { use_cnt(b, me, *l); heal(b, me, 1, true); break; }
        int have[3], n = 0; for (int k = 0; k < 3; k++) if (find_fx(b, me, G_HEXIE + k)) have[n++] = G_HEXIE + k;
        if (!n) break;
        del_fx(b, me, *find_fx(b, me, have[rnd(b, n)]));
        if (heal(b, me, 1, true) > 0) inflict(b, me, o, S_SLEEP);
      } else {                                                           // 队友首次受到致死伤害后（全场一次）
        if (!t.a[6] || t.a[3]) break;
        t.a[6] = 0;
        const Pet& q = P(b, me); if (q.hp > 0 || q.dead) break;
        t.a[3] = 1;
        if (bench_ally(b, me) || heal(b, me, 1, true) <= 0) break;
        state(b, me, i).a[4] = 1;
        mark_fx(b, me, X_EXPEL_TO, TF_SIDE, {i});
        expel(b, me);
      }
      break;
    }
    case H_NEW_END: settle_rite(b, me, i); break;
  }
}
}  // namespace
static RegSm rs_shenliu(SM_SL, hooks({H_APPEAR, H_ROUND_START, H_PRE, H_UP, H_ONHIT, H_BATTLE_END, H_LETHAL, H_DEATH, H_NEW_END}), sm_shenliu,
                        hooks({H_ROUND_START, H_LETHAL, H_DEATH, H_NEW_END}), 0);

// ───── 神迹 ─────
FX_ON(5775, H_DOWN) {                                                    // 和谐：非水、火、草系的攻击额外减少 15%，神流在场 3 倍
  if (!foe_atk(b, me)) return;
  const TypeDef& d = TYPE[b.cx.type];
  for (int x : {(int)d.a, (int)d.b}) if (x >= 1 && x <= 3) return;
  dmg_cut(b, P(b, me).sm == SM_SL ? 45 : 15);
}
FX_ON(5776, H_AFTER) {                                                   // 偏光：攻击伤害的 15% 回复，神流在场 3 倍
  if (my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt * (P(b, me).sm == SM_SL ? 45 : 15) / 100, true);
}
FX_ON(5777, H_MASK) { if (b.ev == me && P(b, me).sm == SM_SL) b.mk_free[me] = 1; }   // 源质：神流不受 PP 限制；场下屏蔽见 core.cpp bench_mute

// ───── 神海归潮 ─────
FX_USE(5752) {                                                           // 回复对手护盾与护罩之和；两者相等则消除并附加等量固定伤害
  const int o = opp(me), sh = b.s[o].shield, cv = b.s[o].cover, sum = sh + cv;
  if (sum <= 0) return;
  heal(b, me, sum, true);
  if (sh == cv) { clear_shield(b, o); clear_cover(b, o); fix_dmg(b, me, o, sum); }
}
FX_USE(5753) {
  const int w = my_elems(b, me, 1); if (!w) return;
  pct_max(b, me, opp(me), 15 * w, 100); react_fx(b, me, E_WATER, 1);
}
FX_ON(5753, H_DOWN) { if (foe_atk(b, me)) b.cx.down += 100; }

// ───── 神木生蕾 ─────
FX_USE(5754) { add_fx(b, me, E_NOFIRE, -1, -1, 0); }                     // 火系攻击打来时，上一条“免疫下 1 次攻击”失效
FX_ON(5754, H_PRE, H_AFTER) {
  if (h == H_AFTER) { if (!find_fx(b, me, 570)) del_fx(b, me, t); return; }
  if (!foe_atk(b, me)) return;
  const TypeDef& d = TYPE[b.cx.type];
  if (d.a != 3 && d.b != 3) return;
  if (Timed* k = find_fx(b, me, 570)) use_cnt(b, me, *k);
  del_fx(b, me, t);
}
FX_USE(5755) { react_fx(b, me, E_ATKDOT, a[0], {a[1], a[2]}); }
FX_ON(5755, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[0]) != INF_OK) inflict(b, me, opp(me), t.a[1]); }
FX_USE(5756) { react_fx(b, me, E_ATTRDOT, a[0], {a[1], a[2]}); }
FX_ON(5756, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && inflict(b, me, opp(me), t.a[0]) != INF_OK) inflict(b, me, opp(me), t.a[1]); }
FX_USE(5757) {
  const int g = my_elems(b, me, 3); if (!g) return;
  heal_frac(b, me, g, 3); turns_fx(b, me, E_GRASS, late_use(b, me) ? 1 : 2);   // 要能管到下一次选招
}
FX_ON(5757, H_MASK) { if (b.ev == me) b.mk_free[me] = 1; }

// ───── 神式天启 ─────
FX_USE(5760) { turns_fx(b, me, E_DRAIN, a[0]); }
FX_ON(5760, H_POST) {
  if (P(b, opp(me)).hp <= 0) return;
  drain_pct(b, me, hp_below(b, me, 1, 2) ? 2 : 1, 3);
  if (b.pk.immune) react_fx(b, me, E_DODGE, 2);
}
FX_ON(5761, H_HIT) { if (foe_atk(b, me)) b.cx.dodge = 1; }
FX_USE(5762) {
  if (!cure(b, me)) return;
  const int v = a[0] + a[1] * my_elems(b, me, 3);
  for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, v);
}
FX_USE(5763) { open_rites(b, me, false); }

// ───── 神烬讨邪 ─────
FX_USE(5764) {
  const bool first = acted_first(b, me);
  if (inflict(b, me, opp(me), first ? S_BURN : S_ASH) != INF_OK) inflict(b, me, opp(me), first ? S_ASH : S_BURN);
}
FX_USE(5765) {
  const int f = my_elems(b, me, 2); if (!f) return;
  b.cx.up0 += 50 * f; react_fx(b, me, E_FIRE, 1, {f});
}
FX_ON(5765, H_PINK_IN) { b.pk.amt -= b.pk.amt * std::min<int>(3, t.a[0]) / 3; }

// ───── 拉卡伊神话 ─────
FX_MISS(5766) { if (b.cx.invalid) heal(b, me, P(b, me).hpmax, true); }
NOOP(5766)
FX_USE(5767) {}                                                          // 自身无法通过此技能获得元素（魂印里判断）
FX_USE(5768) {
  if (!my_elems(b, me, 0)) return;
  dispel(b, me, opp(me)); clear_up(b, me, opp(me)); cure(b, opp(me));
  if (b.cx.slot < 0 || P(b, me).used[b.cx.slot]) return;                 // 本次在场首次使用
  int kinds = 0; for (int k = 1; k <= 3; k++) kinds += my_elems(b, me, k) > 0;
  add_fx(b, me, E_PURGE, 1, -1, TF_ROUND, {kinds, a[0], 0});
}
FX_ON(5768, H_AFTER, H_BATTLE_END) {
  if (h == H_AFTER) { if (my_atk(b, me)) t.a[2] = (i16)std::min<int>(b.cx.dealt, 30000); return; }
  const int n = t.a[0], v = std::min<int>(t.a[2], P(b, me).hpmax * t.a[1] / 100);
  del_fx(b, me, t);
  for (int k = 0; k < n && v > 0 && P(b, opp(me)).hp > 0; k++) drain_fix(b, me, v);
}
FX_USE(5769) { kill_fx(b, me, E_KILL); }
FX_ON(5769, H_KILL2) { add_fx(b, me, E_LIVES, -1, rite_open(b, me) ? 2 : 1, TF_MARK); }
}  // namespace seer
