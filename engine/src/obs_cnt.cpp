// 魂印、套装私有计数 → 观测。表里每行一个观测位，先后就是观测里的先后；C_SHOWN、C_SKIP 不占位，只说明为什么不给。
// 新写魂印时把用到的 p.v / p.w 都登记进来：tests/test_obs.py 会随机对局，发现没登记的非 0 槽就报错，并验证“不给”的槽清零后对局不变。
#include "obs_cnt.h"
#include <array>
#include <vector>
namespace seer {
namespace {
constexpr u8 V(int i) { return (u8)i; }
constexpr u8 W(int i) { return (u8)(CNT_W + i); }
constexpr CntF num(u8 s, float div, const char* n) { return {s, C_NUM, 0, div, n}; }
constexpr CntF on(u8 s, const char* n) { return {s, C_ON, 0, 1, n}; }
constexpr CntF eq(u8 s, int k, const char* n) { return {s, C_EQ, (i16)k, 1, n}; }
constexpr CntF bitf(u8 s, int k, const char* n) { return {s, C_BIT, (i16)k, 1, n}; }
constexpr CntF left(u8 s, int k, float div, const char* n) { return {s, C_LEFT, (i16)k, div, n}; }
constexpr CntF calc(u8 s) { return {s, C_SKIP, 0, 1, "回合开始或出手时重算"}; }
constexpr CntF past(u8 s) { return {s, C_SKIP, 0, 1, "只在记录的那一回合有效，决策时已过期"}; }
constexpr CntF shown(u8 s, const char* n) { return {s, C_SHOWN, 0, 1, n}; }
#define LAST_KIND(s) eq(s, 1, "上次用物理技能"), eq(s, 2, "上次用特殊技能"), eq(s, 3, "上次用属性技能")
#define ST_OF(s, n) CntF{s, C_ST, 0, 1, n "：编号"}, CntF{s, C_ST, 1, 1, n "：控制类"}, CntF{s, C_ST, 2, 1, n "：弱化类"}

struct Row { int id; std::vector<CntF> f; };
const std::vector<Row>& sm_rows() {
  static const std::vector<Row> R = {
    {1672, {calc(W(0))}},  // 恶鬼·图伽：回合开始时对手的异常数
    {1598, {on(W(0), "下次轮舞为偶数次"), on(W(1), "上回合使用过攻击技能"), calc(W(2)), calc(W(3))}},
    {1783, {calc(W(0)), calc(W(1)), calc(W(2))}},
    {1747, {calc(W(0))}},
    {1969, {calc(W(0))}},
    {1643, {calc(W(0))}},
    {2148, {calc(W(0))}},
    {1131, {num(V(0), 3, "已使用前几次攻击"), past(W(0))}},
    {1641, {num(V(0), 10, "已累计技能次数")}},
    {1563, {calc(W(0))}},
    {1028, {num(W(0), 4, "登场后致命概率已降低档数")}},
    {128, {on(V(0), "已首次登场"), left(V(1), 2, 3, "首次登场免控剩余回合（末一回合只到回合开始）"), on(V(2), "首次登场免控已结束"), on(W(0), "免死仍在")}},
    {396, {on(V(0), "免疫异常"), shown(V(1), "体力上限已提升：开局即为 1"), past(W(0)), calc(W(1))}},
    {410, {on(W(0), "本次在场出过手"), calc(W(1)), calc(W(2))}},
    {574, {num(V(0), 6, "神耀能量层数"), num(V(1), 1000, "记录的固定伤害"), on(V(2), "下次出手先制+3 并清空能量"), num(V(3), 1000, "对手上次造成的攻击伤害"), on(W(0), "本次在场出过手")}},
    {638, {num(V(0), 1000, "上次受到的攻击伤害"), on(V(1), "复活已用"), on(V(2), "神灵系中")}},
    {694, {num(V(0), 2, "登场控触发次数"), num(V(1), 100, "累计增伤%"), on(W(0), "下次攻击伤害提高 100%")}},
    {718, {on(V(0), "回满已触发"), calc(W(0)), calc(W(1))}},
    {722, {calc(W(0)), calc(W(1))}},
    {728, {on(W(0), "抵挡对手下次攻击"), calc(W(1))}},
    {748, {calc(W(0))}},
    {622, {{W(0), C_SKIP, 0, 1, "单次出手内的临时量，回合结束清空；自己倒下时会留着，换下即清"}, {W(1), C_SKIP, 0, 1, "同上"}}},
    {753, {on(V(0), "轮回已用"), on(W(0), "抵挡对手下次攻击"), on(W(1), "轮回待返回"), calc(W(2)), {W(3), C_SKIP, 0, 1, "战斗阶段结束时用完即清"}}},
    {782, {on(V(0), "免死已用"), past(W(0)), calc(W(1))}},
    {817, {calc(W(0))}},
    {821, {on(V(0), "已首次登场"), left(V(0), 1, 2, "首次登场效果剩余回合")}},
    {828, {on(W(1), "魂印给的护盾还在"), calc(W(0))}},
    {832, {eq(W(0), 1, "上次用技能 1"), eq(W(0), 2, "上次用技能 2"), eq(W(0), 3, "上次用技能 3"), eq(W(0), 4, "上次用技能 4"), eq(W(0), 5, "上次用第五技能"), num(W(1), 100, "阵亡带来的增伤%"), num(W(2), 2, "剩余减伤次数"), on(W(3), "下次攻击强化"), on(W(6), "登场收益已结算"), calc(W(4))}},
    {841, {on(V(0), "已首次登场"), left(V(0), 1, 2, "首次登场效果剩余回合"), on(W(0), "弹控未触发，待降能力"), past(W(1))}},
    {847, {on(W(0), "回合开始时附加害怕"), calc(W(1))}},
    {849, {on(V(0), "已登场过"), on(V(1), "下次登场不削弱")}},
    {879, {on(V(0), "免死已用"), left(W(0), 0, 1, "免死顺延到本回合")}},
    {881, {on(V(0), "免死已用"), left(W(0), 0, 1, "免死顺延到本回合"), past(W(1))}},
    {909, {eq(W(0), 2, "免疫异常和能力下降持续到下次回合开始")}},
    {959, {calc(W(0))}},
    {968, {on(V(0), "已首次登场"), left(W(0), 0, 1, "本回合攻击先制+1 且必暴")}},
    {987, {num(V(0), 4, "自然祝福层数"), on(V(1), "已首次登场")}},
    {1014, {num(W(0), 4, "本次在场使用攻击技能次数")}},
    {1016, {past(W(0)), calc(W(1)), past(W(2)), past(W(3))}},
    {1017, {on(V(0), "重生机会已用"), calc(W(0)), {W(1), C_SKIP, 0, 1, "单次出手内的临时量"}}},
    {1030, {left(W(0), 0, 1, "本回合增伤与吸血翻倍"), on(W(1), "对手下次属性技能必定失效")}},
    {1061, {num(V(0), 1000, "辛的体力"), on(V(2), "辛已召唤"), on(V(3), "荒神融合"), on(V(5), "辛的印记已用"), {V(1), C_SKIP, 0, 1, "辛的死亡回合：只区分当回合，决策时已过"}, calc(W(0)), calc(W(1))}},
    {1204, {past(W(0))}},
    {1209, {num(V(0), 5, "增伤连续未触发次数"), calc(W(0))}},
    {1218, {calc(W(0))}},
    {1241, {on(V(0), "横扫千军已触发"), calc(W(0))}},
    {1246, {calc(W(0))}},
    {1253, {on(V(0), "已打过首次攻击"), on(W(0), "本次登场首次攻击未打"), calc(W(1)), calc(W(2))}},
    {1260, {num(V(0), 2, "登场次数"), on(W(0), "神圣雷电待发")}},
    {1356, {LAST_KIND(W(0)), calc(W(1)), past(W(2))}},
    {1357, {left(W(1), 0, 1, "本回合先制+1"), calc(W(0))}},
    {1409, {on(V(0), "孤身登场，受固定百分比伤害-25%"), calc(W(0))}},
    {1410, {past(W(0))}},
    {1499, {past(W(0))}},
    {1509, {past(W(0))}},
    {1579, {calc(W(0))}},
    {1620, {calc(W(0))}},
    {1638, {num(V(0), 7, "龙胆层数"), left(W(3), 0, 1, "本回合命中降 6 项"), on(W(2), "待给 2 回合免疫"), past(W(0)), past(W(1)), past(W(4)), calc(W(5))}},
    {1639, {{W(2), C_IFLEFT, W(3), 100, "本回合固定百分比减伤%"}, left(W(4), 0, 1, "本回合免疫弱化类异常"), shown(W(3), "并入上面的减伤项"), past(W(0)), past(W(1))}},
    {1678, {num(V(1), 6, "永昌玺方数"), num(W(1), 7, "八方无人来朝剩余回合"), num(W(2), 6, "君临天下剩余回合"), on(W(3), "本次在场已开启过君临天下"), on(V(0), "已首次登场"), left(V(2), 1, 1, "对手上回合主动切换过"), on(V(3), "1906 已用，之后无效"), num(W(0), 6, "上次回合开始时的方数（免控等按它算，到下次回合开始）")}},
    {1716, {past(W(0))}},
    {1718, {calc(W(0))}},
    {1723, {bitf(W(2), 0, "拥君之盾"), bitf(W(2), 1, "绝缘之罩"), on(W(1), "本回合开始时双开"), on(V(2), "双防已改"), num(V(0), 500, "原防御"), num(V(1), 500, "原特防"), past(W(0))}},
    {1724, {bitf(V(0), 0, "红色龙鳞"), bitf(V(0), 1, "黄色龙鳞"), bitf(V(0), 2, "蓝色龙鳞"), num(W(0), 3, "白色龙鳞剩余回合"), bitf(V(1), 0, "红色龙鳞已触发待消失"), bitf(V(1), 1, "黄色龙鳞已触发待消失"), bitf(V(1), 2, "蓝色龙鳞已触发待消失"), on(V(2), "白色龙鳞得过（第五解封）"), on(V(3), "已首次登场"), num(W(1), 16, "白色龙鳞本回合已挡项目")}},
    {1727, {num(V(0), 3, "北冥狂刃剩余回合"), num(V(1), 1000, "上次击败对手回合的攻击伤害"), eq(V(2), 2, "无罔形态"), eq(V(2), 3, "威破形态")}},
    {1730, {calc(W(0))}},
    {1735, {on(W(1), "本次登场首个战斗阶段已结束"), calc(W(0))}},
    {1736, {on(W(2), "减伤已改为增伤"), calc(W(0)), calc(W(1)), calc(W(3))}},
    {1745, {left(W(0), 1, 2, "登场效果剩余回合")}},
    {1756, {on(V(0), "已首次登场")}},
    {1764, {on(V(0), "邪魇形态"), on(W(0), "下次攻击强化"), num(V(1), 1000, "对手上回合造成的攻击伤害")}},
    {1791, {num(V(0), 12, "空妄诗章数"), on(V(2), "空元之渎已触发"), on(V(3), "下次击败对手后回满"), num(V(4), 9, "铭文层数"), past(V(5)), calc(W(0)), calc(W(1))}},
    {1805, {num(V(0), 2, "命起相对 2 的增减"), {V(5), C_MANY, 7, 5, "待转移给下一只对手的异常数"}, {V(12), C_DROPS, 0, 6, "待转移的能力下降级数"}, shown(V(6), "并入待转移异常数"), shown(V(7), "同上"), shown(V(8), "同上"), shown(V(9), "同上"), shown(V(10), "同上"), shown(V(11), "同上"), shown(V(13), "并入待转移能力下降"),
            {V(2), C_SKIP, 0, 1, "队友下场时重写"}, {V(3), C_SKIP, 0, 1, "队友下场时重写"}, {V(4), C_SKIP, 0, 1, "队友下场时重写"}}},
    {1806, {calc(V(0))}},
    {1810, {on(W(1), "受固定百分比伤害-60% 持续到下次回合开始"), on(W(2), "固定百分比伤害+30% 持续到下次回合开始"), calc(W(0))}},
    {1824, {past(W(0))}},
    {1825, {num(V(0), 3, "灵茉之芯层数"), eq(W(0), 2, "免疫异常和能力下降持续到下次回合开始")}},
    {1829, {num(V(0), 20, "战意层数"), on(V(1), "命运庇护")}},
    {1839, {calc(W(0)), calc(W(1))}},
    {1841, {past(W(0))}},
    {1844, {num(V(1), 1000, "登场时体力上限"), {V(0), C_SKIP, 0, 1, "没有代码写入"}}},
    {1845, {bitf(W(0), 0, "构造 1"), bitf(W(0), 1, "构造 2"), bitf(W(0), 2, "构造 3"), bitf(W(0), 3, "构造 4"), on(W(3), "下次出手获得构造"), calc(W(1)), calc(W(2))}},
    {1847, {past(W(0)), past(W(1))}},
    {1848, {on(V(0), "免死已用"), {W(0), C_SKIP, 0, 1, "单次扣血内的临时量"}}},
    {1862, {num(V(2), 6, "万相乖离层数"), calc(W(1)), calc(W(2)), calc(W(3))}},
    {1878, {past(W(0))}},
    {1879, {num(V(0), 12, "星盘刻数"), on(V(1), "覆宙星回中"), on(W(2), "本回合减伤 99%"), on(W(1), "本回合结束后获得星赐或星哲"), on(W(0), "本回合结束后星盘+1")}},
    {1898, {left(W(1), 0, 1, "本回合先制+1"), left(W(2), 0, 1, "本回合附加 350 固伤"), calc(W(0))}},
    {1905, {calc(W(0)), past(W(1))}},
    {1914, {num(V(0), 1000, "上次回合开始时体力"), on(W(2), "有上次体力记录"), bitf(W(0), 0, "下次属性技能是第二种"), on(W(3), "免疫异常持续到下次回合开始"), shown(W(1), "登场后恒为 1")}},
    {1919, {on(V(0), "攻击无效已失效")}},
    {1930, {num(V(0), 7, "已用掉的神羽数")}},
    {1932, {num(W(0), 500, "登场护盾剩余值"), {W(1), C_SKIP, 0, 1, "回合开始时重置"}}},
    {1940, {num(V(1), 5, "命运晨星数"), on(V(0), "免秒杀已用"), on(V(3), "压轴已触发"), on(V(4), "第五技能已转化"), {V(2), C_SEG, 0, 1, "本回合进入异常的护盾已触发"}, num(V(5), 280, "宿命之佑给的护盾"), num(V(6), 280, "宿命之佑给的护罩")}},
    {1953, {on(W(0), "免疫异常和能力下降持续到下次回合开始"), on(W(2), "战斗阶段结束时消回合"), calc(W(1))}},
    {1959, {on(W(0), "抵挡下次致命一击"), calc(W(1)), calc(W(2))}},
    {1966, {num(V(0), 4, "雷辰点亮数"), {V(1), C_POS, 1, 4, "技能 1 的点亮次序"}, {V(1), C_POS, 2, 4, "技能 2 的点亮次序"}, {V(1), C_POS, 3, 4, "技能 3 的点亮次序"}, {V(1), C_POS, 4, 4, "技能 4 的点亮次序"}, num(V(5), 3, "觉醒剩余回合"), on(W(1), "出手后全部技能 PP+1"), shown(V(2), "并入点亮次序"), shown(V(3), "同上"), shown(V(4), "同上"), past(W(0))}},
    {1967, {eq(V(0), 1, "邪之道"), eq(V(0), 2, "天之道"), eq(V(0), 3, "武道被消除"), on(V(1), "武道逆转"), num(V(2), 1000, "累计抵挡的伤害"), num(V(3), 3, "本周期衍化次数"), num(V(4), 3, "衍化时强化的剩余次数"), num(V(6), 10, "在场回合数"), {V(8), C_FOETIME, V(7), 3, "对手当前精灵连续在场回合数"}, shown(V(7), "对手标识，并入上一项")}},
    {1971, {num(V(0), 3, "寂杀之魄层数"), calc(W(0)), calc(W(1))}},
    {1972, {num(V(6), 10, "魔王咒怨层数"), left(W(0), 0, 1, "登场效果本回合生效"), past(W(1)), past(W(2)), past(W(3))}},
    {1973, {num(V(0), 10, "累计层数"), calc(W(0))}},
    {1985, {num(V(0), 4, "封邪之嶂层数"), num(W(1), 400, "吸取来的护盾（最高 400）"), calc(W(0)), shown(W(2), "护盾总量已显示"), shown(W(3), "同上"), shown(W(4), "同上")}},
    {1987, {num(V(0), 100, "算力"), on(W(0), "算力限制中")}},
    {1999, {num(W(0), 3, "登场效果已衰减次数"), shown(W(1), "在场时恒为 1"), calc(W(2)), calc(W(3))}},
    {2005, {num(V(0), 5, "逆命之威层数"), LAST_KIND(W(0)), num(W(1), 100, "阵亡带来的增伤%"), num(W(2), 3, "消回合并必暴的剩余次数"), num(W(3), 3, "抵挡致命一击的剩余次数"), num(W(4), 3, "伤害减半的剩余次数"), num(W(5), 3, "荒古之慑加层"), num(W(6), 3, "解除衍化异常的剩余次数"), bitf(W(7), 3, "受固定百分比伤害减半持续到下次回合开始"), calc(V(1))}},
    {2009, {num(V(0), 5, "武诛回合数"), calc(W(0))}},
    {2028, {on(V(1), "金祖之龍已阵亡"), on(V(2), "玄源之㡣已阵亡"), num(W(0), 1000, "本次登场可得护盾"), shown(V(0), "已初始化标记")}},
    {2033, {past(W(0)), past(W(1))}},
    {2038, {num(W(1), 4, "唱词 1 句数"), num(W(2), 4, "唱词 2 句数"), num(W(3), 4, "唱词 3 句数"), num(W(4), 4, "唱词 4 句数"), calc(W(0)), calc(W(5)), calc(W(6)), calc(W(7))}},
    {2050, {calc(W(0))}},
    {2051, {num(V(0), 5, "旧日之晷层数"), {V(1), C_SINCE, 0, 10, "对手本次在场回合数"}, LAST_KIND(W(0)), num(W(3), 5, "本次在场已无效次数"), num(W(4), 5, "额外无效次数"), num(W(5), 5, "本次在场已回满次数"), on(W(6), "本次在场得过日晷"), calc(W(1)), past(W(2)), past(W(7))}},
    {2059, {num(W(0), 5, "百天浮世络剩余回合"), num(W(1), 1000, "期间受到的伤害"), eq(W(2), 1, "怀生菩怜态"), eq(W(2), 2, "拒赦怒威态")}},
    {2072, {num(W(0), 5, "宁界之律道数"), on(V(0), "曾满 5 道")}},
    {2079, {on(V(0), "黯穹之尘"), eq(W(0), 1, "对手上次用物理技能"), eq(W(0), 2, "对手上次用特殊技能"), eq(W(0), 3, "对手上次用属性技能"), on(W(1), "战斗阶段结束时得黯穹之尘"), calc(W(2)), calc(W(3))}},
    {2080, {num(V(1), 5, "群芳层数"), num(V(0), 1000, "群辉消耗时记录的伤害"), num(W(0), 5, "本次在场闪避次数"), num(W(1), 5, "攻击增伤层数"), num(W(2), 5, "固定百分比增伤层数"), on(W(4), "群辉加护")}},
    {2085, {num(V(0), 8, "2472 倍数指数"), left(W(1), 0, 2, "魑剩余回合"), left(W(2), 0, 2, "魅剩余回合"), left(W(3), 0, 2, "魍剩余回合"), left(W(4), 0, 2, "魉剩余回合"), on(W(0), "对手登场时处于诅咒"), on(W(5), "2473 已用")}},
    {2090, {num(V(0), 6, "天风强化次数"), past(W(0))}},
    {2093, {num(V(0), 3, "九劫之痕层数"), num(V(1), 3, "百炼之炎层数"), bitf(W(1), 0, "有异常刚转成雷解"), bitf(W(1), 1, "有异常刚转成烧伤"), calc(W(0)), calc(W(2))}},
    {2097, {num(W(1), 3, "2505 已附加次数"), calc(W(0))}},
    {2098, {on(V(0), "上回合有精灵受到真实伤害"), on(V(1), "上回合受到攻击伤害"), on(V(2), "上回合被清过 PP"), on(V(3), "本回合已被清过 PP"), num(V(4), 1000, "上次受击时对手的攻击能力值"), ST_OF(V(5), "记录的异常"), bitf(V(6), 0, "免疫能力下降"), bitf(V(6), 1, "免疫异常"), bitf(V(6), 2, "免疫百分比伤害"), bitf(V(6), 3, "免疫固定伤害")}},
    {2101, {{W(0), C_IFLEFT, W(1), 10, "本回合已响应次数"}, shown(W(1), "并入上一项")}},
    {2117, {num(V(0), 1000, "记录的体力上限"), num(V(1), 10, "回血效果已触发次数")}},
    {2121, {num(V(0), 6, "神圣之霆层数"), on(V(2), "6 层下场保留"), on(V(1), "本场触发过麻痹"), num(W(0), 6, "剩余次数：对手攻击转麻痹"), num(W(1), 6, "剩余次数：对手属性技能麻痹"), num(W(2), 6, "剩余次数：对手未出手"), calc(W(3))}},
    {2125, {num(V(6), 1000, "场下累计受到的伤害")}},
    {2128, {eq(V(0), 1, "正气"), eq(V(0), 2, "邪气"), bitf(V(1), 0, "信仰者：第 1 只"), bitf(V(1), 1, "信仰者：第 2 只"), bitf(V(1), 2, "信仰者：第 3 只"), bitf(V(1), 3, "信仰者：第 4 只"), bitf(V(1), 4, "信仰者：第 5 只"), bitf(V(1), 5, "信仰者：第 6 只"), num(V(2), 1000, "法之意念"), num(V(3), 1000, "待附加的固定伤害"), calc(W(0))}},
    {2139, {num(V(0), 5, "执行者架数"), {V(2), C_WAIT, 0, 5, "源式阵列还要等几回合"}, num(V(3), 4, "源式阵列触发次数"), on(V(4), "本回合结束时摧毁 1 架"), shown(V(1), "执行者架数×8"), {W(0), C_SKIP, 0, 1, "回合结束后用完即清"}}},
    {2141, {num(V(6), 1000, "场下累计受到的伤害"), past(W(0)), past(W(1))}},
    {2144, {num(V(1), 5, "气吞山河层数"), on(V(3), "永久真武帝"), shown(V(0), "开局即为 1"), past(V(2)), past(W(0))}},
    {2146, {num(V(0), 4, "雷辰数"), on(V(1), "低体力回满已用"), num(V(2), 3, "觉醒剩余回合"), {W(1), C_FOEAT, 0, 1, "下次攻击秒杀对手当前精灵"}, num(W(1), 6, "待秒杀的是对手第几只"), calc(W(0)), calc(W(2))}},
    {2147, {on(V(0), "胜之道"), left(V(2), 0, 1, "有上回合伤害记录"), {V(1), C_IFLEFT, V(2), 1000, "上回合双方攻击伤害合计"}, left(W(0), 0, 1, "本回合攻击先制+2"), left(W(1), 0, 1, "本回合减伤 50%"), left(W(2), 0, 1, "本回合恢复 30%")}},
    {2149, {on(V(0), "当前为副位形态"), on(V(1), "副位已接替"), num(V(4), 1000, "副位体力"), {V(5), C_SUBPP, 0, 10, "副位技能 1 PP"}, {V(6), C_SUBPP, 1, 10, "副位技能 2 PP"}, {V(7), C_SUBPP, 2, 10, "副位技能 3 PP"}, {V(8), C_SUBPP, 3, 10, "副位技能 4 PP"}, {V(9), C_SUBPP, 4, 10, "副位第五技能 PP"}, num(V(2), 300, "离下次附加控制的累计伤害"), {W(0), C_SKIP, 0, 1, "单次出手内的临时量"}}},
    {2150, {num(V(0), 4, "弥沦之镜面数"), num(V(1), 500, "累计点数"), calc(W(0)), {W(1), C_SKIP, 0, 1, "单次出手内的临时量"}, {W(2), C_SKIP, 0, 1, "单次出手内的临时量"}}},
    {2162, {num(V(0), 4, "神魂之器记录数"), num(W(1), 4, "本回合不限 PP 的技能位数"), on(W(0), "已变为神灵系"), calc(W(3))}},
    {2172, {num(W(1), 4, "洞天机点数"), num(W(2), 3, "变天机剩余回合"), left(V(3), 1, 1, "上回合攻击被免疫"), left(V(5), 0, 1, "正在记录对手附加的异常"), ST_OF(V(4), "循天机记录的异常"), calc(W(0))}},
    {2176, {num(W(2), 3, "上次攻击的致命一击来源数"), on(W(3), "上次攻击含狂怒之雷"), on(W(4), "2639 本次在场已用"), num(W(5), 1000, "延后的鸣銮之罚每次伤害"), num(W(6), 3, "延后的鸣銮之罚次数"), calc(W(0)), calc(W(1))}},
#include "obs_e1.inc"
#include "obs_e2.inc"
#include "obs_j1.inc"
#include "obs_j2.inc"
#include "obs_j3.inc"
  };
  return R;
}
const std::vector<Row>& suit_rows() {                                                 // 套装 eq；称号没有计数
  static const std::vector<Row> R = {
    {387, {left(0, 0, 1, "本回合开始时令对手麻痹")}},
    {391, {num(1, 30, "免控概率"), on(2, "攻击伤害减免待用"), on(3, "固定百分比伤害减免待用"), shown(0, "在场时恒为 1")}},
    {393, {num(0, 4, "本次在场攻击次数")}},
    {404, {on(4, "对手恢复体力-30% 持续到下次回合开始")}},
    {427, {left(4, 0, 1, "本回合闪避")}},
    {429, {on(4, "下次攻击+40%"), left(6, 0, 1, "本回合攻击后附加百分比伤害"), past(5)}},
    {435, {num(0, 10, "胜天之力层数")}},
    {437, {calc(0)}},
    {442, {calc(0)}},
    {446, {past(4)}},
    {447, {calc(0)}},
    {462, {num(0, 40, "护罩带来的额外增伤%"), num(1, 25, "百分比减伤%，下次回合开始时重算")}},
    {476, {num(0, 6, "本次在场已触发抗性次数")}},
  };
  return R;
}
struct Index {                                                                        // 编号 → 表项
  CntDef sm[NSM]{}, suit[TITLE0]{};
  Index() { for (const Row& r : sm_rows()) sm[r.id] = {r.f.data(), (int)r.f.size()}; for (const Row& r : suit_rows()) suit[r.id] = {r.f.data(), (int)r.f.size()}; }
};
const Index& index() { static const Index I; return I; }
const Index& IX = index();                                                            // 载入库时建好，之后只读

inline float clip(float x) { return x > 10 ? 10 : x < -10 ? -10 : x; }
template <class Get> inline float eval(const CntF& f, const B& b, const Side* foe, const Pet* p, bool hide, Get x) {
  const int v = x(f.slot); const int now = b.turn;                                    // 决策时 b.turn 已经是即将进行的回合
  switch (f.op) {
    case C_NUM: return clip((float)v / f.div);
    case C_ON: return v != 0;
    case C_EQ: return v == f.arg;
    case C_BIT: return (float)(v >> f.arg & 1);
    case C_LEFT: return v ? (float)std::max(0, v + f.arg - now + 1) / f.div : 0;
    case C_IFLEFT: return x(f.arg) >= now ? clip((float)v / f.div) : 0;
    case C_SINCE: return clip((float)(now - std::max(1, v)) / f.div);
    case C_WAIT: return (float)std::max(0, v - now) / f.div;
    case C_SEG: return v >= now * 2;
    case C_FOEAT: return foe && v == foe->act + 1;
    case C_FOETIME: return foe && x(f.arg) == foe->act * 16 + foe->P().enters + 1 ? clip((float)v / f.div) : 0;
    case C_POS: for (int i = 0; i < 4; i++) if (x(f.slot + i) == f.arg) return (float)(i + 1) / f.div; return 0;
    case C_ST: return !v ? 0 : f.arg == 0 ? (float)v / (float)(int)N_STATUS : (float)((f.arg == 1 ? ST_CTRL : ST_WEAK) >> (v - 1) & 1);
    case C_SUBPP: return hide && !(p->sk_seen >> f.arg & 1) ? 0 : (float)v / f.div;
    case C_MANY: { int n = 0; for (int i = 0; i < f.arg; i++) n += x(f.slot + i) != 0; return (float)n / f.div; }
    case C_DROPS: { int n = 0; for (int i = 0; i < 6; i++) n += x(f.slot + i / 3) >> (3 * (i % 3)) & 7; return (float)n / f.div; }
  }
  return 0;
}
}  // namespace
static const char* IRW_[] = {"第 1 条递增已加次数", "第 2 条递增已加次数", "第 3 条递增已加次数", "第 4 条递增已加次数"};
static const char* IRV_[] = {"第 1 条限次已用", "第 2 条限次已用", "第 3 条限次已用", "第 4 条限次已用", "第 5 条限次已用", "第 6 条限次已用"};
// 按原文条目执行的魂印（fx_ir.cpp）：前面是各条“每次增加”已经加了几次，后面是各条限次效果用过几次
static CntDef ir_counters(int sm) {
  static const auto G = [] { std::array<std::array<std::vector<CntF>, 7>, 5> g; for (int s = 0; s < 5; s++) for (int l = 0; l < 7; l++) { for (int i = 0; i < s; i++) g[(size_t)s][(size_t)l].push_back(num(W((u8)i), 5, IRW_[i])); for (int i = 0; i < l; i++) g[(size_t)s][(size_t)l].push_back(num(V((u8)i), 2, IRV_[i])); } return g; }();
  int s = 0; const int l = ir_slots(sm, s); const auto& v = G[(size_t)s][(size_t)l]; return {v.data(), (int)v.size()};
}
CntDef sm_counters(int sm) { if (sm <= 0 || sm >= NSM) return {}; return IX.sm[sm].n || !ir_sm_used(sm) ? IX.sm[sm] : ir_counters(sm); }
CntDef suit_counters(int suit) { return suit > 0 && suit < TITLE0 ? IX.suit[suit] : CntDef{}; }
void put_sm_counters(const B& b, int side, const Pet& p, bool hide, float* o, int cap) {
  const CntDef d = sm_counters(p.sm); int k = 0; const Side* foe = &b.s[1 - side];
  for (int i = 0; i < d.n && d.f[i].op < C_SHOWN && k < cap; i++) o[k++] = eval(d.f[i], b, foe, &p, hide, [&](int s) { return s < CNT_W ? (int)p.v[s] : (int)p.w[s - CNT_W]; });
}
void put_suit_counters(const B& b, const Side& s, float* o, int cap) {
  const CntDef d = suit_counters(s.suit); int k = 0;
  for (int i = 0; i < d.n && d.f[i].op < C_SHOWN && k < cap; i++) o[k++] = eval(d.f[i], b, nullptr, nullptr, false, [&](int x) { return (int)s.eq[x]; });
}
}  // namespace seer
