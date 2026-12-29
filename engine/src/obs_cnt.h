// 魂印、套装私有计数的观测说明表。计数本身存在 Pet::v（全场保留）、Pet::w（下场清零）和 Side::eq，含义因魂印而异；

#pragma once
#include "seer.h"
namespace seer {
enum CntOp : u8 {
  C_NUM,      // 数值/div（层数、次数、伤害记录）
  C_ON,       // 非 0 为 1
  C_EQ,       // 等于 arg 为 1（形态、上次技能类型）
  C_BIT,      // 第 arg 位
  C_LEFT,     // 记的是回合号：到“记录值+arg”回合为止有效，给剩余回合（含即将进行的这回合）/div
  C_IFLEFT,   // 数值/div，但只在第 arg 槽记的回合号仍有效时给，否则 0
  C_SINCE,    // 记的是起始回合：已经过的回合数/div
  C_WAIT,     // 记的是可用回合：还要等几回合/div
  C_SEG,      // 记的是回合段（回合×2+是否已扣减回合）：本回合已触发过为 1
  C_FOEAT,    // 等于“对手在场精灵下标+1”为 1
  C_FOETIME,  // 武道：对手当前精灵连续在场回合数/div（下一槽记的不是它时为 0）
  C_POS,      // 技能位 arg 在从本槽起的 4 槽里排第几个/div（雷辰点亮次序）
  C_ST,       // 异常编号+1：arg=0 编号/异常总数，1 是控制类，2 是弱化类
  C_SUBPP,    // 技能位 arg 的副位 PP/div；对手没用过的技能不给
  C_MANY,     // 从本槽起 arg 个槽里非 0 的个数/div
  C_DROPS,    // 从本槽起 2 槽里打包的能力下降级数合计/div
  C_SHOWN,    // 以下两种不占观测位。C_SHOWN：能从其他观测推出
  C_SKIP      // C_SKIP：决策时已过期或会先被重算，不影响之后的对局
};
struct CntF { u8 slot, op; i16 arg; float div; const char* name; };
struct CntDef { const CntF* f; int n; };
constexpr int CNT_W = 14;                                                             // slot 0～13 = v，14～21 = w；套装表里 0～7 = eq
CntDef sm_counters(int sm), suit_counters(int suit);
void put_sm_counters(const B& b, int side, const Pet& p, bool hide, float* o, int cap);   // hide=按“对手没用过的技能不公开”处理
void put_suit_counters(const B& b, const Side& s, float* o, int cap);
}  // namespace seer
