// 第2批 A：天启帝君、圣光格劳瑞、乔列尼德、空元行者、伽玛星魂、芳馨·茉蕊儿、圣光灵神SP、启灵元神、讳迹·米修莉、妙时天女、冰魄·柯尔德、梅赫维特。
// 自定义编号 4400～4499（觉醒魂印在文件末尾）。近似和未做到的内容见 docs/近似/a2.md。
#include "seer.h"
#include "hero_vow.h"
namespace seer {
namespace {
enum : int {
  X_PRIO_TURN = 4400,   // 当回合先制 +a0（帝君之援）
  X_UP_NEXT = 4401,     // 格劳瑞：下回合攻击伤害提升（a0=回合号, a1=百分比）
  X_FOE_NOACT = 4402,   // 2602：对手无法行动
  X_ATKPRIO = 4403,     // 2444：攻击技能先制
  X_FOECUT = 4404,      // 1886：对手攻击伤害额外减少
  X_DISPWATCH = 4405,   // 1886 的监视器（不可被消除，记录回合）
  X_NOHEAL = 4406,      // 2093：对手无法恢复体力
  X_ATKFEAR = 4407,     // 1035：下 n 回合攻击使对手害怕
  X_CUT40 = 4408,       // 卌铭文：对手下次攻击伤害 -40%
  X_TURN_IMM = 4409,    // 当回合免疫异常
  X_BLOCK_NONCRIT = 4410, // 1784 给出的次数挡伤
  X_CHARM = 4411,       // 茉蕊儿：下只精灵出战获得护盾护罩
  X_SEAL_ATK_T = 4412,  // n 回合内对手攻击技能无效
  X_ENTER_ST = 4413,    // 对方下只精灵出战时附加异常 a0
  X_SHENYIN = 4414,     // 神印（挂在对手精灵上, a0=层数, a1=待结算）
  X_BANISH = 4415,      // 神秘结界放逐名单（对手己方, a0=位掩码）
  X_RUMEI = 4416,       // 入魅（挂在对手精灵上）
  X_RUMEI_NEXT = 4417,  // 对手下只出战精灵获得入魅
  X_MUSTHIT = 4418,     // 下回合必定命中
  X_DBL = 4419,         // 817：下回合对手受到的攻击伤害翻倍
  X_1882 = 4420,        // 下只出战精灵获得抵挡与砥砺
  X_BLOCK_N = 4421,     // 抵挡下 n 次对手攻击
  X_KEEP1 = 4422,       // 下 1 次致死保留 1 点
  X_HEALCUT = 4423,     // 2410：对手当回合恢复 -99%
  X_CAP200 = 4424,      // 柯尔德：下 1 次受到攻击伤害不超过 200
  X_SIDE_SEAL_ATTR = 4425, // 1479：牺牲后仍生效的封属
  X_BAO = 4426,         // 曝
  X_YUHUI = 4427,       // 余晖：下只精灵出战时给 1 回合反弹
  X_REFLECT_T = 4428,   // 回合类：免疫并反弹异常
  X_CUT_T = 4429,       // 回合类：受攻击伤害 -a0%
  X_IMM_ATK_T = 4430,   // 回合类：免疫对手攻击
  X_SHIELDUP = 4431,    // 2383：下次攻击提升
  X_RES_NEXT = 4432,    // 2379：被击败后下只精灵抗性提升（a1=已被击败）
  // 觉醒魂印
  X_RONGGUANG = 4440,   // 荣光之裁（挂在对手精灵上, a0=层数）
  X_PRIO0 = 4441,       // 2121：下回合攻击技能先制无法高于 0
  X_UP_ONCE = 4442,     // 下次攻击伤害提升 a0%
  X_HUANGGU = 4443,     // 荒古之慑（挂在对手精灵上, a0=层数）
  X_HUANGGU_NEXT = 4444,// 荒古之慑：下只出战精灵受伤
  X_BLESS_WAIT = 4445,  // 芳馨之祝：等下只精灵出战
  X_BLESS = 4446,       // 芳馨之祝（a0=临时体力上限仍在）
  X_SUSHUANG = 4447,    // 肃霜之禁（对手一方, a0=点数）
  X_FOEACT = 4448,      // 2005：对手行动后获得逆命之威
  X_UPLOST_DRAIN = 4449, // 1109：本回合提升被消除过，回合扣减后吸取（0 血也触发，内核 fire1 放行）
};

// ───── 小工具 ─────
int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
constexpr int TY_LIGHT = 12, TY_CI_DRAGON = 120, TY_ANCIENT_LIGHT = 130, TY_CHAOS = 222, TY_GOD = 223;
inline bool sm_is(B& b, int me, int sm) { return P(b, me).sm == sm; }
inline bool on_field(B& b, int me, const Pet& p) { return &p == &P(b, me); }
int rand_bench(B& b, int side) {                                                   // side 方随机一只场下存活精灵，没有返回 -1
  Side& s = b.s[side]; int l[6], n = 0; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i]) && s.pet[i].hp > 0) l[n++] = i;
  return n ? l[rnd(b, n)] : -1;
}
void bench_heal_all(B& b, int me, int amt) { for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, amt); }
void bench_hurt_all(B& b, int me, int amt, int floor) { Side& s = b.s[opp(me)]; for (int i = 0; i < s.n; i++) if (i != s.act) bench_hurt(b, me, opp(me), i, amt, floor); }
// “不受 PP 限制”只对指定技能位：开放 mk_free 后把其余 PP 为 0 的技能封掉
void free_slots(B& b, int me, Pet& p, int slots) {
  b.mk_free[me] = 1; for (int i = 0; i < 5; i++) if (!(slots >> i & 1) && p.pp[i] <= 0) b.mk_seal[me] |= (u8)(1 << i);
}
// 探测 me 当前是否处于某种免疫效果中：复制局面后试触发，再整体还原（B 全平坦，可直接复制）
enum { PROBE_ST, PROBE_DROP, PROBE_PCT, PROBE_FIX };
bool immune_probe(B& b, int me, int kind) {
  const B save = b; bool r = false;
  if (kind == PROBE_ST) { b.st = {(i8)opp(me), (i8)me, (i8)S_TIRED, 2, 100, 0, 0}; fire1(b, H_ST_TRY, me); r = b.st.immune || b.st.reflect; }
  else if (kind == PROBE_DROP) { b.deny = 0; fire1(b, H_DROP_TRY, me); r = b.deny; }
  else { b.pk = {(i8)opp(me), (i8)me, (u8)(kind == PROBE_PCT ? K_PCT : K_FIX), 0, 0, 100, 0, 0, 0}; fire1(b, H_PINK_IMM, me); r = b.pk.immune || b.pk.reflect; }
  b = save; return r;
}
}  // namespace

// ═════════════════ 通用：本批多处使用的标记 ═════════════════
FX_ON(4400, H_PRIO) { b.prio[me] += t.a[0]; }
FX_ON(4409, H_ST_TRY) { b.st.immune = 1; }
FX_ON(4421, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { block_dmg(b); use_cnt(b, me, t); } }
FX_ON(4422, H_LETHAL) { if (b.le.kind != K_COST && b.le.kind != K_KILL && !b.le.keep) { b.le.keep = 1; use_cnt(b, me, t); } }
FX_ON(4429, H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }
FX_ON(4430, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) imm_attack(b); }
FX_ON(4428, H_ST_TRY) { b.st.reflect = 1; }
FX_ON(4413, H_ENTER) { const int st = t.a[0]; del_fx(b, me, t); inflict(b, opp(me), me, st); }   // 持有者=被附加方
FX_ON(4412, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) invalid_skill(b); }

// ═════════════════ 天启帝君 ═════════════════
// p.v: 0 已登场次数 1 下次登场罚/赐不削弱
SOULMARK(849, hooks({H_APPEAR, H_PINK_IMM, H_ST_TRY, H_UP, H_DOWN, H_AFTER, H_DISPEL_TRY, H_HEAL_IN, H_DEFEATED, H_KILL}), sm_849, hooks({H_APPEAR}), hooks({H_APPEAR})) {   // 帝君之援：帝君阵亡后仍在背包，先制照给（作者回答 opus/1209595878709395459#reply311425608977，2026-08-23）
  const int o = opp(me); const bool on = on_field(b, me, p);
  if (h == H_APPEAR) {
    if (!on) {                                                               // 帝君之援（背包内）
      if (full_hp(b, me) && P(b, me).hp > 0 && !bench_ally(b, me)) add_fx(b, me, X_PRIO_TURN, 1, -1, 0, {1});
      return;
    }
    if (full_hp(b, me)) add_fx(b, me, X_PRIO_TURN, 1, -1, 0, {1});
    const int den = (p.v[0] == 0 || p.v[1]) ? 3 : 9; p.v[0]++; p.v[1] = 0;
    Side& q = b.s[o]; for (int i = 0; i < q.n; i++) if (i != q.act && alive(q.pet[i])) bench_hurt(b, me, o, i, q.pet[i].hpmax / den, 1);
    Side& s = b.s[me]; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) heal_bench(b, me, i, s.pet[i].hpmax / den);
    return;
  }
  if (!on) return;
  switch (h) {
    case H_PINK_IMM: b.pk.immune = 1; break;                                 // 帝君之御
    case H_ST_TRY: b.st.immune = 1; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 10 * n_dead(b, me); break;       // 帝君之阵
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 10 * n_dead(b, me); break;
    case H_AFTER:
      if (b.cx.atk == me) { const int n = n_alive(b, o) - (P(b, o).hp > 0); if (n > 0) { const int v = heal(b, me, frac(b, me, n, 10)); if (v > 0) pct_dmg(b, me, o, v); }   /* 按实际恢复的量：满体力时没有附加伤害（ 第 3 局第 3、4 步） */ }
      break;
    case H_DISPEL_TRY: if (n_alive(b, me) == 1) b.deny = 1; break;            // 帝君之威
    case H_HEAL_IN: if (b.hl_tgt == o && b.acting == o && b.cx.on && n_alive(b, o) == 1) b.heal_block = 1; break;
    case H_DEFEATED: if (hero_roll(b, p, 30)) { const int i = rand_bench(b, o); if (i >= 0) bench_hurt(b, me, o, i, 30000, 0); } break;   // 帝君之殒
    case H_KILL: break;
  }
}
FX_USE(1298) { if (clear_up(b, me, opp(me))) { const int i = rand_bench(b, opp(me)); if (i >= 0) bench_hurt(b, me, opp(me), i, b.s[opp(me)].pet[i].hpmax / 4, 1); } }
FX_USE(1299) { add_fx(b, me, 1299, 3, -1, TF_ROUND); }                                       // 后出手不延长（图标实战 7 次，2 局）；同一招的 1300 照样延长
FX_ON(1299, H_AFTER) {
  if (b.cx.atk != opp(me)) return;
  if (b.cx.cat == ATTR) bench_heal_all(b, me, 100);
  else if (b.cx.dealt < 300) bench_hurt_all(b, me, 100, 1);
}
FX_USE(1300) { react_fx(b, me, 1300, a[0], {a[1], a[2], a[3]}); }
FX_ON(1300, H_DOWN, H_AFTER) {
  if (!foe_atk(b, me)) return;
  if (h == H_DOWN) { b.cx.down += t.a[0]; return; }
  if (!b.cx.hit) return;
  const int need = t.a[1], k = t.a[2];
  if (!(b.cx.dealt > need && rand_st(b, me, k))) dispel(b, me, opp(me));
}
FX_USE(1302) { if (chance(b, a[1])) boost_all(b, me, a[0] * 2); else { boost_all(b, me, a[0]); steal_up(b, me, opp(me)); } }
FX_USE(1305) { heal(b, me, a[0] * n_alive(b, me)); fix_dmg(b, me, opp(me), a[1] * n_dead(b, me)); }
FX_WHILE(1306, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt < 350) bench_hurt_all(b, me, 100, 1); }
FX_USE(1307) { kill_fx(b, me, 1307, {a[0]}); }
FX_ON(1307, H_NOT_KILL) { bench_heal_all(b, me, t.a[0]); }
FX_USE(1308) { kill_fx(b, me, 1308); }
FX_ON(1308, H_KILL) { if (sm_is(b, me, 849)) P(b, me).v[1] = 1; }

// ═════════════════ 圣光格劳瑞 ═════════════════
// p.v: 0 召唤次数；p.w: 0 神圣雷电待发
SOULMARK(1260, hooks({H_APPEAR, H_PRE, H_ONHIT, H_AFTER, H_BATTLE_END}), sm_1260) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = 1; p.v[0]++; break;
    case H_PRE: if (p.w[0] && my_atk(b, me)) b.cx.ign_imm = 1; break;
    case H_ONHIT: if (p.w[0] && my_atk(b, me)) { p.w[0] = 0; inflict(b, me, o, S_PARA, p.v[0] <= 1 ? 100 : 50); } break;
    case H_BATTLE_END:
      if (hp_below(b, me, 1, 2)) { if (inflict(b, me, o, S_PARA) != INF_OK) dispel(b, me, o); }
      else if (hp_above(b, me, 1, 2)) add_fx(b, me, X_UP_NEXT, 2, -1, 0, {b.turn + 1, rnd(b, 50, 100)});
      break;
  }
}
FX_ON(4401, H_UP) { if (b.turn == t.a[0] && my_atk(b, me)) b.cx.up += t.a[1]; }
FX_USE(868) { if (clear_up(b, me, opp(me))) next_fx(b, me, BK_FOE_PRIO, 1, {a[0]}, 868); }
FX_USE(835) { if (reverse_down(b, me)) heal_frac(b, me, 1, 1); }
FX_USE(968) { inflict(b, me, opp(me), a[1], a[0] * (acted_first(b, me) ? 2 : 1)); }
FX_USE(1551) {
  const bool self = chance(b, a[0]), foe = chance(b, a[1]);
  if (self) lose_hp(b, me, P(b, me).hp, me, K_COST);                         // “消耗全部体力”可致死，不经免死
  if (foe) lose_hp(b, opp(me), P(b, opp(me)).hp, me, K_COST);
  if (self) for (int i = 0; i < 5; i++) pp_zero(b, me, opp(me), i);
  if (foe) for (int i = 0; i < 5; i++) pp_zero(b, me, me, i);
  if (!self && !foe) heal_frac(b, me, 1, 1);
}
FX_WHILE(967, H_AFTER) { if (b.cx.atk == me && fx_ok(b)) pct_dmg(b, me, opp(me), (panel_val(b, opp(me), DEF) + panel_val(b, opp(me), SPD)) * a[0] / 100); }
FX_USE(910) { kill_fx(b, me, 910, {a[0]}); }
FX_ON(910, H_KILL) { react_fx(b, me, E_SEAL_ATTR_T, t.a[0]); }

// ═════════════════ 乔列尼德 ═════════════════
// p.w: 0 上次使用的技能位+1 1 阵亡带来的增伤百分比 2 剩余减伤次数 3 下次攻击强化 4 当回合先制 6 登场收益已结算
SOULMARK(832, hooks({H_PRE, H_ROUND_START, H_PRIO, H_UP, H_DOWN, H_AFTER, H_ONHIT, H_POWER}), sm_832) {
  const int o = opp(me);
  switch (h) {
    case H_PRE: {                                          // 登场收益实际在双方任意一方首次使用技能时才获得（opus1092043972454383635）
      if (p.w[6] || p.hp <= 0) break;
      p.w[6] = 1; const int sh = std::min(600, 100 * n_alive(b, me)), up = 10 * n_dead(b, me, true);
      add_shield(b, me, sh); p.w[1] = (i16)up; p.w[2] = sh < 300 ? 2 : 0; p.w[3] = up < 30;
    } break;
    case H_ROUND_START:
      p.w[4] = 0;
      if (b.s[me].chose && p.w[0]) {
        if (b.s[me].arg + 1 == p.w[0]) p.w[4] = 1;
        else { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }   // 实际恢复量类月亮（opus936805394643157064）
      }
      break;
    case H_PRIO: if (p.w[4]) b.prio[me] += 1; break;
    case H_ONHIT: if (p.w[3] && my_atk(b, me)) dispel(b, me, o); break;
    case H_POWER: if (p.w[3] && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += p.w[1]; break;
    case H_DOWN: if (p.w[2] > 0 && foe_atk(b, me)) b.cx.down += 50; break;
    case H_AFTER:
      if (b.cx.atk == me) { if (b.cx.slot >= 0) p.w[0] = (i16)(b.cx.slot + 1); if (b.cx.cat != ATTR) p.w[3] = 0; }
      else if (p.w[2] > 0) p.w[2]--;                       // 对手的属性技能也消耗次数
      break;
  }
}
FX_USE(1289) { bool ok = false; for (int i = 0; i < 6; i++) { const int v = P(b, me).stage[i]; if (v < 0) ok |= drop(b, me, opp(me), i, -v * 2) > 0; } clear_down(b, me); if (ok) seal_any(b, opp(me), a[0]); }
FX_USE(1290) { const bool low = hp_below(b, me, 1, a[1]); const int got = heal_frac(b, me, 1, a[0]); if (low && got > 0) fix_dmg(b, me, opp(me), got); }
FX_USE(959) { if (dispel(b, me, opp(me))) boost_all(b, me, a[0]); }
FX_WHILE(1291, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt > a[0] && chance(b, a[1])) rand_st(b, me, a[2]); }
FX_USE(582) { kill_fx(b, me, 582, {a[0]}); }
FX_ON(582, H_NOT_KILL) { next_fx(b, me, 58, t.a[0]); }
FX_USE(672) { kill_fx(b, me, 672); }
FX_ON(672, H_KILL) { heal_frac(b, me, 1, 1); }

// ═════════════════ 空元行者 ═════════════════
// p.v: 0 空妄诗章数 2 空元之渎已触发 3 烙的“下次击败恢复” 4 卪铭文层数 5 渎触发的回合号
// p.w: 0 本次技能的结果：0 生效 1 未命中或被盔、闪避挡下 2 被封，或命中但效果失效 1 本回合出手技能位+1
static void poem_add(Pet& p, int n) { p.v[0] = (i16)std::clamp(p.v[0] + n, 0, 12); }
static bool sk_has(const SkillDef& d, int eid) { for (int i = 0; i < d.ne; i++) if (EU[d.e0 + i].eid == eid) return true; return false; }
static void poem_act(B& b, int me, Pet& p) {                                      // 行动结束后的空元之诗额外行动
  Side& s = b.s[me]; const int o = opp(me);
  if (!s.chose || !s.acted || p.hp <= 0 || P(b, o).hp <= 0) return;
  const int slot = s.arg; const SkillDef& d = SK[p.sk[slot]];
  int eid = 0; for (int e = 2086; e <= 2090; e++) if (sk_has(d, e)) eid = e;
  if (!eid) return;
  bool cond = false;
  switch (eid) {
    case 2086: cond = p.w[0] == 1; break;                  // 未命中、被次数盔或闪避挡下才算；被封属性、封攻击、封技能、封效果都不补偿（opus881360154234191936）
    case 2087: cond = !p.w[0] && is_ctrl(b, o); break;     // 其余都要求所选技能的效果生效（官方描述；opus881360154234191936）
    case 2088: cond = !p.w[0]; break;                      // 描述写“若对手处于回合类效果”，实战 7 次全部触发，其中 3 次对手身上没有（、，最后一次对手刚换上场）
    case 2089: cond = !p.w[0] && acted_first(b, me); break;
    case 2090: cond = !p.w[0]; break;
  }
  if (!cond) return;
  if (!p.v[2]) { if (p.v[0] <= 0) return; p.v[0]--; }
  TR("    [%d] 空元之诗 %d（剩余诗章 %d）", me, eid, p.v[0]);
  const int ty = tix(TY_CI_DRAGON);
  switch (eid) {
    case 2086: { const int a = dispel(b, me, o), c = clear_up(b, me, o); if (a || c) inflict(b, me, o, S_CURSE); } break;
    case 2087: add_fx(b, me, E_IMM_ST_SIDE, -1, 2, TF_SIDE); break;
    case 2088: {
      int k = 0; const Pet& q = P(b, o); for (int i = 0; i < 5; i++) k += q.sk[i] && q.pp[i] < q.ppmax[i];
      if (k) typed_dmg(b, me, o, 50 * k, ty);
      bind_next(b, me, BK_NO_SWITCH, 1, {}, 2088);
    } break;
    case 2089: if (p.pp[slot] > 0) typed_dmg(b, me, o, 50 * p.pp[slot], ty); p.v[3] = 1; break;
    case 2090: {
      const int mine = p.hpmax, foe = P(b, o).hpmax; int v = std::abs(mine - foe) / 2; if (mine < foe) v *= 2;
      if (v > 0) typed_dmg(b, me, o, v, ty);
      if (mine > foe) { const int n = pp_sub(b, o, 4, 99); if (n > 0) pp_add(b, me, slot, n); }                  // 行动中吸取 PP 默认加给正在用的技能（术语表 464）
    } break;
  }
}
SOULMARK(1791, hooks({H_ROUND_START, H_PRIO, H_PRE, H_MASK, H_ONHIT, H_AFTER, H_USE_END, H_ACT_END, H_KILL, H_KILL2, H_UP, H_DOWN, H_LETHAL, H_ST_TRY, H_TURN_END, H_BATTLE_END, H_ENTER}),
         sm_1791, hooks({H_ROUND_START, H_TURN_END, H_BATTLE_END, H_ENTER})) {
  const int o = opp(me); const bool on = on_field(b, me, p); Side& s = b.s[me];
  // 空元之录：阵亡的场下精灵消逝转化为诗章。己方死亡换人后立刻结算，不等下一回合开始（ 第 34/39 步、）；对手换人时不结算
  if (h == H_ROUND_START || h == H_TURN_END || h == H_BATTLE_END || h == H_ENTER) {
    for (int sd = 0; sd < 2; sd++) for (int i = 0; i < b.s[sd].n; i++) {
      Pet& q = b.s[sd].pet[i]; if (i == b.s[sd].act || !q.dead || q.gone) continue;
      vanish(b, sd, i); poem_add(p, 1);
      const int g = std::min(q.hpmax / 10, p.hpmax / 10);
      p.hpmax0 = (i16)(p.hpmax0 + g);                                         // 永久增加：内核下场时会把上限压回 hpmax0，须一并改
      if (on) add_hpmax(b, me, g); else p.hpmax = (i16)(p.hpmax + g);   // 只加上限，不加当前体力（2026-12-28 实战录像）
      TR("    [%d] 空元之录：消逝一只阵亡精灵，诗章 %d，体力上限 +%d", me, p.v[0], g);
    }
  }
  if (!on) return;
  const bool mine = b.cx.atk == me && b.cx.on;
  switch (h) {
    case H_ROUND_START: p.w[0] = p.w[1] = 0; if (s.chose && s.arg == 2) cure(b, me); break;   // 乂
    case H_PRIO: if (s.chose && s.arg == 0) b.prio[me] += 1; break;            // 仐
    case H_PRE: if (mine && b.cx.slot == 0) { b.ign_up[o] = 63; b.ign_dn[me] = 63; } break;
    case H_MASK: if (b.ev == me) free_slots(b, me, p, 1 << 1); break;          // 叵
    case H_ONHIT: if (mine && b.cx.slot == 1) { const int n = pp_sub_all(b, o, 1); if (n > 0) pp_add(b, me, 1, n); } break;   // 扣掉的总数回给带叵的技能，早于自然扣除
    case H_AFTER: if (mine) { p.w[0] = !b.cx.hit ? (b.cx.invalid && !b.cx.helm ? 2 : 1) : fx_ok(b) ? 0 : 2; p.w[1] = (i16)(b.cx.slot + 1); } break;
    case H_USE_END:
      if (mine && b.cx.slot == 3) { drain_pct(b, me, 40, 100); count_fx(b, me, X_CUT40, 1); }   // 卌
      break;
    case H_ACT_END: if (b.acting == me) poem_act(b, me, p); break;
    case H_KILL2: if (p.w[1] == 5) { add_hpmax(b, me, -(p.hpmax / 5)); if (p.v[4] < 9) p.v[4]++; } break;   // 卪
    case H_KILL:
      if (p.v[3]) { p.v[3] = 0; heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); }
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 10 * p.v[4]; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 10 * p.v[4]; break;
    case H_LETHAL:                                         // 描述是“首次死亡时”，秒杀也触发；只有消耗体力能穿
      if (b.le.kind == K_COST) break;
      if (!p.v[2]) { p.v[2] = 1; p.v[0] = 0; p.v[5] = b.turn; cure(b, me); add_fx(b, me, X_TURN_IMM, 1, -1, 0); b.le.keep = 1; }
      else if (p.v[5] == b.turn) b.le.keep = 1;
      break;
    case H_TURN_END: if (p.v[2]) add_hpmax(b, me, -200); break;
    default: break;
  }
}
FX_ON(4408, H_DOWN, H_AFTER) { if (foe_atk(b, me)) { if (h == H_DOWN) b.cx.down += 40; else use_cnt(b, me, t); } }
NOOP(2086) NOOP(2087) NOOP(2088) NOOP(2089) NOOP(2090)                             // 空元之诗：由魂印在行动结束后执行
FX_USE(872) { if (steal_up(b, me, opp(me))) react_fx(b, me, E_SEAL_ATTR_T, a[0]); }
FX_USE(1035) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) next_fx(b, me, X_ATKFEAR, a[2], {a[3], a[4]}); }
FX_ON(4407, H_ONHIT) { if (my_atk(b, me)) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(2099) { react_fx(b, me, 2099, a[0], {a[1]}); }
FX_ON(2099, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) heal_hit(b, me, frac(b, me, 1, t.a[0])); }
FX_USE(2092) {
  Pet& p = P(b, me); const bool own = sm_is(b, me, 1791), had = own && p.v[0] > 0;
  boost_all(b, me, had ? a[0] * 2 : a[0]);
  if (!own) return;
  if (p.v[0] < b.prio[me]) p.v[0] = (i16)std::min<int>(12, b.prio[me]);
  if (!had) poem_add(p, a[1]);
}
FX_USE(2093) { turns_fx(b, me, 2093, a[0], {a[1], a[2], a[3]}); }
FX_ON(2093, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const int hp0 = P(b, opp(me)).hp, n = t.a[0], low = t.a[1], k = t.a[2];
  drain_pct(b, me, hp_below(b, me, 1, low) ? 2 : 1, n);
  if (b.hp_kept(opp(me), hp0)) react_fx(b, me, X_NOHEAL, k);
}
FX_ON(4406, H_HEAL_IN) { if (b.hl_tgt == opp(me)) b.heal_block = 1; }
FX_USE(2098) { next_fx(b, me, 2098, a[0], {a[1], a[2], a[3]}); }
FX_ON(2098, H_PRIO) { b.prio[me] += b.prio[me] > t.a[1] ? t.a[2] : t.a[0]; }
FX_WHILE(2094, H_UP, H_AFTER) {
  if (b.cx.atk != me || !sm_is(b, me, 1791)) return;
  const int k = P(b, me).v[0];
  if (h == H_UP) b.cx.up += a[0] * k; else if (fx_ok(b) && k > a[1]) true_dmg(b, me, opp(me), a[2] * k);
}
FX_USE(2095) { if (full_hp(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) bind_next(b, me, BK_FOE_PRIO, a[2], {a[3]}, 2095); }
FX_USE(2097) { if (!full_hp(b, me)) bind_fx(b, me, E_SEAL_ATTR_T, a[0], {}, 2097); }

// ═════════════════ 伽玛星魂 ═════════════════
// p.w: 0 抵挡待命 1 回合开始时体力低于对手 2 高于对手
SOULMARK(1959, hooks({H_ENTER, H_ROUND_START, H_PRIO, H_DMG_PRE, H_AFTER, H_BLOCK, H_DROP_TRY, H_LETHAL}), sm_1959) {
  const int o = opp(me);
  switch (h) {
    case H_ENTER: p.w[0] = 1; break;
    case H_ROUND_START: {
      p.w[1] = p.hp < P(b, o).hp; p.w[2] = p.hp > P(b, o).hp;
      const u8 lk = b.mk_lock[me]; const i16 ev = b.ev; b.mk_lock[me] = 0; b.ev = (i16)me; fire1(b, H_MASK, me); fire1(b, H_MASK, o);
      const bool locked = b.mk_lock[me] || has_st(b, me, S_PALSY) || has_st(b, me, S_STAGNATE); b.mk_lock[me] = lk; b.ev = ev;
      if (locked) {
        p.w[0] = 1;
        const u64 m = p.stmask & ~ST_ATTACH; for (u64 x = m; x; x &= x - 1) inflict(b, me, o, __builtin_ctzll(x)); cure(b, me, m);
      }
    } break;
    case H_PRIO: { const SkillDef* k = chosen(b, me); if (p.w[1] && k && k->cat != ATTR) b.prio[me] += 1; } break;
    case H_DMG_PRE: if (p.w[1] && my_atk(b, me)) { const int d = std::abs(P(b, o).hp - p.hp) * 70 / 100; true_dmg(b, me, o, d); } break;
    case H_AFTER: if (p.w[2] && my_atk(b, me) && inflict(b, me, o, S_FEAR) != INF_OK) dispel(b, me, o); break;
    case H_BLOCK:
      if (p.w[0] && foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0) { block_dmg(b); p.w[0] = 0; cure(b, me); inflict(b, me, me, S_OVERCLOCK, 100, 3); }
      break;
    case H_DROP_TRY: if (p.w[0]) b.deny = 1; break;
    case H_LETHAL: if (has_st(b, me, S_OVERCLOCK) && b.le.kind != K_COST && b.le.kind != K_KILL) { b.le.keep = 1; cure(b, me, ~bit(S_OVERCLOCK)); } break;
  }
}
FX_USE(1784) { react_fx(b, me, 1784, a[0]); }
FX_ON(1784, H_PRE) { if (b.cx.atk == opp(me)) count_fx(b, me, X_BLOCK_NONCRIT, 1); }
FX_ON(4410, H_BLOCK) { if (foe_atk(b, me) && !b.cx.crit && b.cx.dmg > 0) { block_dmg(b); use_cnt(b, me, t); } }
FX_USE(1474) { react_fx(b, me, 1474, a[0], {a[1]}); }
FX_ON(1474, H_UP_LOST) { if (b.ev2 == 0) fix_dmg(b, me, opp(me), t.a[0] * b.ev); }
FX_WHILE(1470, H_PRE) { if (b.cx.atk == me) b.cx.power = 180; }                      // 按 31 天赋。固有威力，不算变威力，所以放在 H_PRE
FX_WHILE(1106, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt > a[0]) inflict(b, me, opp(me), a[2], a[1]); }
FX_WHILE(475, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt < a[0]) next_fx(b, me, 58, a[1]); }

// ═════════════════ 芳馨·茉蕊儿 ═════════════════
// p.w: 0 本回合 1=对手选攻击 2=对手选属性
SOULMARK(909, hooks({H_ROUND_START, H_CAP, H_ST_TRY, H_DROP_TRY, H_DEFEATED2}), sm_909) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      const SkillDef* k = chosen(b, o); p.w[0] = k ? (k->cat != ATTR ? 1 : 2) : 0;
      if (p.w[0] == 1) pp_zero_rand(b, me, o, 1);
    } break;
    case H_CAP: if (p.w[0] == 1 && foe_atk(b, me)) dmg_cap(b, frac(b, me, 1, 2)); break;
    case H_ST_TRY: if (p.w[0] == 2) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.w[0] == 2) b.deny = 1; break;
    case H_DEFEATED2: add_fx(b, me, X_CHARM, -1, 1, TF_SIDE); break;
  }
}
FX_ON(4411, H_ENTER) { del_fx(b, me, t); add_shield(b, me, 500); add_cover(b, me, 500); count_fx(b, me, E_IMM_ST_N, 1); }
FX_USE(425) { int ix[6] = {0, 1, 2, 3, 4, 5}; const int v = std::abs(a[1]); for (int k = 0; k < a[0] && k < 6; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); if (drop(b, me, opp(me), ix[k], v)) boost(b, me, ix[k], v); } }
FX_USE(1342) { add_cover(b, me, a[0]); }
FX_USE(1109) { react_fx(b, me, 1109, a[0], {a[1]}); }
FX_ON(1109, H_UP_LOST) { if (b.ev2 != 2) add_fx(b, me, X_UPLOST_DRAIN, -1, -1, 0, {t.a[0]}); }              // 旧式“被消强”时点：回合扣减之后统一结算一次（回合流程总表 05[71]、05[72]、05[77]，2026-11-24）
FX_ON(X_UPLOST_DRAIN, H_TURN_END) { const int d = t.a[0]; del_fx(b, me, t); drain_pct(b, me, 1, d, true); }
FX_USE(799) { const int k = hp_below(b, me, 1, a[1]) ? 2 : 1, got = heal(b, me, frac(b, me, 1, a[0]) * k); if (got > 0) pct_dmg(b, me, opp(me), got); }   // 实际恢复量类月亮（opus936805394643157064）

// ═════════════════ 圣光灵神SP ═════════════════
// p.v: 0 神魂之器剩余记录数（按顺序 异常、能力下降、百分比、固定，从末尾移除） 3 上次回合开始时的记录数
// p.w: 0 本次在场已变为神灵系 1 回合开始时的记录数（不限 PP 的前几号位） 3 本次出手对对手是致死伤害
static inline bool god(B& b, int me) { return has_type(b, me, TY_GOD); }
static i32 ls_penalty(const Pet& p, i32 amt) { return std::min<i32>((i32)((long long)amt * 25 * (4 - p.v[0]) / 100), p.hpmax / 4); }
static void ls_convert([[maybe_unused]] B& b, int me, Pet& p) {                                    // 变为神灵系并移除最后一项记录
  if (p.v[0] > 0) p.v[0]--;
  p.type = (u8)tix(TY_GOD); p.w[0] = 1; TR("    [%d] 变为神灵系，神魂之器剩 %d 项记录", me, p.v[0]);   // 内核无改属性操作，直接写
}
SOULMARK(2162, hooks({H_GAME_START, H_LEAVE, H_ROUND_START, H_ST_TRY, H_DROP_TRY, H_PINK_IMM, H_LETHAL, H_AFTER, H_CAP, H_MASK}), sm_2162, hooks({H_GAME_START})) {
  const int o = opp(me);
  if (h == H_GAME_START) { p.v[0] = 4; return; }
  if (!on_field(b, me, p)) return;
  switch (h) {
    case H_LEAVE: if (p.w[0]) p.type = p.type0; break;
    case H_ROUND_START: p.w[1] = p.v[0]; break;                               // 选招在下一次回合开始之前，即“下回合”
    case H_ST_TRY: if (god(b, me) && p.v[0] >= 1) b.st.immune = 1; break;
    case H_DROP_TRY: if (god(b, me) && p.v[0] >= 2) b.deny = 1; break;
    case H_PINK_IMM:
      if (god(b, me) && ((b.pk.kind == K_PCT && p.v[0] >= 3) || (b.pk.kind == K_FIX && p.v[0] >= 4))) {
        b.pk.immune = 1; const i32 x = ls_penalty(p, b.pk.amt);
        if (x > 0) { const auto sv = b.pk; true_dmg(b, o, me, x); b.pk = sv; }
      }
      break;
    case H_LETHAL:
      if (b.le.kind == K_ATK && b.cx.on && b.cx.ign_block) break;              // 免疫致死伤害本质是挡伤，会被水王无视（cv53785961）
      if (!god(b, me) && !b.le.keep && b.le.kind != K_TRUE && b.le.kind != K_COST && b.le.kind != K_KILL) {
        const i32 x = ls_penalty(p, b.le.amt); ls_convert(b, me, p);
        if (b.le.kind == K_ATK && b.cx.on) b.cx.blocked = 1;                  // 免死挡也算挡伤，“攻击伤害被免疫”能检测到（作者 2026-11-27）
        b.le.keep = (i16)std::max<i32>(0, p.hp - x);                          // 惩罚的真实伤害并入保留体力（嵌套扣血会被覆盖）
      }
      break;
    case H_CAP: if (my_atk(b, me)) p.w[3] = b.cx.dmg >= P(b, o).hp + b.s[o].shield; break;
    case H_AFTER: if (my_atk(b, me) && p.w[3]) { p.w[3] = 0; imm_atk_n(b, me, 1); } break;
    case H_MASK: {
      int slots = (1 << std::min<int>(p.w[1], 5)) - 1;
      if (god(b, me) && sk_has(SK[p.sk[4]], 2605)) slots |= 1 << 4;
      if (slots && b.ev == me) free_slots(b, me, p, slots);
    } break;
  }
}
FX_WHILE(2603, H_PRE, H_SPEED) {
  if (h == H_SPEED) { if (god(b, me) && b.prio[opp(me)] > 0) b.prio[opp(me)] = 0; return; }
  if (b.cx.atk == me && god(b, me)) b.cx.type = (u8)tix(TY_GOD);
}
FX_WHILE(2604, H_PRE) { if (b.cx.atk == me && god(b, me)) { b.cx.type = (u8)tix(TY_GOD); b.cx.ign_down = 1; } }
FX_WHILE(2605, H_PRE) { if (b.cx.atk == me && god(b, me)) b.cx.type = (u8)tix(TY_GOD); }
FX_USE(2605) {
  if (god(b, me) || !sm_is(b, me, 2162)) return;
  Pet& p = P(b, me); if (p.v[0] <= 1) return;                                   // 视为受到 1 次致死伤害：走免疫分支
  const i32 x = ls_penalty(p, p.hp); ls_convert(b, me, p); if (x > 0) true_dmg(b, opp(me), me, x);
}
FX_USE(2602) {
  const bool had = has_round_fx(b, opp(me));
  if (dispel(b, me, opp(me))) inflict(b, me, opp(me), a[0]); else if (had) react_fx(b, me, X_FOE_NOACT, a[1]);
}
FX_ON(4402, H_PHASE) { if (b.acting == opp(me)) b.no_act = 1; }
FX_USE(2444) {
  const bool up = has_up(b, opp(me));
  if (steal_up(b, me, opp(me))) react_fx(b, me, E_SEAL_ATTR_T, a[0]);
  if (!up) next_fx(b, me, X_ATKPRIO, a[1], {a[2]});
}
FX_ON(4403, H_PRIO) { const SkillDef* k = chosen(b, me); if (k && k->cat != ATTR) b.prio[me] += t.a[0]; }
FX_USE(924) { next_fx(b, me, 924, a[0], {a[1]}); }
FX_ON(924, H_AFTER) { if (my_atk(b, me) && b.cx.hit) drain_pct(b, me, 1, t.a[0]); }
FX_USE(1886) { const Timed& t = react_fx(b, me, 1886, a[0], {a[1], a[2]}); add_fx(b, me, X_DISPWATCH, t.turns, -1, 0, {a[1], a[2]}); }
FX_ON(1886, H_EXPIRE) {}
FX_ON(4405, H_DISPELLED) { if (!find_fx(b, me, 1886)) { const int n = t.a[0], v = t.a[1]; del_fx(b, me, t); bind_next(b, me, X_FOECUT, n, {v}); } }
FX_ON(4404, H_DOWN) { if (foe_atk(b, me)) dmg_cut(b, t.a[0]); }
FX_WHILE(1840, H_UP) { if (b.cx.atk == me && fx_ok(b) && b.cx.crit) b.cx.up += a[0]; }
FX_WHILE(2619, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && !b.cx.crit) heal_frac(b, me, 1, a[0]); }
FX_USE(1963) { kill_fx(b, me, 1963); }
FX_ON(1963, H_NOT_KILL) { clear_up(b, me, opp(me)); }
FX_USE(1167) { if (clear_down(b, me)) heal_frac(b, me, 1, 1); }
FX_USE(2606) { if (immune_probe(b, me, PROBE_ST) == (a[0] != 0)) inflict(b, me, opp(me), a[2]); }
FX_USE(2607) { if (immune_probe(b, me, PROBE_DROP) == (a[0] != 0)) drop_all(b, me, opp(me), a[2]); }
FX_USE(2608) { if (immune_probe(b, me, PROBE_FIX) == (a[0] != 0)) fix_dmg(b, me, opp(me), a[2]); }
FX_USE(2609) { if (immune_probe(b, me, PROBE_PCT) == (a[0] != 0)) pct_max(b, me, opp(me), a[2], 100); }

// ═════════════════ 启灵元神 ═════════════════
// p.w: 0 神启：当前免疫异常和能力下降。神印、放逐名单挂在对手身上。
static void shenqi(Pet& p) { p.w[0] = p.hp * 2 > p.hpmax; }
static void banish(B& b, int me) {                                                // 神秘结界：记录放逐名单：下次选择操作时不能主动切换上场，另供 1534 读取
  Side& q = b.s[opp(me)]; const int n = n_alive(b, opp(me)); int l[6], c = 0;
  for (int i = 0; i < q.n; i++) if (i != q.act && alive(q.pet[i]) && q.pet[i].hp > 0) l[c++] = i;
  int k = std::min({rnd(b, 1, n >= 5 ? 3 : 2), n - 2, c}), m = 0;
  for (; k > 0; k--) { const int j = rnd(b, c); m |= 1 << l[j]; l[j] = l[--c]; }
  q.banish = (u8)m; add_fx(b, opp(me), X_BANISH, -1, -1, TF_SIDE | TF_MARK, {m});
}
SOULMARK(1246, hooks({H_APPEAR, H_ROUND_START, H_ST_TRY, H_DROP_TRY, H_OPP_ENTER, H_BATTLE_END, H_TURN_END}), sm_1246, hooks({H_APPEAR, H_OPP_ENTER, H_BATTLE_END}), hooks({H_OPP_ENTER, H_BATTLE_END})) {   // 神印写的是“在出战背包时”，不要求存活：阵亡后照样生效，消逝了才没有（2026-12-28 实战 ）
  const int o = opp(me); const bool on = on_field(b, me, p); Side& s = b.s[me];
  switch (h) {
    case H_APPEAR:                                                             // 神照：第 1 回合开始时才给，选招时还看不到
      if (s.act == 0 && P(b, me).enters == 1 && (on || !bench_ally(b, me))) add_shield(b, me, p.hpmax * 30 / 100);   // 神照
      break;
    case H_ROUND_START:
      if (!on) break;
      shenqi(p); if (p.hp * 2 < p.hpmax) { const int v = p.hpmax * 30 / 100, cap = s.act == 0 && P(b, me).enters == 1 ? 2 * v : v; add_shield(b, me, std::min(v, cap - b.s[me].shield)); }   // 神启的盾同源只刷新；首次登场的首发另有神照那一份
      banish(b, me); break;
    case H_ST_TRY: if (on && p.w[0] && !b.ticked) b.st.immune = 1; break;      // 神启只覆盖回合开始到扣减点（opus893433921519222787）
    case H_DROP_TRY: if (on && p.w[0] && !b.ticked) b.deny = 1; break;
    case H_TURN_END: p.w[0] = 0; break;
    case H_OPP_ENTER:                                                          // 神印
      if (p.dead && s.in_turn == b.turn && s.pet + s.prev == &p) break;         // 刚阵亡、这回合才补位：对手同时换人不算
      if (voluntary(b, o)) { Timed* t = find_fx(b, o, X_SHENYIN); if (t) { t->a[0] = (i16)std::min(3, t->a[0] + 1); t->a[1] = 1; } else mark_fx(b, o, X_SHENYIN, TF_KEEP, {1, 1}); }
      break;
    case H_BATTLE_END: {
      Timed* t = find_fx(b, o, X_SHENYIN); if (!t || !t->a[1]) break;
      t->a[1] = 0; const int l = t->a[0]; true_dmg(b, me, o, p.hpmax / (l >= 3 ? 4 : l == 2 ? 6 : 8));
    } break;
  }
}
FX_WHILE(1500, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], has_shield(b, me) ? a[2] : a[1]); } }
FX_USE(1529) { if (clear_up(b, me, opp(me))) true_dmg(b, me, opp(me), a[0]); }
FX_USE(1536) { boost_all(b, me, cnt_of(b, opp(me), X_SHENYIN) || find_fx(b, opp(me), X_SHENYIN) ? a[0] * 2 : a[0]); }
FX_WHILE(1532, H_POWER) { if (b.cx.atk == me && !find_fx(b, opp(me), X_SHENYIN)) b.cx.must_crit = 1; }
FX_USE(1532) { Timed* t = find_fx(b, opp(me), X_SHENYIN); if (t) pp_zero_rand(b, me, opp(me), t->a[0]); }
FX_USE(984) { kill_fx(b, me, 984, {a[0]}); }
FX_ON(984, H_NOT_KILL) { next_fx(b, me, BK_PRIO, 1, {t.a[0]}, 984); }
FX_WHILE(1533, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt < a[0]) true_dmg(b, me, opp(me), (a[0] - b.cx.dealt) * 12 / 10); }
FX_USE(1534) {
  Timed* t = find_fx(b, opp(me), X_BANISH); int l[6], c = 0; Side& q = b.s[opp(me)];
  if (t) for (int i = 0; i < q.n; i++) if ((t->a[0] >> i & 1) && i != q.act && alive(q.pet[i])) l[c++] = i;
  if (c) { const int i = l[rnd(b, c)]; for (int k = 0; k < 5; k++) bench_pp(b, opp(me), i, k, 1); }
  else pp_sub_all(b, opp(me), 1);
}

// ═════════════════ 讳迹·米修莉 ═════════════════
// p.w: 0 登场效果已衰减次数 1 登场效果生效中 2 回合开始判定(1 体力低 2 体力高) 3 对手携带的对应技能数
SOULMARK(1999, hooks({H_ENTER, H_ROUND_START, H_PRIO, H_ONHIT, H_UP, H_USE_END, H_TURN_END, H_NOT_KILL}), sm_1999, 0, hooks({H_USE_END})) {
  const int o = opp(me);
  switch (h) {
    case H_ENTER: p.w[0] = 0; p.w[1] = 1; break;
    case H_ROUND_START: {
      p.w[2] = p.hp < P(b, o).hp ? 1 : p.hp > P(b, o).hp ? 2 : 0; int k = 0;
      for (int i = 0; i < 5; i++) { const int sk = P(b, o).sk[i]; if (sk) k += (SK[sk].cat == ATTR) == (p.w[2] == 1); }
      p.w[3] = (i16)k;
    } break;
    case H_PRIO: {
      const SkillDef* k = chosen(b, me); if (!k) break;
      if (p.w[1] && k->cat != ATTR) b.prio[me] += 3 - p.w[0];
      if ((p.w[2] == 1 && k->cat == ATTR) || (p.w[2] == 2 && k->cat != ATTR)) b.prio[me] += 1;
    } break;
    case H_ONHIT: if (p.w[1] && p.w[0] < 3 && my_atk(b, me) && dispel(b, me, o)) inflict(b, me, o, S_BLEED); break;
    case H_UP: if (p.w[2] == 2 && my_atk(b, me)) b.cx.up += 20 * (1 + p.w[3]); break;
    case H_USE_END: if (p.w[1] && my_atk(b, me)) drain_pct(b, me, 50 - 10 * p.w[0], 100, true); break;   // 0 血也触发（opus1108995658607493124）
    case H_TURN_END:
      if (p.w[2] == 1 && p.hp > 0) pp_add_all(b, me, 1 + p.w[3]);
      if (p.w[1] && p.w[0] < 3 && p.hp > 0) { p.w[0]++; heal(b, me, 240); }
      break;
    case H_NOT_KILL:
      if (has_st(b, o, S_BLEED)) mark_fx(b, o, X_RUMEI, 0); else plain(next_fx(b, me, X_MUSTHIT, 1));
      break;
  }
}
FX_ON(4418, H_PRE) { if (b.cx.atk == me) b.cx.must_hit = 1; }
FX_ON(4416, H_PRIO, H_PRE, H_AFTER) {                                                 // 入魅：所有技能转化为“摸摸”
  if (!sm_is(b, opp(me), 1999)) return;
  if (h == H_PRIO) { const SkillDef* k = chosen(b, me); if (k) b.prio[me] -= k->prio; return; }
  if (b.cx.atk != me) return;
  if (h == H_PRE) { b.cx.cat = PHY; b.cx.power = 0; b.cx.fx_off = 1; t.a[0] = 1; return; }
  if (t.a[0]) { if (b.cx.hit) heal(b, me, rnd(b, 88, 331)); del_fx(b, me, t); }
}
FX_ON(4417, H_ENTER) { del_fx(b, me, t); mark_fx(b, me, X_RUMEI, 0); }
FX_USE(817) { react_fx(b, me, 817, a[0]); }
FX_ON(817, H_AFTER) { if (foe_atk(b, me) && b.cx.hit) next_fx(b, me, X_DBL, 1); }
FX_ON(4419, H_UP) { if (my_atk(b, me)) dmg_up(b, 100); }
FX_USE(1011) { react_fx(b, me, 1011, a[0], {a[1]}); }
FX_ON(1011, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0 && chance(b, t.a[0])) { const int v = b.cx.dmg; block_dmg(b); true_dmg(b, me, opp(me), v); } }
FX_USE(545) { react_fx(b, me, 545, a[0], {a[1], a[2]}); }
FX_ON(545, H_CUT) { if (foe_atk(b, me) && b.cx.dmg > t.a[0]) inflict(b, me, opp(me), t.a[1]); }
FX_USE(1254) { if (acted_first(b, me)) dispel(b, me, opp(me)); }
FX_WHILE(1686, H_UP) { if (b.cx.atk == me && fx_ok(b) && b.cx.acted_first) { b.cx.up += a[0]; if (P(b, opp(me)).hp > P(b, me).hp) dmg_up(b, a[1]); } }
FX_WHILE(2327, H_PRE) { if (b.cx.atk == me && has_up(b, opp(me))) { b.ign_up[opp(me)] = 63; b.cx.v[3] = 1; } }
FX_USE(2327) { if (!b.cx.v[3]) return; drain_pct(b, me, 1, a[0]); if (!full_hp(b, me)) inflict(b, me, opp(me), a[1]); }
FX_USE(978) { i8 u[6]; memcpy(u, P(b, opp(me)).stage, 6); if (reverse_up(b, me, opp(me))) for (int i = 0; i < 6; i++) if (u[i] > 0) boost(b, me, i, u[i]); }
FX_WHILE(2328, H_POWER) { if (b.cx.atk == me && !b.cx.acted_first) b.cx.power = (i16)(b.cx.power * (100 + a[0]) / 100); }
FX_WHILE(1522, H_AFTER) { if (b.cx.atk == me && fx_ok(b)) fix_dmg(b, me, opp(me), b.cx.dealt > a[1] ? a[0] * 2 : a[0]); }
FX_USE(2326) { kill_fx(b, me, 2326); }
FX_ON(2326, H_KILL) { add_fx(b, opp(me), X_RUMEI_NEXT, -1, 1, TF_SIDE); }

// ═════════════════ 妙时天女 ═════════════════
// p.w: 0 百天浮世络剩余回合 1 期间受到的伤害 2 状态(1 怀生菩怜 2 拒赦怒威)
static void enter_web(Pet& p) { p.w[0] = (i16)(3 + carries(p, 2415) + carries(p, 2416)); p.w[1] = 0; p.w[2] = 0; }
// 对手全队（未消逝）携带的某类通用特性；返回带参数的 trait 值列表（同值只算一次）
static int foe_traits(B& b, int me, int kind, int* out) {
  const Side& q = b.s[opp(me)]; int n = 0;
  for (int i = 0; i < q.n; i++) {
    const Pet& p = q.pet[i]; if (p.def < 0 || p.gone || (p.trait & 255) != kind) continue;
    bool dup = false; for (int k = 0; k < n; k++) dup |= out[k] == p.trait; if (!dup) out[n++] = p.trait;
  }
  return n;
}
// 自带特性和偷来的相同时只结算偷来的（opus1168886611026378761 评论，作者答复）。tr_off 的最高位记“自带特性因此停用”
static void web_own(B& b, int me, Pet& p, bool on) {
  const int k = p.trait & 255; int t[6];
  if (p.tr_off >> 31) p.tr_off &= ~(1u << 31 | 1u << k);
  if (!on || !k || p.tr_off >> k & 1) return;
  const int n = foe_traits(b, me, k, t); for (int i = 0; i < n; i++) if (t[i] == p.trait) { p.tr_off |= 1u << 31 | 1u << k; break; }
}
static void web_traits(B& b, int me, Pet& p, int h) {
  const int o = opp(me); int t[6];
  auto have = [&](int k) { return foe_traits(b, me, k, t) > 0; };
  switch (h) {
    case H_PRE:
      if (my_atk(b, me)) {
        if (have(TR_HITRATE)) b.cx.hit_mul = (i16)(b.cx.hit_mul * 110 / 100);
        if (have(TR_CRIT) && chance(b, 99)) b.cx.must_crit = 1;
      } else if (foe_atk(b, me)) {
        if (have(TR_EVADE)) b.cx.hit_mul = (i16)(b.cx.hit_mul * 90 / 100);
        if (have(TR_NOCRIT) && chance(b, 99)) b.cx.no_crit = 1;
        if (have(TR_VOID) && chance(b, 99)) b.cx.dodge = 1;
      }
      break;
    case H_UP:
      if (foe_atk(b, me) && have(TR_HARD)) dmg_cut(b, 14);                               // 偷来的坚硬是 14%，普通 5 星坚硬仍是 10%（opus1168886611026378761，2026-02-13）
      if (!my_atk(b, me)) break;
      { const int n = foe_traits(b, me, TR_ELEM, t); for (int i = 0; i < n; i++) if ((t[i] >> 8) == TYPE[b.cx.type].a && !TYPE[b.cx.type].b) { dmg_up(b, 10); break; } }
      if (have(TR_STRONG_PHY)) dmg_up(b, 8);                                              // 偷来的强袭和精神是两类特性，可以叠乘（rpid 289741252417、289951512833）
      if (have(TR_STRONG_SPE)) dmg_up(b, 8);
      if ((have(TR_FLAT_PHY) || have(TR_FLAT_SPE)) && chance(b, 99)) b.cx.dmg += 80;
      break;
    case H_FLAT:
      if (!foe_atk(b, me)) break;
      if (have(TR_ABSORB) && chance(b, 99)) b.cx.dmg = std::max(0, b.cx.dmg - 80);
      break;
    case H_USE_END:                                                                  // 顽强、回神：同内核，对手出手流程结束时看体力，0 血也触发
      if (b.cx.atk != o || p.hp >= b.cx.hp_def || p.dead) break;
      if (p.hp * 8 <= p.hpmax && have(TR_REFILL) && chance(b, 99)) heal(b, me, p.hpmax, true); else if (p.hp <= 0 && have(TR_TOUGH) && chance(b, 99)) p.hp = 2;
      break;
    case H_AFTER:
      if (my_atk(b, me) && b.cx.hit) {
        if (have(TR_KILL) && chance(b, 99)) kill(b, me, o);
        const int n = foe_traits(b, me, TR_ST_PHY, t); for (int i = 0; i < n; i++) if (chance(b, 99)) inflict(b, me, o, t[i] >> 8);
        const int m = foe_traits(b, me, TR_ST_SPE, t); for (int i = 0; i < m; i++) if (chance(b, 99)) inflict(b, me, o, t[i] >> 8);
        if (have(TR_LEECH)) heal(b, me, b.cx.dealt * 11 / 100);
      } else if (foe_atk(b, me) && b.cx.hit) {
        { const int n = foe_traits(b, me, TR_PASSIVE_ST, t); for (int i = 0; i < n; i++) if (chance(b, 99)) inflict(b, me, o, t[i] >> 8); }
        { const int n = foe_traits(b, me, TR_BOOST, t); for (int i = 0; i < n; i++) if (chance(b, 99)) boost(b, me, t[i] >> 8, 1); }
        { const int n = foe_traits(b, me, TR_WEAKEN, t); for (int i = 0; i < n; i++) if (chance(b, 99)) drop(b, me, o, t[i] >> 8, 1); }
      }
      if (b.cx.atk == o && b.cx.hit && have(TR_THORNS) && p.hp > 0 && chance(b, 99)) fix_dmg(b, me, o, 110);
      break;
  }
}
NOOP(2415)   // 一莲托生·孽妣、世母：携带即生效（浮世络 +1 回合；只带其中一个时固定进入对应的形态）
NOOP(2416)
SOULMARK(2059, hooks({H_APPEAR, H_HURT, H_TURN_END, H_ST_TRY, H_DROP_TRY, H_PRIO, H_PRE, H_UP, H_FLAT, H_AFTER, H_USE_END}), sm_2059, 0, hooks({H_USE_END})) {
  if (h == H_APPEAR) { enter_web(p); web_own(b, me, p, true); return; }
  if (p.w[0] > 0) web_traits(b, me, p, h);
  const bool mine = b.cx.on && b.cx.atk == me;
  switch (h) {
    case H_HURT: if (p.w[0] > 0) p.w[1] = (i16)std::min(30000, p.w[1] + b.hu.amt); break;
    case H_TURN_END:
      if (p.w[0] > 0 && --p.w[0] == 0) { web_own(b, me, p, false); p.w[2] = (i32)p.w[1] * 100 < (i32)p.hpmax * 54 ? 1 : 2; const bool n = carries(p, 2415), s = carries(p, 2416); if (n != s) p.w[2] = n ? 2 : 1; TR("    [%d] 百天浮世络结束 → %s", me, p.w[2] == 1 ? "怀生菩怜态" : "拒赦怒威态"); }
      break;
    case H_ST_TRY: if (p.w[0] > 0) b.st.reflect = 1; break;
    case H_DROP_TRY: if (p.w[0] > 0) b.deny = 1; break;
    case H_PRIO: if (p.w[2] == 2) b.prio[me] += 1; break;
    case H_PRE:
      if (mine && b.cx.cat != ATTR && p.w[2]) { b.cx.type = (u8)tix(p.w[2] == 1 ? TY_LIGHT : TY_CHAOS); if (p.w[2] == 2) b.cx.must_crit = 1; }
      break;
    case H_UP: if (p.w[2] == 2 && my_atk(b, me)) b.cx.up += 100; break;
    case H_AFTER:
      if (mine && p.w[2] == 1) {
        if (!rand_st(b, me, 1, 100, ST_WEAK)) bench_heal_all(b, me, 99);
      }
      break;
    default: break;
  }
}
FX_USE(2227) { if (clear_up(b, me, opp(me))) bind_next(b, me, BK_NO_SWITCH, a[0], {}, 2227); }
FX_WHILE(2273, H_PRIO) { const SkillDef* k = chosen(b, opp(me)); if (k && k->cat != ATTR) b.prio[me] += 3; }
FX_USE(2273) { const SkillDef* k = chosen(b, opp(me)); if (k && k->cat != ATTR) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(2413) {
  Pet& p = P(b, me); for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] >= p.ppmax[i]) return;
  pp_add_all(b, me, 99); inflict(b, me, opp(me), a[0]);
}
FX_WHILE(2414, H_AFTER) { if (b.cx.atk == me && fx_ok(b) && b.cx.dealt < a[0]) heal_frac(b, me, a[1], 100); }
FX_USE(2409) { if (!sm_is(b, me, 2059)) return; const int st = P(b, me).w[2]; if (st) inflict(b, me, opp(me), st == 1 ? S_TIRED : S_FEAR); }
FX_USE(1882) { add_fx(b, me, X_1882, -1, 1, TF_SIDE, {a[0], a[1], a[2]}); }
FX_ON(4420, H_ENTER) {
  const int n = t.a[0], pct = t.a[1], st = t.a[2]; del_fx(b, me, t);
  count_fx(b, me, X_BLOCK_N, n); inflict(b, me, me, st, pct);
}
FX_USE(2408) {
  if (!sm_is(b, me, 2059)) return;
  const int st = P(b, me).w[2];
  if (st == 1) count_fx(b, me, X_KEEP1, 1); else if (st == 2) next_fx(b, me, BK_PRIO, 1, {1}, 2408);
}
FX_USE(2411) { kill_fx(b, me, 2411); }
FX_ON(2411, H_NOT_KILL) {
  if (!sm_is(b, me, 2059)) return;
  Pet& p = P(b, me); const int st = p.w[2];
  if (!st) return;
  if (st == 1) react_fx(b, me, E_SEAL_ATTR_T, 2); else react_fx(b, me, X_SEAL_ATK_T, 2);
  add_fx(b, opp(me), X_ENTER_ST, -1, 1, TF_SIDE, {st == 1 ? S_TIRED : S_FEAR});
  enter_web(p); web_own(b, me, p, true);
}
FX_USE(2410) {
  if (!sm_is(b, me, 2059)) return;
  const int st = P(b, me).w[2], o = opp(me);
  if (!st) return;
  const u64 m = P(b, o).stmask & ~ST_ATTACH; if (m) { cure(b, o, m); put_st(b, o, st == 1 ? S_TIRED : S_FEAR, 2); }
  if (st == 1) add_shield(b, me, b.s[o].shield * 99 / 100); else add_fx(b, me, X_HEALCUT, 1, -1, 0);
}
FX_ON(4423, H_HEAL_IN) { if (b.hl_tgt == opp(me)) heal_less(b, 99); }
FX_WHILE(1366, H_AFTER) {
  if (b.cx.atk != me || !fx_ok(b) || b.cx.slot < 0) return;
  const int k = std::max(0, P(b, me).used[b.cx.slot] - 1);
  pct_dmg(b, me, opp(me), b.cx.dealt * std::min<int>(a[2], a[0] + a[1] * k) / 100);
}

// ═════════════════ 冰魄·柯尔德 ═════════════════
SOULMARK(1155, hooks({H_SPEED, H_PRE, H_DOWN, H_AFTER}), sm_1155) {
  const int o = opp(me);
  switch (h) {
    case H_SPEED: if (chosen(b, me)) b.ign_up[o] = 63; break;   // “所有技能无视”从选择技能起算，含速度（cv43252575）
    case H_PRE: if (my_atk(b, me)) b.ign_up[o] = 63; break;
    case H_DOWN: if (foe_atk(b, me) && b.cx.dmg * 2 > p.hpmax) b.cx.down += 60; break;
    case H_AFTER:
      if (foe_atk(b, me)) { if (b.cx.dealt > 0 && b.cx.dealt * 2 < p.hpmax) pct_dmg(b, me, o, b.cx.dealt); }
      else if (my_atk(b, me) && b.cx.hit) { if (!(has_up(b, o) && inflict(b, me, o, S_FREEZE) == INF_OK)) count_fx(b, me, X_CAP200, 1); }
      break;
  }
}
FX_ON(4424, H_CAP) { if (foe_atk(b, me) && b.cx.dmg > 0) { dmg_cap(b, 200); use_cnt(b, me, t); } }
FX_USE(1482) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) steal_up(b, me, opp(me)); }
FX_USE(1396) { turns_fx(b, me, 1396, a[0], {a[1], a[2], a[3]}); }
FX_ON(1396, H_POST) { if (P(b, opp(me)).hp > 0) drain_pct(b, me, 1, hp_below(b, me, 1, t.a[1]) ? t.a[2] : t.a[0]); }
FX_USE(1478) { bind_next(b, me, BK_NO_SWITCH, a[0], {}, 1478); }
FX_USE(593) { pct_dmg(b, me, opp(me), panel_val(b, a[0] ? opp(me) : me, a[1]) * a[2] / 100); }
FX_USE(1479) {
  const int o = opp(me);
  clear_up(b, me, o); dispel(b, me, o); clear_shield(b, o); clear_cover(b, o);
  if (sm_is(b, o, 987)) P(b, o).v[0] = 0;                                      // 自然祝福层数（圣光莫妮卡）
  react_fx(b, me, X_SIDE_SEAL_ATTR, a[0]).who = -1;                            // 自身牺牲后仍生效：改为绑定己方
  lose_hp(b, me, P(b, me).hp, me, K_COST);
}
FX_ON(4425, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) invalid_skill(b); }

// ═════════════════ 梅赫维特 ═════════════════
// p.w: 0 朝曦：本回合由切换自动出 1 号技能，回合结束后给唱词 1～4 四种唱词句数 5 本回合已获得唱词 6 当回合免疫反弹异常 7 回合开始时的句数（炽耀按它减伤）
static void give_bao(B& b, int tgt) {                                             // 曝：≤50% 的异常抗性 -20（下场保留）
  if (find_fx(b, tgt, X_BAO) || P(b, tgt).hp <= 0) return;
  mark_fx(b, tgt, X_BAO, TF_KEEP);
  Pet& q = P(b, tgt); for (i8* r : {&q.r_ctl, &q.r_weak, &q.r_all}) if (*r <= 50) *r = (i8)std::max(0, *r - 20);   // 内核无改抗性操作，直接写
  for (i8& r : q.rs_v) if (r <= 50) r = (i8)std::max(0, r - 20);                                 // 单项按最终数值看：55 不减（作者 2026-03-28、03-31）
}
static int lyric_of(int sk) { for (int e = 2372; e <= 2375; e++) if (sk_has(SK[sk], e)) return e - 2371; return 0; }
static int lyric_total(const Pet& p) { return p.sm == 2038 ? p.w[1] + p.w[2] + p.w[3] + p.w[4] : 0; }
static void lyric_gain(Pet& p, int k) { if (k >= 1 && k <= 4 && lyric_total(p) < 4) p.w[k]++; }   // 最多记录 4 句（opus1150573561999523865）
static void lyric_fire(B& b, int me, Pet& p, int timing) {                        // 不同唱词共享触发时点和条件：任一持有唱词的时点到达，所有唱词效果都执行
  if (!p.w[timing]) return;
  const int o = opp(me);
  for (int i = 0; i < p.w[1]; i++) boost_all(b, me, 1);
  for (int i = 0; i < p.w[2]; i++) pp_add_all(b, me, 1);
  if (p.w[3]) next_fx(b, me, BK_FOE_PRIO, 1, {1}, 4038);                         // 减先制同源不叠加
  for (int i = 0; i < p.w[4] && P(b, o).hp > 0; i++) heal_frac(b, me, 1, 6);
}
static void chant(B& b, int me, Pet& p) {                                         // 破黯穿穹
  const int o = opp(me); int kinds = 0, total = 0; for (int k = 1; k <= 4; k++) { kinds += p.w[k] > 0; total += p.w[k]; p.w[k] = 0; }
  TR("    [%d] 破黯穿穹：%d 句（%d 种）", me, total, kinds);
  typed_dmg(b, me, o, 50 * kinds, tix(TY_ANCIENT_LIGHT));
  if (total > kinds) bench_heal_all(b, me, 50 * (total - kinds));
  if (find_fx(b, o, X_BAO)) { lyric_gain(p, lyric_of(p.sk[3])); p.w[5] = 1; } else give_bao(b, o);          // 本回合已获得过唱词，回合结束时眷颂不再给
}
SOULMARK(2038, hooks({H_ENTER, H_APPEAR, H_ROUND_START, H_ST_OUT, H_ST_TRY, H_DOWN, H_AFTER, H_BATTLE_END, H_ACT_END, H_DISPELLED, H_TURN_END, H_LEAVE}), sm_2038, hooks({H_ST_OUT})) {
  const int o = opp(me); const bool on = on_field(b, me, p); Side& s = b.s[me];
  if (h == H_ST_OUT) { if (b.st.src == o && b.st.tgt == me && b.st.pct >= 0 && b.st.pct <= 50 && (on || !bench_mute(b))) { give_bao(b, o); b.st.pct = 0; } return; }   // 永沐：同时把概率降为 0，不影响未触发补偿（opus1150573561999523865）
  if (!on) return;
  switch (h) {
    // 朝曦：切换的当下就选定 1 号技能，此后和正常出招完全一样（比先制速度、能被无效、被控、先手击杀，算作出手）。
    // 选择早于登场时：换上场前 0PP 就放不出；1 号技能被锁定（苍星按技能编号锁）也放不出（opus1150573561999523865、cv44160171）
    case H_ENTER: if (voluntary(b, me) && can_pick(b, me, 0)) { p.w[0] = 1; s.chose = 1; s.arg = 0; } break;
    case H_APPEAR:
      if (find_fx(b, o, X_BAO)) { heal_frac(b, me, 1, 1); pp_add_all(b, me, 99); p.w[6] = 1; }
      break;
    case H_ROUND_START:
      p.w[5] = 0; p.w[7] = (i16)lyric_total(p); break;
    case H_ST_TRY: if (p.w[6]) b.st.reflect = 1; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 15 * p.w[7]; break;   // 炽耀：按回合开始时的句数
    case H_AFTER:
      if (b.cx.atk == me) { if (any_st(b, o)) lyric_fire(b, me, p, 1); }
      else if (foe_atk(b, me) && b.cx.dealt > 0 && has_up(b, o)) lyric_fire(b, me, p, 3);
      break;
    case H_BATTLE_END: if (p.hp < P(b, o).hp) lyric_fire(b, me, p, 2); break;
    case H_DISPELLED: if (has_round_fx(b, o)) lyric_fire(b, me, p, 4); break;
    case H_ACT_END: if (b.acting == me && p.hp > 0 && P(b, o).hp > 0 && lyric_total(p) >= 4) chant(b, me, p); break;
    case H_TURN_END:                                                          // 朝曦的 1 句在当回合结束后才给，给了就没有眷颂的（作者 2025-12-26：不能一回合拿 2 句）
      if (p.w[0] && p.hp > 0) { lyric_gain(p, lyric_of(p.sk[0])); p.w[5] = 1; }
      p.w[0] = 0;
      if (s.acted && !p.w[5] && !b.s[o].acted && p.hp > 0) lyric_gain(p, lyric_of(p.sk[(int)s.arg]));
      p.w[6] = 0; break;
    case H_LEAVE: if (find_fx(b, o, X_BAO)) add_fx(b, me, X_YUHUI, -1, 1, TF_SIDE); break;   // 余晖
  }
}
FX_ON(4427, H_ENTER) { del_fx(b, me, t); react_fx(b, me, X_REFLECT_T, 1); }
FX_ON(4426, H_DEATH) { b.s[me].mute_def = 1; }   // 曝：无法触发被击败效果，被击败时消逝
NOOP(2372) NOOP(2373) NOOP(2374) NOOP(2375)                                       // 四句唱词：由魂印结算
FX_WHILE(2382, H_PRIO, H_PRE) {
  if (h == H_PRIO) { if (find_fx(b, opp(me), X_BAO)) b.prio[me] += 1; }
  else if (b.cx.atk == me && find_fx(b, opp(me), X_BAO)) b.cx.must_hit = 1;
}
FX_USE(2034) { if (dispel(b, me, opp(me)) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) react_fx(b, me, X_CUT_T, a[2], {a[3]}); }
FX_USE(2384) { const int o = opp(me); if (find_fx(b, o, X_BAO) && real_st(b, o, S_BURN)) { cure(b, o, bit(S_BURN)); put_st(b, o, S_ASH, 2); } }
FX_USE(2096) {
  const bool burnt = has_st(b, opp(me), a[2]);
  if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK || burnt) react_fx(b, me, X_IMM_ATK_T, a[3]);
}
FX_USE(1311) { react_fx(b, me, 1311, a[0], {a[1]}); }
FX_ON(1311, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) drop_all(b, me, opp(me), t.a[0]); }
FX_USE(2376) { const Pet& p = P(b, me); boost_all(b, me, p.sm == 2038 && !lyric_total(p) ? 2 : 1); }
FX_USE(955) { if (reverse_down(b, me)) drain_fix(b, me, a[0]); }
FX_WHILE(2377, H_POWER) { if (b.cx.atk != me) return; b.cx.varied = 1; for (int i = 0; i < 6; i++) if (P(b, opp(me)).stage[i] < 0) b.cx.power += a[0]; }
FX_WHILE(999, H_UP) { if (b.cx.atk == me && fx_ok(b)) { int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0; if (k) dmg_up(b, k / std::max<int>(1, a[0]) * a[1]); } }
FX_USE(2378) {
  if (!sm_is(b, me, 2038)) return;
  Pet& p = P(b, me); int l[4], c = 0; for (int k = 1; k <= 4; k++) if (!p.w[k]) l[c++] = k;
  if (c) { lyric_gain(p, l[rnd(b, c)]); p.w[5] = 1; }
}
FX_WHILE(2383, H_PRE, H_AFTER) {
  if (b.cx.atk != me) return;
  if (h == H_PRE) { b.cx.ign_shield = 1; b.cx.v[2] = b.s[opp(me)].shield; return; }
  const int k = std::min<int>(b.cx.v[2], b.cx.dmg) / a[0]; if (fx_ok(b) && k > 0) count_fx(b, me, X_SHIELDUP, 1, {std::min(30000, k * a[1])});
}
FX_ON(4431, H_UP, H_AFTER) { if (my_atk(b, me)) { if (h == H_UP) b.cx.up += t.a[0]; else use_cnt(b, me, t); } }
FX_USE(1372) { react_fx(b, me, 1372, a[0], {a[1], a[2]}); }
FX_ON(1372, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) dispel(b, me, opp(me)); }
FX_USE(2379) { add_fx(b, me, X_RES_NEXT, -1, 1, TF_SIDE, {a[0], 0}); }
FX_ON(4432, H_DEFEATED, H_ENTER) {
  if (h == H_DEFEATED) { t.a[1] = 1; return; }
  if (!t.a[1]) return;
  const int v = t.a[0]; del_fx(b, me, t); Pet& p = P(b, me);
  for (i8* r : {&p.r_fix, &p.r_pct}) *r = (i8)std::min(100, *r + v);   // 内核无改抗性操作，直接写
}

// ═════════════════ 觉醒魂印 ═════════════════
// ───── 圣光格劳瑞 2121 ─────
// p.v: 0 神圣之霆层数（满 6 层下场保留） 1 本场触发过麻痹（之后登场多得 1 道） 2 保留的 6 层
// p.w: 0 对手下 n 次攻击转化麻痹 1 对手下 n 次属性技能麻痹 2 对手下 n 个未出手回合 3 本回合达成解控条件
static void rongguang_add(B& b, int tgt, int n) {
  if (n <= 0 || P(b, tgt).hp <= 0) return;
  Timed* t = find_fx(b, tgt, X_RONGGUANG);
  if (t) t->a[0] = (i16)std::min(3, t->a[0] + n); else mark_fx(b, tgt, X_RONGGUANG, TF_KEEP, {std::min(3, n)});
}
FX_ON(4440, H_PRE, H_AFTER) {                                                     // 持有者免疫攻击时消耗 1 层令免疫失效
  if (!foe_atk(b, me)) return;
  if (h == H_PRE) b.cx.ign_imm = 1; else if (b.cx.immune_hit && --t.a[0] <= 0) del_fx(b, me, t);
}
static void sm2121_para(B& b, int me, Pet& p, int turns) { if (inflict(b, me, opp(me), S_PARA, 100, turns) == INF_IMMUNE) p.w[3] = 1; }
SOULMARK(2121, hooks({H_ENTER, H_APPEAR, H_ROUND_START, H_PRE, H_AFTER, H_BATTLE_END, H_ST_IN, H_TURN_END}), sm_2121) {
  const int o = opp(me);
  switch (h) {
    case H_ENTER: p.v[0] = p.v[2]; break;
    case H_APPEAR: {
      p.v[0] = (i16)std::min(6, p.v[0] + 1 + p.v[1]); if (p.v[0] >= 6) p.v[2] = 6;
      const int n = p.v[0]; rongguang_add(b, o, n); for (int i = 0; i < 3; i++) p.w[i] = (i16)std::min(6, p.w[i] + n);              // 次数可叠加，最多 6
    } break;
    case H_ROUND_START: p.w[3] = 0; break;
    case H_ST_IN: if (b.st.id == S_PARA && b.st.tgt == me && !b.ending) p.w[3] = 1; break;   // “回合结束时”才附上的麻痹已经错过判断（实战 ）
    case H_PRE:                                                               // 对手“使用技能时”：早于这一招自己的效果，挡不进刚开的免疫、反弹（节点 101）
      if (b.cx.atk == o) {
        if (b.cx.cat != ATTR && p.w[0] > 0) {
          p.w[0]--; Pet& q = P(b, o); const u64 m = q.stmask & ~ST_ATTACH; int t = 0; for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) t = std::max<int>(t, q.status[i]);
          if (t) { cure(b, o, m); sm2121_para(b, me, p, t * 3); }
        } else if (b.cx.cat == ATTR && p.w[1] > 0) { p.w[1]--; sm2121_para(b, me, p, 1); }
      }
      break;
    case H_AFTER:
      if (my_atk(b, me) && p.v[0] > 0) {                               // 神圣之霆：攻击后消耗并逐次附加麻痹
        const int n = p.v[0]; for (int i = 0; i < n && P(b, o).hp > 0; i++) {
          const int r = inflict(b, me, o, S_PARA);
          if (r == INF_OK) p.v[1] = 1; else { if (r == INF_IMMUNE) p.w[3] = 1; rongguang_add(b, o, 1); }
        }
        if (n < 6) p.v[0] = 0;
      }
      break;
    case H_BATTLE_END:
      if (hp_above(b, me, 1, 2)) count_fx(b, me, X_UP_ONCE, 1, {50});
      else if (hp_below(b, me, 1, 2)) sm2121_para(b, me, p, 0);
      break;
    case H_TURN_END:
      if (p.w[2] > 0 && !b.s[o].acted) { p.w[2]--; plain(next_fx(b, me, X_PRIO0, 1)); }
      if (p.w[3]) { p.w[3] = 0; cure(b, me); dispel(b, me, o); clear_up(b, me, o); }
      break;
  }
}
FX_ON(4441, H_SPEED) { const SkillDef* k = chosen(b, opp(me)); if (k && k->cat != ATTR && b.prio[opp(me)] > 0) b.prio[opp(me)] = 0; }
FX_ON(4442, H_UP, H_AFTER) { if (my_atk(b, me)) { if (h == H_UP) b.cx.up += t.a[0]; else use_cnt(b, me, t); } }

// ───── 乔列尼德 2005 ─────
// p.v: 0 逆命之威层数 1 本回合恢复量
// p.w: 0 上次技能类型+1 1 阵亡增伤% 2 消回合必定致命次数 3 被致命抵挡次数 4 伤害减半次数 5 荒古之慑加层 6 结束衍化异常次数 7 本回合标志(位0 同类型 位1 异类型 位3 减半生效)
static void sm2005_evolve_end(B& b, int me, Pet& p) {
  constexpr u64 EVO = bit(S_FREEZE) | bit(S_ASH) | bit(S_INFECT) | bit(S_CURSE);
  if (p.w[6] > 0 && (p.stmask & EVO)) { p.w[6]--; cure(b, me, EVO); }              // 解除不触发转化
}
SOULMARK(2005, hooks({H_APPEAR, H_ROUND_START, H_PRIO, H_SPEED, H_HIT, H_XDMG, H_PRE, H_POWER, H_UP, H_DOWN, H_BLOCK, H_PINK_IN, H_AFTER, H_ACT_END, H_ONHIT, H_ST_IN}), sm_2005) {
  const int o = opp(me); const int k = p.v[0];
  auto lifted = [&](int st) { return P(b, me).st[st] * (2 + std::max<int>(-p.stage[st], k)) / 2; };   // 逆命之威：能力下降视为提升
  switch (h) {
    case H_APPEAR: {
      const int a = n_alive(b, me), d = n_dead(b, me); add_shield(b, me, 100 * a);
      p.w[1] = (i16)(10 * d); p.w[2] = (i16)(a / 2); p.w[3] = (i16)(a / 3); p.w[4] = (i16)(d / 2); p.w[5] = (i16)(d / 3);
      p.w[6] = (i16)(((a >= 1) + (a >= 2) + (a >= 3) + (d >= 1) + (d >= 2) + (d >= 3)) / 2);
    } break;
    case H_ROUND_START: {
      p.w[7] = 0; p.v[1] = 0; const SkillDef* sk = chosen(b, me); if (!sk) break;
      if (!p.w[0]) add_fx(b, o, X_FOEACT, 1, 1, TF_SIDE);
      else if (sk->cat + 1 == p.w[0]) { p.w[7] = 1; pp_add_all(b, me, 1); }
      else { p.w[7] = 2; p.v[1] = (i16)heal(b, me, frac(b, me, 1, 3)); }
    } break;
    case H_PRIO: if (p.w[7] & 1) b.prio[me] += 1; break;
    case H_SPEED: if (k && p.stage[SPEED] < 0) b.spd[me] += lifted(SPEED) - stat_val(b, me, SPEED); break;
    case H_HIT: if (b.cx.atk == me && k && p.stage[ACC] < 0) b.cx.hit_mul = (i16)(b.cx.hit_mul * acc_mul(std::max<int>(-p.stage[ACC], k)) / acc_mul(eff_stage(b, me, ACC))); break;   // 6 项下降都视为提升（cv43015197）
    case H_XDMG: if (b.xd.tgt == me && (p.w[7] & 8)) b.xd.amt -= b.xd.amt / 2; break;   // 非真实伤害减少：特殊二段和属性直接伤害都减（作者 2026-07-05）
    case H_PRE:
      if (foe_atk(b, me) && p.w[4] > 0) { p.w[4]--; p.w[7] |= 8; }
      if (my_atk(b, me) && p.w[2] > 0) dispel(b, me, o);   // 出手时就消，先于命中判定：对手的“闪避攻击”回合效果拦不住它（实战 ）
      break;
    case H_POWER:
      if (my_atk(b, me)) {
        if (p.w[2] > 0) b.cx.must_crit = 1;
        const int st = b.cx.cat == PHY ? ATK : SPA; if (k && p.stage[st] < 0) b.cx.atk_val = lifted(st);
      } else if (foe_atk(b, me)) { const int st = b.cx.cat == PHY ? DEF : SPD; if (k && p.stage[st] < 0) b.cx.def_val = lifted(st); }
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += p.w[1]; break;
    case H_DOWN: if (foe_atk(b, me) && (p.w[7] & 8)) dmg_cut(b, 50); break;
    case H_PINK_IN: if (p.w[7] & 8) b.pk.amt -= b.pk.amt / 2; break;
    case H_BLOCK: if (foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0 && p.w[3] > 0) { p.w[3]--; dispel(b, me, me); block_dmg(b); } break;
    case H_AFTER:
      if (b.cx.atk == me) { if (my_atk(b, me) && p.w[2] > 0) p.w[2]--; p.w[0] = (i16)(b.cx.sk->cat + 1); }
      break;
    case H_ACT_END:
      if (b.acting == me) {
        if (!b.s[me].acted) break;
        if ((p.w[7] & 2) && p.v[1] > 0) pct_dmg(b, me, o, p.v[1]);
        if (p.w[7] & 3) { const int n = 1 + p.w[5]; Timed* t = find_fx(b, o, X_HUANGGU); if (t) t->a[0] = (i16)std::min(5, t->a[0] + n); else if (P(b, o).hp > 0) mark_fx(b, o, X_HUANGGU, 0, {std::min(5, n)}); }
      }
      break;
    case H_ST_IN: if (b.st.tgt == me) sm2005_evolve_end(b, me, p); break;
  }
}
FX_ON(4443, H_LEAVE) { add_fx(b, me, X_HUANGGU_NEXT, -1, 1, TF_SIDE, {t.a[0]}); }
FX_ON(4444, H_ENTER) {
  const int n = t.a[0]; del_fx(b, me, t);
  for (int i = 0; i < n; i++) { const int v = std::min<int>(std::max(90, frac(b, me, 9, 100)), P(b, me).hp - 1); if (v > 0) fix_dmg(b, opp(me), me, v); }   // 致死时残留 1
}

FX_ON(4448, H_ACT_END) {
  Pet& q = P(b, opp(me)); if (b.s[me].acted && q.hp > 0 && q.sm == 2005 && q.v[0] < 5) q.v[0]++;
  del_fx(b, me, t);
}

// ───── 芳馨·茉蕊儿 1825 ─────
// p.v: 0 灵茉之芯  p.w: 0 本回合对手选择(1 攻击 2 属性)
SOULMARK(1825, hooks({H_ROUND_START, H_CAP, H_ST_TRY, H_DROP_TRY, H_PINK_OUT, H_DEFEATED2}), sm_1825) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: {
      const SkillDef* k = chosen(b, o); p.w[0] = k ? (k->cat != ATTR ? 1 : 2) : 0;
      if (p.w[0] == 1) pp_zero_rand(b, me, o, 1); else if (!k && p.v[0] < 3) p.v[0]++;
    } break;
    case H_CAP: if (p.w[0] == 1 && foe_atk(b, me)) dmg_cap(b, frac(b, me, 1, 3)); break;
    case H_ST_TRY: if (p.w[0] == 2) b.st.immune = 1; break;
    case H_DROP_TRY: if (p.w[0] == 2) b.deny = 1; break;
    case H_PINK_OUT: b.pk.amt = b.pk.amt * (10 + p.v[0]) / 10; break;
    case H_DEFEATED2: add_fx(b, me, X_BLESS_WAIT, -1, 1, TF_SIDE, {p.v[0]}); break;
  }
}
FX_ON(4445, H_ENTER) {
  const int n = t.a[0]; del_fx(b, me, t);
  add_shield(b, me, 500); add_cover(b, me, 500); add_hpmax(b, me, 500);                // 只给临时上限，不回体力（原文；2026-12-28 实战 827 仍是 827）
  add_fx(b, me, X_BLESS, 1 + n, -1, TF_KEEP, {1});
}
FX_ON(4446, H_ST_TRY, H_ENTER, H_LEAVE, H_EXPIRE) {
  if (h == H_ST_TRY) b.st.immune = 1;
  else if (h == H_ENTER) { if (!t.a[0]) { add_hpmax(b, me, 500); t.a[0] = 1; } }      // 下场保留：再出战时重新给上限
  else if (h == H_LEAVE) t.a[0] = 0;                                            // 内核下场时已把超出的上限压回
  else if (t.a[0]) add_hpmax(b, me, -500);
}

// ───── 冰魄·柯尔德 1971 ─────
// p.v: 0 寂杀之魄  p.w: 0 本回合减伤量 1 回合开始时持有魄
static void sushuang_add(B& b, int tgt) {
  Timed* t = find_fx(b, tgt, X_SUSHUANG); if (t) t->a[0] = 200; else add_fx(b, tgt, X_SUSHUANG, -1, -1, TF_SIDE, {200});
}
SOULMARK(1971, hooks({H_HURT, H_ROUND_START, H_SPEED, H_PRE, H_DOWN, H_XDMG, H_AFTER, H_BATTLE_END}), sm_1971) {
  const int o = opp(me);
  switch (h) {
    case H_HURT: if (b.hu.kind == K_TRUE && p.v[0] < 3) p.v[0]++; break;
    case H_ROUND_START: p.w[0] = 0; p.w[1] = p.v[0] > 0; break;
    case H_SPEED: {
      if (const SkillDef* sk = chosen(b, me); !p.w[1] || (sk && sk->cat != ATTR)) b.ign_up[o] = 63;   // 速度结算也无视：无魄时始终，有魄时限攻击技能
      if (!(any_st(b, me) || any_st(b, o))) break;
      const int n = p.v[0] * (any_st(b, me) ? 3 : 1); if (b.prio[o] > 0 && b.prio[o] <= n) b.prio[o] = 0;
    } break;
    case H_PRE: if (my_atk(b, me) || (!p.w[1] && foe_atk(b, me))) b.ign_up[o] = 63; break;   // 无魄时为“自身无视”
    case H_DOWN: if (foe_atk(b, me) && b.cx.dmg > 0) { const i32 x = b.cx.dmg; dmg_cut(b, 60); p.w[0] = (i16)std::min<i32>(30000, p.w[0] + x - b.cx.dmg); } break;
    case H_XDMG: if (b.xd.src == o && b.xd.tgt == me && b.xd.amt > 0) { const i32 k = b.xd.amt * 60 / 100; b.xd.amt -= k; p.w[0] = (i16)std::min<i32>(30000, p.w[0] + k); } break;    // “技能伤害”含属性直接伤害（2026-07-05 修复，opus1221493444979982339）
    case H_AFTER:
      if (my_atk(b, me) && b.cx.hit && has_up(b, o)) {
        const bool frozen = inflict(b, me, o, S_FREEZE) == INF_OK;
        if (!p.w[1] || !frozen) sushuang_add(b, o);
      }
      break;
    case H_BATTLE_END:
      if (p.w[0] > 0 && p.w[0] < 200) { const int v = p.w[0]; true_dmg(b, me, o, v); true_dmg(b, o, me, v); }
      else if (p.w[0] > 200 && p.v[0] > 0) inflict(b, me, o, S_FROSTBITE, 100, 3);
      break;
  }
}
FX_ON(4447, H_CAP, H_XDMG, H_LEAVE, H_DEATH) {                                             // 肃霜之禁：持有者为受限一方
  if (h == H_DEATH) { del_fx(b, me, t); return; }
  if (h == H_CAP) { if (b.cx.atk != me || b.cx.ign_cap || b.cx.dmg <= t.a[0]) return; dmg_cap(b, t.a[0]); }
  else if (h == H_XDMG) { if (b.xd.src != me || b.xd.kind != K_TYPED || b.xd.amt <= t.a[0]) return; b.xd.amt = t.a[0]; }   // 通用锁伤，属性直接伤害也锁（cv41848324）
  else if (!voluntary(b, me) || P(b, me).hp <= 0) return;                                 // 玄武在时主动下场视为驱逐，不减
  const Pet& q = P(b, opp(me)); t.a[0] = (i16)(t.a[0] - std::max(0, 200 - 50 * (q.sm == 1971 ? q.v[0] : 0)));
  if (t.a[0] <= 0) del_fx(b, me, t);
}
}  // namespace seer
