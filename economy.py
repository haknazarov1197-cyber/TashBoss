"""Server-side rules for BOYAKA 1.3."""
import re
from math import ceil

PRICES = [35,160,650,2700,12500,65000,280000,1250000,6200000,32000000,160000000,900000000]
PROFIT = [1,4,14,52,220,1100,4500,21000,100000,510000,2600000,15000000]
MODES = {'buy':1,'buy5':5,'buy10':10,'buyMax':20}
TIERS={'man':(3,24),'up':(5,15,45,135,405)}
VECTORS = ('l','man','up','bank','phase')

def fresh(t):
    return dict(b=0,total=0,e=120,t=t,taps=0,day=-1,done=0,boost=0,refs=0,
                gems=0,medals=0,claimed=0,partners=0,record=0,days=0,
                **{k:[0]*12 for k in VECTORS})

def earn(s,n):
    s['total']+=n
    s['b']+=n

ITEMS=[25000, 250000, 2500000, 25000000, 500000000, 250000000000, 4000000, 80000000, 2500000000, 50000000000, 1500, 150000, 3000000000000, 15000000000000]
FIRMS=[3, 4, 5, 6, 8, 11, 5, 7, 9, 10, 1, 4, 12, 12]
LEVELS=[10, 18, 28, 40, 60, 105, 30, 50, 75, 90, 3, 15, 130, 160]
PREV=[-1, 0, 1, 2, 3, 4, -1, 6, 7, 8, -1, -1, 5, 9]

def unlocked(s,i):
    return (sum(map(bool,s['l']))>=FIRMS[i] and sum(s['l'])>=LEVELS[i]
            and (PREV[i]<0 or s['items'] & (1<<PREV[i])))

BONUS=[5,8,10,12,15,20,8,12,16,25,5,10,30,40]
PLANS=[(100,300,20),(5000,1800,1500),(100000,7200,50000)]
def day_of(t):return (t+18000)//86400
def week_of(t):return (day_of(t)+3)//7

def trio(day):
    pool=list(range(12))
    mask=0
    for _ in range(3):
        day=day*48271%2147483647
        mask|=1<<pool.pop(day%len(pool))
    return mask

def income(s,i):
    base=s['l'][i]*PROFIT[i]*(1+s['partners'])
    return ((base*(100+s.get('bonus',0))+99)//100)*(1<<s['man'][i])*(1+s['up'][i])

def event_index(s,t):
    count=sum(map(bool,s['l']))
    return (((t//900+17)*48271%2147483647)%count) if count else -1

def step(s,t,a,i=None):
    for k,v in dict(items=0,bonus=0,plan=-1,end=0,region=-1,slot=-1,hot=-1,until=0,week=-1,weekly=0,
                    comboDay=-1,raised=0,solved=0,won=0,hint=-1).items():s.setdefault(k,v)
    t=max(t,s['t'])
    day=day_of(t)
    if s['week']!=week_of(t):s.update(week=week_of(t),weekly=0)
    if s['comboDay']!=day:s.update(comboDay=day,raised=0,solved=0,won=0,hint=-1)
    before=s['b']
    start_total=s['total']
    elapsed=t-s['t']
    d=min(7200,elapsed)
    extra=max(0,min(d,s['until']-s['t']))
    s['t']=t
    s['e']=min(120,s['e']+elapsed*2)
    levels=s['l']
    for j,v in enumerate(levels):
        if not v:continue
        period=(4+2*(j%4))//(2 if s['man'][j] else 1)
        cycles,left=divmod(s['phase'][j]+d,period)
        s['phase'][j]=left
        boosted=extra if s['hot']==j else 0
        base=income(s,j)
        s['bank'][j]+=(d+9*boosted)*base
        if cycles:
            remain=(left+9*max(0,boosted-(d-left)))*base
            earn(s,s['bank'][j]-remain)
            s['bank'][j]=remain
    away=s['b']-before
    rate=sum(income(s,j) for j in range(12))
    if a=='avatar' and isinstance(i,dict):
        sex,name=i.get('sex'),i.get('name','')
        if type(sex) is int and sex in (0,1) and isinstance(name,str) and re.fullmatch(r"[A-Za-zА-Яа-яЁёҚқҒғЎўҲҳ0-9 ’‘'-]{0,18}",name):
            s.update(sex=sex,name=name.strip())
    if type(i) is int:
        if a=='item' and 0<=i<len(ITEMS) and unlocked(s,i) and not s['items']>>i&1 and s['b']>=ITEMS[i]:
            s['items']|=1<<i
            s['bonus']+=BONUS[i]
            s['b']-=ITEMS[i]
        if a=='project' and s['plan']==-1 and 0<=i<len(PLANS) and s['b']>=PLANS[i][0]:
            s.update(b=s['b']-PLANS[i][0],plan=i,end=t+PLANS[i][1])
        if a=='event' and i>=0 and i==event_index(s,t) and s['slot']!=t//900 and t>=s['until']:
            s.update(hot=i,until=t+60,slot=t//900)
        if a=='guess' and 0<i<4096 and i.bit_count()==3 and not s['solved']:
            s['hint']=(trio(day)&i).bit_count()
            if s['hint']==3:s['solved']=i
        if a=='region' and 0<=i<14 and s['region']==-1:s['region']=i
    if a=='collect' and s['plan']>=0 and s['end']<=t:
        principal,_,profit=PLANS[s['plan']]
        s.update(plan=-1,end=0,b=s['b']+principal)
        earn(s,profit)
    if a=='tap' and s['e']>0:
        if s.get('second')!=t: s.update(second=t,clicks=0)
        if s['clicks']<12:
            s['clicks']+=1
            s['e']-=1
            s['taps']+=1
            earn(s,(1+sum(levels))*(1+s['partners']))
    # Slot 0..11 is the original purchase. Including the tier prevents double taps buying the next slot.
    if a in TIERS and type(i) is int and 0<=i<12*len(TIERS[a]):
        tier,j=divmod(i,12)
        cost=PRICES[j]*TIERS[a][tier]
        if levels[j] and s[a][j]==tier and s['b']>=cost:
            s['b']-=cost
            s[a][j]+=1
            s['raised']|=1<<j
            if a=='man' and tier==0:s['phase'][j]//=2
    if type(i) is int and 0<=i<12:
        if a in MODES and (levels[i] or all(levels[:i])):
            price=count=0
            for j in range(levels[i],min(20,levels[i]+MODES[a])):
                nxt=ceil(PRICES[i]*1.65**j)
                if a=='buyMax' and price+nxt>s['b']: break
                price+=nxt
                count+=1
            if price<=s['b']:
                s['b']-=price
                levels[i]+=count
                if count:s['raised']|=1<<i
        if a=='task' and i<3 and (s['taps']>=25,levels[0]>0,rate>=10)[i] and not s['done']&(1<<i):
            s['done']|=1<<i
            earn(s,[30,50,250][i])
    day=(t+18000)//86400
    if a=='daily' and s['day']<day:
        j=s['days']%7
        s['days']+=1
        s['day']=day
        earn(s,[40,75,150,250,500,750,1500][j])
        s['gems']+=5 if j==6 else 1
    flags=[s['taps']>=100,any(s['man']),sum(map(bool,levels))>=3,max(levels)>=10,s['total']>=1000000,all(levels)]
    s['record']|=sum(1<<j for j,f in enumerate(flags) if f)
    if a=='badge' and type(i) is int and 0<=i<6 and (s['record'] & ~s['medals'])&(1<<i):
        s['medals']|=1<<i
        s['gems']+=3
    if a=='friends':
        s['gems']+=2*(s['refs']-s['claimed'])
        s['claimed']=s['refs']
    if a=='rush' and s['gems']>=3 and rate:
        s['gems']-=3
        earn(s,300*rate)
    if a=='invest' and type(i) is int and i==s['partners'] and i<5 and all(levels[:6+i]):
        s.update(hot=-1,until=0,b=35,e=120,partners=i+1,**{k:[0]*12 for k in VECTORS})
    if a=='boost' and t>=s['boost'] and s['e']<=60:
        s.update(e=s['e']+60,boost=t+60)
    for j,n in enumerate(levels):
        if n>=20:s['raised']|=1<<j
    if a=='combo' and s['solved'] and not s['won'] and (s['raised']&s['solved'])==s['solved']:
        earn(s,max(500,rate*600))
        s['gems']+=5
        s['won']=1
    s['weekly']+=s['total']-start_total
    return away
