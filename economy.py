"""Server-side rules for TashBoss 0.5."""
from math import ceil

PRICES = [35,160,650,2700,12500,65000,280000,1250000,6200000,32000000,160000000,900000000]
PROFIT = [1,4,14,52,220,1100,4500,21000,100000,510000,2600000,15000000]
MODES = {'buy':1,'buy5':5,'buy10':10,'buyMax':20}
VECTORS = ('l','man','up','bank','phase')

def fresh(t):
    return dict(b=0,total=0,e=120,t=t,taps=0,day=-1,done=0,boost=0,refs=0,
                gems=0,medals=0,claimed=0,partners=0,record=0,days=0,
                **{k:[0]*12 for k in VECTORS})

def earn(s,n):
    s['total']+=n
    s['b']+=n

def income(s,i):
    return s['l'][i]*PROFIT[i]*(1+s['man'][i])*(1+s['up'][i])*(1+s['partners'])

def step(s,t,a,i=None):
    before=s['b']
    elapsed=max(0,t-s['t'])
    s['t']=max(t,s['t'])
    s['e']=min(120,s['e']+elapsed*2)
    d=min(7200,elapsed)
    levels=s['l']
    for j,v in enumerate(levels):
        if not v: continue
        period=(4+2*(j%4))//(1+s['man'][j])
        cycles,left=divmod(s['phase'][j]+d,period)
        s['phase'][j]=left
        s['bank'][j]+=d*income(s,j)
        if cycles:
            remain=left*income(s,j)
            earn(s,s['bank'][j]-remain)
            s['bank'][j]=remain
    away=s['b']-before
    rate=sum(income(s,j) for j in range(12))
    if a=='tap' and s['e']>0:
        if s.get('second')!=t: s.update(second=t,clicks=0)
        if s['clicks']<12:
            s['clicks']+=1
            s['e']-=1
            s['taps']+=1
            earn(s,(1+sum(levels))*(1+s['partners']))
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
        if a in ('up','man') and levels[i] and not s[a][i]:
            price=PRICES[i]*(3 if a=='man' else 5)
            if price<=s['b']:
                s['b']-=price
                s[a][i]=1
                if a=='man':s['phase'][i]//=2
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
        s.update(b=35,e=120,partners=i+1,**{k:[0]*12 for k in VECTORS})
    if a=='boost' and t>=s['boost'] and s['e']<=60:
        s.update(e=s['e']+60,boost=t+60)
    return away
