// C 接口：批量环境（零拷贝写入调用方缓冲）、单局调试读写、静态表导出。字段含义见 engine/docs/接口.md
#include "obs_cnt.h"
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <immintrin.h>
#include <thread>
#include <vector>
using namespace seer;

// ───────── 观测维度（Python 端用 seer_dim 读取） ─────────
enum { OG = 62, OP = 83, OI = 12, OSK = 10, NFXO = 24, OFX = 17, OCN = 12 };
struct Buf {                                                            // g 为空则只写掩码、奖励等，不写观测；否则 g～fx_id 必须都给
  void* g;         // [N,2,OG]          以下四个浮点数组为 float32，half=1 时为 float16
  void* pet;       // [N,2,2,6,OP]      第 3 维 0=自己 1=对手
  int16_t* pet_id; // [N,2,2,6,OI]      精灵下标、属性下标、魂印号、特性（种类×16+参数）、特质编号-400、6 个单项抗性的异常编号+1（0=空位）、保留；未知为 -1
  void* sk;        // [N,2,2,6,5,OSK]
  int16_t* sk_id;  // [N,2,2,6,5]       技能下标；未知为 -1，空位为 0
  void* fx;        // [N,2,2,NFXO,OFX]
  int16_t* fx_id;  // [N,2,2,NFXO]      效果编号，0=空
  uint8_t* mask;   // [N,2,N_ACT]
  float* rew;      // [N,2]
  uint8_t* done;   // [N]
  int32_t* info;   // [N,8]  winner、回合、决策步数、存活0、存活1、房主、队伍0、队伍1（done 时为刚结束的一局，否则为当前局）
  int16_t* suit_id;// [N,2,2,2]         套装、称号（EQ 下标，双方公开；0=无）
  int16_t* gem_id; // [N,2,2,6,5]       技能宝石 category；0=无，未知为 -1
  void* sm_cnt;    // [N,2,2,6,OCN]     魂印计数，含义随魂印号变化，见 obs_cnt.cpp；可为空（不写）
};
struct Opt { i32 mode, max_turn, allow_pass, det, info, auto_reset, st_min, st_max; float w_hp, w_ko, w_win; i32 crit_res_def; i32 half; i32 items, flee; i32 foe_stats /*1=对手的五项能力值也给（游戏里看不到）*/; i32 pots; };

static void obs_pet(const Side& s, const Pet& p, int i, bool own, bool known, bool full, bool stats, float* o, int16_t* id) {
  memset(o, 0, sizeof(float) * OP);
  for (int k = 0; k < OI; k++) id[k] = -1;
  if (p.def < 0) return;
  o[0] = 1; o[1] = known; o[2] = i == s.act; o[3] = p.gone ? 2 : p.dead; o[4] = own;
  if (!known) return;
  id[0] = p.def; id[1] = p.type; id[2] = p.sm; id[3] = own || full ? (int16_t)((p.trait & 255) * 16 + (p.trait >> 8)) : (int16_t)-1;
  o[5] = p.hpmax ? (float)p.hp / p.hpmax : 0; o[6] = p.hp / 1000.f; o[7] = p.hpmax / 1000.f; o[8] = p.enters > 0; o[9] = p.fresh != 0; o[10] = p.def == 0; o[11] = p.revived > 0;
  if (i == s.act) for (int k = 0; k < 6; k++) o[12 + k] = p.stage[k] / 6.f;
  if (stats) for (int k = 0; k < 5; k++) o[18 + k] = p.st[k] / 500.f;
  o[23] = (p.stmask & ST_CTRL) != 0; o[24] = (p.stmask & ST_WEAK) != 0;
  static const i8 MAP[N_STATUS] = {25,26,27,-1,28,29,30,31,32,33,34,35,36,37,38,39,40,-1,-1,41,42,43,44,45,46,72,73,47,48,49,50,51,52,53,74,54,76,77,75,55,78,79,80,82,81};   // 每种异常独占一格；72～82 是后加的
  for (u64 m = p.stmask; m; m &= m - 1) { int k = __builtin_ctzll(m); if (MAP[k] >= 0) o[(int)MAP[k]] = std::min(1.f, p.status[k] / 5.f); }
  if (!own && !full) return;                                                            // 以下是养成配置：六种抗性、特性星级、单项异常抗性、特质
  const i8 R[6] = {p.r_crit, p.r_fix, p.r_pct, p.r_ctl, p.r_weak, p.r_all}; for (int k = 0; k < 6; k++) o[56 + k] = R[k] / 100.f;
  o[62] = p.trait ? p.trait_lv / 5.f : 0; id[4] = p.tz;
  for (int k = 0; k < 6; k++) { const bool on = p.rs_v[k] | p.rs_id[k]; id[5 + k] = on ? (int16_t)(p.rs_id[k] + 1) : (int16_t)0; o[63 + k] = p.rs_v[k] / 100.f; }
  id[11] = 0;
}
static void obs_sk(const Side& s, const Side& foe, const Pet& p, int i, bool own, bool known, int info, float* o, int16_t* id, u8 seal) {
  for (int k = 0; k < 5; k++, o += OSK) {
    memset(o, 0, sizeof(float) * OSK);
    if (p.def < 0) { id[k] = -1; continue; }
    bool kn = own || info >= 2 || (known && (p.sk_seen >> k & 1)); id[k] = kn ? p.sk[k] : -1; if (!kn || !p.sk[k]) continue;
    if (!own && info < 2 && SK[p.sk[k]].id < STONE0) id[k] = (int16_t)(p.sk[k] - ((STONE0 - SK[p.sk[k]].id) & 7));      // 对手的技能石：只看得到系别、等级、类别，是不是完美、哪种完美不给
    const SkillDef& d = SK[p.sk[k]];
    o[0] = 1; o[1] = p.ppmax[k] ? (float)p.pp[k] / p.ppmax[k] : 0; o[2] = p.pp[k] / 10.f; o[3] = p.pp[k] > 0 && !(i == s.act && (seal >> k & 1)); o[4 + d.cat] = 1; o[7] = d.power / 200.f;
    o[8] = d.cat == ATTR ? 0 : type_mul(d.type, foe.pet[foe.act].type) / 4.f; o[9] = std::min<int>(p.used[k], 10) / 10.f;
  }
}
// 效果的绑定参数里有画面上看不到的量（绝对体力、PP、能力值）时，对不该知道的一方清零。
// own=1：持有方的视角里清（参数记的是对手的东西）；own=0：对手的视角里清。
static constexpr struct { i16 eid; u8 own, mask; } FX_SECRET[] = {
  {4512, 0, 0x01},   // 星执者：消逝时的最大体力
  {5020, 0, 0x7f},   // 斯布林蒂链接交接：上限、体力、5 个 PP
  {5456, 0, 0x01},   // 苍茫树海：最大体力的 21%
  {2213, 0, 0x01},   // 消耗的体力按比例记下
  {4128, 0, 0x01},   // 回血量折算的固定伤害（反推最大体力）
  {2312, 0, 0x01},   // 同上
  {5018, 1, 0x01},   // 鬼火缠绕：施加者的攻击能力值
  {5431, 1, 0x1f},   // 对手出手前的 5 个 PP
};
static void obs_fx(const Side& s, bool all, bool own, bool full, float* o, int16_t* id) {   // all=0：还没亮相的对手精灵身上带着什么不给
  int k = 0;
  for (int bench = 0; bench < 2; bench++) for (int i = 0; i < s.nfx && k < NFXO; i++) {          // 先在场精灵和己方身上的，再场下精灵带着的（换下后保留的印记等）
    const Timed& t = s.fx[i]; if (!t.eid || (t.who >= 0 && t.who != s.act) != bench) continue;
    if (bench && (!alive(s.pet[(int)t.who]) || !(all || s.pet[(int)t.who].seen))) continue;
    id[k] = t.eid; float* x = o + k * OFX; k++;
    u8 secret = 0; if (!full) for (const auto& h : FX_SECRET) if (h.eid == t.eid && h.own == own) secret = h.mask;
    x[0] = 1; x[1] = t.turns < 0 ? 0 : std::min<int>(t.turns, 10) / 5.f; x[2] = t.cnt < 0 ? 0 : std::min<int>(t.cnt, 10) / 5.f; x[3] = !!(t.fl & TF_ROUND); x[4] = !!(t.fl & TF_DELAY); x[5] = t.who < 0; x[6] = !!(t.fl & TF_MARK); x[7] = t.fl & TF_LOCK ? 1.f : t.fl & TF_FOE ? .5f : 0.f;
    for (int j = 0; j < 7; j++) x[8 + j] = secret >> j & 1 ? 0.f : std::clamp(t.a[j] / 100.f, -10.f, 10.f);
    x[15] = secret & 1 ? 0.f : std::clamp<int>(t.a[0], -20, 20) / 5.f;
    if (!full && !own && (t.eid == 4628 || t.eid == 4222)) { int m = 0; for (int i = 0; i < s.n; i++) m |= s.pet[i].seen << i; m &= t.a[0]; x[8] = m / 100.f; x[15] = std::min(m, 20) / 5.f; }   // 记的是第几只：没亮相的不给
     x[16] = bench ? (t.who + 1) / 6.f : 0.f;     // 第 1 个参数（多为层数）放大一份；所属场下精灵
  }
  memset(o + k * OFX, 0, sizeof(float) * OFX * (NFXO - k)); memset(id + k, 0, sizeof(int16_t) * (NFXO - k));
}
// 每个视角先在线程私有的小缓冲（一级缓存内）拼好，再流式写到大缓冲：省掉“先读后写”，环境数多时快数倍
struct alignas(64) Scratch { float g[OG], pet[12 * OP], sk[60 * OSK], fx[2 * NFXO * OFX], cn[12 * OCN]; };
static thread_local Scratch SC;
static void put(const float* x, void* base, size_t at, int n, bool half) {
#if defined(__AVX2__) && defined(__F16C__)
  if (half) {
    char* d = (char*)base + at * n * 2; int i = 0; const bool nt = !((uintptr_t)d & 15);
    for (; i + 8 <= n; i += 8) { __m128i v = _mm256_cvtps_ph(_mm256_loadu_ps(x + i), 0); if (nt) _mm_stream_si128((__m128i*)(d + i * 2), v); else _mm_storeu_si128((__m128i*)(d + i * 2), v); }
    if (i < n) { float t[8] = {}; memcpy(t, x + i, sizeof(float) * (n - i)); alignas(16) char o[16]; _mm_store_si128((__m128i*)o, _mm256_cvtps_ph(_mm256_loadu_ps(t), 0)); memcpy(d + i * 2, o, (size_t)(n - i) * 2); }
    return;
  }
  char* d = (char*)base + at * n * 4; int i = 0;
  if (!((uintptr_t)d & 31)) { for (; i + 8 <= n; i += 8) _mm256_stream_ps((float*)(d + i * 4), _mm256_loadu_ps(x + i)); }
  if (i < n) memcpy(d + i * 4, x + i, sizeof(float) * (n - i));
#else
  if (half) { for (int i = 0; i < n; i++) ((_Float16*)base)[at * n + i] = (_Float16)x[i]; return; }
  memcpy((float*)base + at * n, x, sizeof(float) * n);
#endif
}
static void obs(B& b, int me, const u8* mk, const Opt& op, const Buf& f, size_t at) {
  const int info = op.info; const Side &x = b.s[me], &y = b.s[1 - me]; Scratch& S = SC; const bool half = op.half;
  if (f.mask) memcpy(f.mask + at * N_ACT, mk, N_ACT);
  if (!f.g) return;
  {
    float* o = S.g; memset(o, 0, sizeof(float) * OG); int j = 0;
    o[j++] = b.turn / 50.f; o[j++] = b.phase == PH_ACTION; o[j++] = b.phase == PH_REPLACE; o[j++] = b.phase == PH_REPLACE && x.P().dead; o[j++] = b.host == me; o[j++] = b.cfg.mode; o[j++] = b.turn <= 1;
    for (const Side* s : {&x, &y}) {
      int al = 0, seen = 0; for (int i = 0; i < s->n; i++) { al += alive(s->pet[i]); seen += s->pet[i].seen; }
      o[j++] = s->n / 6.f; o[j++] = al / 6.f; o[j++] = seen / 6.f; o[j++] = s->shield / 500.f; o[j++] = s->cover / 500.f; o[j++] = s->expel; o[j++] = std::min(s->atk_dealt, 3000) / 1000.f; o[j++] = std::min(s->pink_taken, 3000) / 1000.f; o[j++] = std::min(s->true_taken, 3000) / 1000.f;
      o[j++] = s->acted == 1; o[j++] = s->acted == 2; o[j++] = s->hit; o[j++] = s->cat == PHY || s->cat == SPE; o[j++] = s->cat == ATTR; o[j++] = s->switched; o[j++] = s->deaths / 6.f;
    }
    for (const Side* s : {&x, &y}) { for (int k = 0; k < 3; k++) o[j++] = s->item[k] / 5.f; o[j++] = s->kind == 3; put_suit_counters(b, *s, o + j, 4); j += 4; }
    o[j++] = (b.cfg.max_turn - b.turn) / 50.f;                                          // 打完这回合之后还剩几回合：0 = 这是最后一回合，打完就按存活只数判
    o[j++] = x.item[4] > 0; o[j++] = x.item[4] ? x.pot[0] / 300.f : 0; o[j++] = x.item[5] > 0; o[j++] = x.item[5] ? x.pot[1] / 20.f : 0;      // 普通药剂：自己的种类；对手的只在喝过以后知道
    o[j++] = y.pot_seen / 300.f; o[j++] = std::min<int>(y.pot_n, 10) / 10.f;
    static_assert(OG == 7 + 2 * 16 + 2 * 8 + 1 + 6);
  }
  for (int w = 0; w < 2; w++) {
    const Side &s = w ? y : x, &o = w ? x : y; const size_t q = at * 2 + w;
    for (int i = 0; i < 6; i++) {
      const Pet& p = s.pet[i]; const bool kn = !w || info >= 1 || p.seen;
      obs_pet(s, p, i, !w, kn, info == 2, !w || info == 2 || op.foe_stats, S.pet + (w * 6 + i) * OP, f.pet_id + (q * 6 + i) * OI);
      if (f.sm_cnt) { float* c = S.cn + (w * 6 + i) * OCN; memset(c, 0, sizeof(float) * OCN); if (p.def >= 0 && kn) put_sm_counters(b, w ? 1 - me : me, p, w && info < 2, c, OCN); }
      obs_sk(s, o, p, i, !w, kn, info, S.sk + (w * 6 + i) * 5 * OSK, f.sk_id + (q * 6 + i) * 5, b.mk_seal[w ? 1 - me : me]);
    }
    obs_fx(s, !w || info >= 1, !w, info == 2, S.fx + w * NFXO * OFX, f.fx_id + q * NFXO);
    f.suit_id[q * 2] = s.suit; f.suit_id[q * 2 + 1] = s.title;
    for (int i = 0; i < 6; i++) for (int k = 0; k < 5; k++) f.gem_id[(q * 6 + i) * 5 + k] = s.pet[i].def < 0 ? 0 : !w || info == 2 ? s.pet[i].gem[k] : -1;
  }
  put(S.g, f.g, at, OG, half); put(S.pet, f.pet, at, 12 * OP, half); put(S.sk, f.sk, at, 60 * OSK, half); put(S.fx, f.fx, at, 2 * NFXO * OFX, half); if (f.sm_cnt) put(S.cn, f.sm_cnt, at, 12 * OCN, half);
}

// ───────── 线程池 ─────────
struct Pool {
  std::vector<std::thread> th; std::atomic<u32> gen{0}; std::atomic<int> left{0}, next{0}; std::atomic<bool> stop{false};
  void (*fn)(void*, int, int) = nullptr; void* arg = nullptr; int n = 0, chunk = 1;
  explicit Pool(int k) {
    for (int i = 1; i < k; i++) th.emplace_back([this] {
      u32 g = 0;
      for (;;) {
        for (int sp = 0; gen.load(std::memory_order_acquire) == g;) { if (++sp < 4000) __builtin_ia32_pause(); else gen.wait(g, std::memory_order_acquire); }
        g = gen.load(std::memory_order_acquire); if (stop) return;
        work(); if (left.fetch_sub(1, std::memory_order_acq_rel) == 1) left.notify_one();
      }
    });
  }
  ~Pool() { stop = true; gen.fetch_add(1, std::memory_order_release); gen.notify_all(); for (auto& t : th) t.join(); }
  void work() { for (int i; (i = next.fetch_add(chunk, std::memory_order_relaxed)) < n;) fn(arg, i, std::min(n, i + chunk)); }
  void run(void (*f)(void*, int, int), void* a, int m) {
    if (th.empty() || m < 32) { f(a, 0, m); return; }
    fn = f; arg = a; n = m; chunk = std::max(1, m / (int)(th.size() + 1) / 8); next = 0; left = (int)th.size(); gen.fetch_add(1, std::memory_order_release); gen.notify_all(); work();
    for (int v, sp = 0; (v = left.load(std::memory_order_acquire));) { if (++sp < 20000) __builtin_ia32_pause(); else left.wait(v, std::memory_order_acquire); }
  }
};
struct Team { Spec p[6]; i32 n; };
struct alignas(64) Env1 { B b; u8 mk[2][N_ACT]; float phi; i32 team[2]; };
struct Env { int n; Opt o; Cfg cfg; Env1* e; std::vector<Team> pool; Pool th; Buf buf{}; const i32* act = nullptr; u64 seed = 0; std::atomic<i32> bad{0}; Env(int n_, int t) : n(n_), th(t) {} };

static u64 mix(u64 a, u64 b) { u64 z = a + b * 0x9E3779B97F4A7C15ull; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); }
static float potential(const Env& v, const B& b) {
  if (v.o.w_hp == 0 && v.o.w_ko == 0) return 0;
  float h[2] = {}, k[2] = {};
  for (int s = 0; s < 2; s++) for (int i = 0; i < b.s[s].n; i++) { const Pet& p = b.s[s].pet[i]; if (alive(p)) { k[s]++; h[s] += (float)p.hp / p.hpmax; } }
  return v.o.w_hp * (h[0] - h[1]) / 6 + v.o.w_ko * (k[0] - k[1]) / 6;
}
static void begin_random(Env& v, Env1& e) {                             // 从队伍库随机抽两队、随机房主；队伍库为空时全用占位精灵
  B& b = e.b; b.cfg = v.cfg; const int T = (int)v.pool.size(); Team t[2];
  for (int s = 0; s < 2; s++) { e.team[s] = T ? rnd(b, T) : -1; if (T) t[s] = v.pool[e.team[s]]; else { memset(&t[s], 0, sizeof(Team)); t[s].n = 6; } }
  battle_begin(b, t[0].p, t[0].n, t[1].p, t[1].n, rnd(b, 2)); e.phi = potential(v, b);
}
static void refresh(Env& v, int i) { Env1& e = v.e[i]; for (int s = 0; s < 2; s++) legal(e.b, s, e.mk[s]); for (int s = 0; s < 2; s++) obs(e.b, s, e.mk[s], v.o, v.buf, (size_t)i * 2 + s); }
static void put_info(Env& v, int i) {
  if (!v.buf.info) return;
  Env1& e = v.e[i]; i32* o = v.buf.info + i * 8; o[0] = e.b.winner; o[1] = e.b.turn; o[2] = (i32)e.b.steps; o[3] = n_alive(e.b, 0); o[4] = n_alive(e.b, 1); o[5] = e.b.host; o[6] = e.team[0]; o[7] = e.team[1];
}
static void step_range(void* p, int lo, int hi) {
  Env& v = *(Env*)p;
  for (int i = lo; i < hi; i++) {
    Env1& e = v.e[i]; B& b = e.b; i32 a[2] = {v.act[i * 2], v.act[i * 2 + 1]}; float r = 0; u8 dn = 1;
    if (b.phase != PH_END) {
      for (int s = 0; s < 2; s++) if (!can(e.b, s, e.mk[s], a[s])) { v.bad.fetch_add(1, std::memory_order_relaxed); a[s] = 0; while (a[s] < N_ACT - 1 && !e.mk[s][a[s]]) a[s]++; }   // 非法动作：计数并改用第一个合法动作
      step_unchecked(b, a[0], a[1]); float ph = potential(v, b); r = ph - e.phi; e.phi = ph;
      dn = b.phase == PH_END; if (dn) r += b.winner == 0 ? v.o.w_win : b.winner == 1 ? -v.o.w_win : 0;
    }
    if (v.buf.rew) { v.buf.rew[i * 2] = r; v.buf.rew[i * 2 + 1] = -r; }
    if (v.buf.done) v.buf.done[i] = dn;
    put_info(v, i); if (dn && v.o.auto_reset) begin_random(v, e);
    refresh(v, i);
  }
  _mm_sfence();
}
static void reset_range(void* p, int lo, int hi) {
  Env& v = *(Env*)p;
  for (int i = lo; i < hi; i++) { v.e[i].b.rng = mix(v.seed, (u64)i + 1); begin_random(v, v.e[i]); if (v.buf.done) v.buf.done[i] = 0; if (v.buf.rew) v.buf.rew[i * 2] = v.buf.rew[i * 2 + 1] = 0; put_info(v, i); refresh(v, i); }
}
#define API extern "C" __attribute__((visibility("default")))
API int seer_abi() { return 5; }
API int seer_dim(int k) { const int D[] = {OG, OP, OI, OSK, NFXO, OFX, N_ACT, (int)sizeof(Spec) / 4, (int)sizeof(B), N_PET, N_SKILL, N_TYPE, NEFF, NSM, N_STATUS, (int)sizeof(Env1), NEQ, TITLE0, OCN}; return k >= 0 && k < (int)(sizeof D / sizeof *D) ? D[k] : -1; }
API int seer_counter(int suit, int id, int k, i32* v, char* name, int cap) {           // 私有计数说明表：suit=0 魂印、1 套装；v 写入 槽、换算方式、参数；返回该编号的行数
  const CntDef d = suit ? suit_counters(id) : sm_counters(id); if (k < 0 || k >= d.n) return d.n;
  const CntF& f = d.f[k]; v[0] = f.slot; v[1] = f.op; v[2] = f.arg; snprintf(name, (size_t)cap, "%s", f.name); return d.n;
}
API Env* seer_new(int n, int threads, const Opt* o) {
  if (n <= 0) return nullptr;
  Env* v = new Env(n, std::max(1, threads)); v->o = *o; default_cfg(v->cfg); Cfg& c = v->cfg; c.mode = (u8)o->mode; c.max_turn = (u8)o->max_turn; c.allow_pass = o->allow_pass != 0; c.det = o->det != 0; c.full_info = (u8)o->info; c.st_min = (i16)o->st_min; c.st_max = (i16)o->st_max; c.crit_res_def = o->crit_res_def != 0; c.items = (u8)std::clamp(o->items, 0, 99); c.pots = (u8)std::clamp(o->pots, 0, 2); c.flee = (u8)std::clamp(o->flee, 0, 255);
  v->e = (Env1*)std::aligned_alloc(64, sizeof(Env1) * (size_t)n); memset((void*)v->e, 0, sizeof(Env1) * (size_t)n); for (int i = 0; i < n; i++) v->e[i].b.phase = PH_END;
  return v;
}
API void seer_free(Env* v) { if (v) { std::free(v->e); delete v; } }
API void seer_bind(Env* v, const Buf* b) { v->buf = *b; }
API void seer_set_pool(Env* v, const i32* specs, const i32* n, int t) { v->pool.resize((size_t)t); for (int i = 0; i < t; i++) { memcpy(v->pool[i].p, specs + (size_t)i * 6 * SPEC_N, sizeof(Spec) * 6); v->pool[i].n = n[i]; } }
API void seer_reset(Env* v, u64 seed) { v->seed = seed; v->th.run(reset_range, v, v->n); }
API int seer_step(Env* v, const i32* act) { v->act = act; v->bad = 0; v->th.run(step_range, v, v->n); return v->bad; }   // 返回非法动作个数
API void seer_begin(Env* v, int i, const i32* s0, int n0, const i32* s1, int n1, int host, u64 seed) {                 // 指定阵容开局（BP 层、评测、测试用）
  Env1& e = v->e[i]; e.b.rng = mix(seed, 1); e.b.cfg = v->cfg; e.team[0] = e.team[1] = -1; battle_begin(e.b, (const Spec*)s0, n0, (const Spec*)s1, n1, host); e.phi = potential(*v, e.b); if (v->buf.done) v->buf.done[i] = 0; put_info(*v, i); refresh(*v, i);
}
API void seer_refresh(Env* v, int i) { refresh(*v, i); }
API void seer_save(Env* v, int i, void* dst) { memcpy(dst, (void*)&v->e[i].b, sizeof(B)); }                              // 状态保存/恢复/换种子（树搜索）
API void seer_load(Env* v, int i, const void* src) { memcpy((void*)&v->e[i].b, src, sizeof(B)); v->e[i].phi = potential(*v, v->e[i].b); put_info(*v, i); refresh(*v, i); }
// 批量复制局面：dst 环境的第 di[k] 局 = src 环境的第 si[k] 局（可跨环境对象；seed 非 0 时给每个副本换随机种子）
struct CopyJob { Env *d, *s; const i32 *di, *si; u64 seed; };
static void copy_range(void* p, int lo, int hi) { CopyJob& j = *(CopyJob*)p; for (int k = lo; k < hi; k++) { Env1& t = j.d->e[j.di[k]]; memcpy((void*)&t.b, (void*)&j.s->e[j.si[k]].b, sizeof(B)); if (j.seed) t.b.rng = mix(j.seed, (u64)k + 1); t.phi = potential(*j.d, t.b); put_info(*j.d, j.di[k]); refresh(*j.d, j.di[k]); } _mm_sfence(); }
API void seer_copy(Env* d, const i32* di, Env* s, const i32* si, int n, u64 seed) { CopyJob j{d, s, di, si, seed}; d->th.run(copy_range, &j, n); }
API void seer_reseed(Env* v, int i, u64 seed) { v->e[i].b.rng = mix(seed, 7); }
struct Tracer { char* p = nullptr; size_t n = 0; char* out; int cap; Tracer(char* o, int c) : out(o), cap(c) { if (out) g_trace = open_memstream(&p, &n); } ~Tracer() { if (out) { fclose(g_trace); g_trace = nullptr; snprintf(out, (size_t)cap, "%s", p); free(p); } } };
API int seer_step1(Env* v, int i, int a0, int a1, char* out, int cap) { int ok; { Tracer t(out, cap); ok = step(v->e[i].b, a0, a1); } put_info(*v, i); refresh(*v, i); return ok; }      // 单局推进，可带文字过程；返回 0=动作非法
API void seer_begin_trace(Env* v, int i, const i32* s0, int n0, const i32* s1, int n1, int host, u64 seed, char* out, int cap) { Tracer t(out, cap); seer_begin(v, i, s0, n0, s1, n1, host, seed); }
struct Bench { Env* v; i64 k; u64 sd; std::atomic<i64> tot; };
static void bench_range(void* p, int lo, int hi) {
  Bench& a = *(Bench*)p; Env& v = *a.v;
  for (int i = lo; i < hi; i++) {
    Env1& e = v.e[i]; B& b = e.b; B r{}; r.rng = mix(a.sd, (u64)i + 99); if (b.phase == PH_END) begin_random(v, e);
    for (i64 k = 0; k < a.k; k++) { int ac[2]; for (int s = 0; s < 2; s++) { legal(b, s, e.mk[s]); int l[N_ACT], n = 0; for (int j = 0; j < N_ACT; j++) if (e.mk[s][j]) l[n++] = j; ac[s] = l[rnd(r, n)]; } step_unchecked(b, ac[0], ac[1]); if (b.phase == PH_END) begin_random(v, e); }
    a.tot += a.k; refresh(v, i);
  }
}
API i64 seer_bench(Env* v, i64 steps_per_env, u64 seed) { Bench a{v, steps_per_env, seed, {0}}; v->th.run(bench_range, &a, v->n); return a.tot; }   // 双方均匀随机走子的纯引擎速度，返回总决策步数

// ───────── 调试读写：slot=-1 为在场精灵 ─────────
#define PF(name, expr) if (!strcmp(f, name)) { if (set) expr = (std::remove_reference_t<decltype(expr)>)val; return (i64)expr; }
// 界面上的层数图标对应的效果：part 0=a0 1=回合 2=次数 3=有没有；fl 是引擎里没有、界面上有时补挂用的标志。和 training/judge.py 的 ICONS 一起改
struct Icon { i16 eid; u8 part, fl; };
static const Icon ICON[] = {{4120, 1, TF_SIDE | TF_MARK}, {4121, 1, TF_SIDE | TF_MARK}, {4122, 1, TF_SIDE | TF_MARK}, {4123, 1, TF_SIDE | TF_MARK}, {4211, 1, TF_SIDE | TF_MARK}, {4301, 0, TF_KEEP | TF_MARK}, {4302, 1, TF_MARK},
  {4440, 0, TF_KEEP | TF_MARK}, {4443, 0, TF_MARK}, {4447, 0, TF_SIDE}, {4500, 2, TF_MARK}, {5006, 0, TF_SIDE | TF_MARK}, {5019, 0, TF_KEEP | TF_MARK}, {5203, 0, TF_KEEP | TF_MARK}, {5204, 0, TF_KEEP | TF_MARK}, {928, 2, TF_SIDE}, {4533, 1, 0}, {5401, 3, TF_SIDE | TF_KEEP | TF_LOCK}, {5402, 3, TF_SIDE | TF_KEEP | TF_LOCK}};      // 血月、寒月只有有没有
static i64 icon(B& b, int side, int k, bool set, i64 val) {
  const Icon* c = nullptr; for (const Icon& x : ICON) if (x.eid == k) c = &x;
  if (!c) return -9999;
  Side& s = b.s[side]; Timed* t = nullptr; for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == k && (s.fx[i].who < 0 || s.fx[i].who == s.act)) { t = &s.fx[i]; break; }
  const auto now = [&]() -> i64 { return !t ? 0 : c->part == 0 ? t->a[0] : c->part == 1 ? t->turns : c->part == 3 ? 1 : t->cnt; };
  if (!set || now() == val) return now();
  if (val <= 0) { if (t) del_fx(b, side, *t); return 0; }
  if (!t) t = &add_fx(b, side, k, c->part == 1 ? (int)val : -1, c->part == 2 ? (int)val : -1, c->fl);
  if (c->part == 0) t->a[0] = (i16)val; else if (c->part == 1) t->turns = (i8)val; else if (c->part == 2) t->cnt = (i8)val;
  return val;
}
static i64 acc(B& b, const char* f, int side, int slot, int k, bool set, i64 val) {
  Side& s = b.s[side & 1]; Pet& p = s.pet[slot < 0 ? s.act : slot % 6];
  if (set && !strcmp(f, "v") && k % 14 == 0 && p.sm == 2150 && &p == &s.P()) s.mirror = (u8)val;      // 弥沦之镜面数另有一份给能力等级用，一起改
  if (!strcmp(f, "star")) {                                                            // 星执记录的异常（没有是 -1）；写入同样，-1 删除。对局面板从开局就写明，双方都能看到
    Timed* t = find_fx(b, side & 1, 4511);
    if (set) { if (val < 0) { if (t) del_fx(b, side & 1, *t); return -1; } if (!t) t = &add_fx(b, side & 1, 4511, -1, -1, TF_SIDE | TF_MARK); t->a[0] = (i16)val; b.dirty = 1; }
    return t ? t->a[0] : -1;
  }
  if (set && !strcmp(f, "banish")) for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == 4415) s.fx[i].a[0] = (i16)val;                                   // 4415=神秘结界放逐名单（fx_a2.cpp X_BANISH），1534 按它算
  PF("banish", s.banish) PF("mirror", s.mirror)
  PF("hp", p.hp) PF("hpmax", p.hpmax) PF("hpmax0", p.hpmax0) PF("st", p.st[k % 5]) PF("stage", p.stage[k % 6]) PF("pp", p.pp[k % 5]) PF("ppmax", p.ppmax[k % 5]) PF("sk", p.sk[k % 5]) PF("sm", p.sm) PF("v", p.v[k % 14]) PF("w", p.w[k % 8]) PF("used", p.used[k % 5]) PF("dead", p.dead) PF("gone", p.gone) PF("tr_off", p.tr_off) PF("enters", p.enters) PF("fresh", p.fresh) PF("type", p.type) PF("id", p.id) PF("def", p.def) PF("seen", p.seen) PF("revived", p.revived)
  PF("r_crit", p.r_crit) PF("r_fix", p.r_fix) PF("r_pct", p.r_pct) PF("r_ctl", p.r_ctl) PF("r_weak", p.r_weak) PF("r_all", p.r_all)
  if (!strcmp(f, "status")) { k %= N_STATUS; if (set) { p.status[k] = (i8)val; if (val > 0) p.stmask |= bit(k); else p.stmask &= ~bit(k); } return p.status[k]; }
  PF("suit", s.suit) PF("title", s.title) PF("eq", s.eq[k & 7]) PF("item", s.item[k % 6]) PF("pot", s.pot[k & 1]) PF("pot_seen", s.pot_seen) PF("pot_n", s.pot_n) PF("gem", p.gem[k % 5]) PF("rs_id", p.rs_id[k % 6]) PF("rs_v", p.rs_v[k % 6]) PF("tz", p.tz) PF("sh_last", s.sh_last) PF("cv_last", s.cv_last)
  PF("shield", s.shield) PF("cover", s.cover) PF("act", s.act) PF("n", s.n) PF("kings", s.kings) PF("nfx", s.nfx) PF("sv", s.v[k % 12]) PF("expel", s.expel) PF("deaths", s.deaths) PF("atk_dealt", s.atk_dealt) PF("atk_taken", s.atk_taken) PF("atk_last", s.atk_last) PF("pink_taken", s.pink_taken) PF("true_taken", s.true_taken) PF("acted", s.acted) PF("hit", s.hit)
  PF("fxi_eid", s.fx[k % 40].eid) PF("fxi_a", s.fx[k % 40].a[0]) PF("fxi_turns", s.fx[k % 40].turns) PF("fxi_cnt", s.fx[k % 40].cnt) PF("fxi_who", s.fx[k % 40].who)      // 按序号逐条列效果
  PF("turn", b.turn) PF("phase", b.phase) PF("winner", b.winner) PF("first", b.first) PF("host", b.host) PF("rng", b.rng) PF("must", b.must[side & 1]) PF("prio", b.prio[side & 1]) PF("spd", b.spd[side & 1]) PF("det", b.cfg.det) PF("max_turn", b.cfg.max_turn)
  if (!strcmp(f, "icon")) return icon(b, side & 1, k, set, val);
  if (!strcmp(f, "buff")) {                                                            // 界面图标对应的回合类、次数类效果：k=效果号，挂在对手身上的加 10000，按次数算的加 20000；slot<0 读写剩余回合或次数（0=没有，写入时没有就补上），否则是第几个参数
                                                                                       // 693 里“攻击伤害提升”那几条（2591、2119）界面上是图标 904，不是 169“额外提升”：读 169 时跳过
    const int e = k % 10000, fl = k >= 20000 ? 0 : k >= 10000 ? TF_ROUND | TF_FOE : TF_ROUND; Timed* t = nullptr;
    for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == e && !(e == 693 && (s.fx[i].key == 2591 || s.fx[i].key == 2119)) && !((s.fx[i].fl ^ fl) & TF_FOE) && (s.fx[i].who < 0 || s.fx[i].who == s.act)) { t = &s.fx[i]; break; }
    if (slot >= 0) { if (t && set) t->a[slot % 7] = (i16)val; return t ? t->a[slot % 7] : 0; }
    if (set && val <= 0) { if (t) del_fx(b, side & 1, *t); return 0; }
    if (set && !t) t = &add_fx(b, side & 1, e, k >= 20000 ? -1 : (int)val, k >= 20000 ? (int)val : -1, fl);
    if (set) (t->turns > 0 ? t->turns : t->cnt) = (i8)val;
    return !t ? 0 : t->turns > 0 ? t->turns : t->cnt;
  }
  if (!strncmp(f, "fx", 2)) {
    for (int i = 0; i < s.nfx; i++) if (s.fx[i].eid == k) { Timed& t = s.fx[i]; if (!f[2]) return 1; if (!strcmp(f, "fx_turns")) { if (set) { if (val <= 0) { del_fx(b, side & 1, t); return 0; } t.turns = (decltype(t.turns))val; } return t.turns; } if (!strcmp(f, "fx_cnt")) return t.cnt; if (!strcmp(f, "fx_fl")) return t.fl; if (!strcmp(f, "fx_a")) { i16& x = t.a[slot < 0 ? 0 : slot % 7]; if (set) x = (i16)val; return x; } }
    if (set && val > 0 && !strcmp(f, "fx_turns")) { add_fx(b, side & 1, k, (int)val, -1, TF_MARK); return val; }      // 按界面上的印记改正：没有就补上
    return f[2] ? -9999 : 0;
  }
  return -99999;
}
API i64 seer_peek(Env* v, int i, const char* f, int side, int slot, int k) { return acc(v->e[i].b, f, side, slot, k, false, 0); }
API i64 seer_poke(Env* v, int i, const char* f, int side, int slot, int k, i64 val) { i64 r = acc(v->e[i].b, f, side, slot, k, true, val); refresh(*v, i); return r; }
API void seer_op(Env* v, int i, int op, int side, const i32* a) {                // 测试用：对 side 直接执行一个公共操作
  B& b = v->e[i].b; const int o = 1 - side;
  switch (op) { case 0: turns_fx(b, side, a[0], a[1], {a[2], a[3], a[4], a[5]}); break; case 1: count_fx(b, side, a[0], a[1], {a[2], a[3], a[4], a[5]}); break; case 2: inflict(b, o, side, a[0], 100, a[1]); break; case 3: boost(b, side, a[0], a[1]); break; case 4: add_shield(b, side, a[0]); break; case 5: add_cover(b, side, a[0]); break; case 6: fix_dmg(b, o, side, a[0]); break; case 7: pct_dmg(b, o, side, a[0]); break; case 8: true_dmg(b, o, side, a[0]); break; case 9: drop(b, o, side, a[0], a[1]); break; case 10: heal(b, side, a[0]); break; case 11: bench_hurt(b, o, side, a[0], a[1], a[2]); break; case 12: bench_pp(b, side, a[0], a[1], a[2]); break; case 13: cure(b, side); break; case 14: clear_shield(b, side); break; case 15: pp_zero(b, o, side, a[0]); break; case 16: typed_dmg(b, o, side, a[0], a[1]); break; case 17: mark_at(b, side, a[0], a[1], TF_KEEP, {a[2]}); break; default: break; }
  refresh(*v, i);
}

// ───────── 静态表 ─────────
API void seer_pet_static(int i, i32* o) { const PetDef& d = PD[i]; o[0] = d.id; o[1] = d.type; for (int k = 0; k < 6; k++) o[2 + k] = d.stat[k]; for (int k = 0; k < 5; k++) o[8 + k] = d.sk[k]; o[13] = d.sm; o[14] = d.sm_adv; o[15] = sm_done(d.sm); for (int k = 0; k < 6; k++) o[16 + k] = d.stat_adv[k]; for (int k = 0; k < 5; k++) o[22 + k] = d.sk_adv[k]; o[27] = d.sm_adv && sm_done(d.sm_adv); }
API void seer_skill_static(int i, i32* o) {
  const SkillDef& d = SK[i]; o[0] = d.id; o[1] = d.cat; o[2] = d.type; o[3] = d.power; o[4] = d.pp; o[5] = d.acc; o[6] = d.must; o[7] = d.prio; o[8] = d.crit16; o[9] = d.hits; o[10] = d.ne; int dn = 0;
  for (int k = 0; k < 9; k++) { o[11 + k] = k < d.ne ? EU[d.e0 + k].eid : 0; if (k < d.ne) dn += eff_done(EU[d.e0 + k].eid); }
  o[20] = dn;
}
API void seer_skill_effects(int i, i32* o) {                                    // 技能的效果组成：9 组 (效果号, 参数前 4 个)，没有的为 -1、0
  const SkillDef& d = SK[i]; for (int k = 0; k < 9; k++, o += 5) { o[0] = -1; o[1] = o[2] = o[3] = o[4] = 0; if (k >= d.ne) continue; const EffUse& u = EU[d.e0 + k]; o[0] = u.eid; for (int j = 0; j < 4 && j < u.n; j++) o[1 + j] = ARG[u.off + j]; }
}
// 状态自检：返回第一处不一致的编号（0=正常），where 写入环境下标。压力测试用
static int check_state(const B& b) {
  if (b.depth || b.dirty) return 1;
  if (b.turn > b.cfg.max_turn) return 2;
  for (int q = 0; q < 2; q++) {
    const Side& s = b.s[q]; if (s.act >= s.n || s.nfx > 40) return 3;
    if (s.shield < 0 || s.cover < 0) return 4;
    for (int i = 0; i < s.nfx; i++) { const Timed& t = s.fx[i]; if (!t.eid || (!EFF[t.eid].on && !(t.fl & TF_MARK))) return 5; if (t.turns == 0 || t.cnt == 0 || (t.turns < 0 && (t.fl & TF_ROUND))) return 6; if (t.who >= 0 && t.who != s.act && !(t.fl & TF_KEEP)) return 7; }
    for (int i = 0; i < s.n; i++) {
      const Pet& p = s.pet[i]; if (p.hp < 0 || p.hp > p.hpmax || p.hpmax <= 0) return 8;
      if (p.dead ? p.hp != 0 : p.hp == 0) return 9;
      for (int k = 0; k < 5; k++) if (p.pp[k] < 0 || p.pp[k] > p.ppmax[k]) return 10;
      for (int k = 0; k < 6; k++) if (p.stage[k] < -6 || p.stage[k] > 6) return 11;
      for (int k = 0; k < N_STATUS; k++) if ((p.status[k] > 0) != (p.stmask >> k & 1)) return 12;
      if (i != s.act && !p.dead && p.stmask) return 13;
    }
    if (b.phase == PH_ACTION && s.P().dead) return 14;
  }
  if (b.phase == PH_END && b.winner < 0) return 15;
  return 0;
}
API int seer_check(Env* v, i32* where) { for (int i = 0; i < v->n; i++) if (int c = check_state(v->e[i].b)) { if (where) *where = i; return c; } return 0; }
API int seer_def_skill(int k, const i32* v, const i32* eids, const i32* nargs, const i32* args) { return def_skill(k, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], eids, nargs, args); }
API int seer_king(int id) { const int i = pet_index(id); return i && king_def(i); }      // 是不是精灵王
API int seer_pet_index(int id) { return pet_index(id); }                         // 未收录返回 0（占位精灵）
API float seer_type_mul(int a, int d) { return type_mul(a, d); }
API int seer_eff_done(int e) { return eff_done(e); }
API int seer_sm_done(int s) { return sm_done(s); }
API int seer_equip_done(int i) { return i > 0 && i < NEQ && EQ[i].fn; }
API int seer_type_id(int i) { return TYPE[i].id; }
