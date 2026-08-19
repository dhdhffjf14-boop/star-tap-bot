#!/usr/bin/env python3
import asyncio, hashlib, hmac, json, os, sqlite3, time, urllib.parse
from contextlib import closing
from aiohttp import ClientSession, web

BOT_TOKEN = os.getenv('BOT_TOKEN', '').strip()
BASE_URL = os.getenv('BASE_URL', '').rstrip('/')
PORT = int(os.getenv('PORT', '8080'))
DB_PATH = os.getenv('DB_PATH', 'game.db')
API = f"https://api.telegram.org/bot{BOT_TOKEN}"

PACKS = {
    'pack_50':  (50,  5_000,  '5 000 монет'),
    'pack_100': (100, 12_000, '12 000 монет'),
    'pack_250': (250, 35_000, '35 000 монет'),
    'pack_500': (500, 80_000, '80 000 монет'),
}

HTML = r'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<title>Star Tap</title>
<style>
:root{--bg:#0c0f17;--card:#151a27;--card2:#1d2434;--txt:#f6f7fb;--muted:#9ba6bd;--accent:#8b5cf6;--accent2:#22d3ee;--good:#35d07f}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;min-height:100%;background:radial-gradient(circle at 20% 0%,#27204d 0,transparent 38%),radial-gradient(circle at 90% 10%,#12374a 0,transparent 35%),var(--bg);color:var(--txt);font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
body{padding:calc(14px + env(safe-area-inset-top)) 14px calc(24px + env(safe-area-inset-bottom));overflow-x:hidden}
.wrap{max-width:720px;margin:auto}.top,.row{display:flex;align-items:center;justify-content:space-between;gap:10px}
.brand{font-weight:900;font-size:22px}.badge{padding:9px 12px;background:#ffffff10;border:1px solid #ffffff14;border-radius:14px;font-weight:700}
.card{background:linear-gradient(145deg,#ffffff0d,#ffffff06);border:1px solid #ffffff16;box-shadow:0 16px 60px #0008;border-radius:24px;padding:16px;margin-top:14px;backdrop-filter:blur(14px)}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:10px}.stat{background:#ffffff09;border:1px solid #ffffff10;border-radius:18px;padding:14px}.stat b{font-size:21px;display:block}.stat span,.small{font-size:12px;color:var(--muted)}
.hero{text-align:center;padding:20px 12px}.coin{width:min(58vw,250px);aspect-ratio:1;border-radius:50%;margin:8px auto 18px;display:grid;place-items:center;font-size:min(22vw,92px);cursor:pointer;user-select:none;background:radial-gradient(circle at 35% 25%,#fff7a8 0 7%,#ffd94a 8% 28%,#ffae16 29% 68%,#c86c00 69%);border:8px solid #ffc53d;box-shadow:0 0 0 5px #7e4708,0 24px 70px #ffb00033,inset 0 -18px 30px #9f570055;transition:transform .06s ease}.coin:active{transform:scale(.94)}
.float{position:fixed;pointer-events:none;font-weight:900;font-size:22px;animation:fly .8s ease-out forwards}@keyframes fly{to{transform:translateY(-80px) scale(1.25);opacity:0}}
.progress{height:12px;background:#ffffff12;border-radius:999px;overflow:hidden}.progress>i{display:block;height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));width:0}
.btn{border:0;border-radius:15px;padding:13px 15px;font-weight:800;color:#fff;background:linear-gradient(135deg,var(--accent),#6d45df);cursor:pointer}.btn.secondary{background:#ffffff10;border:1px solid #ffffff16}.btn.good{background:linear-gradient(135deg,#16a765,var(--good))}
.shop{display:grid;grid-template-columns:1fr 1fr;gap:10px}.pack{background:var(--card2);border:1px solid #ffffff11;border-radius:18px;padding:14px}.pack h3{margin:0 0 4px;font-size:16px}.pack p{margin:0 0 12px;color:var(--muted);font-size:13px}.pack .btn{width:100%}
h2{font-size:17px;margin:0 0 12px}.toast{position:fixed;left:50%;bottom:calc(20px + env(safe-area-inset-bottom));transform:translateX(-50%);background:#111827ef;border:1px solid #ffffff1b;padding:12px 15px;border-radius:14px;max-width:88vw;display:none;z-index:20}
.tabs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:14px}.tab{padding:12px 6px;border-radius:14px;border:1px solid #ffffff10;background:#ffffff08;color:#fff;font-weight:800}.tab.active{background:#ffffff18}.page{display:none}.page.active{display:block}
@media(max-width:420px){.shop{grid-template-columns:1fr}.brand{font-size:20px}}
</style>
</head>
<body>
<div class="wrap">
<div class="top"><div class="brand">⭐ STAR TAP</div><div class="badge">🪙 <span id="coinsTop">0</span></div></div>
<div class="tabs"><button class="tab active" data-page="game">🎮 Игра</button><button class="tab" data-page="upgrades">⚡ Прокачка</button><button class="tab" data-page="shop">⭐ Донат</button></div>
<section id="game" class="page active">
<div class="card stats"><div class="stat"><b id="level">1</b><span>Уровень</span></div><div class="stat"><b id="power">1</b><span>Монет за тап</span></div><div class="stat"><b id="rebirths">0</b><span>Перерождения</span></div><div class="stat"><b id="coins">0</b><span>Баланс</span></div></div>
<div class="card hero"><div id="coin" class="coin">⭐</div><b>Нажимай на звезду</b><div class="small" style="margin-top:5px">Прокачивай силу и уровень</div></div>
<div class="card"><div class="row"><b>Опыт</b><span id="xpTxt" class="small">0 / 100</span></div><div class="progress" style="margin-top:10px"><i id="xpBar"></i></div><button id="daily" class="btn good" style="width:100%;margin-top:14px">🎁 Ежедневная награда</button></div>
</section>
<section id="upgrades" class="page">
<div class="card"><h2>⚡ Улучшения</h2><div class="row"><div><b>Сила тапа +1</b><div class="small">Цена: <span id="upgradePrice">100</span> монет</div></div><button id="upgrade" class="btn">Купить</button></div></div>
<div class="card"><h2>♻️ Перерождение</h2><p class="small">Сбрасывает прогресс, но даёт постоянный бонус +25% к заработку.</p><div class="row"><b>Нужно: <span id="rebirthPrice">25000</span> 🪙</b><button id="rebirth" class="btn secondary">Переродиться</button></div></div>
</section>
<section id="shop" class="page"><div class="card"><h2>⭐ Магазин Telegram Stars</h2><div class="shop">
<div class="pack"><h3>5 000 🪙</h3><p>Быстрый старт</p><button class="btn buy" data-pack="pack_50">50 ⭐</button></div>
<div class="pack"><h3>12 000 🪙</h3><p>Выгоднее</p><button class="btn buy" data-pack="pack_100">100 ⭐</button></div>
<div class="pack"><h3>35 000 🪙</h3><p>Большой набор</p><button class="btn buy" data-pack="pack_250">250 ⭐</button></div>
<div class="pack"><h3>80 000 🪙</h3><p>Максимальный набор</p><button class="btn buy" data-pack="pack_500">500 ⭐</button></div>
</div><p class="small" style="margin-top:12px">Монеты начисляются только после подтверждённой оплаты Telegram.</p></div></section>
</div><div id="toast" class="toast"></div>
<script>
const tg=window.Telegram?.WebApp;if(tg){tg.ready();tg.expand()}
const initData=tg?.initData||"";let profile=null,pendingTaps=0,tapTimer=null;
function toast(s){const e=document.getElementById("toast");e.textContent=s;e.style.display="block";clearTimeout(e._t);e._t=setTimeout(()=>e.style.display="none",2200)}
function fmt(n){return Math.floor(n).toLocaleString("ru-RU")}
async function api(path,body={}){const r=await fetch(path,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({initData,...body})});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||"Ошибка сервера");return j}
function render(){if(!profile)return;coinsTop.textContent=fmt(profile.coins);coins.textContent=fmt(profile.coins);level.textContent=profile.level;power.textContent=fmt(profile.tap_power_effective);rebirths.textContent=profile.rebirths;xpTxt.textContent=`${profile.xp} / ${profile.xp_needed}`;xpBar.style.width=Math.min(100,profile.xp/profile.xp_needed*100)+"%";upgradePrice.textContent=fmt(profile.upgrade_price);rebirthPrice.textContent=fmt(profile.rebirth_price)}
async function load(){try{profile=await api("/api/profile");render()}catch(e){toast(e.message)}}
async function flushTaps(){if(!pendingTaps)return;const n=pendingTaps;pendingTaps=0;try{profile=await api("/api/tap",{count:n});render()}catch(e){toast(e.message)}}
coin.addEventListener("pointerdown",e=>{pendingTaps++;if(profile){profile.coins+=profile.tap_power_effective;profile.xp+=1;render()}const f=document.createElement("div");f.className="float";f.textContent="+"+(profile?.tap_power_effective||1);f.style.left=e.clientX+"px";f.style.top=e.clientY+"px";document.body.appendChild(f);setTimeout(()=>f.remove(),850);if(tg?.HapticFeedback)tg.HapticFeedback.impactOccurred("light");clearTimeout(tapTimer);tapTimer=setTimeout(flushTaps,300)});
daily.onclick=async()=>{try{profile=await api("/api/daily");render();toast("🎁 Награда получена!")}catch(e){toast(e.message)}};
upgrade.onclick=async()=>{try{profile=await api("/api/upgrade");render();toast("⚡ Улучшено!")}catch(e){toast(e.message)}};
rebirth.onclick=async()=>{try{profile=await api("/api/rebirth");render();toast("♻️ Перерождение выполнено!")}catch(e){toast(e.message)}};
document.querySelectorAll(".buy").forEach(b=>b.onclick=async()=>{try{const j=await api("/api/invoice",{pack:b.dataset.pack});if(!tg?.openInvoice)return toast("Открой игру внутри Telegram");tg.openInvoice(j.url,status=>{if(status==="paid"){toast("✅ Оплата принята");setTimeout(load,900)}else if(status==="failed")toast("❌ Оплата не прошла")})}catch(e){toast(e.message)}});
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{document.querySelectorAll(".tab").forEach(x=>x.classList.remove("active"));document.querySelectorAll(".page").forEach(x=>x.classList.remove("active"));b.classList.add("active");document.getElementById(b.dataset.page).classList.add("active")});
window.addEventListener("pagehide",flushTaps);load();
</script></body></html>'''

def db():
    con=sqlite3.connect(DB_PATH);con.row_factory=sqlite3.Row;return con

def init_db():
    with closing(db()) as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS users(
          user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
          coins INTEGER NOT NULL DEFAULT 0, xp INTEGER NOT NULL DEFAULT 0,
          level INTEGER NOT NULL DEFAULT 1, tap_power INTEGER NOT NULL DEFAULT 1,
          rebirths INTEGER NOT NULL DEFAULT 0, last_daily INTEGER NOT NULL DEFAULT 0,
          last_tap_window INTEGER NOT NULL DEFAULT 0, tap_window_count INTEGER NOT NULL DEFAULT 0,
          created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payments(
          charge_id TEXT PRIMARY KEY,user_id INTEGER NOT NULL,payload TEXT NOT NULL,
          stars INTEGER NOT NULL,coins INTEGER NOT NULL,created_at INTEGER NOT NULL
        );''')
        con.commit()

def ensure_user(user):
    uid=int(user['id'])
    with closing(db()) as con:
        con.execute('''INSERT INTO users(user_id,username,first_name,created_at) VALUES(?,?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,first_name=excluded.first_name''',
        (uid,user.get('username'),user.get('first_name'),int(time.time())))
        con.commit()

def validate_init_data(raw):
    if not raw: raise web.HTTPUnauthorized(text=json.dumps({'error':'Открой игру из Telegram'},ensure_ascii=False),content_type='application/json')
    parsed=dict(urllib.parse.parse_qsl(raw,keep_blank_values=True));got_hash=parsed.pop('hash',None)
    if not got_hash: raise web.HTTPUnauthorized(text=json.dumps({'error':'Нет подписи Telegram'},ensure_ascii=False),content_type='application/json')
    auth_date=int(parsed.get('auth_date','0') or 0)
    if abs(time.time()-auth_date)>86400: raise web.HTTPUnauthorized(text=json.dumps({'error':'Сессия устарела. Открой игру заново.'},ensure_ascii=False),content_type='application/json')
    data_check_string='\n'.join(f'{k}={v}' for k,v in sorted(parsed.items()))
    secret_key=hmac.new(b'WebAppData',BOT_TOKEN.encode(),hashlib.sha256).digest()
    expected=hmac.new(secret_key,data_check_string.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected,got_hash): raise web.HTTPUnauthorized(text=json.dumps({'error':'Неверная подпись Telegram'},ensure_ascii=False),content_type='application/json')
    try:user=json.loads(parsed['user'])
    except Exception: raise web.HTTPUnauthorized(text=json.dumps({'error':'Не найден пользователь Telegram'},ensure_ascii=False),content_type='application/json')
    ensure_user(user);return user

async def auth_json(request):
    data=await request.json();return data,validate_init_data(data.get('initData',''))

def profile_for(uid):
    with closing(db()) as con:
        r=con.execute('SELECT * FROM users WHERE user_id=?',(uid,)).fetchone();mult=1.0+r['rebirths']*.25;effective=max(1,int(r['tap_power']*mult))
        return {'user_id':uid,'coins':r['coins'],'xp':r['xp'],'level':r['level'],'tap_power':r['tap_power'],'tap_power_effective':effective,'rebirths':r['rebirths'],'xp_needed':100+(r['level']-1)*35,'upgrade_price':100*(r['tap_power']**2),'rebirth_price':25000*(r['rebirths']+1)}

def add_xp_and_level(con,uid,xp_add):
    r=con.execute('SELECT xp,level FROM users WHERE user_id=?',(uid,)).fetchone();xp=r['xp']+xp_add;level=r['level']
    while xp>=100+(level-1)*35: xp-=100+(level-1)*35;level+=1
    con.execute('UPDATE users SET xp=?,level=? WHERE user_id=?',(xp,level,uid))

async def index(_): return web.Response(text=HTML,content_type='text/html')
async def api_profile(request):
    _,u=await auth_json(request);return web.json_response(profile_for(int(u['id'])))

async def api_tap(request):
    data,u=await auth_json(request);uid=int(u['id']);count=max(1,min(int(data.get('count',1)),30));now=int(time.time())
    with closing(db()) as con:
        r=con.execute('SELECT tap_power,rebirths,last_tap_window,tap_window_count FROM users WHERE user_id=?',(uid,)).fetchone();window,used=r['last_tap_window'],r['tap_window_count']
        if window!=now: window,used=now,0
        accepted=max(0,min(count,18-used));effective=max(1,int(r['tap_power']*(1+r['rebirths']*.25)))
        if accepted:
            con.execute('UPDATE users SET coins=coins+?,last_tap_window=?,tap_window_count=? WHERE user_id=?',(accepted*effective,window,used+accepted,uid));add_xp_and_level(con,uid,accepted)
        con.commit()
    return web.json_response(profile_for(uid))

async def api_daily(request):
    _,u=await auth_json(request);uid=int(u['id']);now=int(time.time())
    with closing(db()) as con:
        r=con.execute('SELECT last_daily,level FROM users WHERE user_id=?',(uid,)).fetchone()
        if now-r['last_daily']<20*3600:
            left=20*3600-(now-r['last_daily']);raise web.HTTPBadRequest(text=json.dumps({'error':f'Награда уже получена. Осталось примерно {left//3600+1} ч.'},ensure_ascii=False),content_type='application/json')
        reward=500+r['level']*75;con.execute('UPDATE users SET coins=coins+?,last_daily=? WHERE user_id=?',(reward,now,uid));con.commit()
    return web.json_response(profile_for(uid))

async def api_upgrade(request):
    _,u=await auth_json(request);uid=int(u['id'])
    with closing(db()) as con:
        r=con.execute('SELECT coins,tap_power FROM users WHERE user_id=?',(uid,)).fetchone();price=100*(r['tap_power']**2)
        if r['coins']<price: raise web.HTTPBadRequest(text=json.dumps({'error':'Недостаточно монет'},ensure_ascii=False),content_type='application/json')
        con.execute('UPDATE users SET coins=coins-?,tap_power=tap_power+1 WHERE user_id=?',(price,uid));con.commit()
    return web.json_response(profile_for(uid))

async def api_rebirth(request):
    _,u=await auth_json(request);uid=int(u['id'])
    with closing(db()) as con:
        r=con.execute('SELECT coins,rebirths FROM users WHERE user_id=?',(uid,)).fetchone();price=25000*(r['rebirths']+1)
        if r['coins']<price: raise web.HTTPBadRequest(text=json.dumps({'error':'Пока не хватает монет для перерождения'},ensure_ascii=False),content_type='application/json')
        con.execute('UPDATE users SET coins=0,xp=0,level=1,tap_power=1,rebirths=rebirths+1 WHERE user_id=?',(uid,));con.commit()
    return web.json_response(profile_for(uid))

async def tg(method,payload=None):
    async with ClientSession() as s:
        async with s.post(f'{API}/{method}',json=payload or {}) as r:
            j=await r.json()
            if not j.get('ok'): raise RuntimeError(f'Telegram {method}: {j}')
            return j['result']

async def api_invoice(request):
    data,u=await auth_json(request);pack=data.get('pack')
    if pack not in PACKS: raise web.HTTPBadRequest(text=json.dumps({'error':'Неизвестный товар'},ensure_ascii=False),content_type='application/json')
    stars,coins,title=PACKS[pack];payload=f"{pack}:{int(u['id'])}"
    url=await tg('createInvoiceLink',{'title':title,'description':f'Игровая валюта STAR TAP: {coins:,} монет'.replace(',',' '),'payload':payload,'currency':'XTR','prices':[{'label':title,'amount':stars}]})
    return web.json_response({'url':url})

async def send_start(chat_id,first_name=''):
    kb={'inline_keyboard':[[{'text':'🎮 Играть','web_app':{'url':BASE_URL+'/'}}]]}
    await tg('sendMessage',{'chat_id':chat_id,'text':f"Привет, {first_name or 'игрок'}! ⭐\n\nДобро пожаловать в STAR TAP.\nИграй, прокачивай силу тапа, делай перерождения и покупай наборы за Stars.",'reply_markup':kb})

async def handle_update(upd):
    if 'pre_checkout_query' in upd:
        q=upd['pre_checkout_query'];payload=q.get('invoice_payload','');ok=False
        try:
            pack,uid=payload.split(':',1);expected=PACKS.get(pack);ok=bool(expected and q.get('currency')=='XTR' and q.get('total_amount')==expected[0] and int(uid)==int(q['from']['id']))
        except Exception: pass
        p={'pre_checkout_query_id':q['id'],'ok':ok}
        if not ok:p['error_message']='Товар или сумма не совпадают. Попробуй снова.'
        await tg('answerPreCheckoutQuery',p);return
    msg=upd.get('message')
    if not msg:return
    user=msg.get('from',{})
    if user:ensure_user(user)
    sp=msg.get('successful_payment')
    if sp:
        uid=int(user['id']);payload=sp.get('invoice_payload','');charge=sp.get('telegram_payment_charge_id','')
        try:
            pack,payload_uid=payload.split(':',1)
            if int(payload_uid)!=uid or pack not in PACKS or sp.get('currency')!='XTR':return
            stars,coins,_=PACKS[pack]
            if sp.get('total_amount')!=stars:return
            with closing(db()) as con:
                cur=con.execute('INSERT OR IGNORE INTO payments(charge_id,user_id,payload,stars,coins,created_at) VALUES(?,?,?,?,?,?)',(charge,uid,payload,stars,coins,int(time.time())))
                if cur.rowcount:con.execute('UPDATE users SET coins=coins+? WHERE user_id=?',(coins,uid))
                con.commit()
            await tg('sendMessage',{'chat_id':msg['chat']['id'],'text':f'✅ Оплата получена!\nНачислено: {coins:,} 🪙'.replace(',',' ')})
        except Exception as e:print('payment error',e)
        return
    text=msg.get('text','')
    if text.startswith('/start'):await send_start(msg['chat']['id'],user.get('first_name',''))
    elif text.startswith('/profile'):
        p=profile_for(int(user['id']));await tg('sendMessage',{'chat_id':msg['chat']['id'],'text':f"👤 Профиль\n🪙 Монеты: {p['coins']:,}\n⭐ Уровень: {p['level']}\n⚡ Сила: {p['tap_power_effective']}\n♻️ Перерождения: {p['rebirths']}".replace(',',' ')})

async def poll_loop():
    offset=0
    while True:
        try:
            updates=await tg('getUpdates',{'offset':offset,'timeout':30,'allowed_updates':['message','pre_checkout_query']})
            for upd in updates:
                offset=upd['update_id']+1
                try:await handle_update(upd)
                except Exception as e:print('update error:',e)
        except asyncio.CancelledError:raise
        except Exception as e:print('poll error:',e);await asyncio.sleep(2)

async def on_startup(app):
    app['poller']=asyncio.create_task(poll_loop())
    try:await tg('setMyCommands',{'commands':[{'command':'start','description':'Открыть игру'},{'command':'profile','description':'Мой профиль'}]})
    except Exception as e:print('setMyCommands:',e)

async def on_cleanup(app):
    app['poller'].cancel()
    try:await app['poller']
    except asyncio.CancelledError:pass

def main():
    if not BOT_TOKEN:raise SystemExit('Ошибка: задай BOT_TOKEN')
    if not BASE_URL.startswith('https://'):raise SystemExit('Ошибка: BASE_URL должен быть публичным HTTPS адресом')
    init_db();app=web.Application(client_max_size=1_000_000)
    app.add_routes([web.get('/',index),web.post('/api/profile',api_profile),web.post('/api/tap',api_tap),web.post('/api/daily',api_daily),web.post('/api/upgrade',api_upgrade),web.post('/api/rebirth',api_rebirth),web.post('/api/invoice',api_invoice)])
    app.on_startup.append(on_startup);app.on_cleanup.append(on_cleanup);web.run_app(app,host='0.0.0.0',port=PORT)

if __name__=='__main__':main()
