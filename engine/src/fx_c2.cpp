// 第5批 B：雷伊、阿克希亚、沧岚、奥菲利娅、佩特菲德、涂蝶、霍德尔、堕息·迹、萨瑞卡、百罗鬼帝、机械塔克林、迹、
// 西塔伦、杰洛恩、莫伊莱、艾欧丽娅、哈肯萨、王之哈莫、丽莎布布、东辉、埃斯宾诺、费德约克、迪斯伯德、安卡。
// 近似和未做到的内容见 docs/近似/c2.md。
#include "seer.h"
namespace seer {
namespace {
// ───── 自定义编号 5100～5199 ─────
enum : int {
  X_AWAKE = 5100,       // （占位）怒雷觉醒状态标记
  X_BINGZHOU = 5101,    // 冰呪（回合数=剩余回合）
  X_BZ_NEXT = 5102,     // 己方下只出战精灵获得 3 回合冰呪
  X_SANCTUARY = 5104,   // （占位）
  X_DOUBLE = 5105,      // 奥菲利娅：下 n 次支援效果翻倍
  X_1850 = 5106,        // 下 n 次攻击伤害 +a0%
  X_NOATK_ROUND = 5107, // 回合类：免疫受到的攻击伤害
  X_BLOCK1 = 5108,      // 免疫下 1 次受到的攻击伤害
  X_CURTAIN = 5109,     // 己方的幕：a0 颜色(1白 2红 3蓝 4黄 5黑) a1 改色回合 a2 出现过的颜色位 a3 红幕加抗的精灵+1 a4 单项抗性槽 a5 实加值
  X_YELLOW = 5110,      // 黄幕：2 回合抵挡致命一击
  X_BLACKDEBUFF = 5111, // 黑幕未附上狂暴：3 回合造成伤害 -50%
  X_XUZHICAI = 5112,    // 虚之彩：a0 只数 a1 涂蝶下标
  X_1849 = 5113,        // 下 n 次攻击附加百分比伤害
  X_2355 = 5114,        // 对手回合类效果被消除后诅咒（挂在对手侧）
  X_SEED = 5115,        // 黑暗之种（挂在被种下的精灵上）：a0 等级
  X_SEED_KILL = 5116,   // 下只出战精灵随机 2 个技能 PP 归零
  X_KE = 5117,          // 刻
  X_HEN = 5118,         // 痕
  X_KE_NEXT = 5119,     // 己方下只出战精灵获得刻
  X_HEN_NEXT = 5120,    // 下只出战精灵随机疲惫/害怕
  X_2050 = 5121,        // 下 n 次对手先制等级为 a1/a2 的技能无效
  X_COVER = 5122,       // 1351：护罩消失监视
  X_2238W = 5123,       // 2238 的监视器（2238 本身会被一起消除）
  X_CAP250 = 5124,      // 800：受到的伤害不超过 a0（绑定对手）
  X_GUILING = 5125,     // 四杀鬼囹（双方各挂一个）
  X_SEALALL = 5126,     // 回合类：对手所有技能无效
  X_ATKFXOFF = 5127,    // 回合类：对手攻击技能命中效果失效
  X_PRIOOFF = 5128,     // 对手先制效果失效
  X_TOTEM = 5129,       // 龙械图腾：a0 已开启庇护位 a1 开启过的位 a2 贤之庇护免疫的控制异常位 a3 已用过第五 a4 塔克林下标 a5 首回合开启
  X_SIDECRIT = 5130,    // 己方回合类：攻击必定致命
  X_618NEXT = 5131,     // 己方下只出战精灵获得回血
  X_618REGEN = 5132,    // 回合类：每回合恢复 a0
  X_1319 = 5133,        // 下次被击败后下只精灵全属性提升
  X_1319NEXT = 5134,
  X_REBIRTH = 5135,     // 2243：下次受到致死伤害时重生
  X_PINKUP = 5136,      // 界①：对手受到的固定、百分比伤害 +30%
  X_1727 = 5137,        // 免疫下 n 次攻击伤害并反弹百分比伤害
  X_AIOU = 5138,        // 艾欧丽娅：当回合攻击无视对手强化（回合类）
  X_NOHEAL = 5139,      // 回合类（施加方持有）：对手无法恢复体力
  X_XINGFANG = 5140,    // 星芳之缠（挂在被缠方）
  X_BLOCKN = 5141,      // 抵挡下 n 次对手的攻击
  X_FED = 5142,         // 费德约克遗赠：a0 剩余攻击次数 a1 剩余属性次数
  X_FEDFOE = 5143,      // 费德约克：对手先制 -2、攻击伤害 -50%
  X_2542 = 5144,        // 护盾存在时异常转化
  X_2543 = 5145,        // 下次下场时护盾转移
  X_2543NEXT = 5146,
  X_ZHUOYANG = 5147,    // 灼阳之焰
  X_ZHUOXIN = 5148,     // 灼心之焰
  X_2306 = 5149,        // 下 n 次技能无效时令对手疲惫
};

// ───── 小工具 ─────
inline int lost_prio_of(B& b, int side) { const SkillDef* sk = chosen(b, side); return b.prio[side] ? b.prio[side] : sk ? sk->prio : 0; }   // 只有一方出手时内核把先制清零
inline bool nemesis(B& b, int me, int other) { return type_mul(P(b, me).type, P(b, other).type) > 1.f; }   // me 是 other 的天敌
inline bool in_set(int v, std::initializer_list<int> l) { for (int x : l) if (x == v) return true; return false; }
bool mentions_kill(const Pet& p) {                                                   // “含有秒杀特性”：瞬杀特性或魂印文字含秒杀/瞬杀
  return (p.trait & 255) == TR_KILL || in_set(p.sm, {127, 206, 208, 247, 248, 249, 519, 705, 708, 731, 744, 863, 951, 961, 1166, 1333, 1388, 1450, 1901, 1940, 1972, 1973, 1975, 2142, 2144});
}

// ───── 怒雷神裁·雷伊 p.v：0 点亮个数 1～4 点亮次序（技能位+1） 5 觉醒剩余回合；p.w[0] 解除麻痹的回合 ─────
inline bool thunder_name(int id) { return in_set(id, {10171, 20085, 37918, 37906, 29043, 29044, 37907, 37908}); }
inline int lit(const Pet& p) { return p.sm == 1966 ? p.v[0] : 0; }
bool en_shape(const Pet& p) {                                                        // “ㄣ”形：北→西→东→南（或反向）
  const int a = p.v[1], b2 = p.v[2], c = p.v[3], d = p.v[4];
  return (a == 4 && b2 == 3 && c == 1 && d == 2) || (a == 2 && b2 == 1 && c == 3 && d == 4);
}
void light(B& b, int me, int slot) {
  Pet& p = P(b, me); if (p.v[0] >= 4) return;
  for (int i = 1; i <= p.v[0]; i++) if (p.v[i] == slot + 1) return;
  p.v[++p.v[0]] = (i16)(slot + 1); p.w[1] = 1; TR("    [%d] 点亮雷辰 %d（共 %d）", me, slot + 1, p.v[0]);
  inflict(b, me, opp(me), S_PARA);
}
}  // namespace

// ═════════════════ 1. 怒雷神裁·雷伊 ═════════════════
SOULMARK(1966, hooks({H_ROUND_START, H_PRIO, H_SPEED, H_PRE, H_VALID, H_POWER, H_ONHIT, H_AFTER, H_USE_END, H_MASK, H_ST_TRY, H_DROP_TRY, H_TURN_END}), sm_1966, 0, hooks({H_AFTER})) {
  const int o = opp(me); const bool awake = p.v[5] > 0;
  switch (h) {
    case H_ROUND_START: if (has_st(b, me, S_PARA)) { cure(b, me, bit(S_PARA)); p.w[0] = b.turn; } break;
    case H_PRIO: { const SkillDef* sk = chosen(b, me); if (sk) b.prio[me] += (p.w[0] == b.turn) + awake; } break;
    case H_SPEED: if (awake && b.prio[o] > 0) b.prio[o] = 0; break;                      // 无视对手先制等级
    case H_PRE:
      if (b.cx.atk != me) break;
      if (b.cx.slot >= 0 && b.cx.slot < 4 && thunder_name(b.cx.sk->id)) light(b, me, b.cx.slot);
      if (awake) b.cx.must_hit = 1;
      break;
    case H_POWER: if (awake && my_atk(b, me)) b.cx.must_crit = 1; break;
    case H_VALID: if (awake && b.cx.atk == me) b.force_hit(); break;                    // 觉醒“命中效果强制生效”＝强制执行，同 2146
    case H_ONHIT: if (awake && b.cx.atk == me) b.cx.fx_off = 0; break;
    case H_AFTER: if (awake && my_atk(b, me) && b.cx.dealt > 0) heal(b, me, b.cx.dealt, true); break;   // 0 血也触发（opus1253455135549423620）
    case H_USE_END: if (b.cx.atk == me && p.w[1]) { p.w[1] = 0; pp_add_all(b, me, 1); } break;   // 扣完本次 PP 后再恢复
    case H_MASK: if (awake && b.ev == me) b.mk_free[me] = 1; break;
    case H_ST_TRY: if (awake) b.st.immune = 1; break;
    case H_DROP_TRY: if (awake) b.deny = 1; break;
    case H_TURN_END:
      if (p.v[5] > 0) { if (--p.v[5] == 0) memset(p.v, 0, 5 * sizeof p.v[0]); }
      else if (p.v[0] >= 4 && p.hp > 0) {
        if (en_shape(p)) { cure(b, me); clear_down(b, me); p.v[5] = 3; TR("    [%d] 进入觉醒状态", me); }
        else { heal_frac(b, me, 1, 1); memset(p.v, 0, 5 * sizeof p.v[0]); TR("    [%d] 雷辰进度重置", me); }
      }
      break;
  }
}
FX_USE(2164) { const int k = sum_up(b, me); if (k) drain_fix(b, me, a[0] * k * (any_st(b, me) || any_st(b, opp(me)) ? 2 : 1)); }
FX_USE(2290) { if (lit(P(b, me))) boost_all(b, me, lit(P(b, me))); }
FX_USE(980) { if (acted_first(b, me)) add_fx(b, me, E_SEAL_ATTR_T, 1, -1, 0); }
FX_USE(1523) { if (dispel(b, me, opp(me))) drain_fix(b, me, a[0]); }
FX_WHILE(2289, H_POWER, H_FLOOR) {
  if (b.cx.atk != me) return;
  const int k = lit(P(b, me));
  if (h == H_POWER) b.cx.power += a[0] * k; else if (!k && fx_ok(b)) b.cx.floor = std::max<i32>(b.cx.floor, a[1] * n_alive(b, me));
}

// ═════════════════ 2. 极度冰凌·阿克希亚 p.w：0 本回合对手有强化 1 本回合对手无强化 ═════════════════
namespace {
int kill_pets(B& b, int side);
void defeated_fx(B& b, int me) {                                                     // 消除对手回合类并冰封；对手没有回合类则下只出战精灵得冰呪
  const int o = opp(me); const bool had = has_round_fx(b, o);
  dispel(b, me, o); inflict(b, me, o, S_FREEZE);
  if (!had && P(b, me).hp <= 0) add_fx(b, me, X_BZ_NEXT, -1, -1, TF_SIDE);
}
}  // namespace
FX_ON(X_BINGZHOU, H_POWER, H_DOWN) {                                                  // 冰呪：攻击必定致命，无视对手 20% 的伤害减少
  if (!my_atk(b, me)) return;
  if (h == H_POWER) b.cx.must_crit = 1; else b.cx.down = std::max(0, b.cx.down - 20);
}
FX_ON(X_BZ_NEXT, H_ENTER) { del_fx(b, me, t); add_fx(b, me, X_BINGZHOU, 3, -1, TF_MARK); }
SOULMARK(2141, hooks({H_ROUND_START, H_PRE, H_UP, H_DOWN, H_PINK_IN, H_DEFEATED, H_NOT_DEFEATED, H_LETHAL}), sm_2141, hooks({H_LETHAL})) {
  const int o = opp(me);
  if (&p != &P(b, me)) {                                                             // 场下：霜域血装（秒杀类改不了体力）
    const Pet& q = P(b, me);
    if (h == H_LETHAL && b.le.kind == K_KILL && b.le.src == o && hp_guard(b, me)) b.le.keep = q.hp;          // 换血、锁血、消耗体力见 hp_guard 的各调用处
    return;
  }
  switch (h) {
    case H_ROUND_START:
      if (has_up(b, o)) { add_fx(b, me, X_BINGZHOU, 3, -1, TF_MARK); p.w[0] = b.turn; } else p.w[1] = b.turn;
      break;
    case H_PRE:
      if (b.cx.atk != me || b.cx.cat == ATTR) break;
      if (p.w[0] == b.turn) b.inv_up[o] = 63; else if (p.w[1] == b.turn) b.ign_dn[me] = 63;
      break;
    case H_UP: if (my_atk(b, me) && p.w[1] == b.turn) b.cx.up += 50; break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += 50; break;
    case H_PINK_IN: if (b.pk.kind == K_FIX) b.pk.amt -= b.pk.amt / 2; break;
    case H_DEFEATED: defeated_fx(b, me); break;
    case H_NOT_DEFEATED: if (carries(p, 2569) && kill_pets(b, o)) defeated_fx(b, me); break;   // 极度·冰点：对方有含秒杀特性的精灵时，不用被击败、也不用放这一招，每回合末都触发（ 第 1 局 11 个回合）
  }
}
FX_USE(2568) { if (reverse_down(b, me)) seal_attr(b, opp(me), a[0]); }
FX_USE(1023) { add_fx(b, me, 1023, a[0], -1, TF_ROUND, {a[1], a[2], 0}); }             // 后出手不延长（图标）
FX_ON(1023, H_HIT, H_AFTER, H_POST) {                                                  // 闪避 100% 时受击即回血，回合结束前结算
  if (h == H_HIT) { if (foe_atk(b, me) && chance(b, t.a[0])) b.cx.dodge = 1; }
  else if (h == H_AFTER) { if (foe_atk(b, me) && (t.a[0] >= 100 || !b.cx.hit)) t.a[2] = 1; }
  else if (t.a[2]) { t.a[2] = 0; heal_frac(b, me, 1, t.a[1]); }
}
FX_USE(1003) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) drop_all(b, me, opp(me), a[2]); }
FX_USE(2567) { add_fx(b, me, X_BINGZHOU, a[0], -1, TF_MARK); }
namespace { int kill_pets(B& b, int side) { int k = 0; for (int i = 0; i < b.s[side].n; i++) k += alive(b.s[side].pet[i]) && mentions_kill(b.s[side].pet[i]); return k; } }
FX_WHILE(2569, H_PRE, H_ONHIT, H_USE_END) {                                           // 含秒杀特性的对手每只：命中 +100、20% 不耗 PP
  if (b.cx.atk != me) return;
  const int k = kill_pets(b, opp(me)); if (!k) return;
  if (h == H_PRE) b.cx.must_hit = 1;
  else if (h == H_ONHIT) { if (b.cx.dodge) b.cx.hit = 0; }                             // 命中值提升不是必中：被闪避照样算 MISS（cv52952828）
  else if (b.cx.slot >= 0 && chance(b, 20 * k)) pp_add(b, me, b.cx.slot, 1);
}
FX_USE(1101) { if (chance(b, a[0])) kill(b, me, opp(me)); }
FX_MISS(1101) {
  if (b.cx.invalid) return;
  hp_zero(b, me, me); pp_zero_rand(b, me, opp(me), a[1]); drop_all(b, me, opp(me), a[2]);
}
FX_MISS(2280) { if (b.cx.invalid || b.cx.dodge) bind_next(b, me, BK_NO_SWITCH, 1, {}, 2280); }

// ═════════════════ 3. 怒涛·沧岚 p.w[0]=本次在场使用攻击技能次数 ═════════════════
FX_ON(5108, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { block_dmg(b); use_cnt(b, me, t); } }
SOULMARK(1014, hooks({H_APPEAR, H_PRIO, H_PRE, H_UP, H_BATTLE_END}), sm_1014) {
  switch (h) {
    case H_APPEAR: add_shield(b, me, 400); break;
    case H_PRIO: if (has_shield(b, me)) b.prio[me] += 1; break;
    case H_PRE: if (b.cx.atk == me && b.cx.cat != ATTR && p.w[0] < 4) p.w[0]++; break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 25 * p.w[0]; break;
    case H_BATTLE_END:
      if (p.hp <= 0) break;
      if (b.s[me].atk_taken == 0) { const int got = heal(b, me, 250); if (got > 0) fix_dmg(b, me, opp(me), got); }   // 固伤按实际恢复量（opus936805394643157064）
      else count_fx(b, me, X_BLOCK1, 1);
      break;
  }
}
FX_USE(1194) { if (reverse_down(b, me)) react_fx(b, me, E_IMM_DROP, a[0]); }

// ═════════════════ 4. 奥菲利娅 p.v：0 免秒杀已用 1 命运晨星 2 宿命已触发的回合段 3 压轴已触发 4 第五技能已转化 ═════════════════
namespace {
int support(B& b, int me, Pet& p, bool doubles = true) {                            // 进行一次支援：返回倍数，0=不能支援
  if (p.v[1] >= 5) return 0;
  p.v[1]++; TR("    [%d] 支援，命运晨星 %d", me, p.v[1]);
  if (doubles) if (Timed* t = find_fx(b, me, X_DOUBLE)) { use_cnt(b, me, *t); return 2; }
  return 1;
}
}  // namespace
FX_ON(X_1850, H_UP, H_AFTER) { if (!my_atk(b, me)) return; if (h == H_UP) b.cx.up += t.a[0]; else if (b.cx.hit) use_cnt(b, me, t); }
SOULMARK(1940, hooks({H_APPEAR, H_PRE, H_LETHAL, H_AFTER, H_ST_IN, H_KILL2, H_DEFEATED2, H_UP, H_DOWN, H_PINK_OUT, H_PINK_IN, H_ST_TRY, H_TURN_END}), sm_1940,
         hooks({H_APPEAR, H_LETHAL, H_AFTER, H_ST_IN, H_KILL2, H_DEFEATED2, H_UP, H_TURN_END})) {
  const int o = opp(me); const bool on = &p == &P(b, me); const bool sup = on ? p.v[4] != 0 : !ally_mute(b, me);
  if (h == H_TURN_END) {                                                             // 命运晨星：持有者在场时每回合 -1，减少后每剩 1 层回 100；场下不减（魂印原文“持有者在场时”；2026-12-28 起 16 局实战里场下剩余支援次数只减不回）
    if (!on) bench_point(b, me); else if (p.v[1] > 0) heal(b, me, 100 * --p.v[1]);
    return;
  }
  const int star = on ? p.v[1] : 0;
  switch (h) {
    case H_APPEAR:
      p.v[5] = p.v[6] = 0;                                                             // 在场精灵换了，宿命之佑的护盾护罩重新算
      if (on && !p.v[3] && n_alive(b, me) == 1) { p.v[3] = p.v[4] = 1; heal(b, me, p.hpmax); pp_add_all(b, me, 99); }
      break;
    case H_PRE:
      if (on && p.v[4] && b.cx.atk == me && b.cx.slot == 4) { b.cx.cat = SPE; b.cx.type = p.type; b.cx.power = 160; }
      break;
    case H_LETHAL: {                                                                 // 己方免疫首次秒杀（只有后台或压轴时有效）
      const Pet& q = P(b, me);
      if (sup && !p.v[0] && b.le.kind == K_KILL && b.le.src == o && !b.le.keep) { p.v[0] = 1; b.le.keep = q.hp; add_fx(b, me, E_IMM_ST_N, -1, 2, 0); }
    } break;
    case H_AFTER:                                                                    // 逆命之曙：攻击无效时伤害不低于 350
      if (sup && b.cx.atk == me && b.cx.cat != ATTR && b.cx.invalid && !b.cx.helm && P(b, o).hp > 0) if (const int k = support(b, me, p)) {
        i32 d = 350 * k; Side& s = b.s[o]; const i32 c = std::min<i32>(s.shield, d); s.shield -= (i16)c; d -= c;
        lose_hp(b, o, d, me, K_ATK);
      }
      break;
    case H_ST_IN: {                                                                  // 宿命之佑：每回合首次进入异常
      const i16 seg = (i16)(b.turn * 2 + b.ticked);
      if (sup && b.st.tgt == me && p.v[2] != seg && P(b, me).hp > 0) if (const int k = support(b, me, p)) {      // 同一来源的护盾、护罩不叠加，只补到 140（opus1015549320716353536）
        p.v[2] = seg; Side& s = b.s[me]; const int sh = std::min<int>(p.v[5], s.shield), cv = std::min<int>(p.v[6], s.cover), n = 140 * k;
        add_shield(b, me, std::max(0, n - sh)); add_cover(b, me, std::max(0, n - cv)); p.v[5] = (i16)std::max(sh, n); p.v[6] = (i16)std::max(cv, n);
      }
    } break;
    case H_KILL2: if (sup && P(b, me).hp > 0) if (const int k = support(b, me, p)) heal_frac(b, me, 35 * k, 100); break;
    case H_DEFEATED2:                                                                // 星命之愿：作用在对手身上，对方的帝皇铠甲、水之掩藏挡不住（2026-12-28 实战 4 次）
      if (!on && !bench_mute(b)) if (support(b, me, p, false)) { dispel(b, me, o); pp_zero_rand(b, me, o, 1); }
      break;
    case H_UP:
      if (my_atk(b, me)) {
        if (sup && b.cx.crit) if (const int k = support(b, me, p)) b.cx.up += 35 * k;
        if (on && p.v[1]) b.cx.up += 10 * p.v[1];
      }
      break;
    case H_DOWN: if (foe_atk(b, me) && star) b.cx.down += 10 * star; break;
    case H_PINK_OUT: if (star) b.pk.amt += b.pk.amt * 10 * star / 100; break;
    case H_PINK_IN: if (star) b.pk.amt -= b.pk.amt * 10 * star / 100; break;
    case H_ST_TRY: if (star && (ST_CTRL >> b.st.id & 1)) b.st.immune = 1; break;
  }
}
FX_MISS(2203) { if (b.cx.invalid || b.cx.dodge) imm_atk_n(b, me, 1); }
FX_USE(2238) { const Timed& t = react_fx(b, me, 2238, a[0], {a[1]}); add_fx(b, me, X_2238W, t.turns, -1, 0, {a[1]}); }
FX_ON(2238, H_EXPIRE) {}
FX_ON(5123 /*X_2238W*/, H_DISPELLED) {                                                            // 插入结算：断回合后立刻拿到次免
  const int n = t.a[0];
  if (!find_fx(b, me, 2238)) del_fx(b, me, t);
  count_fx(b, me, E_IMM_ST_N, n);
}
FX_USE(2235) { boost_all(b, me, P(b, me).sm == 1940 && P(b, me).v[1] > 0 ? 2 : 1); }
FX_USE(2236) { add_fx(b, me, X_DOUBLE, -1, a[0], TF_SIDE); }
FX_ON(X_DOUBLE, H_EXPIRE) {}                                                          // 只作计数，由支援逻辑读取
FX_USE(1211) {
  bool ok = false;
  for (int s : {me, opp(me)}) { ok |= clear_up(b, me, s) > 0; ok |= clear_down(b, s) > 0; }
  if (ok) add_shield(b, me, a[0]);
}
FX_USE(1850) { bool ok = dispel(b, me, opp(me)) > 0; ok |= dispel(b, me, me) > 0; if (ok) count_fx(b, me, X_1850, a[0], {a[1]}); }
FX_WHILE(2237, H_POWER) { if (b.cx.atk != me) return; b.cx.varied = 1; const int d = n_alive(b, opp(me)) - n_alive(b, me); if (d > 0) b.cx.power += a[0] * d; }

// ═════════════════ 5. 逆魂·佩特菲德 ═════════════════
FX_ON(X_NOATK_ROUND, H_BLOCK) { if (foe_atk(b, me)) block_dmg(b); }
SOULMARK(1690, hooks({H_APPEAR, H_BATTLE_END, H_UP_LOST, H_AFTER}), sm_1690) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: boost(b, me, DEF, 1); boost(b, me, SPD, 1); break;
    case H_BATTLE_END: if (!has_up(b, me)) cure(b, me); break;
    case H_UP_LOST:
      if (b.ev2 != 2 && inflict(b, me, o, S_STONE) != INF_OK) { dispel(b, me, o); shield_same(b, me, frac(b, me, 1, 3)); }
      break;
    case H_AFTER: {
      if (!my_atk(b, me) || P(b, o).hp <= 0) break;
      if (has_shield(b, me)) {
        drain_fix(b, me, b.s[me].shield * 70 / 100);
        if (inflict(b, me, o, S_STONE, 70) != INF_OK) boost_all(b, me, 1);
      }
      if (const int k = sum_up(b, me)) fix_dmg(b, me, o, 30 * k);
    } break;
  }
}
FX_USE(1034) { if (dispel(b, me, opp(me))) next_fx(b, me, X_NOATK_ROUND, a[0]); }
FX_WHILE(1641, H_AFTER) {
  if (!my_atk(b, me) || !fx_ok(b) || !has_up(b, me) || P(b, me).hp <= 0 || b.cx.dealt <= 0) return;
  const bool low = hp_below(b, me, 1, a[1]); const int v = b.cx.dealt * a[0] / 100;
  const int got = heal(b, me, v); if (low && got > 0) pct_dmg(b, me, opp(me), got);    // 百分比伤害按实际恢复量（opus936805394643157064）
}
FX_USE(1617) { react_fx(b, me, 1617, a[0], {a[1], a[2], a[3]}); }
FX_ON(1617, H_AFTER) { if (foe_atk(b, me) && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) boost_all(b, me, t.a[2]); }

// ═════════════════ 6. 涂蝶 ═════════════════
namespace {
void set_curtain(B& b, int side, int color, bool quiet = false) {
  Timed* t = find_fx(b, side, X_CURTAIN);
  if (!t) t = &add_fx(b, side, X_CURTAIN, -1, -1, TF_SIDE | TF_MARK);
  const int old = t->a[0]; t->a[0] = (i16)color; t->a[2] |= (i16)(1 << color);
  if (!quiet && old && old != color) t->a[1] = b.turn;
  TR("    [%d] 幕变为 %d", side, color);
}
inline bool curtain_changed(B& b, int side) { Timed* t = find_fx(b, side, X_CURTAIN); return t && t->a[1] == b.turn; }
}  // namespace
FX_ON(X_CURTAIN, H_APPEAR, H_LEAVE) {
  Pet& p = P(b, me);
  if (h == H_LEAVE) {                                                                 // 红幕加的抗性下场时撤销
    if (t.a[3] == b.s[me].act + 1) {
      i8& r = p.rs_v[t.a[4]];
      r = (i8)std::max(0, r - t.a[5]);
      t.a[3] = 0;
    }
    return;
  }
  switch (t.a[0]) {
    case 1: true_dmg(b, opp(me), me, p.hp / 100); break;
    case 2: {
      const int k = unique_resist_slot(p);
      if (k < 0) break;
      i8& r = p.rs_v[k]; const int d = std::min(100 - r, 20);
      r = (i8)(r + d); t.a[3] = (i16)(b.s[me].act + 1); t.a[4] = (i16)k; t.a[5] = (i16)d;
    } break;
    case 3: put_st(b, me, S_DILI, 1); break;
    case 4: add_fx(b, me, X_YELLOW, 2, -1, 0); break;
    case 5: if (inflict(b, me, me, S_RAGE, 100, 1) != INF_OK || !has_st(b, me, S_RAGE)) add_fx(b, me, X_BLACKDEBUFF, 3, -1, 0); break;
  }
}
FX_ON(X_YELLOW, H_BLOCK) { if (foe_atk(b, me) && b.cx.crit) block_dmg(b); }
FX_ON(X_BLACKDEBUFF, H_DOWN, H_PINK_OUT) { if (h == H_DOWN) { if (my_atk(b, me)) dmg_cut(b, 50); } else b.pk.amt /= 2; }
FX_ON(X_XUZHICAI, H_ACT_END, H_LEAVE) {
  if (h == H_ACT_END) { if (b.acting == me && P(b, opp(me)).hp > 0) true_dmg(b, me, opp(me), 200 * t.a[0]); }
  else if (b.s[me].act == t.a[1] && (voluntary(b, me) || P(b, me).hp <= 0)) del_fx(b, me, t);   // 主动下场或死亡才消失；玄武在时换下不消失，全队共享（作者 2026-10-22）
}
SOULMARK(2046, hooks({H_GAME_START, H_APPEAR, H_TURN_END}), sm_2046, hooks({H_GAME_START})) {
  switch (h) {
    case H_GAME_START: {
      if (!find_fx(b, me, X_CURTAIN)) set_curtain(b, me, 1, true);
      const int id = p.sk[0] ? SK[p.sk[0]].id : 0, c = id == 38226 ? 4 : id == 38227 ? 3 : id == 38228 ? 2 : 0;
      if (c) set_curtain(b, me, c, true);
    } break;
    case H_APPEAR: if (!find_fx(b, opp(me), X_CURTAIN)) set_curtain(b, opp(me), 1, true); break;
    case H_TURN_END: if (p.hp > 0 && (curtain_changed(b, me) || curtain_changed(b, opp(me)))) { heal_frac(b, me, 1, 3); pp_add_all(b, me, 1); } break;
  }
}
FX_USE(2391) { set_curtain(b, a[0] ? opp(me) : me, a[1]); }
FX_WHILE(2192, H_PRIO) { if (!has_up(b, me)) b.prio[me] += 1; }
FX_USE(2230) { turns_fx(b, me, 2230, a[0], {a[1], a[2], a[3]}); }
FX_ON(2230, H_DMG_PRE) { if (b.cx.atk == me && heal_frac(b, me, 1, t.a[0]) <= 0) inflict(b, me, opp(me), t.a[2], t.a[1]); }
FX_USE(1849) {
  bool ok = false;
  for (int s : {me, opp(me)}) { ok |= clear_up(b, me, s) > 0; ok |= clear_down(b, s) > 0; }
  if (ok) count_fx(b, me, X_1849, a[0], {a[1]});
}
FX_ON(X_1849, H_AFTER) { if (my_atk(b, me) && b.cx.hit) { const int den = t.a[0]; use_cnt(b, me, t); pct_max(b, me, opp(me), 1, den); } }
FX_USE(2355) { add_fx(b, opp(me), X_2355, a[0] + late_use(b, me), -1, 0, {a[1], a[2]}); }          // 绑定对手在场精灵，换下即消失
FX_ON(X_2355, H_DISPELLED) { inflict(b, opp(me), me, t.a[0], 100, t.a[1]); }
FX_USE(2392) {
  const Timed* c = find_fx(b, me, X_CURTAIN);
  if (!c || (c->a[2] & (1 << 2 | 1 << 3 | 1 << 4)) != (1 << 2 | 1 << 3 | 1 << 4)) return;
  Timed* t = find_fx(b, me, X_XUZHICAI);
  if (!t) add_fx(b, me, X_XUZHICAI, -1, -1, TF_SIDE | TF_MARK, {1, b.s[me].act}); else if (t->a[0] < 4) t->a[0]++;
}
FX_MISS(2175) { if (b.cx.invalid || b.cx.dodge) rand_st(b, me, 2, 100, ST_RAND_NL); }

// ═════════════════ 7. 混沌暗王霍德尔 p.w[0]=本回合战斗阶段结束已结算 ═════════════════
namespace {
inline Timed* seed_of(B& b, int side) { return find_fx(b, side, X_SEED); }
void hodir_end(B& b, int me, int turns = 2) {
  if (P(b, me).hp <= 0) return;
  if (hp_below(b, me, 1, 2)) { if (inflict(b, me, opp(me), S_FEAR) != INF_OK) drain_pct(b, me, 1, 3); }
  else if (hp_above(b, me, 1, 2)) add_fx(b, me, E_REFLECT_ST, turns, -1, TF_ROUND, {}, 1204);
}
}  // namespace
FX_ON(X_SEED, H_TURN_END) {                                                           // 成长期每回合随机 1 技能 -1PP，4 回合后长大改为全部 -1
  if (t.a[0] >= 4) pp_sub_all(b, me, 1);
  else { int l[5], n = 0; for (int i = 0; i < 5; i++) if (P(b, me).sk[i] && P(b, me).pp[i] > 0) l[n++] = i; if (n) pp_sub(b, me, l[rnd(b, n)], 1); t.a[0]++; }
}
FX_ON(X_SEED_KILL, H_ENTER) { del_fx(b, me, t); pp_zero_rand(b, opp(me), me, 2); }
SOULMARK(1204, hooks({H_BATTLE_END, H_TURN_END, H_KILL, H_DEFEATED}), sm_1204) {
  const int o = opp(me);
  switch (h) {
    case H_BATTLE_END: p.w[0] = b.turn; hodir_end(b, me); break;
    case H_TURN_END: if (p.w[0] != b.turn) hodir_end(b, me, 1); break;                // 战斗阶段中断：改在回合结束后判断，反弹到下回合扣减点为止（opus894270108712566825）
    case H_KILL: if (seed_of(b, o)) add_fx(b, o, X_SEED_KILL, -1, -1, TF_SIDE); break;
    case H_DEFEATED: if (seed_of(b, o)) inflict(b, me, o, S_FEAR); break;
  }
}
FX_USE(1503) { if (Timed* t = seed_of(b, opp(me))) { del_fx(b, opp(me), *t); fix_dmg(b, me, opp(me), rnd(b, 1, 500)); } }
FX_USE(1501) { if (!seed_of(b, opp(me))) mark_fx(b, opp(me), X_SEED, 0, {0}); }
FX_WHILE(1502, H_PRIO) { if (seed_of(b, opp(me))) b.prio[me] += 1; }
FX_USE(1504) { inflict(b, me, opp(me), S_CURSE, seed_of(b, opp(me)) ? 80 : 40); }
FX_USE(1505) { if (const Timed* t = seed_of(b, opp(me))) fix_dmg(b, me, opp(me), t->a[0] >= 4 ? 400 : 200); }

// ═════════════════ 8. 堕息·迹 p.w[0]=本次登场回合 ═════════════════
namespace {
inline void give_ke(B& b, int side) { mark_fx(b, side, X_KE, TF_KEEP); }
inline void give_hen(B& b, int side) { mark_fx(b, side, X_HEN, TF_KEEP, {0}); }
void first_two(B& b, int me, Pet& p, int h) {                                        // 登场 2 回合内无视对手强化、对手先制最高 3
  if (!p.w[0] || b.turn - p.w[0] >= 2) return;
  if (h == H_SPEED) { if (b.s[me].chose) b.ign_up[opp(me)] = 63; if (b.prio[opp(me)] > 3) b.prio[opp(me)] = 3; }
  else if (b.cx.atk == me) b.ign_up[opp(me)] = 63;
}
}  // namespace
FX_ON(X_KE, H_AFTER) {
  if (!my_atk(b, me)) return;
  del_fx(b, me, t);
  if (find_fx(b, opp(me), X_HEN)) imm_atk_n(b, me, 1); else if (P(b, opp(me)).hp > 0) give_hen(b, opp(me));
}
FX_ON(X_HEN, H_ENTER, H_AFTER, H_VALID, H_DEFEATED) {                                 // t.a[0]=1：带痕重新上场后还没出过手，此时被击败不触发击杀控（opus933855692656214018）
  if (h == H_ENTER) t.a[0] = 1;
  else if (h == H_AFTER) { if (b.cx.atk == me) t.a[0] = 0; }
  else if (h == H_DEFEATED) { if (!t.a[0]) add_fx(b, me, X_HEN_NEXT, -1, -1, TF_SIDE); }
  else if (b.cx.atk == me && b.cx.cat != ATTR && !b.cx.sk->power && !b.cx.invalid) { invalid_skill(b); del_fx(b, me, t); }
}
FX_ON(X_KE_NEXT, H_ENTER) { del_fx(b, me, t); give_ke(b, me); }
FX_ON(X_HEN_NEXT, H_ENTER) { del_fx(b, me, t); inflict(b, opp(me), me, rnd(b, 2) ? S_TIRED : S_FEAR); }
SOULMARK(1745, hooks({H_APPEAR, H_SPEED, H_PRE, H_USE_END, H_TURN_END}), sm_1745, 0, hooks({H_TURN_END})) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; if (p.enters == 1) give_hen(b, o); break;
    case H_SPEED: case H_PRE: first_two(b, me, p, h); break;
    case H_USE_END: {
      if (b.cx.atk != me) break;
      const int n = lost_prio_of(b, me) + lost_prio_of(b, o);
      if (n <= 0) { if (!b.s[me].atk_taken) drop_all(b, me, o, 1); else add_fx(b, me, E_IMM_ST_SIDE, -1, 1, TF_SIDE); }
      else if (n >= 3) { if (b.cx.cat != ATTR) fix_dmg(b, me, o, 100 * n); else heal(b, me, 100 * n); }
    } break;
    case H_TURN_END: if (p.hp <= 0) { reverse_up(b, me, o); add_fx(b, me, X_KE_NEXT, -1, -1, TF_SIDE); } break;
  }
}
FX_USE(2050) { count_fx(b, me, X_2050, a[0], {a[1], a[2]}); }
FX_ON(X_2050, H_VALID) {
  if (b.cx.atk != opp(me) || b.cx.invalid) return;
  const int v = lost_prio_of(b, opp(me)); if (v == t.a[0] || v == t.a[1]) { invalid_skill(b); use_cnt(b, me, t); }
}
FX_USE(69) { bind_next(b, me, 69, a[0]); }                                                 // 对手的体力药剂改为扣除等量体力（不致死，假设）
FX_ON(69, H_HEAL_IN) { if (b.potion && b.hl_tgt == opp(me) && !b.heal_block) { b.heal_block = 1; cost_hp(b, opp(me), b.ev); } }
FX_MISS(2051) { give_ke(b, me); give_hen(b, opp(me)); }

// ═════════════════ 9. 不灭地威·萨瑞卡 ═════════════════
SOULMARK(1474, hooks({H_ROUND_START, H_AFTER}), sm_1474) {
  const int o = opp(me);
  if (h == H_ROUND_START) { for (int k : {DEF, SPD, SPEED}) { boost(b, me, k, 1); drop(b, me, o, k, 1); } return; }
  if (!foe_atk(b, me)) return;
  if (b.cx.dealt > 340) heal(b, me, p.hpmax); else if (b.cx.dealt > 0 && b.cx.dealt < 340) pct_dmg(b, me, o, b.cx.dealt / 2);
}
FX_USE(1351) { const int own = cover_same(b, me, X_COVER, a[0]); add_fx(b, me, X_COVER, -1, -1, 0, {a[1]}).a[6] = (i16)own; }
FX_ON(X_COVER, H_COVER_LOST) {
  const int n = t.a[0]; del_fx(b, me, t); seal_atk(b, opp(me), n);
}
FX_USE(540) { if (!acted_first(b, me)) next_fx(b, me, 58, a[0]); }
FX_USE(774) { if (P(b, me).hp > P(b, opp(me)).hp) pct_max(b, me, opp(me), 1, a[0]); }
FX_WHILE(1086, H_UP) { if (my_atk(b, me) && fx_ok(b) && P(b, me).hp < P(b, opp(me)).hp) b.cx.up += a[0]; }

// ═════════════════ 10. 百罗鬼帝 p.w：0 对手登场时处于诅咒 1～4 鬼祰(魑魅魍魉)持续到的回合 5 2473 已用 p.v[0] 2472 倍数指数 ═════════════════
namespace {
inline bool ghost_on(B& b, const Pet& p, int k) { return p.w[1 + k] >= b.turn; }
int ghost_count(B& b, const Pet& p) { int n = 0; for (int k = 0; k < 4; k++) n += ghost_on(b, p, k); return n; }
void ghost_get(B& b, Pet& p, int k) { p.w[1 + k] = (i16)(b.turn + 1); TR("    鬼祰 %d", k); }
void ghost_gain_any(B& b, Pet& p) {                                                   // 获得 1 种还没有的鬼祰
  int l[4], n = 0; for (int k = 0; k < 4; k++) if (!ghost_on(b, p, k)) l[n++] = k; if (n) ghost_get(b, p, l[rnd(b, n)]);
}
void ghost_lose_any(B& b, Pet& p) { int l[4], n = 0; for (int k = 0; k < 4; k++) if (ghost_on(b, p, k)) l[n++] = k; if (n) p.w[1 + l[rnd(b, n)]] = 0; }
}  // namespace
SOULMARK(2085, hooks({H_APPEAR, H_ROUND_START, H_PRE, H_BLOCK, H_UP, H_PINK_OUT, H_AFTER}), sm_2085) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: {
      if (any_st(b, o)) {
        for (int st : {S_GUARD, S_RAGE, S_CURSE_FIRE, S_CURSE_DEATH, S_CURSE_WEAK, S_XINGCI, S_XINGZHE, S_OVERCLOCK, S_DILI, S_XINGSHU, S_LEIJIE, S_JIANDONG}) if (has_st(b, o, st)) { cure(b, o, bit(st)); put_st(b, o, S_CURSE, 4); }
      } else {
        const Pet& me5 = P(b, me); const Pet& q = P(b, o);
        for (int i = 0; i < (me5.sk[4] ? me5.pp[4] : 0) && i < 4; i++) ghost_gain_any(b, p);
        for (int i = 0; i < (q.sk[4] ? q.pp[4] : 0) && i < 4; i++) ghost_lose_any(b, p);
      }
      if (has_st(b, o, S_CURSE)) { p.w[0] = 1; b.s[o].mute_def = 1; }
    } break;
    case H_ROUND_START: if (p.w[0]) b.s[o].mute_def = 1; break;
    case H_PRE:
      if (!my_atk(b, me)) break;
      if (p.w[0]) b.cx.ign_down = 2;                                                 // 通用、非通用、固定减伤都无视
      if (ghost_on(b, p, 3)) b.cx.ign_cap = 1;
      break;
    case H_BLOCK: if (foe_atk(b, me) && ghost_on(b, p, 1) && b.cx.dmg > 0) block_dmg(b); break;
    case H_UP: if (my_atk(b, me) && ghost_on(b, p, 0)) dmg_up(b, 100); break;
    case H_PINK_OUT: if (ghost_on(b, p, 2) && b.pk.kind == K_PCT) b.pk.amt += b.pk.amt / 4; break;
    case H_AFTER:
      if (b.cx.cat == ATTR) break;
      if (b.cx.def == me) { if (b.cx.dealt < 300) ghost_get(b, p, 0); if (b.cx.dealt > 200) ghost_get(b, p, 1); }
      else if (b.cx.atk == me) { if (b.cx.dealt < 300) ghost_get(b, p, 2); if (b.cx.dealt > 200) ghost_get(b, p, 3); }
      break;
  }
}
FX_USE(2473) {
  Pet& p = P(b, me); if (p.sm != 2085 || p.w[5]) return;
  const int cnt = n_dead(b, me); if (!cnt) return;
  p.w[5] = 1; for (int i = 0; i < cnt && i < 4; i++) ghost_gain_any(b, p);
}
FX_USE(800) { bind_fx(b, me, 800, a[0], {a[1], a[2]}); }
FX_ON(800, H_AFTER) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR) bind_next(b, me, X_CAP250, t.a[0], {t.a[1]}); }
FX_ON(X_CAP250, H_CAP, H_XDMG) {
  if (h == H_CAP) { if (foe_atk(b, me)) dmg_cap(b, t.a[0]); }
  else if (b.xd.tgt == me) b.xd.amt = std::min<i32>(b.xd.amt, t.a[0]);
}
FX_USE(2367) {
  const int o = opp(me); const bool sa = any_st(b, me), sb = any_st(b, o);
  boost_all(b, me, a[0] * (sa && sb ? 2 : 1));
  if (sb) { cure(b, o); bind_next(b, me, BK_NO_SWITCH, a[1]); }
  if (sa) {
    cure(b, me);
    for (int i = 0; i < b.s[me].n; i++) { const Pet& q = b.s[me].pet[i]; const int v = q.hpmax / a[2]; if (i == b.s[me].act) heal(b, me, v); else heal_bench(b, me, i, v); }
  }
}
FX_USE(796) { turns_fx(b, me, 796, a[0], {a[1]}); }
FX_ON(796, H_USE_END, H_POST) {                                             // 实际在自己的技能结束时吸取，0 血也触发（opus1197388538014859269）；当回合没出手的仍在扣减点前结算
  if (h == H_USE_END ? b.cx.atk != me : t.a[1] == b.turn) return;
  t.a[1] = b.turn; if (P(b, opp(me)).hp > 0) drain_fix(b, me, P(b, opp(me)).hp / t.a[0], true);
}
FX_USE(2470) { if (has_down(b, me)) clear_down(b, me); else clear_up(b, me, opp(me)); }
FX_USE(2471) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) { dispel(b, me, opp(me)); inflict(b, me, me, a[2]); } }
FX_USE(2440) { kill_fx(b, me, 2440, {a[0], a[1]}); }
FX_ON(2440, H_NOT_KILL) { if (b.s[me].atk_dealt > 0) heal(b, me, b.s[me].atk_dealt * t.a[0] / 100); else bind_next(b, me, BK_NO_SWITCH, t.a[1], {}, 2440); }
FX_USE(726) { next_fx(b, me, 726, a[0]); }
FX_ON(726, H_VALID) { if (foe_atk(b, me) && acted_first(b, opp(me)) && !b.cx.invalid) invalid_skill(b); }
FX_USE(2469) {
  Pet& p = P(b, me); if (p.sm != 2085) return;
  const int cnt = ghost_count(b, p); if (!cnt) return;
  for (int k = 0; k < 4; k++) p.w[1 + k] = 0;
  for (int i = 0; i < cnt; i++) { heal_frac(b, me, 1, 4); pp_add_all(b, me, 1); }
  if (cnt >= 4) for (int s : {me, opp(me)}) add_fx(b, s, X_GUILING, 4 + late_use(b, me), -1, TF_SIDE);
}
FX_ON(X_GUILING, H_MASK, H_ST_TRY, H_HEAL_IN, H_PRE) {
  switch (h) {
    case H_MASK: if (b.ev == me) b.mk_lock[me] = 1; break;
    case H_ST_TRY: b.st.immune = 1; break;
    case H_HEAL_IN: if (b.hl_tgt == me) b.heal_block = 1; break;
    case H_PRE: if (b.cx.atk == me) b.cx.fx_off = 1; break;
  }
}
FX_USE(2472) {
  const int o = opp(me); Pet& p = P(b, me);
  i32 d = 4; for (int i = 0; i < p.v[0] && d < p.hpmax; i++) d *= 4;
  d = std::min<i32>(d, p.hpmax);
  int missed = 0;
  for (int i = 0; i < b.s[o].n; i++) {
    const Pet& q = b.s[o].pet[i]; if (!alive(q) || q.hp <= 0) continue;
    if (i == b.s[o].act) { fix_dmg(b, me, o, d); missed += b.pk_miss(); continue; }
    missed += bench_fix(b, me, o, i, d) < 0;       // 场下 1 血保留 1 点的算受到了（官方 2026-05-08 修复）
  }
  if (p.sm == 2085) p.v[0] = (i16)std::min(8, p.v[0] + missed);
}
FX_WHILE(1843, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && b.cx.dealt > a[0]) inflict(b, me, opp(me), a[2], a[1]); }

// ═════════════════ 11. 龙仪·机械塔克林 p.w[0]=本次登场回合 ═════════════════
namespace {
const u8 CTRL_LIST[] = {S_PARA, S_FEAR, S_TIRED, S_SLEEP, S_STONE, S_FREEZE, S_PALSY, S_ASH, S_CURSE, S_INFECT, S_SHENYOU, S_KONGDING, S_KUANGXIN};
}
FX_ON(X_SEALALL, H_VALID) { if (b.cx.atk == opp(me) && !b.cx.invalid) invalid_skill(b); }
FX_ON(X_ATKFXOFF, H_VALID) { if (foe_atk(b, me)) b.cx.fx_off = 1; }
FX_ON(X_PRIOOFF, H_SPEED) { prio_off(b, opp(me)); }
FX_ON(X_TOTEM, H_POWER, H_ROUND_START, H_BATTLE_END, H_ST_TRY, H_LEAVE) {
  switch (h) {
    case H_POWER: if (foe_atk(b, me) && b.cx.eff > 2.f) b.cx.eff = 2.f; break;
    case H_ROUND_START: shield_same(b, me, t.a[0] & 4 ? 300 : 0, t.a[0] & 2 ? 300 : 0, true); break;
    case H_BATTLE_END: if (t.a[0] & 1) heal(b, me, 300); break;
    case H_ST_TRY: if (t.a[0] & 1) for (int i = 0; i < (int)sizeof CTRL_LIST; i++) if (CTRL_LIST[i] == b.st.id && (t.a[2] >> i & 1)) b.st.immune = 1; break;
    case H_LEAVE: if (b.s[me].act == t.a[4]) t.turns = 2; break;                     // 塔克林下场后独立存在 2 回合
  }
}
SOULMARK(1509, hooks({H_APPEAR, H_BATTLE_END}), sm_1509) {
  Timed* t = find_fx(b, me, X_TOTEM);
  if (h == H_APPEAR) {
    p.w[0] = b.turn;
    if (!t) add_fx(b, me, X_TOTEM, -1, -1, TF_SIDE | TF_MARK, {0, 0, 0, 0, b.s[me].act});
    else { t->turns = -1; t->a[4] = b.s[me].act; }
    return;
  }
  if (!t || p.hp <= 0) return;
  int open = 0;
  if (is_ctrl(b, me)) open |= 1;
  if (has_down(b, me)) open |= 2;
  for (int i = 0; i < 4; i++) if (p.sk[i] && !p.pp[i]) open |= 4;
  open &= ~t->a[1];
  if (open) {
    t->a[0] |= (i16)open; t->a[1] |= (i16)open;
    if (open & 1) {
      u64 m = p.stmask & ST_CTRL; cure(b, me, ST_CTRL);                             // 官方结构化描述：解除控制类异常并随机记录其中的至多 3 种
      for (int k = 0; k < 3; k++) { const int x = st_draw(b, m); for (int i = 0; i < (int)sizeof CTRL_LIST; i++) if (CTRL_LIST[i] == x) t->a[2] |= (i16)(1 << i); }
    }
    if (open & 2) plain(bind_next(b, me, BK_FOE_PRIO, 1, {1}, 1509));
    if (open & 4) bind_next(b, me, BK_NO_SWITCH, 1, {}, 1509);                      // 锁切换绑对手，同 2080
    if (b.turn == p.w[0]) { plain(bind_next(b, me, X_PRIOOFF, 1)); t->a[5] = 1; }
  }
  if (t->a[5] && !t->a[3]) pp_add_all(b, me, 1);
}
FX_USE(1368) { const int o = opp(me); if (b.s[o].shield > 0) { clear_shield(b, o); bind_next(b, me, X_SEALALL, a[0]); } }
FX_USE(1738) {
  const int o = opp(me); bool ok = false;
  for (int s : {me, o}) { ok |= dispel(b, me, s) > 0; ok |= clear_up(b, me, s) > 0; }
  if (ok) inflict(b, me, o, a[1], a[0]);
  if (const Timed* t = find_fx(b, me, X_TOTEM); t && t->a[0]) add_fx(b, me, E_SEAL_ATTR_T, 1, -1, 0);
}
FX_USE(1739) {
  const int o = opp(me); Timed* t = find_fx(b, me, X_TOTEM); const int bits = t ? t->a[0] : 0;
  if (t) { t->a[0] = 0; t->a[3] = 1; }
  if (!bits) { if (dispel(b, me, o)) heal_frac(b, me, 1, a[3]); return; }
  if (bits & 1) react_fx(b, me, BK_ATTR_FX_OFF, a[0], {}, 1739);
  if (bits & 2) react_fx(b, me, X_ATKFXOFF, a[1]);
  if (bits & 4) pp_zero_rand(b, me, o, a[2]);
}

// ═════════════════ 12. 迹 p.w[0]=本次登场回合 ═════════════════
SOULMARK(1716, hooks({H_APPEAR, H_SPEED, H_PRE, H_TURN_END}), sm_1716, 0, hooks({H_TURN_END})) {
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; break;
    case H_SPEED: case H_PRE: if (p.w[0] == b.turn) first_two(b, me, p, h); break;
    case H_TURN_END: if (p.hp <= 0) reverse_up(b, me, opp(me)); break;
  }
}

// ═════════════════ 13. 西塔伦 p.w[0]=本回合无能力下降 ═════════════════
FX_ON(X_SIDECRIT, H_POWER) { if (my_atk(b, me)) b.cx.must_crit = 1; }
SOULMARK(1841, hooks({H_ROUND_START, H_UP, H_DOWN, H_DEFEATED2}), sm_1841) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      if (has_down(b, me) && reverse_down(b, me)) heal_frac(b, me, 30, 100);
      if (!has_down(b, me)) p.w[0] = b.turn;                                         // 三句依次结算：反转成功后已不处于能力下降，增减伤照给
      break;
    case H_UP: if (my_atk(b, me) && p.w[0] == b.turn) b.cx.up += 50; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[0] == b.turn) b.cx.down += 25; break;
    case H_DEFEATED2: clear_up(b, me, o); dispel(b, me, o); add_fx(b, me, X_SIDECRIT, 3, -1, TF_SIDE); break;
  }
}
FX_USE(618) {
  add_fx(b, me, X_618NEXT, -1, -1, TF_SIDE, {a[0], a[1]});
  if (P(b, me).hp > 0) lose_hp(b, me, P(b, me).hp, me, K_COST);
}
FX_ON(X_618NEXT, H_ENTER) { const int n = t.a[0], v = t.a[1]; del_fx(b, me, t); add_fx(b, me, X_618REGEN, n, -1, TF_ROUND, {v}); }
FX_ON(X_618REGEN, H_POST) { heal(b, me, t.a[0]); }
FX_USE(1319) { add_fx(b, me, X_1319, -1, -1, TF_KEEP, {a[0], a[1], a[2], a[3], a[4], a[5]}); }
FX_ON(X_1319, H_DEFEATED2) { const Timed c = t; del_fx(b, me, t); add_fx(b, me, X_1319NEXT, -1, -1, TF_SIDE, {c.a[0], c.a[1], c.a[2], c.a[3], c.a[4], c.a[5]}); }
FX_ON(X_1319NEXT, H_ENTER) { const Timed c = t; del_fx(b, me, t); for (int i = 0; i < 6; i++) if (c.a[i] > 0) boost(b, me, i, c.a[i]); }

// ═════════════════ 14. 华光之翼·杰洛恩 p.w：0 出手前该技能 PP 为满 1 先制回合 2 附加固伤回合 ═════════════════
SOULMARK(1898, hooks({H_PRE, H_AFTER, H_TURN_END, H_PRIO}), sm_1898) {
  const int o = opp(me);
  switch (h) {
    case H_PRE:
      if (b.cx.atk != me) break;
      p.w[0] = b.cx.slot >= 0 && p.pp[b.cx.slot] >= p.ppmax[b.cx.slot];
      if (p.w[2] == b.turn) fix_dmg(b, me, o, 350);   // “使用技能时”是命中前时点（12 表 02[6]、02[31]），早于技能效果（实战 、）
      break;
    case H_AFTER:
      if (b.cx.atk != me || !b.cx.hit || P(b, o).hp <= 0) break;
      if (!any_st(b, o)) inflict(b, me, o, b.cx.cat == ATTR ? S_DAZE : S_BLIND);
      else if (p.w[0]) { cure(b, o); put_st(b, o, S_SLEEP, rnd(b, b.cfg.st_min, b.cfg.st_max)); }
      break;
    case H_TURN_END:
      if (p.hp <= 0) break;
      if (hp_below(b, me, 1, 2)) p.w[1] = (i16)(b.turn + 1); else if (hp_above(b, me, 1, 2)) p.w[2] = (i16)(b.turn + 1);   // 按恢复之前的体力判断（实战 ：324 回到 674，得到的是先制+1）
      heal(b, me, 350);
      break;
    case H_PRIO: if (p.w[1] == b.turn) b.prio[me] += 1; break;
  }
}
FX_WHILE(2242, H_PRIO) { const Pet& p = P(b, me); const int k = b.s[me].arg; if (k >= 0 && k < 5 && p.pp[k] < p.ppmax[k]) b.prio[me] += 1; }
FX_USE(2243) { if (acted_first(b, me)) add_fx(b, me, X_REBIRTH, -1, 1, TF_KEEP); }
FX_ON(X_REBIRTH, H_LETHAL) {
  if (b.le.kind == K_KILL || b.le.kind == K_COST || b.le.keep) return;
  use_cnt(b, me, t); b.le.keep = P(b, me).hpmax; pp_add_all(b, me, 99); TR("    [%d] 重生", me);
}
FX_USE(2021) { turns_fx(b, me, 2021, a[0], {a[1], a[2], a[3]}); }
FX_ON(2021, H_DMG_PRE) { if (b.cx.atk == me) { if (hp_below(b, me, 1, t.a[1])) drain_fix(b, me, t.a[2]); else heal(b, me, t.a[0]); } }
FX_WHILE(1472, H_UP) { if (my_atk(b, me) && fx_ok(b) && has_up(b, me)) b.cx.up += a[0] * (acted_first(b, me) ? 2 : 1); }
FX_WHILE(732, H_AFTER) { if (my_atk(b, me) && fx_ok(b) && !b.cx.crit) for (int i = 0; i < 6 && i < n; i++) if (a[i] > 0) boost(b, me, i, a[i]); }

// ═════════════════ 15. 命运之轮·莫伊莱 p.w[0]=对手主动切换后全部触发的回合 ═════════════════
namespace {
// 轮子效果出自魂印，不算可消除的回合类效果（：御·幻羽神涤的消除没成功，图标 841 没出现，对手这一下照样打到人、神羽照样用掉）
constexpr int WHEEL = TF_ROUND | TF_LOCK;
void wheel_heng(B& b, int me, int k) {
  const int o = opp(me);
  if (k == 0) { boost_all(b, me, 1); add_shield(b, me, 200 - b.s[me].shield); add_cover(b, me, 200 - b.s[me].cover); }
  else { pp_zero_rand(b, me, o, 1); add_fx(b, me, E_NO_SELF_HEAL, 1, -1, WHEEL, {}, 1499); }
}
void wheel_jie(B& b, int me, int k) {
  if (k == 0) { drop_all(b, me, opp(me), 1); add_fx(b, me, X_PINKUP, 1, -1, WHEEL | TF_DELAY); }
  else { heal_frac(b, me, 1, 3); add_fx(b, me, BK_PRIO, 1, -1, WHEEL | TF_DELAY, {1}, 1499); }
}
}  // namespace
FX_ON(X_PINKUP, H_PINK_OUT) { b.pk.amt += b.pk.amt * 3 / 10; }
SOULMARK(1499, hooks({H_ROUND_START, H_BATTLE_END, H_OPP_ENTER}), sm_1499) {
  switch (h) {
    case H_OPP_ENTER: if (voluntary(b, opp(me))) p.w[0] = b.turn; break;
    case H_ROUND_START: if (p.w[0] == b.turn) { wheel_heng(b, me, 0); wheel_heng(b, me, 1); } else wheel_heng(b, me, rnd(b, 0, 1)); break;
    case H_BATTLE_END: if (p.hp <= 0) break; if (p.w[0] == b.turn) { wheel_jie(b, me, 0); wheel_jie(b, me, 1); } else wheel_jie(b, me, rnd(b, 0, 1)); break;
  }
}
FX_WHILE(1454, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], a[1]); } }
FX_USE(1454) { const int hits = b.cx.hits; for (int k = 0; k < hits && P(b, opp(me)).hp > 0; k++) if (chance(b, a[2])) fix_dmg(b, me, opp(me), a[3]); }
FX_USE(1727) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) count_fx(b, me, X_1727, a[2], {a[3]}); }
FX_ON(X_1727, H_BLOCK) {
  if (!foe_atk(b, me) || b.cx.dmg <= 0) return;
  const int v = b.cx.dmg * t.a[0] / 100; block_dmg(b); use_cnt(b, me, t); pct_dmg(b, me, opp(me), v);
}
FX_USE(1492) { if (has_down(b, opp(me))) rand_st(b, me, a[0]); }
FX_WHILE(1639, H_POWER) { if (my_atk(b, me) && has_up(b, me)) b.cx.must_crit = 1; }
FX_USE(1697) { const int v = frac(b, me, a[0], 100); if (pct_dmg(b, me, opp(me), v) <= 0 && (b.pk.immune || b.pk.barred)) true_dmg(b, me, opp(me), v); }   // 臣服时同 1788

// ═════════════════ 16. 艾欧丽娅 p.w[0]=本次出手时体力低于对手 ═════════════════
FX_ON(X_AIOU, H_SPEED, H_PRE) { if (h == H_SPEED ? b.s[me].chose : b.cx.atk == me) b.ign_up[opp(me)] = 63; }
SOULMARK(1209, hooks({H_ROUND_START, H_PRE, H_UP, H_DMG_PRE, H_AFTER}), sm_1209) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START: { const SkillDef* sk = chosen(b, me); if (sk && sk->cat != ATTR) add_fx(b, me, X_AIOU, 1, -1, TF_ROUND); } break;
    case H_PRE: if (b.cx.atk == me) p.w[0] = p.hp < P(b, o).hp; break;
    case H_DMG_PRE: if (b.cx.atk == me && P(b, o).hp > 0) drain_fix(b, me, 200); break;                  // 官方结构化描述：每次使用技能都吸取，体力低于对手只管额外 25%
    case H_UP: if (my_atk(b, me)) { b.cx.up += 60; if (p.w[0]) dmg_up(b, 25); } break;
    case H_AFTER: if (my_atk(b, me) && b.cx.dealt > 0 && chance(b, 60)) pct_dmg(b, me, o, b.cx.dealt / 2); break;
  }
}
FX_USE(626) { int ix[6] = {0, 1, 2, 3, 4, 5}; for (int k = 0; k < a[0] && k < 6; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); boost(b, me, ix[k], a[1]); } }
FX_USE(1242) {                                                                        // p.v[0]=连续未触发次数
  Pet& p = P(b, me); const int miss = p.v[0];
  if (chance(b, a[0] + a[2] * miss)) { dmg_up(b, ((miss ? a[3] : a[1]) - 1) * 100); p.v[0] = 0; } else p.v[0] = (i16)std::min(10, miss + 1);
}

// ═════════════════ 17. 混沌·哈肯萨 ═════════════════
SOULMARK(999, hooks({H_DMG_PRE, H_BATTLE_END}), sm_999) {
  const int o = opp(me);
  if (h == H_DMG_PRE) { if (my_atk(b, me)) fix_dmg(b, me, o, b.turn * 18); return; }
  if (p.hp <= 0 || P(b, o).hp <= 0) return;
  if (P(b, o).hp > p.hp) { const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got); }
  else if (P(b, o).hp < p.hp) plain(next_fx(b, me, BK_PRIO, 1, {1}, 999));
}
FX_USE(944) { react_fx(b, me, 944, a[0], {a[1]}); }
FX_ON(944, H_DMG_PRE) { if (foe_atk(b, me)) pct_dmg(b, me, opp(me), (panel_val(b, me, DEF) + panel_val(b, me, SPD)) * t.a[0] / 100); }
FX_WHILE(604, H_POWER) { if (b.cx.atk == me) b.cx.power = (i16)used_pct(b, me, rnd(b, a[0], a[1]), a[2], a[3]); }
FX_USE(15) { inflict(b, me, opp(me), S_FEAR, a[0]); }

// ═════════════════ 18. 王之哈莫 p.v：0 免异常（下场保留） 1 体力上限已提升；p.w：0 低体回血回合 1 回合开始时的比较（1 高 2 低，0 已处理） ═════════════════
SOULMARK(396, hooks({H_GAME_START, H_ROUND_START, H_VALID, H_DOWN, H_ST_TRY, H_TURN_END}), sm_396, hooks({H_GAME_START})) {
  const int o = opp(me);
  switch (h) {
    case H_GAME_START:
      if (!p.v[1]) { p.v[1] = 1; const int d = p.hpmax0 / 5; p.hpmax0 = (i16)(p.hpmax0 + d); p.hpmax = (i16)(p.hpmax + d); p.hp = (i16)(p.hp + d); }
      break;
    case H_ROUND_START: p.w[1] = p.hp > P(b, o).hp ? 1 : p.hp < P(b, o).hp ? 2 : 3; break;
    case H_VALID:                                                                    // 本回合第一个技能命中前才激活；双方都不出手就一直沿用旧状态（opus856691554329296916）
      if (p.w[1]) { p.v[0] = p.w[1] == 1; if (p.w[1] == 2) p.w[0] = b.turn; p.w[1] = 0; }
      break;
    case H_DOWN:
      if (foe_atk(b, me)) { const int step = (p.hpmax - p.hp) * 10 / p.hpmax, cut = 75 - 15 * step; if (cut > 0) dmg_cut(b, cut); dmg_cut(b, 20); }
      break;
    case H_ST_TRY: if (p.v[0]) b.st.immune = 1; break;
    case H_TURN_END: if (p.w[0] == b.turn && p.hp > 0) heal_frac(b, me, 1, 3); break;
  }
}
FX_USE(884) { count_fx(b, me, BK_FOE_SEAL_ANY, 1); }

// ═════════════════ 19. 星光·丽莎布布 p.w：0 体力高于对手回合 1 低于对手回合 ═════════════════
namespace {
constexpr int TY_FIRE = 3, BK_XINGHAI = 4706 /*fx_b3 的星海之浸*/;
void entwine(B& b, int tgt) { add_fx(b, tgt, X_XINGFANG, 3, -1, TF_MARK); }
}
FX_ON(X_XINGFANG, H_DOWN, H_AFTER) {                                                  // 持有者=被缠方
  if (h == H_DOWN) { if (my_atk(b, me)) dmg_cut(b, 50); return; }
  if (!foe_atk(b, me) || !b.cx.hit || b.cx.dealt <= 0) return;
  const int d = b.cx.dealt;
  pct_dmg(b, opp(me), me, d / 2);
  if (has_type(b, opp(me), TY_FIRE)) { del_fx(b, me, t); true_dmg(b, opp(me), me, d); }          // “对手为火系”：对手=打过来的一方（名词解释 268；星光三主宠的火引燃藤、草吸水、水浇火，由队友触发）
}
SOULMARK(1847, hooks({H_APPEAR, H_ROUND_START, H_AFTER, H_DOWN, H_TURN_END}), sm_1847) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: if (nemesis(b, me, o)) entwine(b, o); break;
    case H_AFTER: if (my_atk(b, me) && P(b, o).hp > 0) entwine(b, o); break;
    case H_ROUND_START: if (p.hp > P(b, o).hp) p.w[0] = b.turn; else if (p.hp < P(b, o).hp) p.w[1] = b.turn; break;
    case H_DOWN: if (foe_atk(b, me) && p.w[0] == b.turn) b.cx.down += 50; break;
    case H_TURN_END: if (p.w[1] == b.turn && p.hp > 0) heal_frac(b, me, 35, 100); break;
  }
}
FX_USE(870) { drain_fix(b, me, a[0]); }
FX_USE(46) { count_fx(b, me, X_BLOCKN, a[0]); }
FX_ON(X_BLOCKN, H_BLOCK) { if (foe_atk(b, me)) { block_dmg(b); use_cnt(b, me, t); } }
FX_USE(1004) { turns_fx(b, me, 1004, a[0], {a[1]}); }
FX_ON(1004, H_AFTER) { if (b.cx.atk == me) fix_dmg(b, me, opp(me), t.a[0] * (P(b, me).hp > P(b, opp(me)).hp ? 2 : 1)); }
FX_USE(599) { react_fx(b, me, 599, a[0], {a[2], a[1]}, a[1]); }                                        // a1：0 只减物理，1 只减特殊，2 都减
FX_ON(599, H_DOWN) { if (foe_atk(b, me) && (t.a[1] == 2 || t.a[1] == (b.cx.cat == PHY ? 0 : 1))) b.cx.down += t.a[0]; }
FX_USE(444) { pp_sub_all(b, opp(me), 1); pp_add_all(b, me, 1); }
FX_WHILE(2180, H_UP) { if (my_atk(b, me) && fx_ok(b) && find_fx(b, opp(me), BK_XINGHAI)) b.cx.up += a[0] * (P(b, me).hp < P(b, opp(me)).hp ? 2 : 1); }
FX_USE(497) { fix_dmg(b, me, opp(me), used_pct(b, me, a[0], a[1], a[2]) * (nemesis(b, opp(me), me) ? 2 : 1)); }

// ═════════════════ 20. 天奔流·东辉 p.w：0 登场回合 1 首回合判定成立 2 减粉百分比 3 减粉到期回合 4 免弱化到期回合 ═════════════════
SOULMARK(1639, hooks({H_APPEAR, H_ROUND_START, H_AFTER, H_BATTLE_END, H_PINK_IN, H_ST_TRY}), sm_1639) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: p.w[0] = b.turn; break;
    case H_ROUND_START: { const SkillDef* sk = chosen(b, me); if (p.w[0] == b.turn && !has_up(b, o) && sk && sk->cat != ATTR) p.w[1] = b.turn; } break;
    case H_AFTER: if (my_atk(b, me) && p.w[1] == b.turn && dispel(b, me, o)) inflict(b, me, o, S_TIRED); break;
    case H_BATTLE_END: {
      if (p.hp <= 0) break;
      if (p.w[1] == b.turn) add_shield(b, me, frac(b, me, 1, 3));
      int cnt = 0, all = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) { all++; cnt += p.pp[i] < p.ppmax[i]; }
      if (!cnt) break;
      p.w[2] = (i16)(20 * cnt); p.w[3] = (i16)(b.turn + 1);
      if (cnt == all) { pp_add_all(b, me, 1); clear_up(b, me, o); heal_frac(b, me, 1, 3); cure(b, me, ST_WEAK); p.w[4] = (i16)(b.turn + 1); }
    } break;
    case H_PINK_IN: if (p.w[3] >= b.turn) b.pk.amt -= b.pk.amt * std::min<int>(100, p.w[2]) / 100; break;
    case H_ST_TRY: if (p.w[4] >= b.turn && (ST_WEAK >> b.st.id & 1)) b.st.immune = 1; break;
  }
}
FX_MISS(1861) { if (b.cx.invalid || b.cx.dodge) { dispel(b, me, opp(me)); inflict(b, me, opp(me), S_SILENCE, 100, 3); } }
FX_USE(1862) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) pp_sub_all(b, me, a[2]); }
FX_USE(1419) {
  bool ok = clear_up(b, me, me) > 0; ok |= clear_up(b, me, opp(me)) > 0;
  if (ok) { count_fx(b, me, E_IMM_ST_N, a[0]); pp_zero_rand(b, me, opp(me), a[1]); }
}
FX_USE(684) { if (has_down(b, me) || has_down(b, opp(me))) fix_dmg(b, me, opp(me), a[0]); clear_down(b, me); }
FX_USE(763) { if (!has_up(b, me)) for (int i = 0; i < 6 && i < n; i++) if (a[i] > 0) boost(b, me, i, a[i]); }
FX_USE(1737) {
  const Pet& p = P(b, me); int k = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) k += p.ppmax[i] - p.pp[i];
  if (k && fix_dmg(b, me, opp(me), k * a[0]) <= 0 && b.pk.immune) true_dmg(b, me, opp(me), k * a[0]);
}

// ═════════════════ 21. 埃斯宾诺 p.w：0 本回合受粉响应次数 1 该计数所在回合 ═════════════════
namespace {
int pp_total(const Pet& p) { int k = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) k += p.pp[i]; return k; }
void espino_react(B& b, int me) {
  const int o = opp(me); Pet& p = P(b, me); Pet& q = P(b, o);
  if (q.hp <= 0) return;
  if (pp_total(p) > pp_total(q)) {
    int got = 0; for (int i = 0; i < 5; i++) if (q.sk[i]) { const int was = q.pp[i]; pp_add(b, o, i, 99); got += q.pp[i] - was; }
    if (!got) return;
    int top = 0; for (int i = 0; i < 5; i++) if (p.sk[i]) top = std::max<int>(top, p.pp[i]);
    bool zero = false; for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] == top) { pp_sub(b, me, i, got); zero |= p.pp[i] == 0; }
    if (zero) plain(bind_fx(b, me, X_NOHEAL, 2));   // 魂印给的 2 回合：不是回合类效果，自己的深度宁谧也消不掉、不算“消除成功”
    return;
  }
  int got = 0; for (int i = 0; i < 5; i++) got += pp_sub(b, o, i, 1);
  int low = -1; for (int i = 0; i < 5; i++) if (p.sk[i] && (low < 0 || p.pp[i] < p.pp[low])) low = i;
  if (low >= 0 && got) pp_add(b, me, low, got);
  const i16 before = q.hp; drain_fix(b, me, 240);
  if (q.hp < before) return;
  for (int d : {-1, 1}) for (int i = b.s[o].act + d; i >= 0 && i < b.s[o].n; i += d) if (!b.s[o].pet[i].gone) { bench_hurt(b, me, o, i, 240); break; }
}
}  // namespace
FX_ON(X_NOHEAL, H_HEAL_IN) { if (b.hl_tgt == opp(me)) b.heal_block = 1; }
SOULMARK(2101, hooks({H_PINK_IN, H_HURT}), sm_2101) {
  if (h == H_PINK_IN) {
    const int mine = pp_total(p), foe = pp_total(P(b, opp(me))), k = foe ? std::min(8, mine / foe) : 8;
    for (int i = 0; i < k; i++) b.pk.amt -= b.pk.amt / 2;
    return;
  }
  if ((b.hu.kind != K_FIX && b.hu.kind != K_PCT) || p.hp <= 0) return;
  if (const int seg = b.turn + (b.ticked ? 1 : 0); p.w[1] != seg) { p.w[1] = (i16)seg; p.w[0] = 0; }   // 回合扣减之后受到的占用下回合的计数（cv48942360）
  if (p.w[0] >= 10) return;
  p.w[0]++;
  const auto sv = b.pk; espino_react(b, me); b.pk = sv;
}
FX_USE(2406) { if (!drop_all(b, me, opp(me), a[0])) pp_sub_all(b, opp(me), a[1]); }
FX_USE(2260) { react_fx(b, me, 2260, a[0], {a[1]}); }
FX_ON(2260, H_ST_TRY) { if (b.st.id != t.a[0]) b.st.immune = 1; }
FX_WHILE(1857, H_POWER) {
  if (b.cx.atk != me) return;
  const Pet& q = P(b, opp(me)); bool low = false; for (int i = 0; i < 5; i++) low |= q.sk[i] && q.pp[i] < a[1];
  b.cx.power = (i16)(b.cx.power * (100 + a[0] * (low ? 2 : 1)) / 100);
}
FX_USE(2407) { const int d = pp_total(P(b, opp(me))) - pp_total(P(b, me)); if (d > 0 && a[0] > 0) fix_dmg(b, me, opp(me), d / a[0] * a[1]); }
FX_USE(2306) { count_fx(b, me, X_2306, a[0], {a[1], a[2]}); }
namespace {
void floor_hit(B& b, int me, i32 d) {                                                 // 技能无效时仍造成的保底攻击伤害：只过护盾
  Side& s = b.s[opp(me)]; const i32 c = std::min<i32>(s.shield, d); s.shield -= (i16)c;
  if (d > c) lose_hp(b, opp(me), d - c, me, K_ATK);
}
}
FX_ON(X_2306, H_AFTER) {
  if (b.cx.atk != me || !b.cx.invalid || P(b, opp(me)).hp <= 0) return;
  const int st = t.a[0], low = t.a[1]; use_cnt(b, me, t);
  inflict(b, me, opp(me), st);
  if (b.cx.cat != ATTR) floor_hit(b, me, low);
}

// ═════════════════ 22. 费德约克 ═════════════════
FX_ON(X_FED, H_ENTER, H_PRIO, H_UP, H_AFTER) {
  if (h == H_ENTER) {                                                                 // 下只出战精灵拿到手后只绑定它自己
    if (t.fl & TF_SIDE) { const int x = t.a[0], y = t.a[1]; del_fx(b, me, t); add_fx(b, me, X_FED, -1, -1, 0, {x, y}); }
    return;
  }
  if (h == H_PRIO) { if (const SkillDef* sk = chosen(b, me); sk && t.a[sk->cat == ATTR] > 0) b.prio[me] += 2; return; }
  if (h == H_UP) { if (my_atk(b, me) && t.a[0] > 0) b.cx.up += 100; return; }
  if (b.cx.atk != me) return;
  const int k = b.cx.cat == ATTR; if (t.a[k] > 0) t.a[k]--;
  if (!t.a[0] && !t.a[1]) del_fx(b, me, t);
}
FX_ON(X_FEDFOE, H_PRIO, H_DOWN) { if (h == H_PRIO) b.prio[opp(me)] -= 2; else if (foe_atk(b, me)) b.cx.down += 50; }
SOULMARK(707, hooks({H_DEFEATED}), sm_707, 0, hooks({H_DEFEATED})) {
  add_fx(b, me, X_FED, -1, -1, TF_SIDE, {2, 2});
  add_fx(b, me, X_FEDFOE, 2, -1, TF_SIDE | TF_DELAY);
}
FX_USE(169) { turns_fx(b, me, 169, a[0], {a[1], a[2]}); }
FX_ON(169, H_AFTER) { if (b.cx.atk == me && P(b, opp(me)).hp > 0) inflict(b, me, opp(me), t.a[1], t.a[0]); }
FX_USE(405) { if (acted_first(b, me)) fix_dmg(b, me, opp(me), a[0]); }
FX_USE(1189) { if (!acted_first(b, me)) drain_fix(b, me, a[0]); }
FX_USE(1190) { if (dispel(b, me, opp(me))) for (int i = 0; i < 6 && i < n; i++) if (a[i] < 0) drop(b, me, opp(me), i, -a[i]); }
FX_USE(88) { if (chance(b, a[0])) dmg_up(b, (a[1] - 1) * 100); }

// ═════════════════ 23. 迪斯伯德 p.w[0]=本回合开始时无异常 ═════════════════
SOULMARK(1410, hooks({H_ROUND_START, H_DOWN, H_AFTER}), sm_1410) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      if (!any_st(b, me)) p.w[0] = b.turn;
      else if (has_up(b, o)) steal_up(b, me, o); else rand_st(b, me, 2);
      break;
    case H_DOWN: if (foe_atk(b, me) && p.w[0] == b.turn) b.cx.down += 50; break;
    case H_AFTER: if (foe_atk(b, me) && p.w[0] == b.turn && b.cx.dealt > 300) inflict(b, me, o, S_BLIND); break;
  }
}
FX_USE(2542) { reshield(b, me, X_2542, a[0]); if (has_shield(b, me)) add_fx(b, me, X_2542, -1, -1, 0, {a[1], a[2]}); }
FX_ON(X_2542, H_ST_IN, H_SHIELD_LOST) {
  if (h == H_SHIELD_LOST) { del_fx(b, me, t); return; }
  if (b.st.tgt != me || !has_shield(b, me)) return;   // 进来的就是同一种异常也改成本效果的回合数（实战 ：登场的 1 回合砥砺变 3 回合）
  if (b.st.id == t.a[1] && b.st.turns == t.a[0]) return;   // 本效果刚换成的异常不再换一次，否则无限递归
  const int n = t.a[0], st = t.a[1]; cure(b, me, bit(b.st.id)); b.st_conv = 1; put_st(b, me, st, n);
}
FX_USE(2543) { add_fx(b, me, X_2543, -1, -1, 0); }
FX_ON(X_2543, H_LEAVE) {
  const int v = b.s[me].shield; const Timed* c = find_fx(b, me, X_2542);
  if (v > 0) add_fx(b, me, X_2543NEXT, -1, -1, TF_SIDE, {v, c ? c->a[0] : 0, c ? c->a[1] : 0});
}
FX_ON(X_2543NEXT, H_ENTER) { const int v = t.a[0], n = t.a[1], st = t.a[2]; del_fx(b, me, t); add_shield(b, me, v); if (n) add_fx(b, me, X_2542, -1, -1, 0, {n, st}); }
FX_USE(1594) { react_fx(b, me, 1594, a[0], {a[1], a[2], a[3], a[4]}); }
FX_ON(1594, H_AFTER) {
  if (!foe_atk(b, me)) return;
  if (chance(b, t.a[0])) boost_all(b, me, t.a[1]); else if (chance(b, t.a[2])) drop_all(b, me, opp(me), t.a[3]);
}
FX_USE(1020) { boost_all(b, me, a[0] * (has_up(b, opp(me)) ? 1 : 2)); }
FX_USE(1591) { if (!(chance(b, a[0]) && kill(b, me, opp(me)))) boost_all(b, me, a[1]); }

// ═════════════════ 24. 红莲之誓·安卡 ═════════════════
namespace {
void flame(B& b, int me) { add_fx(b, me, X_ZHUOYANG, -1, -1, TF_MARK); }
}
FX_ON(X_ZHUOYANG, H_PRIO, H_PRE, H_POWER, H_AFTER) {
  if (h == H_PRIO) { if (const SkillDef* sk = chosen(b, me); sk && sk->cat != ATTR) b.prio[me] += 1; return; }
  if (h == H_PRE) { if (foe_atk(b, me) && nemesis(b, opp(me), me) && !has_up(b, me)) boost_all(b, me, 1); return; }
  if (!my_atk(b, me)) return;
  if (h == H_POWER) b.cx.must_crit = 1; else if (b.cx.hit) { del_fx(b, me, t); boost_all(b, me, 1); }
}
FX_ON(X_ZHUOXIN, H_PRIO, H_POWER, H_AFTER) {
  if (h == H_PRIO) { if (const SkillDef* sk = chosen(b, me); sk && sk->cat != ATTR) b.prio[me] += 1; return; }
  if (!my_atk(b, me)) return;
  if (h == H_POWER) { b.cx.must_crit = 1; return; }
  if (!b.cx.hit) return;
  use_cnt(b, me, t);
  int ix[6] = {0, 1, 2, 3, 4, 5}; for (int k = 0; k < 2; k++) { std::swap(ix[k], ix[k + rnd(b, 6 - k)]); boost(b, me, ix[k], 1); }
}
FX_USE(2323) { flame(b, me); }
FX_USE(2324) {
  const int o = opp(me), v = b.s[o].shield + b.s[o].cover; if (v <= 0) return;
  clear_shield(b, o); clear_cover(b, o);
  int k = 0; for (int i = 0; i < 5; i++) k += P(b, o).sk[i] && P(b, o).pp[i] < P(b, o).ppmax[i];
  pct_dmg(b, me, o, v * a[0] / 100 * (100 + a[1] * k) / 100);
}
SOULMARK(1992, hooks({H_APPEAR, H_UP_LOST, H_BATTLE_END}), sm_1992) {
  const int o = opp(me);
  switch (h) {
    case H_APPEAR: flame(b, me); break;
    case H_UP_LOST:
      if (b.ev2 != 2) { const int x = inflict(b, me, o, S_BURN), y = inflict(b, me, o, S_ASH); if (x != INF_OK && y != INF_OK) flame(b, me); }
      break;
    case H_BATTLE_END: {
      if (p.hp <= 0 || P(b, o).hp <= 0) break;
      if (has_st(b, o, S_BURN)) {
        for (int i = 0; i < 6; i++) { const int v = P(b, o).stage[i]; drop(b, me, o, i, v > -1 ? v + 1 : 1); }
        plain(next_fx(b, me, BK_PRIO, 1, {1}, 1992));
        break;
      }
      if (dispel(b, me, o)) break;
      const int got = heal_frac(b, me, 1, 3); if (got > 0) pct_dmg(b, me, o, got);
      if (!full_hp(b, me) && P(b, o).sk[4]) {                                          // 先降第五 1 点，其余高于第五的降到相同（实际判定）
        pp_sub(b, o, 4, 1); const int v = P(b, o).pp[4];
        for (int i = 0; i < 4; i++) if (P(b, o).sk[i] && P(b, o).pp[i] > v) pp_sub(b, o, i, P(b, o).pp[i] - v);
      }
    } break;
  }
}
FX_USE(1245) {
  bool ok = false; if (has_up(b, me)) for (int i = 0; i < 6; i++) { const int v = P(b, me).stage[i]; if (v > 0) ok |= drop(b, me, opp(me), i, v) > 0; }
  if (!ok) pp_zero_rand(b, me, opp(me), a[0]);
}
FX_WHILE(1108, H_POWER) {
  if (b.cx.atk != me) return;
  int k = 0; for (int i = 0; i < 6; i++) k += P(b, me).stage[i] > 0;
  b.cx.varied = 1; b.cx.hits = (i16)(b.cx.hits + a[0] * k + a[1] * __builtin_popcountll(P(b, opp(me)).stmask & ST_WEAK));
}
FX_USE(576) { react_fx(b, me, 576, a[0], {a[1]}); }
FX_ON(576, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg < t.a[0]) block_dmg(b); }
FX_USE(1690) { count_fx(b, me, X_ZHUOXIN, a[0]); }
FX_USE(1694) { const bool up = has_up(b, me); drain_fix(b, me, rnd(b, a[up ? 2 : 0], a[up ? 3 : 1])); }
}  // namespace seer
