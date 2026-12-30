// 龙神哈莫（3809），魂印及龙魂说明见 soulmarks 1084。
#include "seer.h"
namespace seer {
namespace {
constexpr int X_DRAGON_PRESSURE = 5830;
int lost_steps(const Pet& p) {
  return 10 * (p.hpmax - p.hp) / p.hpmax;
}
}

// 万龙臣服：同一次判定同时影响对手的先制和本回合伤害。
FX_ON(X_DRAGON_PRESSURE, H_PRIO, H_DOWN) {
  if (h == H_PRIO) b.prio[opp(me)]--;
  else if (foe_atk(b, me)) b.cx.down += 25;
}
SOULMARK(1084, hooks({H_ROUND_START, H_UP, H_DOWN, H_ST_TRY, H_DROP_TRY, H_BATTLE_END}), sm_1084) {
  const int o = opp(me);
  const Side& enemy = b.s[o];
  switch (h) {
    case H_ROUND_START:
      if (has_type(b, o, 15) && chance(b, 50)) add_fx(b, me, X_DRAGON_PRESSURE, 1, -1, 0);
      break;
    case H_UP: if (my_atk(b, me)) b.cx.up += 50 + 10 * lost_steps(p); break;
    case H_DOWN: if (foe_atk(b, me)) b.cx.down += std::max(0, 50 - 10 * lost_steps(p)); break;
    // cat 在实际开始使用技能时写入，每回合重置；被控没出手不算。
    case H_ST_TRY: if (enemy.cat == ATTR && !b.ticked) b.st.immune = 1; break;
    case H_DROP_TRY: if (enemy.cat == ATTR && !b.ticked) b.deny = 1; break;
    case H_BATTLE_END:
      if (enemy.cat == PHY || enemy.cat == SPE) fix_dmg(b, me, o, rnd(b, 150, 300));
      break;
  }
}

// 战之龙魂、御之龙魂使用各自的回合数，均从下一回合生效。
FX_USE(1452) { next_fx(b, me, 1452, a[0]); }
FX_ON(1452, H_PRIO, H_PRE, H_UP) {
  if (h == H_PRIO) b.prio[me] += 3;
  else if (h == H_PRE && b.cx.atk == me) b.cx.must_hit = 1;
  else if (h == H_UP && my_atk(b, me)) b.cx.up += rnd(b, 50, 100);
}
FX_USE(1453) { next_fx(b, me, 1453, a[0]); }
FX_ON(1453, H_PINK_IN, H_ONHIT) {
  if (h == H_PINK_IN) b.pk.amt -= b.pk.amt / 4;
  else if (my_atk(b, me)) pp_zero_rand(b, me, opp(me), 1);
}
}  // namespace seer
