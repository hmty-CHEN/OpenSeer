// 赛尔号 6v6 对战引擎：状态、时点、效果注册和公共操作。写效果前先读 engine/docs/写效果.md
#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <vector>
namespace seer {
using i8 = int8_t; using u8 = uint8_t; using i16 = int16_t; using u16 = uint16_t; using i32 = int32_t; using u32 = uint32_t; using u64 = uint64_t; using i64 = int64_t;

// ───────── 静态数据 ─────────
struct TypeDef { i32 id; u8 a, b; };                       // a、b 为单属性编号（官方编号），b=0 表示单属性
struct EffUse { i16 eid; i16 n; i32 off; };
struct SkillDef { i32 id; u8 cat; u8 type; i16 power; i8 pp; i16 acc; u8 must; i8 prio; i8 crit16; i8 hits; i32 e0; i32 ne; };
struct PetDef { i32 id; u8 type; i16 stat[6]; i16 sk[5]; i16 sm, sm_adv; i16 stat_adv[6]; i16 sk_adv[5]; u8 gender; };   // *_adv：觉醒形态的魂印、面板、默认配招（没有则 0）
extern const TypeDef* TYPE; extern const SkillDef* SK; extern const PetDef* PD; extern const EffUse* EU; extern const i16* ARG;
extern const int N_TYPE, N_SKILL, N_PET;
float type_mul(int atk_type, int def_type);

enum Cat { PHY, SPE, ATTR };                                // 物理 特殊 属性
enum StatIx { ATK, DEF, SPA, SPD, SPEED, ACC };              // 与官方参数枚举一致：攻击 防御 特攻 特防 速度 命中
enum Status { S_PARA, S_POISON, S_BURN, S_PARASITE0, S_PARASITE, S_FROSTBITE, S_FEAR, S_TIRED, S_SLEEP, S_STONE, S_CONFUSE, S_WEAK, S_GUARD, S_FLAMMABLE, S_RAGE,
  S_FREEZE, S_BLEED, S_X17, S_X18, S_PALSY, S_BLIND, S_RESIST, S_ASH, S_CURSE, S_CURSE_FIRE, S_CURSE_DEATH, S_CURSE_WEAK, S_INFECT, S_BIND, S_DAZE, S_SILENCE,
  S_SUBMIT, S_STAGNATE, S_XINGCI, S_XINGZHE, S_OVERCLOCK, S_BOIL, S_DILI, S_XINGSHU, S_SHENYOU, S_KONGDING, S_KUANGXIN, S_LEIJIE, S_JIANDONG, S_YANMEI, N_STATUS };
constexpr u64 bit(int i) { return 1ull << i; }
constexpr u64 ST_CTRL = bit(S_PARA)|bit(S_FEAR)|bit(S_TIRED)|bit(S_SLEEP)|bit(S_STONE)|bit(S_FREEZE)|bit(S_PALSY)|bit(S_ASH)|bit(S_CURSE)|bit(S_INFECT)|bit(S_SHENYOU)|bit(S_KONGDING)|bit(S_KUANGXIN);
constexpr u64 ST_WEAK = bit(S_POISON)|bit(S_BURN)|bit(S_PARASITE)|bit(S_FROSTBITE)|bit(S_CONFUSE)|bit(S_WEAK)|bit(S_FLAMMABLE)|bit(S_BLEED)|bit(S_BLIND)|bit(S_BIND)|bit(S_DAZE)|bit(S_SILENCE)|bit(S_SUBMIT)|bit(S_STAGNATE)|bit(S_BOIL)|bit(S_YANMEI);
constexpr u64 ST_ATTACH = bit(S_GUARD)|bit(S_RAGE)|bit(S_RESIST)|bit(S_CURSE_FIRE)|bit(S_CURSE_DEATH)|bit(S_CURSE_WEAK)|bit(S_XINGCI)|bit(S_XINGZHE)|bit(S_OVERCLOCK)|bit(S_DILI)|bit(S_XINGSHU)|bit(S_LEIJIE)|bit(S_JIANDONG);
constexpr u64 ST_LIMIT = bit(S_PALSY)|bit(S_STAGNATE)|bit(S_YANMEI);   // 限制类

// ───────── 时点。括号内是同一时点的结算顺序；fire1(b,h,me) 只结算一方 ─────────
enum Hook : u8 {
  H_GAME_START,   // 战斗开始时（房主先；场下精灵也结算）
  H_LEAVE,        // 下场时
  H_ENTER,        // 出战时
  H_OPP_ENTER,    // 对手有精灵出战（me 为留在场上的一方）
  H_APPEAR,       // 登场时：本精灵上场后的第一个回合开始前
  H_ROUND_START,  // 回合开始时（房主先）
  H_PRIO,         // 先制计算：b.prio[me] += n
  H_SPEED,        // 速度计算：b.spd[me]，或 b.ign_up/ign_dn/inv_* 影响速度
  H_FIRST,        // 必先：must_first(b,me,级别)
  H_PHASE,        // 某方行动开始时（b.acting 为行动方；对手先、行动方后）
  H_PRE,          // 命中前：改 cx 的必中/无视/免疫穿透（受击方先）
  H_VALID,        // 技能无效判定：cx.invalid（受击方先）
  H_HIT,          // 命中率与闪避：cx.dodge、cx.hit_mul（受击方先）
  H_POWER,        // 初伤公式前：cx.power、cx.eff、暴击相关（受击方先）
  H_ONHIT,        // 魂印命中时，早于技能效果
  // —— 技能效果（FX_USE）——
  H_DMG_PRE,      // 技能效果之后、造成伤害之前（受击方先）。所有技能都经过，含属性技能和未命中：“每回合使用技能则恢复/吸取/附加…”放这里
  H_UP,           // 增伤：通用 cx.up += pct；“额外提升”用 dmg_up(b,pct)
  H_FLOOR,        // 保底：cx.floor = max(...)
  H_CUT,          // 次数减伤/次数挡伤等，早于通用减伤
  H_DOWN,         // 减伤：通用 cx.down += pct；“额外减少”用 dmg_cut(b,pct)
  H_FLAT,         // 点数减伤：cx.dmg -= n
  H_CAP,          // 锁伤：dmg_cap(b,n)
  H_BLOCK,        // 挡伤：cx.dmg=0，cx.blocked=1
  H_AFTER,        // 攻击后/使用技能后/受到攻击后（受击方先）；未命中也会结算，自行判断 cx.hit
  H_USE_END,      // 出手流程结束时（受击方先）
  H_ACT_END,      // 行动阶段结束后、额外行动（只结算行动方；被控或弃权也会经过）
  H_BATTLE_END,   // 战斗阶段结束时（先手方先；先手阶段有死亡则整个跳过）
  H_POST,         // 扣减点之前的后回合效果
  H_NEW_END,      // 扣减点2：“回合结束时”
  H_TURN_END,     // 扣减点4：“回合结束后”（回合数已经 -1）
  H_NOT_DEFEATED, H_DEFEATED, H_NOT_KILL, H_KILL, H_DEFEATED2, H_KILL2,   // 击败系四段
  // —— 事件（即时插入）——
  H_LETHAL,       // me 将受到致死伤害/秒杀：b.le.keep=n 使体力保留为 n
  H_DEATH,        // 死亡结算点，me 体力为 0：可 revive()
  H_ST_OUT,       // 有精灵将附加异常（双方都通知，来源 b.st.src）：可改 b.st.pct、b.st.turns
  H_ST_TRY,       // me 将受到异常：b.st.immune / b.st.reflect
  H_ST_REFL,      // me 将反弹异常 b.st.id（反弹还没落到对手身上；“受到异常”除免疫外都算，此时尚可断掉对手的回合弹控）
  H_ST_IN,        // 有精灵已进入异常 b.st.id（双方都通知，对象 b.st.tgt）
  H_ST_END,       // me 的异常 b.st.id 自然结束
  H_UP_TRY,       // 有精灵将获得能力提升（双方都通知，对象 b.sg_tgt）：b.deny=1 阻止
  H_DROP_TRY,     // me 将受到能力下降：b.deny=1 阻止
  H_UPLOSS_TRY,   // me 的能力提升将被消除/吸取/反转（b.ev2=0/1/2）：b.deny=1 阻止。反转属于附加能力下降，另查 H_DROP_TRY，免消免吸挡不住它
  H_DOWNLOSS_TRY, // 有精灵的能力下降将被解除/反转（双方都通知，对象 b.sg_tgt）：b.deny=1 阻止
  H_UP_LOST,      // me 的能力提升已被消除/吸取/反转（b.ev2=0/1/2），b.ev=项数
  H_DISPEL_TRY,   // me 的回合类效果将被消除：b.deny=1 阻止
  H_DISPELLED,    // me 的回合类效果已被消除，b.ev=个数
  H_PINK_OUT,     // me 造成固定/百分比伤害：改 b.pk.amt（增粉）
  H_PINK_IMM,     // me 受到固定/百分比伤害：b.pk.immune / b.pk.reflect（早于抗性）
  H_PINK_IN,      // me 受到固定/百分比伤害：改 b.pk.amt（减粉，抗性之后、护罩之前）
  H_HURT,         // me 体力已减少 b.hu.amt（类型 b.hu.kind）
  H_DEALT,        // 对手体力因 me 减少 b.hu.amt（类型 b.hu.kind；不含异常的持续扣血；对手此时可能已为 0）
  H_XDMG,         // 属性直接伤害、额外行动攻击将造成伤害（先来源方后承受方）：改 b.xd.amt；b.xd.kind=K_TYPED/K_ATK
  H_HEAL_IN,      // 有精灵将恢复体力（双方都通知，对象 b.hl_tgt）：heal_less(b,X)/heal_more(b,X) 改 b.heal_amt / b.heal_block=1；b.ev=增减前的恢复量
  H_HEALED,       // me 已恢复体力 b.ev
  H_PP_ZERO,      // PP 被清零（双方都通知，对象 b.ev2，技能位 b.ev）
  H_SHIELD_LOST,  // me 的护盾消失；b.sh_broken=1 被击破，0 被消除
  H_COVER_LOST,   // me 的护罩归零（被打掉或被清除；换人清零不算）
  H_EXPIRE,       // 回合类效果自然结束（只通知该效果自己，此时仍未移除）
  H_MASK,         // 合法动作：b.mk_lock[me]=1 禁止主动切换；b.mk_seal[me]|=bit(技能位)；b.mk_free[me]=1 技能不受 PP 限制；b.mk_slot[me]|=bit(技能位) 只放开该技能位。b.ev=正在算哪一方，双方都会收到通知；FX_WHILE 也能订阅：在场精灵带着该技能就触发，b.ev2=所在技能位
  H_BATTLE_END2,  // 战斗阶段结束后：双方 H_BATTLE_END 都结算完、死亡结算之前（先手方先；同样会被先手击杀跳过）
  H_N
};
static_assert(H_N <= 64);

// ───────── 状态（全部平坦、可 memcpy 克隆） ─────────
enum TFlag : u8 { TF_ROUND = 1, TF_DELAY = 2, TF_KEEP = 4, TF_LOCK = 8, TF_SIDE = 16, TF_MARK = 32, TF_ONCE = 64, TF_FOE = 128 };
// TF_ROUND 回合类效果（会被“消除回合类效果”清掉） TF_DELAY 下回合才生效 TF_KEEP 下场保留 TF_LOCK 不可消除 TF_SIDE 绑定己方（换人不影响） TF_MARK 具名印记/状态 TF_ONCE 回合完成时自动移除
// TF_FOE 绑定对手：记在施加方一侧，但算对手在场精灵身上的效果——自己换人不影响，对手换下即失效；对手断我方回合类清不掉，我方断对手回合类会把它清掉。用 bind_fx/bind_next 添加
struct Timed { i16 eid; i16 key; i8 turns; i8 cnt; u8 fl; i8 who; u8 src; u8 _p; i16 a[7]; };   // turns=-1 不按回合；cnt=-1 不按次数；key 区分共用同一积木的不同来源

struct Pet {
  i32 id; i16 def; i16 sm; u8 type, type0 /*本场战斗的原系别：临时改系别的效果结束时恢复成它；开局被永久剥离时一起改*/; u8 dead; u8 gone; u8 seen;                      // def=PETD 下标；gone=消逝；seen=对手已见过
  i16 hpmax0, hpmax, hp; i16 st[5]; i16 sk[5]; i8 pp[5], ppmax[5]; u8 used[5] /*该技能本次在场已成功生效次数，用于“每次使用增加”*/; u8 sk_seen;       // st 按 StatIx 前 5 项
  i8 stage[6]; i8 status[N_STATUS]; u64 stmask;
  i8 r_crit, r_fix, r_pct, r_ctl, r_weak, r_all, r_fix0, r_pct0;                     // 抗性百分数；r_fix0/r_pct0 为自带值（战斗中提升的部分可被灵神SP无视）。r_ctl/r_weak 为没单独列出的控制类/弱化类异常
  i8 rs_id[6], rs_v[6];                                                             // 单项异常抗性：异常编号、百分数（v=0 且 id=0 为空位）；列出的异常不再看 r_ctl/r_weak
  u8 gem[5]; u8 tz, tz_st;                                                          // 各技能位的宝石（gems.json 的 category）；特质编号-400 与其异常参数
  i16 trait, trait_lv; u32 tr_off; u8 tr_sure;                                      // tr_off：失效的特性（按 enum Trait 的位，直到效果自行恢复）；tr_sure：本回合触发率 ≤20% 的特性必定触发（每回合清零）
  u8 enters; u8 revived; u8 fresh; u8 tag;                      // enters=出战次数；fresh=本次上场首回合未过
  i16 v[14];                                                                        // 魂印私有状态：全场保留
  i16 w[8];                                                                         // 魂印私有状态：下场清零
};
struct Snap { i16 hp; i8 pp[5]; i8 stage[6]; u64 st; };                                 // 回合开始时（登场效果之前）的体力、PP、能力等级、异常
struct Side {
  Pet pet[6]; Timed fx[40]; u8 nfx, n, act; u8 expel;                               // expel=下次操作阶段被驱逐：没有补位时占掉这个操作阶段，强制换成随机存活精灵
  u64 mask, bmask;                                                                  // 订阅的时点（自动维护）
  i16 shield, cover;                                                                // 护盾（攻击伤害）、护罩（固定/百分比伤害）
  i8 kind, arg;                                                                     // 本回合操作：0 技能 1 切换 2 不出手 3 使用药剂
  u8 chose, acted /*出手次序 1、2，0=未出手*/, hit, switched; i8 cat, last_cat;                                 // 选了技能 / 已实际出手 / 命中 / 本回合主动切换；本回合、上次技能类型
  i32 atk_taken, atk_dealt, pink_taken, true_taken; i32 fix_taken, fix_last /*本回合、上回合受到的固定伤害*/, atk_last /*上回合在场这只受到的攻击伤害*/; i8 atk_who /*本回合被攻击的是第几只*/; u8 st_in, st_out; u8 killed, died;   // 本回合统计
  u64 st_try, st_late, st_carry;                                                    // 本回合执行过的异常附加（按异常编号）；其中回合结束时起执行的；上回合结束时起执行的
  u8 kings;                                                                         // 选人背包里没出战的精灵王数量+1（Spec.rsv 传入）；0=没给
  u8 pierce;                                                                        // 本回合内造成的固定/百分比伤害无视免疫、减免和护罩（回合开始清空）
  Snap snap; i16 v[12]; u8 deaths; i8 prev; u8 mirror; u8 ghost; u8 banish; u8 mute_def; u8 sh_off /*本回合护盾效果失效，回合开始清空*/;   // banish=放逐的场下精灵位掩码：不能主动切换上场（死亡换人不受限），每回合开始时点前清空，须每回合重新设置；mute_def=本回合若被击败，不触发“被击败时”效果，回合开始清空； prev=上一只在场精灵下标（没有为 -1）；mirror=弥沦之镜面数，见 eff_stage；ghost=到回合上限比较存活数时额外算作存活的只数（薇尔诗·黄金万象）
  i16 suit, title; u64 emask;                                                       // 套装、称号（EQ 下标）及其订阅的时点
  i16 eq[8];                                                                        // 套装状态：0～3 己方换人时清零，4～7 全场保留（各套装含义见 gear.cpp）
  u8 item[6]; i16 in_turn;                                                          // 剩余药剂，下标=动作-12：0 修的神奇药水、1 雷诺的急救包、2 龙的振奋药水、4 普通体力药剂、5 普通活力药剂（3 空着，对应撤退）；in_turn=在场精灵上场时的回合数
  i16 pot[2], pot_seen; u8 pot_n;                                                   // 普通体力药剂一瓶回多少体力、普通活力药剂一瓶给全部技能回多少 PP；上次喝的普通体力药剂的数值、喝过几次（对手看得到）
  i32 sh_lost, cv_lost, sh_last, cv_last;                                           // 本回合、上回合失去的护盾/护罩
  Pet& P() { return pet[act]; } const Pet& P() const { return pet[act]; }
};
struct Use {                                                                        // 正在使用的技能
  const SkillDef* sk; i8 atk, def, slot; u8 cat, type; i16 power; i16 hits /*连击次数，凝寒止喧可到 260*/; i8 prio0; u8 on;
  u8 invalid, hit, fx_off, no_atk, dodge, must_hit, must_crit, no_crit, crit, ign_imm, ign_shield, ign_cap, ign_down, blocked, extra, acted_first; u8 immune_hit, helm /*被“免疫攻击”挡下*/, forced /*强制执行：撤销了无效，效果照常但攻击伤害仍为 0（术语表“强制执行”）。1=变威力能让它重新打出伤害，2=本来被封攻击，变威力也打不出*/;
  u8 no_tough /*本次出手把对手秒杀了：不触发顽强、回神*/, varied /*1=变威力（含 +0 层、0 连击）：丢掉威力宝石和单属性增伤特性；2=技能自带的变威力，等命中效果结算到它才真的变，效果没生效就照常吃宝石*/, combo /*按连击算的伤害：不吃坚硬*/, pow_x /*早期“威力翻倍”实为伤害倍数，0=1 倍*/;
  u8 crit_src /*致命一击来源数（只在攻击方是暴乱·格劳瑞觉醒时统计，见 fire1）*/, ign_block /*攻击伤害无法被免疫、转化：跳过受击方的挡伤，“无法造成攻击伤害”除外*/, no_pp /*本次不消耗 PP*/; i8 def0 /*暴击重置掉的防御等级，取消暴击时还原*/;
  i16 down_max /*对手的减伤比例上限，0=不限；H_PRE 时用 down_cap 设置*/; i16 crit16, crit_add, crit_dmg, def_cut /*忽略双防百分比*/; i16 hit_mul, pow_add /*威力宝石：不受烧伤等影响，变威力重算时丢失*/; float eff, stab; u8 roll, had_up /*行动开始时使用方处于能力提升状态*/, soft_hit /*“假必中”：命中率按 100 起算、不受闪避影响，命中等级下降和混乱等照样会让它 miss（09 §1.1）*/; i16 hp_def /*行动开始时对手的体力*/;
  i32 atk_val, def_val /*非 0 时直接作为公式里的攻击值/防御值，H_POWER 时设置*/; i32 dmg, dealt, base, floor, up, down; i32 up0 /*技能效果阶段预先累加的通用增伤，进入增伤链时并入 up*/; i16 v[4];
};
struct Cfg { u8 mode; u8 max_turn; u8 allow_pass; u8 det; u8 full_info; u8 crit_res_def; i16 st_min, st_max; u8 items /*每种巅峰药剂的携带数，0=不能用药*/, pots /*普通药剂：0 没有，1 每种 99 瓶（体力 250、PP 20），2 各方随机*/, flee /*第几回合之后可以撤退，0=不能撤退*/; };   // det=1：浮动取最大、不自然暴击、概率<100 视为不触发（测试用）
enum Phase : u8 { PH_ACTION, PH_REPLACE, PH_END };
enum Kind : u8 { K_ATK, K_FIX, K_PCT, K_TRUE, K_KILL, K_COST, K_TYPED };              // 攻击/固定/百分比/真实/秒杀/消耗体力/属性直接伤害
struct B {
  u64 rng; Side s[2]; Use cx; Cfg cfg; i16 turn; u8 phase; i8 winner; i8 host, first, acting; u8 stepno; u8 depth, protect; u8 aided /*位掩码：公共操作刚给哪一方的在场精灵提供过增益，用来识别场下精灵提供的效果，见 fire1*/;
  i16 prio[2]; i32 spd[2]; u8 must[2]; u8 ign_up[2], ign_dn[2], inv_up[2], inv_dn[2];  // 按 StatIx 的位掩码，见 eff_stage；ghost=到回合上限比较存活数时额外算作存活的只数（薇尔诗·黄金万象）
  struct { i8 src, tgt; u8 kind; u8 immune, reflect; i32 amt, dealt /*护罩后、体力截断前*/; u8 landed /*扣到了体力上（留 1 血、实时续航也算）*/, barred /*施加方无法造成固定、百分比伤害*/; } pk;
  // 粉转真的三种判定（cv53904653，2026-11-13）：“对手免疫”看 pk.immune；“对手未受到”用 pk_miss()；“对手体力未减少”用 hp_kept(之前的体力)。施加方无法造成时三种都不触发
  void force_hit() { if (cx.no_atk) cx.forced = 2; else if (cx.invalid && !cx.forced) cx.forced = 1; cx.invalid = cx.fx_off = cx.no_atk = 0; }
  bool pk_miss() const { return !pk.landed && !pk.barred; }
  bool hp_kept(int tgt, int before) const { return s[tgt].pet[s[tgt].act].hp >= before && !pk.barred; }
  struct { i8 src; u8 kind; i32 amt; i16 keep; u8 virt; } le;
  struct { i8 src, tgt; i8 id; i8 turns; i16 pct; u8 immune, reflect; } st;
  struct { i8 src; u8 kind; i32 amt; } hu;
  struct { i8 src, tgt; u8 kind; i32 amt; float eff; } xd;
  i32 heal_amt; u8 heal_block, deny; i8 hl_tgt, sg_tgt; u8 dirty, out_n, ticked; u8 ending; u8 swapty; i16 ev, ev2;   // hl_tgt/sg_tgt：恢复体力/能力变化的对象（对手施加的效果也会收到通知）
  u8 mk_lock[2], mk_seal[2], mk_free[2] /*选择技能不受 PP 限制*/, mk_slot[2] /*位掩码：只有这些技能位不受 PP 限制*/; u8 st_conv /*H_ST_IN 里把异常转化掉时置 1：按“未触发”算*/, dot /*正在结算持续扣血*/; u8 hold, held /*正在结算吸取：免死后续记在 held 里（位=哪一方），回完血再触发*/; u8 sh_broken /*H_SHIELD_LOST 时：1=被攻击打空（击破），0=被消除*/; u8 no_act /*H_PHASE 时置 1：正要行动的一方（b.acting）本阶段无法行动*/; u8 potion /*正在结算药剂*/; u8 res_v /*刚触发的那项异常抗性的数值*/; i8 res_k /*它在单项抗性里的下标，-1=没单独列出（全抗或整组）*/; i16 st_ign /*本次附加异常忽略的抗性点数*/; u8 st_pierce /*本次附加异常完全无视异常抗性*/; i32 sh_merge /*≥0：护盾击破粉先记在这里，并进消盾那一段（-1=不合并）*/; u32 steps;
};

// ───────── 注册 ─────────
using UseFn = void (*)(B&, int me, const i16* a, int n);
using UseHookFn = void (*)(B&, int me, const i16* a, int n, int h);
using OnFn = void (*)(B&, int me, Timed& t, int h);
using SmFn = void (*)(B&, int me, Pet& p, int h);
struct EffDef { UseFn use, miss; UseHookFn uh; u64 uhm; OnFn on; u64 hm; };
struct SmDef { SmFn fn; u64 hm, bench, dead; };                                      // bench：该精灵在场下（存活）时也结算；dead：体力为 0 时也结算；两者都含的时点，阵亡但未消逝时也结算
constexpr int NEFF = 6000, NSM = 2400;                                                // 官方效果号 < 2700；4000 起为具名状态；5900 起为原文条目（fx_ir.cpp）
extern EffDef EFF[NEFF]; extern SmDef SM[NSM];
constexpr u64 hooks(std::initializer_list<int> l) { u64 m = 0; for (int x : l) m |= bit(x); return m; }
void reg_once(const void* old, const char* kind, int id);                             // 同一个编号只能有一份实现：重复注册在加载时报错退出
template <class F> inline void put_once(F& slot, F f, const char* kind, int id) { reg_once((const void*)slot, kind, id); slot = f; }
struct RegUse { RegUse(int id, UseFn f) { put_once(EFF[id].use, f, "FX_USE", id); } };
struct RegMiss { RegMiss(int id, UseFn f) { put_once(EFF[id].miss, f, "FX_MISS", id); } };
struct RegUH { RegUH(int id, u64 m, UseHookFn f) { put_once(EFF[id].uh, f, "FX_WHILE", id); EFF[id].uhm = m; } };
struct RegOn { RegOn(int id, u64 m, OnFn f) { put_once(EFF[id].on, f, "FX_ON", id); EFF[id].hm = m; } };
struct RegSm { RegSm(int id, u64 m, SmFn f, u64 bench = 0, u64 dead = 0) { reg_once((const void*)SM[id].fn, "SOULMARK", id); SM[id] = {f, m, bench, dead}; } };
#define FX_USE(id) static void use_##id(B& b, int me, const i16* a, int n); static RegUse ru_##id(id, use_##id); static void use_##id([[maybe_unused]] B& b, [[maybe_unused]] int me, [[maybe_unused]] const i16* a, [[maybe_unused]] int n)
#define FX_MISS(id) static void miss_##id(B& b, int me, const i16* a, int n); static RegMiss rm_##id(id, miss_##id); static void miss_##id([[maybe_unused]] B& b, [[maybe_unused]] int me, [[maybe_unused]] const i16* a, [[maybe_unused]] int n)
#define FX_WHILE(id, ...) static void uh_##id(B& b, int me, const i16* a, int n, int h); static RegUH rh_##id(id, hooks({__VA_ARGS__}), uh_##id); static void uh_##id([[maybe_unused]] B& b, [[maybe_unused]] int me, [[maybe_unused]] const i16* a, [[maybe_unused]] int n, [[maybe_unused]] int h)
#define FX_ON(id, ...) static void on_##id(B& b, int me, Timed& t, int h); static RegOn ro_##id(id, hooks({__VA_ARGS__}), on_##id); static void on_##id([[maybe_unused]] B& b, [[maybe_unused]] int me, [[maybe_unused]] Timed& t, [[maybe_unused]] int h)
#define NOOP(id) static RegUse rn_##id(id, [](B&, int, const i16*, int) {});   // 有意不实现（写明原因）
#define SOULMARK(id, ...) static void sm_##id(B& b, int me, Pet& p, int h); static RegSm rs_##id(id, __VA_ARGS__); static void sm_##id([[maybe_unused]] B& b, [[maybe_unused]] int me, [[maybe_unused]] Pet& p, [[maybe_unused]] int h)
// SOULMARK 用法：SOULMARK(753, hooks({H_APPEAR,H_BATTLE_END}), sm_753, 场下时点掩码, 0体力时点掩码) { switch(h){...} }

// 套装（下标=官方 suit_id）和称号（下标=TITLE0+spe_name_bonus）。同一时点在魂印之后结算；受击方的攻击后时点里排在技能效果之后（12 节点 35）
using EqFn = void (*)(B&, int me, Side& s, Pet& p, int h);
struct EqDef { EqFn fn; u64 hm, dead; };                                             // dead：在场精灵体力为 0 时也结算的时点
constexpr int TITLE0 = 512, NEQ = 1200; extern EqDef EQ[NEQ];
struct RegEq { RegEq(int id, EqFn f, u64 m, u64 dead = 0) { reg_once((const void*)EQ[id].fn, "EQUIP", id); EQ[id] = {f, m, dead}; } };
#define EQUIP(id, ...) static void eq_##id(B& b, int me, Side& s, Pet& p, int h); static RegEq re_##id(id, eq_##id, __VA_ARGS__); static void eq_##id([[maybe_unused]] B& b, [[maybe_unused]] int me, [[maybe_unused]] Side& s, [[maybe_unused]] Pet& p, [[maybe_unused]] int h)

// ───────── 跟踪输出 ─────────
extern thread_local FILE* g_trace;
void trace_(const char* f, ...) __attribute__((format(printf, 1, 2)));
#define TR(...) do { if (__builtin_expect(g_trace != nullptr, 0)) trace_(__VA_ARGS__); } while (0)

// ───────── 随机 ─────────
inline u64 rnd64(B& b) { u64 z = (b.rng += 0x9E3779B97F4A7C15ull); z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); }
inline int rnd(B& b, int n) { return n <= 1 ? 0 : (int)(((rnd64(b) >> 32) * (u64)n) >> 32); }           // [0,n)
inline int rnd(B& b, int lo, int hi) { return b.cfg.det ? hi : lo + rnd(b, hi - lo + 1); }               // [lo,hi]
inline bool chance(B& b, int pct) { return pct >= 100 || (pct > 0 && !b.cfg.det && rnd(b, 100) < pct); }

// ───────── 查询 ─────────
inline int opp(int me) { return 1 - me; }
// 唯一最高的单项异常抗性。整组抗性覆盖多种异常，不能单独获选；全抗另行判定。
inline int unique_resist_slot(const Pet& p) {
  int best = std::max(p.r_ctl, p.r_weak), slot = -1;
  for (int i = 0; i < 6; i++) {
    if (p.rs_v[i] > best) { best = p.rs_v[i]; slot = i; }
    else if (p.rs_v[i] == best) slot = -1;
  }
  return slot;
}
inline Pet& P(B& b, int me) { return b.s[me].P(); }
inline bool alive(const Pet& p) { return !p.dead && !p.gone && p.def >= 0; }
inline bool full_hp(B& b, int me) { return P(b, me).hp >= P(b, me).hpmax; }
inline bool hp_below(B& b, int me, int num, int den) { return (i32)P(b, me).hp * den < (i32)P(b, me).hpmax * num; }   // 体力低于最大体力的 num/den
inline bool hp_above(B& b, int me, int num, int den) { return (i32)P(b, me).hp * den > (i32)P(b, me).hpmax * num; }
inline int frac(B& b, int me, int num, int den) { return (i32)P(b, me).hpmax * num / den; }                          // 最大体力的 num/den
inline bool real_st(B& b, int me, int st) { return P(b, me).stmask >> st & 1; }
bool virtual_burn(B& b, int tgt);   // 上古炎兽 2062。只供点名烧伤的条件，不写入异常列表
inline bool has_st(B& b, int me, int st) { return real_st(b, me, st) || (st == S_BURN && virtual_burn(b, me)); }
bool any_st(B& b, int me);
constexpr int X_FAITH = 5815, X_MOUSI = 5816, X_QI = 5817;                      // 挂在单只精灵上：信仰对象（a0=1 教皇、2 其他，a1=对方第几只，己方的再 +6）、谋死（a0 位 0～3=A～D）；己方：起承转合（a0=阶段，4=无人生还）
Timed* pet_mark(B& b, int side, int i, int eid);                               // 挂在 side 方第 i 只身上的标记，没有为空
int faith(B& b, int side, int i);                                              // 信仰对象：0 没有、1 教皇、2 其他
void set_faith(B& b, int side, int i, int v, int who);                         // who=对方第几只（1～6），己方的再 +6
bool faith_foe(B& b, int me);                                                  // 在场精灵的信仰对象正是当前对手
inline bool is_ctrl(B& b, int me) { const u64 m = P(b, me).stmask & ST_CTRL; return m && (m != bit(S_KUANGXIN) || faith_foe(b, me)); }   // 狂信只在对手是信仰对象时不能行动（cv48362149）
bool has_up(B& b, int me); bool has_down(B& b, int me);          // 处于能力提升/下降状态
int sum_up(B& b, int me); int sum_down(B& b, int me);            // 提升/下降总级数（正数）
bool has_type(B& b, int me, int single_type);                    // 含某单属性（官方编号）
int gender(B& b, int me);                                       // 0 无 1 雄性 2 雌性（与官方参数一致）
int n_alive(B& b, int me);                                       // 存活只数（含在场）
int n_dead(B& b, int me, bool bag = false);                      // 阵亡只数；bag=true 只数出战背包里的（不含额外精灵）
int corpses(const B& b, int side);                               // 咽咎尸骸具数
bool shield_off(B& b, int me); bool has_shield(B& b, int me); bool has_cover(B& b, int me);        // has_shield：护盾有效（蚀砚之泪达到 3 滴时护盾效果失效，返回 false）；只想知道护盾值是否大于 0 用 b.s[me].shield
bool has_round_fx(B& b, int me);                                 // 有可见的回合类效果
inline bool acted_first(const B& b, int me) { return b.s[me].acted && b.first == me; }   // 本回合先出手=出了手并且有先手权；先手方被控没出手时，后手方仍是后出手（opus928816304462233623；2026-12-28 实战两次）
const SkillDef* chosen(B& b, int me);                            // 本回合选择的技能（没选为 nullptr）
inline bool is_first(B& b, int me) { return b.first == me; }     // 拥有先手权
inline bool fx_ok(B& b) { return b.cx.on && b.cx.hit && !b.cx.fx_off && !b.cx.no_atk; }   // 当前技能的命中效果有效（FX_WHILE 里需要时自行判断）
inline bool my_atk(B& b, int me) { return b.cx.on && b.cx.atk == me && b.cx.cat != ATTR; }       // 我方正在用攻击技能
inline bool foe_atk(B& b, int me) { return b.cx.on && b.cx.def == me && b.cx.cat != ATTR; }      // 对手正在用攻击技能
inline bool attack_skill(B& b) { return b.cx.on && b.cx.cat != ATTR; }
int eff_stage(B& b, int me, int stat);                           // 计入无视/视为后的能力等级
int stat_val(B& b, int me, int stat);                            // 计入能力等级的能力值
int panel_val(B& b, int me, int stat);                           // 面板值：按能力值决定附加量的效果不吃强化弱化（作者 2026-06-30）

// ───────── 操作（返回实际结果） ─────────
void fire1(B& b, int h, int me); void fire2(B& b, int h, int first);   // fire2：first 方先、另一方后
void fire_use(B& b, int h);                                             // 当前技能自带效果的 FX_WHILE
bool fix_keep_one(B& b, int me, int tgt, i32 amt);                      // 本次固伤经抗性、护罩后足以致死时留 1，返回是否触发
i32 fix_free(B& b, int me, int tgt, i32 amt);                           // 无来源的固定伤害：施加方的威怯、黑幕、宙变之殢等不影响它（作者 2026-04-17）
i32 fix_dmg(B& b, int me, int tgt, i32 amt);                            // 固定伤害，返回实际造成的（含护罩吸收）
i32 pct_dmg(B& b, int me, int tgt, i32 amt);                            // 百分比伤害（amt 为已换算的点数）
i32 pct_max(B& b, int me, int tgt, int num, int den);                   // 附加目标最大体力 num/den 的百分比伤害
i32 true_dmg(B& b, int me, int tgt, i32 amt);                           // 真实伤害
i32 typed_dmg(B& b, int me, int tgt, i32 amt, int type, bool keep_one = false);                // 属性直接伤害（type 为 TYPE 下标）
bool bench_safe(const B& b);                                                    // 双方场下精灵的体力、PP 不会减少（武心婵；圣光莫妮卡 5 道宁界之律）。直接扣场下体力/PP 的效果必须先查
bool bench_imm(const B& b, int side, int i);
i32 bench_hurt(B& b, int me, int side, int i, i32 amt, int floor = 1);          // me 对 side 方场下第 i 只造成真实伤害（致死时保留 1 点体力，术语表 404；秒杀类传 floor=0），返回实际扣除；已含 bench_safe 检查
i32 bench_fix(B& b, int me, int side, int i, i32 amt);                         // 同上，但是固定伤害：先过场下也生效的抗性和免疫；被免掉或减到 0 返回 -1（施加方按“未受到”算），只剩 1 点体力扣不动返回 0
int bench_pp(B& b, int side, int i, int k, int n);                               // 场下第 i 只第 k 技能 PP -n，返回实际扣除；已含 bench_safe 检查
bool hp_guard(const B& b, int tgt);                                             // 霜域血装：tgt 在场精灵的体力不会被对方以伤害、恢复以外的形式改变（换血、锁血、消耗、秒杀）
bool bench_mute(const B& b);                                                    // 场下精灵不能指定场上精灵为效果对象（薇尔诗在队且存活）。bench 时点里影响场上精灵的效果必须先查
bool bench_ally(B& b, int me);                                                  // 场下精灵给己方在场精灵提供效果时改查这个：除了上面的情况，还会被“水之掩藏”（帝皇铠甲）取消并留下印记；放在其他条件都满足之后再查
void bench_point(B& b, int me);                                                 // 场下精灵每回合末例行“指定”一次在场精灵：只用来刷新水之掩藏、传连诛
bool ally_mute(const B& b, int me);                                             // 同上，只查不留印记（常驻类效果用）
bool kill(B& b, int me, int tgt);                                       // 秒杀（咤克斯的同体力连带已内含）
void bench_down(B& b, int side, int i);                                 // side 方场下第 i 只体力归 0（圣光灵神在此复活）
i32 cost_hp(B& b, int tgt, i32 amt);                                    // 消耗体力（不算伤害，不致死时留 1）
i32 heal(B& b, int me, i32 amt, bool zero_ok = false);                  // 恢复体力
i32 heal_frac(B& b, int me, int num, int den);
i32 hp_add(B& b, int me, i32 amt, bool zero_ok = false);                                      // “增加体力”：不是恢复，不受禁疗、减疗影响，返回实际增加
void heal_bench(B& b, int me, int idx, i32 amt);                        // 恢复场下精灵
i32 drain_fix(B& b, int me, i32 amt, bool zero_ok = false); i32 drain_pct(B& b, int me, int num, int den, bool zero_ok = false);   // 吸取对手固定点数 / 最大体力比例
i32 lose_hp(B& b, int tgt, i32 amt, int src, int kind);                 // 底层扣体力（含致死判定），一般不直接用
void revive(B& b, int me, int hp, bool full_pp);
void revive_bench(B& b, int side, int i, int hp);                               // 复活场下已阵亡的第 i 只
inline void prio_off(B& b, int side) { if (b.prio[side] > 0) b.prio[side] = 0; }   // “先制效果失效”（与束缚同）：在 H_SPEED 调用，此时所有先制加成都已结算
void vanish(B& b, int side, int i);    // 消逝：永久移出，不能复活，不再算存活或阵亡（在场精灵应在死亡或下场后再消逝）
// 旧时代免死（cv53878763）：首次致死时保留 keep，之后 1 回合内每次都保留，“回合结束时”（H_NEW_END）及之后触发的顺延到下回合。放在 H_LETHAL 里调用；used=已触发，until=有效到第几回合
int old_guard(B& b, i16& used, i16& until, int keep);                              // 0 没保住，1 首次，2 之后的
bool old_guard_zero(B& b, int me, i16& used, i16& until, int keep);                 // 放在 H_USE_END：对手技能结束时体力首次为 0 也保留（所以秒杀、换血打不死）
bool late_use(B& b, int me);   // me 正在后手阶段使用技能：“n 回合内”的效果要多给 1 回合
void zero_reflect(B& b, int me, i32 amt); void old_regen(B& b, int me); void add_shield(B& b, int me, int n); void add_cover(B& b, int me, int n); void clear_shield(B& b, int me, bool broken = false);   /* 消除护盾；broken=true 视为被击破 */ void hp_zero(B& b, int me, int tgt);   /* 体力归 0：不是秒杀，不被免疫秒杀、保留体力类响应 */ void clear_cover(B& b, int me);
void add_hpmax(B& b, int me, int n);                                    // 临时体力上限（体力同时变化由调用方处理）

enum Inf { INF_OK, INF_NOROLL, INF_IMMUNE, INF_RESIST, INF_REFLECT };
void mark_st(B& b, int tgt, int st, int turns);                                  // 印记附加异常：过异常免疫（含下 n 次，会消耗），不掷概率、不过抗性，遇到免疫并反弹照样弹给对面
int inflict(B& b, int me, int tgt, int st, int pct = 100, int turns = 0);   // 附加异常；turns=0 用默认回合；返回 Inf，“未触发”= 返回值不为 INF_OK
void inflict_dot(B& b, int me, int st, int pct);   // 老代码的中毒、烧伤、冻伤（效果 11/12/14、一代宝石）：附加成功时当回合立即扣 1/8
constexpr u64 ST_RAND = ST_CTRL | ST_WEAK, ST_RAND_NL = ST_RAND & ~ST_LIMIT;          // “随机附加异常状态”的范围 = 抗性库 = 控制类+弱化类，不含附属类（docs/机制/05 §1）；后者用于“非限制类”
int st_draw(B& b, u64& pool);                                               // 从范围里随机取出一种并移除，空了返回 -1
u64 rand_st(B& b, int me, int k, int pct = 100, u64 pool = ST_RAND, bool together = false); // together 共用概率骰。给对手不重复地随机附加 k 种，返回成功的种类（按异常编号的位）。所有“随机附加”都走这里：堕灵神谕在这里改范围
bool put_st(B& b, int tgt, int st, int turns, bool trait = false);                              // 直接进入（转化用），不过免疫和抗性
int cure(B& b, int me, u64 mask = ~0ull);                                   // 解除异常，返回种数
int boost(B& b, int me, int stat, int n); int boost_all(B& b, int me, int n);        // 提升自身能力，返回成功项数
int drop(B& b, int me, int tgt, int stat, int n); int drop_all(B& b, int me, int tgt, int n);   // 降低目标能力（n 为正数）
int clear_up(B& b, int me, int tgt); int steal_up(B& b, int me, int tgt); int reverse_up(B& b, int me, int tgt);   // 消除/吸取/反转目标的提升
int clear_down(B& b, int me);                                               // 解除自身下降
int reverse_down(B& b, int me);                                             // 反转自身下降为提升
int dispel(B& b, int me, int tgt);                                          // 消除目标回合类效果，返回个数（0=未成功）
int pp_sub(B& b, int tgt, int slot, int n);                                 // 减 PP，返回实际减少
int pp_sub_all(B& b, int tgt, int n);
void pp_add(B& b, int me, int slot, int n); void pp_add_all(B& b, int me, int n);   // n>=99 即回满
bool pp_zero(B& b, int me, int tgt, int slot); int pp_zero_rand(B& b, int me, int tgt, int k);   // PP 归零；随机 k 个未归零的技能

Timed& add_fx(B& b, int side, int eid, int turns, int cnt, int fl, std::initializer_list<int> a = {}, int key = 0);   // 同编号、同绑定、同 key 的已有效果会被刷新
Timed& turns_fx(B& b, int me, int eid, int n, std::initializer_list<int> a = {}, int key = 0);   // “n 回合内…”：回合类效果，当回合生效；后出手且当回合用不上时自动 +1
Timed& react_fx(B& b, int me, int eid, int n, std::initializer_list<int> a = {}, int key = 0);   // 同上，但效果针对对手的行动（受击、对手使用技能时…）：后出手一律 +1
Timed& next_fx(B& b, int me, int eid, int n, std::initializer_list<int> a = {}, int key = 0);         // “下 n 回合…”：回合类效果，下回合起生效
Timed& bind_fx(B& b, int me, int eid, int n, std::initializer_list<int> a = {}, int key = 0);    // 绑定对手的 react_fx（见 TF_FOE）
Timed& bind_next(B& b, int me, int eid, int n, std::initializer_list<int> a = {}, int key = 0);  // 绑定对手的 next_fx
inline Timed& plain(Timed& t) { t.fl &= (u8)~TF_ROUND; return t; }        // 魂印给的“n 回合”效果：照常按回合扣减，但不是回合类效果（消回合清不掉、也不算“处于回合类效果”），见 docs/写效果.md
Timed& count_fx(B& b, int side, int eid, int cnt, std::initializer_list<int> a = {}, int key = 0);   // “下 n 次…”：次数类，绑定 side 在场精灵，不会被消回合
Timed& kill_fx(B& b, int me, int eid, std::initializer_list<int> a = {});                // “击败/未击败对手则…”：当回合标记，FX_ON 里处理 H_KILL / H_NOT_KILL，之后自动移除
Timed& mark_fx(B& b, int side, int eid, int fl = 0, std::initializer_list<int> a = {});  // 具名状态/印记
inline Timed& mark_at(B& b, int side, int i, int eid, int fl, std::initializer_list<int> a = {}) {   // 给 side 方第 i 只（可在场下）挂标记，绑定该精灵
  Side& s = b.s[side]; const u8 act = s.act; s.act = (u8)i; Timed& t = mark_fx(b, side, eid, fl, a); s.act = act; return t; }
Timed* find_fx(B& b, int side, int eid);                                                 // 找在场精灵或己方绑定的效果（含尚未生效的）
void del_fx(B& b, int side, Timed& t); void use_cnt(B& b, int side, Timed& t);           // 移除；消耗 1 次
inline int cnt_of(B& b, int side, int eid) { Timed* t = find_fx(b, side, eid); return t ? t->cnt : 0; }
// Side.v 前 4 格：护盾、护罩里“本来源上次给的量 + 1”。0＝没记过（开局、实战重建），按整池都是自己的算；1＝空池之后别的来源先建的
enum { SV_SH_SM = 0, SV_CV_SM = 1, SV_SH_TOTEM = 2, SV_CV_TOTEM = 3 };
// 同源护盾、护罩只刷新不叠加（作者 2026-07-03，rpid 304687014657）。reshield 用于技能效果：己方还挂着本效果时先扣掉上次给的量再加，别的来源照常叠加
inline void reshield(B& b, int me, int eid, int sh, int cv = 0) {
  if (find_fx(b, me, eid)) { b.s[me].shield = (i16)std::max(0, b.s[me].shield - sh); b.s[me].cover = (i16)std::max(0, b.s[me].cover - cv); }
  add_shield(b, me, sh); add_cover(b, me, cv);
}
// 魂印反复给的盾没有挂效果记账：补到该值为止（近似：同时有别的来源时会少加）
inline int cover_same(B& b, int me, int eid, int n) {                                  // 同一效果的护罩不叠加，只补满到 n（ 第 1 局第 3 步：再放一次仍是 300；opus1015549320716353536）；返回新的自有量，记在 a[6]
  Timed* t = find_fx(b, me, eid); const int own = t ? std::min<int>(t->a[6], b.s[me].cover) : 0; add_cover(b, me, n - own); return n;
}
// 同源刷新、异源叠加（cv11904304、cv42367142、opus1220696664106336262）。
// 自有量按 min(上次给的量, 当前值) 算，即先消耗别的来源；只换掉自己那一份。n <= 0 表示这次不给。
inline void own_set(B& b, int me, int slot, i16& pool, int n, void (*add)(B&, int, int)) {
  Side& s = b.s[me]; if (n <= 0 || s.P().hp <= 0) return;
  const int own = s.v[slot] ? std::min<int>(s.v[slot] - 1, pool) : pool;
  if (n > own) add(b, me, n - own); else pool = (i16)(pool - (own - n));
  s.v[slot] = (i16)(std::min(n, 29999) + 1);
}
inline void shield_same(B& b, int me, int sh, int cv = 0, bool totem = false) {
  own_set(b, me, totem ? SV_SH_TOTEM : SV_SH_SM, b.s[me].shield, sh, add_shield);
  own_set(b, me, totem ? SV_CV_TOTEM : SV_CV_SM, b.s[me].cover, cv, add_cover);
}

// 共用积木（4000 起；编号小于 2700 的是官方效果号，也可直接当积木用）
enum Block { BK_ATTR_FX_OFF = 4001,   // 回合类，持有者=施加方：对手属性技能命中效果失效
  BK_NO_SWITCH = 4002,                // 回合类，持有者=施加方：对手无法主动切换
  BK_PRIO = 4003,                     // 回合类：自身所有技能先制 +a0
  BK_FOE_PRIO = 4004,                 // 回合类，持有者=施加方：对手所有技能先制 -a0
  BK_KILL_ENTER_DRAIN = 4005,         // 己方：对方下只精灵出战时吸取其最大体力 1/a0
  BK_SEAL_ATK = 4010,                 // 次数类，持有者=被封方：下 n 次攻击技能无效
  BK_SEAL_ATTR = 4011, BK_SEAL_ANY = 4012,   // 同上：属性技能 / 任意技能
  BK_FOE_SEAL_ANY = 4009,             // 次数类，持有者=施加方（“龙威绑定自身”）：对手下 n 次技能无效（a0=1 只管属性技能），对手换人不丢，自己下场才丢
  E_IMM_DROP = 47, E_IMM_ST = 48, E_REFLECT_ST = 191, E_SEAL_ATTR_T = 478 /*回合类：对手属性技能无效*/, E_IMM_ATK_N = 570, E_NO_SELF_HEAL = 679 /*回合类：对手无法通过自身技能恢复体力*/, E_IMM_ST_N = 1440, E_IMM_ST_SIDE = 928 };
void seal_atk(B& b, int tgt, int n); void seal_attr(B& b, int tgt, int n); void seal_any(B& b, int tgt, int n);      // 令 tgt 下 n 次攻击/属性/任意技能无效
int used_pct(B& b, int me, int base, int step, int max);                                                       // “每次使用增加”：base+step*已用次数，封顶 max

// 命中与伤害链
void must_first(B& b, int me, int level);                                   // 必先，级别 1～11，见 docs/机制/02
float acc_mul(int stage);                                                   // 命中等级对应的倍率
bool cancel_crit(B& b);                                                     // 取消本次攻击的致命一击并重算初始伤害；返回是否取消成功
void set_power(B& b, int power);
float best_type_eff(B& b, int me, int ty, float e);                         // fx_adv
void heal_hit(B& b, int me, i32 v);                                         // “恢复 v 点并造成等量百分比伤害”：溢出的不算，禁疗、减疗不影响伤害
void redo_base(B& b);                                                       // 按当前场况重算初始伤害（保留威力宝石、单属性特性、伤害倍数）
inline void dbl_dmg(B& b, int k = 2) { b.cx.pow_x = (u8)std::min(100, std::max(1, (int)b.cx.pow_x) * std::max(1, k)); }     // “威力翻倍”的早期效果：伤害翻倍（rpid 194397754656、259297322417），不算变威力                                            // 变威力：技能效果阶段调用会重算初始伤害
inline void dmg_up(B& b, int pct) { b.cx.dmg = (i32)((long long)b.cx.dmg * (100 + pct) / 100); }          // 额外提升 pct%
// 增减疗按来源相乘（rpid 320648383953、322969617393）。“减少/提升 X%”对变化量向下取整，“减少至 Y%”对结果向下取整（rpid 322576943153）
inline void heal_less(B& b, int pct) { b.heal_amt -= (i32)((long long)b.heal_amt * std::clamp(pct, 0, 100) / 100); }
inline void heal_more(B& b, int pct) { b.heal_amt += (i32)((long long)b.heal_amt * std::max(0, pct) / 100); }
inline void heal_to(B& b, int pct) { b.heal_amt = (i32)((long long)b.heal_amt * std::clamp(pct, 0, 100) / 100); }
inline void down_cap(B& b, int pct) { b.cx.down_max = (i16)(b.cx.down_max ? std::min<int>(b.cx.down_max, pct) : pct); }     // 对手的减伤比例最多 pct%：通用减伤按总和算一项，非通用的逐项各压到 pct%（opus1251514686552145937）；点数减伤、锁伤、挡伤不受限。要在 H_PRE 设置
inline void dmg_cut(B& b, int pct) { b.cx.dmg -= (i32)((long long)b.cx.dmg * std::min(pct, b.cx.down_max ? (int)b.cx.down_max : 100) / 100); }   // 额外减少 pct%；有减伤上限时逐项压到上限
inline void dmg_div(B& b, float n) { const float k = 1 / n, lo = b.cx.down_max ? 1 - b.cx.down_max / 100.f : 0; b.cx.dmg = (i32)(b.cx.dmg * std::max(k, lo) + 1e-3f); }   // 减少为 1/n
inline void dmg_cap(B& b, i32 n) { if (!b.cx.ign_cap && b.cx.dmg > n) b.cx.dmg = std::max(0, n); }
inline void block_dmg(B& b) { b.cx.dmg = 0; b.cx.blocked = 1; }
bool carries(const Pet& p, int eid);                                             // 携带了含这个效果号的技能（“携带此技能时…”）
bool has_eff(const SkillDef* sk, int eid);                                       // 技能里有没有这个效果号
void imm_atk_n(B& b, int me, int n);                                            // “免疫下 n 次对手的攻击”：效果号 570，被无视时是否消耗按精灵新旧区分
float best_mul(int atk_type, int def_type), worst_mul(int atk_type, int def_type);   // 双属性拆开取最优：前者拆进攻系别取最高，后者拆防守系别取最低
void low_odds(B& b, int side);                                                  // side 方执行了一次概率不高于 10% 的通用特性（不论是否触发）：场下的不灭战魂·盖亚给它 1 分不武
bool imm_attack(B& b);                                                      // “免疫攻击”（可被无视攻击免疫穿透）：返回是否成功免疫
void invalid_skill(B& b);                                                   // “技能无效”（不可穿透）
i32 extra_hit(B& b, int me, int power, int cat, int type, bool burn = true, int rage = -1, bool gem = false);   // 额外行动攻击：重新算伤害，吃增伤、不吃减免；burn=false 不受烧伤减半
bool voluntary(const B& b, int side);                                            // side 正在“主动切换”（H_LEAVE / H_ENTER / H_OPP_ENTER 里用；回合内其余时点看 Side.switched）。玄武存活于任一方出战背包时主动下场视为驱逐下场，一律不算
bool expel(B& b, int tgt);                                                  // 驱逐
void swap_in(B& b, int side, int idx);                                      // 立即换上（内部流程用）

// ───────── 对局 ─────────
// 普通特性：Spec.trait = 种类 | 参数<<8（参数：属性/异常/能力项），trait_lv = 星级 0～5。数值见 docs/机制/09 §5
enum Trait : u8 { TR_NONE, TR_ELEM, TR_HITRATE, TR_CRIT, TR_HARD, TR_EVADE, TR_TOUGH, TR_KILL, TR_REFILL, TR_PASSIVE_ST, TR_WEAKEN, TR_BOOST, TR_ABSORB, TR_VOID, TR_FLAT_PHY, TR_FLAT_SPE, TR_NOCRIT, TR_STRONG_PHY, TR_STRONG_SPE, TR_ST_PHY, TR_ST_SPE, TR_THORNS, TR_LEECH, TR_N };
struct Spec { i32 pet; i32 sk[5]; i32 stat[6]; i32 r_crit, r_fix, r_pct, r_ctl, r_weak, r_all; i32 trait, trait_lv; i32 adv; i32 suit, title; i32 gem[5]; i32 rs[6]; i32 tz; i32 kings; };
// 每只 36 个 int32；stat 顺序 体力 攻 防 特攻 特防 速；suit/title 只看首发那只（EQ 下标）；gem 为宝石 category；rs 为 异常编号|百分数<<8；tz 为 特质编号|异常编号<<16；adv 第 0 位是觉醒形态、第 1 位是不带魂印；kings 只看首发那只：选人背包里没出战的精灵王数量+1，0=不知道
constexpr int SPEC_N = 36; static_assert(sizeof(Spec) == SPEC_N * 4);
void default_cfg(Cfg& c);
bool king_def(int def);                                                            // PETD 下标是不是精灵王（fx_b4）
int pet_index(i32 id); int skill_index(i32 id);
constexpr int STONE0 = -20000;                                              // 技能石：id = STONE0 - (官方编号*16 + 特殊攻击*8 + 完美效果 0～7)
void set_pet(Pet& p, const Spec& s);
bool def_skill(int k, int cat, int type, int power, int prio, int acc, int must, int crit16, int hits, int ne, const i32* eids, const i32* nargs, const i32* args);
void battle_begin(B& b, const Spec* t0, int n0, const Spec* t1, int n1, int host);   // [0] 为首发
constexpr int A_SKILL = 0, A_SWITCH = 5, A_PASS = 11, A_ITEM = 12, A_FLEE = 15, A_HP = 16, A_PP = 17, N_ACT = 18;   // 动作：0-4 技能，5-10 换到第 i 只，11 不出手，12-14 巅峰药剂（修、雷诺、龙），15 撤退，16、17 普通体力、活力药剂
void legal(B& b, int side, u8* mask);
void bless_879(B& b, int me);                                                 // 圣战祝福（fx_a1.cpp）
bool can_pick(B& b, int me, int slot);                                       // 在场精灵这个技能位现在能不能选（PP、锁定）
bool can(const B& b, int me, const u8* m, int a);                            // 动作能不能提交：在掩码里，或者给被驱逐的一方指定换上谁
bool step(B& b, int a0, int a1);                                            // 推进一个决策点；动作非法返回 false 且状态不变
void step_unchecked(B& b, int a0, int a1);                                  // 同 step，但调用方保证动作合法（批量环境已用掩码校验）
void gem_use(B& b, int me, int gem, bool fx); void gem_hook(B& b, int me, int slot, int h);   // 宝石：技能效果之后 / 先手权、命中、威力、增伤、攻击后
void tz_hook(B& b, int me, int h);                                          // 特质
void equip_begin(B& b, int me);                                             // 开局时对全队面板、抗性的影响
void ir_init(); int ir_slots(int sm, int& steps); bool ir_sm_used(int sm);        // 按原文条目执行的魂印、效果（fx_ir.cpp）：登记（只做一次）；用到的次数槽、递增槽；这个魂印是不是走条目
bool eff_done(int eid); bool sm_done(int sm);                                // 是否已实现

// ───────── 要被多个文件用到的具名状态（第五特训、特训一批，实现在 fx_f1.cpp） ─────────
enum MarkF1 : int { MK_ORACLE = 5450 /*己方：堕灵神谕*/, MK_EYE = 5451 /*己方：混沌魔眼*/, MK_CORPSE = 5452 /*己方：咽咎尸骸，a0 具数*/, MK_WARD = 5453 /*己方：熔霜灿三种加护，a0 生效中的位掩码*/, MK_RUNE = 5454 /*符文咒印*/,
  MK_GLORY = 5455 /*精灵：神途之熠，a0 层数*/, MK_TREE = 5456 /*己方：苍茫树海，a0 生命力*/,
  MK_SWAPTYPE = 5482 /*绑定对手：双方“战斗时属性”互换（效果 55）*/ };
void run_skill(B& b, int me, int skill_id); void run_skill_while(B& b, int me, int skill_id, int h);          // 执行另一个技能的全部效果（FX_USE / FX_WHILE）：“拥有某技能的效果”“触发某技能”
bool cond_free(B& b, int me);                                                // 正在使用的技能“所有效果取消触发条件”（源·神庭轰坠）
bool glory_god(const B& b, int me); void glory_revive(B& b, int side, int i); void glory_tick(B& b, int side, int i); i32 glory_hurt(B& b, int me);   // 圣光灵神：神灵系中；重生；层数减半；上次受到的攻击或属性直接伤害
void corpse_lethal(B& b, int me); void corpse_strip(B& b, int me); int corpse_bonus(B& b, int me); void corpse_exec(B& b, int me);                     // 魂帝：咽咎尸骸
void tree(B& b, int me, Pet& p, int h);                                      // 玛洛迪斯：苍茫树海
bool side_has(const B& b, int side, int eid);                                // 己方（任意一只或全场）挂着这个效果
bool bench_find(const B& b, int side, int i, int eid);                       // 第 i 只身上挂着这个效果
}  // namespace seer
