"""跨回合的公开记忆，以及“屏幕上看得到什么”的统一出口。可见性依据见 docs/ml-design/v4/可见性.md。

pm   每只精灵的累计记录：出场次数、在场回合、离场多久、打出和挨过的最大伤害、先后手次数……整局保留
ps   每个技能的使用记录：用过几次、最近和最大伤害、多久没用
pp、clue 对手剩余 PP、最大体力、攻防、速度的推算依据，见 clues.py
ev   最近 8 步公开事件：谁在场、用了什么技能、先后手、伤害、换人、用药、阵亡
cand 对手 BP 后剩下的 9 只候选；没亮相的只告诉网络“可能在后排”，不泄露实际出战名单
aid  候选里开局就在界面上露了底的（没登场也画着图标，有的还有入场动画）：确定在队里、剩余支援次数的比例。站第几位不给
late 对手阵亡后补位的同时，我方就要出下一回合的招，双方都交了才公布换上谁（2026-12-28 实战录像 20 多次一致）。
     所以补位后的第一次出招，对手一侧停在阵亡那一刻；双方同时阵亡时，自己刚换上的看得到
"""

import copy
import json
from pathlib import Path

import numpy as np

from . import clues
from .data import se

M, MS, K, EV = 16, 4, 8, 15
ARRAYS = ("pm", "ps", "en", "ei", "cand", "slot", "last_on", "lp", "lc", "lf", "late", *clues.SHAPES)
OWN = ("pet", "pet_id", "sk", "sk_id", "sm_cnt", "gem_id", "mem", "msk")  # 分己方、对手两半的输入
NIGHTMARE = 81  # 观测 pet 里“魇昧”的下标：我方在场精灵中了，双方的异常和能力等级图标都被盖住
STATUS = np.r_[25:56, 72:NIGHTMARE, NIGHTMARE + 1 : 83]  # 23、24 是“控制类、弱化类”标志，不是图标，不能数进图标个数
COVER = np.r_[12:18, 23:25, STATUS]
LIVE = (slice(5, 6), slice(9, 18), slice(23, 56), slice(69, 71), slice(72, 83))  # 只有在场时才看得到、离场后停在最后所见的项
RESIST = (slice(56, 62), slice(63, 69))  # 各项抗性，点开对手头像可看；养成特性和特质看不到
OPEN = (622, 740, 1030, 1844, 1930, 1940, 1972, 2046)  # 开局就画图标的魂印：瀚宇星皇、圣灵守护奥斯卡（两种形态）、蓓丽安特、闪光皮神、奥菲利娅、琉梦、涂蝶（72 局录像里 43 次在后排，次次都有）
AIDS = {1930: (0, 7), 1940: (1, 5)}  # 图标上的剩余次数：引擎 v 里记已用次数的那一格、总次数
STONE0 = -20000  # 引擎 seer.h 的技能石编号起点
_hidden = Path(__file__).parent / "data/hidden_counters.json"
HIDDEN = {int(k): v for k, v in json.loads(_hidden.read_text()).items()} if _hidden.exists() else {}
BAR = {1061: 0, 2149: 2}  # 有第二条血的魂印: sm_cnt 里第几位
SIDE_ICON = (1930, 1940)  # 闪光皮神的神羽、奥菲利娅的支援：第 0 位是图标上的层数
SHENGTIAN = 435  # 套装“胜天”


class Memory:
    def __init__(self, n):
        self.n = self.total = n
        self.pm = np.zeros((n, 2, 6, M), np.float32)
        self.ps = np.zeros((n, 2, 6, 5, MS), np.float32)
        self.en = np.zeros((n, K, 2, EV + 1), np.float32)
        self.ei = np.zeros((n, K, 2, 3), np.int16)  # 行动前在场、用的技能、行动后在场；0=无
        self.cand = np.zeros((n, 2, 9), np.int16)  # 各方自己的 9 只候选
        self.slot = np.zeros((n, 2, 6), np.int64)  # 出战第几只 → 候选位置
        self.last_on = np.zeros((n, 2, 6), np.float32)
        # 以下按观看者存：对手每只精灵最后一次可见时的状态、魂印计数、身上的效果编号
        self.lp = np.zeros((n, 2, 6, 83), np.float16)
        self.lc = np.zeros((n, 2, 6, 12), np.float16)
        self.lf = np.zeros((n, 2, 6, 12), np.int16)
        self.late = np.zeros((n, 2), bool)  # 这一视角现在要盲出
        for k, v in clues.SHAPES.items():
            setattr(self, k, np.zeros((n, 2, 6, *v), np.float32))
        self.held, self.lo = {}, 0  # 对手阵亡那一刻的网络输入，按视角存；各视图共用一份
        self.ix = np.arange(n)[:, None], np.arange(2)[None]
        self.show = np.ones((2401, 12), np.float16)
        for k, v in HIDDEN.items():
            self.show[k + 1, v] = 0
        self.open, self.aids = np.zeros((2, 2401), np.float32)
        self.open[np.array(OPEN) + 1] = self.aids[np.array(list(AIDS)) + 1] = 1
        t = se.skill_table()[:, 0].astype(np.int64)  # 技能石只公开系别、等级、类别，完美石的种类不给
        self.public = np.where(t < STONE0, np.arange(len(t)) - ((STONE0 - t) & 7), np.arange(len(t))).astype(np.int16)

    def part(self, lo, hi):
        """第 lo～hi 局的视图，数组与本体共享，用于分线程处理。"""
        m = copy.copy(self)
        m.n = hi - lo
        for k in ARRAYS:
            setattr(m, k, getattr(self, k)[lo:hi])
        m.ix = np.arange(m.n)[:, None], np.arange(2)[None]
        m.lo = self.lo + lo
        return m

    def begin(self, i, cand, slot):
        for k in ("pm", "ps", "en", "ei", "last_on", "lp", "lc", "lf", "late", *clues.SHAPES):
            getattr(self, k)[i] = 0
        self.cand[i], self.slot[i] = cand, slot

    def state(self):
        i = np.flatnonzero(self.late) + 2 * self.lo
        return {k: getattr(self, k).copy() for k in ARRAYS} | {"held_" + k: v[i] for k, v in self.held.items()}

    def load(self, state):
        for k in ARRAYS:
            getattr(self, k)[:] = state.get(k, 0)  # 旧存档没有 late
        if "spent" not in state:  # 旧存档没有 PP 估算，先按用过的次数算
            self.spent[:] = np.rint(self.ps[..., 0] * 5)
        i = np.flatnonzero(self.late) + 2 * self.lo
        for k, v in state.items():
            if k.startswith("held_"):
                if k == "held_clue" and v.shape[-1] == 18:  # 2026-12-30 前没有 PP 同步和总缺口
                    v = np.pad(v, (*[(0, 0)] * (v.ndim - 1), (0, 4)))
                if k[5:] not in self.held:
                    self.held[k[5:]] = np.zeros((2 * self.total, *v.shape[1:]), v.dtype)
                self.held[k[5:]][i] = v

    @staticmethod
    def frame(obs):
        """step 前后各取一次。自己视角里的己方信息就是该方真值，只用其中公开的部分。"""
        own = obs["pet"][:, :, 0]
        return dict(
            turn=np.rint(obs["g"][:, 0, 0].astype(np.float32) * 50),
            act_phase=obs["g"][:, 0, 1] > 0,
            act=own[..., 2].argmax(-1),
            ratio=np.round(own[..., 5].astype(np.float32), 3),
            dead=own[..., 3] > 0,
            pid=obs["pet_id"][:, :, 0, :, 0].copy(),
            sk=obs["sk_id"][:, :, 0].copy(),
            g=obs["g"][:, :, 7:23].astype(np.float32),
            clue=clues.frame(obs),
        )

    def update(self, a, b, action):
        """a、b 为 step 前后的 frame。没出手的技能（被控、先被击倒）不记，网络看到的是“没有出手”。"""
        n, s = self.ix
        act, phase = a["act"], a["act_phase"][:, None]
        self.late[:] = ~phase & b["act_phase"][:, None] & a["dead"][n, s, act][:, ::-1]
        g = b["g"]
        skill = action < 5
        done = phase & skill & ((g[..., 9] > 0) | (g[..., 10] > 0))
        atk, attr = done & (g[..., 12] > 0), done & (g[..., 13] > 0)
        moved = (action >= 5) & (action <= 10)
        kind = [atk, attr, phase & moved, phase & (action >= 12), phase & ~done & (skill | (action == 11)), ~phase & moved]
        deal = np.where(atk, g[..., 6], 0)
        taken = np.where(phase, deal[:, ::-1], 0)
        dhp = b["ratio"] - a["ratio"]  # 对手只看得到百分比，双方统一用比例
        turn = a["turn"][:, None]

        p = self.pm
        on = (n, s, act)
        p[on + (1,)] += np.where(phase, 1 / 20, 0)
        for f, v in ((4, deal), (6, taken)):
            hit = v > 0
            p[on + (f,)] = np.where(hit, v, p[on + (f,)])
            p[on + (f + 1,)] = np.maximum(p[on + (f + 1,)], v)
        for f, v in (
            (8, done & (g[..., 9] > 0)),
            (9, done & (g[..., 10] > 0)),
            (10, atk),
            (11, attr),
            (12, phase & moved),
            (14, phase & skill & ~done),
        ):
            p[on + (f,)] += v / (5 if f in (12, 14) else 10)
        p[..., 13] = dhp
        now = (n, s, b["act"])
        p[now + (0,)] += ((b["act"] != act) & ~b["dead"][now]) / 5

        q = self.ps
        slot = np.where(done, action, 0)
        use = on + (slot,)
        q[use + (0,)] += done / 5
        q[use + (1,)] = np.where(atk, deal, q[use + (1,)])
        q[use + (2,)] = np.maximum(q[use + (2,)], deal)
        q[use + (3,)] = np.where(done, turn / 50, q[use + (3,)])

        clues.update(self, a, b, action, done, atk, deal, on)

        for x in (self.en, self.ei):
            x[:, :-1] = x[:, 1:]
        e = self.en[:, -1]
        for j, v in enumerate(kind):
            e[..., j] = v
        e[..., 6], e[..., 7] = done & (g[..., 9] > 0), done & (g[..., 10] > 0)
        e[..., 8] = done & (g[..., 11] > 0)
        e[..., 9], e[..., 10], e[..., 11] = deal, np.where(phase, g[..., 7], 0), np.where(phase, g[..., 8], 0)
        e[..., 12], e[..., 13] = b["ratio"][on], dhp[on]
        e[..., 14] = b["dead"][on] & ~a["dead"][on]
        e[..., 15] = turn / 50
        i = self.ei[:, -1]
        i[..., 0], i[..., 2] = a["pid"][on], b["pid"][now]
        i[..., 1] = np.where(done, self.public[np.maximum(a["sk"][use], 0)], 0)

    def shown(self, cnt, soul, top):
        """对手魂印的计数里界面看得到的部分。辛、帝皇之戎副位的血条只画比例，不写数值。返回 (计数, 魂印编号)"""
        x = cnt * self.show[soul + 1]
        for k, j in BAR.items():
            x[..., j] = np.where(soul == k, np.round(np.clip(cnt[..., j] / np.maximum(top, 1e-3), 0, 2), 3), x[..., j])
        return x, soul

    def aid(self, obs):
        """开局就公开在队里的那几只 [N,2,9,2]，按候选位置放：在不在队里、剩余次数/总次数。阵亡的不算。"""
        soul = obs["pet_id"][:, ::-1, 0, :, 2] + 1  # 用持有者自己视角的真值：没亮相时观看者那份是空的
        x = np.stack((self.open[soul], self.aids[soul] * (1 - obs["sm_cnt"][:, ::-1, 0, :, 0])), -1)
        x *= obs["pet"][:, ::-1, 0, :, 3:4] == 0
        out = np.zeros((self.n, 2, 9, 2), np.float32)
        n, s = self.ix
        np.maximum.at(out, (n[..., None], s[..., None], self.slot[:, ::-1]), x)
        return out

    def observe(self, obs, out=None):
        """引擎观测 + 记忆 → 网络输入（2N 视角）。看不到的字段在这里一次清干净。out 给出时直接写进去。"""
        f = self.frame(obs)
        w = 2 * self.n
        o = {k: v.copy() if out is None else out[k].reshape(v.shape) for k, v in obs.items()}
        if out is not None:
            for k, v in obs.items():
                o[k][:] = v
        n, s = self.ix
        me, foe = o["pet"][:, :, 0], o["pet"][:, :, 1]
        known = foe[..., 1] > 0
        fa = f["act"][:, ::-1]
        cover = me[n, s, f["act"], NIGHTMARE] > 0

        # 对手：只有在场那只是实时的，场下的停在最后所见；阵亡与否、谁在场一直可见
        now = foe[n, s, fa]
        keep = self.lp[n, s, fa]
        now[..., 5] = np.round(now[..., 5], 3)
        now[..., 69] = (now[..., STATUS] > 0).sum(-1) / 5  # 图标个数，被盖住也数得出来
        now[..., 70] = (now[..., 12:18] != 0).sum(-1) / 6
        now[..., COVER] = np.where(cover[..., None], keep[..., COVER], now[..., COVER])
        self.lp[n, s, fa] = now
        cnt, soul = self.shown(o["sm_cnt"][:, :, 1], o["pet_id"][:, :, 1, :, 2], foe[..., 7])
        self.lc[n, s, fa] = cnt[n, s, fa]
        for k in SIDE_ICON:  # 己方级图标：谁在场都画着，场下那只的层数也是实时的
            self.lc[..., 0] = np.where(known & (soul == k), cnt[..., 0], self.lc[..., 0])
        # 两次决策之间登场又离场的（换上场就被驱逐等）没在场上拍到过：第一次见到时按离场后的样子补一张
        miss = known & (self.last_on[:, ::-1] == 0)
        miss[n, s, fa] = False
        if miss.any():
            shot = foe[miss]
            shot[..., 5] = np.round(shot[..., 5], 3)
            shot[..., 69] = (shot[..., STATUS] > 0).sum(-1) / 5
            shot[..., COVER] *= ~np.broadcast_to(cover[..., None], miss.shape)[miss][:, None]  # 被魇昧盖住时补的这张也看不到图标
            self.lp[miss] = shot
            self.lc[miss] = cnt[miss]
            self.last_on[:, ::-1][miss] = np.broadcast_to(f["turn"][:, None, None], miss.shape)[miss]
        # 场下复活：离场时的体力已经作废。阵亡时记 0；活过来还没再上场的按满体力算（多数复活给满）
        lhp = self.lp[..., 5]
        lhp[foe[..., 3] > 0] = 0
        lhp[known & (foe[..., 3] == 0) & (foe[..., 11] > 0) & (lhp == 0)] = 1
        for c in LIVE:
            foe[..., c] = self.lp[..., c]
        foe[..., 5][foe[..., 3] > 0] = 0
        foe[..., 6:8] = 0
        foe[..., 18:23] = 0
        truth = o["pet"][:, ::-1, 0]
        foe[..., 62] = 0
        for c in RESIST:
            foe[..., c] = truth[..., c]
        foe[..., 71] = cover[..., None] & known
        foe[..., 0] = known
        foe[~known] = 0
        aid = self.aid(obs)
        ids = o["pet_id"]
        ids[:, :, 1, :, 3:5] = -1
        for k in range(5, 11):
            ids[:, :, 1, :, k] = np.where(known, ids[:, ::-1, 0, :, k], -1)
        o["sm_cnt"][:, :, 0, :, 4][ids[:, :, 0, :, 2] == 2098] = 0  # 记的是对手攻击面板，自己也看不到
        o["sm_cnt"][:, :, 1] = self.lc
        o["sm_cnt"][:, :, 1][~known] = 0
        hide = me[n, s, f["act"]]
        hide[..., 69] = (hide[..., STATUS] > 0).sum(-1) / 5
        hide[..., 70] = (hide[..., 12:18] != 0).sum(-1) / 6
        hide[..., COVER] *= ~cover[..., None]
        me[n, s, f["act"]] = hide
        me[..., 71] = cover[..., None]

        # 效果与印记：在场的全给；场下的只留它离场前我见过的那些编号
        x, e = o["fx"][:, :, 1], o["fx_id"][:, :, 1]
        slot = np.rint(x[..., 16] * 6).astype(np.int64)
        field = (slot == 0) & (e != 0)
        mark = np.where(field & (x[..., 5] == 0), e, 0)
        order = np.argsort(mark == 0, axis=-1, kind="stable")[..., :12]
        self.lf[n, s, fa] = np.take_along_axis(mark, order, -1)
        had = (self.lf[n[..., None], s[..., None], np.maximum(slot - 1, 0)] == e[..., None]).any(-1)
        ok = field | ((slot > 0) & had)
        x[~ok] = 0
        e[~ok] = 0

        g, sk = o["g"], o["sk"]
        g[:, :, 28] = 0  # 对方将被驱逐：没查到对应图标
        # 阵亡数一律按“只数 − 存活”算：引擎的累计数在实战推演里会记错（复活、强行推演），而胜负只看存活
        g[:, :, 22] = g[:, :, 7] - g[:, :, 8]
        g[:, :, 38] = g[:, :, 23] - g[:, :, 24]
        g[:, :, 51:55] *= (o["suit_id"][:, :, 1, 0] == SHENGTIAN)[..., None]  # 对手套装计数：只有“胜天之力”画了图标（35 号）
        sk[:, :, 1, ..., 1:4] = 0  # 对手 PP 看不到，用过几次由记忆给
        o["gem_id"][:, :, 1] = -1
        pp, clue = clues.show(self, o["sk_id"][:, :, 1], sk[:, :, 1, ..., 0] > 0, known)
        more = self.recall(f, known) | dict(pp=pp.reshape(w, 6, 5, 3), clue=clue.reshape(w, 6, -1), aid=aid.reshape(w, 9, 2))
        if out is None:
            out = {**{k: v.reshape(w, *v.shape[2:]) for k, v in o.items()}, **more}
        else:
            for k, v in more.items():
                out[k][:] = v
        self.blind(out, f)
        return out, f

    def blind(self, out, f):
        """对手阵亡时存一份输入；补位后的第一次出招换回这份，只有合法动作（和自己刚换上的那只）用新的。"""
        n, s = self.ix
        down = f["dead"][n, s, f["act"]]
        for k, v in out.items():
            if k not in self.held:
                self.held[k] = np.zeros((2 * self.total, *v.shape[1:]), v.dtype)
        at = 2 * self.lo
        i = np.flatnonzero(~f["act_phase"][:, None] & down[:, ::-1])
        for k, v in out.items() if len(i) else ():
            self.held[k][at + i] = v[i]
        i = np.flatnonzero(self.late)
        if len(i):
            me = self.held["pet"][at + i, 0]
            both = me[np.arange(len(i)), me[..., 2].argmax(-1), 3] > 0  # 自己当时也阵亡了
            for k, v in out.items():
                if k == "mask":
                    continue
                x = self.held[k][at + i]
                if k in OWN:
                    x[both, 0] = v[i[both], 0]
                v[i] = x

    def recall(self, f, known):
        """记忆部分的输出。known [N,2,6]：观看者眼里对手已亮相的精灵。"""
        n, s = self.ix
        self.last_on[n, s, f["act"]] = f["turn"][:, None]
        p = self.pm.copy()
        p[..., 3] = self.last_on > 0
        p[..., 2] = np.where(p[..., 3] > 0, (f["turn"][:, None, None] - self.last_on) / 20, 0)
        p[n, s, f["act"], 0] = np.maximum(p[n, s, f["act"], 0], 1 / 5)
        q = self.ps.copy()
        q[..., 3] = np.where(q[..., 0] > 0, (f["turn"][:, None, None, None] / 50 - q[..., 3]) * 2.5, 0)
        both = lambda x: np.stack((x, x[:, ::-1]), 2)
        p, q = both(p), both(q)
        p[:, :, 1][~known] = 0
        q[:, :, 1][~known] = 0
        w = 2 * self.n
        ev = np.stack((self.en, self.en[:, :, ::-1]), 1), np.stack((self.ei, self.ei[:, :, ::-1]), 1)
        return dict(
            mem=p.reshape(w, 2, 6, M),
            msk=q.reshape(w, 2, 6, 5, MS),
            ev=ev[0].reshape(w, K, 2, EV + 1),
            ev_id=ev[1].reshape(w, K, 2, 3).copy(),
            cand=self.cand[:, ::-1].reshape(w, 9).copy(),
            cmap=np.where(known, self.slot[:, ::-1], -1).astype(np.int8).reshape(w, 6),
        )
