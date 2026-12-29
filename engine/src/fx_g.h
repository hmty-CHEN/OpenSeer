
#pragma once
#include "seer.h"
namespace seer {
enum MarkG : int {
  X_RUN = 5470,        // “连续使用”：a0 技能位 a1 已连续使用次数
  X_NODMG = 5471,      // 当回合免疫攻击伤害
  X_NEXTUSE = 5472,    // 己方下只精灵首次使用的技能必定先手、必定命中；a0=1 只算攻击技能
  X_NEXTBOOST = 5473,  // 己方下只精灵出战时 a0、a1 两项能力 +1
  X_GOFF = 5474,       // 自身主动切换下场后给下只精灵护盾（a1=0）或护罩（a1=1）a0 点
  X_GON = 5475,        // 上一条的后半：下只精灵出战时生效
  X_904 = 5476,        // 己方下只精灵出战时获得 a0 点护盾，a1 回合内令对手属性技能无效
  X_GROW = 5477,       // 每回合开始时 a0 能力 +a1
  X_FIXNEXT = 5478,    // 使用技能后附加 a0 点固定伤害
  X_FLATN = 5479,      // 下 n 次受到的攻击伤害减少 a0 点
  X_UPN = 5480,        // 下 n 次攻击技能伤害额外提升 a0%
  X_1664 = 5481,       // 1664 击败对手后延续到下回合
  X_PPNEXT = 5483,     // 对方下只登场精灵随机 a0 个技能 PP 归零
};
int run_len(B& b, int me);                              // 此前已连续使用当前技能的次数（中途改用别的技能即清零）
bool foe_nemesis(B& b, int me);                         // 对手为自身天敌（“遇到天敌时”）
bool send_down(B& b, int me, int mult);                 // 把自身能力下降状态反馈给对手（mult 倍），自身的随之解除；返回是否反馈成功
i32 give_all(B& b, int me);                             // 消耗自身全部体力（可致死，不走致死伤害时点），返回消耗量
constexpr u64 ST_DOT3 = bit(S_BURN) | bit(S_FROSTBITE) | bit(S_POISON), ST_SIX = ST_DOT3 | bit(S_PARA) | bit(S_FEAR) | bit(S_SLEEP);
inline bool late(B& b) { return !b.cx.acted_first; }    // 正在使用技能的一方是后出手
}  // namespace seer
