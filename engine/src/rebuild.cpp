// 按一方看得见的内容重建一个假想局面，供策略搜索使用。
// 只改刚用猜测阵容开好的新局面，所有输入都来自这一方的模型输入，不读真实对局。状态编号和观测列的对应见 MAP。
#include "seer.h"
#include "obs_cnt.h"
#include <algorithm>
#include <cmath>
using namespace seer;
constexpr int OCN = 12;                                          // 每只精灵的计数列数，同 capi.cpp
#define API extern "C" __attribute__((visibility("default")))
// 看得见的魂印计数 → 私有状态。只写不为 0 的：0 可能是真的 0，也可能是界面上看不到
static void put_counters(const B& b, Pet& p, const float* c) {                        // 只用于 1 号方，这时 0 号方已还原好
  const CntDef d = sm_counters(p.sm); const int now = b.turn; const Side& foe = b.s[0];
  for (int i = 0, k = 0; i < d.n && d.f[i].op < C_SHOWN && k < OCN; i++, k++) {
    const CntF& f = d.f[i]; const float x = c[k]; if (x == 0 || f.slot >= CNT_W + 8) continue;
    i16& v = f.slot < CNT_W ? p.v[f.slot] : p.w[f.slot - CNT_W]; const int n = std::clamp<int>(round(x * f.div), -30000, 30000);
    switch (f.op) {
      case C_NUM: case C_IFLEFT: v = n; break;
      case C_ON: if (!v) v = 1; break;
      case C_EQ: v = f.arg; break;
      case C_BIT: v |= 1 << f.arg; break;
      case C_LEFT: v = n - f.arg + now - 1; break;
      case C_SINCE: v = now - n; break;
      case C_WAIT: v = now + n; break;
      case C_SEG: v = now * 2; break;
      case C_FOETIME: v = n; (f.arg < CNT_W ? p.v[f.arg] : p.w[f.arg - CNT_W]) = foe.act * 16 + foe.pet[foe.act].enters + 1; break;
      case C_ST: if (f.arg == 0) v = round(x * (int)N_STATUS); break;
      default: break;                                            // 其余要几个槽合起来才定得下，不猜
    }
  }
}
// 保存所选视角的一侧。假想局面以该方为 0 号方，效果列表由 seer_rebuild 重建。
API int seer_side_size() { return sizeof(Side); }
API void seer_side_get_at(const B& b, int side, void* out) {
  if (side == 0 || side == 1) memcpy(out, &b.s[side], sizeof(Side));
}
API void seer_side_get(const B& b, void* out) { seer_side_get_at(b, 0, out); }
API void seer_side_put(B& b, const void* in) {
  Side& s = b.s[0]; Side t = s; memcpy((void*)&s, in, sizeof(Side));
  memcpy((void*)s.fx, (void*)t.fx, sizeof s.fx); s.nfx = t.nfx; s.mask = s.bmask = ~0ULL;
}
API void seer_rebuild(B &b, const float *g, const float *pet,const int *pid, const float *sk,const int *sid,
    const float *msk,const float *mem,const int *ppmax,const float *fx,const int *eid,const float *stat,const float *pp,const float *cnt) {
  constexpr int MAP[]={25,26,27,-1,28,29,30,31,32,33,34,35,36,37,38,39,40,-1,-1,41,42,43,44,45,46,72,73,47,48,49,50,51,52,53,74,54,76,77,75,55,78,79,80,82,81};
  static_assert(sizeof MAP / sizeof *MAP == N_STATUS);
  b.turn=round(g[0]*50); b.phase=g[1]?PH_ACTION:PH_REPLACE; b.host=!g[4]; b.winner=-1;
  for(int z=0;z<2;z++){
    Side &s=b.s[z]; const float *h=g+7+16*z;
    s.shield=round(h[3]*500); s.cover=round(h[4]*500); s.expel=h[5]; s.deaths=round(h[15]*6);
    s.atk_dealt=round(h[6]*1000); s.pink_taken=round(h[7]*1000); s.true_taken=round(h[8]*1000);
    s.acted=h[9]+2*h[10]; s.hit=h[11]; s.switched=h[14]; s.cat=h[12]?PHY:h[13]?ATTR:-1;
    for(int k=0;k<3;k++) s.item[k]=round(g[39+8*z+k]*5);
    if(!z) {s.item[4]=g[56]*99;s.item[5]=g[58]*99;s.pot[0]=round(g[57]*300);s.pot[1]=round(g[59]*20);}
    else {s.pot_n=round(g[61]*10);s.pot_seen=round(g[60]*300);if(s.pot_seen) {s.item[4]=99;s.pot[0]=s.pot_seen;}}
    for(int i=0;i<s.n;i++) {
      int j=z*6+i;
      Pet &p=s.pet[i];const float *v=pet+j*83;const int *id=pid+j*12;
      p.stmask=0; memset(p.status,0,sizeof p.status);memset(p.stage,0,sizeof p.stage);
      p.seen=z?v[1]:v[8];p.enters=std::max(int(p.seen),int(round(mem[j*16]*5)));
      p.sk_seen=0;p.fresh=v[9];p.revived=v[11];
      if(!v[1])continue;
      if(v[2])s.act=i;
      p.dead=v[3]>0;p.gone=v[3]==2;p.type=id[1];
      p.hpmax=std::clamp<int>(round(z?stat[i*6]:v[7]*1000),1,20000);
      p.hp=p.dead?0:std::clamp<int>(round(z?v[5]*p.hpmax:v[6]*1000),1,p.hpmax);
      for(int k=0;k<5;k++)p.st[k]=std::clamp<int>(round(z?stat[i*6+k+1]:v[18+k]*500),1,10000);
      p.r_crit=round(v[56]*100);p.r_fix=round(v[57]*100);p.r_pct=round(v[58]*100);
      p.r_ctl=round(v[59]*100);p.r_weak=round(v[60]*100);p.r_all=round(v[61]*100);
      for(int k=0;k<6;k++){p.rs_id[k]=std::max(0,id[5+k]-1);p.rs_v[k]=round(v[63+k]*100);}
      if(v[2]){
        for(int k=0;k<6;k++)p.stage[k]=round(v[12+k]*6);
        for(int k=0;k<N_STATUS;k++)if(MAP[k]>=0 && v[MAP[k]]>0) {p.status[k]=round(v[MAP[k]]*5);p.stmask|=bit(k);}
      }
      for(int k=0;k<5;k++){
        int a=j*5+k; if(sid[a]<=0){if(!z)p.sk[k]=p.pp[k]=p.ppmax[k]=p.gem[k]=0;continue;}   // 己方技能位空了（第五技能被消掉等）照样还原
        if(z || msk[a*4]>0)p.sk_seen|=1<<k;
        if(p.sk[k]!=sid[a]){
          for(int u=k+1;u<5;u++)if(p.sk[u]==sid[a]){
            std::swap(p.sk[k],p.sk[u]);std::swap(p.pp[k],p.pp[u]);std::swap(p.ppmax[k],p.ppmax[u]);std::swap(p.gem[k],p.gem[u]);break;
          }
          if(p.sk[k]!=sid[a]) {p.sk[k]=sid[a];p.gem[k]=0;p.ppmax[k]=ppmax[sid[a]];}
        }
        p.pp[k]=std::clamp<int>(round(10*(z?pp[5*i+k]:sk[a*10+2])),0,p.ppmax[k]);
        p.used[k]=round(sk[10*a+9]*10);
      }
      auto c=cnt+12*j;
      if(z&&p.sm!=2149&&p.sm!=1061)put_counters(b,p,c);
      if(p.sm==2149){
        p.v[0]=round(c[0]);p.v[1]=round(c[1]);p.v[2]=round(c[8]*300);
        p.v[4]=std::clamp<int>(round(c[2]*(z?p.hpmax:1000)),0,p.hpmax);
        for(int k=0;k<5;k++)p.v[5+k]=(z && sid[5*j+k]<=0)?p.ppmax[k]:std::clamp<int>(round(c[3+k]*10),0,p.ppmax[k]);
      }
      if(p.sm==1061){
        p.v[0]=std::clamp<int>(round(c[0]*(z?p.hpmax:1000)),0,p.hpmax);
        p.v[2]=round(c[1]);p.v[3]=round(c[2]);p.v[5]=round(c[3]);
      }
    }
    s.nfx=0;s.mask=s.bmask=~0ULL;
    for(int k=24*z;k<24*(z+1);k++)if(eid[k]>0&&s.nfx<(int)(sizeof s.fx/sizeof *s.fx)){
      const float *x=fx+k*17;Timed &t=s.fx[s.nfx++];t={};t.eid=eid[k];
      t.turns=x[1]>0?round(x[1]*5):-1;t.cnt=x[2]>0?round(x[2]*5):-1;
      t.who=x[5]?-1:x[16]?round(x[16]*6)-1:s.act;
      t.fl=(x[3]&&t.turns>0?TF_ROUND:0)|(x[4]?TF_DELAY:0)|(x[5]?TF_SIDE:0)|(x[6]?TF_MARK:0)|
        (x[7]==1?TF_LOCK:x[7]>0?TF_FOE:0)|(x[16]?TF_KEEP:0);
      t.src=x[7]==.5?1-z:z;
      for(int a=0;a<7;a++)t.a[a]=round(x[8+a]*100);
    }
  }
}
