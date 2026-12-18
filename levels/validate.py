#!/usr/bin/env python3
"""Ashbell: validate the editable campaign, rebuild the static level book and six atlases.
Python 3.9+, no packages. With --render, replace ONLY the eight generated documents.
"""
from pathlib import Path
from math import dist
from deployment import ACTIVE, handbook
from itertools import combinations
from html import escape
from hashlib import sha256
import json, csv, argparse, re, xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'Campaign.json'
def table(name):
    with (ROOT.parent/'systems'/(name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return {x['id']:x for x in csv.DictReader(f)}
B, E, A = [table(x) for x in ('buildings','enemies','actives')]
acts = ('留火','系舟','铸声','旁注','留白','回答')
cores = ('火塘','村炉','铜钟','修院钟','市钟','城钟')
def require(ok, why):
    if not ok:
        raise ValueError(why)
def segments(X):
    return zip(X,X[1:])
def length(path):
    return sum(dist(p,q) for p,q in segments(path))
def gap(p,path):
    def delta(a,b):
        u,v=b[0]-a[0],b[1]-a[1]
        t=max(0,min(1,((p[0]-a[0])*u+(p[1]-a[1])*v)/(u*u+v*v)))
        return dist(p,(a[0]+u*t,a[1]+v*t))
    return min(delta(a,b) for a,b in segments(path))
def budget(op):
    return sum(int(B[h['building']]['cost']) for h in op)
def network(lv,op=()):
    adj=[(lv['core'],4)]
    todo=[(p,4) for p in lv['fires']]+[(lv['pads'][h['pad']],7) for h in op if h['building'] in ('B05','B14')]
    def powered(p):
        return any(dist(a,p)<=r for a,r in adj)
    while any(powered(p) for p,_ in todo):
        for pair in todo[:]:
            if powered(pair[0]):
                adj.append(pair)
                todo.remove(pair)
    return [i for i,p in lv['pads'].items() if powered(p)], [p for p,r in todo if r==4]
def count(w):
    return sum(g['count'] for g in w['groups'])
def pool(w):
    return sum(g['count']*int(E[g['enemy']]['hp']) for g in w['groups'])
def last(w):
    return max(g['start']+(g['count']-1)*g['interval'] for g in w['groups'])
def allgroups(lv):
    return [g for w in lv['waves'] for g in w['groups']]
def optional(lv):
    rule=lv['optional']['test']
    if re.fullmatch(r'HEALTH>=(\d+)',rule):
        return 0<int(rule.split('=')[-1])<=20
    if re.fullmatch(r'START_HP:(\d+)>=(\d+)',rule):
        return 1<int(rule.split(':')[1].split('>')[0])<=len(lv['waves']) and 0<int(rule.split('=')[-1])<=20
    m=re.fullmatch(r'LEAK:(E\d\d|[ABCF])(?::(\d+)-(\d+))?=0',rule)
    if not m:return False
    target,a,b=m.groups()
    i,j=int(a or 1), int(b or len(lv['waves']))
    return 1<=i<=j<=len(lv['waves']) and any(target in (g['route'],g['enemy']) for w in lv['waves'][i-1:j] for g in w['groups'])
def audit(data):
    require((data['version'],data['tickHz'],data['gridMeters'],data['extent'])==(1,20,2,[24,20]),'scale/version')
    require(len(data['levels'])==18,'level count')
    totals=dict(levels=0,routes=0,pads=0,fires=0,waves=0,groups=0,units=0,starts=0,bosses=0)
    for i,lv in enumerate(data['levels'],1):
        mid=f'L{i:02d}'
        R,P,C,H,W=map(lv.get,('routes','pads','core','fires','waves'))
        def check(test,msg):require(test,f'{mid}: {msg}')
        check(lv['id']==mid and lv['objective']==cores[(i-1)//3],'identity')
        check(lv['supplies']==180+20*(i-1) and lv['income']==45+3*(i-1),'economy')
        check(len(W)==(3,4,5,4,5,6,5,6,7,6,7,8,6,7,8,7,8,9)[i-1],'wave count')
        check('A' in R and set(R)<=set('ABCF'),'route type')
        for q,v in R.items():
            path=v['xy']
            check(path[-1]==C and len(path)>=2 and 22<=length(path)<=36, f'{q}: length/core')
            check(all(0<=x<=24 and 0<=y<=20 for x,y in path),f'{q}: bounds')
            check(all(a!=b and (q=='F' or a[0]==b[0] or a[1]==b[1]) for a,b in segments(path)),f'{q}: degenerate/diagonal ground')
            check(C not in path[:-1] and (path[0][0] in (0,24) or path[0][1] in (0,20)), f'{q}: endpoints')
        coords=list(P.values())+H+[C]
        check(all(1<=x<=23 and 1<=y<=19 for x,y in coords),'footprint exceeds map')
        check(all(max(abs(x-u),abs(y-v))>=2 for (x,y),(u,v) in combinations(coords,2)),'overlapping footprint')
        for p in coords[:-1]:
            gap0=min(gap(p,r['xy']) for q,r in R.items() if q!='F')
            check(gap0>=2 and (p in H or gap0<=2.5),f'{p}: road clearance or anchor')
        init,stranded=network(lv)
        check(not stranded and len(init)>=4,'campfire reach')
        check(len(lv['openings'])==2 and lv['openings'][0]!=lv['openings'][1],'openings')
        for k,op in enumerate(lv['openings']):
            check(len({h['pad'] for h in op})==len(op) and budget(op)<=lv['supplies'],f'build {k}: budget/duplicate')
            live,_=network(lv,op)
            for h in op:
                check(h['pad'] in live and B[h['building']]['unlock']<=mid,f'build {k}: disconnected/locked')
            for g in W[0]['groups']:
                kind='A' if g['route']=='F' else 'G'
                check(any(kind in B[h['building']]['mask'] and gap(P[h['pad']],R[g['route']]['xy'])<=float(B[h['building']]['reach']) for h in op),f'build {k}: no first-wave trajectory')
        check(optional(lv),'undefined, impossible or empty challenge filter')
        right_boss=f'E{i:02d}' if i%3==0 else None
        allg=allgroups(lv)
        check(set(g['route'] for g in allg)==set(R),'unused/unknown route')
        check(any(g['enemy']==f'E{i:02d}' for g in allg),'missing unit debut')
        for j,w in enumerate(W,1):
            G=w['groups']
            check(j==w['wave'] and G and G[0]['start']==0 and G==sorted(G,key=lambda x:x['start']),f'W{j}: ordering')
            emitted=set()
            for g in G:
                q,f=g['route'],g['enemy']
                check(E[f]['unlock']<=mid and ((q=='F')==(E[f]['layer']=='A')),f'W{j} {q} {f}: entry')
                check(all(type(g[t]) is int and g[t]>=0 for t in ('start','interval','count')) and g['count']>0,f'W{j}: fields')
                isboss=int(f[1:])%3==0
                if isboss:
                    check(f==right_boss and j==len(W) and len(G)==1 and g['count']==1 and g['interval']==0,'boss')
                    totals['bosses']+=1
                else:
                    check(20<=g['interval']<=40,f'W{j}: cadence')
                for z in range(g['count']):
                    spawn=(q,f,g['start']+z*g['interval'])
                    check(spawn not in emitted,f'W{j}: duplicate spawn {spawn}')
                    emitted.add(spawn)
        totals['levels']+=1
        for key,val in [('waves',len(W)),('routes',len(R)),('groups',len(allg)),('units',sum(count(w) for w in W)),('pads',len(P)),('fires',len(H)),('starts',len(lv['openings']))]:
            totals[key]+=val
    require(totals['bosses']==6,'missing boss')
    return totals

def atlas(lvs,ai):
    bg='#0c1a22';fg='#f4ede0';teal='#90cbbd';muted='#acc2c7';gold='#eabc75';blue='#92bdeb'
    data=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1840" viewBox="0 0 1120 1840" role="img" aria-labelledby="title desc"><title id="title">灰烬钟谣 · {acts[ai]} · 关卡动线</title><desc id="desc">三幅 24×20 格战术示意图。地面实线、空中虚线；地块数字与关卡书相同。</desc>',
    f'<rect width="1120" height="1840" fill="{bg}"/>',
    '<defs><pattern id="grid" width="23" height="23" patternUnits="userSpaceOnUse"><path d="M0 23V0H23" stroke="#29414a" stroke-width="1.2" fill="none"/></pattern></defs>',
    '<g font-family="Noto Sans CJK SC,Microsoft YaHei,PingFang SC,sans-serif">']
    def put(x,y,t,px=18,ink=fg,w=400,pos='start'):
        data.append(f'<text x="{x}" y="{y}" fill="{ink}" text-anchor="{pos}" font-weight="{w}" font-size="{px}">{escape(str(t))}</text>')
    put(55,58,f'0{ai+1}   /   {acts[ai]}',39,gold,700)
    put(302,55,'灰烬钟谣    ·    '+cores[ai]+'防线',24,fg)
    put(1060,56,'ASHBELL   /   CAMPAIGN',15,teal,700,'end')
    put(55,104,'● 入口    ━ 地面    ┄ 空中    ◆ 篝火    ◎ 核心     ▣ 已联网地块    □ 待中继地块',19,fg)
    put(1056,104,'每小格 2 m',17,teal,600,'end')
    for li,l in enumerate(lvs):
        Y=168+li*553
        data.append(f'<path d="M42 {Y-40}H1078" stroke="#496069"/><g transform="translate(57 {Y})">')
        data.append('<rect width="552" height="460" fill="#112932"/><rect width="552" height="460" fill="url(#grid)" stroke="#597379"/>')
        for x in range(0,25,4):put(x*23,489,x,14,muted,400,'middle')
        for y in range(0,21,4):put(-26,y*23+5,y,14,muted,400,'middle')
        R,W=l['routes'],l['waves']
        starts={}
        for q,r in R.items():
            pts=' '.join(f'{x*23},{y*23}' for x,y in r['xy'])
            isair=q=='F'
            starts.setdefault(tuple(r['xy'][0]),[]).append(q)
            ink=blue if isair else '#b49467'
            if isair:data.append(f'<polyline points="{pts}" stroke="#112932" stroke-width="7" fill="none"/>')
            data.append(f'<polyline points="{pts}" stroke="{ink}" stroke-width="{4 if isair else 11}" stroke-dasharray="{"11 7" if isair else "none"}" fill="none" stroke-linejoin="round"/>')
            if not isair:
                for (x,y),(u,v) in segments(r['xy']):
                    if abs(u-x)+abs(y-v)<3:continue
                    angle=0 if u>x else 180 if u<x else 90 if v>y else 270
                    # In L18 the old altar procession moves against the west lane for four cells.
                    arrow_y=[(y+v)*11.5]
                    if l['id']=='L18' and q=='A' and x==u==8 and (y,v)==(3,14):
                        arrow_y=[4.5*23,12*23]
                    for cy in arrow_y:
                        data.append(f'<path transform="translate({(x+u)*11.5} {cy}) rotate({angle})" d="M-4 -5L3 0L-4 5" stroke="#302b23" fill="none" stroke-width="2.8"/>')
        for (x,y),letters in starts.items():
            ink=blue if 'F' in letters else gold
            radius=18 if len(letters)>1 else 10.5
            data.append(f'<circle cx="{x*23}" cy="{y*23}" r="{radius}" fill="{ink}" stroke="{bg}" stroke-width="2"/>')
            put(x*23,y*23+5,'/'.join(letters),14,bg,700,'middle')
        online,_=network(l)
        for pid,(x,y) in l['pads'].items():
            on=pid in online
            data.append(f'<rect x="{x*23-14}" y="{y*23-13}" width="28" height="26" rx="3" stroke="{teal if on else muted}" fill="{teal if on else bg}" stroke-width="1.5"/>')
            put(x*23,y*23+5,pid[1:],15,bg if on else fg,700,'middle')
        for (x,y) in l['fires']:
            data.append(f'<path d="M{x*23} {y*23-12}l10 12 -10 12 -10 -12Z" fill="{gold}" stroke="#ffebc3" stroke-width="2"/>')
        x,y=l['core']
        data.append(f'<circle cx="{x*23}" cy="{y*23}" r="15" fill="{bg}" stroke="#ffd78d" stroke-width="4"/><circle cx="{x*23}" cy="{y*23}" r="6.5" fill="#ffd78d"/>')
        data.append('</g>')
        put(659,Y+26,l['id'],26,gold,700)
        put(733,Y+26,l['name'],31,fg,700)
        put(659,Y+66,l['sky'],18,teal,600)
        put(659,Y+105,f'开局 {l["supplies"]}  /  非末波 +{l["income"]}  /  {len(l["pads"])} 处建造位',18,muted)
        for ri,(q,r) in enumerate(R.items()):
            y=Y+156+34*ri
            put(659,y,q,19,blue if q=='F' else gold,700)
            put(690,y,r['name'],18)
            put(827,y,f'{length(r["xy"]):.1f} 格',17,muted)
            used=[w['wave'] for w in W if any(g['route']==q for g in w['groups'])]
            put(1050,y,f'第 {used[0]} 波首见',16,teal,500,'end')
        put(659,Y+315,'波次  /  入场单位数',17,muted,600)
        gapx=398/len(W)
        for j,w in enumerate(W):
            n=count(w);h=max(3,83*n/max(count(x) for x in W))
            x=659+(j+.5)*gapx;width=min(54,gapx*.6)
            ink=gold if n==1 else teal
            data.append(f'<rect x="{x-width/2:.2f}" y="{Y+439-h:.2f}" width="{width:.2f}" height="{h:.2f}" fill="{ink}" rx="2"/>')
            put(round(x),round(Y+429-h),'王' if n==1 else n,15,ink,700,'middle')
            put(round(x),Y+462,'W'+str(j+1),14,muted,400,'middle')
    put(55,1811,'路径交叠处仍沿本队路线行进   /   联网指初始状态   /   波量柱在本关内归一，不代表威胁',16,muted)
    put(1056,1811,'拓扑草图  ·  非游戏画面',16,gold,600,'end')
    data.append('</g></svg>')
    result='\n'.join(data)+'\n'
    ET.fromstring(result)
    return result

def seconds(t):
    return f'{t/20:.2f}'.rstrip('0').rstrip('.')
def xy(p):
    return '('+','.join(map(str,p))+')'
def book(data,tot):
    levels=data['levels']
    lines=[]
    def p(t=''):lines.append(t)
    p('# 灰烬钟谣 · 战役导演手册')
    p()
    p('**一条河，六代守火人。** 从火塘边学习让两座岗楼错开射界，到黎明前同时读懂地面、空中与潜行。每幕末波只来一名首领，前一波才是该幕最后一次混编。')
    p()
    p(' · '.join(f'[{i+1} {title}地图](Act{i+1:02d}.svg)' for i,title in enumerate(acts)))
    p()
    p(f'战役原表保留 {tot["levels"]} 关、{tot["routes"]} 条有向路线、{tot["pads"]} 个固定地块、{tot["fires"]} 座固定篝火、{tot["waves"]} 波、{tot["groups"]} 组和 {tot["units"]:,} 个基础出场单位。每关两套开局的解锁、用地、联网、首波基础射界和价格已做静态检查。Windows 工程试玩已覆盖 L01 三波，默认沿地形的曲线猎径行军，玩家在合法空地自由选址。L02–L18 的路线、开局与任务仍是设计和回归基线。[L01 试玩评审](../Demo/Review.md)')
    p()
    p('**[关卡成长与教学节奏](../systems/Progression.md)**：18 关逐关写明首次出现、何时考核、系统组合和失败归因。')
    p('**[逐波接敌与换防反例册](Deployment.md)**：每组第一名给甲乙各一处射界证据，另算三关旧塔售回与末阵余额；不作为实战胜利证明。')
    p()
    p('## 制作与接入')
    p()
    p('- **权威输入**。出兵、解锁、预算及原表几何见 [Campaign.json](Campaign.json)，机制与基础值见 [战斗规则](../systems/01-rules.md)、[建筑](../systems/buildings.csv)、[敌人](../systems/enemies.csv)、[主动](../systems/actives.csv)。对白与道具见[故事](../story/01-world.md)。此册及图册保留原表折线和 Pxx 供复算。制作接入地形路线后，以当前运行布局重新验收。修改设计输入或手册模板后运行 [validate.py](validate.py) 生成或核对。')
    p('- **尺与坐标**。24×20 格，每格 2 米，原点西北，X 向东、Y 向南。原表地面路线宽 1 格，固定地块为 2×2 格含维护带，离最近地面线至少 2 格，近路塔需有合法锚点。正式制作沿地形定线，用同一组采样点计算走距、射窗、落点、路锚与道路净空。每组绑定自己的来路，交叠处不换线，F 独立飞越。自由选址检查边界、湿岸、道路、守火点、篝火、营地、布景及相邻建筑，给升级最大包络留位。L01 当前以简化边界运行，生产关在摆放区全图扫查。')
    p('- **供给**。核心与已通篝火送 4 格，基础中继 B05/B14 送 7 格，只能从接通端发流。自由选址预览按实际中心坐标计算供给与伤害，断供仍可建，输出折至 75%，停止领唱回拍。原表实色方格表示初始已通，数字 01 对应 P01。每关开局有 20 点耐久、40/100 钟息。按书写顺序复现开局，未列的升级与红利不计，主动任选。')
    p('- **时间**：规划不限时，未来整波进场资料提前可查。鸣钟后首个有效模拟拍为波内 t=0，20 tick/秒；每组第 j 名（从 0 起）在 start+j×interval 生成，组的 start 均相对波首。同拍按组在数组中的次序、组内序号生成。例「+9s B:裂蹄狼×4/1.2s」即波内 9、10.2、11.4、12.6 秒由 B 入场。末入是最后一次生成，不是结算。每波先耗尽波表，再等活敌清零；脚本、旁白、天气及动画均不能决定时钟。')
    p('- **胜负与重试**。20 点耐久扣至零先败后结算，任何首领漏过即败。过末波后按战役规则解锁后续。失败重试恢复当波规划起点的坐标、粮材、耐久、钟息、冷却及此前波次结果。重试只提交本波最终成功轨迹，结算不得重复。自由坐标载入后复核净空、供给及领唱指派。原表与自由布防各自存档。')
    p('- **支线计分**：只有通关时才结算一次纪念纹样、档案和可选独白，不改变战力或结局。HEALTH>=h 读通关耐久；START_HP:w>=h 读第 w 波规划初始耐久；LEAK:E##=0 / LEAK:B=0 按敌人 ID / 路线 ID 筛漏怪数，末尾附 :i-j 表示只统计闭区间这些波。波次重放只采纳最终提交的轨迹。')
    p('- **演出原则**。入侵口启闭表示波表切换，天气只改画面和声音。实景路迹与判定共享几何。若构图需要改既定路线，回到关卡定线重算单位行军、建造边界和防线，再重跑受影响的开局及漏敌样本。低效果、减闪、色觉辅助仍须看清路迹、关键轮廓和落点。')
    p()
    p('## 战役一览')
    p()
    p('关卡 | 首见建筑／敌人 | 地面与空线 | 波数 | 编队 | 单位 | 开局 → 末波前基础总预算')
    p('---|---|---|---:|---:|---:|---:')
    for i,l in enumerate(levels,1):
        W=l['waves']
        p(f'{l["id"]} {l["name"]} | {B[f"B{i:02d}"]["name"]}／{E[f"E{i:02d}"]["name"]} | {" · ".join(l["routes"])} | {len(W)} | {len(allgroups(l))} | {sum(count(w) for w in W)} | {l["supplies"]} → {l["supplies"]+(len(W)-1)*l["income"]}')
    p()
    p('满血池只计表列基础 HP，不含抗性、治疗、减伤与镜盾，不能用作关卡难度分数。每关按备战、入场与收场顺序读下表。')
    equipped=ACTIVE
    threats={3:'锁向后错开弯前与弯后射点；试双岗精工连射，或让北侧火场连续覆盖。',6:'将两岸火力错开；用上游减速延长射窗，或把粮材留给两端独立的物理射手。',9:'开战前完成换防；比较重弩与快弦河弓分段接力，重整在锤击前修仍存活的塔。',12:'沉默圈随目标逼近；试外侧远弩先攻，或以圣烛标记、近侧物理接手。',15:'封签只影响一座中继；比较有仓配重弩与撤仓后镜匠远眺，脱网远塔须按 75% 伤害计。',18:'首响结算时生命不高于一半才在原点 +36 tick 复响；比较重弩错位与五镜集火配重整。'}
    for i,l in enumerate(levels,1):
        ai=(i-1)//3
        if (i-1)%3==0:
            p()
            p(f'## 第{ai+1}幕 · {acts[ai]}')
            p()
            p(f'![第 {ai+1} 幕地图册：路线、地块、固定篝火、核心与波次](Act{ai+1:02d}.svg)')
        p()
        p(f'### {l["id"]} · {l["name"]}')
        p()
        p(l['mission'])
        p()
        p(f'- **目标**：守住{l["objective"]} {len(l["waves"])} 波。**可选**：{l["optional"]["name"]}。')
        if i == 1:
            p(f'- **时景**。{l["sky"]}。猎径沿河岸、白岩和林地转向火塘，码头与营地留净空。缩短主投影，首击镜头同时容纳投手和预计落点。')
            p('- **引导**。W1 鼓励预览两处合法空地的预计首击、供给和射窗。预览免费，选址可微调，确认后才计入建造费用。首次 1×，开波后用弓箭倒计时提示预计命中。默认由首座合格的联网输出塔领唱，每波前四次有效攻击各回至多 2 钟息。W2 可看落火 16t 预警。')
            p('- **战术**。双岗示例先在较前的合法空地接敌，再让另一岗接住后段。太靠近火塘，即使已接通也可能打不够轮次。用早接敌断供和后段联网比较首击与持续火力，允许补前岗、重叠覆盖或存钱。预计来不及拦下首敌时给出风险提示。战报定位首次漏敌，重试时允许重新布防。')
            p('- **自由布防实测**。依次在世界厘米坐标 (2828,1136)、(3306,1260) 建两座基础岗，花 120、余 60。无施法、无升级，首击 t547（27.35 秒），三波全清、耐久 20。坐标供战斗复测，仍须按[最大外形复核路缘净空](../engineering/Development.md#自由选址与地图交接)。[实机与原表对照](Deployment.md#首波看见什么下一波要留什么)')
        else:
            p(f'- **时景**：{l["sky"]}。{l["lighting"]}')
            p(f'- **引导**：{l["teaching"]}')
            p(f'- **战术**：{l["tactics"]}')
        p(f'- **经济**：起始 {l["supplies"]} 粮材，非末波基础 +{l["income"]}。**可试主动**：'+ '、'.join('A0'+j+' '+A['A0'+j]['name'] for j in equipped[i-1])+'。')
        for label,op in zip(('甲','乙'),l['openings']):
            cost=budget(op)
            reference = '原表' if i == 1 else ''
            p(f'- **{reference}开局{label}**（花 {cost}，余 {l["supplies"]-cost}）：'+' → '.join(f'{h["pad"]} {B[h["building"]]["name"]}' for h in op)+'。')
        if i%3==0:
            lastg=l['waves'][-1]['groups'][0]
            q=lastg['route'];boss=E[lastg['enemy']];path=l['routes'][q]['xy']
            p(f'- **末波预览**：{boss["name"]} 从 {q} 路入场，匀速无控全程约 {length(path)/float(boss["speed"]):.1f} 秒（不是实际可输出时间）；前摇 {boss["windup_t"]} tick，周期 {boss["period_t"]} tick。'+threats[i])
        p()
        p(f'核心 {xy(l["core"])}；固定篝火 '+ '、'.join(xy(p0) for p0 in l['fires'])+'。')
        p()
        if i == 1:
            p('- **默认 A 猎径**沿河谷地形弯向同一火塘，15 个控制点、113 个采样点，累计 29.680 格。下列折线使用 `-AshClassic` 复核。')
        for q,r in l['routes'].items():
            p(f'- **{q} {r["name"]}** · {length(r["xy"]):.2f} 格：'+ '→'.join(map(xy,r['xy'])))
        p()
        p('波次 | 按进场秒排序：入口、敌人、数量／间隔 | 末入 | 数量／血池 | 本波的事')
        p('---|---|---:|---:|---')
        for w in l['waves']:
            entries=[]
            for g in w['groups']:
                gapstr=('/'+seconds(g['interval'])+'s') if g['count']>1 else ''
                entries.append(f'+{seconds(g["start"])}s {g["route"]}:{E[g["enemy"]]["name"]}×{g["count"]}{gapstr}')
            p(f'W{w["wave"]} | '+ '；'.join(entries)+f' | {seconds(last(w))}s | {count(w)}／{pool(w)} | {w["intent"]}')
        p()
        if i == 1:
            p('**专项验收**。用当前路线同成本换位，再测一岗断供、晚接敌单岗与多岗重叠，保持波表与基础数值固定。分别测试静音、拉远镜头和只看图标能否分辨首击、连网及领唱，记录首次移动选址、主动暂停与无目标等待时长。用含真实漏敌的存档在同波换防，并比较上一波损失与可选目标。原表领唱第四拍与波末同 tick 时仍只计息一次。')
        else:
            p('**专项验收**：'+l['acceptance'])
    p()
    p('## 交接门槛')
    p()
    p('1. 从仓库根目录执行 `python3 levels/validate.py` 检查关卡、经济、供给、开局和图文同步；数据变更后先加 `--render` 重新导出八个产物，再执行无参数检查。')
    p('2. 按开发手册先完成 L01 的 M1a 复核，再依次接入 L02、L03，之后同一内核导入余关。灰盒供内部数值和重放验证。供玩家试玩的包使用正式视听、交互和性能标准。M2 实景验收覆盖 L01、L11 全关及 L06 W5/W6、L18 W8/W9 指定压力段。每次记录选址预览、建筑坐标与顺序、命中、首漏命中链、仓库失能、结算、同波重试及可选目标。[开发手册](../engineering/Development.md)')
    p('3. 优先压测 L09、L15、L18 的单首领漏怪和 L17 的纯空中首波。若只有一条高操作通路，依次检查射界、关键预警提前量、波组密度和经济，不先强行加强单塔。')
    p('4. 每关做无声、减闪、最低画质、失焦、暂停和退出重载。用各关当前布局从 W1 验证至少两种实质不同的整关打法，至少一条无需领唱回息。L01 另做同成本换位与断供对照、合法区域净空和失败后保损换防。原表开局、单波射窗与静态过表继续回归。')
    return '\n'.join(lines)+'\n'
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render',action='store_true')
    args=parser.parse_args()
    data=json.loads(SOURCE.read_text(encoding='utf-8'))
    totals=audit(data)
    exports={'README.md':book(data,totals), 'Deployment.md':handbook(data['levels'],B,E,A,network,require)}
    for i in range(6):
        exports[f'Act{i+1:02d}.svg']=atlas(data['levels'][i*3:i*3+3],i)
    for name,expected in exports.items():
        dst=ROOT/name
        if args.render:dst.write_bytes(expected.encode('utf-8'))
        else:require(dst.is_file() and dst.read_text(encoding='utf-8')==expected,f'out of sync: {name}. Run with --render')
    print('PASS',totals, 'generated files:',len(exports), 'input SHA256:',sha256(SOURCE.read_bytes()).hexdigest())
if __name__=='__main__':main()
