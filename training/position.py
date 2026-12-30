"""将结构化阵容、动作和回合结果映射为训练时的单局观测。"""

from dataclasses import dataclass

import numpy as np

from .data import C, INDEX, L, POTS, se
from .memory import Memory

# 与引擎 pet 观测中的状态列一致。
ORDER = "麻痹 中毒 烧伤 寄生 冻伤 害怕 疲惫 睡眠 石化 混乱 衰弱 山神守护 易燃 狂暴 冰封 流血 瘫痪 失明 异常免疫 焚烬 诅咒 烈焰诅咒 感染 束缚 失神 沉默 臣服 凝滞 星赐 超频 神游".split()
ORDER2 = "致命诅咒 虚弱诅咒 星哲 星赎 沸涌 砥砺 空定 狂信 雷解 魇昧 渐冻".split()
COL = {**{n: 25 + i for i, n in enumerate(ORDER)}, **{n: 72 + i for i, n in enumerate(ORDER2)}}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def number(x, low, high, field):
    check(type(x) is int and low <= x <= high, f"{field} 需要 {low} 至 {high} 的整数")
    return x


def vector(x, n, low, high, field, partial=False):
    check(isinstance(x, list) and len(x) == n, f"{field} 需要 {n} 项")
    for v in x:
        if v is not None or not partial:
            number(v, low, high, field)
    return x


NAMES = {}
for pid, pet in se.PETS.items():
    if pid in INDEX and pid:
        NAMES.setdefault(pet["name"], []).append(pid)


def pet_id(value):
    if isinstance(value, str):
        matches = NAMES.get(value.strip(), [])
        check(len(matches) == 1, "精灵名称未收录或存在重名，请填写精灵编号")
        return matches[0]
    check(type(value) is int and value > 0 and value in INDEX, "精灵编号未收录")
    return value


def pet_name(pid):
    return se.PETS[int(pid)]["name"]


def move_id(pet, name, adv):
    if not isinstance(name, str):
        return name
    four, five = se.learnable(pet, adv)
    matches = {k for k in four + five if se.SKILL_NAMES.get(k) == name}
    check(len(matches) == 1, "技能名称未收录或存在重名，请填写技能编号")
    return matches.pop()


def roster(pets, n):
    check(isinstance(pets, list) and len(pets) == n, f"名单需要 {n} 只精灵")
    pets = [pet_id(p) for p in pets]
    check(len(set(pets)) == n, "名单内的精灵编号不能重复")
    return pets


def specs(team, n):
    """转换为引擎的 36 列配装表，选人和对战共用。"""
    check(isinstance(team, list) and len(team) == n, f"阵容需要 {n} 只精灵")
    entries = [p if isinstance(p, dict) else {"id": p} for p in team]
    ids = roster([p.get("id") for p in entries], n)
    result = []
    for pet, p in zip(ids, entries):
        check(
            not (
                p.keys()
                - {
                    "id",
                    "skills",
                    "stats",
                    "adv",
                    "res",
                    "trait",
                    "trait_lv",
                    "suit",
                    "title",
                    "gems",
                    "status_res",
                    "tz",
                }
            ),
            "未知的配装字段",
        )
        flags = number(p.get("adv", 0), 0, 3, "adv")
        adv = flags & 1
        row = se.pet_table()[INDEX[pet]]
        check(not adv or row[27], "精灵没有可用的觉醒形态")
        moves = p.get("skills", se.default_moves(pet, adv))
        check(isinstance(moves, list), "skills 需要五个技能")
        moves = [move_id(pet, k, adv) for k in moves]
        vector(moves, 5, -(2**31), 2**31 - 1, "skills")
        check(all(k == 0 or k in se.SKILL_INDEX for k in moves), "技能编号未收录")
        if "skills" in p:
            reason = se.check_moves(pet, moves, adv)
            check(not reason, reason)
        stats = p.get("stats")
        if stats is None:
            stats = row[16:22] if adv else row[2:8]
        else:
            vector(stats, 6, 1, 10000, "stats")
        res = vector(p.get("res", [0] * 6), 6, 0, 100, "res")
        options = {}
        for key, values in (("trait", se.TRAITS), ("tz", se.TZ), ("suit", se.SUITS), ("title", se.TITLES)):
            val = p.get(key, 0)
            if isinstance(val, str):
                val = values.get(val)
            check(type(val) is int and (val == 0 or val in values.values()), f"未收录的 {key}")
            options[key] = val
        gems = p.get("gems", [])
        check(
            isinstance(gems, list)
            and len(gems) <= 4
            and all((type(g) is int and g == 0) or (isinstance(g, str) and g in se.GEMS) for g in gems),
            "gems 需要前四格的宝石名，空位填 0",
        )
        resist = p.get("status_res", {})
        check(
            isinstance(resist, dict) and len(resist) <= 6 and resist.keys() <= COL.keys(),
            "status_res 需要至多六项异常抗性",
        )
        for value in resist.values():
            number(value, 0, 100, "status_res")
        result.append(
            se.spec(
                pet,
                moves,
                stats,
                res=res,
                adv=flags,
                trait_lv=number(p.get("trait_lv", 0), 0, 5, "trait_lv"),
                gems=gems,
                status_res=resist,
                **options,
            )
        )
    return np.stack(result)


@dataclass
class Side:
    """某一方的回合后状态，省略表示未知。"""

    act: int | None = None
    hp: int | list | None = None
    hpmax: int | list | None = None
    dead: list | None = None
    pp: list | None = None
    status: dict | None = None
    stage: list | None = None
    shield: int | None = None
    cover: int | None = None
    damage: int | None = None
    items: list | None = None

    def __post_init__(self):
        if self.act is not None:
            number(self.act, 0, 5, "act")
        for name in ("shield", "cover", "damage"):
            value = getattr(self, name)
            if value is not None:
                number(value, 0, 30000, name)
        if self.stage is not None:
            vector(self.stage, 6, -6, 6, "stage")
        if self.status is not None:
            check(isinstance(self.status, dict) and self.status.keys() <= COL.keys(), "异常状态名称无效")
            for v in self.status.values():
                number(v, 0, 127, "status")
        for name, size, low, high in (
            ("hp", 6, 0, 30000),
            ("hpmax", 6, 1, 30000),
            ("pp", 5, 0, 127),
            ("items", 5, 0, 99),
        ):
            v = getattr(self, name)
            if name in ("hp", "hpmax") and type(v) is int:
                number(v, low, high, name)
            elif v is not None:
                vector(v, size, low, high, name, True)
        if self.dead is not None:
            check(
                isinstance(self.dead, list) and len(self.dead) == 6 and all(type(v) is bool for v in self.dead),
                "dead 需要六个布尔值",
            )
        if type(self.hp) is int or type(self.hpmax) is int:
            return
        for i, hp in enumerate(self.hp or []):
            if hp is not None:
                check(self.dead is None or self.dead[i] == (hp == 0), "hp 与 dead 矛盾")
                check(not self.hpmax or self.hpmax[i] is None or hp <= self.hpmax[i], "hp 超过 hpmax")


def observations(state):
    if state is None:
        return [None, None]
    check(isinstance(state, list) and len(state) == 2, "state 需要双方各一项")
    out = []
    for x in state:
        check(x is None or (isinstance(x, dict) and x.keys() <= Side.__annotations__.keys()), "回合状态字段无效")
        out.append(Side(**x) if x else None)
    return out


class Position:
    """维护一局的引擎、跨回合记忆和候选模拟。"""

    def __init__(self, teams, candidates=None, host=0, seed=1, samples=64):
        check(isinstance(teams, list) and len(teams) == 2, "teams 需要双方阵容")
        check(
            candidates is None or (isinstance(candidates, list) and len(candidates) == 2),
            "candidates 需要双方名单",
        )
        team, cand, slot = [], [], []
        self.assumed = [[], []]
        for s, side in enumerate(teams):
            check(isinstance(side, list) and 1 <= len(side) <= 6, "每方需要一至六只精灵")
            pool = candidates[s] if candidates else None
            if pool is None:
                check(len(side) == 6, "名单不足六只时请提供禁用后的九只候选")
                t = specs(side, 6)
                cand.append([INDEX[k] for k in t[:, 0]] + [0] * 3)
                slot.append(list(range(6)))
            else:
                pool = roster(pool, 9)
                known = specs(side, len(side))
                ids = known[:, 0].tolist()
                check(set(ids) <= set(pool), "候选名单缺少出战精灵")
                extra = [k for k in pool if k not in ids][: 6 - len(side)]
                self.assumed[s] = extra
                t = np.concatenate((known, specs(extra, len(extra)))) if extra else known
                cand.append([INDEX[k] for k in pool])
                slot.append([pool.index(k) for k in t[:, 0]])
            team.append(t)
        self.teams = tuple(team)
        self.seed = number(seed, 0, 2**53 - 1, "seed")
        self.size = number(samples, 1, 512, "samples")
        self.turns = 0
        cfg = {**C["env"], **POTS, "auto_reset": False}
        self.env = se.BatchEnv(1, threads=1, **cfg)
        self.sim = se.BatchEnv(self.size, threads=min(4, self.size), **{**cfg, "info": "full", "half": False})
        self.env.begin(0, (team[0], 6), (team[1], 6), host=number(host, 0, 1, "host"), seed=seed)
        self.mem = Memory(1)
        self.mem.begin(0, cand, slot)
        self.x, self.frame = self.mem.observe(self.env.obs)

    def peek(self, field, s=0, slot=-1, k=0):
        return L.lib.seer_peek(self.env._h, 0, field.encode(), s, slot, k)

    def _put(self, field, value, s, slot=-1, k=0):
        if value is not None and value != self.peek(field, s, slot, k):
            L.lib.seer_poke(self.env._h, 0, field.encode(), s, slot, k, int(value))

    def labels(self, s):
        skills = [int(se.skill_table()[self.peek("sk", s, k=i), 0]) for i in range(5)]
        switches = ["换上" + pet_name(self.peek("id", s, i)) for i in range(6)]
        return (
            [se.move_name(k) for k in skills]
            + switches
            + ["不出手", "修的神奇药水", "雷诺的急救包", "龙的振奋药水", "撤退", "普通体力药剂", "普通活力药剂"]
        )

    def action(self, s, value):
        if isinstance(value, str):
            labels = self.labels(s)
            check(value and labels.count(value) == 1, "动作名称不在当前配招或名单中，或存在重名，请核对动作编号")
            return labels.index(value)
        if isinstance(value, dict):
            if value.keys() == {"switch"}:
                pid = pet_id(value["switch"])
                for i in range(6):
                    if self.peek("id", s, i) == pid:
                        return i + 5
            if value.keys() == {"skill"} and type(value["skill"]) is int and value["skill"]:
                for i in range(5):
                    if se.skill_table()[self.peek("sk", s, k=i), 0] == value["skill"]:
                        return i
            raise ValueError("技能或换人目标不在当前配招或名单中")
        return number(value, 0, 17, "动作编号")

    def score(self, seen):
        """每份推演结果和给定结果的差距 [size]，0 表示参与评分的字段相符"""
        o, e = self.sim.obs, np.zeros(self.size)
        for s, x in enumerate(seen):
            if x is None:
                continue
            p, g = o["pet"][:, s, 0], o["g"][:, s]
            act = p[..., 2].argmax(1)
            row = np.arange(self.size)
            if x.act is not None:
                e += 50.0 * (act != x.act)
            if x.dead is not None:
                e += 100.0 * ((p[:, : len(x.dead), 3] > 0) != np.array(x.dead)).sum(1)
            on = p[row, act]
            if type(x.hp) is int:
                if x.dead is None:
                    e += 100 * ((on[:, 3] > 0) != (x.hp == 0))
                d = np.abs(np.rint(on[:, 6] * 1000) - x.hp)
                e += (d > 0.5) + 10 * d / np.maximum(on[:, 7] * 1000, 1)
            elif x.hp is not None:
                for j, hp in enumerate(x.hp):
                    if hp is not None and x.dead is None:
                        e += 100 * ((p[:, j, 3] > 0) != (hp == 0))
                m = np.array([v is not None for v in x.hp])
                v = np.array([v or 0 for v in x.hp])
                d = np.abs(np.rint(p[:, : len(v), 6] * 1000) - v) * m
                e += (d > 0.5).sum(1) + 10 * (d / np.maximum(p[:, : len(v), 7] * 1000, 1)).sum(1)
            if type(x.hpmax) is int:
                e += np.rint(on[:, 7] * 1000) != x.hpmax
            elif x.hpmax is not None:
                for j, limit in enumerate(x.hpmax):
                    if limit is not None:
                        e += np.rint(p[:, j, 7] * 1000) != limit
            if x.damage is not None:
                # 体力归零时，单看剩余体力分不出溢出伤害。模型还会记住上次伤害。
                d = np.abs(np.rint(g[:, 13] * 1000) - min(3000, x.damage))
                e += (d > 0) + d / 500
            if x.pp:
                got = np.rint(o["sk"][row, s, 0, act, :, 2] * 10)
                m = np.array([v is not None for v in x.pp])
                e += ((got != np.array([v or 0 for v in x.pp])) & m).sum(1)
            if x.status is not None:
                c = list(COL.values())
                got = np.rint(on[:, c] * 5)
                w = np.array([min(5, x.status.get(k, 0)) for k in COL])
                e += 5.0 * ((got > 0) != (w > 0)).sum(1) + 0.5 * np.minimum(np.abs(got - w), 3).sum(1)
            if x.stage is not None:
                e += 2.0 * np.minimum(np.abs(np.rint(on[:, 12:18] * 6) - np.array(x.stage)), 3).sum(1)
            for k, v in ((10, x.shield), (11, x.cover)):
                if v is not None:
                    d = np.abs(np.rint(g[:, k] * 500) - v)
                    e += (d > 0.5) + d / 200
        return e

    def _fit(self, actions, seen):
        """保留原种子的结果作为第一个候选，补充不同随机种子的推演。"""
        original = self.env.save(0)
        dst = np.arange(self.size)
        src = np.zeros(self.size, np.int32)
        self.sim.copy_from(self.env, src, dst, seed=self.seed + self.turns + 1)
        self.sim.load(0, original)
        batch = np.repeat(actions, self.size, axis=0)
        self.sim.step(batch)
        e = self.score(seen)
        i = int(e.argmin())
        best = (float(e[i]), self.sim.save(i))
        if best[0] >= 100:
            # 若阵亡数对不上，针对伤害浮动再做一轮试算。试算结束还原原始局面。
            try:
                for s, x in enumerate(seen):
                    if x is None:
                        continue
                    j = self.peek("act", s)
                    died = x.dead[j] if x.dead is not None else None
                    if type(x.hp) is int:
                        if x.act is None or x.act == j:
                            died = x.hp == 0
                    elif x.hp and x.hp[j] is not None:
                        died = x.hp[j] == 0
                    if died is None or self.peek("dead", s):
                        continue
                    self._put("hp", 1 if died else self.peek("hpmax", s), s)
                    if died:
                        self._put("shield", 0, s)
                        self._put("cover", 0, s)
                self.sim.copy_from(self.env, src, dst, seed=self.seed + self.turns + 2)
                self.sim.step(batch)
                e = self.score(seen)
                i = int(e.argmin())
                if e[i] < best[0]:
                    best = (float(e[i]), self.sim.save(i))
            finally:
                self.env.load(0, original)
        self.env.load(0, best[1])
        return best[0]

    def _correct(self, seen):
        """校准已知字段，拒绝与阵亡结算矛盾的输入。"""
        for s, x in enumerate(seen):
            if x is None:
                continue
            if x.act is not None and x.act != self.peek("act", s):
                check(self.peek("phase") == 0 and not self.peek("dead", s, x.act), "当前在场位置与补位阶段不符")
                self._put("act", x.act, s)
            for i in range(6):
                dead = bool(self.peek("dead", s, i))
                if x.dead is not None:
                    check(dead == x.dead[i], "阵亡结果与推演不符，请检查阵容和动作")
                active = i == self.peek("act", s)
                hp = (x.hp if active else None) if type(x.hp) is int else x.hp[i] if x.hp else None
                limit = (x.hpmax if active else None) if type(x.hpmax) is int else x.hpmax[i] if x.hpmax else None
                check(hp is None or limit is None or hp <= limit, "hp 超过 hpmax")
                if hp is not None:
                    check(dead == (hp == 0), "体力与阵亡结算不符，请检查阵容和动作")
                if limit is None:
                    limit = max(self.peek("hpmax", s, i), hp or 0)
                self._put("hpmax", limit, s, i)
                self._put("hp", min(self.peek("hp", s, i), limit) if hp is None else hp, s, i)
            if x.status is not None:
                for name, k in se.ST.items():
                    if name in COL:
                        self._put("status", x.status.get(name, 0), s, k=k)
            for k, v in enumerate(x.stage or []):
                self._put("stage", v, s, k=k)
            for k, v in enumerate(x.pp or []):
                check(v is None or v <= self.peek("ppmax", s, k=k), "PP 超过技能上限")
                self._put("pp", v, s, k=k)
            for k, v in zip((0, 1, 2, 4, 5), x.items or []):
                self._put("item", v, s, k=k)
            self._put("shield", x.shield, s)
            self._put("cover", x.cover, s)
            self._put("atk_dealt", x.damage, s)
        check(self.env.check() == (0, 0), "校准后局面不一致")

    def apply(self, seen, actions=None):
        """在提交成功的步上只更新一次记忆。调用方负责整个请求的回滚。"""
        error = None
        if actions is not None:
            check(isinstance(actions, list) and len(actions) == 2, "actions 需要双方各一个动作")
            actions = [self.action(s, a) for s, a in enumerate(actions)]
            check(self.peek("phase") != 2, "本局已结束")
            for s, a in enumerate(actions):
                check(self.env.mask[0, s, a], f"第 {s} 方动作不合法")
            actions = np.array([actions], np.int32)
            if any(seen):
                error = self._fit(actions, seen)
            else:
                self.env.step(actions)
        self._correct(seen)
        if actions is not None:
            self.mem.update(self.frame, self.mem.frame(self.env.obs), actions)
            self.turns += 1
        self.x, self.frame = self.mem.observe(self.env.obs)
        return error
