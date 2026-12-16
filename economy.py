"""Server-side rules for BoyAka 2.1."""
import re
from math import ceil

PRICES = [35,160,650,2700,12500,65000,280000,1250000,6200000,32000000,160000000,900000000]
PERIOD=[2,6,15,30,60,120,150,300,360,480,600,900]
PAY=[5,14,42,145,620,2900,12000,51000,240000,1150000,5400000,27000000]
MARKS=[25,50,100,200,300,400,500,1000,2000,5000,10000]
MULT=[1,1,2,2,3,3,5,10,15,25,50]
MODES={'buy':1,'buy5':5,'buy10':10,'buyNext':0,'buyMax':10000}
TIERS={'man':[3,24,150],'up':[5,15,45,135,405,900,1800,3600,7200],'gemUp':[2,5],'fundUp':[3,10]}
VECTORS = ('l','man','up','bank','phase')

HOURS = (1,2,3,4,6,8)
FEES = (3,6,12,20,35)

def fresh(t):
    return dict(night=0,b=35,total=0,t=t,taps=0,day=-1,done=0,boost=0,refs=0,
                gems=0,medals=0,claimed=0,partners=0,record=0,days=0,
                **{k:[0]*12 for k in VECTORS})

def earn(s,n):
    s['run']+=n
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

def period(s,i):
    n=s['l'][i]
    return max(1,PERIOD[i]//(1<<((n>=25)+(n>=50)+(n>=200)+(s['man'][i]>=3))))

def payout(s,i):
    n=s['l'][i]
    mult=MULT[sum(n>=x for x in MARKS)-1] if n>=25 else 1
    # Below one second, extra speed becomes additional output.
    speed=1<<((n>=25)+(n>=50)+(n>=200)+(s['man'][i]>=3))
    extra=max(1,speed//PERIOD[i])
    return (n*PAY[i]*mult*extra*(100+s['bonus'])*(50+s['capital'])*(4+s['up'][i]+2*s['gemUp'][i]+3*s['fundUp'][i])*(2 if s['man'][i]>=3 else 1)+19999)//20000

def cumulative(s,i,n):
    return (PRICES[i]*(30000*n+1000*n*(n-1)+3*n*(n-1)*(n-1)+[1350,650,320,130,60,30,18,12,9,6,4,3][i]*max(0,n-25)**3)*(9 if s['man'][i]>=2 else 10)+299999)//300000

def quote(s,i,a):
    n=s['l'][i]
    base=cumulative(s,i,n)
    goal=next((v for v in MARKS if v>n),10000)
    end=min(10000,n+(MODES[a] or (goal-n if n else 1)))
    if a=='buyMax':
        lo=n
        while lo<end:
            m=(lo+end+1)//2
            if cumulative(s,i,m)-base<=s['b']:lo=m
            else:end=m-1
        end=lo
    return end-n,cumulative(s,i,end)-base

def reward(s):
    return int(5*(s['run']/1000000)**0.25) if s['run']>=1000000 and all(s['l'][:6]) else 0

def event_index(s,t):
    count=sum(map(bool,s['l']))
    return (((t//900+17)*48271%2147483647)%count) if count else -1

GOALS=(10000,1000000,100000000,10000000000,1000000000000,100000000000000)
AWARDS=(1,2,3,4,5,6)

def promote(s):
    reached=sum(s['weekly']>=v for v in GOALS)
    prev=s.get('weekTier',0)
    if reached>prev:
        s['gems']+=sum(AWARDS[prev:reached])
    s['weekTier']=max(prev,reached)

def step(s,t,a,i=None):
    for k,v in dict(items=0,bonus=0,plan=-1,end=0,region=-1,slot=-1,hot=-1,until=0,week=-1,weekly=0,
                    comboDay=-1,raised=0,solved=0,won=0,hint=-1).items():s.setdefault(k,v)
    s.setdefault('taught',bool(any(s['l']) or s['total'] or s.get('sex') is not None))
    s.setdefault('sales',[0]*12)
    t=max(t,s['t'])
    day=day_of(t)
    if s['week']!=week_of(t):s.update(week=week_of(t),weekly=0,weekTier=0)
    if s['comboDay']!=day:s.update(comboDay=day,raised=0,solved=0,won=0,hint=-1)
    before=s['b']
    start_total=s['total']
    elapsed=t-s['t']
    tier=s.setdefault('night',1)
    d=min(HOURS[tier]*3600,elapsed)
    extra=max(0,min(d,s['until']-s['t']))
    s['t']=t
    levels=s['l']
    if 'capital' not in s:
        s.update(capital=50*s['partners'],points=0,run=0,active=0,
                 gemUp=[0]*12,fundUp=[0]*12)
        # Pay unfinished legacy cycles once and keep existing firms automated.
        s['b']+=sum(s['bank'])
        s['bank']=[0]*12
        s['phase']=[0]*12
        for j,n in enumerate(levels):
            if n:s['man'][j]=max(1,s['man'][j])
        if not levels[0]:s['b']=max(35,s['b'])
        s.pop('e',None)
        s.pop('boost',None)
    qualified=s['taps']
    window=min(d,max(0,s.get('deadline',0)-(t-elapsed)))
    for j,v in enumerate(levels):
        if not v or not (s['man'][j] or s['active']>>j&1):continue
        length=period(s,j)
        phase=s['phase'][j]
        cycles,left=divmod(phase+d,length)
        if not s['man'][j] and cycles:
            cycles,left=1,0
            s['active']&=~(1<<j)
        boosted=min(cycles,(phase+extra)//length) if s['hot']==j and extra else 0
        s['phase'][j]=left
        if cycles:
            revenue=(cycles+(s.get('eventMult',10)-1)*boosted)*payout(s,j)
            earn(s,revenue)
            s['sales'][j]+=revenue
            if s['sales'][j]>9007199254740991:s['sales'][j]=float(s['sales'][j])
            qualified+=min(cycles,(phase+window)//length)
            s['taps']+=cycles
    away=s['b']-before
    rate=sum(payout(s,j)//period(s,j) for j in range(12) if s['man'][j])
    s['weekly']+=s['total']-start_total
    start_total=s['total']
    promote(s)
    if a=='night' and type(i) is int and i==tier and tier<len(FEES) and s['gems']>=FEES[tier]:
        s['gems']-=FEES[tier]
        s['night']+=1
    if a=='guide':s['taught']=True
    if a=='car' and type(i) is int and 0<=i<6 and s['items']>>i&1:s['car']=i
    if s.get('deadline',0):
        if qualified>=s['target']:
            s['gems']+=2
            s['deadline']=0
        elif t>s['deadline']:s['deadline']=0
    if a=='contract' and type(i) is int and i==t//900 and levels[0] and s.get('contractSlot',-1)!=i and t>=s.get('deadline',0):
        s.update(contractSlot=i,deadline=t+120,target=s['taps']+10)
    if a=='bundle' and isinstance(i,list) and 1<=len(i)<=108 and all(type(k) is int and 0<=k<108 for k in i):
        copy=s['up'][:]
        due=0
        for idx in i:
            tier,j=divmod(idx,12)
            if not levels[j] or copy[j]!=tier:break
            copy[j]+=1
            due+=TIERS['up'][tier]*PRICES[j]
        else:
            if due<=s['b']:
                s['b']-=due
                s['up']=copy
                for idx in i:s['raised']|=1<<(idx%12)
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
            kind=((t//900)*48271%2147483647)%3
            length=max(period(s,i),[60,120,180][kind])
            s.update(hot=i,until=t+length,eventMult=[10,5,3][kind],eventLength=length,slot=t//900)
        if a=='guess' and 0<i<4096 and i.bit_count()==3 and not s['solved']:
            s['hint']=(trio(day)&i).bit_count()
            if s['hint']==3:s['solved']=i
        if a=='region' and 0<=i<14 and s['region']==-1:s['region']=i
    if a=='collect' and s['plan']>=0 and s['end']<=t:
        principal,_,profit=PLANS[s['plan']]
        s.update(plan=-1,end=0,b=s['b']+principal)
        earn(s,profit)
    if a in TIERS and type(i) is int and 0<=i<12*len(TIERS[a]):
        tier,j=divmod(i,12)
        wallet={'gemUp':'gems','fundUp':'points'}.get(a,'b')
        cost=TIERS[a][tier]*(PRICES[j] if wallet=='b' else 1)
        if levels[j] and s[a][j]==tier and s[wallet]>=cost:
            old=period(s,j)
            s[wallet]-=cost
            s[a][j]+=1
            s['phase'][j]=s['phase'][j]*period(s,j)//old
            s['raised']|=1<<j
    if type(i) is int and 0<=i<12:
        if a=='start' and levels[i] and not s['man'][i]:s['active']|=1<<i
        if a in MODES and (levels[i] or all(levels[:i])):
            count,price=quote(s,i,a)
            if count and price<=s['b']:
                old=period(s,i)
                s['b']-=price
                levels[i]+=count
                s['phase'][i]=s['phase'][i]*period(s,i)//old
                s['raised']|=1<<i
        if a=='task' and i<3 and (s['taps']>=25,levels[0]>0,rate>=10)[i] and not s['done']&(1<<i):
            s['done']|=1<<i
            earn(s,[30,50,250][i])
    day=(t+18000)//86400
    if a=='daily' and s['day']<day:
        j=s['days']%30
        s['days']+=1
        s['day']=day
        earn(s,[40, 75, 150, 250, 500, 750, 1500, 1000, 1250, 3000, 1750, 2000, 2250, 2500, 5500, 3000, 3250, 3500, 3750, 8000, 4250, 4500, 4750, 5000, 10500, 5500, 5750, 6000, 6250, 13000][j])
        s['gems']+=10 if j==29 else 5 if j in (6,13,20,27) else 1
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
    if a=='invest' and type(i) is int and i==s['partners'] and reward(s):
        gain=reward(s)
        s.update(hot=-1,until=0,b=35,partners=i+1,capital=s['capital']+gain,
                 points=s['points']+gain,active=0,run=0,raised=0,**{k:[0]*12 for k in VECTORS})
        levels=s['l']
    for j,n in enumerate(levels):
        if n>=10000:s['raised']|=1<<j
    if a=='combo' and s['solved'] and not s['won'] and (s['raised']&s['solved'])==s['solved']:
        earn(s,max(500,rate*600))
        s['gems']+=5
        s['won']=1
    s['weekly']+=s['total']-start_total
    promote(s)
    for key in ('b','total','weekly','run','taps'):
        if s[key]>9007199254740991:s[key]=float(s[key])
    return away
