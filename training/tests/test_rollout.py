"""用已发布的 NPZ 权重验证公开策略接口的短推演。"""

import json
import sys
import threading
from unittest.mock import patch

import numpy as np
import torch

from training import rollout
from training.data import INDEX
from training.decision import Policy


OWN = [4353, 4643, 4329, 4930, 3577, 3847, 4911, 4866, 4500]
FOE = [4358, 3613, 3056, 4605, 4766, 3425, 4950, 3673, 4872]
CONFIG = {"gap": 20, "low": 0, "high": 1}


def visibility(policy, side):
    """换掉未上场的对手成员和不可见的培养值，搜索结果必须相同。"""
    candidates = [OWN, FOE] if side == 0 else [FOE, OWN]
    teams = [pool[:6] for pool in candidates]
    start = {"teams": teams, "candidates": candidates, "side": side, "samples": 4}
    request = {"side": side, "rollout": CONFIG}
    base = policy.respond(start)
    original = policy.position.env.save(0).raw
    expected = policy.respond(request)
    assert expected["rollout"]["status"] == "used"
    assert expected["best"] in base["legal"] and expected["step"] == 0
    assert expected["probabilities"] == base["probabilities"]
    assert expected["rollout"]["policy_best"] == base["best"]
    assert expected["choice"] == expected["labels"][expected["best"]]
    assert all(0 <= score <= 1 for score in expected["rollout"]["scores"].values())
    assert policy.position.env.save(0).raw == original
    assert policy.respond({"side": side}) == base
    assert policy.respond(request) == expected

    opponent = teams[1 - side]
    opponent[-1] = {
        "id": candidates[1 - side][-1],
        "stats": [500, 300, 300, 300, 300, 300],
    }
    assert policy.respond(start) == base
    assert policy.respond(request) == expected
    json.dumps(expected, allow_nan=False)


def fallback(policy):
    base = policy.respond({"teams": [OWN[:6], FOE[:6]]})
    request = {"rollout": CONFIG}
    with patch.object(rollout, "values", side_effect=RuntimeError("推演失败")):
        failed = policy.respond(request)
    assert failed.pop("rollout")["status"] == "unavailable" and failed == base

    release = threading.Event()

    def wait(*args):
        release.wait(5)
        return np.ones(4)

    with patch.object(rollout, "values", wait):
        try:
            late = policy.respond({"rollout": CONFIG | {"seconds": .1}})
            busy = policy.respond(request)
            assert late.pop("rollout")["status"] == "timeout" and late == base
            assert busy.pop("rollout")["status"] == "busy" and busy == base
        finally:
            release.set()
            policy.rollout.worker.join(5)
    assert not policy.rollout.worker.is_alive()
    assert policy.respond({"rollout": False}) == base
    forced = policy.respond(request | {"allowed": [base["best"]]})
    assert forced["rollout"]["status"] == "skipped" and forced["legal"] == [base["best"]]


def potion():
    c = rollout.settings(True)
    p = np.array([.50, .30, *[0.] * 10, .20])
    assert rollout.select([0, 1, 12], np.array([.30, .45, .54]), p, 0, c) == 1
    assert rollout.select([0, 1, 12], np.array([.30, .45, .56]), p, 0, c) == 12


def bare_soulmark(policy):
    kutan = {"id": 4503, "adv": 2}
    result = policy.respond({"teams": [OWN[:6], [kutan, *FOE[1:6]]], "rollout": CONFIG})
    assert policy.position.peek("sm", 1) == 0
    assert policy.position.x["pet_id"][0, 1, 0, 2] == 0
    assert rollout.build(INDEX[4503], 0)[20] == 2
    assert result["rollout"]["status"] == "used"
    draft = policy.respond({"own": [kutan, *OWN, *FOE[:2]], "foe": FOE + [3788, 4604, 4930]})
    assert draft["phase"] == "ban" and draft["best"] in draft["legal"]


def main(path):
    torch.set_num_threads(2)
    policy = Policy(path)
    visibility(policy, 0)
    visibility(policy, 1)
    bare_soulmark(policy)
    fallback(policy)
    potion()
    for options in (None, {"depth": True}, {"worlds": 0}, {"high": .01}, {"unknown": 1}):
        try:
            policy.respond({"rollout": options})
        except ValueError:
            continue
        raise AssertionError("错误配置应被拒绝")
    print("通过：双视角、隐藏信息不变、重复查询、合法动作、巅峰药门槛、异常及超时回退")


if __name__ == "__main__":
    main(sys.argv[1])
