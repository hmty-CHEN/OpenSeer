// 梦魇塔奇拉顿（4756）。依据 soulmarks 1964、skill_effect_uses 37901/37902。
#include "seer.h"
namespace seer {

SOULMARK(1964, hooks({H_ROUND_START, H_BATTLE_END}), sm_1964) {
  const int o = opp(me);
  if (h == H_ROUND_START) {
    if (has_up(b, o)) reverse_up(b, me, o);
    else add_fx(b, me, 4130, 1, -1, 0, {}, 1964);  // fx_a1 的 A_DR50_879：受到的攻击伤害减少 50%
    return;
  }
  if (has_down(b, o)) {
    pp_zero_rand(b, me, o, 1);
    return;
  }
  // 和 2579 一样，最短留 1 回合，由正常扣减点触发异常自然结束、衍化。
  for (int i = 0; i < N_STATUS; ++i) if (p.status[i] > 1) --p.status[i];
  pp_add_all(b, me, 1);
}

// 超重力压拳：命中时判前提，击败和对方补位时复用 698 的击杀控。
FX_USE(757) {
  if (has_st(b, opp(me), a[0])) kill_fx(b, me, 698, {a[1], a[2]});
}

// 硬化冲烈破：与同招的 165（每回合自身双防提升）在同一时点。
FX_USE(150) { turns_fx(b, me, 150, a[0], {a[1]}); }
FX_ON(150, H_NEW_END) {
  drop(b, me, opp(me), DEF, -t.a[0]);
  drop(b, me, opp(me), SPD, -t.a[0]);
}
}  // namespace seer
