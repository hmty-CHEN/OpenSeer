// 引擎内核。规则依据见 docs/机制/；与资料不一致或资料未定的地方在注释里标“假设”。
#include "seer.h"
#include <cstdarg>
namespace seer {
namespace data {
#include "../gen/data.inc"
}
const TypeDef* TYPE = data::TYPES; const SkillDef* SK = data::SKD; const PetDef* PD = data::PETD; const EffUse* EU = data::EFFU; const i16* ARG = data::ARGP;
const int N_TYPE = data::NTYPE, N_SKILL = data::NSKILL, N_PET = data::NPET;
EffDef EFF[NEFF]; SmDef SM[NSM]; EqDef EQ[NEQ];
static u64 SKH[data::NSKILL];                                    // 每个技能的效果订阅了哪些时点，避免逐个效果查
static void skill_hooks(int i) { u64 m = 0; const SkillDef& d = data::SKD[i]; for (int k = 0; k < d.ne; k++) m |= EFF[data::EFFU[d.e0 + k].eid].uhm; SKH[i] = m; }
static void skill_hooks_init() { static const bool ok = [] { ir_init(); for (int i = 0; i < data::NSKILL; i++) skill_hooks(i); return true; }(); (void)ok; }
bool def_skill(int k, int cat, int type, int power, int prio, int acc, int must, int crit16, int hits, int ne, const i32* eids, const i32* nargs, const i32* args) {   // 改写自定义技能（全局生效，须在开局前调用）
  if (k < 0 || k >= 8 || ne > 6) return false;
  skill_hooks_init();
  SkillDef& d = data::SKD[data::CUSTOM0 + k]; d.cat = (u8)cat; d.type = (u8)type; d.power = (i16)power; d.prio = (i8)prio; d.acc = (i16)acc; d.must = (u8)must; d.crit16 = (i8)crit16; d.hits = (i8)hits; d.ne = ne;
  for (int i = 0; i < ne; i++) { EffUse& e = data::EFFU[d.e0 + i]; e.eid = (i16)eids[i]; e.n = (i16)std::min(nargs[i], 10); for (int j = 0; j < 10; j++) data::ARGP[e.off + j] = j < nargs[i] ? (i16)args[j] : 0; args += nargs[i]; }
  skill_hooks(data::CUSTOM0 + k); return true;
}
float type_mul(int a, int d) { return data::TMUL[a][d]; }
template <class F> static void parts(int ty, F f) { f(ty); for (int i = 1; i < N_TYPE; i++) if (i != ty && !TYPE[i].b && (TYPE[i].a == TYPE[ty].a || TYPE[i].a == TYPE[ty].b)) f(i); }
float best_mul(int a, int d) { float e = 0; parts(a, [&](int x) { e = std::max(e, type_mul(x, d)); }); return e; }
float worst_mul(int a, int d) { float e = 99; parts(d, [&](int x) { e = std::min(e, type_mul(a, x)); }); return e; }
bool eff_done(int e) { ir_init(); return e > 0 && e < NEFF && (EFF[e].use || EFF[e].on || EFF[e].uh || EFF[e].miss); }
void reg_once(const void* old, const char* kind, int id) { if (old) { fprintf(stderr, "seer: %s(%d) 重复注册\n", kind, id); abort(); } }
bool sm_done(int s) { ir_init(); return s > 0 && s < NSM && SM[s].fn; }
thread_local FILE* g_trace = nullptr;
void trace_(const char* f, ...) { va_list v; va_start(v, f); vfprintf(g_trace, f, v); va_end(v); fputc('\n', g_trace); }
static const char* STN[] = {"麻痹","中毒","烧伤","寄生0","寄生","冻伤","害怕","疲惫","睡眠","石化","混乱","衰弱","山神守护","易燃","狂暴","冰封","流血","","","瘫痪","失明","异常抵抗","焚烬","诅咒","烈焰诅咒","致命诅咒","虚弱诅咒","感染","束缚","失神","沉默","臣服","凝滞","星赐","星哲","超频","沸涌","砥砺","星赎","神游","空定","狂信","雷解","渐冻","魇昧"};
static const char* KN[] = {"攻击","固定","百分比","真实","秒杀","消耗","属性"};

// 体力为 0 时仍结算的时点
constexpr u64 DEADOK = bit(H_LEAVE)|bit(H_DEATH)|bit(H_DEFEATED)|bit(H_DEFEATED2)|bit(H_EXPIRE)|bit(H_GAME_START)|bit(H_LETHAL)
  |bit(H_CUT)|bit(H_DOWN)|bit(H_FLAT)|bit(H_SHIELD_LOST);   // 攻击结算前已被附加伤害打到 0 体力：受击方自己的减伤、护盾被击破时的效果照常结算（：护盾承 400、只剩 27，反伤 196，逐项对上）

// ───────── 订阅与触发 ─────────
static void recalc(B& b, int me) {
  Side& s = b.s[me]; u64 m = 0, bm = 0;
  if (s.P().sm) m |= SM[s.P().sm].hm;
  for (int i = 0; i < s.n; i++) if (i != s.act && s.pet[i].def >= 0 && !s.pet[i].gone) { const SmDef& d = SM[s.pet[i].sm]; bm |= s.pet[i].dead ? d.bench & d.dead : d.bench; }
  for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid) m |= EFF[s.fx[i].eid].hm;
  s.emask = EQ[s.suit].hm | EQ[s.title].hm; s.mask = m | bm | s.emask; s.bmask = bm;
}
static void gc(B& b) {
  if (b.depth || !b.dirty) return;
  b.dirty = 0;
  for (int me = 0; me < 2; me++) { Side& s = b.s[me]; int k = 0; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid) { if (k != i) s.fx[k] = s.fx[i]; k++; } s.nfx = k; recalc(b, me); }
}
static inline bool on_field(const Side& s, const Timed& t) { return t.who < 0 || t.who == s.act; }
void fire1(B& b, int h, int me) {
  Side& s = b.s[me]; const u64 bt = bit(h);
  if (!(s.mask & bt)) return;
  if (b.depth > 24) return;                                   // 互相触发的保险
  b.depth++;
  const bool cs = h == H_POWER && b.cx.atk == me && s.P().sm == 2176;               // 暴乱·格劳瑞觉醒：每个能影响本次暴击的魂印、装备、持续效果记 1 个致命一击来源（cv54329890）
  const auto run = [&](auto&& f) {
    if (!cs) { f(); return; }
    Use& c = b.cx; const u8 m = c.must_crit; const int k = c.crit16 * 625 + c.crit_add * 100; c.must_crit = 0; f(); if (c.must_crit || c.crit16 * 625 + c.crit_add * 100 > k) c.crit_src++; c.must_crit |= m;
  };
  { Pet& p = s.P(); const SmDef& d = SM[p.sm]; if ((d.hm & bt) && (p.hp > 0 || ((d.dead | DEADOK) & bt))) run([&] { d.fn(b, me, p, h); }); }
  if (s.bmask & bt) {
    Timed* tao = h == H_GAME_START ? nullptr : find_fx(b, me, 4101);          // “讨”：场下精灵给持有者提供效果时，该场下精灵获得“连诛”（帝皇之戎）
    for (int i = 0; i < s.n; i++) if (i != s.act && (SM[s.pet[i].sm].bench & bt) && s.pet[i].def >= 0 && !s.pet[i].gone && (!s.pet[i].dead || (SM[s.pet[i].sm].dead & bt))) {
      if (!tao) { SM[s.pet[i].sm].fn(b, me, s.pet[i], h); continue; }
      const u8 keep = b.aided; const int pr = b.prio[me], up = b.cx.up, dn = b.cx.down, im = b.st.immune, pk = b.pk.amt, le = b.le.keep; b.aided = 0; SM[s.pet[i].sm].fn(b, me, s.pet[i], h);
      const bool y = (b.aided >> me & 1) || pr != b.prio[me] || up != b.cx.up || dn != b.cx.down || im != b.st.immune || pk != b.pk.amt || le != b.le.keep; b.aided = keep;
      if (y) { bool has = false; for (int k = 0; k < s.nfx; k++) has |= s.fx[k].eid == 4102 && s.fx[k].who == i; if (!has) { mark_at(b, me, i, 4102, TF_KEEP); TR("    [%d] 场下第%d只获得连诛", me, i + 1); } }
    }
  }
  const auto equip = [&] { for (int id : {s.suit, s.title}) if ((EQ[id].hm & bt) && (s.P().hp > 0 || (EQ[id].dead & bt))) run([&] { EQ[id].fn(b, me, s, s.P(), h); }); };
  const bool eq = s.emask & bt, late = h == H_AFTER && b.cx.def == me; if (eq && !late) equip();
  for (int pass = 0, tail = 0; pass <= tail; pass++) for (int i = 0, n = s.nfx; i < n; i++) {
    Timed& t = s.fx[i];
    if (h == H_DMG_PRE && (t.eid == 1181 || t.eid == 1255) != (pass == 1)) { tail |= !pass; continue; }   // “每回合使用技能附加异常，否则…”排在每回合吸血之后，与挂上的先后无关（节点总表 03[111]、03[198]～[199]；）。荒芜之诏的害怕（1162）在吸血之前（ 第 2 局第 8、10 步）
    if (t.eid && (EFF[t.eid].hm & bt) && !(t.fl & TF_DELAY) && on_field(s, t) && (s.P().hp > 0 || ((t.fl & TF_FOE) && P(b, 1 - me).hp > 0 /*挂在对手身上的：施加者被这一击打死也照样触发（图标 712→784，2026-12-28 实战 5 次）*/) || (DEADOK & bt) || (h == H_USE_END && (t.eid == 796 || t.eid == 658 || t.eid == 927 /*官方 2026-11-06：0 血也恢复*/)) || (h == H_TURN_END && t.eid == 4449 && !s.P().dead)
        || (h == H_AFTER && t.eid == 1793 && !s.P().dead /*变容的回满允许 0 血触发*/))) run([&] { EFF[t.eid].on(b, me, t, h); });
  }
  if (eq && late) equip();
  b.depth--;
}
void fire2(B& b, int h, int first) { fire1(b, h, first); fire1(b, h, 1 - first); gc(b); }
// “按场况改威力”的效果在命中效果阶段、按技能里写的先后结算：前面的效果先消强、吸强、断回合，再用当时的状态重算初始伤害
// （opus1156292190671994916；实战  极渊·荡世先吸取 5 项提升再打出 1954，同）。“威力翻倍”的一类是早期伤害翻倍，不在内（dbl_dmg）
static bool late_power(int eid) {
  switch (eid) { case 9: case 35: case 70: case 100: case 118: case 604: case 606: case 609: case 645: case 758: case 810: case 882: case 925: case 1443: case 1444: case 1652: case 1857: case 2080: case 2204: case 2208: case 2237: case 2328: case 2377: case 2404: return true; }
  return false;
}
// 连击也是变威力（opus791433890174599175“n 次连击”；rpid 320776216897，2026-11-20：31 也改成变威力了；cv43015197：0 连击照样算）：吃不到威力宝石、单属性增伤特性，不受烧伤减半，
// 按结算到它时的场况重算。612 是概率触发，没触发就不算
static bool combo(int eid) {
  switch (eid) { case 31: case 612: case 1108: case 1141: case 1172: case 1454: case 1500: case 1546: case 1577: case 1666: case 1685: case 1795: case 1863: case 1930: case 2268: return true; }
  return false;
}
static void fire_skill(B& b, int me, const SkillDef* sk, int h) {
  if (!sk || !(SKH[sk - SK] >> h & 1)) return;
  for (int i = 0; i < sk->ne; i++) {
    const EffUse& e = EU[sk->e0 + i]; const EffDef& d = EFF[e.eid]; if (!(d.uhm >> h & 1)) continue;
    if (h != H_POWER || b.cx.atk != me || !(late_power(e.eid) || combo(e.eid))) { b.depth++; d.uh(b, me, ARG + e.off, e.n, h); b.depth--; continue; }
    Use& c = b.cx; const i16 pw = c.power, ht = c.hits; const u8 vr = c.varied; c.varied = 0; b.depth++; d.uh(b, me, ARG + e.off, e.n, h); b.depth--;
    if (c.varied || c.power != pw || c.hits != ht) c.varied = vr == 1 ? 1 : 2; else c.varied = vr;
    c.power = pw; c.hits = ht;                                                      // 这里只看会不会变威力，真正的威力、次数等命中效果结算到它时再算
  }
}
bool has_eff(const SkillDef* sk, int eid) { if (sk) for (int i = 0; i < sk->ne; i++) if (EU[sk->e0 + i].eid == eid) return true; return false; }
bool carries(const Pet& p, int eid) { for (i16 k : p.sk) if (k && has_eff(&SK[k], eid)) return true; return false; }
static int gem_of(B& b, int me, int slot) {                                          // “转化为神灵系”是换成另一个技能，绑在原技能上的宝石不生效（opus1269750666731978753）
  const Pet& p = P(b, me); const int g = p.gem[slot]; if (!g || !has_type(b, me, 223)) return g;
  const SkillDef* k = &SK[p.sk[slot]]; return has_eff(k, 2603) || has_eff(k, 2604) || has_eff(k, 2605) || has_eff(k, 2468) ? 0 : g;
}
void fire_use(B& b, int h) { fire_skill(b, b.cx.atk, b.cx.sk, h); if (b.cx.slot >= 0 && gem_of(b, b.cx.atk, b.cx.slot)) gem_hook(b, b.cx.atk, b.cx.slot, h); }
static void fire_hit(B& b, int h) { fire1(b, h, b.cx.def); fire1(b, h, b.cx.atk); fire_use(b, h); }     // 受击方先

const SkillDef* chosen(B& b, int me) { Side& s = b.s[me]; return s.chose ? &SK[s.P().sk[s.arg]] : nullptr; }

// ───────── 查询 ─────────
bool any_st(B& b, int me) { return P(b, me).stmask && !find_fx(b, me, 4440); }   // 荣光之裁（4440）的持有者视为不处于异常状态
bool has_up(B& b, int me) { for (int i = 0; i < 6; i++) if (P(b, me).stage[i] > 0) return true; return false; }
bool has_down(B& b, int me) { for (int i = 0; i < 6; i++) if (P(b, me).stage[i] < 0) return true; return false; }
int sum_up(B& b, int me) { int n = 0; for (int i = 0; i < 6; i++) n += std::max<int>(0, P(b, me).stage[i]); return n; }
int sum_down(B& b, int me) { int n = 0; for (int i = 0; i < 6; i++) n += std::max<int>(0, -P(b, me).stage[i]); return n; }
bool has_type(B& b, int me, int t) { const TypeDef& d = TYPE[P(b, me).type]; return d.a == t || (d.b && d.b == t); }
int gender(B& b, int me) { return PD[P(b, me).def].gender; }
int n_alive(B& b, int me) { int k = 0; for (int i = 0; i < b.s[me].n; i++) k += alive(b.s[me].pet[i]) && b.s[me].pet[i].hp > 0; return k; }
int corpses(const B& b, int side) { const Side& s = b.s[side]; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == MK_CORPSE) return s.fx[i].a[0]; return 0; }
int n_dead(B& b, int me, bool bag) { int k = bag ? 0 : corpses(b, me); for (int i = 0; i < b.s[me].n; i++) k += b.s[me].pet[i].dead && !b.s[me].pet[i].gone; return k; }   // 消逝的精灵已移出，不算阵亡（06 §1）；咽咎尸骸是阵亡的额外精灵，算“己方阵亡”、不算“背包内”（opus1223298194539020295）
bool shield_off(B& b, int me) {
  if (b.s[me].sh_off) return true;
  if (const Pet& q = P(b, opp(me)); q.sm == 1809 && q.hp > 0) { const Timed* k = find_fx(b, opp(me), 5019); if (q.v[0] + (k ? k->a[0] : 0) >= 3) return true; }      // 萨芙凯特 3 道未来指令：对手护盾效果失效，含附加效果（官方 2026-03-06）
  const Timed* t = find_fx(b, me, 5200); return t && t->a[0] >= 3; }                                                     // 蚀砚之泪（5200）达到 3 滴：护盾的承伤效果、额外效果都失效（术语表 284、371）
bool has_shield(B& b, int me) { return b.s[me].shield > 0 && !shield_off(b, me); }
bool has_cover(B& b, int me) { return b.s[me].cover > 0; }
static inline bool round_on(const Side& s, const Timed& t, bool foe) { return t.eid && (t.fl & TF_ROUND) && !!(t.fl & TF_FOE) == foe && on_field(s, t); }   // foe：s 是施加方，t 绑定在其对手身上
bool has_round_fx(B& b, int me) { for (int k = 0; k < 2; k++) { const Side& s = b.s[k ? opp(me) : me]; for (int i = 0; i < s.nfx; i++) if (round_on(s, s.fx[i], k)) return true; } return false; }
int eff_stage(B& b, int me, int st) {                          // 先无视、后视为（04 §4）
  int v = P(b, me).stage[st]; const int m = 1 << st;
  if (const int n = b.s[me].mirror) { const int o = P(b, opp(me)).stage[st]; if (v < o) v = o - v < n ? v + n : std::max(o, 0); }   // 弥沦之镜：等级差不到镜子面数时按自身等级 + 面数，否则取对手等级（对手弱化时按 0）（opus1274903987515031560）
  if (v > 0 && (b.ign_up[me] & m)) v = 0;
  if (v < 0 && (b.ign_dn[me] & m)) v = 0;
  if (v < 0 && (b.inv_dn[me] & m)) v = -v; else if (v > 0 && (b.inv_up[me] & m)) v = -v;
  return v;
}
static inline int staged(int base, int v) { return v >= 0 ? base * (2 + v) / 2 : base * 2 / (2 - v); }
int stat_val(B& b, int me, int st) { return std::max(1, staged(P(b, me).st[st], eff_stage(b, me, st))); }
int panel_val(B& b, int me, int st) { return P(b, me).st[st]; }

// ───────── 特性（09 §5，按 0～5 星）─────────
static const i16 TV_A[] = {5, 6, 7, 8, 9, 10}, TV_B[] = {3, 4, 5, 6, 7, 8}, TV_C[] = {5, 6, 8, 10, 12, 14}, TV_N[] = {35, 40, 50, 60, 70, 80}, TV_HARD[] = {5, 6, 8, 10, 9, 10},   // 百分比、点数
  TV_CRIT[] = {62, 75, 88, 100, 120, 140}, TV_LIFE[] = {30, 35, 40, 50, 60, 70}, TV_KILL[] = {3, 13, 15, 20, 25, 30}, TV_VOID[] = {10, 13, 15, 20, 25, 30};                         // 千分比
static inline bool tr_is(const Pet& p, int k) { return (p.trait & 255) == k && !(p.tr_off >> k & 1); }
static inline int tr_arg(const Pet& p) { return p.trait >> 8 & 255; }
static inline bool tr_roll(B& b, const Pet& p, int permille) { if (permille <= 100) low_odds(b, &p >= b.s[1].pet); return (p.tr_sure && permille <= 200) || (!b.cfg.det && rnd(b, 1000) < permille); }

// ───────── 体力 ─────────
bool hp_guard(const B& b, int tgt) {                                               // 场下的阿克希亚 2141（术语表 566、cv52952828）
  const Side& s = b.s[tgt]; for (int i = 0; i < s.n; i++) if (i != s.act && s.pet[i].sm == 2141 && alive(s.pet[i])) return !ally_mute(b, tgt);
  return false;
}
i32 lose_hp(B& b, int tgt, i32 amt, int src, int kind) {
  Pet& p = P(b, tgt); if (p.hp <= 0 || amt <= 0) return 0;
  if (kind == K_COST && src != tgt && hp_guard(b, tgt)) { TR("    [%d] 霜域血装：体力不变", tgt); return 0; }
  i32 nh = p.hp - amt;
  if (nh > 0 && src >= 0 && src != tgt && kind != K_COST && kind != K_KILL && !b.dot && P(b, src).sm == 2162 && P(b, src).hp > 0) {      // 圣光灵神SP在场：造成的伤害视为致死伤害，只触发对手“受到致死伤害时”的效果、消耗其次数（opus1267679594811490309；2026-11-13 官方修复后不再有例外）
    auto sv = b.le; b.le = {(i8)src, (u8)kind, amt, 0, 1}; fire1(b, H_LETHAL, tgt);
    nh = std::max<i32>(p.hp - amt, std::min<i32>(b.le.keep, p.hpmax)); b.le = sv;
  }
  if (nh <= 0) {
    if (src >= 0 && src != tgt && kind != K_COST && kind != K_KILL && !b.dot && P(b, src).sm == 1620 && P(b, src).hp > 0) corpse_lethal(b, src);
    auto sv = b.le; b.le = {(i8)src, (u8)kind, amt, 0, 0};
    if (kind != K_COST) fire1(b, H_LETHAL, tgt);
    nh = b.le.keep > 0 ? std::min<i32>(b.le.keep, p.hpmax) : b.protect ? 1 : 0;
    b.le = sv;
  }
  i32 loss = std::max(0, p.hp - nh); p.hp = (i16)nh; Side& s = b.s[tgt];
  if (kind == K_ATK) { s.atk_taken += amt; s.atk_who = s.act; } else if (kind == K_FIX || kind == K_PCT) { s.pink_taken += amt; if (kind == K_FIX) s.fix_taken += amt; } else if (kind == K_TRUE) s.true_taken += amt;
  TR("    [%d] 受到%s伤害 %d，体力 %d/%d", tgt, KN[kind], amt, p.hp, p.hpmax);
  auto sv = b.hu; b.hu = {(i8)src, (u8)kind, loss}; fire1(b, H_HURT, tgt); b.hu = sv;
  if (src != tgt && !b.dot) { b.hu = {(i8)src, (u8)kind, loss}; fire1(b, H_DEALT, src); b.hu = sv; }
  if (kind == K_TRUE && (p.stmask >> S_DILI & 1) && p.hp > 0 && !s.st_try) hp_add(b, tgt, amt * 8 / 10);          // 砥砺：增加体力，不受减疗（cv43171305）
  return amt;
}
// 圣光灵神SP在场下：己方在场精灵附加已从神魂之器移除的记录时，无视对手的免疫与抗性提升（cv53785961）。k：0 异常 1 能力下降 2 百分比 3 固定（移除从末尾开始）
static bool rec_pierce(B& b, int me, int k) {
  const Side& s = b.s[me]; for (int i = 0; i < s.n; i++) if (s.pet[i].sm == 2162 && i != s.act && s.pet[i].v[0] <= k && alive(s.pet[i])) return !bench_ally(b, me);
  return false;
}
static i32 pink(B& b, int me, int tgt, i32 amt, int kind, bool noref, bool* keep_one = nullptr, bool free = false) {   // free=无来源伤害：不受施加方身上的减益和增伤影响
  decltype(b.pk) k = {(i8)me, (i8)tgt, (u8)kind, 0, 0, amt, 0, 0, 0}; b.pk = k;
  if (amt <= 0 || P(b, tgt).hp <= 0) return 0;
  auto cap = [&](i32 damage) {
    const int hp = P(b, tgt).hp;
    if (!keep_one || hp <= 0 || damage < hp) return damage;
    *keep_one = true;
    return hp - 1;
  };
  if (me != tgt && glory_god(b, me)) {     // 圣光灵神为神灵系时：固定、百分比伤害均改为真实伤害
    k.dealt = true_dmg(b, me, tgt, cap(amt)); k.landed = k.dealt > 0; b.pk = k;
    return k.dealt;
  }
  if (me != tgt && !free) {
    if (has_st(b, me, S_SUBMIT)) { b.pk.barred = 1; return 0; }                     // 臣服
    fire1(b, H_PINK_OUT, me); if (b.pk.barred) { b.pk.amt = 0; return 0; } if (has_st(b, me, S_XINGZHE)) b.pk.amt = b.pk.amt * 13 / 10;
  }
  const bool pierce = me != tgt && b.s[me].pierce;
  const bool rec = me != tgt && rec_pierce(b, me, kind == K_FIX ? 3 : 2);              // 只无视免疫（含“免疫并反弹”），减粉、护罩照常
  if (!pierce && !rec) fire1(b, H_PINK_IMM, tgt);
  if (b.pk.barred) { b.pk.amt = 0; return 0; }                                        // 绑定在承受方名下的“对手无法造成固定、百分比伤害”
  k = b.pk;
  if (k.reflect && !noref && me != tgt) { TR("    [%d] 反弹%s伤害", tgt, KN[kind]); pink(b, tgt, me, k.amt, kind, true); k.immune = 1; k.amt = 0; b.pk = k; return 0; }
  if (k.immune || k.reflect) { TR("    [%d] 免疫%s伤害", tgt, KN[kind]); k.immune = 1; k.amt = 0; b.pk = k; return 0; }
  Pet& p = P(b, tgt);
  int r = kind == K_FIX ? p.r_fix : p.r_pct;
  // 星皇之怒穿免疫但不穿抗性。灵神 SP 移除记录后还会无视抗性提升。
  if (rec) r = std::min<int>(r, kind == K_FIX ? p.r_fix0 : p.r_pct0);
  else if (pierce && p.sm == 849) r = 100;  // 帝君之御
  else if (pierce && p.sm == 1394) {
    const Timed* t = find_fx(b, tgt, 5420);  // 神罗的低体免粉，cv35190141
    if (t && !(t->fl & TF_DELAY)) r = 100;
  }
  k.amt -= k.amt * std::clamp(r, 0, 100) / 100;   // 抗掉的部分向下取整（03 §6）
  b.pk = k; if (!pierce) fire1(b, H_PINK_IN, tgt);
  k = b.pk; if (k.immune || k.amt <= 0) { k.dealt = 0; b.pk = k; return 0; }
  i32 left = k.amt; Side& s = b.s[tgt];
  if (s.cover > 0 && !pierce) { i32 c = std::min<i32>(s.cover, left); s.cover -= c; s.cv_lost += c; left -= c; TR("    [%d] 护罩抵消 %d，剩 %d", tgt, c, s.cover); }
  const bool hit_cover = left < k.amt;
  left = cap(left);
  if (left > 0) { k.landed = 1; lose_hp(b, tgt, left, me, kind); }
  if (hit_cover && s.cover <= 0) fire1(b, H_COVER_LOST, tgt);
  k.dealt = left; b.pk = k; return k.amt;
}
bool fix_keep_one(B& b, int me, int tgt, i32 amt) {
  bool kept = false;
  pink(b, me, tgt, amt, K_FIX, false, &kept);
  return kept;
}
i32 fix_dmg(B& b, int me, int tgt, i32 a) { return pink(b, me, tgt, a, K_FIX, false); }
i32 fix_free(B& b, int me, int tgt, i32 a) { return pink(b, me, tgt, a, K_FIX, false, nullptr, true); }
i32 pct_dmg(B& b, int me, int tgt, i32 a) { return pink(b, me, tgt, a, K_PCT, false); }
i32 pct_max(B& b, int me, int tgt, int num, int den) { return pct_dmg(b, me, tgt, frac(b, tgt, num, den)); }
i32 true_dmg(B& b, int me, int tgt, i32 a) { return lose_hp(b, tgt, a, me, K_TRUE); }
static i32 xdmg(B& b, int me, int tgt, i32 a, int kind, float eff) { auto sv = b.xd; b.xd = {(i8)me, (i8)tgt, (u8)kind, a, eff}; fire1(b, H_XDMG, me); fire1(b, H_XDMG, tgt); a = std::max(0, b.xd.amt); b.xd = sv; return a; }
static int battle_type(const B& b, int side);
i32 typed_dmg(B& b, int me, int tgt, i32 a, int type, bool keep_one) {
  if (P(b, tgt).hp <= 0) return 0;
  const float e = type_mul(type, battle_type(b, tgt));
  const i32 amount = xdmg(b, me, tgt, (i32)(a * e), K_TYPED, e);
  return lose_hp(b, tgt, keep_one ? std::min(amount, P(b, tgt).hp - 1) : amount, me, K_TYPED);
}
bool bench_safe(const B& b) { for (const Side& s : b.s) for (int i = 0; i < s.n; i++) if ((s.pet[i].sm == 1724 && s.pet[i].def >= 0 && !s.pet[i].gone) || (alive(s.pet[i]) && (i == s.act && s.pet[i].sm == 2072 && s.pet[i].w[0] >= 5))) return true; return false; }
bool bench_imm(const B& b, int side, int i) {                                        // 场下精灵的体力不会被改变
  if (bench_safe(b)) return true;
  const Side& s = b.s[side]; const Pet& p = s.pet[i];
  if (p.hp < p.hpmax) for (int k = 0; k < s.n; k++) if (alive(s.pet[k]) && s.pet[k].sm == 2006) return true;                      // 娜诺：存活时己方场下体力不为满的精灵体力不会下降，满体力的不受保护（官方修复 2026-03-06、2026-04-10）
  if (p.hp * 2 < p.hpmax) for (int k = 0; k < s.n; k++) if (s.pet[k].sm == 1246 && s.pet[k].def >= 0 && !s.pet[k].gone) return true;                  // 启灵元神·神谕：己方体力低于 1/2 的不在场精灵不受削减体力影响；元神阵亡不影响，消逝才失效（cv25787453 作者回复）
  return false;
}
i32 bench_hurt(B& b, int me, int side, int i, i32 amt, int floor) {
  Side& s = b.s[side]; if (i == s.act) return true_dmg(b, me, side, amt);
  Pet& p = s.pet[i]; if (!alive(p) || p.hp <= 0 || amt <= 0 || bench_imm(b, side, i)) return 0;
  const i32 d = std::min<i32>(amt, std::max(0, p.hp - floor)); p.hp -= (i16)d; TR("    [%d] 场下第%d只 #%d 受到真实伤害 %d，体力 %d/%d", side, i + 1, p.id, d, p.hp, p.hpmax);
  for (int k = 0; k < s.n; k++) if (Pet& q = s.pet[k]; q.sm == 2125 || q.sm == 2141) q.v[6] = (i16)std::min<int>(30000, q.v[6] + d);      // 效果 2532“本场战斗己方精灵每在场下受到伤害”
  if (p.hp <= 0) bench_down(b, side, i);
  return d;
}
// 场下也生效的固定伤害抗性、免疫（opus1196947131330461698，2026-04-30；opus1197388538014859269，2026-05-01）：精灵自带和神石给的抗性、星皇、帝君、荒神融合后的天尊、辛之印记、圣谕邪魇的圣谕形态、4 层神耀能量的重生之翼；“希望”减 25%
i32 bench_fix(B& b, int me, int side, int i, i32 amt) {
  const Side& s = b.s[side]; const Pet& p = s.pet[i]; if (i == s.act) return fix_dmg(b, me, side, amt);
  if (!alive(p) || p.hp <= 0) return 0;
  const bool imm = bench_imm(b, side, i) || p.sm == 849 || (p.sm == 1061 && p.v[3] && (b.turn > p.v[1] || b.ticked)) || find_fx(b, side, 4211) || (p.sm == 1764 && p.v[0] == 0) || (p.sm == 574 && p.v[0] >= 4);
  if (me != side) {                                      // 场下固伤也吃增幅：攻击方的增减、星哲，和挂在这只身上的致命裂痕（rpid 298041992129）。臣服等“无法造成”不挡场下（rpid 299902777905）
    const auto sv = b.pk; b.pk = {(i8)me, (i8)side, (u8)K_FIX, 0, 0, amt, 0, 0, 0}; fire1(b, H_PINK_OUT, me); amt = b.pk.amt; b.pk = sv;
    if (has_st(b, me, S_XINGZHE)) amt = amt * 13 / 10;
    if (const Timed* c = pet_mark(b, side, i, 5419 /*致命裂痕*/); c && c->a[0] >= 1) amt += amt * 25 / 100;
  }
  amt -= (i32)((long long)amt * std::clamp<int>(p.r_fix, 0, 100) / 100);
  if (const Timed* t = find_fx(b, side, 4728); t && t->a[2] == 1) amt -= amt * 25 / 100;
  if (imm || amt <= 0) { TR("    [%d] 场下第%d只免疫固定伤害", side, i + 1); return -1; }
  return bench_hurt(b, me, side, i, amt, 1);
}
void bench_down(B& b, int side, int i) {
  Side& s = b.s[side]; Pet& p = s.pet[i]; p.hp = 0;
  if (p.sm == 638 && !p.v[1]) { p.v[1] = 1; p.hpmax = p.hpmax0; p.hp = p.hpmax0; TR("    [%d] 场下第%d只复活", side, i + 1); glory_revive(b, side, i); return; }   // 圣光灵神：场下死亡也复活，没有增伤和双消（cv49718804）
  p.dead = 1; s.deaths++; b.dirty = 1; TR("    [%d] 场下第%d只死亡", side, i + 1);
  if (p.sm == 1547) SM[1547].fn(b, side, p, H_DEATH);                                 // 至序圣华·圣铸：场下死亡也算
}
int bench_pp(B& b, int side, int i, int k, int n) { if (bench_safe(b)) return 0; Pet& p = b.s[side].pet[i]; const int d = std::min<int>(n, p.pp[k]); if (d > 0) p.pp[k] -= (i8)d; return std::max(0, d); }
bool bench_mute(const B& b) {
  for (const Side& s : b.s) for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == 2574) return true;   // 万霆雷伊
  for (const Side& s : b.s) for (int i = 0; i < s.n; i++) if (alive(s.pet[i]) && s.pet[i].sm == 2098) return true;
  return false;
}
static bool has_armor(const B& b, int side) { const Side& s = b.s[side]; for (int i = 0; i < s.n; i++) if (s.pet[i].sm == 2125 && !s.pet[i].gone) return true; return false; }   // 原文“自身位于出战背包时”，不要求存活： 我方帝皇铠甲第 57 回合阵亡后，对手的水之掩藏照样每回合刷新到第 68 回合
bool side_has(const B& b, int me, int eid) { const Side& s = b.s[me]; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == eid) return true; return false; }
bool bench_find(const B& b, int side, int i, int eid) { const Side& s = b.s[side]; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == eid && s.fx[k].who == i) return true; return false; }
bool ally_mute(const B& b, int me) { return bench_mute(b) || side_has(b, me, 4122) || has_armor(b, opp(me)) || side_has(b, me, 5401); }          // 5401=血月：己方在场精灵不能成为场下精灵的效果目标
bool bench_ally(B& b, int me) {                                                      // 水之掩藏：帝皇铠甲在对方出战背包时，这一下就给己方挂上并取消；场下、场上不同方的不受影响（opus1259736606837833751、opus1261218984726888464）
  if (bench_mute(b) || side_has(b, me, 5401)) return true;
  if (has_armor(b, opp(me))) { add_fx(b, me, 4122, 5, -1, TF_SIDE | TF_MARK); TR("    [%d] 水之掩藏：场下精灵的效果被取消", me); return true; }
  return side_has(b, me, 4122);
}
// 瀚宇星皇、闪光皮神、奥菲利娅在场下时，每回合末都会指定一次在场精灵，不管效果有没有真的触发：水之掩藏因此每回合刷回 5（2026-12-28 实战  共 220 多回合，只有它们自己上场或在场的倒下时才往下掉）。
// 带“讨”时被取消也算指定过，给连诛（ 闪光皮神第 3 回合末起）
void bench_point(B& b, int me) { if (P(b, me).hp > 0 && ((has_armor(b, opp(me)) && bench_ally(b, me)) || find_fx(b, me, 4101))) b.aided |= (u8)(1 << me); }   // 在场精灵带“讨”：指定过就给连诛，不必有帝皇铠甲（实战 ：闪光皮神场下每次挨帝皇之戎攻击掉 141=1/8）
bool kill(B& b, int me, int tgt) {
  Pet& t = P(b, tgt); const i16 hp = t.hp; if (hp <= 0) return false;
  lose_hp(b, tgt, hp, me, K_KILL); if (t.hp > 0) return false;
  if (b.cx.on && tgt != b.cx.atk) b.cx.no_tough = 1;                                   // rpid 303193406817（2026-06-19）：秒杀效果不会触发顽强、回神
  if (P(b, me).sm == 1973 && me != tgt) for (int i = 0; i < b.s[tgt].n; i++) { const Pet& q = b.s[tgt].pet[i]; if (i != b.s[tgt].act && alive(q) && q.hp == hp) { TR("    [%d] 第%d只被魔王咒怨一并秒杀", tgt, i + 1); bench_down(b, tgt, i); } }   // 泛指一切“体力降低为 0”（opus1070968894373494784）
  return true;
}
i32 cost_hp(B& b, int tgt, i32 a) { Pet& p = P(b, tgt); a = std::min<i32>(a, p.hp - 1); return a > 0 ? lose_hp(b, tgt, a, tgt, K_COST) : 0; }
i32 heal(B& b, int me, i32 a, bool zero_ok) {
  Pet& p = P(b, me); if (p.dead || a <= 0 || (p.hp <= 0 && !zero_ok)) return 0;
  i32 sp = b.heal_amt; u8 sb = b.heal_block; i8 st = b.hl_tgt; b.heal_amt = a; if (p.stmask >> S_XINGSHU & 1) heal_more(b, 30); b.heal_block = 0; b.hl_tgt = (i8)me; const i16 e0 = b.ev; b.ev = (i16)std::min<i32>(a, 30000);
  fire1(b, H_HEAL_IN, me); fire1(b, H_HEAL_IN, opp(me)); b.ev = e0;
  a = b.heal_block ? 0 : b.heal_amt;
  b.heal_amt = sp; b.heal_block = sb; b.hl_tgt = st;
  a = std::min<i32>(a, p.hpmax - p.hp); if (a <= 0) return 0;
  b.aided |= (u8)(1 << me); p.hp += (i16)a; TR("    [%d] 恢复体力 %d，体力 %d/%d", me, a, p.hp, p.hpmax);
  i16 se = b.ev; b.ev = (i16)a; fire1(b, H_HEALED, me); b.ev = se; return a;
}
i32 hp_add(B& b, int me, i32 a, bool zero_ok) { Pet& p = P(b, me); if (p.dead || (p.hp <= 0 && !zero_ok)) return 0; a = std::min<i32>(a, p.hpmax - p.hp); if (a <= 0) return 0; p.hp += (i16)a; TR("    [%d] 增加体力 %d，体力 %d/%d", me, a, p.hp, p.hpmax); return a; }
i32 heal_frac(B& b, int me, int n, int d) { return heal(b, me, frac(b, me, n, d)); }
void heal_bench(B& b, int me, int i, i32 a) {
  for (int k = 0; k < b.s[me].nfx; k++) if (b.s[me].fx[k].eid == 5525 && b.s[me].fx[k].who == i && b.s[me].fx[k].a[0] >= 2) return;      // 处决印记 2 层：无法恢复体力
  Pet& p = b.s[me].pet[i]; if (i < b.s[me].n && alive(p) && p.hp > 0) p.hp = (i16)std::min<i32>(p.hpmax, p.hp + a); }
// 对手被吸进免死时，先回完这一口血，再触发它的免死后续（圣战祝福的附加伤害打在回血之后，）
struct Hold { B& b; int o; u8 k; Hold(B& b, int o) : b(b), o(o), k(b.hold) { b.hold = 1; } ~Hold() { b.hold = k; if (!k && b.held >> o & 1) { b.held &= (u8)~(1 << o); bless_879(b, o); } } };
i32 drain_fix(B& b, int me, i32 a, bool zero_ok) { Hold h(b, opp(me)); i32 d = fix_dmg(b, me, opp(me), a); const auto k = b.pk; heal(b, me, a, zero_ok); b.pk = k; return d; }        // 吸取 = 附加伤害 + 恢复同数值（名词解释 2026-01-10）
i32 drain_pct(B& b, int me, int n, int d, bool zero_ok) { Hold h(b, opp(me)); i32 a = frac(b, opp(me), n, d), r = pct_dmg(b, me, opp(me), a); const auto k = b.pk; heal(b, me, a, zero_ok); b.pk = k; return r; }
void revive(B& b, int me, int hp, bool full_pp) { Pet& p = P(b, me); p.hp = (i16)std::clamp<int>(hp, 1, p.hpmax); if (p.revived < 255) p.revived++; if (full_pp) pp_add_all(b, me, 99); TR("    [%d] 复活，体力 %d", me, p.hp); }
void revive_bench(B& b, int side, int i, int hp) { Pet& q = b.s[side].pet[i]; q.dead = 0; q.hp = (i16)std::clamp<int>(hp, 1, q.hpmax); if (q.revived < 255) q.revived++; b.dirty = 1; TR("    [%d] 场下第%d只复活，体力 %d", side, i + 1, q.hp); }
Timed* pet_mark(B& b, int side, int i, int eid) { Side& s = b.s[side]; for (int k = 0; k < s.nfx; k++) if (s.fx[k].eid == eid && s.fx[k].who == i) return &s.fx[k]; return nullptr; }
int faith(B& b, int side, int i) { const Timed* t = pet_mark(b, side, i, X_FAITH); return t ? t->a[0] : 0; }
void set_faith(B& b, int side, int i, int v, int who) { if (Timed* t = pet_mark(b, side, i, X_FAITH)) t->a[0] = (i16)v, t->a[1] = (i16)who; else mark_at(b, side, i, X_FAITH, TF_KEEP, {v, who}); }
bool faith_foe(B& b, int me) { const Timed* t = pet_mark(b, me, b.s[me].act, X_FAITH); return t && t->a[1] == 1 + b.s[opp(me)].act; }
void add_shield(B& b, int me, int n) { if (n > 0 && P(b, me).hp > 0) { b.aided |= (u8)(1 << me); if (!b.s[me].shield) b.s[me].v[SV_SH_SM] = b.s[me].v[SV_SH_TOTEM] = 1; b.s[me].shield = (i16)std::min(30000, b.s[me].shield + n); TR("    [%d] 护盾 +%d = %d", me, n, b.s[me].shield); } }
void add_cover(B& b, int me, int n) { if (n > 0 && P(b, me).hp > 0) { b.aided |= (u8)(1 << me); if (!b.s[me].cover) b.s[me].v[SV_CV_SM] = b.s[me].v[SV_CV_TOTEM] = 1; b.s[me].cover = (i16)std::min(30000, b.s[me].cover + n); TR("    [%d] 护罩 +%d = %d", me, n, b.s[me].cover); } }
void hp_zero(B& b, int me, int tgt) { if (P(b, tgt).hp > 0) lose_hp(b, tgt, P(b, tgt).hp, me, K_COST); }
void clear_shield(B& b, int me, bool broken) { if (b.s[me].shield > 0) { b.s[me].sh_lost += b.s[me].shield; b.s[me].shield = 0; b.sh_broken = broken; TR("    [%d] 护盾消失", me); if (!shield_off(b, me)) fire1(b, H_SHIELD_LOST, me); } }
void clear_cover(B& b, int me) { if (b.s[me].cover <= 0) return; b.s[me].cv_lost += b.s[me].cover; b.s[me].cover = 0; TR("    [%d] 护罩消失", me); fire1(b, H_COVER_LOST, me); }
void add_hpmax(B& b, int me, int n) { Pet& p = P(b, me); p.hpmax = (i16)std::clamp<int>(p.hpmax + n, 1, 30000); p.hp = std::min(p.hp, p.hpmax); }

// ───────── 异常 ─────────
// 上古炎兽存活时，对方免弱视为烧伤（cv45999138）。试判不消耗次数或随机数。
static bool immune_to_drop(B& b, int tgt) {
  const B save = b;
  b.deny = 0;
  fire1(b, H_DROP_TRY, tgt);
  const bool immune = b.deny;
  b = save;
  return immune;
}
bool virtual_burn(B& b, int tgt) {
  if (!(b.s[tgt].mask & bit(H_DROP_TRY)) || P(b, tgt).hp <= 0) return false;
  const Side& s = b.s[opp(tgt)];
  for (int i = 0; i < s.n; i++) {
    const Pet& p = s.pet[i];
    if (p.sm == 2062 && alive(p) && p.hp > 0 && (i == s.act || !bench_mute(b))) return immune_to_drop(b, tgt);
  }
  return false;
}
bool put_st(B& b, int tgt, int st, int turns, bool trait) {
  Pet& p = P(b, tgt); if (p.dead || turns <= 0) return false;
  p.status[st] = (i8)std::clamp(turns, 1, 127); p.stmask |= bit(st); TR("    [%d] 进入%s %d 回合", tgt, STN[st], turns);
  if (st == S_KUANGXIN && b.st.id == st && b.st.tgt == tgt && !faith(b, tgt, b.s[tgt].act))                    // 首次进入狂信：附加狂信的精灵成为信仰对象；转移来的异常不算附加，不产生信仰（cv48362149）
    set_faith(b, tgt, b.s[tgt].act, b.st.src != tgt && P(b, b.st.src).sm == 2084 ? 1 : 2, 1 + (b.st.src == tgt) * 6 + b.s[b.st.src].act);
  if (trait) return true;                                                                                      // 特性毒不算“进入异常”：不响应、不记录、不转化（作者 2026-07-01，opus1219811299519627270；2026-07-23，opus1224044694214803480）
  auto sv = b.st; b.st.id = (i8)st; b.st.tgt = (i8)tgt; b.st.turns = p.status[st]; fire1(b, H_ST_IN, tgt); fire1(b, H_ST_IN, opp(tgt)); b.st = sv; return true;
}
// 抗性判定。单独列出的 6 项（控制类 3、弱化类 3）数值已含“全抗”的 5 点（作者 2026-03-31：“那个5全免本质是在6项异常数值的基础上+5”），只掷一次；没列出的看全抗和整组抗性
static bool resist(B& b, int tgt, int st) {
  if (b.st_pierce) return false;
  const Pet& p = P(b, tgt); int k = -1; for (int i = 0; i < 6; i++) if ((p.rs_v[i] | p.rs_id[i]) && p.rs_id[i] == st) k = i;
  auto roll = [&](int r) { if (r <= b.st_ign || !chance(b, r)) return false; b.res_v = (u8)r; b.res_k = (i8)k; return true; };   // st_ign：秘咒宝石忽略不高于 25% 的抗性，全抗也算
  if (k >= 0) return roll(find_fx(b, tgt, 4123) && unique_resist_slot(p) == k ? 100 : p.rs_v[k]);                                // 4123=火之印记：唯一最高项提升至 100%
  return roll(p.r_all) || roll((ST_CTRL >> st & 1) ? p.r_ctl : p.r_weak);
}
// 免疫、反弹时照样掷抗性：成功就挂上异常抵抗，结果仍按免疫、反弹算（2026-12-28 实战 35 局：没有抵抗记录的约 300 次里出现 34 次，按真实抗性推算应有 35 次）
static bool resist_too(B& b, int tgt, int st) {
  if ((ST_ATTACH >> st & 1) || P(b, tgt).hp <= 0 || !resist(b, tgt, st)) return false;
  TR("    [%d] 抵抗%s", tgt, STN[st]); put_st(b, tgt, S_RESIST, 2); return true;
}
static void tried(B& b, int me, int st) { b.s[me].st_try |= bit(st); if (b.stepno == 2) b.s[me].st_late |= bit(st); }      // 本回合执行过的异常附加；把异常弹给对手也算执行过（、）
static int inflict_roll(B& b, int me, int tgt, int st, int pct, int turns, int roll) {                    // 05 §3
  if (P(b, tgt).dead) return INF_NOROLL;                                                    // 刚被这一击打到 0 的照样挂得上、照样算触发（2026-12-28 实战：击败当刻挂上异常二十多次）
  auto sv = b.st; int r = INF_OK; const i16 ig = b.st_ign; b.st_ign = 0;
  b.st = {(i8)me, (i8)tgt, (i8)st, (i8)(turns ? turns : rnd(b, b.cfg.st_min, b.cfg.st_max)), (i16)pct, 0, 0};
  if (me != tgt) { fire1(b, H_ST_OUT, me); fire1(b, H_ST_OUT, tgt); }
  if (b.st.pct < 0) { TR("    [%d] 无法附加%s", me, STN[st]); b.st = sv; b.st_ign = ig; return INF_NOROLL; }                  // “无法附加异常状态”：没有附加这个行为，不被记录、不过免疫和抗性，只算未触发（官方 2026-11-13，opus1270042050195095561）
  tried(b, me, st);
  if (roll < 0 ? !chance(b, b.st.pct) : roll >= b.st.pct) { r = INF_NOROLL; TR("    [%d] %s 未触发", tgt, STN[st]); }
  else if (me == tgt) put_st(b, tgt, st, b.st.turns);
  else {
    b.s[tgt].st_in++; b.s[me].st_out++;
    fire1(b, H_ST_TRY, tgt); const bool rec = rec_pierce(b, me, 0); if (rec) b.st.immune = 0;
    if (st == S_PARASITE && has_type(b, tgt, 1)) b.st.immune = 1;                   // 草系免寄生
    if (has_st(b, tgt, S_STAGNATE) && (ST_CTRL >> st & 1)) b.st.immune = 1;         // 凝滞免控制
    if (const Timed* fr = b.st.reflect ? find_fx(b, tgt, 5202) : nullptr; b.st.reflect && !(fr && !(fr->fl & TF_DELAY))) {   // 5202=霍德尔觉醒的害怕反弹：优先于技能弹控（opus926981013386559527）；反弹：回合数和直接附加一样随机 2～3（2026-12-28 实战约 40 次没有 1，旧资料写的 1-3 作废），不再反弹，不过抗性（05 §5）
      r = INF_REFLECT; TR("    [%d] 反弹%s", tgt, STN[st]); tried(b, tgt, st); fire1(b, H_ST_REFL, tgt);
      b.st = {(i8)tgt, (i8)me, (i8)st, (i8)rnd(b, b.cfg.st_min, b.cfg.st_max), 101, 0, 0}; fire1(b, H_ST_TRY, me);   // pct=101：这是反弹回来的异常，不能再弹
      if ((st == S_PARASITE && has_type(b, me, 1)) || (has_st(b, me, S_STAGNATE) && (ST_CTRL >> st & 1))) b.st.immune = 1;
      if (!b.st.immune && !b.st.reflect) put_st(b, me, st, b.st.turns);
      if (rec) { if (!(ST_ATTACH >> st & 1) && resist(b, tgt, st)) { r = INF_RESIST; put_st(b, tgt, S_RESIST, 2); } else { r = INF_OK; put_st(b, tgt, st, turns ? turns : rnd(b, b.cfg.st_min, b.cfg.st_max)); } }   // 免疫被无视：自己进入，反弹照常
      else resist_too(b, tgt, st);
    } else if (b.st.immune) { r = INF_IMMUNE; TR("    [%d] 免疫%s", tgt, STN[st]); resist_too(b, tgt, st); }
    else if (resist_too(b, tgt, st)) r = INF_RESIST;
    else { const u8 sc = b.st_conv; b.st_conv = 0; put_st(b, tgt, st, b.st.turns); if (b.st_conv) r = INF_NOROLL; b.st_conv = sc; }
  }
  b.st = sv; b.st_ign = ig; return r;
}
void mark_st(B& b, int tgt, int st, int turns) {
  if (P(b, tgt).hp <= 0) return;
  const int o = opp(tgt); auto sv = b.st; b.st = {(i8)o, (i8)tgt, (i8)st, (i8)turns, 100, 0, 0};
  fire1(b, H_ST_TRY, tgt);
  if (b.st.reflect) {                                                                    // 照样弹给对面，回合数重新随机（2026-12-28 实战 7 次：等）
    TR("    [%d] 反弹%s", tgt, STN[st]); tried(b, tgt, st); fire1(b, H_ST_REFL, tgt);
    if (P(b, o).hp > 0) {
      b.st = {(i8)tgt, (i8)o, (i8)st, (i8)rnd(b, b.cfg.st_min, b.cfg.st_max), 101, 0, 0}; fire1(b, H_ST_TRY, o);
      if (!b.st.immune && !b.st.reflect) put_st(b, o, st, b.st.turns);
    }
    resist_too(b, tgt, st);                                                              //
  } else if (b.st.immune) { TR("    [%d] 免疫%s", tgt, STN[st]); resist_too(b, tgt, st); }
  else if (!resist_too(b, tgt, st)) put_st(b, tgt, st, turns);                            // 也过抗性：、
  b.st = sv;
}
int inflict(B& b, int me, int tgt, int st, int pct, int turns) {
  return inflict_roll(b, me, tgt, st, pct, turns, -1);
}
void inflict_dot(B& b, int me, int st, int pct) { const int o = opp(me); if (inflict(b, me, o, st, pct) == INF_OK) true_dmg(b, me, o, frac(b, o, 1, 8)); }   // opus1111636908919750663；作者 2026-12-18
int st_draw(B& b, u64& pool) { if (!pool) return -1; u64 m = pool; for (int n = rnd(b, __builtin_popcountll(pool)); n > 0; n--) m &= m - 1; const int s = __builtin_ctzll(m); pool &= ~bit(s); return s; }
u64 rand_st(B& b, int me, int k, int pct, u64 pool, bool together) {
  if ((pool >> S_CURSE & 1) && side_has(b, me, MK_ORACLE)) { pool = bit(S_CURSE) | bit(S_CURSE_FIRE) | bit(S_CURSE_DEATH) | bit(S_CURSE_WEAK); k++; }      // 堕灵神谕
  // “30% 随机附加 2 种”共用一次抽样，仍逐项过概率修正、免疫和抗性。
  const int roll = together && k > 1 ? (b.cfg.det ? 99 : rnd(b, 100)) : -1;
  u64 ok = 0;
  for (int s; k > 0 && (s = st_draw(b, pool)) >= 0; k--)
    if (inflict_roll(b, me, opp(me), s, pct, 0, roll) == INF_OK) ok |= bit(s);
  return ok;
}
int cure(B& b, int me, u64 m) { Pet& p = P(b, me); m &= p.stmask; int k = 0; for (int i = 0; i < N_STATUS; i++) if (m >> i & 1) { p.status[i] = 0; k++; } p.stmask &= ~m; if (k) { b.aided |= (u8)(1 << me); TR("    [%d] 解除 %d 种异常", me, k); } return k; }

static bool qiong_side(const B& b, int side) { const Side& s = b.s[side]; for (int i = 0; i < s.n; i++) if (alive(s.pet[i]) && s.pet[i].sm == 1954) return true; return false; }   // 始祖灵兽存活于出战背包：对手的中毒按琼花仙荼结算（魂印 1954 的 H_PHASE）
static void st_dot(B& b, int me, int src) {                                         // 行动方行动开始时，结算其对手身上的持续扣血（总表 02[3]、官方状态说明）
  Pet& p = P(b, me); if (p.hp <= 0) return;
  const bool burn = has_st(b, me, S_BURN);
  if (!p.stmask && !burn) return;
  b.dot = 1;
  if (burn) lose_hp(b, me, p.hpmax / 8, src, K_TRUE);
  for (int s : {S_POISON, S_FROSTBITE}) if (p.stmask >> s & 1 && !(s == S_POISON && qiong_side(b, src))) lose_hp(b, me, p.hpmax / 8, src, K_TRUE);
  if (p.stmask >> S_PARASITE & 1) { int n = p.hpmax / 8; if (lose_hp(b, me, n, src, K_TRUE)) heal(b, src, n); }
  if (p.stmask >> S_BLEED & 1) lose_hp(b, me, 80, src, K_TRUE);
  if ((p.stmask >> S_CONFUSE & 1) && chance(b, 5)) lose_hp(b, me, 50, src, K_TRUE);
  b.dot = 0;
}
static void st_tick(B& b, int me) {
  Pet& p = P(b, me); if (!p.stmask || p.hp <= 0) return;
  if (p.stmask >> S_XINGCI & 1) pp_add_all(b, me, 2);
  if (p.stmask >> S_XINGZHE & 1) heal_frac(b, me, 1, 4);                             // 2025-10-31 起与星赐同一时点：剩 1 回合的能回，回合结束后才获得的当回合不回（作者 opus1129779477832794118，取代 cv39189911）
  if ((p.stmask >> S_SILENCE & 1) && P(b, opp(me)).hp > 0) pct_max(b, me, me, 1, 8);              // 来源方是自身：不受对手臣服、增伤影响，也不会被弹给对手；对手 0 血时不结算（总表 05[51]）
  if (p.stmask >> S_CURSE_FIRE & 1) pct_max(b, me, me, 1, 8);
  if (p.stmask >> S_XINGSHU & 1) for (int i = 0; i < N_STATUS; i++) if ((p.stmask & ~ST_LIMIT) >> i & 1) p.status[i] = (i8)std::min(127, p.status[i] + 1);
  for (u64 m = p.stmask; m; m &= m - 1) {
    int i = __builtin_ctzll(m); if (!(p.stmask >> i & 1) || --p.status[i] > 0) continue;
    p.stmask &= ~bit(i); p.status[i] = 0; TR("    [%d] %s 结束", me, STN[i]);
    if (p.hp <= 0) continue;
    auto sv = b.st; b.st.id = (i8)i; b.st.tgt = (i8)me; fire1(b, H_ST_END, me); fire1(b, H_ST_END, opp(me)); b.st = sv;
    switch (i) {
      case S_FREEZE: put_st(b, me, S_FROSTBITE, 2); drop(b, opp(me), me, SPEED, 1); break;
      case S_ASH: put_st(b, me, S_BURN, 2); drop(b, opp(me), me, ACC, 1); break;
      case S_INFECT: put_st(b, me, S_POISON, 2); drop(b, opp(me), me, ATK, 1); drop(b, opp(me), me, SPA, 1); break;
      case S_CURSE: put_st(b, me, S_CURSE_FIRE + rnd(b, 3), 2); break;
      case S_SHENYOU: put_st(b, me, S_DAZE, 2); break;
      case S_KONGDING: put_st(b, me, S_SILENCE, 2); break;
      case S_JIANDONG: put_st(b, me, S_FREEZE, 2); break;                                // 2026-12-28 全部录像 5 次都是 2
      case S_OVERCLOCK: put_st(b, me, S_PALSY, rnd(b, 1, 2)); break;
      case S_BIND: pct_max(b, me, me, 1, 8); break;                                      // 总表 05[55]：来源方为自身
    }
  }
}

// ───────── 能力等级 ─────────
static bool up_denied(B& b, int me) { u8 sd = b.deny; i8 sg = b.sg_tgt; b.deny = 0; b.sg_tgt = (i8)me; fire1(b, H_UP_TRY, me); fire1(b, H_UP_TRY, opp(me)); bool no = b.deny; b.deny = sd; b.sg_tgt = sg; return no; }
int boost(B& b, int me, int st, int n) {
  Pet& p = P(b, me); if (p.hp <= 0 || n <= 0 || up_denied(b, me)) return 0;
  int o = p.stage[st]; p.stage[st] = (i8)std::min(6, o + n); if (p.stage[st] == o) return 0;
  b.aided |= (u8)(1 << me); return 1;
}
int boost_all(B& b, int me, int n) { int k = 0; for (int i = 0; i < 6; i++) k += boost(b, me, i, n); TR("    [%d] 全属性+%d（%d 项）", me, n, k); return k; }
static bool drop_denied(B& b, int me, int tgt) { if (me != tgt && rec_pierce(b, me, 1)) return false; u8 sd = b.deny; b.deny = 0; fire1(b, H_DROP_TRY, tgt); bool no = b.deny; b.deny = sd; if (no) TR("    [%d] 免疫能力下降", tgt); return no; }
int drop(B& b, int me, int tgt, int st, int n) {
  Pet& p = P(b, tgt); if (p.hp <= 0 || n <= 0 || drop_denied(b, me, tgt)) return 0;
  int o = p.stage[st]; p.stage[st] = (i8)std::max(-6, o - n); return p.stage[st] != o;
}
int drop_all(B& b, int me, int tgt, int n) {
  Pet& p = P(b, tgt); if (p.hp <= 0 || n <= 0 || drop_denied(b, me, tgt)) return 0;
  int k = 0; for (int i = 0; i < 6; i++) { int o = p.stage[i]; p.stage[i] = (i8)std::max(-6, o - n); k += p.stage[i] != o; } TR("    [%d] 全属性-%d", tgt, n); return k;
}
static int lose_up(B& b, int me, int tgt, int mode) {                               // 0 消除 1 吸取 2 反转
  Pet& p = P(b, tgt); if (p.hp <= 0 || !has_up(b, tgt)) return 0;
  const i16 s2 = b.ev2; b.ev2 = (i16)mode;
  u8 sd = b.deny; b.deny = 0; fire1(b, H_UPLOSS_TRY, tgt); b.ev2 = s2; bool no = b.deny; b.deny = sd; if (no) { TR("    [%d] 能力提升无法被消除", tgt); return 0; }
  if (mode == 2 && drop_denied(b, me, tgt)) return 0;
  if (mode == 1 && up_denied(b, me)) { TR("    [%d] 无法提升能力，吸取失败", me); return 0; }      // 无法进行能力提升的发起者无法吸取（官方名词解释 434）
  int k = 0; i8 got[6] = {};
  for (int i = 0; i < 6; i++) if (p.stage[i] > 0) { got[i] = p.stage[i]; p.stage[i] = mode == 2 ? -p.stage[i] : 0; k++; }
  TR("    [%d] 能力提升被%s（%d 项）", tgt, mode == 0 ? "消除" : mode == 1 ? "吸取" : "反转", k);
  if (mode == 1) for (int i = 0; i < 6; i++) if (got[i]) boost(b, me, i, got[i]);
  i16 se = b.ev; b.ev = (i16)k; b.ev2 = (i16)mode; fire1(b, H_UP_LOST, tgt); b.ev = se; b.ev2 = s2; return k;
}
int clear_up(B& b, int me, int tgt) { return lose_up(b, me, tgt, 0); }
int steal_up(B& b, int me, int tgt) { return lose_up(b, me, tgt, 1); }
int reverse_up(B& b, int me, int tgt) { return lose_up(b, me, tgt, 2); }
static bool down_locked(B& b, int me) { u8 sd = b.deny; i8 sg = b.sg_tgt; b.deny = 0; b.sg_tgt = (i8)me; fire1(b, H_DOWNLOSS_TRY, me); fire1(b, H_DOWNLOSS_TRY, opp(me)); bool no = b.deny; b.deny = sd; b.sg_tgt = sg; return no; }
int clear_down(B& b, int me) { if (!has_down(b, me) || down_locked(b, me)) return 0; int k = 0; for (int i = 0; i < 6; i++) if (P(b, me).stage[i] < 0) { P(b, me).stage[i] = 0; k++; } if (k) TR("    [%d] 解除能力下降 %d 项", me, k); return k; }
int reverse_down(B& b, int me) { if (!has_down(b, me) || down_locked(b, me) || up_denied(b, me)) return 0; int k = 0; for (int i = 0; i < 6; i++) if (P(b, me).stage[i] < 0) { P(b, me).stage[i] = -P(b, me).stage[i]; k++; } return k; }

// ───────── PP ─────────
int pp_sub(B& b, int t, int s, int n) { Pet& p = P(b, t); if (!p.sk[s]) return 0; int d = std::min<int>(n, p.pp[s]); p.pp[s] -= (i8)d; return d; }
int pp_sub_all(B& b, int t, int n) { int k = 0; for (int i = 0; i < 5; i++) k += pp_sub(b, t, i, n); TR("    [%d] 所有技能 PP-%d", t, n); return k; }
void pp_add(B& b, int me, int s, int n) { Pet& p = P(b, me); if (p.sk[s] && p.pp[s] < p.ppmax[s]) b.aided |= (u8)(1 << me); if (p.sk[s]) p.pp[s] = (i8)std::min<int>(p.ppmax[s], p.pp[s] + n); }
void pp_add_all(B& b, int me, int n) { for (int i = 0; i < 5; i++) pp_add(b, me, i, n); }
bool pp_zero(B& b, int, int t, int s) {
  Pet& p = P(b, t); if (!p.sk[s] || p.pp[s] <= 0) return false;
  const int keep = p.gem[s] == 121 && b.turn - b.s[t].in_turn < 2 ? std::min<int>(2, p.pp[s]) : 0;    // 活力保留宝石：每次在场前 2 回合
  p.pp[s] = (i8)keep; TR("    [%d] 技能%d PP 归零%s", t, s + 1, keep ? "（保留 2 点）" : ""); i16 e = b.ev, e2 = b.ev2; b.ev = (i16)s; b.ev2 = (i16)t; fire1(b, H_PP_ZERO, t); b.ev = (i16)s; b.ev2 = (i16)t; fire1(b, H_PP_ZERO, opp(t)); b.ev = e; b.ev2 = e2; return true;
}
int pp_zero_rand(B& b, int me, int t, int k) { int c = 0; while (k-- > 0) { int l[5], n = 0; for (int i = 0; i < 5; i++) if (P(b, t).sk[i] && P(b, t).pp[i] > 0) l[n++] = i; if (!n) break; c += pp_zero(b, me, t, l[rnd(b, n)]); } return c; }

// ───────── 持续效果 ─────────
Timed& add_fx(B& b, int side, int eid, int turns, int cnt, int fl, std::initializer_list<int> a, int key) {
  Side& s = b.s[side]; i8 who = (fl & (TF_SIDE | TF_FOE)) ? -1 : (i8)s.act; Timed* t = nullptr;
  if (b.ticked) fl &= ~TF_DELAY;                                                     // 回合数已扣减之后附加：“下回合”就是紧接着的回合
  for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == eid && s.fx[i].who == who && s.fx[i].key == key && !((s.fx[i].fl ^ fl) & TF_FOE)) { t = &s.fx[i]; break; }
  if (t) {                                                                           // 刷新：同一个回合类效果以后来的回合数为准，变短也照改（作者 2025-10-17“从10回合刷新到5回合”；2026-12-28 实战 3→2）；其余来源不同的取长。“下 n 回合”重复使用时当回合仍按已有效果生效（07 §2.2 标准 776）
    if (turns > 0 && t->turns > 0) { if ((fl & TF_DELAY) && !(t->fl & TF_DELAY)) { fl &= ~TF_DELAY; turns++; } if (!(fl & t->fl & TF_ROUND)) turns = std::max<int>(turns, t->turns); }
    if (cnt > 0 && t->cnt > 0) cnt = std::max<int>(cnt, t->cnt);                     // 次数类不叠加，取大（05 §3）
  } else if (s.nfx < 40) t = &s.fx[s.nfx++]; else { t = &s.fx[39]; b.dirty = 1; }
  *t = Timed{(i16)eid, (i16)key, (i8)std::min(turns, 127), (i8)std::min(cnt, 127), (u8)fl, who, (u8)b.acting, 0, {}};
  int i = 0; for (int x : a) if (i < 7) t->a[i++] = (i16)x;
  if (!(fl & (TF_SIDE | TF_FOE))) b.aided |= (u8)(1 << side);
  s.mask |= EFF[eid].hm; TR("    [%d] 获得效果 %d（回合 %d 次数 %d%s）", side, eid, turns, cnt, fl & TF_DELAY ? " 下回合起" : ""); return *t;
}
int old_guard(B& b, i16& used, i16& until, int keep) {
  if (b.le.kind == K_KILL) return 0;                                               // 秒杀是体力调整，不算致死伤害（opus1228100161218019337）
  const int r = until >= b.turn ? 2 : !used && !b.protect ? 1 : 0; if (!r) return 0;
  used = 1; until = std::max<i16>(until, (i16)(b.turn + b.ending)); b.le.keep = (i16)std::max(1, keep); return r;
}
bool old_guard_zero(B& b, int me, i16& used, i16& until, int keep) {
  Pet& p = P(b, me); if (b.cx.atk != opp(me) || p.hp > 0 || p.dead || used) return false;
  used = 1; until = std::max(until, b.turn); p.hp = (i16)std::max(1, keep); TR("    [%d] 对手技能结束时体力为 0：保留 %d", me, p.hp); return true;
}
bool late_use(B& b, int me) { return b.stepno == 1 && b.acting == me && b.cx.on; }
Timed& turns_fx(B& b, int me, int eid, int n, std::initializer_list<int> a, int key) {
  // 官方名词解释：回合类效果在后出手附加时，若当回合因此无法直接触发收益，则回合数+1
  constexpr u64 SAME = bit(H_DMG_PRE)|bit(H_AFTER)|bit(H_USE_END)|bit(H_ACT_END)|bit(H_BATTLE_END)|bit(H_POST)|bit(H_NEW_END)|bit(H_TURN_END);
  // 攻击技能给自己加的增伤，当次出手就用上了；属性技能给的则要等下回合
  const u64 same = SAME | (b.cx.cat != ATTR ? bit(H_UP) : 0);
  return add_fx(b, me, eid, n + (late_use(b, me) && !(EFF[eid].hm & same)), -1, TF_ROUND, a, key);
}
Timed& react_fx(B& b, int me, int eid, int n, std::initializer_list<int> a, int key) {
  // “4 回合内自身免疫受到的异常状态”后出手也能当回合触发，不延长（BWIKI“对战机制·回合类效果”2026-12 原例）；免疫能力下降同理
  const bool now = EFF[eid].hm && !(EFF[eid].hm & ~(bit(H_ST_TRY) | bit(H_DROP_TRY)));
  return add_fx(b, me, eid, n + (late_use(b, me) && !now), -1, TF_ROUND, a, key);
}
Timed& next_fx(B& b, int me, int eid, int n, std::initializer_list<int> a, int key) { return add_fx(b, me, eid, n, -1, TF_ROUND | TF_DELAY, a, key); }
Timed& bind_fx(B& b, int me, int eid, int n, std::initializer_list<int> a, int key) { return add_fx(b, me, eid, n + late_use(b, me), -1, TF_ROUND | TF_FOE, a, key); }
Timed& bind_next(B& b, int me, int eid, int n, std::initializer_list<int> a, int key) { return add_fx(b, me, eid, n, -1, TF_ROUND | TF_FOE | TF_DELAY, a, key); }
Timed& count_fx(B& b, int side, int eid, int c, std::initializer_list<int> a, int key) { return add_fx(b, side, eid, -1, c, 0, a, key); }
Timed& kill_fx(B& b, int me, int eid, std::initializer_list<int> a) {
  u8 fl = TF_ONCE;
  switch (eid) {                                                                  // 描述里带“当回合”的击败类效果是回合类效果，会被消回合清掉（cv40778673；作者 2023-10-13）
    case 579: case 669: case 672: case 698: case 823: case 826: case 910: case 1040: case 1240: case 1386: case 1436: case 1607: case 1654: case 1663: case 1797: case 1811:
    case 1218: fl |= TF_ROUND;                                                    // “未击败对手则下 n 回合先制+n”兑现前被消回合就没了（2026-12-28 实战 4 次）；“下回合先制+n”（984）有反例，不算
  }
  return add_fx(b, me, eid, -1, -1, fl, a);
}
// “使对手下 n 次使用的…失效”画在施加方身上：被封方换人后照样有效，施加方换下就没了（2026-12-28 实战 ，图标 292）。记在被封方一侧、绑定施加方
void seal_atk(B& b, int t, int n) { add_fx(b, t, BK_SEAL_ATK, -1, n, TF_FOE); }
void seal_attr(B& b, int t, int n) { add_fx(b, t, BK_SEAL_ATTR, -1, n, TF_FOE); }
void seal_any(B& b, int t, int n) { add_fx(b, t, BK_SEAL_ANY, -1, n, TF_FOE); }
int used_pct(B& b, int me, int base, int step, int max) { int s = b.cx.slot; return std::min(max, base + step * (s >= 0 && s < 5 ? P(b, me).used[s] : 0)); }
Timed& mark_fx(B& b, int side, int eid, int fl, std::initializer_list<int> a) { return add_fx(b, side, eid, -1, -1, fl | TF_MARK, a); }
Timed* find_fx(B& b, int side, int eid) { Side& s = b.s[side]; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == eid && on_field(s, s.fx[i])) return &s.fx[i]; return nullptr; }
void del_fx(B& b, int, Timed& t) { t.eid = 0; b.dirty = 1; }
void use_cnt(B& b, int side, Timed& t) { if (t.cnt > 0 && --t.cnt == 0) del_fx(b, side, t); }
int dispel(B& b, int, int tgt) {
  if (!has_round_fx(b, tgt)) return 0;
  u8 sd = b.deny; b.deny = 0; fire1(b, H_DISPEL_TRY, tgt); bool no = b.deny; b.deny = sd; if (no) { TR("    [%d] 回合类效果无法被消除", tgt); return 0; }
  int k = 0; for (int f = 0; f < 2; f++) { Side& s = b.s[f ? opp(tgt) : tgt]; for (int i = 0; i < s.nfx; i++) { Timed& t = s.fx[i]; if (round_on(s, t, f) && !(t.fl & TF_LOCK)) { del_fx(b, tgt, t); k++; } } }
  if (k) { TR("    [%d] 回合类效果被消除 %d 个", tgt, k); i16 se = b.ev; b.ev = (i16)k; fire1(b, H_DISPELLED, tgt); b.ev = se; }
  return k;
}
static void fx_tick(B& b, int me) {
  Side& s = b.s[me];
  for (int i = 0, n = s.nfx; i < n; i++) {
    Timed& t = s.fx[i]; if (!t.eid || t.turns <= 0 || !on_field(s, t)) continue;
    if (t.fl & TF_DELAY) { t.fl &= (u8)~TF_DELAY; continue; }
    if (--t.turns == 0) { if (EFF[t.eid].hm >> H_EXPIRE & 1) { b.depth++; EFF[t.eid].on(b, me, t, H_EXPIRE); b.depth--; } if (t.turns == 0) del_fx(b, me, t); }
  }
}

// ───────── 伤害 ─────────
static i32 formula(B& b, int power, bool burn) {                                    // 03 §2
  Use& c = b.cx; if (power < 0 || (!power && !(burn && c.pow_add > 0) && !(c.sk && has_eff(c.sk, 2581)))) return 0;   // 帝皇之戎第五：威力 0 也按公式打出 1～3 点（2026-12-28 实战录像）；威力 0 的攻击技能镶威力宝石后按宝石威力打（雷·寰宇涤魔打出 156）
  if (burn && has_st(b, c.atk, S_BURN)) power /= 2;                                 // 烧伤减半会被变威力覆盖（03 §3）
  if (burn) power += c.pow_add;
  int A = c.atk_val ? c.atk_val : stat_val(b, c.atk, c.cat == PHY ? ATK : SPA), ds = c.cat == PHY ? DEF : SPD;
  int v = eff_stage(b, c.def, ds); if (c.crit && v > 0) v = 0;
  int D = c.def_val ? c.def_val : std::max(1, staged(P(b, c.def).st[ds], v)); if (c.def_cut) D = std::max(1, D * (100 - std::min<int>(c.def_cut, 100)) / 100);
  i32 x = (i32)((42.0 * power * A / D / 50.0 + 2.0) * c.stab * c.eff); x = x * c.roll / 255;
  if (c.crit) { x = x * (100 - std::clamp<int>(P(b, c.def).r_crit, 0, 100)) / 100; x = x * 2; if (c.crit_dmg) x = x * (100 + c.crit_dmg) / 100; }
  return x * std::max<int>(1, c.hits) * std::max<int>(1, c.pow_x);
}
void set_power(B& b, int power) { b.cx.power = (i16)power; if (b.cx.base >= 0) { b.cx.dmg = formula(b, power, false); if (b.cx.hits > 1) TR("    威力 %d 连击 %d 次，初伤 %d", power, b.cx.hits, b.cx.dmg); else TR("    变威力 %d，初伤 %d", power, b.cx.dmg); } }
bool imm_attack(B& b) { if (b.cx.invalid) return false; if (b.cx.ign_imm) { b.cx.immune_hit = 1; return false; } b.cx.invalid = b.cx.helm = 1; return true; }
void invalid_skill(B& b) { b.cx.invalid = 1; }
static bool same_type(int sk, int pet) {                                            // 本系：技能单属性集合 ⊆ 精灵单属性集合
  const TypeDef &s = TYPE[sk], &p = TYPE[pet]; auto in = [&](int x) { return x && (x == p.a || x == p.b); }; return s.a && in(s.a) && (!s.b || in(s.b));
}
// 伤害计算用的系别：效果 55“反转战斗时属性”期间双方互换
static int battle_type(const B& b, int side) { return P(const_cast<B&>(b), b.swapty && (side_has(b, 0, MK_SWAPTYPE) || side_has(b, 1, MK_SWAPTYPE)) ? opp(side) : side).type; }
static void setup_atk(B& b) {
  Use& c = b.cx; const TypeDef& ct = TYPE[c.type]; const bool eye = (ct.a == 222 || ct.b == 222) && side_has(b, c.atk, MK_EYE);      // 混沌魔眼：己方含混沌系的技能都有本系加成
  c.stab = eye || same_type(c.type, battle_type(b, c.atk)) ? 1.5f : 1.f; c.eff = type_mul(c.type, battle_type(b, c.def)); c.roll = b.cfg.det ? 255 : (u8)(217 + rnd(b, 39));
}
static int fengxie(const Side& s) { int n = 0; for (int i = 0; i < s.n; i++) if (i != s.act && s.pet[i].sm == 1985 && alive(s.pet[i])) n = std::max<int>(n, s.pet[i].v[0]); return n; }
static void block_ign(B& b) {                                                       // 蚀砚之泪 4 滴：受击方的免疫、抵挡、转化攻击伤害都不结算（也不消耗、不触发后续）；“无法造成攻击伤害”和混元天尊的辛代受不是免疫，照常（cv40852609）
  const int d = b.cx.def; Side& s = b.s[d]; b.depth++;
  if (s.P().sm == 1061 && s.P().hp > 0) SM[1061].fn(b, d, s.P(), H_BLOCK);
  for (int i = 0, n = s.nfx; i < n; i++) { Timed& t = s.fx[i]; if ((t.eid == 4710 || t.eid == 4730 || t.eid == 5007) && !(t.fl & TF_DELAY) && on_field(s, t) && s.P().hp > 0) EFF[t.eid].on(b, d, t, H_BLOCK); }
  b.depth--; fire1(b, H_BLOCK, b.cx.atk); fire_use(b, H_BLOCK);
}
static void chain(B& b, bool extra, int rage = -1, bool gem = false) {              // 增减伤链（03 §4；12 节点 20～33）；rage=星皇之怒二段所用的技能位
  Use& c = b.cx; const int A = c.atk, D = c.def;
  bool slay = false;
  if (!extra) {                                                                    // 节点 20：坚硬（早于增伤和保底）；瞬杀特性各星级都在减伤之后直接把体力降为 0（作者 2026-09-16 起 0 星也没有红伤修正）
    if (const Pet& q = P(b, D); tr_is(q, TR_HARD) && c.ign_down != 2 && !c.combo /*连击不吃坚硬、吃强袭（rpid 311952597313，2026-08-27）*/) dmg_cut(b, TV_HARD[q.trait_lv]);
    if (const Pet& q = P(b, A); tr_is(q, TR_KILL) && tr_roll(b, q, TV_KILL[q.trait_lv])) { TR("    [%d] 特性·瞬杀", A); slay = true; }
  }
  if (!extra && P(b, A).tz) tz_hook(b, A, H_UP);
  if (const Pet& q = P(b, A); (!extra || rage >= 0) && tr_is(q, c.cat == PHY ? TR_STRONG_PHY : TR_STRONG_SPE)) dmg_up(b, TV_B[q.trait_lv]);                          // 强袭/精神早于通用增伤（12 节点 23）
  c.up = extra ? 0 : c.up0; fire_hit(b, H_UP);
  if (gem && rage >= 0 && gem_of(b, A, rage)) gem_hook(b, A, rage, H_UP);            // 二段也吃增伤宝石；本体无效时不吃（rpid 305069254625）
  if (has_st(b, A, S_XINGCI)) c.up += 30;
  if (c.up) dmg_up(b, c.up);
  if (const Pet& q = P(b, A); !extra && tr_is(q, c.cat == PHY ? TR_FLAT_PHY : TR_FLAT_SPE) && tr_roll(b, q, 10 * TV_C[q.trait_lv])) c.dmg += TV_N[q.trait_lv];
  if (has_st(b, A, S_RAGE)) c.dmg *= 2;
  if (has_st(b, A, S_CURSE_WEAK)) dmg_cut(b, 50);
  if (has_st(b, D, S_CURSE_DEATH)) dmg_up(b, 50);
  if (has_st(b, D, S_WEAK)) { static const i16 W[] = {25, 50, 100, 250, 500}; dmg_up(b, W[std::clamp<int>(P(b, D).status[S_WEAK], 1, 5) - 1]); }
  c.floor = 0; fire_hit(b, H_FLOOR); if (has_st(b, D, S_BOIL)) c.floor = std::max(c.floor, (i32)P(b, D).hpmax * (c.crit ? 50 : 30) / 100);
  TR("    增伤 %d%% → %d，保底 %d", c.up, c.dmg, c.floor);
  c.dmg = std::max(c.dmg, c.floor);
  if (extra) c.dmg = xdmg(b, A, D, c.dmg, K_ATK, c.eff);
  const auto barred = [&] { if (has_st(b, A, S_SUBMIT) || c.no_atk || c.forced) c.dmg = 0; };                 // 无法造成攻击伤害：12 节点 30，早于挡伤（31），所以反伤盔、转盾都拿不到伤害
  if (!extra) {
    const i32 pre = c.dmg; fire_hit(b, H_CUT);
    c.down = 0; const i32 cut0 = c.dmg; fire1(b, H_DOWN, D);
    if (c.ign_down == 1 && !c.blocked) c.dmg = std::max(c.dmg, cut0);                 // “无视伤害减少类效果”：受击方的非通用百分比减伤也无视，点数减伤和坚硬不在内（官方 2026-11-27 柯尔霍德；作者 opus1275290379914051592 及其回复 2026-12-03）
    fire1(b, H_DOWN, A); fire_use(b, H_DOWN); if (has_st(b, D, S_GUARD)) c.down += 80;
    if (c.down && !c.ign_down) dmg_cut(b, c.down);
    if (c.down || c.ign_down) TR("    减伤 %d%%%s → %d", c.down, c.ign_down ? "（无视）" : "", c.dmg);
    fire_hit(b, H_FLAT);
    if (const Pet& q = P(b, D); q.trait) { if (tr_is(q, TR_ABSORB) && tr_roll(b, q, 10 * TV_C[q.trait_lv])) c.dmg = std::max(0, c.dmg - TV_N[q.trait_lv]); }
    if (c.ign_down == 2 && !c.blocked) c.dmg = std::max(c.dmg, pre);                 // 通用、非通用、点数减伤全部无视（opus1196947131330461698）
    if (slay) { const u8 k = c.no_tough; kill(b, A, D); c.no_tough = k; }      // 瞬杀特性打死的仍可能被顽强、回神接住（rpid 205537063520）
    if (P(b, D).tz) tz_hook(b, D, H_CAP);
    fire_hit(b, H_CAP); barred(); if (c.ign_block) block_ign(b); else fire_hit(b, H_BLOCK);
  }
  barred(); c.dmg = std::max(0, c.dmg); i32 left = c.dmg; Side& s = b.s[D];
  const bool sh = left > 0 && has_shield(b, D); const int fz = sh ? fengxie(s) : 0;                         // 封邪之嶂：场下的莱茵哈特让队友护盾每层多承伤 10%，被无视时每层恢复护盾值的 40%（cv42367142）
  if (fz && c.ign_shield && P(b, D).hp > 0) heal(b, D, s.shield * 40 * fz / 100);
  if (sh && !c.ign_shield) { const i32 cap = s.shield * (10 + fz) / 10, k = std::min(cap, left), sh0 = s.shield; s.shield -= (i16)(k == cap ? s.shield : (k * 10 + 9 + fz) / (10 + fz)); s.sh_lost += sh0 - s.shield; left -= k; TR("    [%d] 护盾抵消 %d，剩 %d", D, k, s.shield); if (!s.shield) { b.sh_broken = 1; fire1(b, H_SHIELD_LOST, D); } }
  c.dealt = left; b.s[A].atk_dealt += left;
  if (left > 0 && P(b, D).hp <= 0 && !P(b, D).dead) { s.atk_taken += left; s.atk_who = s.act; zero_reflect(b, D, left); }   // 伤害前效果已打到 0：这一下照样算“受到的技能伤害”（圣甲·盖亚临死反伤，）
  if (left > 0) lose_hp(b, D, left, A, K_ATK); else TR("    攻击伤害 0");
}
i32 extra_hit(B& b, int me, int power, int cat, int type, bool burn, int rage, bool gem) {                         // 03 §7.1：按当前场况重算，吃增伤、不吃减伤
  if (P(b, me).hp <= 0 || P(b, opp(me)).hp <= 0) return 0;
  Use sv = b.cx; Use& c = b.cx; c = Use{}; c.sk = &SK[0]; c.atk = (i8)me; c.def = (i8)opp(me); c.slot = -1; c.cat = (u8)cat; c.type = (u8)type; c.power = (i16)power; c.hits = 1; c.extra = 1; c.hit = 1; c.on = 1;
  setup_atk(b); c.crit = !b.cfg.det && chance(b, 6); c.dmg = c.base = formula(b, power, burn); chain(b, true, rage, gem); i32 r = c.dealt; b.cx = sv; return r;
}
static bool roll_crit(B& b) {
  Use& c = b.cx; if (c.no_crit) return false; if (c.must_crit) return true;
  int r = c.crit16 * 625 + c.crit_add * 100; const Pet& q = P(b, c.atk); if (tr_is(q, TR_CRIT)) { if (!q.trait_lv) r += 625; else if (tr_roll(b, q, TV_CRIT[q.trait_lv])) return true; }   // 会心 1～5 星单独判定
  return b.cfg.det ? r >= 10000 : rnd(b, 10000) < r;
}
float acc_mul(int stage) { static const float AM[] = {.25f, .35f, .45f, .55f, .7f, .85f, 1.f, 1.5f, 2.f, 2.5f, 3.f, 3.5f, 4.f}; return AM[std::clamp(stage, -6, 6) + 6]; }
static i32 base_dmg(B& b) { Use& c = b.cx; const Pet& p = P(b, c.atk); c.base = c.dmg = formula(b, c.power, !c.combo); if (tr_is(p, TR_ELEM) && c.varied != 1 && TYPE[c.type].a == tr_arg(p) && !TYPE[c.type].b) dmg_up(b, TV_A[p.trait_lv]); return c.dmg; }
void redo_base(B& b) { if (b.cx.base >= 0) { base_dmg(b); TR("    重算初伤 %d", b.cx.dmg); } }
bool cancel_crit(B& b) {
  Use& c = b.cx; if (!c.on || !c.crit) return false;
  c.crit = 0; if (c.def0) { i8& d = P(b, c.def).stage[c.cat == PHY ? DEF : SPD]; if (!d) d = c.def0; c.def0 = 0; }
  base_dmg(b); TR("    取消致命一击 → 初伤 %d", c.dmg); return true;
}
static void do_use(B& b, int me, int slot) {
  Side& s = b.s[me]; const int o = opp(me); Pet& p = P(b, me); const SkillDef* sk = &SK[p.sk[slot]]; Use& c = b.cx;
  c = Use{}; c.sk = sk; c.atk = (i8)me; c.def = (i8)o; c.slot = (i8)slot; c.cat = sk->cat; c.type = sk->type; c.power = sk->power; c.hits = sk->hits; c.prio0 = sk->prio; c.crit16 = sk->crit16; c.hit_mul = 100; c.on = 1; c.base = -1; c.had_up = has_up(b, me); c.hp_def = P(b, o).hp;
  for (int i = 0; i < 2; i++) b.ign_up[i] = b.ign_dn[i] = b.inv_up[i] = b.inv_dn[i] = 0;
  p.sk_seen |= (u8)(1 << slot); s.acted = ++b.out_n; c.acted_first = b.first == me; s.cat = (i8)sk->cat;
  TR("  [%d] 使用技能%d #%d（%s 威力%d）", me, slot + 1, sk->id, sk->cat == PHY ? "物理" : sk->cat == SPE ? "特殊" : "属性", sk->power);
  fire_skill(b, me, sk, H_PHASE); sk = c.sk;                                        // 技能自带的 H_PHASE：可以在一切响应之前换成另一个技能（逐界苍星的“再现”），命中、致命、效果都随之改变；PP 仍扣原来的技能位
  fire_hit(b, H_PRE);
  const bool atk = c.cat != ATTR; s.cat = (i8)c.cat;                                // H_PRE 可以改 cx.cat/type/power（技能转化）
  // 技能无效
  if (slot == 4 && has_st(b, me, S_SILENCE)) c.invalid = 1;
  if (!atk && has_st(b, me, S_DAZE) && chance(b, 50)) c.invalid = 1;
  fire_hit(b, H_VALID);
  // 命中
  bool must = c.must_hit || sk->must, blind = atk && has_st(b, me, S_BLIND) && chance(b, 50);
  if (!c.invalid) {
    fire_hit(b, H_HIT);
    if (atk && tr_is(P(b, o), TR_VOID) && tr_roll(b, P(b, o), TV_VOID[P(b, o).trait_lv])) c.dodge = 1;                            // 虚无本质是闪避攻击
    if (must) { c.hit = 1; if (blind) c.no_atk = 1; }
    else {
      float r = (c.soft_hit ? 100 : sk->acc) * acc_mul(eff_stage(b, me, ACC)) * c.hit_mul / 100.f; if (atk && has_st(b, me, S_CONFUSE)) r *= .2f; if (atk && has_st(b, me, S_FLAMMABLE)) r *= .7f;
      if (tr_is(p, TR_HITRATE)) r *= (100 + TV_A[p.trait_lv]) / 100.f;
      if (tr_is(P(b, o), TR_EVADE)) r *= (100 - TV_A[P(b, o).trait_lv]) / 100.f;
      c.hit = !blind && (c.soft_hit || !c.dodge) && (b.cfg.det ? r >= 50.f : r >= 100.f || rnd(b, 10000) < (int)(r * 100));
    }
  }
  s.hit = c.hit; bool varied = false;
  if (!c.hit) TR("    %s", c.invalid ? "技能无效" : c.dodge ? "被闪避" : "未命中");
  if (atk && c.hit) {
    setup_atk(b); const i16 pw0 = c.power; fire_hit(b, H_POWER); varied = c.power != pw0; if (p.tz) tz_hook(b, me, H_POWER); if (c.hits > 1) c.combo = 1; if (c.power != pw0 || c.combo) c.varied = 1; if (c.varied) varied = true; if (c.varied == 1) c.pow_add = 0;   /* 变威力吃不到威力宝石（rpid 319383225489、320764397745），也丢单属性增伤特性（rpid 256259620721） */ c.crit = roll_crit(b); if (c.crit && tr_is(P(b, o), TR_NOCRIT) && tr_roll(b, P(b, o), TV_CRIT[P(b, o).trait_lv])) c.crit = 0;
    if (p.sm == 2176) c.crit_src += (sk->crit16 > 0) + (tr_is(p, TR_CRIT) && p.trait_lv > 0);        // 致命值≥1 的攻击技能、会心 1 星以上各算 1 个来源
    base_dmg(b);
    if (const Pet& q = P(b, o); tr_is(q, TR_BOOST) && tr_roll(b, q, 10 * TV_C[q.trait_lv])) boost(b, o, tr_arg(q), 1); else if (tr_is(q, TR_WEAKEN) && c.cat == SPE && tr_roll(b, q, 10 * TV_C[q.trait_lv])) drop(b, o, me, tr_arg(q), 1);
    if (c.crit && b.cfg.crit_res_def) { i8& d = P(b, o).stage[c.cat == PHY ? DEF : SPD]; if (d > 0) { c.def0 = d; d = 0; } }           // 暴击重置对应防御等级（03 §2.1）
    TR("    威力 %d 本系 %.1f 克制 %.3g%s → 初伤 %d", c.power, c.stab, c.eff, c.crit ? " 致命一击" : "", c.dmg);
  }
  if (atk && c.hit && has_st(b, o, S_SLEEP)) cure(b, o, bit(S_SLEEP));              // 受击解除睡眠在早期受击框（12 表节点 14），早于技能效果（17）：本次技能新附加的睡眠不会被自己解掉
  if (atk && !c.hit) { if (const Pet& q = P(b, o); tr_is(q, TR_BOOST) && tr_roll(b, q, 10 * TV_C[q.trait_lv])) boost(b, o, tr_arg(q), 1); }      // 被动提升特性：对手用了攻击技能就判定，没打中也算（rpid 243298992529）
  if (c.hit) fire_hit(b, H_ONHIT);
  if (varied && c.forced == 1) c.forced = 0, c.helm = 0;   /* 重新判定后伤害照打，也就不算“打在盔上”（实战 武道只衍化一次） */                                                       // 强制执行下变威力会重新判定伤害，不再归 0（作者 2026-10-13、10-22）；封攻击除外（rpid 257530647313，2025-03-21）
  const bool fx = c.hit && (sk->id <= STONE0 || (!c.fx_off && !c.no_atk));          // 完美技能石的特效不受“命中效果失效”影响（cv34855856）
  for (int i = 0; i < sk->ne; i++) { const EffUse& e = EU[sk->e0 + i]; const EffDef& d = EFF[e.eid]; UseFn f = fx ? d.use : d.miss;
    const bool cb = combo(e.eid); const auto vary = [&] {
      if (!fx || !atk || c.base < 0 || !(d.uhm >> H_POWER & 1) || !(cb || late_power(e.eid))) return;
      const i16 pw = c.power, ht = c.hits; const u8 vr = c.varied; c.varied = 0; b.depth++; d.uh(b, me, ARG + e.off, e.n, H_POWER); b.depth--;
      if (!c.varied && c.power == pw && c.hits == ht) { c.varied = vr; return; }
      c.varied = 1; c.pow_add = 0; c.combo |= cb; set_power(b, c.power);
    };
    if (cb) vary();                                                                 // 连击先定次数和伤害，再结算“每次攻击…”：连击途中的强化不影响这一次（rpid 291520523921）
    if (f) { b.depth++; f(b, me, ARG + e.off, e.n); b.depth--; }
    if (!cb) vary(); }
  if (gem_of(b, me, slot)) { b.depth++; gem_use(b, me, p.gem[slot], fx); b.depth--; }       // 宝石在技能效果之后（12 节点 18）
  if (atk && c.hit && !c.no_atk) {                                                 // 主动控、被动控特性：无视免控和抗性，2～3 回合（05 §6，09 §5）
    if (tr_is(p, c.cat == PHY ? TR_ST_PHY : TR_ST_SPE) && P(b, o).hp > 0 && tr_roll(b, p, 10 * TV_B[p.trait_lv])) put_st(b, o, tr_arg(p), rnd(b, 2, 3), true);
    if (const Pet& q = P(b, o); c.cat == PHY && tr_is(q, TR_PASSIVE_ST) && tr_roll(b, q, 10 * TV_B[q.trait_lv])) put_st(b, me, tr_arg(q), rnd(b, 2, 3), true);
  }
  fire_hit(b, H_DMG_PRE); if (p.tz && fx && atk) tz_hook(b, me, H_DMG_PRE);
  if (fx && slot < 5) P(b, me).used[slot] += P(b, me).used[slot] < 255;
  if (atk && c.hit) chain(b, false);
  if (const Pet& q = P(b, o); c.hit && tr_is(q, TR_THORNS) && q.hp > 0 && tr_roll(b, q, 200 + 50 * q.trait_lv)) fix_dmg(b, o, me, 60 + 10 * q.trait_lv);     // 反弹：攻击技能、属性技能都会触发（cv11125941）
  if (atk && c.hit) {
    if (tr_is(p, TR_LEECH) && c.dealt > 0) heal(b, me, c.dealt * (6 + p.trait_lv) / 100, true);   // 伤害后结算，0 体力也触发（rpid 323080475585，2026-12-13）
    if (has_st(b, o, S_FLAMMABLE) && (TYPE[c.type].a == 3 || TYPE[c.type].b == 3)) { cure(b, o, bit(S_FLAMMABLE)); put_st(b, o, S_BURN, 2); }
    if (has_st(b, me, S_LEIJIE)) true_dmg(b, me, o, c.dealt * 6 / 10);
  }
  fire_hit(b, H_AFTER);
  if (!c.no_pp && P(b, me).pp[slot] > 0 && !(gem_of(b, me, slot) == 101 && chance(b, 25))) P(b, me).pp[slot]--;                                   // 行动后扣 PP（08 §5：吸 PP 先于自然扣除）
  if (Pet& q = P(b, o); q.trait && q.hp < c.hp_def && !q.dead && !c.no_tough) {                    // 顽强、回神：对手出手流程结束时看体力，0 血也触发；攻击、附加伤害都算，秒杀技能效果除外（opus832320711590674440、opus935258334518312960、opus947280935819149312）
    if (tr_is(q, TR_REFILL) && q.hp * 8 <= q.hpmax && tr_roll(b, q, TV_LIFE[q.trait_lv])) { TR("    [%d] 特性·回神", o); heal(b, o, q.hpmax, true); }
    else if (tr_is(q, TR_TOUGH) && q.hp <= 0 && tr_roll(b, q, TV_LIFE[q.trait_lv])) { q.hp = (i16)std::min<int>(q.trait_lv >= 4 ? 2 : 1, q.hpmax); TR("    [%d] 特性·顽强", o); }
  }
  fire_hit(b, H_USE_END);
  for (int i = 0; i < 2; i++) b.ign_up[i] = b.ign_dn[i] = b.inv_up[i] = b.inv_dn[i] = 0;
  c.on = 0; gc(b);
}

// ───────── 流程 ─────────
void must_first(B& b, int me, int lv) { if (!b.must[me] || lv < b.must[me]) b.must[me] = (u8)lv; }
bool voluntary(const B& b, int me) {                                                 // cv53161127（2026-09-24）；作者 2026-10-22：“玄武的驱逐让涂蝶虚之彩全队共享”是正常机制
  if (b.phase != PH_ACTION || b.stepno != 0 || b.s[me].kind != 1 || b.s[me].switched || b.s[me].expel || b.cx.on) return false;
  for (const Side& s : b.s) for (int i = 0; i < s.n; i++) if (alive(s.pet[i]) && s.pet[i].sm == 2144) return false;
  return true;
}
bool expel(B& b, int t) { Side& s = b.s[t]; if (s.P().hp <= 0) return false; for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) { s.expel = 1; TR("    [%d] 被驱逐", t); return true; } return false; }
static void leave(B& b, int me) {
  Side& s = b.s[me]; fire1(b, H_LEAVE, me); Pet& p = s.P();
  for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid && s.fx[i].who == s.act && !(s.fx[i].fl & TF_KEEP)) del_fx(b, me, s.fx[i]);
  { Side& q = b.s[opp(me)]; for (int i = 0; i < q.nfx; i++) if (q.fx[i].eid && (q.fx[i].fl & (TF_FOE | TF_SIDE)) == TF_FOE) del_fx(b, opp(me), q.fx[i]); }   // 绑定在本精灵身上的对手效果
  memset(p.stage, 0, sizeof p.stage); memset(p.status, 0, sizeof p.status); p.stmask = 0; memset(p.w, 0, sizeof p.w); memset(p.used, 0, sizeof p.used); p.fresh = 0;
  if (p.hpmax > p.hpmax0 && p.sm != 1919 && !(p.sm == 1017 && side_has(b, me, MK_TREE))) { p.hpmax = p.hpmax0; p.hp = std::min(p.hp, p.hpmax); }  // 尤纳斯每回合涨的上限再次出场也保留（：1154→1165→1176→1187）
  s.shield = s.cover = 0; s.expel = 0; s.mirror = 0; s.prev = (i8)s.act;
}
static void enter(B& b, int me, int i) {
  Side& s = b.s[me]; s.act = (u8)i; Pet& p = s.P(); for (int k = 0; k < 4; k++) s.eq[k] = 0; s.in_turn = b.turn; p.enters++; p.fresh = 1; p.seen = 1; b.dirty = 1; gc(b); recalc(b, me);
  TR("  [%d] 出战 第%d只 #%d 体力 %d/%d", me, i + 1, p.id, p.hp, p.hpmax); fire1(b, H_ENTER, me); fire1(b, H_OPP_ENTER, opp(me)); gc(b);
}
void swap_in(B& b, int me, int i) { u8 sp = b.protect; b.protect = 1; leave(b, me); enter(b, me, i); b.protect = sp; }
static void initiative(B& b) {                                                       // 02 §1
  Side &x = b.s[0], &y = b.s[1];
  if (x.chose != y.chose) { b.first = x.chose ? 0 : 1; b.prio[0] = b.prio[1] = 0; return; }
  if (!x.chose) { b.first = (i8)opp(b.host); return; }                              // 双方都不出手：挑战方
  for (int i = 0; i < 2; i++) { b.ign_up[i] = b.ign_dn[i] = b.inv_up[i] = b.inv_dn[i] = 0; b.prio[i] = chosen(b, i)->prio; b.spd[i] = 0; b.must[i] = 0; }
  for (int k = 0; k < 2; k++) { int i = k ? opp(b.host) : b.host; fire1(b, H_PRIO, i); fire_skill(b, i, chosen(b, i), H_PRIO); if (has_st(b, i, S_OVERCLOCK)) b.prio[i]++; if (gem_of(b, i, b.s[i].arg)) gem_hook(b, i, b.s[i].arg, H_PRIO); if (P(b, i).tz) tz_hook(b, i, H_PRIO); }
  for (int i = 0; i < 2; i++) { if (has_st(b, i, S_BIND) && b.prio[i] > 0) b.prio[i] = 0; b.prio[i] = std::clamp<i16>(b.prio[i], -128, 127); }
  for (int k = 0; k < 2; k++) { int i = k ? opp(b.host) : b.host; fire1(b, H_SPEED, i); fire_skill(b, i, chosen(b, i), H_SPEED); }
  for (int i = 0; i < 2; i++) b.spd[i] += stat_val(b, i, SPEED);
  for (int k = 0; k < 2; k++) { int i = k ? opp(b.host) : b.host; fire1(b, H_FIRST, i); fire_skill(b, i, chosen(b, i), H_FIRST); }
  const int m0 = b.must[0] ? b.must[0] : 99, m1 = b.must[1] ? b.must[1] : 99;
  if (m0 != m1) b.first = m0 < m1 ? 0 : 1; else if (m0 < 99) b.first = b.host;
  else if (b.prio[0] != b.prio[1]) b.first = b.prio[0] > b.prio[1] ? 0 : 1;
  else if (b.spd[0] != b.spd[1]) b.first = b.spd[0] > b.spd[1] ? 0 : 1; else b.first = b.cfg.det ? b.host : (i8)rnd(b, 2);
  TR("  先制 %d:%d 速度 %d:%d 必先 %d:%d → [%d] 先手", b.prio[0], b.prio[1], b.spd[0], b.spd[1], b.must[0], b.must[1], b.first);
}
void vera_note(B& b, int side);                                                      // fx_b1.cpp：队友一死就记下薇尔诗拿到的“本场战斗”效果，之后消逝、复活都不收回
static bool death_point(B& b, int keep) {                                           // 06 §1；keep=同归时留 1 的一方
  bool any = false; gc(b);
  bool done[2] = {};                                                               // 房主先（01）；客方的临死反击打死了房主时，房主还要补一次
  for (int i : {(int)b.host, opp(b.host), (int)b.host}) if (P(b, i).hp <= 0 && !P(b, i).dead && !done[i]) { done[i] = true; fire1(b, H_DEATH, i); }
  if (P(b, 0).hp <= 0 && P(b, 1).hp <= 0 && !P(b, 0).dead && !P(b, 1).dead) { P(b, keep).hp = 1; TR("  同归保护：[%d] 留 1", keep); }
  for (int i = 0; i < 2; i++) { Pet& p = P(b, i); if (p.hp <= 0 && !p.dead) { p.dead = 1; b.s[i].died = 1; b.s[i].deaths++; b.s[opp(i)].killed = 1; TR("  [%d] #%d 死亡", i, p.id); vera_note(b, i); recalc(b, i); } any |= p.dead; }
  gc(b); return any;
}
static void mask_of(B& b, int me) { b.mk_lock[me] = b.mk_seal[me] = b.mk_free[me] = 0; i16 e = b.ev; b.ev = (i16)me; b.mk_slot[me] = 0; fire1(b, H_MASK, me); fire1(b, H_MASK, opp(me));
  const Pet& p = P(b, me); const i16 e2 = b.ev2; for (int i = 0; i < 5; i++) if (SKH[p.sk[i]] >> H_MASK & 1) { b.ev2 = (i16)i; fire_skill(b, me, &SK[p.sk[i]], H_MASK); } b.ev2 = e2; b.ev = e; }
bool can_pick(B& b, int me, int slot) {                                              // 在场精灵这个技能位现在能不能选（PP、锁定）
  const Pet& p = P(b, me); mask_of(b, me);
  return p.sk[slot] && (p.pp[slot] > 0 || b.mk_free[me] || (b.mk_slot[me] >> slot & 1)) && !(b.mk_seal[me] >> slot & 1);
}
static void phase_of(B& b, int me, int step) {                                      // 一方的战斗阶段（12 节点 8～38）
  b.acting = (i8)me; b.stepno = (u8)step; Side& s = b.s[me]; const int o = opp(me);
  st_dot(b, o, me);
  b.no_act = 0; fire1(b, H_PHASE, o); fire1(b, H_PHASE, me);
  if (s.chose && has_st(b, me, S_OVERCLOCK)) pp_add(b, me, s.arg, 99);
  if (s.chose && P(b, me).hp > 0) {
    if (is_ctrl(b, me)) TR("  [%d] 处于控制类异常，无法行动", me);
    else if (b.no_act) TR("  [%d] 无法行动", me);          // 选好技能之后 PP 才被清零的照常放出（0PP 强制执行，opus881360154234191936 评论 2024-01-01、opus1083042996618788880 评论 2025-06-28、2026-12-28 实战），只有写明“无法行动”的（效果 39）才拦
    else do_use(b, me, s.arg);
  }
  fire1(b, H_ACT_END, me); gc(b);
}
bool duel_mute(B& b, int me);                                                        // fx_a3.cpp
void vanish(B& b, int side, int i) {
  Pet& p = b.s[side].pet[i]; const u8 d = p.dead; if (p.hp <= 0) p.dead = 1;          // 耗尽体力后当场消逝的还没走到死亡点，也算死过
  vera_note(b, side); p.dead = d; p.gone = 1;
}
static int golden(const B& b, int side) {                                           // 还有存活精灵持有黄金万象、薇尔诗本体没有消逝：薇尔诗算 1 只存活（cv50104526）
  const Side& s = b.s[side]; int m = 0, n = 0; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == 4222) m |= s.fx[i].a[0];
  bool hold = false; for (int i = 0; i < s.n; i++) { hold |= (m >> i & 1) && alive(s.pet[i]); n += s.pet[i].sm == 2098 && s.pet[i].dead && !s.pet[i].gone; }
  return hold ? n : 0;
}
static void judge(B& b) {
  int a = n_alive(b, 0), c = n_alive(b, 1);
  if (a && c && b.turn < b.cfg.max_turn) return;
  if (a && c) {
    a += b.s[0].ghost + golden(b, 0), c += b.s[1].ghost + golden(b, 1);
    for (int k = 0; k < 2; k++) if (const Timed* t = find_fx(b, k, X_QI); t && t->a[0] == 4) {   // 珀萝“无人生还”：对方有谋死的存活精灵按阵亡计
      const Side& s = b.s[opp(k)]; int n = 0; for (int i = 0; i < s.n; i++) if (const Timed* m = alive(s.pet[i]) ? pet_mark(b, opp(k), i, X_MOUSI) : nullptr) n += m->a[0] != 0;
      (k ? a : c) -= n;
    }
  }
  b.phase = PH_END; b.winner = a == c ? 2 : a > c ? 0 : 1; TR("== 结束：%s（存活 %d:%d，第 %d 回合）", b.winner == 2 ? "平局" : b.winner ? "[1] 胜" : "[0] 胜", a, c, b.turn);
}
static bool waste(const B& b, int me, int k);
static int expel_to(B& b, int me) { const Side& s = b.s[me]; int l[6], n = 0; for (int k = 0; k < s.n; k++) if (k != s.act && alive(s.pet[k])) l[n++] = k; return n ? l[rnd(b, n)] : -1; }
static void begin_turn(B& b) {                                                      // 补位之后进入操作阶段。被驱逐的一方这时还没换：驱逐照样占掉它接下来的操作，对手补位的精灵当回合就能出招（2026-12-28 实战  四次都是这样）
  b.phase = PH_ACTION; for (int i = 0; i < 2; i++) if (b.s[i].expel && n_alive(b, i) < 2) b.s[i].expel = 0;
}
static void use_item(B& b, int me, int k) {                                         // 放弃出手；出战阶段最晚结算（12 节点 4）
  Side& s = b.s[me]; if (s.item[k]) s.item[k]--; b.acting = (i8)me; b.potion = 1;
  static const char* N[] = {"修的神奇药水", "雷诺的急救包", "龙的振奋药水", "", "普通体力药剂", "普通活力药剂"}; TR("  [%d] 使用%s，剩 %d", me, N[k], s.item[k]);
  if (k == 4) { s.pot_seen = s.pot[0]; if (s.pot_n < 250) s.pot_n++; heal(b, me, s.pot[0]); } else if (k == 5) pp_add_all(b, me, std::min<int>(s.pot[1], 98)); else if (k == 0) { cure(b, me); heal(b, me, 170); } else if (k == 1) heal(b, me, 330); else { clear_down(b, me); pp_add_all(b, me, 5); }
  b.potion = 0; b.acting = b.host; gc(b);
}
static void run_turn(B& b) {
  TR("== 第 %d 回合  [0]#%d %d/%d  [1]#%d %d/%d", b.turn, P(b, 0).id, P(b, 0).hp, P(b, 0).hpmax, P(b, 1).id, P(b, 1).hp, P(b, 1).hpmax);
  for (int i = 0; i < 2; i++) { Side& s = b.s[i]; s.chose = s.kind == 0; s.acted = s.hit = s.switched = 0; s.last_cat = s.cat; s.cat = -1; s.atk_last = s.atk_who == s.act ? s.atk_taken : 0; s.atk_taken = s.atk_dealt = s.pink_taken = s.true_taken = 0; s.fix_last = s.fix_taken; s.fix_taken = 0; s.sh_off = 0; s.pierce = 0; s.st_in = s.st_out = s.killed = s.died = 0; s.mute_def = 0; s.sh_last = s.sh_lost; s.cv_last = s.cv_lost; s.sh_lost = s.cv_lost = 0; s.P().tr_sure = 0; s.st_try = 0; s.st_carry = s.st_late; s.st_late = 0; }
  b.out_n = 0; b.stepno = 0; b.acting = b.host; b.cx.on = 0; b.first = b.host;
  b.protect = 1; const int q = b.turn == 1 ? b.host : b.cfg.det ? b.host : rnd(b, 2);   // 操作先后（手速）：随机
  for (int k = 0; k < 2; k++) { int i = k ? 1 - q : q; if (b.s[i].kind == 1) { const bool v = voluntary(b, i); if (b.s[i].expel) b.s[i].kind = 4; swap_in(b, i, b.s[i].arg); b.s[i].kind = 1; b.s[i].switched = v; } }   // 4=被驱逐：换上来之后 expel 已清，上场时点靠它认出不是主动切换（没有神印）
  for (int k = 0; k < 2; k++) { int i = k ? 1 - q : q; if (b.s[i].kind == 3) use_item(b, i, b.s[i].arg); }
  for (int i = 0; i < 2; i++) { Pet& p = P(b, i); Snap& n = b.s[i].snap; n.hp = p.hp; memcpy(n.pp, p.pp, 5); memcpy(n.stage, p.stage, 6); n.st = p.stmask; }
  for (int k = 0; k < 2; k++) { int i = k ? 1 - q : q; if (P(b, i).fresh == 1) { P(b, i).fresh = 2; b.acting = (i8)i; fire1(b, H_APPEAR, i); gc(b); } }
  b.s[0].banish = b.s[1].banish = 0;
  { const bool r0 = side_has(b, 0, 5410), r1 = side_has(b, 1, 5410); fire2(b, H_ROUND_START, r0 == r1 ? b.host : r0 ? 0 : 1); }   // 伊芙·赛博共振器：己方的回合开始效果先制+1
  initiative(b); gc(b); b.protect = 0;
  const int f = b.first, e = opp(f);
  phase_of(b, f, 0);
  if (!death_point(b, f)) { phase_of(b, e, 1); b.cx.on = 0; fire2(b, H_BATTLE_END, f); fire2(b, H_BATTLE_END2, f); death_point(b, e); }
  b.stepno = 2; b.cx.on = 0;
  fire2(b, H_POST, b.host); b.ending = 1; fire2(b, H_NEW_END, b.host);
  for (int k = 0; k < 2; k++) { int i = k ? opp(b.host) : b.host; if (!P(b, i).dead) st_tick(b, i); fx_tick(b, i); gc(b); }
  b.ticked = 1;
  fire2(b, H_TURN_END, b.host); old_regen(b, b.host); old_regen(b, opp(b.host));
  death_point(b, f);                                                                // 第 3 死亡点同归：有先手权的一方留 1（BWIKI“对战机制”页；cv34338437 只写“同样具有反同归机制”）
  b.protect = 1;
  { const int d = P(b, 0).dead == P(b, 1).dead ? b.host : P(b, 0).dead ? 0 : 1;      // 被动方优先
    const bool hush = (b.s[0].died || b.s[1].died) && (duel_mute(b, 0) || duel_mute(b, 1));   // 一方带“骑士决斗·落败”：本回合击败类、被击败类效果全部无效（作者 2026-12-02）
    auto four = [&](int hd, int hn, bool self) { for (int k = 0; k < 2; k++) { int i = k ? 1 - d : d; bool y = self ? b.s[i].died : b.s[opp(i)].died; int h = y ? hd : hn; if (h < 0) continue; if (((h == H_DEFEATED || h == H_DEFEATED2) && b.s[i].mute_def) || (y && hush)) { if (h == H_DEFEATED2 && find_fx(b, i, 4426) && P(b, i).hp <= 0) vanish(b, i, b.s[i].act); continue; } fire1(b, h, i); } gc(b); };
    four(H_DEFEATED, H_NOT_DEFEATED, true); four(H_KILL, H_NOT_KILL, false); four(H_DEFEATED2, -1, true); four(H_KILL2, -1, false); }
  for (int i = 0; i < 2; i++) { if (P(b, i).fresh == 2) P(b, i).fresh = 0; for (int k = 0; k < b.s[i].nfx; k++) if (b.s[i].fx[k].fl & TF_ONCE) del_fx(b, i, b.s[i].fx[k]); }
  gc(b); b.ticked = b.ending = 0;
  b.protect = 0; judge(b); if (b.phase == PH_END) return;
  b.turn++;
  for (int i = 0; i < 2; i++) if (P(b, i).dead) b.s[opp(i)].banish = 0;                // 启灵元神阵亡：禁止上场的名单当即作废（ 第 18 次结算起名单就空了， 同）
  if (P(b, 0).dead || P(b, 1).dead) b.phase = PH_REPLACE;
  else begin_turn(b);
}
void legal(B& b, int me, u8* m) {
  memset(m, 0, N_ACT); Side& s = b.s[me]; if (b.phase == PH_END) return;
  if (b.phase == PH_REPLACE) { if (s.P().dead) { for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i])) m[A_SWITCH + i] = 1; } else m[A_PASS] = 1; return; }
  if (s.expel) { m[A_PASS] = 1; return; }                                            // 被驱逐：这个操作阶段强制换人，换谁是随机的，没有可选
  mask_of(b, me);
  bool any = false; const Pet& p = s.P();
  for (int i = 0; i < 5; i++) if (p.sk[i] && (p.pp[i] > 0 || b.mk_free[me] || (b.mk_slot[me] >> i & 1)) && !(b.mk_seal[me] >> i & 1)) m[i] = 1, any = true;
  if (!b.mk_lock[me] && !(p.stmask & (bit(S_PALSY) | bit(S_STAGNATE)))) for (int i = 0; i < s.n; i++) if (i != s.act && alive(s.pet[i]) && !(s.banish >> i & 1)) m[A_SWITCH + i] = 1;
  if (!any || b.cfg.allow_pass) m[A_PASS] = 1;
  for (int k = 0; k < 3; k++) if (s.item[k] && !waste(b, me, k)) m[A_ITEM + k] = 1;
  if (s.item[4]) m[A_HP] = 1;
  if (s.item[5]) m[A_PP] = 1;                                                        // 瘫痪、凝滞只禁止切换，照样能用药（2026-12-28 实战 3 次：、、；推翻 cv34339526 的“不能嗑药”）
  if (b.cfg.flee && b.turn > b.cfg.flee) m[A_FLEE] = 1;
}
void step_unchecked(B& b, int a0, int a1) {
  const int a[2] = {a0, a1}; b.steps++;
  if (b.phase == PH_REPLACE) { for (int k = 0; k < 2; k++) { int i = k ? opp(b.host) : b.host; if (a[i] != A_PASS) swap_in(b, i, a[i] - A_SWITCH); } begin_turn(b); return; }
  if (a0 == A_FLEE || a1 == A_FLEE) {                                               // 撤退：己方判负；同时撤退时先提交的一方负
    const int l = a0 != A_FLEE ? 1 : a1 != A_FLEE ? 0 : b.cfg.det ? b.host : rnd(b, 2); b.phase = PH_END; b.winner = (i8)(1 - l); TR("== 结束：[%d] 撤退，[%d] 胜（第 %d 回合）", l, 1 - l, b.turn); return; }
  for (int i = 0; i < 2; i++) { Side& s = b.s[i]; if (a[i] < A_SWITCH) { s.kind = 0; s.arg = (i8)a[i]; } else if (a[i] < A_PASS) { s.kind = 1; s.arg = (i8)(a[i] - A_SWITCH); } else if (a[i] >= A_ITEM) { s.kind = 3; s.arg = (i8)(a[i] - A_ITEM); } else { s.kind = 2; s.arg = 0; } }
  for (int i = 0; i < 2; i++) if (Side& s = b.s[i]; s.expel) { const int k = s.kind == 1 ? s.arg : expel_to(b, i); if (k >= 0) { s.kind = 1; s.arg = (i8)k; } else s.expel = 0; }   // 回放、接入时知道换成了谁，可以直接给换人动作
  run_turn(b);
}
bool can(const B& b, int me, const u8* m, int a) {                                   // 掩码之外还接受：给被驱逐的一方指定换上谁、不划算的巅峰药剂
  if (a < 0 || a >= N_ACT) return false;
  if (b.phase == PH_ACTION && a >= A_ITEM && a < A_ITEM + 3 && b.s[me].item[a - A_ITEM] && !b.s[me].expel) return true;   // 浪费的巅峰药剂只是不给选，真有人喝了照样推演
  return m[a] || (b.phase == PH_ACTION && b.s[me].expel && a >= A_SWITCH && a < A_SWITCH + b.s[me].n && a - A_SWITCH != b.s[me].act && alive(b.s[me].pet[a - A_SWITCH]));
}
bool step(B& b, int a0, int a1) {
  if (b.phase == PH_END) return false;
  u8 m[N_ACT]; const int a[2] = {a0, a1};
  for (int i = 0; i < 2; i++) { legal(b, i, m); if (!can(b, i, m, a[i])) return false; }
  step_unchecked(b, a0, a1); return true;
}
static void stock(B& b, Side& s) {                                                  // 普通药剂：2026-12-28 实战里对手用过 +150/200/250/300 体力和 +5/10/20 PP 的；游戏里几乎不限量。普通血药一般就是 +250 的，+300 的至尊体力药剂是稀有品，很少有人喝
  for (int k = 0; k < 3; k++) s.item[k] = b.cfg.items;
  s.pot[0] = 250; s.pot[1] = 20; s.item[4] = s.item[5] = b.cfg.items && b.cfg.pots ? 99 : 0;
  if (!b.cfg.items || b.cfg.pots != 2) return;
  const int r = rnd(b, 100), q = rnd(b, 100);
  s.pot[0] = r < 3 ? 150 : r < 8 ? 200 : r < 98 ? 250 : 300; if (r % 10 == 9) s.item[4] = 0; else if (r % 10 == 8) s.item[4] = (u8)(1 + rnd(b, 5));      // 一成的人没带，一成的人只剩几瓶
  s.pot[1] = q < 5 ? 5 : q < 15 ? 10 : 20; if (q % 20 == 19) s.item[5] = 0;
}
// 同样花一个回合，普通药剂的作用一点不少于这瓶巅峰药剂：不让选。都是普通药剂不吃亏的情况，不影响最优打法
static bool waste(const B& b, int me, int k) {
  const Side& s = b.s[me]; const Pet& p = s.P(); const int miss = std::max(0, p.hpmax - p.hp), hp = s.item[4] ? s.pot[0] : 0;
  if (k == 2) { for (int i = 0; i < 6; i++) if (p.stage[i] < 0) return false; if (s.item[5] && s.pot[1] >= 5) return true; for (int i = 0; i < 5; i++) if (p.sk[i] && p.pp[i] < p.ppmax[i]) return false; return hp > 0 || s.item[5]; }
  if (k == 0 && p.stmask & ~bit(S_RESIST)) return false;
  return hp >= std::min(miss, k == 0 ? 170 : 330) && (hp || s.item[5]);
}
void default_cfg(Cfg& c) { c = Cfg{}; c.max_turn = 49; c.crit_res_def = 1; c.st_min = 2; c.st_max = 3; c.items = 5; c.pots = 0; c.flee = 10; }
int pet_index(i32 id) { for (int i = 0; i < N_PET; i++) if (PD[i].id == id) return i; return 0; }            // 未收录的精灵 → 0 号占位精灵
static const struct SkIx { std::pair<i32, i32> v[data::NSKILL]; SkIx() { for (int i = 0; i < N_SKILL; i++) v[i] = {SK[i].id, i}; std::sort(v + 1, v + N_SKILL); } } SKIX;      // 技能有两千多个，开局时要查 60 次：排好序二分
int skill_index(i32 id) { const auto* e = SKIX.v + N_SKILL; const auto* p = std::lower_bound(SKIX.v + 1, e, std::pair<i32, i32>{id, 0}); return p != e && p->first == id ? p->second : 0; }
void set_pet(Pet& p, const Spec& s) {                                                // stat[0]<=0 用默认面板；sk 全 0 用默认配招
  p = Pet{}; int ix = pet_index(s.pet); const PetDef& d = PD[ix]; p.def = (i16)ix; p.id = s.pet; p.type = p.type0 = d.type; const bool av = (s.adv & 1) && d.sm_adv && SM[d.sm_adv].fn; p.sm = s.adv & 2 ? 0 : av ? d.sm_adv : d.sm; p.tag = av; const i16* ps = av && d.stat_adv[0] ? d.stat_adv : d.stat; const i16* pk = av && d.sk_adv[0] ? d.sk_adv : d.sk;
  bool ds = s.stat[0] > 0, dk = false; for (int k : s.sk) dk |= k != 0;
  p.hpmax0 = p.hpmax = p.hp = (i16)(ds ? s.stat[0] : ps[0]); for (int i = 0; i < 5; i++) p.st[i] = (i16)(ds ? s.stat[i + 1] : ps[i + 1]);
  for (int i = 0; i < 5; i++) { p.sk[i] = dk ? (i16)skill_index(s.sk[i]) : pk[i]; p.pp[i] = p.ppmax[i] = p.sk[i] ? SK[p.sk[i]].pp : 0; }
  auto c = [](int v) { return (i8)std::clamp(v, 0, 100); }; p.r_crit = c(s.r_crit); p.r_fix = p.r_fix0 = c(s.r_fix); p.r_pct = p.r_pct0 = c(s.r_pct); p.r_ctl = c(s.r_ctl); p.r_weak = c(s.r_weak); p.r_all = c(s.r_all); p.trait = (i16)((s.trait & 255) < TR_N ? s.trait : 0); p.trait_lv = (i16)std::clamp(s.trait_lv, 0, 5);
  for (int i = 0; i < 6; i++) { p.rs_id[i] = (i8)std::clamp(s.rs[i] & 255, 0, N_STATUS - 1); p.rs_v[i] = c(s.rs[i] >> 8); }
  for (int i = 0; i < 5; i++) p.gem[i] = (u8)std::clamp(s.gem[i], 0, 127);
  { const int z = (s.tz & 0xffff) - 400; p.tz = (u8)(z > 0 && z <= 10 ? z : 0); p.tz_st = (u8)std::clamp(s.tz >> 16, 0, N_STATUS - 1); }
}
void battle_begin(B& b, const Spec* t0, int n0, const Spec* t1, int n1, int host) {   // 保留 b.rng 与 b.cfg
  skill_hooks_init();
  u64 r = b.rng; Cfg c = b.cfg; memset(&b, 0, sizeof b); b.rng = r; b.cfg = c; b.host = (i8)host; b.first = (i8)host; b.acting = (i8)host; b.winner = -1; b.turn = 1; b.phase = PH_ACTION; b.protect = 1; b.cx.base = -1; b.sh_merge = -1;
  const Spec* t[2] = {t0, t1}; const int n[2] = {n0, n1};
  for (int i = 0; i < 2; i++) { Side& s = b.s[i]; s.n = (u8)n[i]; s.cat = s.last_cat = s.prev = -1; for (int k = 0; k < 6; k++) { if (k < n[i]) set_pet(s.pet[k], t[i][k]); else { s.pet[k] = Pet{}; s.pet[k].def = -1; s.pet[k].dead = 1; } } const auto eid = [](int x) { return (i16)(x > 0 && x < NEQ ? x : 0); }; s.suit = eid(t[i][0].suit); s.title = eid(t[i][0].title); s.kings = (u8)std::clamp(t[i][0].kings, 0, 13); stock(b, s); equip_begin(b, i); recalc(b, i); }
  fire2(b, H_GAME_START, host);
  for (int k = 0; k < 2; k++) { const int i = k ? 1 - host : host; for (int j = 0; j < b.s[i].n; j++) for (i16 q : b.s[i].pet[j].sk) if (SKH[q] >> H_GAME_START & 1) { b.ev2 = (i16)j; fire_skill(b, i, &SK[q], H_GAME_START); } }   // 技能自带的“战斗开始时”：携带者可在场下，b.ev2=它的下标
  b.ev2 = 0; b.dirty = 1; gc(b); for (int k = 0; k < 2; k++) { int i = k ? 1 - host : host; b.acting = (i8)i; enter(b, i, 0); } b.protect = 0; gc(b);
}
}  // namespace seer
