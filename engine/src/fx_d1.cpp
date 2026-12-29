// 觉醒（进阶）魂印第 2 批：怒涛·沧岚 1932、混沌暗王霍德尔 1834、冥王·苍月影 1718、混沌·哈肯萨 1756、暴乱·格劳瑞 2176。spec(adv=1) 启用。

#include "seer.h"
namespace seer {
namespace {
enum : int {
  X_TEAR = 5200,       // 蚀砚之泪（持有者=沧岚的对手）；3 滴的护盾失效在 core.cpp 的 has_shield
  X_WATER = 5201,      // 永恒之水：a1=1 已达到过 8 道，道数下场保留
  X_FEARREF = 5202,    // 免疫并以害怕的形式反弹异常：a0=1 正在反弹
  X_SEED2 = 5203,      // 晦暗之因（持有者=霍德尔的对手）：a0 等级
  X_ROOT = 5204,       // 秽黯之根
  X_ROOTKILL = 5205,   // 对方下只出战精灵随机 a0 个技能 PP 归 0
  X_YUHEN = 5206,      // 黯龙余恨
  X_CANYUAN = 5207,    // 堕龙残怨
  X_LEI = 5208,        // 狂怒之雷：a1=1 达到过 6 道，永久电系
  X_FA = 5209,         // 鸣銮之罚（持有者=格劳瑞的对手）
  X_FAHIT = 5210,      // 带罚时受到致死伤害的当回合：恢复 -40%、受到的百分比伤害 +30%
  X_GLCRIT = 5211,     // 格劳瑞魂印：下 n 次攻击技能必定致命一击
  X_NEXTCRIT = 5212,   // 2635：下 1 次攻击必定致命一击；a0 回合 a1 出手序号（施加它的那次攻击不消耗）
  X_IGNIMM = 5213,     // 2637 溢出：攻击无视对手攻击免疫
  X_BLOCKN = 5141,     // fx_c2：抵挡下 n 次对手的攻击
};
constexpr int TY_ELEC = 5, TY_FIGHT = 11, TY_DRAGON = 15, PET_HAMO = 3809;       // 3809 龙神哈莫
int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
inline int layer(B& b, int side, int eid) { const Timed* t = find_fx(b, side, eid); return t ? t->a[0] : 0; }
bool layer_add(B& b, int side, int i, int eid, int n, int cap) {                 // side 方第 i 只的层数 +n；返回是否溢出
  Side& s = b.s[side]; Timed* t = nullptr; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == eid && s.fx[k].who == i) t = &s.fx[k];
  if (!t) t = &mark_at(b, side, i, eid, TF_KEEP, {0});
  const int v = t->a[0] + n; t->a[0] = (i16)std::clamp(v, 0, cap); TR("    [%d] 第%d只 标记%d → %d 层", side, i + 1, eid, t->a[0]); return v > cap;
}
inline bool layer_add(B& b, int side, int eid, int n, int cap) { return layer_add(b, side, b.s[side].act, eid, n, cap); }
inline bool my_hit(B& b, int me) { return my_atk(b, me) && fx_ok(b); }
inline bool sm_is(B& b, int me, int sm) { return P(b, me).sm == sm; }

// ───── 沧岚 ─────
void water_add(B& b, int me, int n) { layer_add(b, me, X_WATER, n, 8); Timed* t = find_fx(b, me, X_WATER); if (t && t->a[0] >= 8) t->a[1] = 1; }
inline void tear_add(B& b, int me, int n) { layer_add(b, opp(me), X_TEAR, n, 4); }
void tear_clear(B& b, int side) { Side& s = b.s[side]; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == X_TEAR) del_fx(b, side, s.fx[i]); }
}  // namespace

// ═════════════════ 怒涛·沧岚 1932（cv40852609、术语表 284/353）p.w[0]=“此护盾”的剩余值 ═════════════════
SOULMARK(1932, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_PRE, H_UP, H_PINK_IN, H_AFTER, H_BATTLE_END, H_LEAVE, H_DEFEATED}), sm_1932, hooks({H_ROUND_START}), hooks({H_ROUND_START})) {
  Side& s = b.s[me]; const int o = opp(me);
  if (h == H_ROUND_START && &p != &P(b, me)) { if (p.hp <= 0) tear_clear(b, o); return; }                // 在场下阵亡：泪同样消失
  { const i32 lost = s.sh_lost - p.w[1]; p.w[1] = (i16)std::min<i32>(30000, s.sh_lost); if (h != H_ROUND_START && lost > 0) p.w[0] = (i16)std::max<i32>(0, p.w[0] - lost); }   // 与其他护盾叠加时先消耗登场护盾（cv40852609）
  p.w[0] = std::min(p.w[0], s.shield);
  switch (h) {
    case H_APPEAR: add_shield(b, me, 400); p.w[0] = 400; break;
    case H_PRIO: if (has_shield(b, me)) b.prio[me] += 1; break;
    case H_PRE: if (my_atk(b, me) && has_shield(b, me)) water_add(b, me, 1); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 25 * layer(b, me, X_WATER); break;
    case H_PINK_IN: if (p.w[0] > 0 && has_shield(b, me)) b.pk.amt = std::min<i32>(b.pk.amt, p.w[0]); break;
    case H_AFTER:
      if (b.cx.atk != me || has_shield(b, me)) break;
      b.cx.no_pp = 1;
      if (b.cx.cat != ATTR && b.cx.hit) tear_add(b, me, 1);
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      if (s.atk_taken > 0) count_fx(b, me, X_BLOCKN, 1);
      else { const i32 got = heal_frac(b, me, 1, 4); pct_dmg(b, me, o, got); }        // 水王是“实际恢复体力”类（opus936805394643157064）；对手体力为 0 时照样恢复（cv34789644）
      if ((layer(b, me, X_WATER) || layer(b, o, X_WATER)) && (layer(b, me, X_TEAR) || layer(b, o, X_TEAR))) add_fx(b, me, 1684, 2, -1, TF_FOE, {}, 1932);      // 绑定对手在场精灵且不可断（cv40852609）
    } break;
    case H_LEAVE: if (Timed* t = find_fx(b, me, X_WATER); t && !t->a[1]) del_fx(b, me, *t); break;
    case H_DEFEATED: tear_clear(b, o); break;
  }
}
FX_ON(X_TEAR, H_PRE) { if (t.a[0] >= 4 && foe_atk(b, me)) b.cx.ign_imm = b.cx.ign_block = 1; }                 // 队友攻击时同样有效
FX_WHILE(1019, H_AFTER) { if (my_hit(b, me) && b.cx.dealt > a[0]) react_fx(b, me, E_SEAL_ATTR_T, a[1]); }        // 节点 04[94]
FX_USE(2262) { const int t = layer(b, opp(me), X_TEAR); if (t > layer(b, me, X_WATER)) water_add(b, me, t); }
FX_USE(2263) {
  const int k = b.s[me].shield / a[0]; clear_shield(b, me);
  for (int i = 0; i < k; i++) { inflict(b, me, opp(me), S_FROSTBITE, 100, 2); tear_add(b, me, 1); }
}
FX_USE(2264) {                                                                        // 总量不变：水把百分比改成真实，泪把附加改成吸取
  const int o = opp(me); const i32 all = frac(b, me, a[0], 100), tr = all * layer(b, me, X_WATER) / 8;
  if (tr) true_dmg(b, me, o, tr);
  pct_dmg(b, me, o, all - tr);
  heal(b, me, all * layer(b, o, X_TEAR) / 4);
}

// ═════════════════ 混沌暗王霍德尔 1834（opus926981013386559527、opus1094388659561431047、术语表 260/261） ═════════════════
SOULMARK(1834, hooks({H_ROUND_START, H_ONHIT, H_BATTLE_END, H_KILL2, H_DEFEATED2}), sm_1834) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: if (hp_above(b, me, 1, 2)) plain(add_fx(b, me, X_FEARREF, 2, -1, TF_ROUND)); break;
    case H_ONHIT: if (const int n = layer(b, me, X_ROOT); n && my_atk(b, me)) true_dmg(b, me, o, 80 * n); break;
    case H_BATTLE_END: if (p.hp > 0 && hp_below(b, me, 1, 2) && inflict(b, me, o, S_FEAR) != INF_OK) drain_pct(b, me, 1, 3); break;
    case H_KILL2: if (const int n = layer(b, me, X_ROOT)) add_fx(b, o, X_ROOTKILL, -1, -1, TF_SIDE, {n}); break;   // 先于 2141 结算：这次击杀新得的根不算
    case H_DEFEATED2: {
      const int lv = layer(b, o, X_SEED2); inflict(b, me, o, S_FEAR);
      for (int i = 0; i < lv; i++) { pp_zero_rand(b, me, o, 1); inflict(b, me, o, S_CURSE, 20); }
    } break;
  }
}
FX_ON(X_FEARREF, H_ST_TRY) {                                                           // 本质是免控＋实时附加 2～3 回合害怕：不过抗性，能被对手免疫；优先于技能弹控（见 core.cpp 的 inflict），最终都是害怕
  b.st.immune = 1; if (t.a[0]) return;
  const int o = opp(me); const auto sv = b.st; t.a[0] = 1;
  b.st = {(i8)me, (i8)o, S_FEAR, (i8)rnd(b, b.cfg.st_min, b.cfg.st_max), 100, 0, 0}; fire1(b, H_ST_TRY, o);
  if (!b.st.immune && !b.st.reflect && !has_st(b, o, S_STAGNATE)) put_st(b, o, S_FEAR, b.st.turns);
  b.st = sv; t.a[0] = 0;
}
FX_ON(X_SEED2, H_TURN_END, H_HEAL_IN) {
  if (h == H_HEAL_IN) { if (t.a[0] >= 5 && b.hl_tgt == me) heal_less(b, 25); return; }
  if (t.a[0] >= 5) return;
  const int o = opp(me); const bool back = sm_is(b, o, 1834) && P(b, o).hp > 0;         // 只有霍德尔在场才回 PP，队友不享受
  for (int k = 0; k < 5; k++) if (const int d = pp_sub(b, me, k, 1); d && back) pp_add(b, o, k, d);
  t.a[0]++; TR("    [%d] 晦暗之因 %d 级", me, t.a[0]);
}
FX_ON(X_ROOTKILL, H_ENTER) { const int n = t.a[0]; del_fx(b, me, t); pp_zero_rand(b, opp(me), me, n); }
FX_USE(2138) {
  const int o = opp(me); Timed* t = find_fx(b, o, X_SEED2);
  if (!t) mark_fx(b, o, X_SEED2, TF_KEEP, {1}); else if (t->a[0] >= 5) { del_fx(b, o, *t); layer_add(b, me, X_ROOT, 1, 5); }
}
FX_WHILE(1774, H_PRIO) { const SkillDef* s = chosen(b, opp(me)); if (s && s->cat != ATTR) b.prio[me] += 1; }
FX_USE(2139) { inflict(b, me, opp(me), layer(b, opp(me), X_SEED2) ? S_CURSE : S_FEAR); b.cx.up0 += a[0] * layer(b, me, X_ROOT); }
FX_USE(2140) {
  const int o = opp(me), hp = P(b, o).hp; drain_pct(b, me, a[0] + a[1] * layer(b, o, X_SEED2), 100);
  if (hp > 0 && b.hp_kept(o, hp)) bind_next(b, me, BK_NO_SWITCH, a[2]);
}
FX_USE(2141) { kill_fx(b, me, 2141); }
FX_ON(2141, H_KILL2) { if (layer(b, opp(me), X_SEED2)) layer_add(b, me, X_ROOT, 1, 5); }

// ═════════════════ 冥王·苍月影 1718 p.w[0]=当回合先制+1 ═════════════════
SOULMARK(1718, hooks({H_ROUND_START, H_PRIO, H_DMG_PRE}), sm_1718) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = !has_st(b, o, S_FREEZE); break;
    case H_PRIO: if (p.w[0]) b.prio[me] += 1; break;
    case H_DMG_PRE:                                                                    // 结构化描述：造成伤害前
      if (b.cx.atk != me || !b.cx.hit) break;
      if (inflict(b, me, o, S_FREEZE, 50) != INF_OK) dispel(b, me, o);
      if (b.cx.cat != ATTR) { if (has_st(b, o, S_FREEZE)) pct_max(b, me, o, 1, 3); else drain_pct(b, me, 1, 3); }
      break;
  }
}
FX_USE(770) { if (any_st(b, opp(me))) heal_frac(b, me, 1, 1); }
FX_WHILE(1980, H_AFTER) { if (my_hit(b, me) && b.cx.dealt < a[0]) react_fx(b, me, E_REFLECT_ST, a[1]); }

// ═════════════════ 混沌·哈肯萨 1756（术语表 230/231）p.v[0]=已登场过 ═════════════════
SOULMARK(1756, hooks({H_APPEAR, H_ROUND_START, H_PRE, H_UP, H_BATTLE_END}), sm_1756) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      if (p.v[0]) break;
      p.v[0] = 1; const Side& q = b.s[o]; int n = 0; bool hamo = false; const auto dragon = [](int ty) { return TYPE[ty].a == TY_DRAGON || TYPE[ty].b == TY_DRAGON; };
      for (int i = 0; i < q.n; i++) if (q.pet[i].def >= 0 && !q.pet[i].gone) { const bool h1 = q.pet[i].id == PET_HAMO; n += h1 || dragon(q.pet[i].type); hamo |= h1; }
      if (n) layer_add(b, me, X_YUHEN, n * (hamo ? 20 : 10), 50 - layer(b, me, X_CANYUAN));
    } break;
    case H_ROUND_START: { const int n = std::min<int>(b.turn, 50 - layer(b, me, X_YUHEN)); layer_add(b, me, X_CANYUAN, n - layer(b, me, X_CANYUAN), 50); } break;
    case H_PRE: if (const int n = layer(b, me, X_CANYUAN); n && my_atk(b, me)) fix_dmg(b, me, o, 20 * n); break;       // 节点 02[33]：命中前，未命中也附加
    case H_UP: if (my_atk(b, me)) b.cx.up += 2 * layer(b, me, X_YUHEN); break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      const bool big = layer(b, me, X_YUHEN) + layer(b, me, X_CANYUAN) > 30, hi = P(b, o).hp > p.hp, lo = P(b, o).hp < p.hp;
      if (hi || big) { const i32 got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      if (lo) plain(next_fx(b, me, BK_PRIO, 1, {big ? 2 : 1}, 1756));
    } break;
  }
}
FX_USE(1839) { turns_fx(b, me, 1839, a[0], {a[1], a[2]}); }
FX_ON(1839, H_DMG_PRE, H_NEW_END) {                                                     // 节点 05[8]，与 1226 同一时点
  if (h == H_DMG_PRE) { if (b.cx.atk == me) heal_frac(b, me, 1, t.a[0]); }
  else if (!b.s[me].killed && P(b, opp(me)).hp > 0) drain_pct(b, me, 1, t.a[1]);
}
FX_USE(2054) { next_fx(b, me, 2054, a[0], {a[1]}); }
FX_ON(2054, H_AFTER) { if (my_hit(b, me) && b.cx.crit) count_fx(b, me, E_IMM_ST_N, t.a[0]); }                  // 节点 04[104]
FX_USE(2055) { if (type_mul(P(b, opp(me)).type, P(b, me).type) > 1.f) dispel(b, me, opp(me)); }
FX_USE(1605) { inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(1225) { if (has_down(b, opp(me))) drain_pct(b, me, 1, a[0]); }
FX_USE(2056) { kill_fx(b, me, 2056, {a[0], a[1]}); }
FX_ON(2056, H_KILL) {                                                                   // 节点 05[113]
  const int c = layer(b, me, X_CANYUAN), n = c / std::max<int>(1, t.a[0]) * t.a[1]; heal_frac(b, me, 1, 1);
  if (n) layer_add(b, me, X_YUHEN, n, 50 - c);
}

// ═════════════════ 暴乱·格劳瑞 2176（cv54329890、术语表 605～607） ═════════════════
// p.w：0 回合开始体力 1=高于半 2=低于半；1 本次攻击触发了狂怒之雷；2 上次攻击的致命一击来源数；3 上次攻击的来源含狂怒之雷；4 本次在场已用 2639；5、6 2639 延后的每次伤害、次数
namespace {
inline Timed* lei_of(B& b, int me) { return find_fx(b, me, X_LEI); }
void lei_add(B& b, int me) {
  layer_add(b, me, X_LEI, 1, 6); Timed* t = lei_of(b, me);
  if (t && t->a[0] >= 6 && !t->a[1]) { t->a[1] = 1; P(b, me).type = (u8)tix(TY_ELEC); TR("    [%d] 狂怒之雷达到 6 道，系别变为电系", me); }
}
bool lei_use(B& b, int me) {                                                            // 使用攻击技能时：消耗本次在场的战斗系（6 道后不需要）
  const Timed* t = lei_of(b, me); if (!t || !t->a[0]) return false;
  if (t->a[1]) return true;
  if (!has_type(b, me, TY_FIGHT)) return false;
  Pet& p = P(b, me); const TypeDef& d = TYPE[p.type]; p.type = (u8)tix(d.a == TY_FIGHT ? d.b : d.a); TR("    [%d] 消耗战斗系", me); return true;
}
inline bool with_lei(B& b, int me) { return sm_is(b, me, 2176) && P(b, me).w[1]; }
}  // namespace
SOULMARK(2176, hooks({H_ENTER, H_APPEAR, H_OPP_ENTER, H_ROUND_START, H_PRE, H_POWER, H_UP, H_AFTER, H_BATTLE_END2, H_LEAVE}), sm_2176, 0, hooks({H_BATTLE_END2})) {
  const int o = opp(me); Side& q = b.s[o];
  const auto twice = [&] { return is_first(b, me) || b.cx.crit_src >= 3; };
  switch (h) {
    case H_ENTER: if (const Timed* t = lei_of(b, me); t && t->a[1]) p.type = (u8)tix(TY_ELEC); break;
    case H_LEAVE: if (const Timed* t = lei_of(b, me); !t || !t->a[1]) p.type = p.type0; break;                // 战斗系只在本次在场消耗
    case H_APPEAR: lei_add(b, me); count_fx(b, me, X_GLCRIT, 1 + layer(b, me, X_LEI) / 3); break;
    case H_OPP_ENTER: {                                                                 // 对手下场时：罚挂在下场的那只上，跟着它保留
      const Timed* t = find_fx(b, me, X_GLCRIT); const int i = q.prev;
      if (t && t->cnt > 0 && i >= 0 && i != q.act && alive(q.pet[i])) layer_add(b, o, i, X_FA, t->cnt, 3);
    } break;
    case H_ROUND_START: p.w[0] = hp_above(b, me, 1, 2) ? 1 : hp_below(b, me, 1, 2) ? 2 : 0; break;
    case H_PRE: if (my_atk(b, me)) p.w[1] = lei_use(b, me); break;
    case H_POWER: if (my_atk(b, me) && p.w[1]) b.cx.must_crit = 1; break;
    case H_UP: if (my_atk(b, me) && p.w[0] == 1) b.cx.up += twice() ? 120 : 60; break;
    case H_AFTER: {
      if (!my_atk(b, me)) break;
      if (!b.cx.hit) { const Timed* t = find_fx(b, me, X_NEXTCRIT); b.cx.crit_src = (u8)((b.cx.crit16 > 0) + p.w[1] + (find_fx(b, me, X_GLCRIT) != nullptr) + (t != nullptr)); }   // 未命中没有经过暴击判定，按持有的效果数
      p.w[2] = b.cx.crit_src; p.w[3] = p.w[1];
      if (p.w[1]) { if (b.cx.dealt > 0) layer_add(b, o, X_FA, 1, 3); else lei_add(b, me); }
      if (p.w[0] == 2 && b.cx.hit) pct_dmg(b, me, o, (p.hpmax - p.hp) * (twice() ? 120 : 60) / 100);
    } break;
    case H_BATTLE_END2: { const int n = p.w[6], v = p.w[5]; p.w[6] = 0; const u8 pr = b.protect; if (p.hp <= 0) b.protect = 1; for (int i = 0; i < n; i++) pct_dmg(b, me, o, v); b.protect = pr; } break;   // 自身此时阵亡也照样附加，但对手留 1 血、不同归（opus1281934522578894867）
  }
}
FX_ON(X_GLCRIT, H_POWER, H_AFTER) { if (!my_atk(b, me)) return; if (h == H_POWER) b.cx.must_crit = 1; else use_cnt(b, me, t); }
FX_ON(X_NEXTCRIT, H_POWER, H_AFTER) {
  if (!my_atk(b, me)) return;
  if (h == H_POWER) b.cx.must_crit = 1; else if (t.a[0] != b.turn || t.a[1] != b.out_n) use_cnt(b, me, t);
}
FX_ON(X_FA, H_USE_END, H_LETHAL) {                                                      // 任何对手打出致命一击都触发，不限格劳瑞
  if (h == H_LETHAL) { if (b.le.kind != K_KILL && b.le.kind != K_COST) add_fx(b, me, X_FAHIT, -1, -1, TF_ONCE); return; }
  if (!foe_atk(b, me) || !b.cx.crit || b.cx.dealt <= 0) return;
  if (--t.a[0] <= 0) del_fx(b, me, t);
  pct_dmg(b, opp(me), me, b.cx.dealt / 5);
}
FX_ON(X_FAHIT, H_HEAL_IN, H_PINK_IN) { if (h == H_HEAL_IN) { if (b.hl_tgt == me) heal_to(b, 60); }   /* “减少至60%” */ else if (b.pk.kind == K_PCT) b.pk.amt += b.pk.amt * 30 / 100; }
FX_ON(X_IGNIMM, H_PRE) { if (my_atk(b, me)) b.cx.ign_imm = 1; }

FX_USE(2635) { if (cancel_crit(b)) count_fx(b, me, X_NEXTCRIT, 1, {b.turn, b.out_n}); }
FX_WHILE(2635, H_AFTER) { if (my_hit(b, me) && with_lei(b, me)) pct_max(b, me, opp(me), 30, 100); }
FX_USE(2655) { const Pet& p = P(b, me); if (p.sm == 2176 && p.w[3]) bind_fx(b, me, E_SEAL_ATTR_T, a[0] + (p.w[2] >= a[1] ? a[2] : 0)); }
FX_USE(2637) { if (layer_add(b, opp(me), X_FA, a[0], 3)) next_fx(b, me, X_IGNIMM, a[1]); }
FX_WHILE(2638, H_PRIO) { if (P(b, me).hpmax > P(b, opp(me)).hp) b.prio[me] += 1; }
FX_WHILE(2654, H_AFTER) { if (my_hit(b, me) && b.cx.crit) if (const int n = b.cx.crit_src / a[0] * a[1]) count_fx(b, me, E_IMM_ST_N, n); }
FX_USE(2653) { if (dispel(b, me, opp(me))) pp_add_all(b, me, 99); }
FX_WHILE(2639, H_AFTER) {                                                               // 先于印记自身的 20%（H_USE_END），不消耗印记
  const int o = opp(me); Pet& p = P(b, me); if (!my_hit(b, me) || !b.cx.crit || !with_lei(b, me) || p.w[4] || !layer(b, o, X_FA)) return;
  p.w[4] = 1; const i32 v = b.cx.dealt / 5; int late = 0;
  for (int i = 0; i < b.cx.crit_src; i++) if (P(b, o).hp > 0) pct_dmg(b, me, o, v); else late++;
  if (late) { p.w[5] = (i16)std::min<i32>(v, 30000); p.w[6] = (i16)late; TR("    [%d] %d 次鸣銮之罚延后到下次战斗阶段结束后", me, late); }
}
}  // namespace seer
