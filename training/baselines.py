"""仅使用当前视角信息的规则策略。"""
import numpy as np


def decide(name,m,sk,p,rng):
    # m、sk、p 均来自本方。不看另一方选择。对位倍率为已知属性查表结果。
    noise = rng.random(m.shape)
    if name == 'random':
        return np.where(m,noise,-1).argmax(1)
    i = np.arange(len(m))
    active = p[:,:,2].argmax(1)
    power = sk[...,7]*200
    scores = np.zeros_like(noise)
    if name == 'power':
        scores[:,:5] = power[i,active]+1
    elif name == 'type':
        hit = power*sk[...,8]*4
        scores[:,:5] = hit[i,active]+1
        # 换宠支付一回合机会成本。残血且还可补血时考虑药剂。
        scores[:,5:11] = (hit*sk[...,3]).max(2)*.33*p[:,:,5]
        scores[:,12] = (p[i,active,23]>0)*300
        scores[:,13] = (p[i,active,5]<.35)*110
        if m.shape[1] > 16:                                        # 1.3.0 起：普通体力、普通活力
            scores[:,16] = (p[i,active,5]<.35)*111
            scores[:,17] = ~(m[:,:5] & (power[i,active]>0)).any(1)*100
    else:
        raise ValueError(name)
    return np.where(m,scores+noise*.0001,-1).argmax(1)
