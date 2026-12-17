#!/usr/bin/env python3
"""Ashbell diagnostic, not engine code. Python 3.10+. No external deps."""
import csv, json, math, sys, io
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent
def load(name):
    with (HERE/(name+'.csv')).open(encoding="utf8",newline="") as f:
        rows=list(csv.DictReader(f)); result={r["id"]:r for r in rows}
        assert len(rows)==len(result)
        return result
B,E,A=map(load,("buildings","enemies","actives"))
def check(flag,ident):
    if not flag: raise ValueError(ident)
def point(path,d):
    for a,b in zip(path,path[1:]):
        length=math.dist(a,b)
        if d<=length: return (a[0]+(b[0]-a[0])*d/length,a[1]+(b[1]-a[1])*d/length)
        d-=length
    return path[-1]
def connected(core,relays):
    spans=[(core,4)]
    while True:
        more=[(p,r) for p,r in relays if (p,r) not in spans and any(math.dist(p,q)<=v for q,v in spans)]
        if not more: break
        spans+=more
    return spans
def damage(d,ar,ignore,online=True):
    # Original physical damage values. Round half up once.
    return max(1,(d*(100-max(0,ar-ignore))*(100 if online else 75)+5000)//10000)
def beats(time,valid):
    return min(100,22+max(0,(time-1)//20)+2*min(4,len({serial for t,serial in valid if t<time})))
def unit():
    check(len(B)==len(E)==18 and len(A)==6,"catalog")
    for n in range(1,19):
        for table,key in [(B,'B'),(E,'E')]:
            check(table[f"{key}{n:02}"]['unlock']==f'L{n:02}',"unlock")
        b=B[f'B{n:02}']
        check(int(b['period_t'])>=int(b['windup_t']),"windup")
        check(b['branch_a']!=b['branch_b'] and b['effect_id'].startswith('FX_'+b['id']+'_'),"specialization")
    check([v["unlock"] for v in A.values()]==[f"L{n:02}" for n in range(1,19,3)],"active")
    check(damage(10,35,0)==7 and damage(48,35,10)==36,"armor")
    check(len(connected((3,5),[((7,5),4),((11,5),7),((18,5),7)]))==4,"boundary")
    check(len(connected((3,5),[((7,5),4),((12,5),9),((15,5),9)]))==2,"false reverse link")
    early=[(32+20*j,j) for j in range(4)]; late=[(112+20*j,j) for j in range(4)]
    check([beats(t,a) for a in (early,late,early[2:]) for t in (100,101)]==[34,35,26,27,30,31],"lead")
    check(beats(101,early*3)==35,"multihit")
    check(96*3//4+48==120,"sell")
def probe(lv,w,b,kind,fixed=None):
    # Uniform base towers, no swaps; spatially rank pads by their static covered
    # HP-weighted travel time, then allow each tower to fire on its legal layer.
    cfg=B[b]; c=int(cfg['cost']); d=int(cfg['power']); R=float(cfg['reach'])
    delay=int(cfg['windup_t'])+int(cfg['travel_t']); period=int(cfg['period_t'])
    net=connected(lv['core'],[(p,4) for p in lv['fires']])
    legal=lambda p:any(math.dist(p,q)<=r for q,r in net)
    stock=int(lv['supplies'])+(w['wave']-1)*int(lv['income'])
    data=[]
    for g in w['groups']:
        typ=g['enemy']; e=E[typ]; path=lv['routes'][g['route']]['xy']
        length=sum(math.dist(a,b) for a,b in zip(path,path[1:]))
        speed=float(e['speed'])/20
        for j in range(g['count']):
            data.append((g['start']+g['interval']*j,typ,path,speed,length,int(e['hp'])))
    def weight(p):
        return (1 if legal(p) else .75)*sum(hp/speed*L*sum(math.dist(p,point(path,(f+.5)*L/120))<=R for f in range(120))/120 for _,typ,path,speed,L,hp in data if E[typ]['layer']!='A' or 'A' in cfg['mask'])
    pads=lv['pads']
    choices=[k for k in sorted(pads,key=lambda k:(-weight(pads[k]),k)) if weight(pads[k])>0][:stock//c]
    if fixed is not None:
        choices=[x['pad'] for x in fixed]
        check(len(choices)*c<=stock and len(set(choices))==len(choices) and all(x['building']==b for x in fixed),"fixed layout")
    towers=[(pads[k],legal(pads[k])) for k in choices]
    hp=[m[-1] for m in data]; end=[s+math.ceil(L/v)-1 for s,_,_,v,L,_ in data]
    ready=[0]*len(towers); shots=defaultdict(list); leaks=0; lost_hp=0
    for t in range(max(end)+1):
        pos={}; left={}; found=[]
        for i,(s,typ,path,speed,L,_) in enumerate(data):
            if s>t or hp[i]<=0: continue
            pos[i]=point(path,(t-s+1)*speed); left[i]=L-(t-s+1)*speed
            layer=E[typ]['layer']
            if layer=='H' and (t-s)%180<100: continue
            if layer=='A' and 'A' not in cfg['mask']: continue
            found.append(i)
        for tower,(p,on) in enumerate(towers):
            if ready[tower]>t: continue
            target=min((i for i in found if math.dist(pos[i],p)<=R),key=lambda i:(left[i],i),default=None)
            if target is None: continue
            ready[tower]=t+period
            s,_,path,speed,L,_=data[target]
            shots[t+delay].append((target,point(path,(t+delay-s+1)*speed),on,p))
        for i,aim,on,origin in shots.pop(t,[]):
            hits=[i] if i in found else []
            if b=='B01': hits=[j for j in sorted(found,key=lambda j:(math.dist(pos[j],aim),j)) if math.dist(pos[j],aim)<=.70 and hp[j]>0][:5]
            if b=='B07' and math.dist(origin,aim)>R: hits=[]  # lone boss; predicted finite segment
            for j in hits:
                if hp[j]<=0: continue
                ar=int(E[data[j][1]]['armor']); hp[j]-=damage(d,ar,10 if b=='B07' else 0,on)
        for i in pos:
            if end[i]==t and hp[i]>0:
                leaks+=int(E[data[i][1]]['leak']);lost_hp+=hp[i];hp[i]=0
        if max(hp)<=0: break
    return [lv['id'],kind,w['wave'],stock,b,' '.join(choices),sum(on for _,on in towers),stock-len(towers)*c,sum(m[-1] for m in data),lost_hp,leaks,t+1]
def run(campaign):
    if not __debug__: raise SystemExit('Use standard Python without -O')
    unit()
    levels=json.loads(campaign.read_text(encoding="utf8"))['levels']
    check(len(levels)==18,"levels")
    results=[['level','sample','wave','budget','base_tower','pads','online','unused','incoming_hp','escaped_hp','core_cost','ticks']]
    waves=0;groups=0;enemy_count=0
    for n,l in enumerate(levels,1):
        check(l['id']==f'L{n:02}' and l['supplies']==180+20*(n-1) and l['income']==45+3*(n-1),l['id'])
        h=connected(l['core'],[(p,4) for p in l['fires']])
        check(len(h)==len(l['fires'])+1,"isolated fire")
        bosses=[]
        for wi,w in enumerate(l['waves'],1):
            waves+=1
            check(w['wave']==wi,"wave order")
            for g in w['groups']:
                groups+=1;enemy_count+=g['count']
                e=E[g['enemy']];path=l['routes'][g['route']]['xy']
                check(e['unlock']<=l['id'] and path[-1]==l['core'],"enemy progression")
                check((g['route']=='F')==(e['layer']=='A'),"flight path")
                check(g['start']>=0 and g['interval']>=int(g['count']>1) and g['count']>0,"spawn rate")
                if e['leak']=='20': bosses += [(wi,e['id'])]*g['count']
        check(bosses==([(len(l['waves']),f'E{n:02}')] if n%3==0 else []),"boss wave")
        for tower in (['B01','B04'] if n>=4 else ['B01']):
            results.append(probe(l,l['waves'][0],tower,'opening'))
        if n==1:
            for index,opening in enumerate(l["openings"],1):
                for wave in l["waves"]:
                    results.append(probe(l,wave,"B01",f"fixed-{index}",fixed=opening))
        if bosses:
            check(len(l['waves'][-1]['groups'])==1,"boss test requires solo wave")
            for tower in (['B01','B04','B07'] if n>=7 else ['B01','B04'] if n>=4 else ['B01']):
                results.append(probe(l,l['waves'][-1],tower,'boss'))
    out=io.StringIO();csv.writer(out,lineterminator='\n').writerows(results)
    print(f"levels={len(levels)} waves={waves} groups={groups} enemies={enemy_count} probes={len(results)-1}",file=sys.stderr)
    return out.getvalue()
if __name__=='__main__':
    src=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/'levels'/'Campaign.json'
    output=run(src)
    if '--check' in sys.argv[2:]:
        check(output==(HERE/'guardrail.csv').read_text(encoding='utf8'),"diagnostic snapshot differs")
        print("PASS")
    else: sys.stdout.write(output)
