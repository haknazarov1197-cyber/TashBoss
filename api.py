import os,json,time,hmac,secrets,re,threading,logging
from urllib.parse import parse_qsl
from pathlib import Path
from contextlib import asynccontextmanager
import httpx,firebase_admin
from firebase_admin import credentials,firestore
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse
from economy import fresh,step

TOKEN=os.getenv('TELEGRAM_TOKEN','').strip()
HOST='tashboss.onrender.com'
production=os.getenv('RENDER_EXTERNAL_HOSTNAME')==HOST
BASE='https://'+HOST if production else (os.getenv('BASE_URL') or 'https://'+HOST).rstrip('/')
BOT='TashBoss_bot'
APP_ID=os.getenv('__app_id') or 'default-app-id'
SECRET=hmac.digest(TOKEN.encode(),b'tashboss-05-webhook','sha256').hex()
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

hook_status='disabled'
verified_name=None
MIGRATE=True

def configure():
    global hook_status,verified_name
    def send(method,**args):
        global hook_status
        hook_status=method
        result=httpx.post(f'https://api.telegram.org/bot{TOKEN}/{method}',json=args,timeout=10).json()
        if not result.get('ok'):raise ValueError(method)
        return result['result']
    if not TOKEN or BASE!='https://'+HOST:
        hook_status='check_config'
        return
    if send('getMe')['username'].lower()!=BOT.lower():
        hook_status='wrong_bot'
        return
    target=BASE+'/telegram/webhook'
    if send('getWebhookInfo')['url']!=target:
        if not MIGRATE:
            hook_status='different_webhook'
            return
        send('setWebhook',url=target,secret_token=SECRET,allowed_updates=['message'])
        if send('getWebhookInfo')['url']!=target:
            raise ValueError('Webhook mismatch')
    hook_status='configured'
    for lang in ('','ru','uz','en'):
        opts={'language_code':lang} if lang else {}
        name=send('getMyName',**opts)['name']
        if name!='BOYAKA' and (not lang or name):
            if not MIGRATE:
                hook_status='configured_name_mismatch'
                return
            send('setMyName',name='BOYAKA',**opts)
            if send('getMyName',**opts)['name']!='BOYAKA':
                raise ValueError('Name mismatch')
    verified_name='BOYAKA'
    hook_status='configured'

def connect():
    global hook_status
    for delay in (0,5,20):
        if delay:time.sleep(delay)
        try:
            configure()
            break
        except Exception:
            hook_status='failed_'+hook_status
    print('BOYAKA Telegram:',hook_status,flush=True)

@asynccontextmanager
async def lifespan(app):
    if production and os.getenv('TASHBOSS_CONNECT','1')!='0':
        threading.Thread(target=connect,daemon=True).start()
    yield

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)

@app.get('/')
@app.get('/webapp')
def home():
    return FileResponse(Path(__file__).with_name('index.html'),headers={'Cache-Control':'no-store'})

@app.get('/health')
def health():return {'version':'0.7.1','service':'BOYAKA','telegram':hook_status,'bot_name':verified_name}

@app.post('/telegram/webhook')
async def hook(request:Request):
    if not TOKEN or not secrets.compare_digest(request.headers.get('x-telegram-bot-api-secret-token','').encode(),SECRET.encode()):
        raise HTTPException(403)
    msg=(await request.json()).get('message') or {}
    chat=msg.get('chat') or {}
    cmd=(msg.get('text') or '').lower().split()
    if chat.get('type')!='private' or not cmd or cmd[0] not in ('/start','/start@tashboss_bot'):return {}
    return dict(method='sendMessage',chat_id=chat['id'],text='Добро пожаловать в BOYAKA! Зарабатывай игровые BYK, открой самсахону и построй свою бизнес-империю.',
                reply_markup={'inline_keyboard':[[{'text':'Играть в BOYAKA','web_app':{'url':BASE}}]]})

def auth(raw,t):
    if not TOKEN or not isinstance(raw,str) or len(raw)>10000:raise HTTPException(403)
    try:
        pairs=parse_qsl(raw,keep_blank_values=True,strict_parsing=True)
        p=dict(pairs)
        if len(p)!=len(pairs):raise ValueError()
        sig=p.pop('hash')
        check='\n'.join(f'{k}={v}' for k,v in sorted(p.items()))
        key=hmac.digest(b'WebAppData',TOKEN.encode(),'sha256')
        if not hmac.compare_digest(hmac.digest(key,check.encode(),'sha256').hex(),sig):raise ValueError()
        if not -30<=t-int(p['auth_date'])<86400:raise ValueError()
        uid=json.loads(p['user'])['id']
        if type(uid)!=int or uid<=0:raise ValueError()
        return str(uid),p.get('start_param','')
    except (KeyError,ValueError,TypeError):raise HTTPException(403)

def persist(uid,ref,t,a,i):
    client=database()
    players=client.collection('artifacts').document(APP_ID).collection('tashboss_v05')
    doc=players.document(uid)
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
            if re.fullmatch('[0-9a-f]{20}',ref):
                from google.cloud.firestore_v1.base_query import FieldFilter
                matches=players.where(filter=FieldFilter('code','==',ref)).limit(1).get(transaction=tx)
                if matches and matches[0].id!=uid:
                    tx.update(matches[0].reference,{'state.refs':firestore.Increment(1)})
        away=step(s,t,a,i)
        tx.set(doc,{'state':s,'score':s['total'],'code':code})
        return dict(s=s,code=code,away=away,bot=BOT)
    out=apply(client.transaction())
    if a=='load':
        out['top']=[{'score':v.get('score'),'code':v.get('code')} for v in players.order_by('score',direction='DESCENDING').limit(10).stream()]
    return out

@app.post('/api')
def play(payload:dict):
    t=int(time.time())
    uid,ref=auth(payload.get('data'),t)
    a=payload.get('a')
    if a not in ('load','tap','buy','buy5','buy10','buyMax','up','man','task','daily','badge','rush','boost','friends','invest'):
        raise HTTPException(400)
    try:return persist(uid,ref,t,a,payload.get('i'))
    except Exception:raise HTTPException(503,'Game storage unavailable') from None
