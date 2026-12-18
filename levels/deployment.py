"""Planning-only geometry and budget checks; no combat or win-rate simulation."""
from math import dist, ceil
from functools import lru_cache

# In addition to the opening. Prices read from the same catalog as the level book.
# (level, opening index) -> {wave: [(pad, basic building), ...]}.
RESERVE = {
    (6, 0): {3:[(4,4)]},
    (7, 1): {3:[(4,4)]},
    (8, 0): {5:[(4,6)]},
    (9, 1): {2:[(5,6)], 3:[(3,4)]},
    (11, 0): {2:[(5,4)],4:[(2,10)]}, (11, 1): {2:[(3,4)]},
    (13, 0): {3:[(5,12)]},
    (14, 0): {3:[(5,12)]},
    (16, 0): {3:[(5,5),(9,6)]},
}
ACTIVE = ('1','1','1','12','12','12','12','12','13','24','34','24','45','15','15','56','46','36')
# Keyed sell-back checks for the alternative boss layout. Unlisted basic assets are sold.
# Values (slot, type, tier), tier = base / A / B. No buffs or extra gold assumed.
REFIT = {
    9: [(2,4,'A'),(7,4,'A'),(11,4,'A'),(10,4,'')],
    15:[(2,13,''),(4,13,''),(10,13,''),(11,13,''),(7,13,'B')],
    18:[(1,13,'B'),(3,13,'A'),(12,13,''),(13,13,''),(14,13,'')],
}
def code(prefix, n):
    return f'{prefix}{n:02d}'

def planning(levels, B, E, A, net, require):
    rows, openings, refits = [], [], []
    starts = with_store = bows = 0
    for i,l in enumerate(levels,1):
        k=l['id']
        pads=l['pads']
        direct=set(net(l)[0])
        active=[code('A',int(j)) for j in ACTIVE[i-1]]
        require(len(active)==len(set(active))<=2 and all(A[a]['unlock']<=k for a in active),k+' active loadout')
        require([o for o in l['openings'] if not any(h['building']=='B07' for h in o)], k+' requires B07')
        if i<7:
            require(all(not any(h['building']=='B07' for h in o) for o in l['openings']),k+' early B07')
        else:
            require(not any(h['building']=='B07' for h in l['openings'][1]),k+' alternate uses B07')
        require({h['building'] for o in l['openings'] for h in o} >= {code("B",i)},k+' new building missing')
        wave_data=[[] for w in l['waves']]

        @lru_cache(None)
        def path(q,enemy):
            pts=l['routes'][q]['xy']
            sections=[(p,r,dist(p,r)) for p,r in zip(pts,pts[1:])]
            speed=float(E[enemy]['speed'])/20
            steps=ceil(sum(h for p,r,h in sections)/speed-1e-9)
            out=[]
            for j in range(steps):
                s=(j+1)*speed
                for p,r,h in sections:
                    if s<=h+1e-9:
                        out.append(tuple(a+(b-a)*s/h for a,b in zip(p,r)))
                        break
                    s-=h
                else:
                    out.append(pts[-1])
            return out

        @lru_cache(None)
        def earliest(q,enemy,p,b,surface=False):
            # Deliberately do not rely on a particular anchor, another tower's
            # reveal, a naturally visible interval or blocking a boss.
            row=B[b]
            surf=surface and E[enemy]['layer']=='H' and 'H' not in row['mask'] and 'G' in row['mask']
            if b in ('B02','B08') or (not surf and E[enemy]['layer'] not in row['mask']):
                return None
            delay=int(row['windup_t'])+int(row['travel_t'])
            samples=path(q,enemy)
            limit=float(row['reach'])
            for t in range(len(samples)-delay):
                if surf and not (100<=t%180 and t%180+delay<180):
                    continue
                if dist(pads[p],samples[t])>limit+1e-9:
                    continue
                # Require the projected target to remain in range at impact,
                # even for tracking and ground-target shots. This is a witness
                # to a legal opportunity, not a promise of positive damage.
                if dist(pads[p],samples[t+delay])>limit+1e-9:
                    continue
                if b=='B09':
                    x,y=pads[p]
                    a,c=samples[t];u,v=samples[t+delay]
                    if (a-x)*(u-x)+(c-y)*(v-y)<.8660254037844386*dist(pads[p],samples[t])*dist(pads[p],samples[t+delay]):
                        continue
                return t+delay
            return None

        for j,op in enumerate(l['openings']):
            label=k+'甲乙'[j]
            starts+=1
            with_store+=int(any(h['building'] in ('B05','B14') for h in op))
            bows+=int(any(h['building']=='B07' for h in op))
            stock=l['supplies']
            n_tax=0
            built={}
            supplements=[]
            for w in l['waves']:
                wn=w['wave']
                added = [(code('P',p),code('B',b)) for p,b in RESERVE.get((i,j),{}).get(wn,())]
                if wn==1:
                    added=[(h['pad'],h['building']) for h in op]+added
                if (i,j,wn)==(11,0,4):
                    require(built.pop('P02',None)=='B03','L11 replace altar before digger')
                    stock+=int(B['B03']['cost'])*3//4
                    supplements.append('W4 售 P02 B03')
                for p,b in added:
                    require(p in pads and p not in built and B[b]['unlock']<=k,label+' duplicate or locked: '+p+b)
                    stock-=int(B[b]['cost'])
                    require(stock>=0,f'{label} W{wn} cannot buy {p} {b}')
                    built[p]=b
                if wn>1 and added:
                    supplements.append(f'W{wn} '+ '、'.join(p+' '+b for p,b in added)+f'（余 {stock}）')
                layout=[{'pad':p,'building':b} for p,b in built.items()]
                require(set(built)<=set(net(l,layout)[0]),f'{label} W{wn} offline reserve')
                if wn==1:
                    for p,b in built.items():
                        if b in ('B05','B14'):
                            without=[h for h in layout if h['pad']!=p]
                            lost=set(built)-set(net(l,without)[0])
                            require(any(built[a] not in ('B05','B14') for a in lost),label+' empty relay')
                        elif b=='B11':
                            # The P01 northern anchor and its whole radius remain in range.
                            require(i==11 and built.get('P01')=='B08' and pads['P01']==[18,7]
                                    and [16,4] in l['routes']['A']['xy'] and [16,10] in l['routes']['A']['xy']
                                    and dist(pads[p],(16,7))+.85<=float(B[b]['reach']),label+' healing anchor')
                        elif b not in ('B02','B08'):
                            require(any(earliest(g['route'],g['enemy'],p,b,surface=True) is not None for g in w['groups']),label+' stranded opening '+p+b)

                shots=[]
                for g in w['groups']:
                    q,e=g['route'],g['enemy']
                    prospects=[]
                    for p,b in built.items():
                        dt=earliest(q,e,p,b)
                        if dt is not None:
                            prospects.append((g['start']+dt,p))
                    require(prospects,f'{label} W{wn} {q}.{e}: no independent range witness')
                    shots.append(min(prospects))
                wave_data[wn-1].append(shots)
                if wn==1:
                    hit,slot=min(shots)
                    openings.append((label,f'{slot} · {hit/20:.2f}s','、'.join(supplements)))
                    if i==1 and j==0:
                        require((hit,slot)==(522,'P04'),'L01 P04 first release path')
                if wn<len(l['waves']):
                    cut=min(24,8*sum(g['count'] for g in w['groups'] if g['enemy']=='E13'))
                    stock+=l['income']-cut
                    n_tax+=cut
            openings[-1]=(label,openings[-1][1],'；'.join(supplements) or '不要求添塔才有射窗')
            if i in REFIT and j==1:
                plan={code('P',p):(code('B',b),tier) for p,b,tier in REFIT[i]}
                require(len(plan)==len(REFIT[i]) and set(plan)<=set(pads),k+' refit pad')
                loss=sum(ceil(int(B[b]['cost'])/4) for p,b in built.items() if plan.get(p,('',))[0]!=b)
                available=l['supplies']+(len(l['waves'])-1)*l['income']-n_tax-loss
                total=0
                labels=[]
                for p,(b,tier) in plan.items():
                    require(B[b]['unlock']<=k and tier in ('','A','B'),k+' refit unlock')
                    boss=l['waves'][-1]['groups'][0]
                    require(earliest(boss['route'],boss['enemy'],p,b) is not None,k+' refit missing range')
                    cost=int(B[b]['cost'])
                    total+=cost+(ceil(cost*3/5)+ceil(cost*4/5) if tier else 0)
                    labels.append(p+' '+b+{'A':'甲','B':'乙','':''}[tier]+('' if p in direct else '*'))
                require(available>=total,k+' impossible refit')
                refits.append((k,n_tax,loss,available,'、'.join(labels),total,available-total))
        for w,(first,second) in zip(l['waves'],wave_data):
            entries=[]
            for g,(ta,pa),(tb,pb) in zip(w['groups'],first,second):
                entries.append(f"{g['route']}{g['enemy'][1:]} {pa[1:]}/{pb[1:]} · {ta}/{tb}")
            rows.append((k+' W'+str(w['wave']),'；'.join(entries)))
    return rows, openings, refits, starts, with_store, bows

def handbook(levels, B, E, A, net, require):
    rows, openings, refits, starts, with_store, bows=planning(levels,B,E,A,net,require)
    lines=['# 行军、接敌与换防｜关卡策划反例册','',
           '先用 [战役导演手册](README.md) 的原表建造次序复算首击机会、逐编队接敌和跨波预算。实景接入后，按当前路线、供给和合法空地坐标重验这些条件。L01 已有曲线实机与原表实机对照，可用于检查试算与实际攻击之间的差别。','',
           f'以下 {starts} 套原表开局每关至少有一套不带重弩，含重弩 {bows} 套、含供给建筑 {with_store} 套。中继必须让至少一个原本不通的实际岗位联网。保留甲乙的建造顺序用于回归，正式布防由玩家自行选择。预算按普通战役解锁及基础收入计算，排除仓库红利、领唱回息、主动和完美击杀。','',
           '## 首波看见什么，下一波要留什么','',
           '首个机会按原速裸跑、塔就绪且无其他火力介入，列出一座非路锚输出塔的最早基础命中机会。最早安全退出行军加速还要检查起手、路锚、技能、首次预警和玩家操作。原表 L01 甲 P04 在 t510 锁敌，过 4t 起手和 8t 飞行到 t522，距实际出兵 26.10 秒，另有约 1.5 秒开波撤销期。原表前段 P06 同价、首击约 0.75 秒，断供后每次打 8 点并失去领唱。','',
           '实机基准均按 20 tick/秒、无升级、无施法，从 W1 结算后进入下一波。原表三岗比双岗多花 60，W3 完成只早 53t，双方通关耐久均为 20。默认曲线双岗也是 120 粮材，在世界厘米 (2828,1136)、(3306,1260) 依序建造。其首击为 t547，三波结束 tick 为 707、907、1067，通关耐久 20。两种布局的几何、供给和存档各自核对。','',
           '原表 P08 单岗 t745 首击、t773 首漏，只剩 28t。打满 30 血需要三次 10 点伤害，按 20t 周期第三发最早 t785。W1、W2 各漏 4、8，W3 再漏 8 后失守。重试 W3 恢复规划起点的耐久 8、粮材 210、钟息 100、回复余数 16，售岗退 45、换 P03 和 P01 花 120 后余 135。本波零漏，以耐久 8 通关，未达成可选目标。后续复盘以首漏个体的命中链核对提示。','',
           '先用同一路线同成本换位，再做同成本的一岗断供，比较首击、首次回拍、首漏前的命中和末波余额。为接敌过晚单岗分别加测刻痕石、散片石与多岗重叠。曲线路线的双岗已复现，当前样本还需要证明有实质不同的整关取舍才算双解。[实机轨迹与存档证据](../Demo/Review.md)','',
           '下表均为原表。右列用最低可结算收入逐次扣减，含每个税吏波最多 24 的预留。余款只对应表内安排，样本用于核对攻击层及关键火力备份，连续跨波成败须运行关卡验证。','',
           '开局 | 首波裸跑命中机会 | 备战加建（累计结余）','---|---|---']
    lines.extend(' | '.join(r) for r in openings)
    lines+=['','## 三次末波重配｜给无弩路线算清退换成本','',
            '从上表乙一路带入，已上阵旧塔退 75% 向下取整。保留同位同型，末波铺开前把不用的塔卖掉；星号 * 为核心、篝火直供外的塔，**已接受 75% 输出**，不是满供。可按下列次序提前购买末阵保留塔，花在其他塔的不可回收差价要从结余再扣。','',
            '关卡 | 上限预扣税 | 卖旧塔损失 | 可支配总值（含原地保留塔） | 末波目标阵 | 总价 | 余量',
            '---|---:|---:|---:|---|---:|---:']
    lines.extend(' | '.join(map(str,r)) for r in refits)
    lines+=['',
            '- **L09 炉槽换防。** 旧 P11 在 (16,16)，距 B 最近 4 格，投石、祭坛都够不着，河弓接得太晚。新位置 (22,5) 距 B 折点 2 格，不改路线和出兵数。乙 W2、W3 加建后剩 8；W4 精工 P02 后留 29；W5 添 P07 河弓，W6 添 P11 河弓后剩 7。W7 卖 P01、P04、P06、P05、P03，留 P02、P07、P11，补 P10 及表列专精。**这条换防线没有额外折旧余量**，后续验证必须试早期误买与提前一波回退，不得要求玩家盲猜。重整要留给下一锤会致命且仍有耐久的塔，落火不抢飞行目标。',
            '- **L15 前庭熄签。** P01 行会栈给 P11 前置镜匠供给；撤 P01 和 P03，保留 P02、P11。可先在 P04、P07、P10 分期放镜匠，P07 以射程换站位。末波无仓则没有可封目标，不是免疫全图减益。对照组保留仓并查看供给受损的真实下游。',
            '- **L18 旧坛回声。** 先留 P03、P13 镜匠，补 P12、P14；最后换掉 P01 仓、P02 星图与 P04 投石。P01 和 P03 相距恰好 2，不能当成安全分散；首响后用重整覆盖两塔，复响取决于首响结算的生命值。对照组用分散重弩与侧钟楼，不能假定净钟救回毁塔。',
            '',
            '这些方案分别校验了购置和射界。敌技下的独立首领试算见 [系统诊断](../systems/README.md)；波间冷却、钟息、伤亡、税吏和前序防线的连续胜利仍须从 W1 录制。若只靠末波撤塔才能过、任一推荐开局都无法走到下一规划、或只有逐 tick 精准施法能救场，则本关退回纸面改线，不得以单首领通过放行。','',
            '## 逐编队接敌核对','',
            '每组按原表入场次序写成「路线＋敌号 甲位/乙位 · 甲拍/乙拍」，拍数相对本波 t0，取第一名的第一次独立机会。组内第 j 名将两拍各加 j×interval（j 从 0 起）。两套均沿用首波表的添塔计划，末波换防另验。这里只核对该敌可选中且能在漏过前落地，假人不抢靶、不改速、不消耗冷却。飞行只用对空，潜行要求独立塔带 H。当前实机以编队原路线和实际选址重算，结合护卫、治疗、破镜、风压、静默、毁塔、索敌与施法检查真实命中链。','',
            '关卡与波次 | 编队 · 地块 · 逻辑拍','---|---']
    lines.extend(' | '.join(row) for row in rows)
    return '\n'.join(lines)+'\n'
