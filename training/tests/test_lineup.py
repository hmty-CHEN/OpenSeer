"""用发布权重回归离线阵容筛选。"""

import json
import sys

import torch

from training.data import se
from training.decision import Policy
from training.position import pet_name


def reject(policy, request, message):
    try:
        policy.respond(request)
    except ValueError as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError("无效阵容筛选请求应被拒绝")


def main(path):
    torch.set_num_threads(2)
    policy = Policy(path)
    current, other, foe = se.random_lists(3, size=12, seed=7).tolist()
    banned = next(pid for cap, group in se.POOLS.values() if cap == 0 for pid in sorted(group) if pid in se.PETS)
    pool = list(dict.fromkeys([*current, *other, banned]))
    preferred, unwanted = current[0], current[-1]
    request = {
        "op": "lineup", "pool": [pet_name(preferred), *pool[1:]], "current": current,
        "must": [preferred], "exclude": [unwanted], "opponents": [foe, foe[::-1]],
    }

    start = policy.respond({"teams": [current[:6], foe[:6]]})
    position = policy.position
    result = policy.respond(request)
    assert policy.position is position and policy.respond({}) == start
    assert result == policy.respond(request)
    assert result["reference_source"] == "provided" and result["reference_count"] == 1
    assert result["score_type"] == "pre_draft_estimate"
    assert result["current"]["score"] is not None
    assert {row["id"] for row in result["skipped"]} >= {banned, unwanted}
    scores = []
    for row in result["lineups"]:
        ids = [member["id"] for member in row["members"]]
        assert len(ids) == 12 and len(set(ids)) == 12 and not se.check_team(ids)
        assert set(ids) <= set(pool) and preferred in ids and unwanted not in ids and banned not in ids
        assert set(row["add"]) == set(ids) - set(current)
        assert set(row["remove"]) == set(current) - set(ids)
        assert 0 <= row["score"] <= 1
        scores.append(row["score"])
    assert len(scores) >= 2 and scores == sorted(scores, reverse=True)

    generated = policy.respond({"op": "lineup", "pool": current, "current": current})
    assert generated["reference_source"] == "generated" and generated["reference_count"] == 12
    assert len(generated["lineups"]) == 1 and not generated["lineups"][0]["add"]
    assert abs(generated["lineups"][0]["score"] - generated["current"]["score"]) < 1e-6
    invalid_current = policy.respond(request | {"current": [banned, *current[1:]]})
    assert invalid_current["current"]["score"] is None and invalid_current["current"]["reason"]
    reject(policy, request | {"must": [banned]}, "必带")
    reject(policy, request | {"must": [unwanted]}, "必带")
    reject(policy, request | {"opponents": [[banned, *foe[1:]]]}, "对手名单不合规")
    reject(policy, request | {"pool": [*pool, pool[0]]}, "不能重复")
    reject(policy, {"op": "lineup", "pool": current, "exclude": [unwanted]}, "凑不满")
    json.dumps(result, ensure_ascii=False, allow_nan=False)
    print("离线筛选通过，可用名单、竞技池、必带不带、当前背包、参考对手和策略状态均已核对")


if __name__ == "__main__":
    main(sys.argv[1])
