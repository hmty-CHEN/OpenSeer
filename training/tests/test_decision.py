"""用合成对局逐步核对记忆、策略与局面校准。运行时传入本分支的 NPZ 文件。"""

import json
import sys
import numpy as np
import torch

from training.data import C, INDEX, POTS, se
from training.decision import Policy
from training.memory import Memory
from training.ppo import forward, tensors


def reject(policy, request):
    try:
        policy.respond(request)
    except ValueError:
        return
    raise AssertionError("错误输入应被拒绝")


def valid(result):
    p = np.array(result["probabilities"])
    assert np.isclose(p.sum(), 1) and np.isfinite(p).all()
    assert result["choice"] == result["labels"][result["best"]]
    assert result["best"] in result["legal"] and result["best"] == p.argmax()
    assert not p[list(set(range(len(p))) - set(result["legal"]))].any()
    json.dumps(result, allow_nan=False)


@torch.inference_mode()
def main(path):
    torch.set_num_threads(2)
    pools = {k: (q, len(ids)) for k, (q, ids) in se.POOLS.items()}
    assert pools == {1: (2, 12), 2: (3, 25), 3: (0, 3)}
    policy = Policy(path)
    reject(policy, {"op": "predict"})
    own, foe = se.random_lists(2, 12, seed=5).tolist()
    history = []
    for t in range(9):
        lost = [2, 3, 4] if t >= 3 else []
        r = policy.respond({"op": "draft", "own": own, "foe": foe, "history": history, "lost": lost})
        valid(r)
        assert len(r["legal"]) == 12 - t
        assert r["phase"] == ("ban" if t < 3 else "lead" if t == 3 else "pick")
        history.append(r["best"])
    assert len(set(history[:3])) == 3 and len(set(history[3:] + lost)) == 9

    teams = [own[:6], foe[:6]]
    init = {"op": "start", "teams": teams, "candidates": [own[:9], foe[:9]], "seed": 42, "samples": 8}
    base = policy.respond(init)
    short = policy.respond({**init, "teams": [teams[0], teams[1][:1]]})
    assert short.pop("assumed") == [[], teams[1][1:]]
    valid(short)
    assert all(short[key] == base[key] for key in ("phase", "step", "legal", "labels"))
    assert policy.respond({"allowed": [{"switch": own[1]}]})["best"] == 6
    prior = policy.respond({"actions": [6, 6]})
    assert prior["assumed"] == [[], foe[2:6]]
    change = {"actions": [5, {"switch": foe[7]}]}
    reject(policy, {**change, "allowed": []})
    assert policy.position.turns == 1 and policy.position.peek("id", 1, 5) == foe[5]
    revised = policy.respond(change)
    assert revised.pop("assumed") == [[], foe[2:5]]
    policy.respond({**init, "teams": [teams[0], foe[:5] + [foe[7]]]})
    policy.respond({"actions": [6, 6]})
    assert policy.respond(change) == revised
    first = policy.respond(
        {"teams": [["花寅", 4643, 4329, 4930, 3577, 3847], ["杰特洛", 3613, 3056, 4605, 4766, 3425]]}
    )
    assert first["labels"][0] == "深林虎啸"
    assert policy.position.action(0, {"skill": 35782}) == policy.position.action(0, "深林虎啸") == 0
    policy.respond({"actions": ["换上蓓丽安特", {"switch": 3613}], "state": [{"hp": 300, "hpmax": 550}, None]})
    assert policy.position.peek("hp") == 300 and policy.position.peek("hpmax") == 550
    assert policy.respond(init) == base
    invalid = [
        {"op": "predict", "allowed": [18]},
        {"actions": ["未知技能", 6]},
        {"op": "step", "actions": [6, 6], "state": [{"status": {"未知": 2}}, None]},
        {"op": "step", "actions": [6, -1]},
        {"op": "step", "actions": [6, 6], "allowed": []},
        {"op": "step", "actions": [6, 6], "state": [None, {"act": 7}]},
        {"op": "step", "actions": [6, 6], "state": [{"hp": [0] * 6}, None]},
        {"op": "start", "teams": [[999999] * 6, teams[1]]},
    ]
    for request in invalid:
        reject(policy, request)
        assert policy.respond({"op": "predict"}) == base
    allowed = policy.respond({"op": "predict", "allowed": [6]})
    assert allowed["best"] == 6 and allowed["probabilities"][6] == 1.0
    assert policy.respond({"op": "predict"}) == base
    updated = policy.respond(
        {
            "op": "step",
            "actions": [6, 6],
            "state": [
                {"act": 1, "shield": 120, "hp": [None, 300, None, None, None, None], "status": {"中毒": 2}},
                None,
            ],
        }
    )
    assert updated["step"] == 1 and updated["mismatch"] > 0
    assert policy.position.peek("hp") == 300 and policy.position.peek("shield") == 120
    assert policy.position.peek("status", k=se.ST["中毒"]) == 2

    # 同一随机种子和动作序列，比较独立引擎输出、记忆张量和双视角策略。
    env = se.BatchEnv(1, threads=1, **C["env"], **POTS)
    env.begin(0, *teams, seed=42)
    mem = Memory(1)
    mem.begin(0, [[INDEX[i] for i in t] for t in init["candidates"]], [list(range(6))] * 2)
    assert policy.respond(init) == base
    rng = np.random.default_rng(77)
    for t in range(160):
        x, before = mem.observe(env.obs)
        for k, v in x.items():
            assert np.array_equal(v, policy.position.x[k]), (t, k)
        for side in range(2):
            out = policy.respond({"op": "predict", "side": side})
            valid(out)
            lp, v = forward(policy.battle, tensors(x, "cpu", slice(side, side + 1)))
            assert np.allclose(out["probabilities"], lp[0].exp().numpy())
            assert np.allclose(out["wdl"], v[0].softmax(-1).numpy())
        actions = env.random_actions(rng)
        obs, _, done, info = env.step(actions)
        # 只给回合后的在场位置，保持原种子的候选应能逐步重现对局。
        seen = [{"act": int(obs["pet"][0, s, 0, :, 2].argmax())} for s in (0, 1)]
        out = policy.respond({"op": "step", "actions": actions[0].tolist(), "state": seen if t % 2 == 0 else None})
        if done[0]:
            assert out["phase"] == "end" and out["winner"] == info[0, 0] and out["best"] is None
            break
        assert out["phase"] != "end" and out["step"] == t + 1
        mem.update(before, mem.frame(obs), actions)
    else:
        raise AssertionError("对局未结束")
    print("九步禁选、状态校准、重试、双视角及终局通过，决策步数", t + 1)


if __name__ == "__main__":
    main(sys.argv[1])
