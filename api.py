import os,json,time,hmac,secrets,re,threading,logging
from urllib.parse import parse_qsl,urlsplit
from pathlib import Path
from contextlib import asynccontextmanager
import httpx,firebase_admin
from firebase_admin import credentials,firestore
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse
from economy import fresh,step,week_of

TOKEN=os.getenv('TELEGRAM_TOKEN','').strip()
HOST='tashboss.onrender.com'
production=os.getenv('RENDER_EXTERNAL_HOSTNAME')==HOST
BASE='https://'+HOST if production else (os.getenv('BASE_URL') or 'https://'+HOST).rstrip('/')
BOT='TashBoss_bot'
NEW_BOT='BoyakaGameBot'
PLAY='https://boyaka-play.onrender.com'
NEW_TOKEN=os.getenv('BOYAKA_TOKEN','').strip()
NEW_SECRET=hmac.digest(NEW_TOKEN.encode(),b'boyaka-webhook', 'sha256').hex()
new_status='waiting_for_token' if not NEW_TOKEN else 'pending'
new_verified=False
APP_ID=os.getenv('__app_id') or 'default-app-id'
logging.getLogger('httpx').setLevel(logging.WARNING)
lock=threading.Lock()
db=None

def database():
    global db
    with lock:
        if db is None:
            conf=json.loads(os.environ['FIREBASE_CONFIG'])
            if not firebase_admin._apps:
                firebase_admin.initialize_app(credentials.Certificate(conf))
            db=firestore.client()
    return db

hook_status='pending' if TOKEN else 'disabled'
legacy_main=None

def game_menu(menu):
    if not isinstance(menu,dict) or menu.get('type')!='web_app':return False
    url=urlsplit((menu.get('web_app') or {}).get('url',''))
    return menu.get('type')=='web_app' and url.hostname==HOST and url.scheme=='https' and url.path.rstrip('/') in ('','/webapp')

def configure():
    global hook_status,legacy_main
    def send(method,**args):
        global hook_status
        hook_status=method
        result=httpx.post(f'https://api.telegram.org/bot{TOKEN}/{method}',json=args,timeout=10).json()
        if not result.get('ok'):raise ValueError(method)
        return result['result']
    if not TOKEN or BASE!='https://'+HOST or TOKEN==NEW_TOKEN:
        hook_status='disabled'
        return
    account=send('getMe')
    if account['username'].lower()!=BOT.lower():
        hook_status='wrong_bot'
        return
    legacy_main=bool(account.get('has_main_web_app'))
    target=BASE+'/telegram/webhook'
    current=send('getWebhookInfo')['url']
    if current and current!=target:
        hook_status='other_service'
        return
    if current==target:
        send('deleteWebhook',drop_pending_updates=False)
        if send('getWebhookInfo')['url']==target:raise ValueError('webhook')
    if game_menu(send('getChatMenuButton')):
        send('setChatMenuButton',menu_button={'type':'default'})
        if game_menu(send('getChatMenuButton')):
            hook_status='menu_pending'
            raise ValueError('menu')
    hook_status='disconnected'

def connect():
    global hook_status
    for delay in (0,5,20):
        if delay:time.sleep(delay)
        try:
            configure()
            break
        except Exception:
            hook_status='failed_'+hook_status
    print('BoyAka Telegram:',hook_status,flush=True)

brand_status='pending'

def sync_brand(call):
    global brand_status
    ok=True
    for lang in ('','ru','uz','en'):
        params={'language_code':lang} if lang else {}
        for field,key in [('Name','name'),('Description','description'),('ShortDescription','short_description')]:
            try:
                old=call('getMy'+field,**params)[key]
                new=re.sub(r'(?<![\w@/])boy ?aka(?![\w/-]|\.\w)','BoyAka',old,flags=re.I)
                if old!=new:
                    call('setMy'+field,**params,**{key:new})
                    if call('getMy'+field,**params)[key]!=new:ok=False
            except Exception:
                ok=False
    brand_status='verified' if ok else 'partial'

def connect_new():
    global new_status,new_verified
    def call(method,**params):
        global new_status
        new_status=method
        data=httpx.post(f'https://api.telegram.org/bot{NEW_TOKEN}/{method}',json=params,timeout=10).json()
        if not data.get('ok'):raise ValueError(method)
        return data['result']
    if not NEW_TOKEN or BASE!='https://'+HOST:return
    for delay in (0,5,20,45):
        if delay:time.sleep(delay)
        try:
            if call('getMe')['username'].lower()!=NEW_BOT.lower():
                new_status='wrong_bot'
                return
            new_verified=True
            url=BASE+'/telegram/boyakagame'
            current=call('getWebhookInfo')['url']
            if current and current!=url:
                new_status='different_webhook'
                return
            call('setWebhook',url=url,secret_token=NEW_SECRET,allowed_updates=['message'])
            if call('getWebhookInfo')['url']!=url:raise ValueError('webhook')
            menu={'type':'web_app','text':'Play','web_app':{'url':PLAY}}
            # Set the default menu before verifying. Telegram can return a cached
            # menu for a short time after changing the Web App URL.
            if not call('setChatMenuButton',menu_button=menu):
                raise ValueError('menu')
            for pause in (1,3,8):
                time.sleep(pause)
                current_menu=call('getChatMenuButton') or {}
                actual=(current_menu.get('web_app') or {}).get('url','')
                if actual.rstrip('/')==PLAY:break
            else:
                new_status='menu_mismatch'
                continue
            sync_brand(call)
            new_status='configured'
            return
        except Exception:
            new_status='failed_'+new_status

@asynccontextmanager
async def lifespan(app):
    if production and os.getenv('TASHBOSS_CONNECT','1')!='0':
        threading.Thread(target=connect,daemon=True).start()
        if NEW_TOKEN:threading.Thread(target=connect_new,daemon=True).start()
    yield

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware,allow_origins=[PLAY],allow_methods=['POST'],allow_headers=['Content-Type'])

@app.get('/')
@app.get('/webapp')
def home():
    return FileResponse(Path(__file__).with_name('index.html'),headers={'Cache-Control':'no-store'})

@app.get('/world.webp')
def world_art():
    return FileResponse(Path(__file__).with_name('world.webp'),media_type='image/webp')

@app.get('/ride.webp')
def ride_art():
    return FileResponse(Path(__file__).with_name('ride.webp'),media_type='image/webp')

@app.get('/heroine.webp')
def heroine():
    return FileResponse(Path(__file__).with_name('heroine.webp'),media_type='image/webp')

@app.get('/ranks.webp')
def ranks():
    return FileResponse(Path(__file__).with_name('ranks.webp'),media_type='image/webp')

@app.get('/health')
def health():return {'version':'2.4','service':'BoyAka','branding':brand_status,'TashBoss_bot':hook_status,'legacy_main_app':legacy_main,'BoyakaGameBot':new_status}

@app.post('/telegram/boyakagame')
async def hook(request:Request):
    if not NEW_TOKEN or not new_verified or not secrets.compare_digest(request.headers.get('x-telegram-bot-api-secret-token','').encode(),NEW_SECRET.encode()):
        raise HTTPException(403)
    msg=(await request.json()).get('message') or {}
    chat=msg.get('chat') or {}
    cmd=(msg.get('text') or '').lower().split()
    if chat.get('type')!='private' or not cmd or cmd[0] not in ('/start','/start@'+NEW_BOT.lower()):return {}
    link=PLAY
    if len(cmd)>1 and re.fullmatch('[0-9a-f]{20}',cmd[1]):link+='/?ref='+cmd[1]
    return dict(method='sendMessage',chat_id=chat['id'],text='Добро пожаловать в BoyAka! Зарабатывай игровые BYK, открой самсахону и построй свою бизнес-империю.',
                reply_markup={'inline_keyboard':[[{'text':'Играть в BoyAka','web_app':{'url':link}}]]})

def auth(raw,t):
    if not isinstance(raw,str) or len(raw)>10000:raise HTTPException(403)
    try:
        pairs=parse_qsl(raw,keep_blank_values=True,strict_parsing=True)
        p=dict(pairs)
        if len(p)!=len(pairs):raise ValueError()
        sig=p.pop('hash')
        check='\n'.join(f'{k}={v}' for k,v in sorted(p.items()))
        if not NEW_TOKEN:raise HTTPException(403)
        if not new_verified:raise HTTPException(503)
        key=hmac.digest(b'WebAppData',NEW_TOKEN.encode(),'sha256')
        if not hmac.compare_digest(hmac.digest(key,check.encode(),'sha256').hex(),sig):
            raise HTTPException(403)
        if not -30<=t-int(p['auth_date'])<86400:raise ValueError()
        uid=json.loads(p['user'])['id']
        if type(uid)!=int or uid<=0:raise ValueError()
        return str(uid),p.get('start_param','')
    except (KeyError,ValueError,TypeError):raise HTTPException(403)

def public(v):
    state=v.get('state',{})
    return dict(car=state.get('car',-1),sex=state.get('sex',0),name=state.get('name',''),code=v['code'],score=v['score'],items=state.get('items',0),
                region=state.get('region',-1),owned=sum(bool(x) for x in state.get('l',[])))

def persist(uid,ref,t,a,i):
    from google.cloud.firestore_v1.base_query import FieldFilter
    client=database()
    root=client.collection('artifacts').document(APP_ID)
    players=root.collection('tashboss_v05')
    doc=players.document(uid)
    week=root.collection('boyaka_weeks').document(str(week_of(t)))
    def match(code,tx=None):
        return players.where(filter=FieldFilter('code','==',code)).limit(1).get(transaction=tx)
    @firestore.transactional
    def apply(tx):
        snap=doc.get(transaction=tx)
        if snap.exists:
            values=snap.to_dict()
            s=values['state']
            code=values['code']
        else:
            s=fresh(t)
            code=secrets.token_hex(10)
            values={}
            if isinstance(ref,str) and re.fullmatch('[0-9a-f]{20}',ref):
                matches=match(ref,tx)
                if matches and matches[0].id!=uid:values['parent']=ref
        elapsed=max(0,t-s['t'])
        old_region=s.get('region',-1)
        previous=s.get('weekly',0) if s.get('week')==week_of(t) else 0
        if a=='batch':
            recent=values.get('recent',[])
            away=step(s,t,'load')
            if i['id'] not in recent:
                for action,index in i['ops']:
                    step(s,t,action,index)
                values['recent']=(recent+[i['id']])[-24:]
        else:
            away=step(s,t,a,i)
        parent=values.get('parent')
        if parent and not values.get('active') and s['l'][0] and s['taps']>=25:
            inviter=match(parent,tx)
            if inviter and inviter[0].id!=uid:
                tx.update(inviter[0].reference,{'state.refs':firestore.Increment(1)})
                values['active']=True
                s['gems']+=2
        values.update(state=s,score=s['total'],code=code)
        tx.set(doc,values)
        if s['weekly']!=previous or a in ('region','item','boards','avatar','car') or (a=='batch' and any(k in ('region','item','avatar','invest','car') for k,_ in i['ops'])):
            tx.set(week.collection('scores').document(code),dict(public(values),points=s['weekly']))
        delta=s['weekly']-(previous if old_region>=0 else 0)
        if s['region']>=0 and delta>0:
            tx.set(week.collection('teams').document(str(s['region'])),{'points':firestore.Increment(delta)},merge=True)
        return dict(s=s,code=code,elapsed=elapsed,away=away,bot=NEW_BOT),parent
    out,parent=apply(client.transaction())
    if a=='boards':
        try:
            if i==1:
                friends=[public(v.to_dict()) for v in players.where(filter=FieldFilter('parent','==',out['code'])).stream()]
                if parent:friends.extend(public(v.to_dict()) for v in match(parent))
                out['friends']=sorted(friends,key=lambda x:-x['score'])[:50]
            else:
                out['top']=[public(v.to_dict()) for v in players.order_by('score',direction='DESCENDING').limit(20).stream()]
                out['weekly']=[v.to_dict() for v in week.collection('scores').order_by('points',direction='DESCENDING').limit(20).stream()]
                out['teams']={v.id:v.get('points') for v in week.collection('teams').stream()}
        except Exception:out['boardError']=True
    return out

# Ephemeral card URLs shared across local web workers.
import base64,io,tempfile
from PIL import Image
from fastapi.responses import Response
cards=Path(tempfile.gettempdir())/'boyaka-cards'
cards.mkdir(mode=0o700,exist_ok=True)

@app.post('/card')
def card(payload:dict):
    uid,_=auth(payload.get('data'),int(time.time()))
    raw=payload.get('image')
    if not isinstance(raw,str) or len(raw)>2000000:raise HTTPException(413)
    try:
        with Image.open(io.BytesIO(base64.b64decode(raw,validate=True)),formats=['JPEG']) as im:
            if im.size!=(1080,1920):raise ValueError()
            buffer=io.BytesIO()
            im.convert('RGB').save(buffer,'JPEG',quality=92)
    except (ValueError,OSError,Image.DecompressionBombError):raise HTTPException(400)
    now=time.time()
    for old in cards.glob('*.jpg'):
        try:
            if now-old.stat().st_mtime>=600:old.unlink(missing_ok=True)
        except FileNotFoundError:pass
    if sum(1 for _ in cards.glob('*.jpg'))>=250:raise HTTPException(429)
    key=secrets.token_hex(24)
    path=cards/(key+'.jpg')
    path.write_bytes(buffer.getvalue())
    timer=threading.Timer(601,lambda:path.unlink(missing_ok=True))
    timer.daemon=True
    timer.start()
    url=BASE+'/card/'+path.name
    result={'view':url,'file':url+'?download=1'}
    if payload.get('share') is True:
        photo=dict(type='photo',id=key,photo_url=url,thumbnail_url=url,photo_width=1080,photo_height=1920,
                   caption=('BoyAka’dagi dunyom' if payload.get('uz') else 'Мой мир в BoyAka')+' · @BoyakaGameBot')
        try:
            response=httpx.post(f'https://api.telegram.org/bot{NEW_TOKEN}/savePreparedInlineMessage',
                json=dict(user_id=int(uid),result=photo,allow_user_chats=True,allow_bot_chats=True,
                          allow_group_chats=True,allow_channel_chats=True),timeout=12).json()
            if response.get('ok'):result['id']=response['result']['id']
        except (KeyError,ValueError,httpx.HTTPError):pass
    return result

@app.api_route('/card/{key}.jpg',methods=['GET','HEAD'])
def fetch_card(key:str,download:bool=False):
    if not re.fullmatch('[a-f0-9]{48}',key):raise HTTPException(404)
    path=cards/(key+'.jpg')
    try:
        if time.time()-path.stat().st_mtime>=600:
            path.unlink(missing_ok=True)
            raise HTTPException(404)
        data=path.read_bytes()
    except FileNotFoundError:raise HTTPException(404)
    mode='attachment' if download else 'inline'
    return Response(data,media_type='image/jpeg',headers={'Content-Disposition':mode+'; filename="BoyAka.jpg"',
        'Access-Control-Allow-Origin':'*','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})


@app.post('/api')
def play(payload:dict):
    t=int(time.time())
    uid,ref=auth(payload.get('data'),t)
    a=payload.get('a')
    allowed=('night','guide','car','contract','bundle','avatar','start','buy','buy5','buy10','buyMax','buyNext','up','man','gemUp','fundUp',
             'task','daily','badge','rush','friends','invest','region','guess','combo','item','event','project','collect')
    if a=='batch':
        batch=payload.get('i')
        if not isinstance(batch,dict) or not isinstance(batch.get('id'),str) or not re.fullmatch('[0-9a-f]{32}',batch['id']):
            raise HTTPException(400)
        ops=batch.get('ops')
        if not isinstance(ops,list) or not 1<=len(ops)<=16:raise HTTPException(400)
        for op in ops:
            if not isinstance(op,list) or len(op)!=2 or op[0] not in allowed:raise HTTPException(400)
    elif a not in allowed+('load','boards'):raise HTTPException(400)
    try:return persist(uid,ref or payload.get("ref"),t,a,payload.get('i'))
    except Exception:raise HTTPException(503,'Game storage unavailable') from None
