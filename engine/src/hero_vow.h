#pragma once
#include "seer.h"

namespace seer {
// 名词解释 190；英雄之诫和混元天尊闪避共用名单。
inline bool hero_member(i32 id) {
  constexpr i32 members[] = {2607, 2873, 3311, 2987, 3291, 3550, 3788, 3404, 3512, 3661, 3888, 4069, 4682, 4677};
  for (i32 x : members) if (x == id) return true;
  return false;
}

// 英雄之诫下场保留。tr_off 的第 31 位已用于妙时天女。
constexpr u32 TR_HERO_VOW = 1u << 30;
static_assert(TR_N <= 30);
// cv43171305：只改魂印的触发概率，技能本身的星皇之怒不受影响。
inline bool hero_roll(B& b, const Pet& p, int pct) {
  return (p.tr_off & TR_HERO_VOW) ? pct > 50 : chance(b, pct);
}
}  // namespace seer
