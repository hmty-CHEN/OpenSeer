"""用选人网络筛选本地名单中的 12 只竞技背包。"""

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from .data import se
from .draft import STEPS, index, pack
from .position import check, number, pet_name, roster, specs


SIZE = 12
REFERENCE_COUNT = 12
BATCH_SIZE = 64
SEARCH_ROUNDS = 3
NEIGHBOR_LIMIT = 512
SHORTLIST = 24
BEAM_WIDTH = 3
FIELDS = {"pool", "must", "exclude", "current", "opponents", "suit", "title", "allow_approximate", "top", "seed"}


def ids_from(request, key):
    entries = request.get(key, [])
    check(isinstance(entries, list), f"{key} 需要精灵名单")
    return roster(entries, len(entries))


def reference_teams(request, seed):
    opponents = request.get("opponents", [])
    check(isinstance(opponents, list) and len(opponents) <= 32, "opponents 最多提供 32 份对手名单")
    if opponents:
        teams = [roster(entries, SIZE) for entries in opponents]
        for i, ids in enumerate(teams, 1):
            problem = se.check_team(ids)
            check(not problem, f"第 {i} 份对手名单不合规（{problem}）")
        # 同一份背包只计一次，避免重复输入改变对手权重。
        return list(dict.fromkeys(tuple(sorted(ids)) for ids in teams)), "provided"
    teams = se.random_lists(REFERENCE_COUNT, size=SIZE, seed=seed)
    check((teams > 0).all(), "按当前竞技池生成参考名单失败，请手动提供对手名单")
    return teams.tolist(), "generated"


@torch.inference_mode()
def estimates(draft, packed, teams, foes):
    """对每套背包取统一对手组的禁选前价值估计均值。"""
    device = next(draft.parameters()).device
    own = torch.as_tensor(packed[np.asarray(teams)], device=device)
    rivals = torch.as_tensor(index("pet", np.asarray(foes)), device=device)
    count = len(rivals)
    scores = []
    for start in range(0, len(teams) * count, BATCH_SIZE):
        batch = torch.arange(start, min(start + BATCH_SIZE, len(teams) * count), device=device)
        enc = draft.encode(own[batch // count], rivals[batch % count])
        selected = torch.zeros((len(batch), STEPS), dtype=torch.long, device=device)
        lost = torch.zeros((len(batch), SIZE), dtype=torch.bool, device=device)
        step = torch.zeros(len(batch), dtype=torch.long, device=device)
        _, value = draft.decide(enc, selected, lost, step)
        check(torch.isfinite(value).all().item(), "选人网络产生了非有限估值")
        scores.append(value.sigmoid().cpu().numpy())
    return np.concatenate(scores).reshape(len(teams), count).mean(axis=1)


def candidate_specs(request):
    pool = request.get("pool")
    check(isinstance(pool, list) and len(pool) >= SIZE, "pool 至少需要 12 只候选精灵")
    gear = {key: request[key] for key in ("suit", "title") if key in request}
    entries = [gear | (entry if isinstance(entry, dict) else {"id": entry}) for entry in pool]
    data = specs(entries, len(entries))
    check((data[:, 21:23] == data[0, 21:23]).all(), "候选精灵需要使用统一的套装和称号")
    for entry, row in zip(entries, data, strict=True):
        if entry.get("stats") is not None:
            continue
        pid, adv = int(row[0]), int(row[20])
        build = se.default_build(pid, adv=adv, user=False)
        row[6:12] = se.panel(
            pid, nature=build["nature"], ev=build["ev"], marks=build["marks"],
            suit=int(row[21]), title=int(row[22]), adv=adv, iv=build["iv"],
        )
    return entries, data


def find_lineups(draft, request):
    """从给定候选中筛选竞技背包，返回推荐、备选和当前背包对照。"""
    check(isinstance(request, dict) and request.keys() <= FIELDS, "请检查阵容筛选的输入字段")
    seed = number(request.get("seed", 1), 0, 2**32 - 1, "seed")
    top = number(request.get("top", 3), 1, 5, "top")
    approximate = request.get("allow_approximate", False)
    check(type(approximate) is bool, "allow_approximate 需要布尔值")
    entries, data = candidate_specs(request)
    all_ids = data[:, 0].tolist()
    must = ids_from(request, "must")
    exclude = set(ids_from(request, "exclude"))
    current = ids_from(request, "current")
    check(not current or len(current) == SIZE, "current 需要 12 只精灵")
    check(set(current) <= set(all_ids), "current 的精灵也需要在 pool 中提供")

    implemented = set(se.implemented())
    banned = set().union(*(group for count, group in se.POOLS.values() if count == 0))
    skipped = []
    eligible = []
    for pid in all_ids:
        reason = None
        if pid in exclude:
            reason = "用户指定不带"
        elif pid in banned:
            reason = "在禁止池"
        elif not approximate and pid not in implemented:
            reason = "引擎规则为近似实现"
        if reason:
            skipped.append({"id": pid, "name": pet_name(pid), "reason": reason})
        else:
            eligible.append(pid)
    missing = set(must) - set(eligible)
    check(not missing, f"必带精灵不在可用候选中：{'、'.join(map(pet_name, sorted(missing)))}")
    problem = se.check_team(must) if must else ""
    check(not problem, f"必带精灵不合规（{problem}）")

    rng = np.random.default_rng(seed)
    packed = pack(data)
    positions = {pid: i for i, pid in enumerate(all_ids)}
    by_id = dict(zip(all_ids, entries, strict=True))
    foes, source = reference_teams(request, seed)
    full_scores = {}

    def score(teams, refs):
        return estimates(draft, packed, [[positions[pid] for pid in team] for team in teams], refs)

    def evaluate(teams):
        todo = [team for team in teams if team not in full_scores]
        if todo:
            full_scores.update(zip(todo, score(todo, foes).tolist(), strict=True))

    def complete(order):
        team = list(must)
        for pid in order:
            if len(team) == SIZE:
                break
            if pid not in team and not se.check_team([*team, pid]):
                team.append(pid)
        return tuple(sorted(team))

    # 使用当前名单和不同顺序作为起点，再比较合法的单只替换。
    prior = [pid for pid in current if pid in eligible]
    orders = [prior + eligible, eligible, *(rng.permutation(eligible).tolist() for _ in range(8))]
    starts = list(dict.fromkeys(complete(order) for order in orders))
    starts = [team for team in starts if len(team) == SIZE]
    check(starts, f"按竞技池和必带条件凑不满 12 只，当前有 {len(eligible)} 只可用候选")
    evaluate(starts)
    required = set(must)
    for _ in range(SEARCH_ROUNDS):
        best = sorted(full_scores, key=lambda team: (-full_scores[team], team))[:BEAM_WIDTH]
        neighbors = {}
        for team in best:
            unused = [pid for pid in eligible if pid not in team]
            for old in team:
                if old in required:
                    continue
                kept = [pid for pid in team if pid != old]
                for pid in unused:
                    new = tuple(sorted([*kept, pid]))
                    if new not in full_scores and not se.check_team(new):
                        neighbors[new] = None
        if not neighbors:
            break
        trial = list(neighbors)
        if len(trial) > NEIGHBOR_LIMIT:
            trial = [trial[i] for i in rng.choice(len(trial), NEIGHBOR_LIMIT, replace=False)]
        if len(trial) > SHORTLIST and len(foes) > 4:
            quick = score(trial, foes[:4])
            trial = [trial[i] for i in np.argsort(-quick, kind="stable")[:SHORTLIST]]
        evaluate(trial)

    def describe(team, value=None):
        members = [
            {"id": pid, "name": pet_name(pid), "default_stats": by_id[pid].get("stats") is None}
            for pid in team
        ]
        return {"members": members, "score": value}

    baseline = None
    if current:
        problem = se.check_team(current)
        baseline = (describe(current) | {"reason": problem}) if problem else describe(current, float(score([current], foes)[0]))
    ranked = []
    for team in sorted(full_scores, key=lambda team: (-full_scores[team], team))[:top]:
        row = describe(team, full_scores[team])
        if current:
            row["add"] = [pid for pid in team if pid not in current]
            row["remove"] = [pid for pid in current if pid not in team]
        ranked.append(row)
    return {
        "lineups": ranked, "current": baseline, "skipped": skipped,
        "score_type": "pre_draft_estimate",
        "reference_source": source, "reference_count": len(foes),
        "engine_version": se.__version__, "seed": seed,
        "competitive_pools": [
            {"type": kind, "limit": count, "ids": sorted(group)}
            for kind, (count, group) in sorted(se.POOLS.items())
        ],
    }


def main():
    from .policy import load

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path, help="OpenSeer NPZ 权重")
    parser.add_argument("input", type=Path, help="包含候选名单的 UTF-8 JSON 文件")
    args = parser.parse_args()
    torch.set_num_threads(2)
    try:
        request = json.loads(args.input.read_text(encoding="utf-8"))
        _, draft = load(args.weights)
        output = find_lineups(draft, request)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(output, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
