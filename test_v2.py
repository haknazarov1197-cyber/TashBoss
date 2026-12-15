import json, subprocess,sys,types
from copy import deepcopy
from unittest.mock import MagicMock
from economy import fresh,step,period,payout,quote,reward,TIERS,ITEMS,PREV

def test_rules():
    s=fresh(0)
    step(s,0,'buy',0)
    step(s,30,'load')
    assert s['b']==0
    step(s,30,'start',0)
    step(s,31,'start',0)
    assert s['b']==0
    step(s,40,'load')
    assert s['b']==5 and not s['active']
    step(s,50,'load')
    assert s['b']==5
    s['b']=105
    step(s,50,'man',0)
    step(s,52,'load')
    assert s['b']==5
    step(s,52+9000,'load')
    assert s['b']==9005
    p=deepcopy(s)
    p.update(b=0,t=0,bank=[1]*12,partners=3)
    p['man'][0]=0
    del p['capital']
    step(p,0,'load')
    step(p,0,'load')
    assert p['b']==12 and p['man'][0]==1 and p['capital']==150
    s['b']=10**15
    for n in (25,50,100,200,300,400,500,1000,2000,5000,10000):
        step(s,s['t'],'buyNext',0)
        assert s['l'][0]==n
    assert quote(s,0,'buyMax')==(0,0)
    for i,cost in enumerate(ITEMS):
        p=fresh(0)
        p['b']=cost
        step(p,0,'item',i)
        assert p['items']==0
        p['l']=[20]*12
        if PREV[i]>=0:
            step(p,0,'item',i)
            assert p['items']==0
            p['items']=1<<PREV[i]
        step(p,0,'item',i)
        assert p['b']==0 and p['items']>>i&1
        step(p,0,'avatar',dict(sex=1,name='Zebo'))
        p.update(run=10**6,gems=3)
        step(p,0,'gemUp',0)
        step(p,0,'invest',0)
        assert p['sex']==1 and p['items']>>i&1 and p['gemUp'][0]==1 and not any(p['l'])
        assert p['capital']==5 and p['points']==5 and not reward(p)
        step(p,0,'buy',0)
        step(p,0,'fundUp',0)
        assert p['capital']==5 and p['points']==2
    print('Manual, idle, migration, goals, property, reset OK')

def test_api():
    from fastapi.testclient import TestClient
    from unittest.mock import patch
    import importlib
    firestore=MagicMock()
    firestore.transactional=lambda f:f
    db=MagicMock()
    tx=db.transaction.return_value
    doc=db.collection.return_value.document.return_value.collection.return_value.document.return_value
    saved={}
    def write(ref,data,**kw):
        if ref is doc:saved.update(deepcopy(data))
    tx.set.side_effect=write
    doc.get.return_value.to_dict.side_effect=lambda:deepcopy(saved)
    doc.get.return_value.exists=False
    with patch.dict(sys.modules,{'firebase_admin':types.SimpleNamespace(credentials=None,firestore=firestore),'google.cloud.firestore_v1.base_query':types.SimpleNamespace(FieldFilter=None)}):
        import api
        with patch.object(api,'database',return_value=db),patch.object(api,'auth',return_value=('1','')):
            c=TestClient(api.app)
            h={'Origin':api.PLAY,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'}
            assert c.options('/api',headers=h).headers['access-control-allow-origin']==api.PLAY
            assert c.options('/api',headers=dict(h,Origin='https://wrong.invalid')).status_code==400
            obj={'a':'batch','i':{'id':'a'*32,'ops':[['daily',None],['buy',0],['start',0]]}}
            r=c.post('/api',json=obj)
            assert r.status_code==200,r.text
            doc.get.return_value.exists=True
            assert c.post('/api',json=obj).json()['s']['l'][0]==1
            obj['i']['ops']=[['tap',None]]
            assert c.post('/api',json=obj).status_code==400
            assert c.get('/health').json()['version']=='2.2'
    print('API, CORS and repeat batches OK with mocked auth and storage')

def test_new_features():
    s=fresh(1)
    step(s,1,'load')
    assert not s['taught']
    step(s,1,'avatar',{'sex':1,'name':'Zebo'})
    step(s,1,'guide')
    assert s['taught'] and s['b']==35
    step(s,1,'car',0)
    assert 'car' not in s
    s['items']=1
    step(s,1,'car',0)
    assert s['car']==0
    step(s,1,'buy',0)
    s['b']=2000
    step(s,1,'bundle',[0,12])
    assert s['up'][0]==2 and s['b']==1300
    step(s,1,'bundle',[0,12])
    assert s['b']==1300
    step(s,1,'man',0)
    step(s,1,'contract',0)
    step(s,150,'load')
    assert s['gems']==2 and s['sales'][0]>0
    step(s,152,'load')
    assert s['gems']==2
    for i in range(30):
     step(s,86400*i+201,'daily')
     step(s,86400*i+201,'daily')
    assert s['days']==30 and s['gems']==57
    print('2.1 guide/garage/bundle/contract/calendar OK')

def test_night():
    s=fresh(0)
    step(s,0,'buy',0)
    s['man'][0]=1
    assert step(s,36000,'load')==9000
    assert step(s,36000,'load')==0
    step(s,36000,'night',0)
    assert s['night']==0
    del s['night']
    assert step(s,72000,'load')==18000 and s['night']==1
    s['night']=0
    s['gems']=76
    for i,h in enumerate([2,3,4,6,8]):
        t=s['t']
        step(s,t,'night',i)
        step(s,t,'night',i)
        assert s['night']==i+1
        assert step(s,t+36000,'load')==9000*h
    step(s,s['t'],'night',5)
    assert s['gems']==0
    print('Offline limits, migration and duplicate purchases OK')

if __name__=='__main__':
    test_night()
    test_new_features()
    test_rules()
    test_api()
