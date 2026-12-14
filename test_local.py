import os,time,hmac,json,subprocess
from urllib.parse import urlencode
from unittest.mock import patch
os.environ.update(TELEGRAM_TOKEN='dummy',BOYAKA_TOKEN='newdummy',TASHBOSS_CONNECT='0',BASE_URL='https://tashboss.onrender.com')
import api
from fastapi.testclient import TestClient
from economy import fresh,step
c=TestClient(api.app)
assert c.get('/health').json()['version']=='0.8'
assert 'BOYAKA' in c.get('/').text
msg={'message':{'chat':{'type':'private','id':7},'text':'/start'}}
assert c.post('/telegram/webhook',json=msg).status_code==403
ans=c.post('/telegram/webhook',json=msg,headers={'X-Telegram-Bot-Api-Secret-Token':api.SECRET}).json()
assert ans['reply_markup']['inline_keyboard'][0][0]['web_app']['url']==api.BASE
assert 'BOYAKA' in ans['text']
assert 'BOYAKA' in ans['reply_markup']['inline_keyboard'][0][0]['text']
p={'auth_date':str(int(time.time())),'user':'{"id":7}'}
key=hmac.digest(b'WebAppData',b'dummy','sha256')
p['hash']=hmac.digest(key,('\n'.join(k+'='+v for k,v in sorted(p.items()))).encode(),'sha256').hex()
with patch.object(api,'persist',return_value={'ok':1}) as fn:
    assert c.post('/api',json=dict(data=urlencode(p),a='load')).status_code==200
    assert fn.call_args.args[0]=='7'
    p['user']='{"id":9}'
    assert c.post('/api',json=dict(data=urlencode(p),a='load')).status_code==403
print('HTTP + Telegram OK (mock storage)')
if __name__=='__main__':
    ops=[[1,'daily',None],[1,'buy',0],[2,'tap',None],[5,'load',None],[7,'task',1]]
    ops+=[[t,'tap',None] for t in range(8,60)]
    ops+=[[1000,'man',0],[1100,'up',0],[1300,'buyMax',1],[1400,'buy',2],[1500,'badge',2],[1510,'rush',None]]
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
for old,user,name,expected in [
    (target,api.BOT,'BOYAKA','configured'),
    (target,api.BOT,'TashBoss','configured_name_mismatch'),
    ('https://example.org',api.BOT,'BOYAKA','different_webhook'),
    ('','wrong','BOYAKA','wrong_bot')
]:
    replies=[{'username':user},{'url':old},{'name':name},{'name':''},{'name':''},{'name':''}]
    with patch.object(api.httpx,'post',side_effect=[Mock(json=lambda x=x:dict(ok=True,result=x)) for x in replies]) as post:
        api.configure()
        assert api.hook_status==expected
        assert api.verified_name==('BOYAKA' if expected=='configured' else None)
        assert all('/set' not in c.args[0] for c in post.call_args_list)
print('Telegram read-only checks OK')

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
assert request_start(api.SECRET).status_code==403
assert request_start(api.NEW_SECRET).json()['method']=='sendMessage'
p={'auth_date':str(int(time.time())),'user':'{"id":7}'}
key=hmac.digest(b'WebAppData',b'newdummy','sha256')
p['hash']=hmac.digest(key,('\n'.join(k+'='+v for k,v in sorted(p.items()))).encode(),'sha256').hex()
assert api.auth(urlencode(p),int(time.time()))[0]=='7'
print('Both bots OK (mock Telegram)')
