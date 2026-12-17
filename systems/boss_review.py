"""独行首领设计探针；只枚举本页明确给出的配装，不是战役、引擎或通关证据。"""
from guardrail import B,E,A,HERE,point,connected,check
from collections import defaultdict
from pathlib import Path
from math import dist,ceil
import sys,json


def trial(lv,line,casts=(),bank=0,verbose=False,*,remainder=0,inherited_cd=None,rejected=None):
    assert 0<=bank<=100 and 0<=remainder<20
    inherited_cd={} if inherited_cd is None else inherited_cd
    assert all(sp in A and 0<=dt<=int(A[sp]["cooldown_t"]) for sp,dt in inherited_cd.items())
    number=int(lv['id'][1:]); w=lv['waves'][-1]
    assert len(w['groups'])==1
    g=w['groups'][0]; e=E[g['enemy']]
    assert g['start']==0 and g['count']==1 and number in (9,15,18)
    path=lv['routes'][g['route']]['xy']
    L=sum(dist(a,b) for a,b in zip(path,path[1:]))
    speed=float(e['speed'])/20; finish=ceil(L/speed)
    positions=[point(path,(t+1)*speed) for t in range(finish)]
    cap=hp=int(e['hp']); cool=0; ready={}
    cost=lambda b:int(B[b[:3]]['cost'])*(24 if len(b)>3 else 10)//10
    towers={}; hp_t={}; rays={}; mark={}
    for code in line.split():
        k,b='P'+code[:2],'B'+code[2:]
        assert b in ('B03a','B04','B04a','B07','B13','B13a','B13b','B17')
        assert B[b[:3]]['unlock']<=lv['id'] and k not in towers
        towers[k]=b
        hp_t[k]=int(B[b[:3]]['hp'])*(12 if len(b)>3 else 10)//10
        ready[k]=0; mark[k]=False
    spent=sum(map(cost,towers.values()))
    budget=lv['supplies']+lv['income']*(len(lv['waves'])-1)
    assert spent<=budget
    # No relays: E15 can never initiate; disconnected field towers are penalized.
    pads=lv['pads']; net=connected(lv['core'],[(p,4) for p in lv['fires']])
    online={k:any(dist(pads[k],q)<=r for q,r in net) for k in towers}
    out=defaultdict(list); last={}; deck=set(); magic={}
    for t,sp,tk in casts:
        a=A[sp]; assert a['unlock']<=lv['id'] and sp in ('A01','A03') and t not in magic and t<finish
        assert sp not in last or t-last[sp]>=int(a['cooldown_t'])
        last[sp]=t; magic[t]=(sp,tk); deck.add(sp)
    assert len(deck)<=2
    damage=defaultdict(int); locks=[]; flow=[]; cast_ready=dict(inherited_cd)
    def hit(x,defense):
        return max(1,int(x*(100-defense)/100+.5))
    for t,z in enumerate(positions):
        if t in magic:
            sp,k=magic[t]; a=A[sp]; cost_sp=int(a['cost'])
            why='cooldown' if t<cast_ready.get(sp,0) else 'balance' if bank<cost_sp else None
            if why is not None:
                check(rejected is not None,(sp,t,bank,why))
                rejected.append((t,sp,why,bank))
            else:
                bank-=cost_sp; cast_ready[sp]=t+int(a['cooldown_t'])
                out[t+int(a['windup_t'])].append((0,sp,k))
        # spell release before enemy hit; A01 targets path point at known impact.
        for _,sp,k in [v for v in out[t] if v[0]==0]:
            if sp=='A01':
                dealt=hit(int(A[sp]['power']),int(e['resist'])); hp-=dealt; damage[sp]+=dealt
            else:
                for j,b in towers.items():
                    if hp_t[j]>0 and dist(pads[j],pads[k])<=float(A[sp]['reach']):
                        hp_t[j]=min(hp_t[j]+int(A[sp]['power']),int(B[b[:3]]['hp'])*(12 if len(b)>3 else 10)//10)
        if hp<=0: break
        for _,k,echo in [v for v in out[t] if v[0]==1]:
            if number==9 and hp_t[k]<=0: continue
            for j in towers:
                if hp_t[j]>0 and dist(pads[j],pads[k])<=(0 if number==9 else 2):
                    hp_t[j]-=80 if number==9 else 55
                    flow.append((t,j,hp_t[j]))
            if number==18 and not echo and hp*2<=cap:
                out[t+36].append((1,k,True))
        alive=[k for k in towers if hp_t[k]>0]
        if t>=cool and number!=15 and t+1<finish:
            targets=[k for k in alive if dist(pads[k],z)<=(4 if number==9 else 5)]
            if targets:
                def rank(k):
                    w=cost(towers[k]) if number==9 else sum(dist(pads[k],pads[j])<=2 for j in alive)
                    return -w,dist(pads[k],z),k
                target=min(targets,key=rank)
                out[t+int(e['windup_t'])].append((1,target,False))
                cool=t+int(e['period_t']); locks.append((t,target))
        for k in alive:
            b=towers[k]; cfg=B[b[:3]]; r=6. if b=='B13b' else float(cfg['reach'])
            if b[:3]=='B13' and dist(pads[k],z)>r:
                rays[k]=None
            if ready[k]>t or dist(pads[k],z)>r: continue
            ready[k]=t+(8 if b=='B04a' else int(cfg['period_t']))
            release=t+int(cfg['windup_t']); landing=release+int(cfg['travel_t'])
            if landing>=finish: continue
            if b[:3]=='B07' and dist(pads[k],positions[landing])>r: continue
            base=14 if b=='B03a' else int(cfg['power'])
            seq=[(0,base)]
            if b[:3]=='B13':
                rays[k]=release
                seq=[(8*i,10+(5 if b=='B13a' else 2)*i) for i in range(5)]
            if b[:3]=='B03':
                seq=[(10*i,base) for i in range(4)]
            for dt,x in seq: out[landing+dt].append((2,release,k,x))
        for _,release,k,x in sorted(v for v in out[t] if v[0]==2):
            b=towers[k]; cfg=B[b[:3]]
            if any(at<=release and j==k and h<=0 for at,j,h in flow): continue
            if b[:3]=='B13' and (hp_t[k]<=0 or rays[k]!=release): continue
            if b[:3]=='B17':
                if mark[k]: x*=1.25
                mark[k]=True
            physical=cfg['type']=='physical'
            defense=int(e['armor'] if physical else e['resist'])
            if physical:
                ignore=10 if b=='B07' else 0
                defense=max(0,defense-ignore)
            dealt=hit(x*(1.25 if len(b)>3 else 1)*(1 if online[k] else .75),defense)
            hp-=dealt; damage[k]+=dealt
            if hp<=0: break
        if hp<=0: break
        if t:
            increment,remainder=divmod(remainder+1,20)
            bank=min(100,bank+increment)
    if verbose: print('damage/locks/structure hp after blows',dict(damage),locks,flow)
    return spent,max(hp,0),finish-(t+1) if hp<=0 else 0

def check_receipts(levels):
    """Only arithmetic and legal placements; not survival on previous waves."""
    for n,keep,expect in ((9,['P02'],656),(15,['P02','P11'],932),(18,['P03','P13'],1158)):
        lv=levels[n-1]
        initial={r['pad']:r['building'] for r in lv['openings'][1]}
        cost=lambda b:int(B[b]['cost'])
        assert all(initial[p]==('B04' if n==9 else 'B13') for p in keep)
        opening=sum(map(cost,initial.values()))
        assert opening<=lv['supplies']
        if n==9:
            assert 'P05' not in initial and 'P03' not in initial
            initial.update(P05='B06',P03='B04')
            money=lv['supplies']-opening
            for amount,rest in [(95,19),(80,8),(48,29),(80,18),(80,7)]:
                money+=lv['income']-amount
                assert money==rest
            assert money+lv['income']+sum(cost(b)*3//4 for p,b in initial.items() if p not in keep)==48*2+64*3+80
        losses=sum((cost(b)+3)//4 for p,b in initial.items() if p not in keep)
        tax=sum(min(24,sum(g['count']*8 for g in w['groups'] if g['enemy']=='E13')) for w in lv['waves'][:-1])
        available=lv['supplies']+lv['income']*(len(lv['waves'])-1)-losses-tax
        print(lv['id'],'opening/losses/tax/purchasing power',opening,losses,tax,available)
        assert available==expect
    # (instance, bonus, online ticks, start, end, positive service)
    def bonus(rows,ticks):
        return max([0]+[x for _,x,on,start,end,served in rows if start and end and 2*on>=ticks and served])
    good=('R1',12,10,1,1,1); idle=('R2',24,20,1,1,0); last=('R3',24,19,1,0,1)
    assert bonus([idle],20)==0 and bonus([good,last],20)==12
    assert bonus([good,('R4',24,20,1,1,1)],20)==24 and bonus([good],21)==0
    assert [x*2+65*3//4-65 for x in (12,0)]==[7,-17]
    assert min(120,40+70)-80==30 and 40-80<=0
    assert divmod(19+0,20)==(0,19) and divmod(19+1,20)==(1,0)


def run(src,verbose=False):
    if not __debug__: raise SystemExit('Do not use -O')
    levels=json.loads(src.read_text(encoding='utf8'))['levels']
    nine,fifteen,last=(levels[i-1] for i in (9,15,18))
    assert nine['pads']['P11']==[22,5]
    old=dict(nine,pads=dict(nine['pads'],P11=[16,16]))
    arrows='0204a 0704a 1004 1104a'; mixed='0203a 0704a 1004 1104a'
    bolt='0207 0707 1007 1107'; mirror='0113b 0313a 1213 1313 1413'
    repair=((300,'A03','P07'),(850,'A03','P02'))
    old_fire=repair+((1020,'A01',''),)
    repair_arc=((400,'A03','P07'),repair[1]); fire=repair_arc+(old_fire[-1],)
    cases=[
        ('09-old-six',old,bolt+' 0107 0507',(),0,(690,0,12)),
        ('09-old-four',old,bolt,(),0,(460,236,0)),
        ('09-new-four',nine,bolt,(),0,(460,0,357)),
        ('09-old-arc',old,arrows,old_fire,45,(656,437,0)),
        ('09-no-fire',nine,arrows,repair_arc,45,(656,22,0)),
        ('09-new-arc',nine,arrows,fire,45,(656,0,150)),
        ('09-short',nine,mixed,repair,40,(692,0,96)),
        ('15-no-reach',fifteen,'0213 0413 0713 1013 1113',(),0,(725,284,0)),
        ('15-reach',fifteen,'0213 0413 0713b 1013 1113',(),0,(928,0,98)),
        ('18-empty',last,mirror,(),0,(1131,67,0)),
        ('18-repair',last,mirror,((940,'A03','P03'),),0,(1131,0,150)),
        ('18-stars',last,'0113b 0313a 1217 1317 1417 0817',(),0,(1216,0,140))]
    check_receipts(levels)
    checks=0
    for ident,lv,line,casts,bank,expected in cases:
        result=trial(lv,line,casts,bank,verbose)
        print(ident,'cost/hp/ticks left',result)
        check(result==expected,ident)
        if casts and result[-1]>=20:
            for delay in range(1,11):
                # Each input late separately, then all late together.
                for ix in range(len(casts)+1):
                    late=tuple((t+(delay if ix in (i,len(casts)) else 0),s,k) for i,(t,s,k) in enumerate(casts))
                    check(trial(lv,line,late,bank)[-1]>=20,(ident,ix,delay))
                    checks+=1
    print(f'PASS {len(cases)} isolated boss probes; {checks} delayed-control checks (not campaign runs)')
    # Held A03/A01 from the immediately preceding wave, not a reset at planning.
    carry={'A03':380,'A01':320}
    for label,plan,bank,rem,rules,expected,result_wanted in (
        ('old-cooldown',old_fire,45,0,carry,[(300,'A03','cooldown',59)],(656,113,0)),
        ('new-ready',fire,45,0,{},[],(656,0,150)),
        ('new-full-cooldown',fire,45,0,carry,[],(656,0,150)),
        ('one-short',fire,44,0,carry,[(1020,'A01','balance',34)],(656,22,0)),
        ('one-interval-carried',fire,44,1,carry,[],(656,0,150)),
    ):
        rejected=[]
        result=trial(nine,arrows,plan,bank,remainder=rem,inherited_cd=rules,rejected=rejected)
        print('09-carry',label,result,'rejected',rejected)
        check(rejected==expected and result==result_wanted,label)
    for delay in range(1,11):
        for ix in range(4):
            late=tuple((t+(delay if ix in (i,3) else 0),sp,pad) for i,(t,sp,pad) in enumerate(fire))
            check(trial(nine,arrows,late,45,inherited_cd=carry)[-1]>=20,('carry-delay',ix,delay))
    # W6 may run longer. This bound uses the final spawn, not a W6 combat victory.
    last_spawn=max(g['start']+g['interval']*(g['count']-1) for g in nine['waves'][5]['groups'])
    check(last_spawn==480,'09-w6-last-spawn')
    check(min(100,9+last_spawn//20+12)==45,'09-w6-reserve-bound')
    print('PASS 5 isolated carry probes; 40 delay checks with worst cooldown bounds; W6 resource floor only')
if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/'levels'/'Campaign.json','--trace' in sys.argv[2:])

