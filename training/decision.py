"""从标准输入逐行读取 JSON，返回禁选或对战策略。也可在 Python 中复用 Policy。"""

import argparse
import copy
import json
import sys

import numpy as np
import torch

from .data import INDEX
from .draft import pack
from .lineup import find_lineups
from .policy import load
from .position import Position, check, number, observations, pet_id, pet_name, roster, specs, vector
from .ppo import forward, tensors
from .rollout import Rollout, settings


def result(logp, legal, labels, **extra):
    probabilities = logp.float().exp()
    check(torch.isfinite(probabilities).all().item(), "模型产生了非有限数值")
    best = int(probabilities.argmax())
    return dict(
        best=best, choice=labels[best], labels=labels, legal=legal, probabilities=probabilities.tolist(), **extra
    )


class Policy:
    """每个实例维护一局。start 重置局面，draft、lineup 和 predict 不推进对局。"""

    def __init__(self, path, *, rollout=False):
        self.rollout_config = settings(rollout)
        self.rollout = Rollout()
        self.battle, self.draft = load(path, device="cpu")
        self.position = None

    def _pick(self, own, foe, history=None, lost=None):
        team, opponents = specs(own, 12), roster(foe, 12)
        own = torch.from_numpy(pack(team[None]))
        foe = torch.tensor([[INDEX[k] + 1 for k in opponents]])
        history = [] if history is None else history
        lost = [] if lost is None else lost
        check(isinstance(history, list) and len(history) < 9, "history 最多八步")
        step = len(history)
        vector(history, step, 0, 11, "history")
        vector(lost, 3 if step >= 3 else 0, 0, 11, "lost")
        check(
            len(set(history[:3])) == min(step, 3) and len(set(lost + history[3:])) == len(lost) + max(0, step - 3),
            "禁选位置重复或已被禁用",
        )
        selected = torch.tensor([history + [0] * (9 - step)])
        banned = torch.zeros(1, 12, dtype=torch.bool)
        banned[0, lost] = True
        logp, _ = self.draft.decide(self.draft.encode(own, foe), selected, banned, torch.tensor([step]))
        taken = history if step < 3 else lost + history[3:]
        return result(
            logp[0],
            sorted(set(range(12)) - set(taken)),
            [pet_name(k) for k in (opponents if step < 3 else team[:, 0])],
            phase="ban" if step < 3 else "lead" if step == 3 else "pick",
        )

    def _predict(self, pos, side, allowed, search):
        phase = pos.peek("phase")
        if phase == 2:
            return {
                "phase": "end",
                "winner": pos.peek("winner"),
                "step": pos.turns,
                "legal": [],
                "best": None,
                "choice": None,
            }
        x = tensors(pos.x, "cpu", slice(side, side + 1))
        if pos.assumed[1 - side]:
            assumed = [INDEX[k] for k in pos.assumed[1 - side]]
            candidates = x["cand"].numpy()
            shown = pos.x["cmap"][side]
            hidden = np.isin(candidates, assumed) & ~np.isin(np.arange(candidates.shape[1]), shown)
            x["aid"] = x["aid"].masked_fill(torch.from_numpy(hidden[..., None]), 0)
        if allowed is not None:
            check(isinstance(allowed, list), "allowed 需要动作列表")
            allowed = [pos.action(side, a) for a in allowed]
            keep = torch.zeros_like(x["mask"])
            keep[0, allowed] = 1
            x["mask"] = x["mask"] & keep
        legal = torch.nonzero(x["mask"][0]).flatten().tolist()
        check(legal, "没有可用动作")
        logp, value = forward(self.battle, x)
        check(torch.isfinite(value).all().item(), "胜平负估计产生了非有限数值")
        output = result(
            logp[0],
            legal,
            pos.labels(side),
            phase="replace" if phase else "action",
            step=pos.turns,
            wdl=value[0].float().softmax(-1).tolist(),
        )
        if search is not None:
            output["rollout"] = self.rollout.search(self.battle, pos, side, x, output, search)
        return output

    def _rebuild(self, pos, actions):
        """候选中有新的精灵出场时，替换尚未确认的位置，按原顺序重新推演。"""
        revised = None
        check(isinstance(actions, list) and len(actions) == 2, "actions 需要双方各一个动作")
        for side, action in enumerate(actions):
            if not pos.assumed[side]:
                continue
            if isinstance(action, str) and action.startswith("换上"):
                target = pet_id(action[2:])
            elif isinstance(action, dict) and action.keys() == {"switch"}:
                target = pet_id(action["switch"])
            else:
                continue
            ids = [pos.peek("id", side, i) for i in range(6)]
            if target in ids:
                continue
            if revised is None:
                revised = copy.deepcopy(self.opening)
            revised["teams"][side][ids.index(pos.assumed[side][-1])] = target
        if revised is None:
            return pos, self.opening
        new = Position(**revised)
        if any(self.initial):
            new.apply(self.initial)
        for seen, previous in self.past:
            new.apply(seen, previous)
        new.assumed = copy.deepcopy(pos.assumed)
        for side, team in enumerate(revised["teams"]):
            if team != self.opening["teams"][side]:
                new.assumed[side].pop()
        return new, revised

    @torch.inference_mode()
    def respond(self, request):
        check(isinstance(request, dict), "请求必须是 JSON 对象")
        args = request.copy()
        op = args.pop("op", None)
        if op is None:
            op = next(
                (name for key, name in (("teams", "start"), ("actions", "step"), ("own", "draft")) if key in args),
                "predict",
            )
        if op == "draft":
            check({"own", "foe"} <= args.keys() <= {"own", "foe", "history", "lost"}, "请检查禁选字段")
            return self._pick(**args)
        if op == "lineup":
            return find_lineups(self.draft, args)
        side = number(args.pop("side", 0), 0, 1, "side")
        allowed = args.pop("allowed", None)
        search = settings(args.pop("rollout")) if "rollout" in args else self.rollout_config
        if op == "start":
            state = observations(args.pop("state", None))
            check(
                "teams" in args and args.keys() <= {"teams", "candidates", "host", "seed", "samples"},
                "请检查开局字段",
            )
            pos = Position(**args)
            if any(state):
                pos.apply(state)
            output = self._predict(pos, side, allowed, search)
            self.past = []
            self.opening = None
            if any(pos.assumed):
                output["assumed"] = copy.deepcopy(pos.assumed)
                self.initial = copy.deepcopy(state)
                self.opening = copy.deepcopy(args)
                for side, extra in enumerate(pos.assumed):
                    self.opening["teams"][side].extend(extra)
            self.position = pos
            return output
        pos = self.position
        check(op in ("step", "predict"), "op 应为 start、step、predict、draft 或 lineup")
        check(pos is not None, "请先提交 start")
        if op == "predict":
            check(not args, "predict 只接受 side、allowed、rollout")
            return self._predict(pos, side, allowed, search)
        check(
            "actions" in args and args["actions"] is not None and args.keys() <= {"actions", "state"},
            "step 需要 actions，可附 state",
        )
        seen = observations(args.get("state"))
        pos, opening = self._rebuild(pos, args["actions"])
        # 推演、状态校准和推理视为一个操作。输入错误时允许更正后重试。
        saved = pos.env.save(0)
        mem, x, frame, turns = pos.mem, pos.x, pos.frame, pos.turns
        pos.mem = copy.deepcopy(mem)
        try:
            error = pos.apply(seen, args["actions"])
            output = dict(self._predict(pos, side, allowed, search), mismatch=error)
        except Exception:
            pos.env.load(0, saved)
            pos.mem, pos.x, pos.frame, pos.turns = mem, x, frame, turns
            raise
        if opening is not None:
            for s in range(2):
                active = pos.peek("id", s)
                if active in pos.assumed[s]:
                    pos.assumed[s].remove(active)
            output["assumed"] = copy.deepcopy(pos.assumed)
            if any(pos.assumed):
                self.past.append(copy.deepcopy((seen, args["actions"])))
            else:
                self.past.clear()
                opening = None
        self.position, self.opening = pos, opening
        return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", help="与当前分支匹配的 NPZ 权重")
    parser.add_argument("--rollout", action="store_true", help="默认对每次对战查询启用短推演")
    args = parser.parse_args()
    torch.set_num_threads(2)
    policy = Policy(args.weights, rollout=args.rollout)
    for line in sys.stdin:
        try:
            output = policy.respond(json.loads(line))
        except (ValueError, TypeError) as exc:
            output = {"error": str(exc)}
        print(json.dumps(output, ensure_ascii=False, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
