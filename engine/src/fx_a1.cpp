// 第1批·A：圣灵谱尼、帝皇之戎、万霆神律·雷伊、帝皇铠甲、战之狂热·英卡洛斯、圣谕邪魇、圣光灵神、无极圣武、湮灭之主·咤克斯、天启星魂、艾夏拉。
// 近似与未做到的内容见 docs/近似/a1.md。自定义编号只用 4100～4199。
#include "seer.h"
#include "hero_vow.h"
namespace seer {
namespace {
enum A1 {
  A_PLEDGE_1240 = 4100,   // 次数：下 n 次自身技能附加百分比伤害
  A_TAO = 4101,           // 讨（绑定被附加者，下场移除）
  A_LIANZHU = 4102,       // 连诛（下场保留）
  A_NOACT = 4103,         // 无法行动（持有者=无法行动的一方）
  A_NOATK_738 = 4104,     // 对手攻击技能无法造成伤害且命中效果失效
  A_IMM_ATK_T = 4105,     // 回合类：免疫攻击
  A_SEALATK_T = 4106,     // 回合类：对手攻击技能无效
  A_STAR = 4110,          // 辰律（己方）：a0=点数 a1=当回合结束后结算
  A_JIN = 4120, A_MU = 4121, A_SHUI = 4122, A_HUO = 4123,   // 五行印记
  A_SUBMIT_NEXT = 4124,   // 己方：对方下只精灵出战时附加异常 a0（概率 a1）
  A_IMM_PINK_T = 4126,    // 回合类：免疫固定、百分比伤害
  A_REGEN_2528 = 4127, A_PINK_2528 = 4128,
  A_DR50_879 = 4130,      // 下回合受到的攻击伤害减少 50%
  A_HOLY = 4140, A_EVIL = 4141,   // 圣诰 / 邪诲（下场保留，cnt=层数）
  A_ANNI = 4142,          // 湮灭：当回合无法行动与恢复体力
  A_LATE_DISPEL = 4143,   // 回合结束后消除对手回合类效果
  A_X2POWER = 4150,       // 圣光灵神：技能威力翻倍
  A_JIE = 4160, A_QIE = 4161, A_WUZHU = 4162,   // 亮节 / 威怯 / 武诛
  A_SEALANY_T = 4163,     // 回合类：对手技能无效
  A_PAN99 = 4171,         // 回合类：受到的固定、百分比伤害额外减少 99%（星盘）
  A_NOPRIO_2017 = 4170,   // 己方：对方下只出战精灵首回合先制效果失效
};
constexpr int SM_PUNI = 753, SM_RONG = 2149, SM_THUNDER = 2146, SM_ARMOR = 2125, SM_KARL = 879, SM_EVIL = 1764, SM_SAINT = 638, SM_WU = 2009, SM_ZHA = 1973, SM_STARSOUL = 1879, SM_AIXIA = 959;
constexpr int T_SHENYU_FIGHT = 78 /*圣灵 战斗*/, T_FIGHT_NATURE = 74 /*战斗 自然*/, T_MYSTIC_SAMSARA = 123 /*神秘 轮回*/;

int tix(int id) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == id) return i; return 0; }
bool mine(B& b, int me, const Pet& p) { return &p == &P(b, me); }
void heal_full(B& b, int me) { heal_frac(b, me, 1, 1); }
// “不受 PP 限制”只放开指定技能位：整方放开后把其余 PP 为 0 的技能封掉
void free_slots(B& b, int me, unsigned slots) {
  if (!slots || b.ev != me) return;
  b.mk_free[me] = 1; const Pet& p = P(b, me);
  for (int i = 0; i < 5; i++) if (!(slots >> i & 1) && p.pp[i] <= 0) b.mk_seal[me] |= (u8)(1 << i);
}
// 汲取：不受百分比免疫影响的吸取（游戏内以真实伤害显示）
void siphon(B& b, int me, i32 v) { true_dmg(b, me, opp(me), v); heal(b, me, v); }
// 给 side 在场精灵叠一层具名印记（cnt=层数）
void add_layer(B& b, int side, int eid, int cap = 3) {
  if (P(b, side).hp <= 0) return;
  if (Timed* t = find_fx(b, side, eid)) { if (t->cnt < cap) t->cnt++; return; }
  add_fx(b, side, eid, -1, 1, TF_KEEP | TF_MARK);
}
// “无法行动”：绑定对手的印记；对手本回合已出手则从下回合起算
void no_act(B& b, int me, int n) {
  const int o = opp(me); if (P(b, o).hp <= 0 || n <= 0) return;
  add_fx(b, o, A_NOACT, n + (b.s[o].acted ? 1 : 0), -1, TF_MARK);
}
// ───── 咤克斯：魔王咒怨与秒杀 ─────
void zha_add(Pet& p, int n) { p.v[0] = (i16)std::min(999, p.v[0] + n); }
}  // namespace

// ═════════ 通用小积木 ═════════
FX_ON(A_NOACT, H_PHASE) { if (b.acting == me) b.no_act = 1; }
FX_ON(A_NOATK_738, H_PRE) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) b.cx.no_atk = 1; }
FX_ON(A_IMM_ATK_T, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) imm_attack(b); }
FX_ON(A_SEALATK_T, H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat != ATTR) invalid_skill(b); }
FX_ON(A_SEALANY_T, H_VALID) { if (b.cx.atk == opp(me)) invalid_skill(b); }
FX_ON(A_IMM_PINK_T, H_PINK_IMM) { b.pk.immune = 1; }
FX_ON(A_SUBMIT_NEXT, H_OPP_ENTER) {
  const int st = t.a[0], pct = t.a[1]; const bool old = t.a[2]; del_fx(b, me, t);
  const Pet& q = P(b, opp(me)); if (old && q.sm == 128 && !q.v[0]) return;      // 幻影蝶首次出战能免早期击杀控，新的免不了（rpid 273641642769）
  inflict(b, me, opp(me), st, pct);
}

// ═════════ 圣灵谱尼 ═════════
FX_USE(1238) { boost_all(b, me, has_type(b, opp(me), a[1]) ? a[0] : a[0] * 2); }
FX_USE(677) { turns_fx(b, me, 677, a[0]); }
FX_ON(677, H_DMG_PRE) { if (b.cx.atk == me) steal_up(b, me, opp(me)); }
FX_USE(1240) { kill_fx(b, me, 1240, {a[0], a[1]}); }
FX_ON(1240, H_NOT_KILL) { count_fx(b, me, A_PLEDGE_1240, t.a[0], {t.a[1]}); }
FX_ON(A_PLEDGE_1240, H_DMG_PRE) { if (b.cx.atk == me) { const int d = t.a[0]; use_cnt(b, me, t); pct_dmg(b, me, opp(me), frac(b, me, 1, d)); } }

// 753：w0 虚无挡伤待命，w1 轮回已触发（本回合），w2 永恒必先；v0 轮回已用
SOULMARK(753, hooks({H_AFTER, H_BLOCK, H_APPEAR, H_BATTLE_END, H_LETHAL, H_TURN_END, H_ROUND_START, H_FIRST, H_ST_TRY, H_DROP_TRY}), sm_753) {
  const int o = opp(me);
  switch (h) {
    case H_BLOCK: if (p.w[0] && foe_atk(b, me) && b.cx.dmg > 0) { block_dmg(b); p.w[0] = 0; } break;
    case H_AFTER: if (foe_atk(b, me) && b.cx.dealt > 0) p.w[0] = 1; break;
    case H_APPEAR: if (dispel(b, me, o)) count_fx(b, me, BK_FOE_SEAL_ANY, 1, {}, 753); break;   // 龙威绑定自身（cv27106515）
    case H_BATTLE_END: {
      pct_dmg(b, me, o, (p.hpmax - p.hp) / 2);
      heal_frac(b, me, 1, 4);
      for (int k = 0; k < 2; k++) {                    // 随机 2 个 PP 不满的技能（不重复）
        int l[5], n = 0;
        for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] < p.ppmax[i] && !(p.w[3] >> i & 1)) l[n++] = i;
        if (!n) break;
        const int s = l[rnd(b, n)]; pp_add(b, me, s, 1); p.w[3] |= (i16)(1 << s);
      }
      p.w[3] = 0; break;
    }
    case H_LETHAL:
      if (b.le.kind == K_KILL) break;                      // 秒杀是体力调整，不算致命伤害（opus1228100161218019337）
      if (p.w[1]) b.le.keep = 1;
      else if (!p.v[0] && b.s[o].chose && !b.ticked) {      // “当回合保留”：回合结束后的伤害直接死亡（2026-11-13 改动后，cv54329890 评论）
        p.v[0] = 1; p.w[1] = 1; b.le.keep = 1; }
      break;
    case H_TURN_END:
      // 直接写 hp：这是回到操作后的状态而不是恢复体力，不应受禁疗或触发恢复类时点
      if (p.w[1]) { p.w[1] = 0; const Snap& n = b.s[me].snap; p.hp = std::min<i16>(n.hp, p.hpmax); memcpy(p.pp, n.pp, 5); memcpy(p.stage, n.stage, 6); TR("    [%d] 轮回：返回操作后状态，体力 %d", me, p.hp); }
      p.w[2] = 0; break;
    case H_ROUND_START: p.w[2] = P(b, me).hp > P(b, o).hp; break;
    case H_FIRST: if (p.w[2]) must_first(b, me, 1); break;
    case H_ST_TRY: b.st.immune = 1; break;
    case H_DROP_TRY: b.deny = 1; break;
  }
}

// ═════════ 帝皇之戎 ═════════
// v0 主位（0 钺 1 御）v1 副位空缺 v2 副位钺的伤害计数 v4 副位体力 v5..v9 副位 PP
namespace {
int role(B& b, int me) { const Pet& p = P(b, me); return p.sm == SM_RONG ? p.v[0] : -1; }
void role_stat(Pet& p, int r, int sign) { p.st[r == 0 ? ATK : SPEED] += (i16)(100 * sign); }
bool tao_or_lz(B& b, int side) { return find_fx(b, side, A_TAO) || find_fx(b, side, A_LIANZHU); }
// 两个形态共用体力上限：上限下降时副位存的体力 v[4] 要一起压到上限内，否则换位后体力超过上限
void rong_cap(Pet& q) { if (q.sm == SM_RONG) q.v[4] = std::min(q.v[4], q.hpmax); }
void sub_takeover(B& b, int me, Pet& p) {
  role_stat(p, p.v[0], -1); p.v[0] ^= 1; role_stat(p, p.v[0], 1); p.v[1] = 1;
  revive(b, me, p.v[4], false); for (int i = 0; i < 5; i++) p.pp[i] = (i8)p.v[5 + i];
  if (Timed* t = find_fx(b, me, 2581)) del_fx(b, me, *t);   // 第五给的最优系别不随副位接替（rpid 314905879345，2026-09-24）
}
}  // namespace
SOULMARK(2149, hooks({H_LEAVE, H_GAME_START, H_PRIO, H_UP, H_AFTER, H_NEW_END, H_APPEAR, H_DEATH, H_BLOCK, H_PRE, H_USE_END, H_MASK, H_HURT}), sm_2149, hooks({H_GAME_START}), hooks({H_AFTER, H_HURT})) {   // w0：对手这一下攻击打中时自己还有体力
  const int o = opp(me);
  if (h == H_GAME_START) {
    p.v[0] = &p == &b.s[me].pet[0] ? 0 : 1; role_stat(p, p.v[0], 1);
    p.v[4] = p.hpmax; for (int i = 0; i < 5; i++) p.v[5 + i] = p.ppmax[i];
    return;
  }
  const bool sub = !p.v[1];
  switch (h) {
    case H_LEAVE: p.v[2] = 0; break;                     // 伤害记录下场清空（官方 2026-11-20 修复）
    case H_PRIO: { const SkillDef* sk = chosen(b, me); if (p.v[0] == 0 && sk && sk->cat != ATTR) b.prio[me]++; break; }
    case H_UP: if (p.v[0] == 0 && my_atk(b, me)) b.cx.up += 50; break;
    case H_AFTER:
      // 被这一下打死也照样反（实战 5 次：、、、、）；先被别的伤害打到 0 时，副位还在则攻击落空、不反，副位已空仍反
      if (p.v[0] == 1 && foe_atk(b, me) && b.cx.dealt > 0 && (p.w[0] || !sub)) true_dmg(b, me, o, b.cx.dealt);
      p.w[0] = 0;
      if (my_atk(b, me) && p.hp > 0) {
        if (sub && b.cx.hit && P(b, o).hp > 0 && !find_fx(b, o, A_TAO)) mark_fx(b, o, A_TAO);   // “副位没有空缺时”＝副位还在
        Side& s = b.s[o];                                // 连诛：场下的持有者受到最大体力 1/8 真实伤害
        for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == A_LIANZHU && s.fx[i].who >= 0 && s.fx[i].who != s.act) {
          Pet& q = s.pet[s.fx[i].who]; if (!alive(q) || q.hp <= 1) continue;
          bench_hurt(b, me, o, s.fx[i].who, q.hpmax / 8, 1);
        }
      }
      break;
    case H_HURT: if (b.hu.kind == K_ATK && b.hu.src == o) p.w[0] = 1; if (p.v[0] == 1 && b.hu.kind == K_TYPED && b.hu.src == o && b.hu.amt > 0 && p.hp > 0) true_dmg(b, me, o, b.hu.amt); break;      // 御主位的弹伤也响应属性直接伤害（opus1253455135549423620）
    case H_USE_END: if (my_atk(b, me) && b.cx.dealt == 0 && find_fx(b, o, A_TAO)) {
      const i32 before = b.s[o].pink_taken; pct_max(b, me, o, 1, 2);
      if (p.v[0] == 1 && sub) p.v[2] = (i16)std::max<i32>(-30000, p.v[2] - (b.s[o].pink_taken - before));   // 讨印记的粉伤不算进 300（rpid 315004867441，2026-09-25）
    } break;
    case H_BLOCK: if (sub && foe_atk(b, me) && b.cx.crit && b.cx.dmg > 0) block_dmg(b); break;
    case H_PRE: if (sub && my_atk(b, me)) b.cx.ign_shield = 1; break;
    case H_NEW_END:                                      // 在异常回合数扣减之前：实战里这里挂上的异常、抵抗当回合就扣 1（，：异常抵抗、睡眠剩 1 而不是 2）
      if (p.v[0] == 1 && sub) {                          // 钺任副位：每造成 300 点伤害附加 1 种控制异常（余数累计）
        p.v[2] = (i16)std::min<i32>(30000, p.v[2] + b.s[me].atk_dealt + b.s[o].pink_taken + b.s[o].true_taken);
        while (p.v[2] >= 300) { p.v[2] -= 300; rand_st(b, me, 1, 100, ST_CTRL & ~ST_LIMIT); }          // 原文：非限制类的控制类异常
      }
      break;
    case H_APPEAR:
      if (p.v[0] == 0 && sub) { cure(b, me); cure(b, o); plain(react_fx(b, me, E_IMM_ST, 2, {}, 2149)); plain(turns_fx(b, me, BK_PRIO, 2, {2}, 2149)); }
      break;
    case H_DEATH:                                        // 双方行动流程内死亡都由副位接替，回合结束时及以后受到的致死伤害主副同时死亡（opus1253455135549423620，2026-09-29 修复）
      if (sub && b.stepno < 2) sub_takeover(b, me, p);
      break;
    case H_MASK: {
      unsigned m = 0; for (int i = 0; i < 5; i++) if (p.sk[i] && has_eff(&SK[p.sk[i]], 2582)) m |= 1u << i;
      free_slots(b, me, m); break;
    }
  }
}
FX_ON(A_LIANZHU, H_HEAL_IN) { if (b.hl_tgt == me && P(b, opp(me)).sm == SM_RONG) b.heal_block = 1; }
NOOP(2582)   // “选择不受 PP 限制”由 2149 的 H_MASK 处理

FX_USE(1343) { if (dispel(b, me, opp(me))) count_fx(b, me, 1343, a[0]); }
FX_ON(1343, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); use_cnt(b, me, t); heal(b, me, v); } }
FX_USE(2587) { const int k = cure(b, opp(me)); if (k) no_act(b, me, a[1] * (k / std::max<int>(1, a[0]))); }
FX_USE(2583) {
  const int o = opp(me), r = role(b, me); const bool m = tao_or_lz(b, o);
  if (r == 0) react_fx(b, me, E_SEAL_ATTR_T, 1 + m, {}, 2583);
  else if (r == 1) inflict(b, me, o, m ? S_PALSY : S_TIRED, 100, 1);
}
FX_USE(663) { add_fx(b, me, 663, a[0], -1, TF_ROUND, {a[1], a[2]}); }                                     // 后出手不延长（图标 154，2026-12-28 实战 6 次）
FX_ON(663, H_PRE) { if (foe_atk(b, me)) inflict(b, me, opp(me), t.a[1], t.a[0]); }   // 对手的攻击技能一出手就触发，早于它的“消除回合类效果”（2026-12-28 实战 6 次：疲惫都在行动前节点出现，、、、、）
FX_USE(738) { bind_fx(b, me, 738, a[0], {a[1]}); }   // 同 1717：挂在对手身上、触发一次；结果（750）也在对手身上
FX_ON(738, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) { const int n = t.a[0]; del_fx(b, me, t); bind_next(b, me, A_NOATK_738, n); } }
FX_USE(2580) {
  bool ok = false;
  if (role(b, me) == 0) ok = cure(b, me) > 0; else if (role(b, me) == 1) ok = clear_up(b, me, opp(me)) > 0;
  if (ok) bind_next(b, me, BK_NO_SWITCH, a[0], {}, 2580);                                     // 当回合已经选完动作，先后手都顺延（图标 829，2026-12-28 实战 9 次）
}
FX_USE(2586) { count_fx(b, me, 2586, a[0], {a[1]}); }
FX_ON(2586, H_PRE, H_AFTER) { if (my_atk(b, me)) { if (h == H_PRE) { if (t.a[0] >= 100) b.cx.ign_down = 1; } else use_cnt(b, me, t); } }
FX_WHILE(2588, H_UP) {
  if (fx_ok(b) && b.cx.acted_first) b.cx.up += (std::max<int>(a[3], a[0] - a[2] * (P(b, me).enters / std::max<int>(1, a[1]))));
}
FX_USE(1549) { if (!acted_first(b, me)) next_fx(b, me, 1549, 1, {a[0]}); }
FX_ON(1549, H_PRIO) { const SkillDef* sk = chosen(b, me); if (sk && sk->cat != ATTR) b.prio[me] += t.a[0]; }
FX_USE(1054) { if (reverse_down(b, me)) inflict(b, me, opp(me), a[0]); }
FX_WHILE(2589, H_BLOCK, H_AFTER) {
  const int r = role(b, me);
  if (h == H_BLOCK) { if (b.cx.atk == me && r == 1) b.cx.dmg = 0; }
  else if (fx_ok(b) && r == 0 && b.cx.atk == me && b.cx.dealt > 0) heal(b, me, b.cx.dealt, true);   // 主动的伤害后续航 0 血也触发（opus1253455135549423620）
}
FX_USE(2584) { kill_fx(b, me, 2584); }
// 瀚宇星皇作为额外精灵加入：额外精灵不占出战栏位、不参与切换、不计存活（bwiki“额外精灵”、cv43726667），留下的是持续的星皇之赐（a0=1 表示来自额外精灵，回合末它照样指定一次在场精灵），没有星皇之佑；仍会被帝皇侠、薇尔诗挡住（cv53160604）
constexpr int GIFT_FX = 4532;                             // fx_b2：星皇之赐
FX_ON(2584, H_KILL) {
  const Side& s = b.s[me]; for (int i = 0; i < s.n; i++) if (s.pet[i].id == 3291 && !s.pet[i].gone) return;
  if (!find_fx(b, me, GIFT_FX)) { add_fx(b, me, GIFT_FX, -1, -1, TF_SIDE | TF_MARK, {1}); TR("    [%d] 瀚宇星皇作为额外精灵加入", me); }
}
FX_USE(2581) {
  const int r = role(b, me); if (r < 0) return;
  Pet& p = P(b, me);
  if (!p.v[1]) {                                          // 交换主副位（体力、PP 各自独立）
    role_stat(p, p.v[0], -1); p.v[0] ^= 1; role_stat(p, p.v[0], 1);
    rong_cap(p); std::swap(p.hp, p.v[4]); for (int i = 0; i < 5; i++) { const i16 x = p.pp[i]; p.pp[i] = (i8)p.v[5 + i]; p.v[5 + i] = x; }
  }
  count_fx(b, me, 2581, p.v[0] == 0 ? a[0] : a[1], {tix(p.v[0] == 0 ? T_SHENYU_FIGHT : T_FIGHT_NATURE)});
}
FX_ON(2581, H_POWER, H_AFTER) {
  if (!my_atk(b, me)) return;
  if (h == H_POWER) { const int d = P(b, opp(me)).type; b.cx.eff = std::max({b.cx.eff, best_mul(b.cx.type, d), best_mul(t.a[0], d)}); }     // 两个双属性都拆开，共 5 个系别里取最高（opus1257052900811603971）
  else if (!has_eff(b.cx.sk, 2581)) use_cnt(b, me, t);
}
FX_USE(2585) {
  const int o = opp(me);
  if (find_fx(b, o, A_TAO)) react_fx(b, me, A_IMM_ATK_T, a[0]);
  if (find_fx(b, o, A_LIANZHU)) { imm_atk_n(b, me, a[1]); count_fx(b, me, E_IMM_ST_N, a[2]); }
}

// ═════════ 万霆神律·雷伊 ═════════
// v0 点亮的雷辰 v1 回满已用 v2 觉醒剩余回合；w0 对手提升项数 w1 秒杀对象(下标+1) w2 对手无提升
namespace {
bool all_thunder(const Pet& p) {
  int n = 0;
  for (int i = 0; i < 5; i++) if (p.sk[i]) { const int id = SK[p.sk[i]].id; if (id != 38536 && id != 29455 && id != 29456 && id != 38537 && id != 38538 && id != 10171 && id != 20085) return false; n++; }
  return n > 0;
}
int star_of(B& b, int me) { Timed* t = find_fx(b, me, A_STAR); return t ? t->a[0] : 0; }
int lit_of(B& b, int me) { return P(b, me).v[0] + star_of(b, me); }
void gain_star(B& b, int me) {
  Timed* t = find_fx(b, me, A_STAR); if (!t) t = &add_fx(b, me, A_STAR, -1, -1, TF_SIDE | TF_MARK, {0, 0});
  if (t->a[0] < 4) t->a[0]++;
  t->a[1] = 1; TR("    [%d] 辰律 %d", me, t->a[0]);
}
void use_lit(B& b, int me) { Pet& p = P(b, me); if (p.v[0] > 0) p.v[0]--; else if (Timed* t = find_fx(b, me, A_STAR)) if (t->a[0] > 0) t->a[0]--; }
}  // namespace
FX_ON(A_STAR, H_TURN_END) {
  if (!t.a[1]) return;
  t.a[1] = 0; const int o = opp(me); dispel(b, me, o); clear_up(b, me, o); inflict(b, me, o, S_PARA);
}
SOULMARK(2146, hooks({H_SPEED, H_ST_OUT, H_AFTER, H_ROUND_START, H_PRIO, H_BATTLE_END, H_TURN_END, H_ST_TRY, H_DROP_TRY, H_POWER, H_PRE, H_VALID, H_ONHIT, H_MASK, H_LEAVE}), sm_2146, hooks({H_ST_OUT}), hooks({H_AFTER})) {
  const int o = opp(me);
  if (h == H_ST_OUT) {                                    // 场下：对手执行低于自身体力百分比的异常附加
    if (const Timed* x = find_fx(b, me, A_HOLY); x && x->a[1]) return;
    if (b.st.src == o && b.st.tgt == me && !mine(b, me, p) && all_thunder(p) && b.st.pct > 0 && b.st.pct * p.hpmax < p.hp * 100) gain_star(b, me);
    return;
  }
  const bool awake = p.v[2] > 0;
  switch (h) {
    case H_AFTER:
      if (!my_atk(b, me)) break;
      if (awake && b.cx.dealt > 0) heal(b, me, b.cx.dealt, true);                // 主动的伤害后续航 0 血也触发（opus1253455135549423620）
      if (p.hp <= 0) break;
      if (p.w[1] == b.s[o].act + 1 && P(b, o).hp > 0) { p.w[1] = 0; kill(b, me, opp(me)); }
      for (int i = 0; i < p.w[0]; i++) fix_dmg(b, me, o, 70);
      if (all_thunder(p) && P(b, o).hp > 0 && p.hp > 0 && inflict(b, me, o, S_PARA, p.hp * 100 / p.hpmax) != INF_OK) {
        const i32 v = P(b, o).hp * 70 / 100;              // 只看对手当前体力
        pct_dmg(b, me, o, v); if (b.pk.immune) siphon(b, me, v); else heal(b, me, v);   // 吸取恢复名义数值（官方名词解释 2026-01-10）
      }
      break;
    case H_ROUND_START: {
      int k = 0; for (int i = 0; i < 6; i++) k += P(b, o).stage[i] > 0;
      p.w[0] = (i16)k; p.w[2] = k == 0;
      Pet& q = P(b, o);                                   // 场上对手的雷辰与辰律转化为自身雷辰
      if (q.sm == SM_THUNDER) { p.v[0] = (i16)std::min(4, p.v[0] + q.v[0]); q.v[0] = 0; }
      if (q.sm == 1966 && q.v[0] > 0) { p.v[0] = (i16)std::min(4, p.v[0] + q.v[0]); for (int i = 0; i < 5; i++) q.v[i] = 0; }      // 怒雷点亮的雷辰也能转化（opus1251514686552145937）
      if (Timed* t = find_fx(b, o, A_STAR)) { p.v[0] = (i16)std::min(4, p.v[0] + t->a[0]); t->a[0] = 0; }
      break;
    }
    case H_PRIO: { const SkillDef* sk = chosen(b, me); if (p.w[2] && sk && sk->cat != ATTR) b.prio[me]++; if (awake) b.prio[me]++; break; }
    case H_BATTLE_END:
      if (!p.v[1] && p.hp > 0 && p.hp * 3 < p.hpmax) {
        p.v[1] = 1; heal_full(b, me); dispel(b, me, o); clear_shield(b, o); p.v[0] = 4;
      }
      break;
    case H_TURN_END:
      if (p.v[2] > 0) { if (--p.v[2] == 0) { p.v[0] = 0; if (Timed* t = find_fx(b, me, A_STAR)) t->a[0] = 0; } }
      else if (p.hp > 0 && lit_of(b, me) >= 4) { cure(b, me); clear_down(b, me); p.v[2] = 3; TR("    [%d] 进入觉醒状态", me); }
      break;
    case H_SPEED: if (awake && b.prio[o] > 0) b.prio[o] = 0; break;               // 觉醒状态：无视对手先制等级（术语表）
    case H_ST_TRY: if (awake) b.st.immune = 1; break;
    case H_DROP_TRY: if (awake) b.deny = 1; break;
    case H_POWER: if (awake && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_PRE: if (awake && b.cx.atk == me) b.cx.must_hit = 1; if (p.w[2] && my_atk(b, me)) down_cap(b, 30); break;
    case H_VALID: if (awake && b.cx.atk == me) b.force_hit(); break;             // 觉醒“命中效果强制生效”＝强制执行：被盔挡下照样执行效果，变威力的招还会重新打出伤害（实战 ，裂阳圣耀破了尤纳斯的盔）
    case H_ONHIT: if (awake && b.cx.atk == me) b.cx.fx_off = 0; break;
    case H_MASK: if (awake) free_slots(b, me, 31); break;
    case H_LEAVE: p.v[0] = p.v[2] = 0; break;                                    // 雷辰、觉醒状态下场不保留（作者 2026-10-25、2026-08-28“没写本场战斗就默认下场重置”）
  }
}
FX_USE(794) { if (clear_up(b, me, opp(me))) react_fx(b, me, 794, a[0]); }
FX_ON(794, H_BLOCK) { if (foe_atk(b, me)) block_dmg(b); }
FX_MISS(2570) { if (b.cx.invalid || b.cx.dodge) { dispel(b, me, opp(me)); heal_full(b, me); } }
FX_USE(2576) { add_fx(b, me, 2576, a[0], -1, TF_ROUND, {a[1]}); }                        // 后出手不延长（、图标 4→3）
FX_ON(2576, H_PINK_IN) { b.pk.amt = std::min<i32>(b.pk.amt, t.a[0]); }
FX_USE(1200) { add_fx(b, me, 1200, a[0], -1, TF_ROUND, {a[1], a[2]}); }                 // 后出手不延长（同上两步图标 385）
FX_ON(1200, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) dispel(b, me, opp(me)); }
FX_USE(1834) { count_fx(b, me, 1834, a[0], {a[1], a[2]}); }
FX_ON(1834, H_CAP) {
  if (!foe_atk(b, me) || b.cx.dmg <= 0) return;
  const int cap = t.a[0], pct = t.a[1]; use_cnt(b, me, t);
  if (b.cx.dmg > cap && !b.cx.ign_cap) { const int over = b.cx.dmg - cap; b.cx.dmg = cap; pct_dmg(b, me, opp(me), over * pct / 100); }
}
FX_WHILE(2430, H_AFTER) { if (fx_ok(b) && b.cx.atk == me && b.cx.dealt == 0) { dispel(b, me, opp(me)); inflict(b, me, opp(me), a[0]); } }
FX_USE(2571) { kill_fx(b, me, 2571); }
FX_ON(2571, H_NOT_KILL) { if (lit_of(b, me) > 0) { use_lit(b, me); P(b, me).w[1] = (i16)(b.s[opp(me)].act + 1); } }
FX_USE(2572) { kill_fx(b, me, 2572); }
FX_ON(2572, H_KILL) { inflict(b, me, me, S_LEIJIE); gain_star(b, me); }
FX_WHILE(2573, H_POWER) { if (b.cx.atk == me && lit_of(b, me) > 0) b.cx.power += 160; }
FX_USE(1885) { drain_pct(b, me, 1, a[0]); if (b.pk.immune) inflict(b, me, opp(me), a[2], a[1]); }
FX_USE(2574) { add_fx(b, me, 2574, a[0] + late_use(b, me), -1, TF_SIDE | TF_LOCK); }   // 双方效果，不会被断回合（opus1251889383786676260）；判定见 bench_mute
FX_ON(2574, H_EXPIRE) {}
FX_USE(2591) { kill_fx(b, me, 2591, {a[0], a[1]}); }
FX_ON(2591, H_NOT_KILL) { pp_add_all(b, me, t.a[0]); next_fx(b, me, 693, 1, {t.a[1]}, 2591); }
FX_USE(2017) { kill_fx(b, me, 2017); }
FX_ON(2017, H_KILL) { add_fx(b, me, A_NOPRIO_2017, -1, 1, TF_SIDE); }
FX_ON(A_NOPRIO_2017, H_SPEED) {
  const int o = opp(me);
  if (P(b, o).fresh == 2) { b.prio[o] = std::min<i16>(b.prio[o], 0); use_cnt(b, me, t); }
}

// ═════════ 帝皇铠甲 ═════════
namespace {
void mark5(B& b, int side, int eid) { add_fx(b, side, eid, 5, -1, TF_SIDE | TF_MARK); }
int wuxing_kinds(B& b, int least = 1) { int k = 0; for (int e = A_JIN; e <= A_HUO; e++) for (int s = 0; s < 2; s++) if (const Timed* t = find_fx(b, s, e); t && (t->turns < 0 || t->turns >= least)) { k++; break; } return k; }
}  // namespace
FX_ON(A_JIN, H_PP_ZERO) { if (b.ev2 == me) { Pet& p = P(b, me); p.pp[b.ev] = (i8)std::min<int>(5, p.ppmax[b.ev]); } }
FX_ON(A_MU, H_ST_OUT) { if (b.st.src == me && b.st.tgt != me && b.st.pct >= 0 && b.st.pct <= 50) b.st.pct = 0; }
FX_ON(A_SHUI, H_EXPIRE) {}                                 // 判定在 core.cpp 的 bench_ally / ally_mute
FX_ON(A_HUO, H_PRE) { if (my_atk(b, me)) down_cap(b, 50); }   // 唯一最高的异常抗性提升至 100%：判定在 core.cpp 的 resist
SOULMARK(2125, hooks({H_PP_ZERO, H_ST_OUT, H_AFTER, H_APPEAR}), sm_2125, hooks({H_PP_ZERO, H_ST_OUT, H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_PP_ZERO: if (b.ev2 == me) { mark5(b, me, A_JIN); pp_add(b, me, b.ev, 5); } break;
    case H_ST_OUT: if (b.st.src == o && b.st.tgt == me && b.st.pct >= 0 && b.st.pct <= 50 && !find_fx(b, o, A_MU)) { mark5(b, o, A_MU); b.st.pct = 0; } break;   // 近似：触发当次即生效
    case H_AFTER:                                        // 挡伤、减到 0 算；盔（免疫攻击技能）、“无法造成攻击伤害”、臣服、被护盾抵消的不算（rpid 309468825361、309826234241）
      if (my_atk(b, me) && b.cx.hit && b.cx.dmg == 0 && !b.cx.no_atk && !has_st(b, me, S_SUBMIT)) mark5(b, me, A_HUO);
      break;
    case H_APPEAR: {
      if (!mine(b, me, p)) break;
      const int had = wuxing_kinds(b, 2), k = had ? 4 - had : 0;      // 挂之前已有印记时，每新增 1 种触发 1 项：已有 1 种时收益最大（opus1233670523376893959）。只剩 1 回合的不算已有（只有一例：火土剩 1，登场什么都没触发；其余 13 次剩 3 以上都算）
      mark5(b, me, A_JIN); mark5(b, o, A_MU); mark5(b, o, A_SHUI); mark5(b, me, A_HUO);
      u8 L[] = {S_PARA, S_INFECT, S_FREEZE, S_ASH, S_STONE};             // 每新增 1 种印记附加 1 种、互不重复，和那一项消没消掉无关（2026-12-28 全部录像 14 次登场，13 次种数都等于新增数；没附上的算技能无效回合）
      int fail_st = 0, fail_item = 0;
      for (int i = 0; i < k; i++) {
        const bool ok = i == 0 ? dispel(b, me, o) > 0 : i == 1 ? clear_up(b, me, o) > 0 : cure(b, me) > 0;
        if (!ok) fail_item++;
        const int r = i + rnd(b, 5 - i); std::swap(L[i], L[r]);
        if (inflict(b, me, o, L[i]) != INF_OK) fail_st++;
      }
      if (fail_st) plain(bind_fx(b, me, A_SEALANY_T, fail_st, {}, 2125));   // 绑定对手（同上）
      if (fail_item) heal(b, me, 100 * fail_item);
      break;
    }
  }
}
FX_USE(2530) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) cure(b, me); }
FX_USE(879) { if (dispel(b, me, opp(me))) heal_full(b, me); }
FX_USE(453) { if (clear_up(b, me, opp(me))) inflict(b, me, opp(me), a[0]); }
FX_USE(1818) { react_fx(b, me, 1818, a[0]); }
FX_ON(1818, H_PINK_IMM) { b.pk.reflect = 1; }
FX_USE(2529) { react_fx(b, me, 2529, a[0], {a[1]}); }
FX_ON(2529, H_PHASE) { if (b.acting == opp(me) && has_st(b, opp(me), t.a[0])) b.no_act = 1; }
FX_MISS(1803) {
  if (b.cx.hit && !b.cx.invalid && !b.cx.dodge) return;       // 被闪避、单纯未命中都算无效；命中但命中效果失效不算。千华觅月歌命中 0、必定走这里（，opus881360154234191936）
  const bool low = hp_below(b, me, 1, 2), high = hp_above(b, me, 1, 2);
  heal(b, me, frac(b, me, 1, 3) * (low ? 2 : 1));
  bind_fx(b, me, BK_ATTR_FX_OFF, 2 + high, {}, 1803);
}
FX_USE(2162) { add_fx(b, me, 2162, -1, -1, 0, {a[0]}); }
FX_ON(2162, H_KILL) { add_fx(b, me, A_SUBMIT_NEXT, -1, -1, TF_SIDE, {t.a[0], 100}); del_fx(b, me, t); }
FX_USE(2316) { react_fx(b, me, 2316, a[0]); }
FX_ON(2316, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid && (has_down(b, me) || has_down(b, opp(me)))) imm_attack(b); }
FX_USE(2171) { const int k = sum_down(b, me); if (k) drain_fix(b, me, a[0] * k * (has_up(b, opp(me)) ? 2 : 1)); }
FX_USE(2532) {                                             // 场下受伤量由 core 的 bench_hurt 记在携带者的 v[6]（帝皇铠甲 2125、极度冰凌 2141）
  const Pet& p = P(b, me); if (p.sm != SM_ARMOR && p.sm != 2141) return;
  const int v = std::min(a[1] * (p.v[6] / std::max<int>(1, a[0])), frac(b, opp(me), a[2], 100)); if (v <= 0) return;
  true_dmg(b, me, opp(me), v);
  for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, v);
}
FX_WHILE(2531, H_UP) { if (fx_ok(b) && b.cx.atk == me) b.cx.up += a[0] * wuxing_kinds(b); }
FX_USE(2527) {
  int sum = 0;
  for (int s = 0; s < 2; s++) for (int e = A_JIN; e <= A_HUO; e++) if (Timed* t = find_fx(b, s, e)) sum += t->turns;
  const int turns = sum / std::max<int>(1, a[0]) * a[1];
  if (turns > 0) add_fx(b, me, A_IMM_PINK_T, turns + late_use(b, me), -1, TF_SIDE, {}, 2527);      // “己方 n 回合内”：换人后接着算、消回合清不掉（图标 889：，）
}
FX_USE(2040) { react_fx(b, me, 2040, a[0], {a[1], a[2]}); }
FX_ON(2040, H_OPP_ENTER) { const int o = opp(me); if (voluntary(b, o)) inflict(b, me, o, t.a[1], t.a[0]); }
FX_USE(2528) { kill_fx(b, me, 2528, {a[0], a[1]}); }
FX_ON(2528, H_KILL) { add_fx(b, me, A_REGEN_2528, -1, -1, 0, {t.a[0], t.a[1]}); }
FX_ON(A_REGEN_2528, H_ROUND_START) {
  const int den = std::max<int>(1, t.a[0]), pct = t.a[1]; del_fx(b, me, t);
  const int v = heal_frac(b, me, 1, den);
  count_fx(b, me, A_PINK_2528, 1, {v * pct / 100});
}
FX_ON(A_PINK_2528, H_AFTER) { if (my_atk(b, me)) { const int v = t.a[0]; use_cnt(b, me, t); pct_dmg(b, me, opp(me), v); } }

// ═════════ 战之狂热·英卡洛斯 ═════════
// v0 圣战祝福已用；w0 本回合锁血中
void bless_879(B& b, int me) { const int o = opp(me); pct_dmg(b, me, o, P(b, me).hpmax / 2); clear_up(b, me, o); dispel(b, me, o); }   // 圣战祝福：“恢复 1/2”就是保留下来的体力
SOULMARK(879, hooks({H_GAME_START, H_POWER, H_ST_TRY, H_AFTER, H_LETHAL, H_USE_END}), sm_879, hooks({H_GAME_START}), hooks({H_AFTER, H_USE_END})) {   // v0 免死已触发 w0 免死有效到第几回合
  const int o = opp(me);
  auto bless = [&] { if (b.hold) b.held |= (u8)(1 << me); else bless_879(b, me); };
  switch (h) {
    case H_GAME_START: p.r_fix = (i8)std::min(100, p.r_fix + 15); p.r_pct = (i8)std::min(100, p.r_pct + 15); break;
    case H_POWER: if (foe_atk(b, me)) b.cx.eff = std::min(b.cx.eff, 2.f); break;
    case H_ST_TRY: b.st.immune = 1; break;
    case H_AFTER:
      if (!foe_atk(b, me)) break;                                                     // 被这一下打死也照样触发（2026-12-28 实战两次）
      if (b.cx.dealt < 280) {
        int ix[6] = {0, 1, 2, 3, 4, 5};
        for (int k = 0; k < 3; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); boost(b, me, ix[k], 1); }
        pp_zero_rand(b, me, o, 1);
      } else if (b.cx.dealt > 280) {
        int ix[6] = {0, 1, 2, 3, 4, 5};
        for (int k = 0; k < 3; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); drop(b, me, o, ix[k], 1); }
        plain(next_fx(b, me, A_DR50_879, 1));
      }
      break;
    case H_LETHAL:
      if (old_guard(b, p.v[0], p.w[0], p.hpmax / 2) == 1) bless();
      break;
    case H_USE_END: if (old_guard_zero(b, me, p.v[0], p.w[0], p.hpmax / 2)) bless(); break;
  }
}
FX_ON(A_DR50_879, H_DOWN) { if (foe_atk(b, me)) b.cx.down += 50; }
FX_USE(970) {
  const int o = opp(me); i8 u[6]; memcpy(u, P(b, o).stage, 6);
  if (reverse_up(b, me, o)) { for (int i = 0; i < 6; i++) if (u[i] > 0) drop(b, me, o, i, u[i]); next_fx(b, me, BK_PRIO, 1, {a[0]}, 970); }
  else clear_up(b, me, o);
}
FX_WHILE(101, H_AFTER) { if (fx_ok(b) && b.cx.atk == me && b.cx.dealt > 0) heal(b, me, b.cx.dealt * a[0] / 100, true); }   // 0 血可触发（节点总表 04[106]）
FX_USE(922) { turns_fx(b, me, 922, a[0]); }
FX_ON(922, H_NEW_END) {
  i8 u[6]; memcpy(u, P(b, me).stage, 6);
  if (clear_down(b, me)) for (int i = 0; i < 6; i++) if (u[i] < 0) drop(b, me, opp(me), i, -u[i]);
}
FX_USE(1013) { int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0; if (const int v = k / std::max<int>(1, a[0]) * a[1]; v > 0) { reshield(b, me, 1013, v); add_fx(b, me, 1013, -1, -1, 0, {}); } }
FX_ON(1013, H_SHIELD_LOST) { del_fx(b, me, t); }
FX_USE(1336) { turns_fx(b, me, 1336, a[0], {a[1]}); }
FX_ON(1336, H_DMG_PRE) { if (b.cx.atk == me) pct_dmg(b, me, opp(me), (P(b, me).hpmax + panel_val(b, me, ATK)) * t.a[0] / 100); }
FX_USE(1751) { reshield(b, me, 1751, a[0]); add_fx(b, me, 1751, -1, -1, 0, {a[1], a[2], a[3]}); }
FX_ON(1751, H_SHIELD_LOST) { const int d = t.a[0], pct = t.a[1], st = t.a[2]; del_fx(b, me, t); fix_dmg(b, me, opp(me), d); inflict(b, me, opp(me), st, pct); }
FX_USE(2353) {
  const int s = b.s[me].shield;
  if (s > 0) { clear_shield(b, me); fix_dmg(b, me, opp(me), s); }
  else { const int v = cost_hp(b, me, frac(b, me, a[0], 100)); fix_dmg(b, me, opp(me), v); }
}
FX_WHILE(2350, H_FLOOR, H_AFTER) {
  if (b.cx.atk != me || !fx_ok(b)) return;
  if (h == H_FLOOR) {
    const bool nodown = !has_down(b, opp(me)); b.cx.v[0] = nodown;
    const i32 v = (P(b, me).hpmax - P(b, me).hp) * a[0] / 100 * (nodown ? 2 : 1);
    b.cx.floor = std::max(b.cx.floor, v);
  } else if (b.cx.v[0] && b.cx.dealt > 0) heal(b, me, b.cx.dealt, true);
}

// ═════════ 圣谕邪魇 ═════════
// v0 形态（0 圣谕 1 邪魇）v1 对手上回合攻击伤害；w0 下次攻击强化
namespace {
int form(B& b, int me) { return P(b, me).v[0]; }
void mark_form(B& b, int me, bool opposite) { add_layer(b, opp(me), (form(b, me) ^ (int)opposite) ? A_EVIL : A_HOLY); }
bool annihilate(B& b, int me) {
  const int o = opp(me);
  Timed* x = find_fx(b, o, A_HOLY); Timed* y = find_fx(b, o, A_EVIL);
  if (!x || !y || x->cnt <= x->a[0] || y->cnt <= y->a[0] || P(b, o).hp <= 0) return false;   // a0：已响应过湮灭、待扣的层数
  x->a[0]++; y->a[0]++; TR("    [%d] 湮灭", o);
  add_fx(b, o, A_ANNI, 1, -1, 0);
  true_dmg(b, me, o, 238);
  return true;
}
void switch_form(B& b, int me, int f) { Pet& p = P(b, me); if (p.sm != SM_EVIL || p.v[0] == f) return; p.v[0] = (i16)f; p.w[0] = 1; TR("    [%d] 切换为%s形态", me, f ? "邪魇" : "圣谕"); }
}  // namespace
FX_ON(A_ANNI, H_PHASE, H_HEAL_IN) {
  if (h == H_PHASE) { if (b.acting == me) b.no_act = 1; }
  else if (b.hl_tgt == me) b.heal_block = 1;
}
static void annihilated_expire(B& b, int me, Timed& t) {                        // 回合结束时扣掉响应过湮灭的层数（rpid 273642448033）
  for (int k = t.a[0]; k > 0; k--) { const bool last = t.cnt <= 1; t.a[0]--; use_cnt(b, me, t); if (last) break; }
}
FX_ON(A_HOLY, H_AFTER, H_NEW_END) {
  if (h == H_NEW_END) { annihilated_expire(b, me, t); return; }
  if (!foe_atk(b, me) || !b.cx.hit) return;
  const int n = t.cnt; const bool dec = b.cx.dealt > b.cx.sk->power;                     // 技能原本的威力（cv26878785）
  // a1：正在由身上的圣诰附加疲惫。执行方是带着圣诰的这一方，不算对手执行，场下雷伊不得辰律（ 4 次：对面雷伊上场后没有雷辰可转化）
  auto self = [&](int v) { if (Timed* x = find_fx(b, me, A_HOLY)) x->a[1] = (i16)v; };
  self(1); for (int i = 0; i < n; i++) inflict(b, opp(me), me, S_TIRED, 70); self(0);
  if (dec) use_cnt(b, me, t);
}
FX_ON(A_EVIL, H_AFTER, H_NEW_END) {
  if (h == H_NEW_END) { annihilated_expire(b, me, t); return; }
  if (!foe_atk(b, me) || !b.cx.hit) return;
  const int n = t.cnt; const bool dec = b.cx.dealt > b.cx.sk->power; const int v = b.cx.dealt * 70 / 100;
  if (dec) use_cnt(b, me, t);
  for (int i = 0; i < n && v > 0; i++) { pct_dmg(b, opp(me), me, v); heal(b, opp(me), v); }
}
SOULMARK(1764, hooks({H_ST_TRY, H_PINK_IMM, H_DROP_TRY, H_APPEAR, H_PRIO, H_PRE, H_ONHIT, H_AFTER, H_UPLOSS_TRY, H_DISPEL_TRY, H_TURN_END}), sm_1764, hooks({H_TURN_END})) {
  const int o = opp(me);
  if (h == H_TURN_END) { p.v[1] = (i16)std::min<i32>(30000, b.s[o].atk_dealt); return; }
  const int f = p.v[0];
  switch (h) {
    case H_ST_TRY: if (f == 0) b.st.immune = 1; break;
    case H_PINK_IMM: if (b.pk.kind == (f == 0 ? K_FIX : K_PCT)) b.pk.immune = 1; break;
    case H_DROP_TRY: if (f == 1) b.deny = 1; break;
    case H_APPEAR: p.w[0] = 1; break;
    case H_PRIO: { const SkillDef* sk = chosen(b, me); if (p.w[0] && sk && sk->cat != ATTR) b.prio[me]++; break; }
    case H_PRE: if (p.w[0] && my_atk(b, me)) { b.cx.must_hit = 1; b.cx.ign_imm = 1; } break;
    case H_ONHIT: if (my_atk(b, me)) add_layer(b, o, f ? A_EVIL : A_HOLY); break;
    case H_AFTER: if (my_atk(b, me)) p.w[0] = 0; break;
    case H_UPLOSS_TRY: case H_DISPEL_TRY:
      if (h == H_UPLOSS_TRY && b.ev2 == 2) break;          // 反转属于附加能力下降（术语表 316）
      if (!b.s[o].chose && !b.ticked) { b.deny = 1;         // 保护到扣减点为止（cv26878785）
        add_layer(b, o, f ? A_HOLY : A_EVIL); }
      break;
  }
}
FX_USE(2062) {
  const int o = opp(me); const bool r = has_round_fx(b, o), u = has_up(b, o); bool fail = false;
  if (r) { fail |= !dispel(b, me, o); add_layer(b, o, A_HOLY); }
  if (u) { fail |= !reverse_up(b, me, o); add_layer(b, o, A_EVIL); }
  if ((r && u) || fail) annihilate(b, me);
}
FX_USE(2063) { switch_form(b, me, 0); }
FX_USE(2064) { switch_form(b, me, 1); }
FX_USE(2068) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) add_fx(b, me, A_LATE_DISPEL, -1, -1, TF_ONCE); }
FX_ON(A_LATE_DISPEL, H_TURN_END) { dispel(b, me, opp(me)); }
FX_USE(2067) { react_fx(b, me, 2067, a[0], {a[1], a[2], a[3]}); }
FX_ON(2067, H_HIT, H_EXPIRE) {
  if (h == H_HIT) { if (foe_atk(b, me) && chance(b, t.a[0])) b.cx.dodge = 1; }
  else if (P(b, me).hp > 0) { pp_add_all(b, me, std::min<int>(99, t.a[1])); heal_frac(b, me, 1, std::max<int>(1, t.a[2])); }
}
FX_USE(1378) {
  if (chance(b, a[1])) boost_all(b, me, a[0] * 2);
  else { boost_all(b, me, a[0]); turns_fx(b, me, 433, a[2], {a[3], a[4], a[5], a[6], a[7], a[8]}, 1378); }
}
FX_USE(2077) { turns_fx(b, me, 2077, a[0], {a[1], a[2], a[3]}); }
FX_ON(2077, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const int o = opp(me), v = t.a[0] * (hp_below(b, me, 1, t.a[1]) ? 2 : 1), before = P(b, o).hp, tv = t.a[2];
  drain_fix(b, me, v);
  if (before - P(b, o).hp < 180) { true_dmg(b, me, o, tv); if (P(b, me).sm == SM_EVIL) mark_form(b, me, false); }
}
FX_USE(2065) { if (form(b, me) == 0 || P(b, me).sm != SM_EVIL) pp_zero_rand(b, me, opp(me), 2); else react_fx(b, me, E_SEAL_ATTR_T, 2, {}, 2065); }
FX_USE(2078) {
  const int o = opp(me), before = P(b, o).hp; drain_fix(b, me, a[0]);
  if (before - P(b, o).hp < 180 && P(b, me).sm == SM_EVIL) mark_form(b, me, true);
}
FX_USE(857) { const bool f = acted_first(b, me); if (chance(b, f ? a[2] : a[0])) drop_all(b, me, opp(me), f ? a[3] : a[1]); }
FX_USE(1725) {
  const int base = P(b, me).sm == SM_EVIL ? P(b, me).v[1] : 0;
  int v = base * a[0] / 100; if (!acted_first(b, me)) v = v * (100 + a[1]) / 100;
  pct_dmg(b, me, opp(me), v);
}
FX_USE(2066) { for (int i = 0; i < a[0] && annihilate(b, me); i++) {} }

// ═════════ 圣光灵神 ═════════
// v0 上次受到的攻击伤害（被打死的那一下也算） v1 复活已用 v2 神灵系中（神途之熠，见 fx_f1）
SOULMARK(638, hooks({H_AFTER, H_USE_END, H_DEATH, H_ROUND_START, H_MASK}), sm_638, hooks({H_ROUND_START}), hooks({H_AFTER})) {
  const int o = opp(me);
  if (h == H_ROUND_START) { glory_tick(b, me, (int)(&p - b.s[me].pet)); return; }
  switch (h) {
    case H_MASK: if (p.v[2]) { b.mk_lock[b.ev] = 1; if (b.ev == me) b.mk_free[me] = 1; } break;                // 神灵系：双方无法主动切换，自身技能不受 PP 限制
    case H_AFTER: if (foe_atk(b, me) && b.cx.dealt > 0) p.v[0] = (i16)std::min<i32>(30000, b.cx.dealt); break;
    case H_USE_END: if (my_atk(b, me) && p.v[0] > 0) fix_dmg(b, me, o, p.v[0] / 2); break;
    case H_DEATH: {
      if (p.v[1]) break;
      p.v[1] = 1; const bool in_battle = b.stepno < 2;
      add_hpmax(b, me, p.hpmax0 - p.hpmax); revive(b, me, p.hpmax0, false); glory_revive(b, me, b.s[me].act);      // 恢复为开局时的最大体力
      if (!in_battle) break;
      bool ok = clear_up(b, me, o) > 0; ok |= dispel(b, me, o) > 0;
      if (ok) add_fx(b, me, E_IMM_ST_N, -1, 1, TF_KEEP, {}, 638);
      add_fx(b, me, A_X2POWER, b.s[me].acted ? 3 : 2, -1, 0);
      break;
    }
  }
}
FX_ON(A_X2POWER, H_POWER) { if (b.cx.atk == me) b.cx.power = (i16)(b.cx.power * 2); }
FX_USE(1124) { if (dispel(b, me, opp(me))) next_fx(b, me, 693, a[0], {a[1]}, 1124); }
FX_USE(470) { turns_fx(b, me, 470, a[0] + 1, {a[1], a[2]}); }   // 技能文本写 4 回合，参数首项为 3
FX_ON(470, H_AFTER) { if (my_atk(b, me) && b.cx.hit) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(1125) { bind_fx(b, me, 1125, a[0], {a[1]}); }
FX_ON(1125, H_HIT, H_AFTER) {
  if (!foe_atk(b, me)) return;
  if (h == H_HIT) b.cx.dodge = 1; else if (b.cx.hit) bind_next(b, me, E_SEAL_ATTR_T, t.a[0], {}, 1125);
}
FX_USE(1126) { pp_zero_rand(b, me, opp(me), a[0]); if (b.s[me].atk_taken > 0) pp_zero_rand(b, me, opp(me), a[1]); }
FX_USE(523) { add_fx(b, me, 523, -1, -1, TF_ONCE, {a[0], a[1], a[2], a[3], a[4], a[5]}); }
FX_ON(523, H_ACT_END) { i16 s[6]; memcpy(s, t.a, sizeof s); del_fx(b, me, t); for (int i = 0; i < 6; i++) if (s[i] > 0) boost(b, me, i, s[i]); }

// ═════════ 无极圣武 ═════════
// v0 英雄之耀层数；w0 本次攻击时对手的武诛回合数
namespace {
bool chancy_status_trait(const Pet& q) { const int k = q.trait & 255; return k == TR_PASSIVE_ST || k == TR_ST_PHY || k == TR_ST_SPE; }   // 受击/攻击附加异常的特性
void dili(B& b, int tgt) {                                 // 登场时受到砥砺：成功得亮节，否则威怯
  if (P(b, tgt).hp <= 0) return;
  const bool ok = inflict(b, opp(tgt), tgt, S_DILI, 100, 1) == INF_OK;
  add_fx(b, tgt, ok ? A_JIE : A_QIE, 3, -1, TF_MARK);
}
void qie(B& b, int side) { if (P(b, side).hp > 0) add_fx(b, side, A_QIE, 3, -1, TF_MARK); }
int glory(B& b, int me) { const Pet& p = P(b, me); return p.sm == SM_WU ? p.v[0] : 0; }
}  // namespace
FX_ON(A_JIE, H_ST_OUT, H_NEW_END) {
  if (h == H_ST_OUT) { if (b.st.src == me && b.st.tgt != me && b.st.pct >= 0 && b.st.pct <= 50) b.st.pct = 0; return; }
  const int o = opp(me); Pet& q = P(b, o);
  if (q.hp > 0) for (int i = 0; i < 5; i++) if (q.sk[i] && q.pp[i] == 0) pp_add(b, o, i, 5);
}
FX_ON(A_QIE, H_DOWN, H_PINK_OUT, H_XDMG) {                // 非真实伤害 = 攻击、属性直接、固定、百分比、额外行动（opus1228100161218019337）
  if (h == H_DOWN) { if (my_atk(b, me)) dmg_cut(b, 60); }
  else if (h == H_XDMG) { if (b.xd.src == me) b.xd.amt = b.xd.amt * 40 / 100; }
  else b.pk.amt = b.pk.amt * 40 / 100;
}
FX_ON(A_WUZHU, H_PRIO, H_UP, H_DOWN) {
  const int o = opp(me);
  if (h == H_PRIO) { if (P(b, o).sm == SM_WU) b.prio[me] -= 2; }
  else if (h == H_UP) { if (foe_atk(b, me) && hp_above(b, me, 1, 2)) dmg_up(b, 50); }
  else if (my_atk(b, me) && hp_below(b, me, 1, 2)) dmg_cut(b, 50);
}
SOULMARK(2009, hooks({H_GAME_START, H_ENTER, H_OPP_ENTER, H_APPEAR, H_SPEED, H_PRE, H_POWER, H_UP, H_AFTER, H_MASK}), sm_2009, hooks({H_GAME_START, H_ENTER, H_OPP_ENTER})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START: {
      int k = 0; for (int i = 0; i < b.s[me].n; i++) if (&b.s[me].pet[i] != &p) k += chancy_status_trait(b.s[me].pet[i]) ? -1 : 1;
      p.v[0] = (i16)std::clamp(k, 0, 5);
      const int add = std::abs(p.st[ATK] - p.st[SPA]) * 15 * p.v[0] / 100;
      p.st[DEF] += (i16)add; p.st[SPD] += (i16)add; p.st[SPEED] += (i16)add;
      break;
    }
    case H_ENTER: if (mine(b, me, p) || !bench_ally(b, me)) dili(b, me); break;
    case H_OPP_ENTER: if (mine(b, me, p) || !bench_mute(b)) dili(b, o); break;
    case H_APPEAR: if (mine(b, me, p) && p.v[0] > 0 && P(b, o).hp > 0) add_fx(b, o, A_WUZHU, p.v[0], -1, TF_MARK); break;
    case H_SPEED: { const SkillDef* sk = chosen(b, me); if (mine(b, me, p) && sk && sk->cat != ATTR && !find_fx(b, o, A_WUZHU)) b.ign_up[o] = 63; } break;   // 无视提升含速度；有武诛时的“视强为弱”晚于速度结算（cv43252575、opus1122038306084749312）
    case H_PRE:
      if (!my_atk(b, me)) break;
      { Timed* t = find_fx(b, o, A_WUZHU); p.w[0] = t ? t->turns : 0; }
      b.cx.ign_shield = 1; b.cx.ign_imm = 1;
      if (p.w[0]) { b.inv_up[o] = 63; b.ign_dn[me] = 63; } else b.ign_up[o] = 63;
      break;
    case H_POWER:
      if (my_atk(b, me) && p.w[0]) {                       // 自身的能力下降视为对手的能力下降（作用于对手对应防御）
        const int ds = b.cx.cat == PHY ? DEF : SPD; int v = P(b, o).stage[ds]; if (v > 0) v = -v;
        v = std::max(-6, v + std::min<int>(0, p.stage[ds]));
        b.cx.def_val = std::max(1, P(b, o).st[ds] * 2 / (2 - v));
      }
      break;
    case H_UP:
      if (my_atk(b, me) && p.w[0]) {
        const int sh = b.s[o].shield + b.s[o].cover;
        b.cx.up += 20 * p.w[0]; dmg_up(b, std::min(100, sh / 100 * 10));
      }
      break;
    case H_AFTER:
      if (!my_atk(b, me)) break;
      if (p.w[0]) { if (b.cx.immune_hit) qie(b, o); if (Timed* t = find_fx(b, o, A_WUZHU)) del_fx(b, o, *t); p.w[0] = 0; }
      else if (p.v[0] > 0 && P(b, o).hp > 0) add_fx(b, o, A_WUZHU, p.v[0], -1, TF_MARK);       // “使用后”：未命中、被无效也附加
      break;
    case H_MASK: {
      if (p.v[0] < 3) break;
      unsigned m = 0; for (int i = 0; i < 5; i++) if (p.sk[i] && (has_eff(&SK[p.sk[i]], 2345) || has_eff(&SK[p.sk[i]], 2346) || has_eff(&SK[p.sk[i]], 2347))) m |= 1u << i;
      free_slots(b, me, m); break;
    }
  }
}
FX_WHILE(2345, H_PRIO) { if (glory(b, me) >= 3) b.prio[me] += 1; }
FX_USE(2346) { if (glory(b, me) >= 3) cure(b, me); }
FX_USE(2347) { if (glory(b, me) >= 3) dispel(b, me, me); }
FX_USE(2195) { if (dispel(b, me, opp(me))) bind_next(b, me, BK_FOE_PRIO, a[0], {a[1]}, 2195); }
FX_USE(2342) { const int u = sum_up(b, opp(me)); if (clear_up(b, me, opp(me))) fix_dmg(b, me, opp(me), u / std::max<int>(1, a[0]) * a[1]); }
FX_USE(972) { if (P(b, me).hp < P(b, opp(me)).hp) count_fx(b, me, 972, a[0]); }
FX_ON(972, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { block_dmg(b); use_cnt(b, me, t); } }
FX_USE(2348) { if (P(b, me).hp > P(b, opp(me)).hp) qie(b, opp(me)); }
FX_USE(2274) {
  Pet& p = P(b, me); int k = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) k += p.ppmax[i] - p.pp[i];
  pp_add_all(b, me, 99); if (k) drain_fix(b, me, k * a[0]);
}
// 按概率触发的特性
constexpr u32 TR_CHANCY = 1u << TR_CRIT | 1u << TR_TOUGH | 1u << TR_KILL | 1u << TR_REFILL | 1u << TR_PASSIVE_ST | 1u << TR_WEAKEN | 1u << TR_BOOST | 1u << TR_ABSORB | 1u << TR_VOID | 1u << TR_FLAT_PHY | 1u << TR_FLAT_SPE | 1u << TR_NOCRIT | 1u << TR_ST_PHY | 1u << TR_ST_SPE | 1u << TR_THORNS;
FX_USE(2344) {
  add_fx(b, me, 2344, -1, -1, 0);
  lose_hp(b, me, P(b, me).hp, me, K_COST);
  Side& s = b.s[me];
  for (int i = 0; i < s.n; i++) {
    Pet& q = s.pet[i]; if (i == s.act || !alive(q)) continue;
    if (!hero_member(q.id)) continue;
    for (int k = 0; k < 5; k++) q.st[k] += 65;
    // 直接写场下精灵：add_hpmax 只作用于出战位；hpmax0 同加以免换场时被还原
    q.hpmax += 65; q.hpmax0 += 65; q.hp += 65;
    int m = std::max({1, (int)q.r_ctl, (int)q.r_weak}); for (int k = 0; k < 6; k++) m = std::max(m, (int)q.rs_v[k]);   // 最高项 → 100%（并列的都提），没有抗性的不动
    if (q.r_ctl == m) q.r_ctl = 100;
    if (q.r_weak == m) q.r_weak = 100;
    for (int k = 0; k < 6; k++) if (q.rs_v[k] == m) q.rs_v[k] = 100;
    q.r_all = 0;
    q.tr_off |= TR_CHANCY | TR_HERO_VOW;                                 // 概率不高于 50% 的特性失效（现有特性都不高于 50%）
  }
}
FX_ON(2344, H_LEAVE) { vanish(b, me, b.s[me].act); }
FX_USE(2148) { add_fx(b, me, 2148, -1, a[0], TF_SIDE); }
FX_ON(2148, H_ST_TRY) { b.st.immune = 1; use_cnt(b, me, t); }
FX_USE(1955) { for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, a[0]); }
FX_WHILE(1395, H_POWER) { if (b.cx.atk == me && b.cx.acted_first) b.cx.must_crit = 1; }
FX_USE(2343) { if (Timed* t = find_fx(b, opp(me), A_QIE)) react_fx(b, me, A_SEALANY_T, t->turns, {}, 2343); }
FX_USE(1709) { const int v = frac(b, opp(me), 1, a[0]); pct_dmg(b, me, opp(me), v); kill_fx(b, me, 1709, {v}); }
FX_ON(1709, H_NOT_KILL) { heal(b, me, t.a[0]); }
FX_USE(2252) { kill_fx(b, me, 2252, {a[0]}); }
FX_ON(2252, H_KILL2) { count_fx(b, me, E_IMM_ST_N, t.a[0], {}, 2252); }

// ═════════ 湮灭之主·咤克斯 ═════════
// v0 魔王咒怨层数；w0 本回合有护盾护罩待回血
SOULMARK(1973, hooks({H_GAME_START, H_LETHAL, H_PRE, H_BATTLE_END, H_TURN_END, H_KILL, H_DEFEATED, H_UP, H_DOWN, H_FLOOR, H_ST_TRY}), sm_1973, hooks({H_GAME_START, H_LETHAL}), hooks({H_LETHAL})) {   // 阵亡后仍改写秒杀，消逝才失效
  const int o = opp(me);
  if (h == H_GAME_START) { for (int i = 0; i < b.s[o].n; i++) { if ((b.s[o].pet[i].trait & 255) == TR_KILL) zha_add(p, 1); } return; }
  if (h == H_LETHAL) {                                     // 在出战背包时对方的秒杀改为叠层
    if (b.le.kind == K_KILL && b.le.src == o && b.le.keep <= 0 && (mine(b, me, p) || !bench_mute(b))) { b.le.keep = P(b, me).hp; zha_add(p, 1); }
    return;
  }
  const int n = p.v[0];
  switch (h) {
    case H_PRE:
      if (b.cx.atk != o || p.hp <= 0) break;
      if (p.hp >= p.hpmax) { dispel(b, me, o); clear_up(b, me, o); }
      else { const int v = (p.hpmax - p.hp) / 2; /* 老咤：新盾罩直接刷掉旧的，变小也一样（rpid 262906612225，2025-05-27）。引擎护盾不分来源，这里整池替换 */ b.s[me].shield = b.s[me].cover = 0; add_shield(b, me, v); add_cover(b, me, v); p.w[0] = 1; }
      break;
    case H_BATTLE_END: if (p.w[0]) { p.w[0] = 0; heal(b, me, b.s[me].shield + b.s[me].cover); } break;
    case H_TURN_END: p.w[0] = 0; break;
    case H_KILL:
      for (int k = 0; k < 5; k++) p.st[k] += 35;
      // 不用 add_hpmax：需同时加 hpmax0（永久提升），且新增部分直接到账而不算恢复
      p.hpmax += 35; p.hpmax0 += 35; p.hp += 35; zha_add(p, 2); break;
    case H_DEFEATED: add_hpmax(b, o, -(P(b, o).hpmax * 35 / 100)); rong_cap(P(b, o)); break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 5 * n; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 5 * n; break;
    case H_FLOOR: if (my_atk(b, me) && n > 0 && chance(b, 3 * n)) b.cx.floor = std::max<i32>(b.cx.floor, P(b, o).hpmax); break;
    case H_ST_TRY: if (n >= 10 && (ST_CTRL >> b.st.id & 1)) b.st.immune = 1; break;
  }
}
FX_USE(803) {
  if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) { heal_frac(b, me, 1, a[2]); react_fx(b, me, 803, a[3], {a[4]}); }
}
FX_ON(803, H_CAP, H_PINK_IN) {
  if (h == H_CAP) { if (foe_atk(b, me)) dmg_cap(b, t.a[0]); }
  else b.pk.amt = std::min<i32>(b.pk.amt, t.a[0]);
}
FX_USE(584) { turns_fx(b, me, 584, a[0], {a[1]}); }
FX_ON(584, H_AFTER) { if (my_atk(b, me) && b.cx.hit && P(b, opp(me)).hp > 0 && chance(b, t.a[0])) kill(b, me, opp(me)); }
FX_USE(911) { boost_all(b, me, a[0] * (has_up(b, me) ? 2 : 1)); }
FX_USE(2296) {
  Side& s = b.s[opp(me)]; int ix = -1;
  for (int i = 0; i < s.n; i++) if (alive(s.pet[i]) && s.pet[i].hp > 0 && (ix < 0 || s.pet[i].hpmax < s.pet[ix].hpmax)) ix = i;
  if (ix < 0) return;
  Pet& q = s.pet[ix]; const int d = P(b, me).hpmax - q.hpmax; if (d <= 0) return;
  // 直接写场下精灵：add_hpmax 只作用于出战位
  q.hpmax += (i16)d; q.hpmax0 = std::max(q.hpmax0, q.hpmax); q.hp += (i16)d;
  const int cut = std::min(d, 50);
  for (int k = 0; k < 5; k++) q.st[k] = (i16)std::max(1, q.st[k] - cut);
}
FX_USE(2105) { kill_fx(b, me, 2105); }
FX_ON(2105, H_NOT_KILL) {
  Side& s = b.s[opp(me)];
  for (int i = 0; i < s.n; i++) if (i != s.act && s.pet[i].dead && !s.pet[i].gone) { vanish(b, opp(me), i); TR("    [%d] 第%d只消逝", opp(me), i + 1); break; }
}
FX_USE(2295) {
  const int o = opp(me); Pet& p = P(b, me); const int slot = b.cx.slot;
  heal_full(b, o);
  if (slot >= 0) { if (p.sm == SM_ZHA) zha_add(p, p.pp[slot]); p.pp[slot] = 0; add_fx(b, me, 2295, -1, -1, TF_ONCE, {slot}); }
  if (p.sm == SM_ZHA && p.v[0] > 5) { b.cx.v[1] = 1; kill(b, me, opp(me)); }
}
FX_ON(2295, H_USE_END) { if (b.cx.atk == me) { P(b, me).sk[t.a[0]] = 0; del_fx(b, me, t); } }   // 废除此技能
FX_WHILE(2295, H_FLOOR) {
  if (b.cx.atk != me || !b.cx.v[1]) return;
  i32 sum = 0; const Side& s = b.s[opp(me)]; for (int i = 0; i < s.n; i++) if (alive(s.pet[i])) sum += s.pet[i].hpmax;
  b.cx.floor = std::max(b.cx.floor, sum);
}
FX_USE(698) { kill_fx(b, me, 698, {a[0], a[1]}); }
FX_ON(698, H_KILL) { add_fx(b, me, A_SUBMIT_NEXT, -1, -1, TF_SIDE, {t.a[1], t.a[0], 1}); }   // a2=1：早期击杀控

// ═════════ 天启星魂 ═════════
// v0 星盘刻数 v1 回返中；w0 本回合有异常自然结束 w1 星启倒计时 w2 星盘减伤生效
namespace {
void star_start(B& b, int me) {
  Pet& p = P(b, me); if (p.hp <= 0) return;
  cure(b, me);
  const int x = p.st[ATK], y = p.st[SPA];
  if (x == y) return;
  const int st = x > y ? S_XINGCI : S_XINGZHE; b.s[me].st_try |= bit(st); put_st(b, me, st, 2);      // 也算“执行过异常状态附加效果”（柯尔霍德回合结束时又给它挂上星赐，）
}
int ticks(B& b, int me) { const Pet& p = P(b, me); return p.sm == SM_STARSOUL ? p.v[0] : 0; }
bool returning(B& b, int me) { const Pet& p = P(b, me); return p.sm == SM_STARSOUL && p.v[1]; }
}  // namespace
SOULMARK(1879, hooks({H_POWER, H_PRIO, H_AFTER, H_APPEAR, H_ST_TRY, H_ST_END, H_TURN_END, H_DOWN, H_BATTLE_END, H_VALID, H_ACT_END}), sm_1879, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  switch (h) {
    case H_POWER: if (my_atk(b, me)) b.cx.atk_val = stat_val(b, me, ATK) + stat_val(b, me, SPA); break;
    case H_PRIO: {
      const SkillDef* sk = chosen(b, me); if (!sk) break;
      if (sk->cat == SPE || (has_eff(sk, 2210) && has_st(b, me, S_XINGZHE) && !has_st(b, me, S_XINGCI))) b.prio[me]++;
      break;
    }
    case H_AFTER: if (my_atk(b, me) && b.cx.cat == PHY) drain_fix(b, me, (panel_val(b, o, DEF) + panel_val(b, o, SPD)) * 30 / 100, true); break;      // 主动续航，0 血也触发
    case H_APPEAR: star_start(b, me); break;
    case H_ST_TRY: {
      const bool ci = has_st(b, me, S_XINGCI), zhe = has_st(b, me, S_XINGZHE);
      if ((ci && b.st.id == S_TIRED) || (zhe && b.st.id == S_FEAR) || (ci && zhe && (ST_CTRL >> b.st.id & 1))) b.st.immune = 1;
      break;
    }
    case H_ST_END: if (b.st.tgt == me) p.w[0] = 1; break;
    case H_TURN_END:
      p.w[2] = 0;
      if (p.w[1] > 0 && --p.w[1] == 0) star_start(b, me);
      if (p.w[0]) {
        p.w[0] = 0;
        if (!p.v[1] && p.v[0] < 12) { p.v[0]++; p.w[1] = 1; p.w[2] = 1; add_fx(b, me, A_PAN99, 1, -1, TF_ROUND); if (p.v[0] >= 12) p.v[1] = 1; TR("    [%d] 星盘 %d 刻", me, p.v[0]); }
      }
      break;
    case H_DOWN: if (p.w[2] && foe_atk(b, me)) dmg_cut(b, 99); break;
    case H_BATTLE_END: if (p.w[2]) pp_zero_rand(b, me, o, 1); break;
    case H_VALID: if (p.v[1] && foe_atk(b, me) && !b.cx.invalid) imm_attack(b); break;
    case H_ACT_END:                                        // 覆宙星回
      if (p.v[1] && p.hp > 0 && P(b, o).hp > 0) {
        typed_dmg(b, me, o, 120, tix(T_MYSTIC_SAMSARA));
        if (--p.v[0] <= 0) { p.v[0] = 0; p.v[1] = 0; }
      }
      break;
  }
}
FX_ON(A_PAN99, H_PINK_IN) { b.pk.amt -= b.pk.amt * 99 / 100; }                           // 红伤 99% 是非通用减伤，粉伤 99% 是可被消除的回合类效果（cv39189911）
FX_USE(1060) { if (steal_up(b, me, opp(me))) bind_next(b, me, A_SEALATK_T, a[0], {}, 1060); }
FX_WHILE(2208, H_POWER) { if (b.cx.atk == me) b.cx.power += a[0] * ticks(b, me) * (returning(b, me) ? 2 : 1); }
FX_WHILE(447, H_FLOOR) { if (b.cx.atk == me && fx_ok(b)) b.cx.floor = std::max<i32>(b.cx.floor, a[0]); }
FX_USE(2209) { const int v = a[0] * ticks(b, me); if (v > 0) { if (returning(b, me)) siphon(b, me, v); else drain_fix(b, me, v); } }
FX_USE(802) { react_fx(b, me, 802, a[0]); }
FX_ON(802, H_ST_TRY) { if (ST_CTRL >> b.st.id & 1) b.st.immune = 1; }
FX_USE(2207) { Pet& p = P(b, me); for (int i = 0; i < N_STATUS; i++) if (p.status[i] > 1) p.status[i] = (i8)std::max(1, p.status[i] - a[0]); }
FX_USE(426) { react_fx(b, me, 426, a[0], {a[1]}); }
FX_ON(426, H_HIT) { if (foe_atk(b, me) && chance(b, t.a[0])) b.cx.dodge = 1; }
FX_USE(1674) { turns_fx(b, me, 1674, a[0], {a[1], a[2]}); }
FX_ON(1674, H_DMG_PRE) { if (b.cx.atk != me) return; drain_pct(b, me, 1, t.a[0], true); if (b.pk_miss()) true_dmg(b, me, opp(me), t.a[1]); }
FX_USE(2218) { if (has_st(b, me, a[1])) boost_all(b, me, a[2]); else put_st(b, me, a[1], a[0]); }
FX_WHILE(2210, H_PRE) {                                     // 转化为攻击技能：系别同自身，威力按天赋 31×5。转化为物理后的吸取由魂印 1879 结算
  if (b.cx.atk != me || b.cx.extra) return;
  const bool ci = has_st(b, me, S_XINGCI), zhe = has_st(b, me, S_XINGZHE);
  if (ci != zhe) { b.cx.cat = ci ? PHY : SPE; b.cx.type = (u8)P(b, me).type; b.cx.power = 155; b.cx.crit16 = 1; }   // 有 1/16 暴击率（cv39189911）
}
FX_USE(976) { if (dispel(b, me, opp(me))) seal_attr(b, opp(me), a[0]); }
FX_USE(935) { if (P(b, me).hp > P(b, opp(me)).hp) inflict(b, me, opp(me), a[0]); }
FX_USE(773) {
  Pet& x = P(b, me); Pet& y = P(b, opp(me)); if (x.hp >= y.hp || y.hp <= 0 || hp_guard(b, opp(me))) return;
  // 直接交换双方体力：没有对应公共操作；各自压在上限内
  const i16 h0 = x.hp; x.hp = std::min(y.hp, x.hpmax); y.hp = std::min(h0, y.hpmax);
}

// ═════════ 艾夏拉 ═════════
// w0 本回合所有技能先制+1
SOULMARK(959, hooks({H_UP, H_DOWN, H_ROUND_START, H_PRIO, H_BATTLE_END}), sm_959, 0, hooks({H_BATTLE_END})) {
  const int o = opp(me);
  switch (h) {
    case H_UP: if (my_atk(b, me) && b.cx.acted_first) b.cx.up += 50; break;
    case H_DOWN: if (foe_atk(b, me) && b.cx.acted_first) b.cx.down += 50; break;
    case H_ROUND_START:
      p.w[0] = 0;
      if (has_up(b, o)) { if (clear_up(b, me, o)) inflict(b, me, o, S_SLEEP); }
      else p.w[0] = 1;
      break;
    case H_PRIO: if (p.w[0]) b.prio[me]++; break;
    case H_BATTLE_END:                                     // 先手阶段有人死亡时整个战斗阶段结束都被跳过，常之惩也不触发（cv34789644）
      if (p.hp <= 0) {
        bool ok = dispel(b, me, o) > 0; ok |= clear_up(b, me, o) > 0;
        if (ok) inflict(b, me, o, S_SLEEP);
      }
      break;
  }
}
FX_USE(1359) {
  i8 u[6]; memcpy(u, P(b, me).stage, 6); bool ok = false;
  for (int i = 0; i < 6; i++) if (u[i] < 0) ok |= drop(b, me, opp(me), i, -u[i]) > 0;
  if (ok) { clear_down(b, me); boost_all(b, me, a[0]); } else clear_down(b, me);
}
FX_USE(1283) { boost_all(b, me, a[0] * (acted_first(b, me) ? 2 : 1)); }
FX_USE(1365) {
  const Pet& p = P(b, me); const int lost = (p.hpmax - p.hp) * 100 / p.hpmax;
  inflict(b, me, opp(me), a[1], a[0] + lost / std::max<int>(1, a[2]) * a[3]);
}
}  // namespace seer
