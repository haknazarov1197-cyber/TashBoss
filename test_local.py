import os,time,hmac,json,subprocess
from urllib.parse import urlencode
from unittest.mock import patch
os.environ.update(TELEGRAM_TOKEN='dummy',BOYAKA_TOKEN='newdummy',TASHBOSS_CONNECT='0',BASE_URL='https://tashboss.onrender.com')
import api
from fastapi.testclient import TestClient
from economy import fresh,step
c=TestClient(api.app)
assert c.get('/health').json()['version']=='1.1'
assert 'BOYAKA' in c.get('/').text
msg={'message':{'chat':{'type':'private','id':7},'text':'/start'}}
assert c.post('/telegram/webhook',json=msg).status_code==404
if __name__=='__main__':
    ops=[[1,'daily',None],[1,'buy',0],[2,'tap',None],[5,'load',None],[7,'task',1]]
    ops+=[[t,'tap',None] for t in range(8,60)]
    ops+=[[1000,'man',0],[1100,'up',0],[1300,'buyMax',1],[1400,'buy',2],[1500,'badge',2],[1510,'rush',None]]
    ops+=[[1600,'event',0],[1663,'item',1],[1665,'project',0],[1965,'collect',None],[1966,'region',0],[1967,'guess',7]]
    ops+=[[2000+j*5000,'buy',j] for j in range(3,12)]+[[90000,'invest',0],[90001,'daily',None]]
    js="""let {act,fresh}=require('./game.js'),s=fresh(0);for(let [t,a,i] of %s){act(s,t,a,i);console.log(JSON.stringify(s))}"""%json.dumps(ops)
    states=subprocess.check_output(['node','-e',js],text=True).splitlines()
    s=fresh(0)
    for op,row in zip(ops,states):
        step(s,*op)
        assert all(s[k]==v for k,v in json.loads(row).items()),op
    print(len(ops),'steps OK')


from unittest.mock import Mock
target=api.BASE+'/telegram/webhook'
old_menu={'type':'web_app','web_app':{'url':api.BASE+'/'}}
for user,url,status,count in [(api.BOT,target,'disconnected',7),('wrong',target,'wrong_bot',1),(api.BOT,'https://example.org','other_service',2)]:
    replies=[{'username':user},{'url':url},True,{'url':''},old_menu,True,{'type':'default'}]
    with patch.object(api.httpx,'post',side_effect=[Mock(json=lambda x=x:dict(ok=True,result=x)) for x in replies]) as post:
        api.configure()
        assert api.hook_status==status and post.call_count==count
        if count==7:
            assert post.call_args_list[2].args[0].endswith('/deleteWebhook')
            assert not post.call_args_list[2].kwargs['json']['drop_pending_updates']
def simulate(replies):
    with patch.object(api.httpx,'post',side_effect=[Mock(json=lambda x=x:dict(ok=True,result=x)) for x in replies]) as post:
        api.connect_new()
        return post.call_args_list

assert len(simulate([{'username':'wrong'}]))==1 and not api.new_verified
path='/telegram/boyakagame'
menu={'type':'web_app','text':'Play','web_app':{'url':api.BASE}}
calls=simulate([{'username':api.NEW_BOT},{'url':''},True,{'url':api.BASE+path},{'type':'default'},True,menu])
assert api.new_status=='configured' and calls[2].kwargs['json']['secret_token']==api.NEW_SECRET
msg['message']['text']='/start@BoyakaGameBot code'
def request_start(secret):
    return c.post(path,json=msg,headers={'X-Telegram-Bot-Api-Secret-Token':secret})
assert request_start('wrong').status_code==403
assert request_start(api.NEW_SECRET).json()['method']=='sendMessage'
p={'auth_date':str(int(time.time())),'user':'{"id":7}'}
key=hmac.digest(b'WebAppData',b'newdummy','sha256')
p['hash']=hmac.digest(key,('\n'.join(k+'='+v for k,v in sorted(p.items()))).encode(),'sha256').hex()
assert api.auth(urlencode(p),int(time.time()))[0]=='7'
with patch.object(api,'persist',return_value={'ok':1}) as fn:
    assert c.post('/api',json=dict(data=urlencode(p),a='load')).status_code==200
    oldkey=hmac.digest(b'WebAppData',b'dummy','sha256')
    p.pop('hash')
    p['hash']=hmac.digest(oldkey,('\n'.join(k+'='+v for k,v in sorted(p.items()))).encode(),'sha256').hex()
    assert c.post('/api',json=dict(data=urlencode(p),a='load')).status_code==403
    assert fn.call_count==1
print('Old bot rejected, new bot accepted (mock Telegram)')

from economy import day_of,trio,week_of,event_index
legacy=fresh(1)
legacy.update(b=2000,total=5000,gems=4)
step(legacy,1,'load')
assert (legacy['b'],legacy['total'],legacy['gems'],legacy['weekly'])==(2000,5000,4,0)
step(legacy,1,'project',0)
step(legacy,300,'collect')
assert legacy['b']==1900
step(legacy,301,'collect')
step(legacy,301,'collect')
assert legacy['b']==2020 and legacy['total']==5020
step(legacy,301,'item',0)
step(legacy,301,'item',0)
assert legacy['b']==1770 and legacy['bonus']==5
step(legacy,301,'region',12)
step(legacy,301,'region',1)
assert legacy['region']==12
step(legacy,301+7*86400,'load')
assert legacy['weekly']==0
demo=fresh(10)
demo['l'][0]=1
step(demo,10,'event',0)
step(demo,42,'event',0)
step(demo,74,'load')
assert demo['b']==604
step(demo,74,'event',0)
assert demo['until']==70
x=fresh(100)
step(x,100,'guess',trio(day_of(100)))
step(x,100,'combo')
assert not x['won']
x['l']=[20]*12
step(x,100,'combo')
assert x['won'] and x['gems']==5
earned=x['total']
step(x,100,'combo')
assert x['total']==earned
step(x,86500,'load')
assert not x['won'] and not x['solved']
msg['message']['text']='/start '+('d'*20)
assert request_start(api.NEW_SECRET).json()['reply_markup']['inline_keyboard'][0][0]['web_app']['url'].endswith('?ref='+'d'*20)
print('Migration, timer, combo, region, rewards and invitation OK')

from economy import income,TIERS,PRICES
full=fresh(0)
full.update(l=[1]*12,b=10**13)
costs=0
actions=[]
for kind in ('man','up'):
    for tier,mult in enumerate(TIERS[kind]):
        for j in range(12):
            slot=j+12*tier
            for n in range(2):
                actions.append([0,kind,slot])
                step(full,0,kind,slot)
            costs+=PRICES[j]*mult
            assert full[kind][j]==tier+1 and full['b']==10**13-costs
assert sum(full['man'])==24 and sum(full['up'])==60 and income(full,0)==24
js="""let {act,fresh}=require('./game.js'),s=fresh(0);s.l.fill(1);s.b=1e13;for(let op of %s)act(s,...op);console.log(JSON.stringify(s))"""%json.dumps(actions)
assert all(full[k]==v for k,v in json.loads(subprocess.check_output(['node','-e',js],text=True)).items())
legacy=fresh(0)
legacy.update(b=10**6,l=[1]*12,man=[1]*12,up=[1]*12)
step(legacy,2,'up',48)
assert legacy['b']>=10**6 and legacy['up'][0]==1 and income(legacy,0)==4
step(legacy,2,'man',12)
assert income(legacy,0)==8
print('24 managers, 60 upgrades, duplicate and out-of-order purchases, migration OK')
