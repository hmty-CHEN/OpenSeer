// 第4批 B：觉醒形态专属技能效果与魂印——镇世·乔特鲁德、圣光格劳瑞、乔列尼德、冰魄·柯尔德、枫眠。
// 自定义编号 4900～4999。近似和未做到的内容见 docs/近似/b4.md。
#include "seer.h"
namespace seer {
namespace {
enum : int {
  X_RSV0 = 4900,        // 空号（原用于放开 PP 限制，现由 H_MASK 的 mk_slot 实现）
  X_IMM_DMG,            // 4901 免疫下次对手攻击的伤害并附加等量真实伤害
  X_DRAGONIZE,          // 4902 下 n 次使用攻击技能时将对手系别变为龙系
  X_WAS_DRAGON,         // 4903 被改为龙系的精灵（a0=原系别），下场恢复
  X_PRIO_SK,            // 4904 下 n 次技能先制 +a0（a1=获得时回合）
  X_CUT_TURN,           // 4905 当回合受到的攻击伤害减少 a0%
  X_JUDGE_ATTR,         // 4906 2552：下次属性技能消耗荣光之裁造成属性直接伤害
  X_SEAL_2551,          // 4907 对方下只精灵属性技能命中效果失效（a0=神圣之霆层数 a1=主人下标 a2=已绑定）
  X_USED_2553,          // 4908 天冕奉世每场限 1 次
  X_RSV2,               // 空号
  X_RSV1,               // 空号（原用于记录固定伤害，现由 Side.fix_last 提供）
  X_IMM_ATK,            // 4911 回合类：免疫对手的攻击
  X_PPDOWN_ENTER,       // 4912 对方下只精灵出战时所有技能 PP -a0
};
// 别的文件里的编号（按编号读写）
constexpr int X_RONGGUANG = 4440 /*fx_a2：荣光之裁*/, X_HUANGGU = 4443 /*fx_a2：荒古之慑*/, X_SUSHUANG = 4447 /*fx_a2：肃霜之禁*/,
  X_LOCK = 4500 /*fx_b2：蚩庸之锁*/, X_WATER = 5201 /*fx_d1：永恒之水*/, X_ROOT = 5204 /*fx_d1：秽黯之根*/;

int tix(int official) { for (int i = 1; i < N_TYPE; i++) if (TYPE[i].id == official) return i; return 0; }
constexpr int TY_DRAGON = 15, TY_GOD_ELEC = 80;
// “处于异常状态”：荣光之裁的持有者视为不处于异常状态
bool st_seen(B& b, int side) { return any_st(b, side) && !find_fx(b, side, X_RONGGUANG); }
bool skill_has(int sk, int eid) { for (int i = 0; i < SK[sk].ne; i++) if (EU[SK[sk].e0 + i].eid == eid) return true; return false; }
bool is_king(const Pet& p) { return p.def >= 0 && king_def(p.def); }
}  // namespace
// 精灵王：拥有效果 760 的技能（机制解析 cv51772254 的口径；同文点名的例外“非凡·欧德内里”算、“堕魂·格特鲁德”不算，都没收录）
bool king_def(int def) { for (int i = 0; i < 5; i++) for (int k : {PD[def].sk[i], PD[def].sk_adv[i]}) if (k && skill_has(k, 760)) return true; return false; }

// ═════════════════ 镇世·乔特鲁德 ═════════════════
// 魂印 2028（fx_adv）：p.v[1]=金祖之龍已阵亡，p.v[2]=玄源之㡣已阵亡
static bool ancestor_dead(B& b, int me, int k) { return P(b, me).sm == 2028 && P(b, me).v[k]; }
FX_WHILE(2358, H_MASK, H_PRE) {
  if (!ancestor_dead(b, me, 2)) return;
  if (h == H_MASK) b.mk_slot[me] |= (u8)(1 << b.ev2); else if (b.cx.atk == me) b.ign_up[opp(me)] = 63;
}
FX_WHILE(2359, H_MASK, H_PRE) {
  if (!ancestor_dead(b, me, 1)) return;
  if (h == H_MASK) b.mk_slot[me] |= (u8)(1 << b.ev2); else if (b.cx.atk == me) b.cx.ign_imm = 1;
}
FX_USE(1371) { if (!full_hp(b, me)) drain_pct(b, me, 1, a[0]); }
FX_USE(2361) { if (steal_up(b, me, opp(me))) inflict(b, me, me, a[0]); }
FX_USE(831) { pct_dmg(b, me, opp(me), frac(b, me, a[0], 100)); }
FX_USE(2360) {
  const int o = opp(me);
  int k = clear_up(b, me, me) + clear_up(b, me, o) + clear_down(b, me) + clear_down(b, o);
  for (int i : {me, o}) {
    if (b.s[i].shield > 0) { clear_shield(b, i); k++; }
    if (has_cover(b, i)) { clear_cover(b, i); k++; }
  }
  if (k) { pct_max(b, me, o, a[0], 100); count_fx(b, me, X_IMM_DMG, 1); }
}
FX_ON(4901, H_BLOCK) { if (foe_atk(b, me) && b.cx.dmg > 0) { const int v = b.cx.dmg; block_dmg(b); use_cnt(b, me, t); if (Timed* q = find_fx(b, me, 816)) use_cnt(b, me, *q);   /* 与 816 同时消耗（cv43726667） */ true_dmg(b, me, opp(me), v); } }
FX_MISS(2365) { if (b.cx.invalid || b.cx.dodge) count_fx(b, me, X_DRAGONIZE, 2); }   // 技能无效（被闪避也计为无效）
NOOP(2365)                                                                                                  // 技能生效时没有任何效果
FX_ON(4902, H_PRE) {
  if (!my_atk(b, me)) return;
  const int o = opp(me); Pet& q = P(b, o); const int ty = tix(TY_DRAGON);
  if (q.hp > 0 && ty && q.type != ty) {
    if (!find_fx(b, o, X_WAS_DRAGON)) add_fx(b, o, X_WAS_DRAGON, -1, -1, TF_LOCK, {q.type});
    q.type = (u8)ty;                                                     // 内核没有改系别操作，直接写
  }
  use_cnt(b, me, t);
}
FX_ON(4903, H_LEAVE) { P(b, me).type = (u8)t.a[0]; }
FX_USE(1665) { boost_all(b, me, chance(b, a[1] * n_dead(b, me, true)) ? a[0] * 2 : a[0]); }
FX_USE(1932) { react_fx(b, me, 1932, a[0], {a[1]}); }
FX_ON(1932, H_ST_TRY) { if (b.st.id != t.a[0]) b.st.reflect = 1; }
FX_WHILE(2222, H_UP) { if (b.cx.atk == me && fx_ok(b) && full_hp(b, opp(me))) b.cx.up += a[0]; }
FX_USE(964) { kill_fx(b, me, 964); }
FX_ON(964, H_NOT_KILL) { for (int i = 0; i < 6; i++) { const int v = P(b, me).stage[i]; if (v > 0) boost(b, me, i, v); } }

// ═════════════════ 圣光格劳瑞 ═════════════════
// 魂印 2121（fx_a2）：p.v[0]=神圣之霆层数，p.v[2]=下场保留的 6 层
FX_USE(994) { if (clear_up(b, me, opp(me))) count_fx(b, me, X_PRIO_SK, a[0], {a[1], b.turn}); }
FX_ON(4904, H_PRIO, H_USE_END) {
  if (h == H_PRIO) b.prio[me] += t.a[0];
  else if (b.cx.atk == me && b.turn > t.a[1]) use_cnt(b, me, t);        // 获得它的这次技能不算“下 1 次”
}
FX_USE(2549) {
  if (acted_first(b, me) && inflict(b, me, opp(me), a[1], a[0]) != INF_OK) add_fx(b, me, X_CUT_TURN, 1, -1, 0, {a[2]});
}
FX_ON(4905, H_DOWN) { if (foe_atk(b, me)) b.cx.down += t.a[0]; }
FX_USE(2550) {
  const int o = opp(me); if (P(b, o).hp <= 0) return;
  Timed* t = find_fx(b, o, X_RONGGUANG);
  const int k = (t ? t->a[0] : 0) + a[0];
  if (t) t->a[0] = (i16)std::min(3, k); else mark_fx(b, o, X_RONGGUANG, TF_KEEP, {std::min(3, k)});
  if (k > 3) next_fx(b, me, 58, a[1]);                                   // 58（fx_common）：下 n 回合攻击必定致命一击
}
// “尽可能获得专属特性首个提及的标记”：按各觉醒魂印的存储位置写满
static void give_mark(B& b, int me, int i) {
  Pet& p = b.s[me].pet[i];
  auto layers = [&](int eid, std::initializer_list<int> a) { mark_at(b, me, i, eid, TF_KEEP, a); };     // 挂在该精灵名下的层数标记
  switch (p.sm) {
    case 2005: p.v[0] = 5; break;                                        // 逆命之威
    case 2121: p.v[0] = p.v[2] = 6; break;                               // 神圣之霆
    case 1971: case 1825: p.v[0] = 3; break;                             // 寂杀之魄、灵茉之芯
    case 1985: p.v[0] = 4; break;                                        // 封邪之嶂
    case 2051: p.v[0] = 5; break;                                        // 旧日之晷
    case 2150: p.v[0] = 4; break;                                        // 弥沦之镜
    case 2028: p.v[1] = 1; break;                                        // 金祖之龍以阵亡状态回归
    case 2072: p.v[0] = 1; break;                                        // 宁界之律 5 道：出战时发放
    case 2093: p.v[0] = 3; break;                                        // 九劫之痕
    case 1834: layers(X_ROOT, {5}); break;                               // 秽黯之根
    case 1932: layers(X_WATER, {8, 1}); break;                           // 永恒之水：满 8 道后下场保留
    case 1878: mark_at(b, me, i, X_LOCK, TF_KEEP).cnt = 3; break;        // 蚩庸之锁：会给自己挂 3 层，此时在场下，带着上场
    default: break;                                                      // 暴乱·格劳瑞、万霆雷伊、盖亚：机制解析（2026-07-24）之后才有的魂印，没有资料，不给
  }
}
FX_USE(2553) {
  Side& s = b.s[me]; const int self = s.act;
  for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == X_USED_2553 && s.fx[i].key == self) return;
  add_fx(b, me, X_USED_2553, -1, -1, TF_SIDE | TF_MARK | TF_LOCK, {}, self);
  int kings = 1;                                                         // “未加入战斗”指选人背包 12 只里没出战的另外 6 只（cv51772254）；没给背包信息时退回按 6 只里没出过场的算
  if (s.kings) kings += s.kings - 1; else for (int i = 0; i < s.n; i++) if (i != self && alive(s.pet[i]) && !s.pet[i].enters && is_king(s.pet[i])) kings++;
  Pet& p = P(b, me);
  if (kings > 5) cost_hp(b, me, p.hp);                                   // 消耗至 1 点
  else lose_hp(b, me, p.hp, me, K_COST);                                 // 消耗 100% 体力
  seal_any(b, opp(me), 1);
  for (int i = 0; i < s.n; i++) {
    Pet& q = s.pet[i]; if (i == self || !alive(q) || q.hp <= 0 || !is_king(q)) continue;
    heal_bench(b, me, i, q.hpmax); for (int k = 0; k < 5; k++) q.pp[k] = q.ppmax[k];   // 场下回 PP 没有公共操作
  }
  if (kings >= 5) for (int i = 0; i < s.n; i++) if (alive(s.pet[i]) && is_king(s.pet[i])) give_mark(b, me, i);
}
FX_USE(2548) {
  const int o = opp(me);
  const int def = panel_val(b, o, DEF) + panel_val(b, o, SPD);
  int k = cure(b, me); k += cure(b, o);
  if (k) true_dmg(b, me, o, def * a[0] / 100);
  if (!st_seen(b, o)) drain_fix(b, me, def * a[1] / 100);               // 解除之后再判断，两段可以同时触发（官方 2026-08-28 修复）
}
FX_USE(2552) { kill_fx(b, me, 2552, {a[0]}); }
FX_ON(2552, H_NOT_KILL) { count_fx(b, me, X_JUDGE_ATTR, 1, {t.a[0]}); }
FX_ON(4906, H_DMG_PRE) {
  if (b.cx.atk != me || b.cx.cat != ATTR) return;
  const int o = opp(me), pct = t.a[0]; use_cnt(b, me, t);
  Timed* m = find_fx(b, o, X_RONGGUANG);
  if (!b.cx.hit || !m || m->a[0] <= 0 || P(b, o).hp <= 0) return;
  if (--m->a[0] <= 0) del_fx(b, o, *m);
  typed_dmg(b, me, o, panel_val(b, me, SPEED) * pct / 100, tix(TY_GOD_ELEC));
}
FX_USE(2551) { kill_fx(b, me, 2551); }
FX_ON(2551, H_KILL) {
  Pet& p = P(b, me); int layers = 0;
  if (p.sm == 2121) { p.v[0] = (i16)std::min(6, p.v[0] + 1 + p.v[1]); if (p.v[0] >= 6) p.v[2] = 6; layers = p.v[0]; }      // 麻痹触发成功过则每次多得 1 道（术语表“神圣之霆”；作者 2026-07-24 承认只给 1 层是漏判）
  add_fx(b, me, X_SEAL_2551, -1, -1, TF_SIDE | TF_LOCK, {layers, b.s[me].act, 0});
}
FX_ON(4907, H_VALID, H_OPP_ENTER) {
  if (h == H_OPP_ENTER) { if (t.a[2]) del_fx(b, me, t); else t.a[2] = 1; return; }
  if (!t.a[2]) return;
  const Pet& g = b.s[me].pet[t.a[1]];
  if (g.v[0] < t.a[0] || (b.s[me].act != t.a[1] && g.v[2] < t.a[0])) { del_fx(b, me, t); return; }   // 神圣之霆减少（含下场丢失）
  if (b.cx.atk == opp(me) && b.cx.cat == ATTR) b.cx.fx_off = 1;
}

// ═════════════════ 乔列尼德 ═════════════════
// 魂印 2005（fx_a2）：p.v[0]=逆命之威层数，p.w[5]=附加荒古之慑层数加成
FX_USE(2329) {
  const int o = opp(me); Pet& p = P(b, me); const Pet& q = P(b, o);
  int before = 0, after = 0;
  for (int i = 0; i < 6; i++) {
    before += p.stage[i];
    const int d = q.stage[i] - p.stage[i];
    if (d > 0) boost(b, me, i, d); else if (d < 0) p.stage[i] = q.stage[i];   // 复制到的下降无视自身免弱，直接写
    after += p.stage[i];
  }
  if (p.sm != 2005) return;
  if (after > before) { if (p.v[0] < 5) p.v[0]++; return; }
  if (p.v[0] <= 0 || q.hp <= 0) return;
  const int k = p.v[0] + p.w[5];
  Timed* t = find_fx(b, o, X_HUANGGU);
  if (t) t->a[0] = (i16)std::min(5, t->a[0] + k); else mark_fx(b, o, X_HUANGGU, 0, {std::min(5, k)});
}
FX_USE(2332) { if (cure(b, me)) bind_next(b, me, BK_NO_SWITCH, a[0], {}, 2332); }
FX_USE(2330) { const i32 v = b.s[0].fix_last + b.s[1].fix_last; if (v > 0) pct_dmg(b, me, opp(me), v * a[0] / 100); }   // 上回合双方实际受到的固定伤害之和
FX_USE(1234) { if (dispel(b, me, opp(me))) drop_all(b, me, opp(me), a[0]); }
FX_WHILE(1930, H_POWER) {
  if (b.cx.atk != me) return;
  if (b.prio[me] < 0) { b.cx.power = 0; return; }                          // 实际先制为负打不出伤害（rpid 309862702961，2026-08-11）
  const int lv = b.prio[me];
  b.cx.varied = 1; b.cx.hits = (i16)std::min<int>(a[2], std::max<int>(1, b.cx.hits) + lv / std::max<int>(1, a[0]) * a[1]);
}
FX_WHILE(2337, H_AFTER) {
  if (b.cx.atk != me || !fx_ok(b) || b.cx.dealt <= a[0]) return;
  rand_st(b, me, a[1], 100, ST_RAND_NL);
}
FX_WHILE(2331, H_PRE) { if (b.cx.atk == me) b.cx.ign_imm = 1; }
FX_USE(2331) { if (b.cx.immune_hit) dispel(b, me, opp(me)); }           // “无视成功”=对手确有攻击免疫被穿透
FX_USE(1837) { if (inflict(b, me, opp(me), a[1], a[0]) != INF_OK) drop_all(b, me, me, a[2]); }
FX_USE(2334) { if (b.cx.crit) next_fx(b, me, X_IMM_ATK, a[0]); }
FX_ON(4911, H_VALID) { if (foe_atk(b, me) && !b.cx.invalid) imm_attack(b); }
FX_USE(2333) { kill_fx(b, me, 2333, {a[0], a[1]}); }
FX_ON(2333, H_KILL, H_NOT_KILL) {
  Pet& p = P(b, me);
  if (h == H_NOT_KILL) { heal(b, me, (p.hpmax - p.hp) * t.a[1] / 100); return; }
  if (const Timed* m = find_fx(b, opp(me), X_HUANGGU)) add_hpmax(b, me, t.a[0] * m->a[0]);
  heal(b, me, p.hpmax);
}

// ═════════════════ 冰魄·柯尔德 ═════════════════
// 魂印 1971（fx_a2）：p.v[0]=寂杀之魄
FX_WHILE(747, H_PRIO) { if (has_down(b, me)) b.prio[me] += a[0]; }
FX_WHILE(2268, H_POWER) {
  if (b.cx.atk != me) return;
  const Timed* t = find_fx(b, opp(me), X_SUSHUANG);
  int k = a[0] + (t ? t->a[0] / std::max<int>(1, a[1]) * a[2] : 0);
  // 1874“将能力下降视为提升”只影响伤害计算，不算处于能力提升状态（rpid 292517434081，2026-03-09）
  if (has_up(b, me)) k *= 2;
  b.cx.varied = 1; b.cx.hits = (i16)k;                                   // 1 威力连击 90～260 次：每一击的“+2”都乘次数（cv46281052，2026-02-27；实战  五次真实伤害都比折成威力算的高三成到一倍）
}
FX_WHILE(2143, H_SPEED) { if (b.prio[me] < 0) b.prio[me] = 0; }
FX_USE(2266) {
  const int o = opp(me), v = panel_val(b, me, ATK) * a[0] / 100; if (P(b, o).hp <= 0 || v <= 0) return;
  if (Timed* t = find_fx(b, o, X_SUSHUANG)) t->a[0] = (i16)std::min(200, t->a[0] + v);
  else add_fx(b, o, X_SUSHUANG, -1, -1, TF_SIDE, {std::min(200, v)});
}
FX_USE(914) { if (has_st(b, opp(me), a[0])) react_fx(b, me, 914, a[1], {a[2]}); }
FX_ON(914, H_VALID) { if (b.cx.atk == opp(me) && !b.cx.invalid && chance(b, t.a[0])) invalid_skill(b); }
FX_WHILE(2265, H_SPEED, H_PRE) {
  if ((h == H_PRE && b.cx.atk != me) || P(b, me).sm != 1971) return;
  const int v = P(b, me).v[0];
  if (h == H_SPEED) { if (v >= 1) b.ign_dn[me] = 63; return; }                         // 无视自身能力下降含速度（官方 2025-06-20 修复）
  if (v >= 1) b.ign_dn[me] = 63;
  if (v >= 2) b.cx.ign_shield = 1;
  if (v >= 3) b.cx.ign_cap = 1;
}

// ═════════════════ 枫眠 ═════════════════
// 魂印 1730。p.w[0]=当回合攻击必定致命一击
SOULMARK(1730, hooks({H_ROUND_START, H_POWER, H_BATTLE_END}), sm_1730, 0, hooks({H_BATTLE_END})) {
  const int o = opp(me);
  switch (h) {
    case H_ROUND_START:
      p.w[0] = !has_up(b, o);
      if (!p.w[0] && !(clear_up(b, me, o) && inflict(b, me, o, S_BURN) == INF_OK)) dispel(b, me, o);
      break;
    case H_POWER: if (my_atk(b, me) && p.w[0]) b.cx.must_crit = 1; break;
    case H_BATTLE_END: if (st_seen(b, me) || st_seen(b, o)) { pp_sub_all(b, o, 2); heal(b, me, 300); } break;
  }
}
FX_USE(1731) { turns_fx(b, me, 1731, a[0], {a[1], a[2]}); }             // 普通回合类，可被消除：2026-12-28 实战里重返初识、璨星断刃各消掉一次，图标 557 当即消失，之后不再结算。节点表 05[9] 的“非回合类”说的是这份伤害
FX_ON(1731, H_POST) {
  const int o = opp(me);
  if (!(st_seen(b, me) || st_seen(b, o) || has_down(b, me) || has_down(b, o))) return;
  fix_dmg(b, me, o, t.a[0]); pp_sub_all(b, o, t.a[1]);
}
FX_WHILE(2025, H_PRIO) { if (!st_seen(b, me)) b.prio[me] += 1; }
FX_USE(2026) { if (!st_seen(b, opp(me))) inflict(b, me, me, a[1], a[0]); }
FX_USE(1632) {
  const Pet& q = P(b, opp(me)); bool low = false;
  for (int i = 0; i < 5; i++) if (q.sk[i] && q.pp[i] < a[1]) low = true;
  drain_fix(b, me, a[0]);
  if (low) drain_fix(b, me, a[2]);
}
FX_USE(973) { if (dispel(b, me, opp(me))) inflict(b, me, opp(me), a[1], a[0]); }
FX_USE(2027) { kill_fx(b, me, 2027, {a[0]}); }
FX_ON(2027, H_KILL) { add_fx(b, me, X_PPDOWN_ENTER, -1, 1, TF_SIDE, {t.a[0]}); }
FX_ON(4912, H_OPP_ENTER) { const int n = t.a[0]; del_fx(b, me, t); pp_sub_all(b, opp(me), n); }
}  // namespace seer
