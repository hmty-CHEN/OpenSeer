// 恶鬼·图伽（4459），魂印 1672、技能 28184。
#include "seer.h"
namespace seer {
SOULMARK(1672, hooks({H_ROUND_START, H_AFTER, H_BATTLE_END}), sm_1672, 0, hooks({H_AFTER})) {
  const int o = opp(me);
  if (h == H_ROUND_START) {
    p.w[0] = any_st(b, o) ? __builtin_popcountll(P(b, o).stmask & ~bit(S_RESIST)) : 0;
  } else if (h == H_AFTER) {
    if (b.cx.atk == me && p.w[0]) drain_fix(b, me, 100 * p.w[0], true);
  } else if (!rand_st(b, me, 2, 100, ST_WEAK)) {
    drain_pct(b, me, 1, 3);
  }
}

// 节点总表 02[50]：对手实际使用正先制技能，命中判定之前。
FX_USE(557) { react_fx(b, me, 557, a[0], {a[1], a[2]}); }
FX_ON(557, H_PRE) {
  if (b.cx.atk != me && b.cx.sk->prio > 0) inflict(b, me, opp(me), t.a[1], t.a[0]);
}
}  // namespace seer
