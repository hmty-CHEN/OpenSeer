// 第五特训、特训（额外技能）、能力强化、微光秘境技能一批的效果。依据不足的做法记在 docs/近似/f1.md
// 依赖别组私有状态的几条写在原文件里：2438/2439（fx_b1）、2323/2324（fx_c2）、1894（fx_e2）、2507（fx_e1）、2415/2416（fx_a2）
#include "seer.h"
namespace seer {
namespace {
// 本组私有编号段 5457～5498
enum : int {
  X_WEAKUP = 5457,       // 2458：当回合自身造成的固定、百分比伤害 +a0%
  X_CORPSE_CALL = 5458,  // 2526：每次登场时令双方各 1 只阵亡精灵消逝来召唤尸骸（挂在魂帝身上）
  X_NOCURSE = 5459,      // 2559：本场战斗免疫诅咒（挂在精灵身上）
  X_ORACLE_SEAL = 5460,  // 2561：每次登场时对手不处于控制类异常则封属 1 次（挂在精灵身上）
  X_NOPINK = 5461,       // 2037：对手无法造成固定伤害、百分比伤害（绑定对手）
};
constexpr int TY_NORMAL = 8, TY_CHAOS = 222, TY_GOD = 223;                             // 官方单系编号
int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
inline bool my_hit(B& b, int me) { return my_atk(b, me) && fx_ok(b); }
inline bool nemesis(B& b, int me) { return type_mul(P(b, opp(me)).type, P(b, me).type) > 1.f; }   // 对手为自身天敌
void strip(Pet& p, int ty) {                                                          // 永久剥离一个单系；剥完了变为普通系
  const TypeDef d = TYPE[p.type]; if (d.a != ty && d.b != ty) return;
  const int rest = d.a == ty ? d.b : d.a; p.type = p.type0 = (u8)tix(rest ? rest : TY_NORMAL);
}
constexpr int FOREVER = TF_SIDE | TF_KEEP | TF_LOCK | TF_MARK;
template <class F> void each_eff(int skill_id, F f) { const SkillDef& s = SK[skill_index(skill_id)]; for (int i = 0; i < s.ne; i++) { const EffUse& e = EU[s.e0 + i]; f(EFF[e.eid], ARG + e.off, e.n); } }
}  // namespace

// “拥有某技能的效果”“触发某技能”：按被引用技能的效果号和参数逐个执行，与直接使用该技能走同一段代码
void run_skill(B& b, int me, int skill_id) { each_eff(skill_id, [&](const EffDef& d, const i16* a, int n) { if (d.use) d.use(b, me, a, n); }); }
void run_skill_while(B& b, int me, int skill_id, int h) { each_eff(skill_id, [&](const EffDef& d, const i16* a, int n) { if (d.uhm >> h & 1) d.uh(b, me, a, n, h); }); }

// ═════════ 通用小效果 ═════════
FX_USE(5) { if (chance(b, a[1])) { if (a[2] < 0) drop(b, me, opp(me), a[0], -a[2]); else boost(b, opp(me), a[0], a[2]); } }
FX_USE(10) { inflict(b, me, opp(me), S_PARA, a[0]); }
FX_WHILE(31, H_POWER) { if (b.cx.atk == me) { b.cx.varied = 1; b.cx.hits = (i16)rnd(b, a[0], std::min<int>(a[1], 120)); } }
FX_USE(36) { if (chance(b, a[0])) kill(b, me, opp(me)); }
FX_USE(417) { turns_fx(b, me, 417, a[0] + 1, {a[1]}); }                                // 技能文本写 3 回合，参数为 2（同 470）
FX_ON(417, H_AFTER) { if (my_atk(b, me) && b.cx.hit && b.cx.dealt > 0) heal(b, me, b.cx.dealt * t.a[0] / 100, true); }
FX_USE(450) { heal(b, me, rnd(b, a[0], a[1])); }
FX_USE(683) { fix_dmg(b, me, opp(me), rnd(b, a[0], a[1])); }
FX_USE(491) { react_fx(b, me, 491, a[0], {a[1]}); }
FX_ON(491, H_DOWN, H_PINK_IN, H_XDMG) {   // 百分比伤害不减（ 吸取 1/3 实掉 227=只过对方 35% 抗性，旧版再减半成 114；同样）；固定伤害没有反例，照旧
  if (h == H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }
  else if (h == H_PINK_IN) { if (b.pk.src == opp(me) && b.pk.kind != K_PCT) b.pk.amt -= b.pk.amt * t.a[0] / 100; }
  else if (b.xd.src == opp(me) && b.xd.tgt == me) b.xd.amt -= b.xd.amt * t.a[0] / 100;
}
FX_USE(603) { inflict(b, me, opp(me), a[1], a[0], a[2]); }
FX_WHILE(609, H_POWER) { if (b.cx.atk == me && has_st(b, opp(me), a[0])) b.cx.power = (i16)(b.cx.power * 2); }
FX_WHILE(610, H_PRIO) { if (type_mul(P(b, opp(me)).type, P(b, me).type0) > 1.f) b.prio[me] += a[0]; }   // 自身按原本的系别判断：灵神变成神灵系后对上次元系仍有先制（ 第 3 局第 28 步）
FX_WHILE(633, H_AFTER) { if (my_hit(b, me) && (a[0] == 1 ? b.cx.dealt > a[1] : b.cx.dealt < a[1])) heal(b, me, b.cx.dealt * a[2] / 100, true); }
FX_USE(690) { next_fx(b, me, 690, a[0]); }
FX_ON(690, H_UP_LOST, H_VALID) {                                                       // 触发后持续到本效果结束
  if (h == H_UP_LOST) t.a[0] = 1; else if (t.a[0] && b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) invalid_skill(b);
}
NOOP(1064)   // 只对大暗黑天长老（关卡 BOSS）生效
FX_USE(1183) { if (clear_down(b, me)) turns_fx(b, me, 1183, a[0], {a[1]}); }
FX_ON(1183, H_UP) { if (my_atk(b, me)) b.cx.up += t.a[0]; }
FX_USE(1278) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) count_fx(b, me, 1278, a[2]); }
FX_ON(1278, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); use_cnt(b, me, t); fix_dmg(b, me, opp(me), v); } }   // 03[182]
FX_USE(1659) { if (b.cx.crit) drain_fix(b, me, rnd(b, a[2], a[3]), true); else fix_dmg(b, me, opp(me), rnd(b, a[0], a[1])); }
FX_USE(1804) { count_fx(b, me, 1804, a[0]); }
FX_ON(1804, H_SPEED, H_PRE, H_USE_END) {
  if (h == H_SPEED) { const SkillDef* s = chosen(b, me); if (s && s->cat != ATTR) b.inv_up[opp(me)] = 63; }
  else if (my_atk(b, me)) { if (h == H_PRE) b.inv_up[opp(me)] = 63; else use_cnt(b, me, t); }
}
FX_USE(1949) {
  int k = 0; for (int i = 0; i < 6; i++) if (const int v = P(b, opp(me)).stage[i]; v > 0) k += boost(b, me, i, v);   // 复制是叠加上去（：自身 +1、对手 +1 → +2，再一次 → +3）
  if (k) count_fx(b, me, E_IMM_ST_N, a[0]);
}
FX_USE(1953) { if (has_down(b, opp(me))) set_power(b, b.cx.power * (100 + a[0]) / 100); }
FX_WHILE(2083, H_PRIO) { if (const SkillDef* s = chosen(b, opp(me)); s && s->must) b.prio[me] += 3; }
FX_USE(2166) { kill_fx(b, me, 2166, {a[0], a[1]}); }
FX_ON(2166, H_KILL2) { heal_frac(b, me, 1, t.a[0]); boost_all(b, me, t.a[1]); }
FX_USE(2270) { count_fx(b, me, 2270, a[0], {a[1], a[2]}); }
FX_ON(2270, H_VALID) {
  if (!foe_atk(b, me) || b.cx.invalid) return;
  const int pct = t.a[0], st = t.a[1]; const bool ok = imm_attack(b);
  if (ok || P(b, me).id >= 4834) use_cnt(b, me, t);                                    // 被无视时是否消耗次数，规则同 570
  if (ok) inflict(b, me, opp(me), st, pct);
}
FX_WHILE(2272, H_UP) { if (my_hit(b, me) && n_alive(b, me) > 1) b.cx.up += a[0]; }
FX_USE(2287) { turns_fx(b, me, 2287, a[0], {a[1]}); }
FX_ON(2287, H_DMG_PRE) {
  if (b.cx.atk != me) return;
  const int v = frac(b, me, 1, t.a[0]), room = P(b, me).hpmax - P(b, me).hp;
  heal(b, me, v); pct_dmg(b, me, opp(me), v); if (v > room) add_shield(b, me, v - room);
}
FX_USE(2312) { if (const int v = heal_frac(b, me, 1, a[0]); v > 0) turns_fx(b, me, 2312, a[1], {v * a[2] / 100, a[3]}); }
FX_ON(2312, H_DMG_PRE) { if (b.cx.atk != me) return; const int k = t.a[1]; pct_dmg(b, me, opp(me), t.a[0]); if (b.pk_miss()) rand_st(b, me, k, 100, ST_RAND_NL); }
FX_USE(2336) { b.cx.v[3] = (i16)((dispel(b, me, me) > 0) + (dispel(b, me, opp(me)) > 0)); }
FX_WHILE(2336, H_UP) { if (my_hit(b, me) && b.cx.v[3]) dmg_up(b, a[0] * b.cx.v[3]); }
FX_WHILE(2349, H_PRIO) { if (has_down(b, opp(me))) b.prio[me] += 3; }
FX_WHILE(2496, H_AFTER) {                                                             // 攻击伤害为 0 且体力低于对手：交换体力
  Pet& x = P(b, me); Pet& y = P(b, opp(me)); if (!my_hit(b, me) || b.cx.dealt > 0 || y.hp <= 0 || x.hp >= y.hp || !chance(b, a[0]) || hp_guard(b, opp(me))) return;
  const i16 v = x.hp; x.hp = std::min(y.hp, x.hpmax); y.hp = std::min(v, y.hpmax); TR("    [%d] 交换体力：%d / %d", me, x.hp, y.hp);
}
FX_USE(2562) { if (!b.s[me].snap.st && dispel(b, me, opp(me))) inflict(b, me, opp(me), a[0]); else if (!b.s[me].snap.st) inflict(b, me, opp(me), a[0]); }
FX_USE(2563) { if (inflict(b, me, me, a[1], 100, a[0]) != INF_OK) bind_fx(b, me, BK_ATTR_FX_OFF, a[2], {}, 2563); }

// ═════════ 3311 圣光灵神（能力强化；cv53785961） ═════════
// 神途之熠 MK_GLORY（挂在灵神身上，下场保留）：a0 层数 a1 累计获得层数（不随减半减少） a2 三个“首次生效”已用的位 a3 上次受到的攻击伤害或属性直接伤害 a4 变为神灵系的回合
namespace {
Timed* mark_of(B& b, int side, int i, int eid) { Side& s = b.s[side]; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == eid && s.fx[k].who == i) return &s.fx[k]; return nullptr; }
constexpr int GLORY_SK[7] = {16684, 16688, 23771, 17908, 17955, 30466, 30469};         // 辟邪斩、圣世锋芒斩、神圣领域、诛魔杀阵、光辉审判、王凌盛世、神诏之救赎
void glory_gain(B& b, int me, int n) {
  Timed* t = mark_of(b, me, b.s[me].act, MK_GLORY); if (!t) return;                    // 没带神诏之诀别不能储存
  for (; n > 0 && t->a[0] < 7; n--) { t->a[0]++; t->a[1] = (i16)std::min(7, t->a[1] + 1); }
  TR("    [%d] 神途之熠 %d 层，累计获得 %d", me, t->a[0], t->a[1]);
}
void glory_once(B& b, int me, int k) { if (Timed* t = mark_of(b, me, b.s[me].act, MK_GLORY); t && !(t->a[2] >> k & 1)) { t->a[2] |= (i16)(1 << k); glory_gain(b, me, 2); } }
}
bool glory_god(const B& b, int me) { const Pet& p = b.s[me].P(); return p.sm == 638 && p.v[2]; }
void glory_revive(B& b, int side, int i) {                                             // 重生时：有神途之熠则解除异常、变为神灵系，直到失去全部层数
  Timed* t = mark_of(b, side, i, MK_GLORY); if (!t || t->a[0] <= 0) return;
  Pet& p = b.s[side].pet[i]; if (i == b.s[side].act) cure(b, side); p.v[2] = 1; t->a[4] = (i16)b.turn; p.type = (u8)tix(TY_GOD); TR("    [%d] 第%d只变为神灵系", side, i + 1);
}
void glory_tick(B& b, int side, int i) {                                               // 处于神灵系时每回合开始减半：7→3→1→0，减完当场变回原系别，先于先制计算（、 第 4 局第 14 步：1 层复活的下一回合已经抢不到先手）；没变身时层数不动（2026-12-28 实战 4 局图标 227：22→44→66 一直不掉，133→131→30）
  Timed* t = mark_of(b, side, i, MK_GLORY); if (!t || t->a[0] <= 0 || !b.s[side].pet[i].v[2] || t->a[4] == b.turn) return;
  t->a[0] /= 2; Pet& p = b.s[side].pet[i]; if (!t->a[0] && p.v[2]) { p.v[2] = 0; p.type = p.type0; TR("    [%d] 失去神途之熠，恢复原系别", side); }
}
FX_WHILE(2610, H_GAME_START) { mark_at(b, me, b.ev2, MK_GLORY, TF_KEEP | TF_LOCK); }
FX_ON(MK_GLORY, H_LETHAL, H_AFTER, H_HURT) {
  const bool dmg = b.le.kind == K_ATK || b.le.kind == K_TYPED;
  if (h == H_LETHAL) { if (dmg && b.le.src == opp(me)) t.a[3] = (i16)std::min<i32>(30000, b.le.amt); if (b.le.kind != K_KILL && b.le.kind != K_COST) glory_gain(b, me, 1); }
  else if (h == H_AFTER) { if (foe_atk(b, me) && b.cx.dealt > 0) t.a[3] = (i16)std::min<i32>(30000, b.cx.dealt); }
  else if (b.hu.kind == K_TYPED && b.hu.src == opp(me) && b.hu.amt > 0) t.a[3] = (i16)std::min<i32>(30000, b.hu.amt);
}
i32 glory_hurt(B& b, int me) { const Timed* t = mark_of(b, me, b.s[me].act, MK_GLORY); return t ? t->a[3] : 0; }
FX_USE(2468) { const Timed* t = mark_of(b, me, b.s[me].act, MK_GLORY); for (int i = 0, n = t ? t->a[1] : 0; i < n; i++) run_skill(b, me, GLORY_SK[i]); }
FX_WHILE(2468, H_PRIO, H_PRE, H_POWER) {                                              // 威力是固有的，不算变威力，不与魂印的威力翻倍互相覆盖
  const Timed* t = mark_of(b, me, b.s[me].act, MK_GLORY); const int got = t ? t->a[1] : 0;
  if (h == H_PRE) {
    if (b.cx.atk != me) return;
    int s = 0; for (int i = 0; i < got; i++) s += SK[skill_index(GLORY_SK[i])].power;
    b.cx.power = (i16)(b.cx.power + s * 25 / 100); if (glory_god(b, me)) b.cx.type = (u8)tix(TY_GOD);
  }
  for (int i = 0; i < got; i++) run_skill_while(b, me, GLORY_SK[i], h);
}
FX_USE(2611) { glory_once(b, me, 0); }
FX_USE(2617) { glory_once(b, me, 1); }
FX_USE(2618) { glory_once(b, me, 2); }
FX_USE(2620) { kill_fx(b, me, 2620); }
FX_ON(2620, H_KILL) { glory_gain(b, me, 2); }
FX_USE(2612) {
  int k = 0; for (int s : {me, opp(me)}) k += clear_up(b, me, s) + clear_down(b, s);
  if (k) redo_base(b);                                                           // 消掉的强化当次攻击就不算了（：自身攻击 +1 不进初伤，实战反推 676，旧版 1022）
  if (k / std::max<int>(1, a[0])) fix_dmg(b, me, opp(me), k / std::max<int>(1, a[0]) * a[1]);
}
FX_USE(2613) {
  if (!full_hp(b, me)) { heal_frac(b, me, hp_below(b, me, 1, a[1]) ? 2 : 1, a[0]); return; }
  for (int i = 0; i < b.s[me].n; i++) if (i != b.s[me].act) heal_bench(b, me, i, a[2]);   // 自身此时满体力，只有场下的能恢复
}
FX_WHILE(2614, H_FLOOR, H_DMG_PRE) {                                                  // 固有：没命中、打在免疫攻击上也造成 180
  if (!my_atk(b, me)) return;
  if (h == H_FLOOR) { b.cx.floor = std::max<i32>(b.cx.floor, 180); return; }
  if (b.cx.hit || has_st(b, me, S_SUBMIT) || b.cx.no_atk || b.cx.forced) return;        // 臣服、被封攻击时本就造不成攻击伤害
  const int o = opp(me); i32 left = 180; if (has_shield(b, o)) { const i32 k = std::min<i32>(b.s[o].shield, left); left -= k; if (k == b.s[o].shield) clear_shield(b, o, true); else { b.s[o].shield = (i16)(b.s[o].shield - k); b.s[o].sh_lost += k; } }
  b.cx.dealt = left; b.s[me].atk_dealt += left; if (left > 0) lose_hp(b, o, left, me, K_ATK);
}
FX_USE(2615) { react_fx(b, me, 2615, a[0], {a[1], a[2]}); }
FX_ON(2615, H_HIT, H_ONHIT) { if (!foe_atk(b, me)) return; if (h == H_HIT) { if (chance(b, t.a[0])) b.cx.dodge = 1; } else inflict(b, me, opp(me), t.a[1]); }   // 命中的一刻就臣服，早于对手的技能效果，这一下造不成伤害（2026-12-28 实战 3 次）
FX_USE(2616) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) bind_fx(b, me, E_SEAL_ATTR_T, a[2], {}, 2616); }       // 绑定对手
FX_USE(2621) { const bool x2 = any_st(b, me) || any_st(b, opp(me)); boost_all(b, me, a[0] * (x2 ? 2 : 1)); if (x2) cure(b, me); }

// ═════════ 3541 魔灵王·斯摩亚蒂 ═════════
FX_WHILE(2458, H_PRE) {                                                               // 固有：打在免疫攻击上也给
  if (b.cx.atk != me) return;
  if (const float e = type_mul(b.cx.type, P(b, opp(me)).type); e < 1.f) add_fx(b, me, X_WEAKUP, 1, -1, 0, {(int)((1.f - e) * 100 + .5f)});
}
FX_ON(X_WEAKUP, H_PINK_OUT) { b.pk.amt += b.pk.amt * t.a[0] / 100; }
FX_USE(2459) {
  const int o = opp(me); Pet& x = P(b, me); Pet& y = P(b, o); if (y.hp <= 0) return;
  for (int i = 0; i < 6; i++) if (x.stage[i] < y.stage[i]) { std::swap(x.stage[i], y.stage[i]); TR("    [%d] 交换能力等级 %d：%d / %d", me, i, x.stage[i], y.stage[i]); }   // 逐项交换，不受免弱影响
  if (has_down(b, o)) imm_atk_n(b, me, 1);
  if (has_up(b, me)) next_fx(b, me, 1010, a[0], {a[1]}, 2459);
}

// ═════════ 3847 魂帝·天循道：咽咎尸骸（己方，下场保留）：a0 具数 a1 咒骸魂契的伤害加成 a2 本回合已触发致死加成的回合号 ═════════
namespace {
void corpse_add(B& b, int me, int n) {
  Timed* t = find_fx(b, me, MK_CORPSE); if (!t) t = &add_fx(b, me, MK_CORPSE, -1, -1, FOREVER, {0});
  t->a[0] = (i16)std::min(100, t->a[0] + n); TR("    [%d] 咽咎尸骸 %d 具", me, t->a[0]);
}
}
void corpse_strip(B& b, int me) { if (Timed* t = find_fx(b, me, MK_CORPSE); t && t->a[0] > 0) t->a[1] += 50; }   // 每剥离对手 1 种单系
int corpse_bonus(B& b, int me) { const Timed* t = find_fx(b, me, MK_CORPSE); return t ? t->a[1] : 0; }
void corpse_lethal(B& b, int me) {                                                     // 每回合首次造成致死伤害：所有能力值 +50
  Timed* t = find_fx(b, me, MK_CORPSE); if (!t || t->a[0] <= 0 || t->a[2] == b.turn) return;
  t->a[2] = b.turn; for (i16& v : P(b, me).st) v = (i16)std::min(30000, v + 50); TR("    [%d] 所有能力值 +50", me);
}
void corpse_exec(B& b, int me) {                                                       // 行动阶段结束：对手异常达到 6 种则消耗 1 具秒杀
  Timed* t = find_fx(b, me, MK_CORPSE); const int o = opp(me); if (!t || t->a[0] <= 0 || P(b, o).hp <= 0 || __builtin_popcountll(P(b, o).stmask & ~bit(S_RESIST)) < 6) return;
  t->a[0]--; TR("    [%d] 消耗 1 具咽咎尸骸", me); kill(b, me, o);
}
FX_WHILE(2526, H_GAME_START) { corpse_add(b, me, 1); mark_at(b, me, b.ev2, X_CORPSE_CALL, TF_KEEP | TF_LOCK); }
FX_ON(X_CORPSE_CALL, H_APPEAR) {
  bool ok = false;
  for (int s : {me, opp(me)}) {
    int l[6], n = 0; for (int i = 0; i < b.s[s].n; i++) if (b.s[s].pet[i].dead && !b.s[s].pet[i].gone) l[n++] = i;
    Timed* c = find_fx(b, s, MK_CORPSE); const int own = c ? c->a[0] : 0; if (n + own <= 0) continue;     // 尸骸也是阵亡的额外精灵，可以被选中
    const int r = rnd(b, n + own); if (r < n) vanish(b, s, l[r]); else c->a[0]--;
    ok = true;
  }
  if (ok) corpse_add(b, me, 1);
}
FX_USE(2456) { count_fx(b, me, 2456, a[0]); }
FX_ON(2456, H_KILL2) { use_cnt(b, me, t); heal(b, me, P(b, me).hpmax); pp_add_all(b, me, 99); }

// ═════════ 3425 圣灵守护奥斯卡：熔、霜、灿三种加护（己方）：a0 生效中的位 ═════════
NOOP(2125)   // 携带即生效，由魂印 1030 判定
FX_WHILE(2556, H_GAME_START) { add_fx(b, me, MK_WARD, -1, -1, FOREVER, {7}); }
FX_ON(MK_WARD, H_APPEAR, H_NEW_END) {
  static constexpr u64 M[3] = {bit(S_BURN) | bit(S_ASH), bit(S_FROSTBITE) | bit(S_FREEZE), bit(S_CONFUSE) | bit(S_PARA)};
  const bool osc = P(b, me).sm == 1030;
  if (h == H_APPEAR) { if (osc) t.a[0] = 7; return; }
  for (int k = 0; k < 3; k++) if ((t.a[0] >> k & 1) && cure(b, me, M[k])) {
    if (osc) add_fx(b, me, BK_PRIO, 1, -1, TF_DELAY, {1}, 2556 + 10000 + k); else t.a[0] &= (i16)~(1 << k);      // 先制不是回合类效果（官方 2026-12-04 修复）
  }
}
FX_USE(2557) { if (dispel(b, me, opp(me))) for (int i = 0; i < 3; i++) inflict(b, me, opp(me), a[i]); }
FX_USE(2558) { if (clear_up(b, me, opp(me))) for (int i = 0; i < 3; i++) inflict(b, me, opp(me), a[i]); }

// ═════════ 3739 玛洛迪斯：苍茫树海（己方）：a0 创造时给的临时体力上限 ═════════
// 生命力 = 玛洛迪斯当前的临时体力上限（含其他来源），场上场下都算
FX_ON(MK_TREE, H_HURT) { if (b.hu.kind == K_TRUE && b.hu.amt > 0) { dispel(b, me, opp(me)); clear_up(b, me, opp(me)); } }   // 印记本身的效果，薇尔诗在场也触发（opus 见 docs/近似/f1.md）
void tree(B& b, int me, Pet& p, int h) {                                               // 由魂印 1017 在各时点调用（场上、场下、阵亡都可能）
  const bool on = &p == &P(b, me); const int i = (int)(&p - b.s[me].pet), o = opp(me); Timed* t = find_fx(b, me, MK_TREE);
  if (h == H_APPEAR) {
    if (t || !carries(p, 2190)) return;
    const int x = (int)p.hpmax0 * 21 / 100; /* 按自身原本的体力上限，不含别的临时上限（ 第 1 局第 10 步：1085→1312） */ add_hpmax(b, me, x); heal(b, me, x); add_fx(b, me, MK_TREE, -1, -1, FOREVER, {x}); TR("    [%d] 创造苍茫树海", me); return;
  }
  if (!t) return;
  const int n = (p.hpmax - p.hpmax0) / 210;
  const auto act = [&](int id) { for (int k = 0; k < n && P(b, me).hp > 0; k++) run_skill(b, me, id); };
  switch (h) {
    case H_USE_END:
      if (b.cx.atk != o || p.hp <= 0) break;
      if (b.cx.power > 0) { if (on) true_dmg(b, o, me, b.cx.power); else bench_hurt(b, o, me, i, b.cx.power); }
      if (n > 0 && P(b, me).hp > 0 && (on || !bench_ally(b, me))) act(22517);          // 苍茫之森
      break;
    case H_NEW_END:
      if (p.hp <= 0) break;
      if (on) pp_add_all(b, me, 2); else for (int k = 0; k < 5; k++) if (p.sk[k]) p.pp[k] = (i8)std::min<int>(p.ppmax[k], p.pp[k] + 2);      // 术语写的是“己方玛洛迪斯”，在场下也回
      if (n > 0 && P(b, me).hp > 0 && (on || !bench_ally(b, me))) act(19461);          // 灵魂指引
      break;
    case H_TURN_END:                                                                    // 临时体力上限里已经没有体力：树海消失
      if (p.hp > p.hpmax0) break;
      p.hpmax = std::max<i16>(p.hpmax0, (i16)(p.hpmax - t->a[0])); del_fx(b, me, *t); TR("    [%d] 苍茫树海消失", me);
      break;
  }
}

// ═════════ 3741 上古魔尊·库贝萨 ═════════
int attr_seals(B& b, int side);                                                        // fx_a4：side 方处于几种“属性技能无效”
NOOP(2395)   // 携带即生效：魂印改为实时判定（见魂印 1016）、符文锁链改为符文咒印（2394）
FX_USE(2393) { turns_fx(b, me, 2393, a[0], {a[1]}); }
FX_ON(2393, H_UP, H_XDMG) {                                                           // 攻击伤害和属性直接伤害（opus1158365547515084803）
  if (h == H_UP ? !my_atk(b, me) : !(b.xd.src == me && b.xd.tgt != me)) return;
  const int pct = t.a[0] * (attr_seals(b, 0) + attr_seals(b, 1)); if (h == H_UP) dmg_up(b, pct); else b.xd.amt += b.xd.amt * pct / 100;
}
FX_USE(2388) { cure(b, me); cost_hp(b, me, P(b, me).hp * a[0] / 100); }
FX_WHILE(2388, H_DMG_PRE) { if (b.cx.atk == me && fx_ok(b)) typed_dmg(b, me, opp(me), frac(b, me, a[1], 100), tix(a[2])); }   // 属性直接伤害晚于宝石：当回合吃到刚附加的失神（作者 2026-05-11）
FX_MISS(2394) { if (b.cx.invalid || b.cx.dodge) mark_fx(b, me, MK_RUNE).turns = (i8)(3 + late_use(b, me)); }                                  // 固有；同一技能带着 2395，锁链必为咒印
FX_ON(MK_RUNE, H_VALID, H_AFTER) {
  if (h == H_VALID) { if (b.cx.atk == opp(me) && b.cx.cat == ATTR && !b.cx.invalid) { invalid_skill(b); del_fx(b, me, t); } }
  else if (foe_atk(b, me) && b.cx.dealt > 0) { const i32 v = b.cx.dealt; del_fx(b, me, t); true_dmg(b, me, opp(me), v); }
}

// ═════════ 4258 环·源：源·神庭轰坠 ═════════
bool cond_free(B& b, int me) { return b.cx.on && b.cx.atk == me && has_eff(b.cx.sk, 2566) && find_fx(b, me, 4732); }          // 4732=执行者给的伤害免疫：本技能的所有效果取消触发条件
FX_WHILE(2566, H_PRE, H_UP, H_DMG_PRE) {                                              // 额外拥有零·神庭轰坠（35288）的效果，最后结算
  if (b.cx.atk != me) return;
  if (h != H_DMG_PRE) run_skill_while(b, me, 35288, h); else if (fx_ok(b)) run_skill(b, me, 35288);
}
FX_USE(2565) { const bool any = has_down(b, me); reverse_down(b, me); if (!any || cond_free(b, me)) dispel(b, me, opp(me)); }

// ═════════ 3491 梦天睡神·修普诺斯：零时诳语 ═════════
NOOP(2441)   // 携带即生效，由魂印 1736 判定
FX_USE(2193) {                                                                        // a0 概率 a1 异常 a2 回合 a4～a9 每回合的提升 a10 封属回合
  if (has_up(b, me)) return;                                                            // 处于提升时整条不执行，也不算“未触发”（：有提升的 5 次都没有封属图标，没提升而狂暴被免疫的 2 次才有）
  if (inflict(b, me, opp(me), a[1], a[0]) == INF_OK) turns_fx(b, me, 433, a[2], {a[4], a[5], a[6], a[7], a[8], a[9]}, 2193);
  else react_fx(b, me, E_SEAL_ATTR_T, a[10], {}, 2193);
}
FX_USE(2445) { if (has_up(b, me) && inflict(b, opp(me), me, a[1], a[0]) != INF_OK) react_fx(b, me, 2445, a[2]); }                 // 按“受到睡眠”结算，因此会被自己的 2441 反弹给对手（opus1192137669886345241）
FX_ON(2445, H_UPLOSS_TRY) { if (b.ev2 != 2) b.deny = 1; }
FX_USE(2461) { turns_fx(b, me, 2461, a[0], {a[1]}); }
FX_ON(2461, H_DMG_PRE) { if (b.cx.atk == me) drain_pct(b, me, b.cx.had_up ? 1 : 2, t.a[0], true); }      // “使用技能时”＝行动开始时：早于技能自己给的提升

// ═════════ 3683 混沌魔尊：堕灵神谕；3797 混沌魔眼耶里梅斯：混沌魔眼（都是己方，全场） ═════════
FX_WHILE(2561, H_GAME_START) { strip(b.s[me].pet[b.ev2], TY_CHAOS); add_fx(b, me, MK_ORACLE, -1, -1, FOREVER); mark_at(b, me, b.ev2, X_ORACLE_SEAL, TF_KEEP | TF_LOCK); }
FX_ON(X_ORACLE_SEAL, H_APPEAR) { if (!is_ctrl(b, opp(me))) seal_attr(b, opp(me), 1); }   // 排在魂印的“登场时随机附加异常”之后
FX_WHILE(2559, H_GAME_START) { strip(b.s[me].pet[b.ev2], TY_CHAOS); add_fx(b, me, MK_EYE, -1, -1, FOREVER, {0}); mark_at(b, me, b.ev2, X_NOCURSE, TF_KEEP | TF_LOCK); }
FX_ON(X_NOCURSE, H_ST_TRY) { if (b.st.id == S_CURSE) b.st.immune = 1; }
FX_ON(MK_EYE, H_ENTER, H_ST_OUT, H_HURT) {                                            // a0：在场精灵已执行过诅咒；本系加成在内核 setup_atk
  if (h == H_ENTER) t.a[0] = 0;
  else if (h == H_HURT) { if ((b.hu.kind == K_ATK || b.hu.kind == K_TYPED) && b.hu.src == opp(me)) t.a[0] = 0; }
  else if (b.st.src == me && b.st.tgt != me && b.st.id == S_CURSE && b.st.pct >= 0) { b.st.pct = t.a[0] ? 0 : 100; t.a[0] = 1; }
}
FX_USE(2560) { turns_fx(b, me, 2560, a[0], {a[1], a[2], a[3]}); }
FX_ON(2560, H_DMG_PRE) { if (b.cx.atk == me && inflict(b, me, opp(me), t.a[1], t.a[0]) != INF_OK) heal_frac(b, me, 1, t.a[2]); }

// ═════════ 4329 倪克斯：至暗·无量空邃 ═════════
FX_ON(X_NOPINK, H_PINK_IMM) { if (b.pk.src == opp(me)) b.pk.barred = 1; }
FX_USE(2037) {
  constexpr int X_VEIL = 5013;                                                         // 谧夜之幕（fx_c1）
  int k = 0; for (int s = 0; s < 2; s++) k += sum_up(b, s) + sum_down(b, s);
  if (k <= a[0]) { if (k < a[2]) true_dmg(b, me, opp(me), (a[2] - k) * a[1]); }
  else if (find_fx(b, me, X_VEIL)) bind_fx(b, me, X_NOPINK, 3); else add_fx(b, me, X_VEIL, 3, -1, 0);
}

// ═════════ 普通备选技能补漏（万物之逆旅、魔钢碎魂击、火中生莲华、繁星赞美诗） ═════════
FX_USE(1078) { if (!rand_st(b, me, a[0])) next_fx(b, me, 1078, a[1], {a[2]}); }
FX_ON(1078, H_PRIO) { if (const SkillDef* s = chosen(b, me); s && s->cat == ATTR) b.prio[me] += t.a[0]; }
FX_USE(1214) { if (any_st(b, opp(me))) drain_fix(b, me, a[0], true); }
FX_USE(1530) { if (nemesis(b, me)) true_dmg(b, me, opp(me), a[0]); }
FX_USE(1689) { if (!b.cx.crit) { pp_add_all(b, me, a[0]); pp_sub_all(b, opp(me), a[1]); } }
FX_USE(1802) { if (const i32 v = b.s[me].atk_last; v > 0) count_fx(b, me, 1802, a[0], {(i16)std::min<i32>(30000, v)}); }
FX_ON(1802, H_CAP) { if (foe_atk(b, me) && b.cx.dmg > 0) { dmg_cap(b, t.a[0]); use_cnt(b, me, t); } }
}  // namespace seer
