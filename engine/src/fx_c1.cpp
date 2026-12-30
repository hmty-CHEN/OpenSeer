// 第5批 A：蒂朵、克劳里菲、混沌魔尊、莱布缇、天堂极龙兽、黄月英、嬴政、倪克斯、霍光、重生之翼、艾恩斯、苍月影、
// 潘克多斯、斯布林蒂、幻影蝶、魔焰猩猩、吕布、佩洛瑟斯、肯扎特、明王、阿尔蒂克、堕落泰坦、圣霆雷伊、格劳瑞。
// 近似和依据见 docs/近似/c1.md。
#include "seer.h"
namespace seer {
namespace {
// ───── 自定义编号 5000～5099 ─────
enum : int {
  X_SEAL_ATK_ROUND = 4306,   // fx_adv：回合类，对手攻击技能无效
  X_XINGHUO = 4705,          // 星火之灼（fx_b3 的 2179 只认这个编号；持有者为中标方）
  X_FIELD = 5000,            // 场地（己方）：a0 1=灵籁泳馆 2=星璨舞台
  X_FIELD_NEXT = 5001,       // 下回合开始时换场地：a0 种类 a1 回合数
  X_HEALCUT_F = 5002,        // 2116
  X_CRIT_OTHER = 5003,       // 731：a0 排除的技能位
  X_XINGFANG = 5140,         // 星芳之缠（B 组 fx_c2 定义同一编号，2178 只认标记）
  X_XUN = 5005,              // 循天机免疫：a0 异常编号
  X_TIANJI = 5006,           // 天机（己方）：a0 点数
  X_NODMG = 5007,            // 绑定对手：a0=回合号，对手本回合无法造成攻击伤害
  X_1111UP = 5008,
  X_TYPEBACK = 5009,         // 2626：下场还原系别
  X_NEXT_CUT = 5010,         // 2628：下一次受到的攻击伤害减少 a0%
  X_SELF_LOCK = 5011,        // 自身无法主动切换
  X_NIKA_UP = 5012,          // 倪克斯：下回合必暴击、命中前全-1、属性技能后沉默
  X_VEIL = 5013,             // 谧夜之幕
  X_BEST = 5014,             // 天堂极龙兽：最优系别
  X_BOTH_LOCK = 5015,        // 2144
  X_FIRSTLV = 5016,          // 必先 a0 级（777、1310）
  X_FOE_ALL_INV = 5017,      // 988：对手技能无效
  X_GUIHUO = 5018,           // 鬼火缠绕（持有者=中标方）：a0 施加者攻击值 a1 已受击次数
  X_LINK = 5019,             // 未来链接（挂在对应精灵身上）：a0 级数
  X_SYNC = 5020,             // 斯布林蒂主动下场：a0 上限 a1 体力 a2～a6 PP
  X_1754D = 5021,            // 1754 护盾消失后下 1 次攻击翻倍
  X_754_PEND = 5022, X_754_BUFF = 5023,
  X_PANK = 5024,             // 1780：下只精灵护盾 a0，下 a1 次技能先制+a2
  X_PRIO_CNT = 5025,         // 下 n 次技能先制+a0
  X_ATK_PRIO = 5026,         // 669
  X_HALF = 5027,             // 明王
  X_KUIMU = 5028,            // 窥目
  X_429C = 5029,             // 429：a0 连续次数 a1 上次使用回合
  X_KENZ = 5030,             // 肯扎特：下回合先制+1、攻击伤害+100%
  X_PINK25 = 5031,           // 莱布缇：固定、百分比伤害+25%
  X_SURGE = 5032,            // 吕布/雷伊：下 n 次技能先制+3、伤害翻倍
};
constexpr int TY_WATER = 2, TY_SHADOW = 13, TY_DRAGON = 15;
int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
inline bool my_hit(B& b, int me) { return my_atk(b, me) && fx_ok(b); }
inline bool my_use(B& b, int me) { return b.cx.on && b.cx.atk == me; }
bool is_attack(const SkillDef* s) { return s && s->cat != ATTR; }
bool own_type(int sk, int pet) {   // 本系（与内核 same_type 一致）
  const TypeDef &s = TYPE[sk], &p = TYPE[pet]; auto in = [&](int x) { return x && (x == p.a || x == p.b); }; return s.a && in(s.a) && (!s.b || in(s.b));
}
int up_kinds(B& b, int me) { int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0; return k; }
int lost_pp(const Pet& p) { int k = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) k += p.ppmax[i] - p.pp[i]; return k; }
Timed* link_of(B& b, int side, int i) { Side& s = b.s[side]; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == X_LINK && s.fx[k].who == i) return &s.fx[k]; return nullptr; }
// 异常在抗性栏的第几位（1～3，0=不在栏里）。控制类、弱化类各自按配置顺序数；没配该类抗性时取解析图示的默认栏（opus1223299882415030305）
int resist_slot(const Pet& p, int st) {
  const u64 cls = (ST_CTRL >> st & 1) ? ST_CTRL : (ST_WEAK >> st & 1) ? ST_WEAK : 0; if (!cls) return 0;
  int k = 0; for (int i = 0; i < 6; i++) if ((p.rs_v[i] | p.rs_id[i]) && (cls >> p.rs_id[i] & 1)) { k++; if (p.rs_id[i] == st) return k <= 3 ? k : 0; }
  if (k) return 0;
  switch (st) { case S_FEAR: case S_BURN: return 1; case S_ASH: case S_POISON: return 2; case S_FREEZE: case S_BLIND: return 3; default: return 0; }
}
void set_field(B& b, int me, int kind, int turns) { add_fx(b, me, X_FIELD, turns, -1, TF_SIDE, {kind}); TR("    [%d] 场地变为%s", me, kind == 1 ? "灵籁泳馆" : "星璨舞台"); }
inline int seals(const Pet& p) { return p.sm == 1678 ? p.v[1] : 0; }
inline void gain_seal(Pet& p, int n) { if (p.sm == 1678) { p.v[1] = (i16)std::clamp(p.v[1] + n, 0, 6); TR("    永昌玺 %d 方", p.v[1]); } }
void emperor_penalty(B& b, int me) {
  Pet& p = P(b, me); for (int i = 0; i < 5; i++) p.pp[i] = 0; if (p.hp > 1) p.hp = 1;
  add_fx(b, me, X_SELF_LOCK, 1, -1, 0); TR("    [%d] 君命结束：PP 清空、体力降为 1", me);
}
inline void gain_shenyao(Pet& p, int n) { if (p.sm == 574) { p.v[0] = (i16)std::min(6, p.v[0] + n); TR("    神耀能量 %d 层", p.v[0]); } }
}  // namespace

// ═════════════════ 通用：自定义持续效果 ═════════════════
FX_ON(5000, H_PRE, H_UP, H_BATTLE_END) {
  if (h == H_PRE) { if (t.a[0] == 1 && b.cx.atk == me) b.cx.must_hit = 1; }
  else if (h == H_UP) { if (t.a[0] == 2 && my_atk(b, me)) dmg_up(b, 130); }      // 独立乘区（伤害流程总表 11[117]，cv19211266）
  else if (t.a[0] == 1) heal(b, me, 300); else pp_add_all(b, me, 1);
}
FX_ON(5001, H_ROUND_START) { const int k = t.a[0], n = t.a[1]; del_fx(b, me, t); set_field(b, me, k, n); }
FX_ON(5002, H_HEAL_IN) { if (b.hl_tgt == opp(me)) heal_less(b, t.a[0]); }
FX_ON(5003, H_POWER) { if (my_atk(b, me) && b.cx.slot != t.a[0]) b.cx.must_crit = 1; }
FX_ON(5005, H_ST_TRY) { if (b.st.id == t.a[0]) b.st.immune = 1; }
FX_ON(5007, H_BLOCK) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR && t.a[0] == b.turn) b.cx.dmg = 0; }
FX_ON(5008, H_UP) { if (my_atk(b, me)) dmg_up(b, t.a[0]); }
FX_ON(5009, H_LEAVE) { P(b, me).type = P(b, me).type0; }
FX_ON(5010, H_DOWN, H_AFTER) { if (!foe_atk(b, me) || !b.cx.hit) return; if (h == H_DOWN) { b.cx.down += t.a[0]; t.a[1] = 1; } else if (t.a[1]) use_cnt(b, me, t); }
FX_ON(5011, H_MASK) { if (b.ev == me) b.mk_lock[me] = 1; }
FX_ON(5012, H_PRE, H_POWER, H_AFTER) {
  if (!my_use(b, me)) return;
  if (h == H_PRE) { if (b.cx.cat != ATTR) drop_all(b, me, opp(me), 1); }
  else if (h == H_POWER) b.cx.must_crit = 1;
  else if (b.cx.cat == ATTR && b.cx.hit) inflict(b, me, opp(me), S_SILENCE);
}
FX_ON(5013, H_SPEED, H_PRE, H_BATTLE_END) {
  if (h == H_SPEED) { if (is_attack(chosen(b, opp(me)))) prio_off(b, opp(me)); }
  else if (h == H_PRE) { if (my_atk(b, me)) b.cx.must_hit = 1; }
  else pp_add_all(b, me, 99);
}
FX_ON(5014, H_POWER) {
  if (my_atk(b, me)) b.cx.eff = std::max(b.cx.eff, best_mul(b.cx.type, P(b, opp(me)).type));                  // 只拆自己的系别，不拆对手的（opus1257052900811603971，2026-10-09 修复）
  else if (foe_atk(b, me)) b.cx.eff = std::min(b.cx.eff, worst_mul(b.cx.type, P(b, me).type));
}
FX_ON(5015, H_MASK) { b.mk_lock[b.ev] = 1; }
FX_ON(5016, H_FIRST) { if (b.s[me].chose) must_first(b, me, t.a[0]); }
FX_ON(5017, H_VALID) { if (b.cx.atk == opp(me) && !b.cx.invalid) invalid_skill(b); }
FX_ON(5018, H_UP, H_AFTER, H_NEW_END) {                                              // 伤害在回合结束时（总表 05[37]，2026-11-24）；施加方在场精灵已经 0 血时最多打到剩 1 血
  if (h == H_NEW_END) { const i32 v = t.a[0] / 2, hp = P(b, me).hp; pct_dmg(b, opp(me), me, P(b, opp(me)).hp > 0 ? v : std::min<i32>(v, hp - 1)); }
  else if (!foe_atk(b, me)) return;
  else if (h == H_UP) dmg_up(b, std::min(150, 50 * (t.a[1] + 1)));
  else if (b.cx.hit) t.a[1] = (i16)std::min(3, t.a[1] + 1);
}
FX_ON(5020, H_ENTER) {
  Timed c = t; del_fx(b, me, t); Pet& p = P(b, me); const Timed* l = link_of(b, me, b.s[me].act); const int lv = l ? l->a[0] : 0;
  if (lv >= 3) { p.hpmax0 = p.hpmax = c.a[0]; p.hp = std::min(p.hp, p.hpmax); }
  if (lv >= 2) p.hp = std::min<i16>(c.a[1], p.hpmax);
  if (lv >= 1) for (int i = 0; i < 5; i++) if (p.sk[i]) p.pp[i] = (i8)std::min<int>(c.a[2 + i], p.ppmax[i]);
}
FX_ON(5021, H_UP, H_AFTER) { if (!my_atk(b, me)) return; if (h == H_UP) dmg_up(b, 100); else if (b.cx.hit) use_cnt(b, me, t); }
FX_ON(5022, H_ENTER) { const int n = t.a[0]; del_fx(b, me, t); add_fx(b, me, X_754_BUFF, n, -1, 0); }
FX_ON(5023, H_FIRST, H_PRE, H_POWER) {
  if (h == H_FIRST) { if (b.s[me].chose) must_first(b, me, 4); }
  else if (h == H_PRE) { if (b.cx.atk == me) b.cx.soft_hit = 1; }                   // 假必中（09 §1.1）
  else if (my_atk(b, me)) b.cx.must_crit = 1;
}
FX_ON(5024, H_ENTER) { const Timed c = t; del_fx(b, me, t); add_shield(b, me, c.a[0]); count_fx(b, me, X_PRIO_CNT, c.a[1], {c.a[2]}); }
FX_ON(5025, H_PRIO, H_AFTER) { if (h == H_PRIO) b.prio[me] += t.a[0]; else if (my_use(b, me)) use_cnt(b, me, t); }
FX_ON(5026, H_PRIO) { if (is_attack(chosen(b, me))) b.prio[me] += t.a[0]; }
FX_ON(5027, H_DOWN) { if (foe_atk(b, me)) b.cx.down += 50; }
FX_ON(5030, H_PRIO, H_UP) { if (h == H_PRIO) b.prio[me] += 1; else if (my_atk(b, me)) b.cx.up += 100; }
FX_ON(5031, H_PINK_OUT) { b.pk.amt += b.pk.amt / 4; }
FX_ON(5032, H_PRIO, H_UP, H_AFTER) {
  if (h == H_PRIO) b.prio[me] += 3;
  else if (h == H_UP) { if (my_atk(b, me)) dmg_up(b, 100); }
  else if (my_use(b, me)) use_cnt(b, me, t);
}

// ═════════════════ 蒂朵 1601 ═════════════════
SOULMARK(1601, hooks({H_APPEAR, H_LEAVE}), sm_1601) {
  if (h == H_APPEAR) { if (!find_fx(b, me, X_FIELD)) set_field(b, me, b.turn % 2 ? 1 : 2, 5); }
  else if (Timed* f = find_fx(b, me, X_FIELD)) del_fx(b, me, *f);
}
FX_USE(521) { reverse_down(b, me); }
FX_USE(4) { if (!chance(b, a[1])) return; if (a[2] > 0) boost(b, me, a[0], a[2]); else drop(b, me, me, a[0], -a[2]); }
FX_USE(1813) {
  const Timed* f = find_fx(b, me, X_FIELD); const bool stage = f && f->a[0] == 2;
  add_shield(b, me, a[0] * (stage ? 1 : 2)); add_cover(b, me, a[1] * (stage ? 2 : 1));
  if (!stage) { drain_fix(b, me, a[2]); add_fx(b, me, X_FIELD_NEXT, -1, -1, 0, {2, a[3]}); }
  else { b.cx.v[3] = a[4]; add_fx(b, me, X_FIELD_NEXT, -1, -1, 0, {1, a[5]}); }
}
FX_WHILE(1813, H_AFTER) { if (my_use(b, me) && fx_ok(b) && b.cx.v[3] > 0 && b.cx.dealt > 0) heal(b, me, b.cx.dealt * b.cx.v[3] / 100, true); }

// ═════════════════ 克劳里菲 1839 ═════════════════
// p.w[0] 本回合先制与吸血 w[1] 本回合锁伤
SOULMARK(1839, hooks({H_ROUND_START, H_PRIO, H_CAP, H_XDMG, H_AFTER}), sm_1839) {
  const int o = opp(me);
  int sum = 0; for (int i = 0; i < 5; i++) if (p.sk[i] && SK[p.sk[i]].cat != ATTR) sum += SK[p.sk[i]].power;
  switch (h) {
    case H_ROUND_START: p.w[0] = !any_st(b, o); p.w[1] = !has_down(b, o); if (p.w[1]) drop(b, me, o, SPEED, 3); break;
    case H_PRIO: if (p.w[0]) b.prio[me] += 1; break;
    case H_CAP: if (p.w[1] && foe_atk(b, me)) dmg_cap(b, sum); break;
    case H_XDMG: if (p.w[1] && b.xd.tgt == me) b.xd.amt = std::min<i32>(b.xd.amt, sum); break;                          // “技能伤害”含属性直接伤害（官方 2025-05-16 专门改过描述）
    case H_AFTER:
      if (my_use(b, me)) { if (p.w[0]) drain_fix(b, me, sum); }
      else if (b.cx.on && b.cx.atk == o) {
        const bool down = has_down(b, me), st = any_st(b, me); const int k = down && st ? 2 : 1;
        // “未触发”＝前项没有实现（含前提不成立），见术语表“未触发”、写效果.md
        if (!(down && inflict(b, me, o, S_PARASITE) == INF_OK)) heal(b, me, 200 * k);
        if (!(st && inflict(b, me, o, S_BLEED) == INF_OK)) { Pet& q = P(b, me); for (int i = 0; i < N_STATUS; i++) if ((q.stmask >> i & 1) && q.status[i] > 1) q.status[i] = (i8)std::max(1, q.status[i] - k); }
      }
      break;
  }
}
FX_USE(2165) {
  Pet& q = P(b, opp(me)); const u64 m = q.stmask & ~ST_ATTACH;
  for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) { const int tr = q.status[i]; cure(b, opp(me), bit(i)); put_st(b, me, i, tr); drain_fix(b, me, a[0]); }
}
FX_USE(513) {   // 按描述顺序在技能效果阶段判定（节点总表 03[327]），所以同一技能里 2165 先转来的异常也算
  const u64 m = bit(S_BURN) | bit(S_POISON) | bit(S_FROSTBITE);
  if (P(b, me).stmask & m) { dbl_dmg(b); if (b.cx.base >= 0) { b.cx.dmg *= 2; b.cx.base *= 2; } cure(b, me, m); }
}
FX_USE(1364) {
  if (!(rand_st(b, me, 2, 100, bit(S_BURN) | bit(S_FROSTBITE) | bit(S_POISON) | bit(S_ASH) | bit(S_FREEZE) | bit(S_INFECT)) & ST_CTRL)) react_fx(b, me, E_SEAL_ATTR_T, 2);
}
FX_USE(1895) { drain_fix(b, me, a[0]); if (b.pk_miss()) inflict(b, me, opp(me), a[2], a[1]); }
FX_WHILE(1198, H_UP) { if (my_hit(b, me) && !has_down(b, opp(me))) b.cx.up += a[0]; }
FX_USE(1877) { const bool ok = dispel(b, me, opp(me)) > 0; heal(b, me, a[0]); if (ok) drain_fix(b, me, a[1]); }
FX_USE(812) { kill_fx(b, me, 812, {a[0]}); }                                             // “回合结束时”才结算，速度提升按回合结束时的值
FX_ON(812, H_TURN_END) { const int k = P(b, me).stage[SPEED]; if (k > 0 && P(b, opp(me)).hp > 0) pct_max(b, me, opp(me), k, t.a[0]); }
FX_USE(2116) { if (acted_first(b, me)) bind_fx(b, me, X_HEALCUT_F, a[0], {a[1]}); }

// ═════════════════ 混沌魔尊 968 ═════════════════
// p.v[0] 已首次登场；p.w[0] 该回合号的攻击先制+1且必定致命
SOULMARK(968, hooks({H_APPEAR, H_PRIO, H_POWER, H_AFTER}), sm_968) {
  switch (h) {
    case H_APPEAR:
      if (!p.v[0]) { p.v[0] = 1; rand_st(b, me, 1, 100, ST_CTRL); } else rand_st(b, me, 1);
      break;
    case H_PRIO: if (p.w[0] == b.turn && is_attack(chosen(b, me))) b.prio[me] += 1; break;
    case H_POWER: if (p.w[0] == b.turn && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_AFTER:
      if (!my_hit(b, me)) break;
      if (b.cx.dealt > 280) rand_st(b, me, 1);
      else if (b.cx.dealt < 280) p.w[0] = (i16)(b.turn + 1);
      break;
  }
}
FX_USE(1032) { if (dispel(b, me, opp(me))) next_fx(b, me, X_SEAL_ATK_ROUND, a[0], {}, 1032); }
FX_USE(1367) {
  if (!rand_st(b, me, a[0])) react_fx(b, me, E_SEAL_ATTR_T, a[1]);
}
FX_USE(938) { drop_all(b, me, opp(me), a[0] * (acted_first(b, me) ? 2 : 1)); }
FX_WHILE(731, H_AFTER) { if (my_hit(b, me) && b.cx.crit) next_fx(b, me, X_CRIT_OTHER, a[0], {b.cx.slot}); }
FX_USE(1038) {
  i8 u[6]; memcpy(u, P(b, me).stage, 6);
  if (!reverse_down(b, me)) return;
  for (int i = 0; i < 6; i++) if (u[i] < 0) boost(b, me, i, -u[i]);
  add_shield(b, me, a[0]);
}

// ═════════════════ 莱布缇 2105 ═════════════════
SOULMARK(2105, hooks({H_TURN_END, H_ONHIT}), sm_2105) {
  const int o = opp(me);
  if (h == H_ONHIT) {
    if (!my_use(b, me) || b.cx.slot < 0) return;
    const int lost = p.ppmax[b.cx.slot] - p.pp[b.cx.slot];
    if (lost >= 5) inflict(b, me, o, S_SHENYOU);
    else if (b.s[o].chose && lost > 0) pp_sub(b, o, b.s[o].arg, lost);
    return;
  }
  const int x = p.hp / 100, y = (p.hpmax - p.hp) / 100, hi = std::min(10, std::max(x, y)), lo = std::min(hi, std::max(0, std::min(x, y)));
  int sum = 0;
  for (int i = 0; i < 5; i++) if (p.sk[i]) { p.pp[i] = (i8)std::min<int>(p.ppmax[i], rnd(b, lo, hi)); sum += p.pp[i]; }
  TR("    [%d] PP 变化为 %d～%d，总和 %d", me, lo, hi, sum);
  // 这两个护盾、护罩是换成新值，不叠在旧的上面（：每次都是盾＝已损 PP×10、罩＝PP 总和×10，两数相加恒为 500）
  if (sum >= 20) { b.s[me].cover = 0; add_cover(b, me, sum * 10); plain(react_fx(b, me, X_PINK25, 1)); }
  if (sum <= 30) { const int n = lost_pp(p) * 10; if (n > 0) b.s[me].shield = 0; add_shield(b, me, n); plain(react_fx(b, me, E_IMM_ST, 1)); }
}
FX_USE(2134) { if (reverse_up(b, me, opp(me))) { heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); } }
FX_USE(2035) { count_fx(b, me, 2035, a[0], {a[1], a[2]}); }
FX_ON(2035, H_ONHIT) {
  if (!my_atk(b, me) || b.cx.slot < 0) return;
  Pet& p = P(b, me); const int n = p.pp[b.cx.slot], k = n / std::max<int>(1, t.a[0]) * t.a[1];
  p.pp[b.cx.slot] = 0; use_cnt(b, me, t); if (k > 0) drop_all(b, me, opp(me), k);
}
FX_USE(1168) { boost_all(b, me, a[0] * (any_st(b, me) || any_st(b, opp(me)) ? 2 : 1)); }
FX_USE(1668) {
  const int v = lost_pp(P(b, opp(me))) * a[0];
  if (v <= 0) return;
  fix_dmg(b, me, opp(me), v); if (b.pk_miss()) true_dmg(b, me, opp(me), v);
}
FX_USE(1822) {
  Pet& p = P(b, me); int sum = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) { sum += p.pp[i]; p.pp[i] = 0; }
  const bool big = sum >= a[1];
  pct_dmg(b, me, opp(me), frac(b, me, a[0], 100) * (big ? 2 : 1));
  if (big) seal_atk(b, opp(me), a[2]);
}

// ═════════════════ 天堂极龙兽 2117 ═════════════════
// p.v[0] 记录的体力上限 v[1] 回血效果已触发次数
SOULMARK(2117, hooks({H_GAME_START, H_APPEAR, H_ST_IN, H_BATTLE_END}), sm_2117, hooks({H_GAME_START})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: {
      const int d = p.hpmax * 20 / 100; p.hpmax0 = p.hpmax = p.hp = (i16)(p.hpmax - d);
      for (int i = 0; i < 5; i++) p.st[i] = (i16)(p.st[i] + d);
      p.v[0] = p.hpmax;
    } break;
    case H_APPEAR: {
      Pet& q = P(b, o); if (q.hpmax >= p.v[0] || q.hp <= 0) break;
      const int d = q.hpmax * 20 / 100; q.hpmax0 = (i16)(q.hpmax0 + d); q.hpmax = (i16)(q.hpmax + d); q.hp = (i16)(q.hp + d);
      for (int i = 0; i < 5; i++) q.st[i] = (i16)std::max(1, q.st[i] - d);
      TR("    [%d] 对手体力上限 +%d，其他能力值减少等量", me, d);
    } break;
    case H_ST_IN:
      if (b.st.tgt != me) break;
      switch (resist_slot(p, b.st.id)) {
        case 1: pp_add_all(b, me, 99); break;
        case 2: plain(bind_next(b, me, E_SEAL_ATTR_T, 1, {}, 2117)); break;
        case 3: plain(bind_next(b, me, X_SEAL_ATK_ROUND, 1, {}, 2117)); break;
      }
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      const int amt = p.hpmax / 4 * (4 + p.v[1]) / 4, miss = p.hpmax - p.hp;
      p.v[1] = (i16)std::min<int>(100, p.v[1] + 1);
      const int got = heal(b, me, amt);
      if (amt > miss && got == miss) {
        const int room = p.v[0] - (p.hpmax - p.hpmax0), add = std::min(amt - miss, std::max(0, room));
        if (add > 0) { add_hpmax(b, me, add); hp_add(b, me, add); }
      } else add_fx(b, me, X_BEST, 1, -1, TF_DELAY);
    } break;
  }
}
FX_USE(2226) {
  int k = cure(b, me) + cure(b, opp(me));
  if (k) imm_atk_n(b, me, a[0]);
}
FX_USE(2144) { add_fx(b, me, X_BOTH_LOCK, a[0], -1, TF_ROUND | TF_SIDE | TF_DELAY); }
FX_USE(707) { turns_fx(b, me, 707, a[0], {a[1], a[2]}); }
FX_ON(707, H_DMG_PRE) { if (b.cx.atk == me) heal(b, me, frac(b, me, 1, t.a[0]) * (hp_below(b, me, 1, t.a[1]) ? 2 : 1)); }
FX_WHILE(2524, H_POWER) {
  if (b.cx.atk != me || b.cx.cat == ATTR || !has_up(b, opp(me))) return;
  const Pet& q = P(b, opp(me));   // 对手的值只看面板，不看强化弱化（作者 2026-08-05，opus1224044694214803480#reply308999824881）
  b.cx.atk_val = stat_val(b, me, b.cx.cat == PHY ? ATK : SPA) + std::max(q.st[ATK], q.st[SPA]);
}
FX_USE(664) { if (acted_first(b, me)) add_fx(b, me, X_NODMG, 1, -1, TF_ROUND | TF_FOE, {b.turn}); }

// ═════════════════ 黄月英 2172 ═════════════════
// p.v[3] 己方攻击伤害被免疫的回合 v[4] 循天机的异常(+1) v[5] 可记录异常的回合
// p.w[0] 本回合对手曾处于强化 w[1] 洞天机 w[2] 变天机剩余回合
static void tianji_add(B& b, int me, int n) {
  Timed* t = find_fx(b, me, X_TIANJI); const int v = std::min(7, (t ? t->a[0] : 0) + n);
  add_fx(b, me, X_TIANJI, -1, -1, TF_SIDE | TF_MARK, {v}); TR("    [%d] 天机 %d", me, v);
}
FX_ON(5006, H_PRE) {
  if (!b.cx.on || b.cx.cat == ATTR) return;
  const int o = opp(me); Pet& p = P(b, me); const bool wy = p.sm == 2172; bool force = false;
  int tgt_type; bool no_same, no_own;
  if (b.cx.atk == o) {
    const Pet& q = P(b, o); tgt_type = q.type;
    if (wy && p.w[1] > 0 && b.cx.slot >= 0) {
      int low = 999; for (int i = 0; i < 5; i++) if (q.sk[i] && SK[q.sk[i]].cat != ATTR) low = std::min<int>(low, q.pp[i]);
      if (q.pp[b.cx.slot] <= low) { force = true; p.w[1]--; }
    }
    no_same = force || b.cx.type != tgt_type; no_own = force || !own_type(b.cx.type, tgt_type);
  } else {
    if (!wy || p.w[2] <= 0 || b.cx.slot < 0) return;
    int high = 0; for (int i = 0; i < 5; i++) if (p.sk[i] && SK[p.sk[i]].cat != ATTR) high = std::max<int>(high, p.pp[i]);
    if (p.pp[b.cx.slot] < high) return;
    no_same = no_own = true;
  }
  if (no_same && t.a[0] > 0) { t.a[0]--; add_fx(b, me, X_NODMG, 1, -1, TF_ROUND | TF_FOE, {b.turn}); }
  if (no_own && t.a[0] > 0) { t.a[0]--; inflict(b, me, o, S_FEAR); }
}
SOULMARK(2172, hooks({H_APPEAR, H_AFTER, H_DOWN, H_ROUND_START, H_PRE, H_BATTLE_END, H_TURN_END, H_OPP_ENTER, H_ST_OUT, H_PHASE}), sm_2172, hooks({H_AFTER, H_OPP_ENTER, H_ST_OUT, H_PHASE})) {
  const int o = opp(me); const bool on = &p == &P(b, me);
  auto foe_up = [&] { if (on && (has_up(b, o) || (b.s[0].chose && b.s[1].chose && b.stepno > 0 && b.prio[o] > 0))) p.w[0] = 1; };
  switch (h) {
    case H_AFTER:
      if (b.cx.on && b.cx.atk == me && b.cx.cat != ATTR && b.cx.blocked) p.v[3] = b.turn;      // 只认挡伤：“盔”（免疫攻击）不触发（作者回答 2026-11-27 opus1275248946367692807）
      foe_up(); break;
    case H_PRE: case H_ROUND_START: foe_up(); break;
    case H_APPEAR:
      if (p.v[3] > 0 && p.v[3] == b.turn - 1) plain(bind_fx(b, me, X_SEAL_ATK_ROUND, 2, {}, 2172));
      else {
        int k = clear_up(b, me, o) > 0;
        if (b.s[o].shield > 0) { clear_shield(b, o); k++; }
        if (b.s[o].cover > 0) { clear_cover(b, o); k++; }
        k += cure(b, o) > 0;
        if (k) { p.w[1] = (i16)(p.w[1] + k); plain(bind_fx(b, me, E_SEAL_ATTR_T, 1, {}, 2172)); }
      }
      if (p.v[4]) for (int s : {me, o}) add_fx(b, s, X_XUN, -1, -1, 0, {p.v[4] - 1});
      break;
    case H_OPP_ENTER: {
      u64 seen = 0; const Pet& q = P(b, o);
      for (int i = 0; i < 5; i++) if (q.sk[i] && SK[q.sk[i]].cat != ATTR) seen |= bit(SK[q.sk[i]].type & 63);
      const int n = __builtin_popcountll(seen); if (n) tianji_add(b, me, n);
      p.v[5] = b.turn;
    } break;
    case H_PHASE: p.v[5] = 0; break;
    case H_ST_OUT:
      if (p.v[5] != b.turn || b.st.src != o || b.st.tgt == o) break;
      p.v[4] = (i16)(b.st.id + 1);
      for (int s : {me, o}) if (Timed* t = find_fx(b, s, X_XUN)) t->a[0] = (i16)b.st.id;      // 已挂上的免疫跟着记录变（官方修复 2026-12-04）
      break;
    case H_DOWN: {
      const bool neg = b.s[0].chose && b.s[1].chose && b.prio[me] < 0;
      if (foe_atk(b, me) && (neg || has_down(b, me))) b.cx.down += 50;
    } break;
    case H_BATTLE_END: foe_up(); if (p.w[0]) heal_frac(b, me, 1, 3); p.w[0] = 0; break;
    case H_TURN_END: if (p.w[2] > 0) p.w[2]--; p.w[0] = 0; break;
  }
}
FX_USE(2625) {
  if (reverse_up(b, me, opp(me))) dispel(b, me, opp(me));
  else if (clear_up(b, me, opp(me))) seal_atk(b, opp(me), a[0]);
}
FX_USE(1438) { if (has_down(b, opp(me))) react_fx(b, me, E_SEAL_ATTR_T, a[0]); }
FX_USE(2624) { Pet& p = P(b, me); if (p.sm != 2172) return; const int k = p.w[1] + 1; p.w[2] = (i16)k; p.w[1] = 0; TR("    [%d] 变天机 %d 回合", me, k); }   // 回合数含当回合（通例），先得的那 1 点正好抵掉当回合
FX_USE(1111) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) turns_fx(b, me, X_1111UP, a[2], {a[3]}); }
FX_USE(926) { if (reverse_down(b, me)) next_fx(b, me, BK_PRIO, a[0], {a[1]}, 926); }
bool is_attr_sealed(B& b, int side);                                                   // fx_a4
FX_WHILE(2626, H_PRE) {
  const int o = opp(me); if (b.cx.atk != me) return;
  if (!is_attr_sealed(b, o)) return;
  if (const int ty = tix(TY_SHADOW)) { P(b, o).type = (u8)ty; add_fx(b, o, X_TYPEBACK, -1, -1, 0); }
}
FX_WHILE(2630, H_AFTER) {
  if (!my_hit(b, me) || b.cx.dealt <= 0) return;
  const int v = b.cx.dealt * a[0] / 100; heal(b, me, v, true);
  if (hp_below(b, opp(me), a[1], 100)) pct_dmg(b, me, opp(me), v * a[2] / 100);
}
FX_USE(2627) { const int k = std::min<int>(a[1], a[0] * sum_up(b, opp(me))); if (k > 0) pct_dmg(b, me, opp(me), frac(b, opp(me), k, 100)); }
FX_USE(2628) { const int k = std::min<int>(a[1], a[0] * sum_up(b, opp(me))); if (k > 0) count_fx(b, me, X_NEXT_CUT, 1, {k}); }
FX_USE(2629) { kill_fx(b, me, 2629, {a[0]}); }
FX_ON(2629, H_KILL) { Pet& p = P(b, me); if (p.sm == 2172) p.w[1] = (i16)(p.w[1] + t.a[0]); }

// ═════════════════ 嬴政 1678 ═════════════════
// p.v[0] 已首次登场 v[1] 永昌玺 v[2] 对手最近一次主动切换的回合 v[3] 1906 已用
// p.w[0] 回合开始时的方数 w[1] 1906 剩余回合 w[2] 君临天下剩余回合 w[3] 本次在场已开启过君临天下
SOULMARK(1678, hooks({H_LEAVE, H_ST_TRY, H_APPEAR, H_ROUND_START, H_SPEED, H_PRE, H_POWER, H_UP, H_AFTER, H_BATTLE_END, H_TURN_END, H_KILL2}), sm_1678, hooks({H_TURN_END})) {
  const int o = opp(me), n = p.w[0]; const bool on = &p == &P(b, me);
  switch (h) {
    case H_TURN_END:
      if (b.s[o].switched) p.v[2] = b.turn;
      if (on) { bool end = p.w[1] > 0 && --p.w[1] == 0; if (p.w[2] > 0 && --p.w[2] == 0) end = true; if (end) emperor_penalty(b, me); }      // 八方无人来朝的 7 回合与随后君临天下的 6 回合同时结束
      break;
    case H_LEAVE: p.v[1] = 0; break;                                                                              // 永昌玺下场不保留（BWIKI 始皇帝页 2026-05-28）
    case H_KILL2: p.v[1] = 0; if (p.w[1] > 0) { p.w[1] = 0; emperor_penalty(b, me); } break;                       // 永昌玺：击败对手后清空（术语表）
    case H_PRE: if (p.w[2] > 0 && my_atk(b, me)) b.cx.must_hit = 1; break;
    case H_POWER: if (p.w[2] > 0 && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_ST_TRY: if (b.st.id == S_SUBMIT || (n >= 4 && (ST_CTRL >> b.st.id & 1))) b.st.immune = 1; break;
    case H_APPEAR:
      if (!p.v[0]) { p.v[0] = 1; inflict(b, me, o, S_SUBMIT); }
      gain_seal(p, p.v[2] > 0 && p.v[2] == b.turn - 1 ? 4 : 2);
      break;
    case H_ROUND_START:
      p.w[0] = p.v[1];
      if (p.w[0] >= 6) { plain(bind_next(b, me, BK_NO_SWITCH, 1, {}, 1678)); if (!p.w[3]) { p.w[3] = 1; p.w[2] = 6; TR("    [%d] 君临天下", me); } }
      break;
    case H_SPEED: if (n >= 5 && b.prio[o] > b.prio[me]) b.prio[o] = b.prio[me]; break;
    case H_UP: if (n >= 1 && my_atk(b, me)) b.cx.up += 11 * n; break;
    case H_AFTER: if (!my_atk(b, me)) break; if (n >= 2) fix_dmg(b, me, o, 37 * n); if (p.w[2] > 0) true_dmg(b, me, o, 221); break;
    case H_BATTLE_END: {
      const bool used = b.s[o].chose && b.s[o].acted;
      if (!used) gain_seal(p, 1); else if (p.w[1] <= 0) gain_seal(p, -1);
      if (n >= 3 && p.hp > 0) { heal(b, me, 221); for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] < 1) p.pp[i] = 1; }
    } break;
  }
}
FX_WHILE(1899, H_PRIO) { b.prio[me] += seals(P(b, me)); }
FX_USE(1900) { if (!has_round_fx(b, opp(me))) gain_seal(P(b, me), a[1]); else if (dispel(b, me, opp(me))) inflict(b, me, opp(me), a[0]); }
FX_USE(1901) { boost_all(b, me, a[0] * (seals(P(b, me)) >= a[1] ? 2 : 1)); }
FX_USE(1902) { gain_seal(P(b, me), a[0]); }
FX_USE(1903) { const int k = seals(P(b, me)) / std::max<int>(1, a[0]); if (k) drain_fix(b, me, a[1] * k); }
FX_WHILE(1904, H_PRIO) { if (has_up(b, opp(me))) b.prio[me] += 3; }
FX_WHILE(1905, H_POWER) { if (b.cx.atk == me && seals(P(b, me)) >= 3) b.cx.def_cut = (i16)(b.cx.def_cut + 37); }
FX_WHILE(1906, H_VALID) { if (b.cx.atk == me && P(b, me).sm == 1678 && P(b, me).v[3] && !b.cx.invalid) invalid_skill(b); }
FX_USE(1906) {
  Pet& p = P(b, me); const int o = opp(me); if (p.sm != 1678) return;
  p.v[3] = 1; dispel(b, me, o); clear_shield(b, o); clear_cover(b, o); heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); p.v[1] = 6; p.w[1] = 7;
}

// ═════════════════ 倪克斯 1735 ═════════════════
// p.w[0] 本回合减伤 w[1] 本次登场的首个战斗阶段结束时已处理
SOULMARK(1735, hooks({H_ROUND_START, H_DOWN, H_PINK_IN, H_BATTLE_END, H_TURN_END}), sm_1735) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: if (p.fresh == 2 && has_up(b, o)) { p.w[0] = 1; plain(bind_next(b, me, E_SEAL_ATTR_T, 1, {}, 1735)); } break;
    case H_DOWN: if (p.w[0] && foe_atk(b, me)) b.cx.down += 50; break;
    case H_PINK_IN: if (p.w[0]) b.pk.amt -= b.pk.amt / 2; break;
    case H_TURN_END: p.w[0] = 0; break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      if (!p.w[1]) {
        p.w[1] = 1; int x = 0, y = 0; for (int i = 0; i < 6; i++) { x += p.stage[i]; y += P(b, o).stage[i]; }
        if (std::abs(x - y) >= 12) { cure(b, me); add_fx(b, me, X_VEIL, 3, -1, 0); }
      }
      if (p.hp > b.s[me].snap.hp) add_fx(b, me, X_NIKA_UP, 1, -1, TF_DELAY);
      else {
        const int v = heal_frac(b, me, 1, 3); if (v > 0) pct_dmg(b, me, o, v);   // “等量”按实际恢复量：满体力时没有伤害（实战连着多次没有这 257）
        add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {1}, 1735);
      }
    } break;
  }
}
FX_WHILE(1750, H_SPEED, H_PRE) { if (h == H_SPEED || b.cx.atk == me) b.ign_dn[me] = 63; }
FX_USE(1773) { const int k = sum_down(b, me) + sum_down(b, opp(me)); if (k) fix_dmg(b, me, opp(me), k * a[0]); }
FX_WHILE(844, H_AFTER) { if (my_hit(b, me) && !b.cx.crit) drain_pct(b, me, 1, a[0]); }

// ═════════════════ 霍光 1727 ═════════════════
// p.v[0] 北冥狂刃剩余回合 v[1] 上次击败对手回合的攻击伤害 v[2] 形态 0/1=强击 2=无罔 3=威破
SOULMARK(1727, hooks({H_POWER, H_AFTER, H_OPP_ENTER, H_KILL2, H_TURN_END}), sm_1727, hooks({H_TURN_END})) {
  const int o = opp(me), form = p.v[2] ? p.v[2] : 1; const bool mad = p.v[0] > 0;
  switch (h) {
    case H_TURN_END: if (p.v[0] > 0) p.v[0]--; break;
    case H_KILL2: p.v[0] = 3; p.v[1] = (i16)std::min<i32>(30000, b.s[me].atk_dealt); break;
    case H_POWER:
      if (!my_atk(b, me)) break;
      b.cx.must_crit = 1;
      if (form == 1) b.cx.crit_dmg = (i16)(b.cx.crit_dmg + (mad ? 100 : 50));
      if (form == 2) b.cx.eff = std::max(b.cx.eff, mad ? 2.f : 1.f);
      break;
    // 术语 218：“使用后”不要求命中，命中效果失效也不封魂印（cv34855856）。
    case H_AFTER: if (mad && my_atk(b, me) && p.v[1] > 0) true_dmg(b, me, o, p.v[1]); break;
    case H_OPP_ENTER:
      if (form == 3 && voluntary(b, o)) inflict(b, me, o, mad ? S_FEAR : S_BIND);
      break;
  }
}
FX_WHILE(2011, H_UP) { const Pet& p = P(b, me); if (my_hit(b, me) && p.sm == 1727 && p.v[0] > 0) b.cx.up += a[0]; }
FX_USE(1928) { if (has_up(b, opp(me))) steal_up(b, me, opp(me)); else drain_pct(b, me, 1, a[0]); }
FX_USE(2013) { kill_fx(b, me, 2013); }
FX_ON(2013, H_KILL2) { add_fx(b, me, E_SEAL_ATTR_T, 1, -1, TF_ROUND | TF_SIDE); }
FX_USE(2014) { Pet& p = P(b, me); if (p.sm == 1727) p.v[2] = p.v[2] == 2 ? 1 : 2; }
FX_USE(2015) { Pet& p = P(b, me); if (p.sm == 1727) p.v[2] = p.v[2] == 3 ? 1 : 3; }
FX_USE(2016) { turns_fx(b, me, 2016, a[0], {a[1], a[2]}); }
FX_ON(2016, H_DMG_PRE) { if (b.cx.atk == me) rand_st(b, me, t.a[1], t.a[0], ST_CTRL); }

// ═════════════════ 重生之翼 574 ═════════════════
// p.v[0] 神耀能量 v[1] 记录的固定伤害 v[2] 待清零 v[3] 对手上次造成的攻击伤害；p.w[0] 已出手
SOULMARK(574, hooks({H_DEFEATED2, H_DOWN, H_ST_TRY, H_DROP_TRY, H_AFTER, H_TURN_END, H_PINK_IMM, H_USE_END, H_PRIO, H_PHASE, H_UP, H_KILL2}), sm_574) {
  const int o = opp(me), n = p.v[0];
  switch (h) {
    case H_DEFEATED2: {
      Side& s = b.s[me]; int l[6], k = 0;
      for (int i = 0; i < s.n; i++) { const Pet& q = s.pet[i]; if (i != s.act && q.dead && !q.gone && q.def >= 0 && q.sm != 574 && q.sm != 372) l[k++] = i; }
      if (!k) break;
      const int i = l[rnd(b, k)]; Pet& q = s.pet[i]; q.dead = 0; q.hpmax = q.hpmax0; q.hp = q.hpmax; q.revived++; for (int j = 0; j < 5; j++) q.pp[j] = q.ppmax[j]; b.dirty = 1;
      TR("    [%d] 复活第%d只 #%d", me, i + 1, q.id);
    } break;
    case H_DOWN: if (n >= 1 && foe_atk(b, me)) dmg_cut(b, 8 * n); break;
    case H_ST_TRY: if (n >= 2) b.st.immune = 1; break;
    case H_DROP_TRY: if (n >= 2) b.deny = 1; break;
    case H_AFTER:
      if (my_use(b, me)) p.w[0] = 1;
      else if (b.cx.on && b.cx.atk == o && b.cx.cat != ATTR && b.cx.hit) p.v[3] = (i16)std::min<i32>(30000, b.cx.dealt);
      break;
    case H_TURN_END: if (n >= 3 && p.w[0]) heal_frac(b, me, 1, 3); break;
    case H_PINK_IMM: if (n >= 4 && b.pk.kind == K_FIX && b.pk.src != me) { p.v[1] = (i16)std::min<i32>(30000, p.v[1] + b.pk.amt); b.pk.immune = 1; } break;
    case H_USE_END: if (b.cx.atk == o && p.v[1] > 0) { const int v = p.v[1]; p.v[1] = 0; fix_dmg(b, me, o, v); } break;
    case H_PRIO:
      if (n >= 5 && is_attack(chosen(b, me))) b.prio[me] += 1;
      if (p.v[2]) b.prio[me] += 3;
      break;
    case H_PHASE: if (p.v[2] && b.stepno == 0) { p.v[2] = 0; p.v[0] = 0; } break;
    case H_UP: if (n >= 6 && my_atk(b, me)) b.cx.up += 60; break;
    case H_KILL2: if (n >= 6) p.v[2] = 1; break;
  }
}
FX_WHILE(866, H_AFTER) { if (my_hit(b, me)) gain_shenyao(P(b, me), b.cx.crit ? a[0] : a[1]); }
FX_USE(756) { inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(860) { gain_shenyao(P(b, me), a[0]); }
FX_USE(865) { kill_fx(b, me, 865, {a[0]}); }
FX_ON(865, H_KILL) { gain_shenyao(P(b, me), t.a[0]); }
FX_USE(807) { const Pet& p = P(b, me); if (const i32 v = p.sm == 574 ? p.v[3] : glory_hurt(b, me); v > 0) fix_dmg(b, me, opp(me), v); }
FX_WHILE(862, H_POWER) {
  Pet& p = P(b, me); if (!my_atk(b, me) || p.sm != 574) return;
  b.cx.power = (i16)(b.cx.power + a[0] * p.v[0]);
  if (p.v[0] < 6) p.v[0] = 0;
}

// ═════════════════ 不灭·艾恩斯 782 ═════════════════
// p.v[0] 免死已用；p.w[0] 免死生效回合 w[1] 本回合受击焚烬
SOULMARK(782, hooks({H_LETHAL, H_ROUND_START, H_AFTER, H_BATTLE_END}), sm_782) {
  const int o = opp(me);
  switch (h) {
    case H_LETHAL:
      if (b.le.kind == K_KILL || b.le.kind == K_COST) break;
      if (p.w[0] == b.turn) b.le.keep = 1;
      else if (!p.v[0] && b.acting == o && b.cx.on) {
        p.v[0] = 1; p.w[0] = b.turn; b.le.keep = 1;
        clear_up(b, me, me); clear_up(b, me, o); dispel(b, me, me); dispel(b, me, o); inflict(b, me, o, S_BURN, 100, 2);
      }
      break;
    case H_ROUND_START: p.w[1] = p.hp > P(b, o).hp; break;
    case H_AFTER: if (p.w[1] && foe_atk(b, me) && b.cx.hit && inflict(b, me, o, S_ASH) != INF_OK) dispel(b, me, o); break;
    case H_BATTLE_END: if (p.hp > 0 && p.hp < P(b, o).hp) heal(b, me, (p.hpmax - p.hp) / 2); break;
  }
}
FX_USE(777) { if (clear_up(b, me, opp(me))) next_fx(b, me, X_FIRSTLV, a[0], {2}, 777); }

// ═════════════════ 苍月影 817 ═════════════════
SOULMARK(817, hooks({H_ROUND_START, H_PRIO, H_AFTER}), sm_817) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = !has_st(b, o, S_FREEZE); break;
    case H_PRIO: if (p.w[0]) b.prio[me] += 1; break;
    case H_AFTER:
      if (!my_use(b, me) || !b.cx.hit) break;
      if (inflict(b, me, o, S_FREEZE, 50) != INF_OK) dispel(b, me, o);
      if (b.cx.cat != ATTR && has_st(b, o, S_FREEZE)) pct_max(b, me, o, 1, 3);
      break;
  }
}
FX_WHILE(671, H_AFTER) { if (my_hit(b, me) && b.cx.dealt > 0 && any_st(b, opp(me))) heal(b, me, b.cx.dealt * a[0] / 100, true); }

// ═════════════════ 潘克多斯 1569 ═════════════════
SOULMARK(1569, hooks({H_ROUND_START, H_DEATH}), sm_1569) {   // 阵亡当时就挂上：总表写了“施加方在场精灵 0 血”时的特殊处理，说明阵亡当回合就结算一次
  const int o = opp(me);
  if (h == H_ROUND_START) {
    int ix[6] = {0, 1, 2, 3, 4, 5}; const int k = p.hp < P(b, o).hp ? 3 : 2;
    for (int i = 0; i < k; i++) { std::swap(ix[i], ix[i + rnd(b, 6 - i)]); boost(b, me, ix[i], 1); }
  } else if (&p == &P(b, me)) add_fx(b, o, X_GUIHUO, 5, -1, 0, {panel_val(b, me, ATK), 0});
}
FX_WHILE(132, H_POWER) { if (b.cx.atk == me && P(b, me).hp < P(b, opp(me)).hp) dbl_dmg(b); }
FX_WHILE(1570, H_PRE) {
  if (b.cx.atk != me) return;
  if (P(b, me).hp > P(b, opp(me)).hp && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pct_max(b, me, opp(me), 1, a[2]);
}
FX_USE(1780) {
  const int o = opp(me); Pet& p = P(b, me);
  if (p.hp > 0) lose_hp(b, me, p.hp, me, K_COST);
  true_dmg(b, me, o, P(b, o).hp / std::max<int>(1, a[0]));
  add_fx(b, me, X_PANK, -1, -1, TF_SIDE, {std::min<int>(a[4], P(b, o).hpmax / std::max<int>(1, a[1])), a[2], a[3]});
}

// ═════════════════ 斯布林蒂 1806 ═════════════════
// p.v[0] 本次攻击用了谁的未来链接（下标+1）
SOULMARK(1806, hooks({H_GAME_START, H_POWER, H_AFTER, H_LEAVE, H_DEFEATED}), sm_1806, hooks({H_GAME_START, H_POWER, H_AFTER, H_DEFEATED})) {
  Side& s = b.s[me]; const bool on = &p == &P(b, me);
  // 参与结算的是全部带链接的存活精灵（含挨打这只）里被克制系数最低的那只，扣的也是它的 1 级（术语表“未来链接”）；并列时算挨打这只
  auto who = [&] { int k = -1; float m = 1e9f; for (int j = 0; j < s.n; j++) { const int i = (s.act + j) % s.n; if (link_of(b, me, i) && alive(s.pet[i]) && type_mul(b.cx.type, s.pet[i].type) < m) { m = type_mul(b.cx.type, s.pet[i].type); k = i; } } return k; };
  switch (h) {
    case H_GAME_START: for (int i = 0; i < s.n; i++) if (&s.pet[i] != &p) mark_at(b, me, i, X_LINK, TF_KEEP | TF_MARK, {3}); break;
    case H_POWER: p.v[0] = 0; if (foe_atk(b, me) && link_of(b, me, s.act)) { const int k = who(); b.cx.eff = type_mul(b.cx.type, s.pet[k].type); p.v[0] = (i16)(k + 1); TR("    [%d] 未来链接：克制倍数按 %.3g", me, b.cx.eff); } break;
    case H_AFTER: {
      if (!p.v[0] || !foe_atk(b, me)) break;
      if (!b.cx.hit) { p.v[0] = 0; break; }                                         // 用过就清零：这一格会进观测
      { const int k = p.v[0] - 1; p.v[0] = 0; if (Timed* l = link_of(b, me, k); l && --l->a[0] <= 0) del_fx(b, me, *l); }
    } break;
    case H_LEAVE:
      if (on && p.hp > 0 && voluntary(b, me) && !bench_ally(b, me))
        add_fx(b, me, X_SYNC, -1, -1, TF_SIDE, {p.hpmax, p.hp, p.pp[0], p.pp[1], p.pp[2], p.pp[3], p.pp[4]});
      break;
    case H_DEFEATED:
      if (!on) { if (Timed* l = link_of(b, me, s.act)) del_fx(b, me, *l); break; }
      for (int i = 0; i < s.n; i++) if (Timed* l = link_of(b, me, i)) {
        const int n = l->a[0]; del_fx(b, me, *l); Pet& q = s.pet[i]; if (!alive(q) || q.hp <= 0) continue;
        heal_bench(b, me, i, 300 * n); for (int k = 0; k < 5; k++) if (q.sk[k]) q.pp[k] = (i8)std::min<int>(q.ppmax[k], q.pp[k] + n);
      }
      break;
  }
}
FX_USE(1754) { reshield(b, me, 1754, a[0]); add_fx(b, me, 1754, -1, -1, 0, {a[1], a[2]}); }
FX_ON(1754, H_SHIELD_LOST) { const int d = t.a[0], n = t.a[1]; del_fx(b, me, t); fix_dmg(b, me, opp(me), d); count_fx(b, me, X_1754D, n); }
FX_USE(1388) { add_cover(b, me, a[0]); add_fx(b, me, 1388, -1, -1, 0, {a[1]}); }
FX_ON(1388, H_COVER_LOST) {
  const int n = t.a[0]; del_fx(b, me, t);
  react_fx(b, me, X_SEAL_ATK_ROUND, n + 1, {}, 1388);   // 不论对手当回合出没出手，都是本回合和下回合（rpid 283442995313、283443752305、283445056481，2025-12-15）
}
FX_USE(2109) { count_fx(b, me, 2109, a[0]); }
FX_ON(2109, H_ST_TRY) {
  if (b.st.immune || b.st.reflect) return;
  b.st.immune = 1; use_cnt(b, me, t); dispel(b, me, opp(me)); clear_up(b, me, opp(me));
}
FX_USE(81) { next_fx(b, me, 81, a[0]); }
FX_ON(81, H_PRE) { if (my_atk(b, me)) b.cx.must_hit = 1; }
FX_USE(1192) { for (int i = 0; i < 6; i++) { const int v = P(b, me).stage[i]; if (v < 0) drop(b, me, opp(me), i, -v); } clear_down(b, me); }
FX_USE(1135) {
  if (!hp_below(b, me, 1, a[0])) return;
  const int got = heal(b, me, P(b, me).hpmax - P(b, me).hp); if (got > 0) fix_dmg(b, me, opp(me), got);
}
FX_WHILE(2110, H_POWER) {
  if (b.cx.atk != me) return;
  const Side& s = b.s[me]; int k = 0;
  for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i]) && s.pet[i].type == P(b, opp(me)).type) if (const Timed* l = link_of(b, me, i)) k += l->a[0];
  b.cx.eff += 0.5f * k;
}

// ═════════════════ 幻影蝶 128 ═════════════════
// p.v[0] 已首次登场 v[1] 首次登场回合 v[2] 免控已结束；p.w[0] 本次在场带免死
SOULMARK(128, hooks({H_APPEAR, H_ROUND_START, H_ST_TRY, H_LETHAL, H_USE_END}), sm_128) {
  const bool in = p.v[0] && b.turn <= p.v[1] + 1;
  switch (h) {
    case H_APPEAR: if (!p.v[0]) { p.v[0] = 1; p.v[1] = b.turn; p.w[0] = 1; } break;
    case H_ROUND_START: if (p.v[0] && !in) p.v[2] = 1; break;
    case H_ST_TRY: if (in || (p.v[0] && !p.v[2] && b.turn == p.v[1] + 2)) b.st.immune = 1; break;             // 闭环到第 3 回合的回合开始时，下场保留
    case H_LETHAL: if (in && p.w[0] && b.cx.on && b.acting == opp(me) && b.le.kind != K_KILL && b.le.kind != K_COST) b.le.keep = 1; break;
    case H_USE_END: if (in && b.cx.atk == opp(me)) cure(b, me, ((1ull << 17) - 1) & ~ST_ATTACH); break;                 // 0～16 号里的控制类、弱化类
  }
}
FX_USE(754) { Pet& p = P(b, me); if (p.hp > 0) lose_hp(b, me, p.hp, me, K_COST); add_fx(b, me, X_754_PEND, -1, -1, TF_SIDE, {a[0]}); }
FX_USE(755) {
  const int o = opp(me); Pet& p = P(b, me); const int x = p.hp, y = P(b, o).hp;
  if (x > y) { if (x > 1) lose_hp(b, me, x - 1, me, K_COST); fix_dmg(b, me, o, rnd(b, a[0], a[1])); }
  else if (x < y) {
    lose_hp(b, me, x, me, K_COST);
    if (fix_keep_one(b, me, o, rnd(b, a[2], a[3]))) inflict(b, me, o, a[4], 100, a[5] + 1);
  }
}

// ═════════════════ 星光·魔焰猩猩 1849 ═════════════════
SOULMARK(1849, hooks({H_GAME_START, H_APPEAR, H_AFTER}), sm_1849, hooks({H_GAME_START})) {
  const int o = opp(me);
  if (h == H_GAME_START) { p.st[ATK] = p.st[SPA] = std::max(p.st[ATK], p.st[SPA]); return; }
  if (h == H_APPEAR) { if (type_mul(p.type, P(b, o).type) > 1.f) add_fx(b, o, X_XINGHUO, 3, -1, 0, {1}); return; }
  if (!my_atk(b, me)) return;
  add_fx(b, o, X_XINGHUO, 3, -1, 0, {1});
  if (b.cx.cat == PHY) heal_frac(b, me, 1, 3); else pct_dmg(b, me, o, frac(b, me, 1, 3));   // 自身最大体力
}
FX_ON(4705, H_HEAL_IN, H_AFTER) {   // 星火之灼
  if (h == H_HEAL_IN) { if (b.hl_tgt == me) heal_less(b, 100); return; }
  if (!t.a[0] || !foe_atk(b, me) || b.cx.dealt <= 0) return;   // a0=1：由猩猩魂印挂上（测试里直接放的空标记不带伤害）
  const int d = b.cx.dealt, o = opp(me); pct_dmg(b, o, me, d / 2);
  if (has_type(b, o, TY_WATER)) { del_fx(b, me, t); true_dmg(b, o, me, d); }
}
FX_WHILE(1481, H_UP) { if (my_hit(b, me) && chance(b, has_down(b, opp(me)) ? a[0] * 2 : a[0])) dmg_up(b, 100); }
FX_USE(1105) { turns_fx(b, me, 1105, a[0], {a[1]}); }
FX_ON(1105, H_AFTER) { if (my_hit(b, me)) pct_dmg(b, me, opp(me), std::max(panel_val(b, me, ATK), panel_val(b, me, SPA)) * t.a[0] / 100); }
FX_USE(657) { if (clear_up(b, me, opp(me))) fix_dmg(b, me, opp(me), a[1]); }
FX_WHILE(2178, H_UP) { if (my_hit(b, me) && find_fx(b, opp(me), X_XINGFANG)) b.cx.up += a[0] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1); }
FX_WHILE(496, H_AFTER) { if (my_hit(b, me) && b.cx.crit) heal_frac(b, me, 1, 1); }
FX_USE(548) { if (clear_up(b, me, opp(me))) heal(b, me, a[0]); }
FX_USE(427) { turns_fx(b, me, 427, a[0], {a[1]}); }
FX_ON(427, H_AFTER) { if (my_hit(b, me) && b.cx.dealt > 0) { drop(b, me, opp(me), DEF, -t.a[0]); drop(b, me, opp(me), SPD, -t.a[0]); } }

// ═════════════════ 鬼神无双·吕布 1241 ═════════════════
// p.v[0] 横扫千军已触发；p.w[0] 回合开始时 1=满体力 2=未满
SOULMARK(1241, hooks({H_ROUND_START, H_ST_TRY, H_DROP_TRY, H_POWER, H_AFTER, H_BATTLE_END, H_TURN_END}), sm_1241, 0, hooks({H_AFTER})) {
  switch (h) {
    case H_ROUND_START: p.w[0] = full_hp(b, me) ? 1 : 2; break;
    case H_ST_TRY: if (p.w[0] == 1) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.w[0] == 1) b.deny = 1; break;
    case H_POWER: if (p.w[0] == 1 && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_AFTER: if (p.w[0] == 2 && my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt, true); break;   // 0 血也触发
    case H_BATTLE_END:
      if (!p.v[0] && p.hp > 0 && hp_below(b, me, 1, 3)) { p.v[0] = 1; cure(b, me); clear_down(b, me); add_fx(b, me, X_SURGE, -1, 3, 0); }
      break;
    case H_TURN_END: p.w[0] = 0; break;                                               // “当回合”到回合扣减点为止（cv28556964）
  }
}
FX_USE(1350) { if (reverse_down(b, me)) bind_next(b, me, X_SEAL_ATK_ROUND, a[0], {}, 1350); }
FX_WHILE(1356, H_AFTER) { if (my_hit(b, me) && b.cx.crit) pct_max(b, me, opp(me), 1, a[0]); }
FX_USE(1370) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[0]) != INF_OK) bind_fx(b, me, E_NO_SELF_HEAL, a[1]); }
FX_WHILE(606, H_POWER) { const int x = P(b, me).hp, y = P(b, opp(me)).hp; if (b.cx.atk == me && (a[0] ? x < y : x > y)) b.cx.power = (i16)(b.cx.power * 2); }

// ═════════════════ 佩洛瑟斯 1824 ═════════════════
// p.w[0] 免疫异常的回合
SOULMARK(1824, hooks({H_PRE, H_POWER, H_ST_TRY, H_AFTER}), sm_1824) {
  const int o = opp(me); const bool dragon = has_type(b, o, TY_DRAGON) || find_fx(b, o, X_KUIMU);
  switch (h) {
    case H_PRE: if (b.cx.atk == o && b.cx.cat == ATTR && dragon) p.w[0] = b.turn; break;
    case H_POWER: if (foe_atk(b, me) && dragon) b.cx.eff = b.cx.stab = 1.f; break;
    case H_ST_TRY: if (p.w[0] == b.turn) b.st.immune = 1; break;
    case H_AFTER: {
      if (!attack_skill(b) || (b.cx.atk != me && b.cx.def != me)) break;
      Timed* k = find_fx(b, o, X_KUIMU);
      if (!k) { mark_fx(b, o, X_KUIMU, TF_KEEP); drain_fix(b, me, 300); break; }
      del_fx(b, o, *k);
      if (!any_st(b, o)) { inflict(b, me, o, S_FEAR); break; }
      Pet& q = P(b, o); const u64 m = q.stmask & (~ST_ATTACH | bit(S_DILI)); if (!m) break;            // 附属类里只有砥砺会被转化（cv43171305 评论，作者答复 2025-09）
      cure(b, o, m); put_st(b, o, S_CURSE, rnd(b, b.cfg.st_min, b.cfg.st_max));
    } break;
  }
}
FX_USE(1068) { next_fx(b, me, 1068, a[0], {a[1]}); }
FX_ON(1068, H_LETHAL) { if (b.le.kind != K_KILL && b.le.kind != K_COST) b.le.keep = t.a[0]; }
FX_USE(1159) { if (steal_up(b, me, opp(me))) count_fx(b, me, E_IMM_ST_N, a[0]); }

// ═════════════════ 对神兵器肯扎特 1953 ═════════════════
// p.w[0] 本回合免异常免弱 w[1] 本回合闪避 w[2] 战斗阶段结束时消回合
SOULMARK(1953, hooks({H_ROUND_START, H_ST_TRY, H_DROP_TRY, H_UP, H_PRE, H_HIT, H_BATTLE_END}), sm_1953) {
  const int o = opp(me); const float mine = type_mul(p.type, P(b, o).type), theirs = type_mul(P(b, o).type, p.type);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = (mine > 1.f && theirs > 1.f) || (mine < 1.f && theirs < 1.f);
      p.w[1] = p.w[2] = 0;  // 先手阶段阵亡会跳过战斗阶段结束，未结算的消回合不能带到下一回合。
      break;
    case H_ST_TRY: if (p.w[0]) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.w[0]) b.deny = 1; break;
    case H_UP: if (my_atk(b, me) && theirs < 1.f && theirs > 0.f) b.cx.dmg = (i32)(b.cx.dmg / theirs); break;
    case H_PRE:
      if (!b.cx.on || b.cx.atk != o) break;
      if (drop(b, me, o, DEF, 1) + drop(b, me, o, SPEED, 1) > 0) add_fx(b, me, X_KENZ, 1, -1, TF_DELAY);
      else { p.w[1] = 1; p.w[2] = 1; }
      break;
    case H_HIT: if (p.w[1] && foe_atk(b, me)) b.cx.dodge = 1; break;
    case H_BATTLE_END:
      if (p.hp <= 0) break;
      if (p.w[2]) { p.w[2] = 0; if (dispel(b, me, o)) cure(b, me); }
      if (mine > 1.f) {
        for (int i = 0; i < 5; i++) if (pp_sub(b, o, i, 1)) pp_add(b, me, i, 1);
        heal_frac(b, me, 1, 3);
      }
      break;
  }
}
FX_WHILE(1076, H_PRIO) { if (!has_up(b, opp(me))) b.prio[me] += 2; }
FX_USE(923) { turns_fx(b, me, 923, a[0], {a[1]}); }
FX_ON(923, H_DMG_PRE) { if (b.cx.atk == me && acted_first(b, me)) drain_fix(b, me, t.a[0]); }
FX_USE(1228) { react_fx(b, me, 1228, a[0], {a[1]}); }
FX_ON(1228, H_AFTER) {
  if (!foe_atk(b, me)) return;
  if (!rand_st(b, me, t.a[0])) dispel(b, me, opp(me));
}
FX_WHILE(2220, H_POWER) { if (b.cx.atk == me) b.cx.atk_val = std::max(stat_val(b, me, ATK), stat_val(b, me, SPA)); }

// ═════════════════ 大威势明王 560 ═════════════════
SOULMARK(560, hooks({H_AFTER, H_DEFEATED2}), sm_560) {
  const int o = opp(me);
  if (h == H_AFTER) { if (foe_atk(b, me) && b.cx.dealt > 300) add_fx(b, me, X_HALF, 1, -1, TF_DELAY); return; }
  Pet& q = P(b, o); if (q.hp > 1 && !hp_guard(b, o)) q.hp = 1;
  dispel(b, me, o); reverse_up(b, me, o);
}
FX_USE(408) { react_fx(b, me, 408, a[0], {a[1]}); }
FX_ON(408, H_FLAT) { if (foe_atk(b, me)) b.cx.dmg = std::max(0, b.cx.dmg - t.a[0]); }
FX_WHILE(986, H_UP) { if (my_hit(b, me) && acted_first(b, me)) dmg_up(b, a[0]); }
FX_USE(660) { if (clear_up(b, me, opp(me))) heal_frac(b, me, a[1], 100); }

// ═════════════════ 阿尔蒂克 694 ═════════════════
// p.v[0] 登场控触发次数 v[1] 累计增伤%；p.w[0] 下 1 次伤害提高 100%
SOULMARK(694, hooks({H_APPEAR, H_AFTER, H_UP, H_BATTLE_END}), sm_694) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR:
      if (p.v[0] >= 2) break;
      p.v[0]++; plain(bind_fx(b, me, E_SEAL_ATTR_T, 1, {}, 694)); plain(bind_next(b, me, X_SEAL_ATK_ROUND, 1, {}, 694));
      break;
    case H_AFTER:
      if (my_atk(b, me)) { if (p.w[0] && b.cx.hit) p.w[0] = 0; }
      else if (b.cx.on && b.cx.atk == o && p.fresh == 2) {
        if (b.cx.cat != ATTR) p.w[0] = 1;
        else { const int v = frac(b, o, 1, 3); pct_dmg(b, me, o, v); heal(b, me, v); }
      }
      break;
    case H_UP:
      if (!my_atk(b, me)) break;
      if (p.w[0]) dmg_up(b, 100);
      b.cx.up += p.v[1];
      break;
    case H_BATTLE_END: p.v[1] = (i16)std::min(150, p.v[1] + 30); break;
  }
}
FX_USE(988) { if (clear_up(b, me, opp(me))) bind_next(b, me, X_FOE_ALL_INV, a[0]); }
FX_USE(850) { react_fx(b, me, 850, a[0], {a[1]}); }
FX_ON(850, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0 && chance(b, t.a[0])) block_dmg(b); }
FX_USE(979) { if (dispel(b, me, opp(me))) next_fx(b, me, BK_PRIO, a[0], {a[1]}, 979); }

// ═════════════════ 堕落泰坦 841 ═════════════════
// p.v[0] 首次登场回合；p.w[0] 弹控未触发 w[1] 弹控生效的回合
SOULMARK(841, hooks({H_APPEAR, H_ROUND_START, H_USE_END, H_ST_TRY, H_BATTLE_END}), sm_841, 0, hooks({H_USE_END})) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: if (!p.v[0]) p.v[0] = b.turn; break;
    case H_USE_END:
      if (b.cx.atk != o || p.hp > 0 || p.dead || !p.v[0] || b.turn > p.v[0] + 1) break;
      p.hp = p.hpmax; TR("    [%d] 重置体力值 %d", me, p.hp);
      seal_atk(b, o, 1); dispel(b, me, o); clear_up(b, me, o);
      break;
    case H_ROUND_START: p.w[1] = b.turn; break;
    case H_ST_TRY: if (p.w[1] != b.turn || b.ticked || b.st.immune || b.st.reflect) break;                      // 范围：回合开始直至回合扣减点
      if (b.st.pct > 100) { p.w[0] = 1; break; }                          // 反弹回来的不能再弹，按未触发算（rpid 274417682849）
      if (chance(b, carries(p, 2190) ? 100 : 50)) b.st.reflect = 1; else p.w[0] = 1; break;      // 带神暮（2190[9]）时概率提升至 100%
    case H_BATTLE_END: if (p.w[0]) { p.w[0] = 0; drop_all(b, me, o, 1); } break;
  }
}
FX_USE(1017) { const int v = b.s[me].shield; if (v > 0) { clear_shield(b, me); fix_dmg(b, me, opp(me), v); } }

// ═════════════════ 圣霆雷伊 718 ═════════════════
// p.v[0] 已回满触发；p.w[0] 本回合对手提升项数 w[1] 本回合先制+1并麻痹
SOULMARK(718, hooks({H_ROUND_START, H_PRIO, H_AFTER, H_BATTLE_END}), sm_718) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: p.w[0] = (i16)up_kinds(b, o); p.w[1] = !p.w[0]; break;
    case H_PRIO: if (p.w[1] && is_attack(chosen(b, me))) b.prio[me] += 1; break;
    case H_AFTER:
      if (!my_hit(b, me)) break;
      if (p.w[0]) fix_dmg(b, me, o, 65 * p.w[0]);
      if (p.w[1] && P(b, o).hp > 0) inflict(b, me, o, S_PARA, (int)P(b, o).hp * 100 / P(b, o).hpmax);
      break;
    case H_BATTLE_END:
      if (p.v[0] || p.hp <= 0 || p.hp >= P(b, o).hp || !hp_below(b, me, 1, 3)) break;
      p.v[0] = 1; heal_frac(b, me, 1, 1); clear_down(b, me); cure(b, me); dispel(b, me, o); clear_shield(b, o);
      add_fx(b, me, X_SURGE, -1, 3, TF_KEEP);
      break;
  }
}
FX_USE(982) { inflict(b, me, opp(me), a[1], a[0] + a[2] * up_kinds(b, me)); }
FX_USE(695) { react_fx(b, me, 695, a[0], {a[1]}); }
FX_ON(695, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid && chance(b, t.a[0])) invalid_skill(b); }
FX_USE(429) {
  const Timed* t = find_fx(b, me, X_429C); const int k = t && t->a[1] == b.turn - 1 ? t->a[0] : 0;
  add_fx(b, me, X_429C, -1, -1, TF_MARK, {std::min(10, k + 1), b.turn});
  fix_dmg(b, me, opp(me), std::min<int>(a[2], a[0] + a[1] * k));
}
FX_USE(1136) { if (hp_above(b, me, 1, a[0])) pct_dmg(b, me, opp(me), P(b, me).hp / std::max<int>(1, a[1])); }
FX_USE(669) { kill_fx(b, me, 669); }
FX_ON(669, H_KILL) { next_fx(b, me, X_ATK_PRIO, 1, {1}, 669); }

// ═════════════════ 暴乱·格劳瑞 1253 ═════════════════
// p.v[0] 已打过首次攻击 p.w[0] 本次登场首次攻击未打 w[1] 回合开始体力 1=高于半 2=低于半 w[2] 本次攻击触发雷电附加
SOULMARK(1253, hooks({H_APPEAR, H_ROUND_START, H_POWER, H_UP, H_AFTER}), sm_1253) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = 1; break;
    case H_ROUND_START: p.w[1] = hp_above(b, me, 1, 2) ? 1 : hp_below(b, me, 1, 2) ? 2 : 0; break;
    case H_POWER:
      p.w[2] = 0; if (!my_atk(b, me) || !p.w[0]) break;
      p.w[0] = 0;
      if (!p.v[0] || chance(b, 50)) { b.cx.must_crit = 1; p.w[2] = 1; }
      p.v[0] = 1;
      break;
    case H_UP: if (p.w[1] == 1 && my_atk(b, me)) b.cx.up += acted_first(b, me) ? 100 : 50; break;
    case H_AFTER:
      if (!my_hit(b, me)) break;
      if (p.w[2]) { p.w[2] = 0; if (b.cx.dealt > 0) pct_dmg(b, me, o, b.cx.dealt / 2); }
      if (p.w[1] == 2) pct_dmg(b, me, o, (p.hpmax - p.hp) * (acted_first(b, me) ? 100 : 50) / 100);
      break;
  }
}
FX_USE(1310) { if (steal_up(b, me, opp(me))) next_fx(b, me, X_FIRSTLV, a[0], {2}, 1310); }
FX_WHILE(1252, H_UP) {
  if (!my_hit(b, me)) return;
  if (hp_below(b, me, 1, a[2])) dmg_up(b, (a[3] - 1) * 100); else if (hp_below(b, me, 1, a[0])) dmg_up(b, (a[1] - 1) * 100);
}
FX_WHILE(1539, H_AFTER) { if (my_hit(b, me) && b.cx.dealt > a[0] && inflict(b, me, opp(me), a[2], a[1]) != INF_OK) dispel(b, me, opp(me)); }
FX_USE(1224) { if (dispel(b, me, opp(me))) next_fx(b, me, 58, a[0], {}, 1224); }
FX_USE(963) { if (has_up(b, me)) drain_pct(b, me, 1, a[0]); }
}  // namespace seer
