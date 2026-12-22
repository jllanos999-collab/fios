/* Fi.OS · Trading en vivo (práctica)
   - MDS: MarketDataService. Binance público (REST + WebSocket, sin llave) para cripto y Twelve Data
     (a través del Worker de Cloudflare, que guarda la llave) para divisas, oro, acciones e índice.
     Todo sale normalizado como vela {time, open, high, low, close} (time = segundos UTC).
   - PT: motor de paper trading. Órdenes a mercado, Límite y Stop, con Stop Loss y Take Profit.
     Cada tick recalcula el PnL flotante, ejecuta las órdenes pendientes y cierra por SL/TP.
   - tradeScr(): pantalla "Trading en vivo" (V='trade') con la gráfica TradingChart (chart.html).
   Usa las funciones globales de index.html (S, L, m, save, render, toast, authz, dry, mktOpen…). */
'use strict';
const TSYM=[
 {s:'BTCUSDT',lb:'BTC/USDT',n:'Bitcoin',src:'bn',cat:'cr',dc:2,h:'24'},
 {s:'ETHUSDT',lb:'ETH/USDT',n:'Ethereum',src:'bn',cat:'cr',dc:2,h:'24'},
 {s:'SOLUSDT',lb:'SOL/USDT',n:'Solana',src:'bn',cat:'cr',dc:2,h:'24'},
 {s:'BNBUSDT',lb:'BNB/USDT',n:'BNB',src:'bn',cat:'cr',dc:2,h:'24'},
 {s:'XRPUSDT',lb:'XRP/USDT',n:'XRP',src:'bn',cat:'cr',dc:4,h:'24'},
 {s:'EUR/USD',lb:'EUR/USD',n:['Euro / Dólar','Euro / Dollar'],src:'td',cat:'fx',dc:5,h:'fx'},
 {s:'GBP/USD',lb:'GBP/USD',n:['Libra / Dólar','Pound / Dollar'],src:'td',cat:'fx',dc:5,h:'fx'},
 {s:'AUD/USD',lb:'AUD/USD',n:['Dólar australiano','Australian dollar'],src:'td',cat:'fx',dc:5,h:'fx'},
 {s:'NZD/USD',lb:'NZD/USD',n:['Dólar neozelandés','New Zealand dollar'],src:'td',cat:'fx',dc:5,h:'fx'},
 {s:'XAU/USD',lb:'XAU/USD',n:['Oro','Gold'],src:'td',cat:'cm',dc:2,h:'fx'},
 {s:'AAPL',lb:'AAPL',n:'Apple',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'NVDA',lb:'NVDA',n:'Nvidia',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'TSLA',lb:'TSLA',n:'Tesla',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'MSFT',lb:'MSFT',n:'Microsoft',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'KO',lb:'KO',n:'Coca-Cola',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'PEP',lb:'PEP',n:'PepsiCo',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'JNJ',lb:'JNJ',n:'Johnson & Johnson',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'ABBV',lb:'ABBV',n:'AbbVie',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'ABT',lb:'ABT',n:'Abbott',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'MO',lb:'MO',n:'Altria',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'ADP',lb:'ADP',n:'Automatic Data Processing',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'PG',lb:'PG',n:'Procter & Gamble',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'CL',lb:'CL',n:'Colgate-Palmolive',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'WMT',lb:'WMT',n:'Walmart',src:'td',cat:'st',dc:2,h:'ny'},
 {s:'MCD',lb:'MCD',n:"McDonald's",src:'td',cat:'st',dc:2,h:'ny'},
 {s:'US100',lb:'US100',n:'Nasdaq 100 (ETF QQQ)',src:'td',cat:'ix',dc:2,h:'ny'},
 {s:'US500',lb:'US500',n:'S&P 500',src:'td',cat:'ix',dc:2,h:'ny'}];
const TSY=s=>TSYM.find(x=>x.s==s);
const TSN=a=>Array.isArray(a.n)?a.n[S.lang=='en'?1:0]:a.n;
/* [etiqueta, intervalo Twelve Data, segundos, intervalo Binance] */
const TINT=[['1m','1min',60,'1m'],['5m','5min',300,'5m'],['15m','15min',900,'15m'],['1h','1h',3600,'1h'],['4h','4h',14400,'4h'],['1D','1day',86400,'1d']];
const TIV=l=>TINT.find(x=>x[0]==l)||TINT[0];
const fmtP=(s,v)=>{const a=TSY(s),d=a?a.dc:2;return Number.isFinite(v)?v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}):'—'};

/* ======================= MarketDataService ======================= */
const MDS={
 BN_REST:['https://api.binance.com','https://data-api.binance.vision'],
 BN_WS:['wss://stream.binance.com:9443','wss://data-stream.binance.vision'],
 bnR:0,bnW:0,ws:null,wsKey:'',retry:0,rt:null,active:false,
 last:{},   /* s → {price,time} último precio conocido */
 bars:{},   /* 's|int' → velas normalizadas (historial + en curso) */
 prev:{},   /* 's|int' → última vela recibida por WebSocket (para saber qué rango tocó el precio) */
 st:{},     /* s → {k:'live'|'poll'|'wait'|'off'|'nokey'|'busy'|'err'} */
 q:{},       /* s → {p,pc,chg,t,f,sp,vol,src} resumen para las listas (lo llena invest.js) */
 polls:{},want:{chart:null,eng:[],list:[]},subs:new Set(),
 on(fn){this.subs.add(fn);return()=>this.subs.delete(fn)},
 emit(ev){this.subs.forEach(f=>{try{f(ev)}catch(e){}})},
 setSt(s,k){if((this.st[s]||{}).k===k)return;this.st[s]={k,t:Date.now()};this.emit({k:'status',s,st:k})},
 /* --- Velas históricas (REST) --- */
 async history(s,lbl,o){o=o||{};const a=TSY(s),iv=TIV(lbl),n=o.n||500;if(!a)throw new Error('symbol');
  if(a.src=='bn'){/* máximo 1000 velas por consulta: lo demás se pide por tramos a la vez */
   const pg=Math.ceil(n/1000),end=o.end||(pg>1?Math.floor(Date.now()/1000):0),one=async(e,l)=>{let err;for(let k=0;k<this.BN_REST.length;k++){const host=this.BN_REST[(this.bnR+k)%this.BN_REST.length];
    try{const r=await fetch(host+'/api/v3/klines?symbol='+s+'&interval='+iv[3]+'&limit='+l+(o.start?'&startTime='+o.start*1000:'')+(e?'&endTime='+e*1000:''),{cache:'no-store'});
     if(!r.ok)throw new Error('http '+r.status);const j=await r.json();this.bnR=(this.bnR+k)%this.BN_REST.length;
     return j.map(x=>({time:Math.floor(x[0]/1000),open:+x[1],high:+x[2],low:+x[3],close:+x[4],volume:+x[5]||0}))}catch(x){err=x}}throw err||new Error('bn')};
   const P=await Promise.all(Array.from({length:pg},(_,k)=>one(end?end-k*1000*iv[2]:0,Math.min(1000,n-k*1000))));
   return P.reverse().flat().sort((x,y)=>x.time-y.time).filter((x,k,z)=>!k||x.time>z[k-1].time)}
  if(!AI_PROXY)throw new Error('no_proxy');
  const r=await fetch(AI_PROXY+'market/candles?s='+encodeURIComponent(s)+'&i='+iv[1]+'&n='+Math.min(5000,n)+(o.start?'&start='+o.start:'')+(o.end?'&end='+o.end:'')+'&fid='+encodeURIComponent(BET.id||''),{cache:'no-store'});
  const j=await r.json().catch(()=>({}));if(!r.ok||!Array.isArray(j.bars))throw new Error(j.error||('http '+r.status));return j.bars},
 setQ(s,o){if(!TSY(s)||!Number.isFinite(o.p)||!(o.p>0))return;if(!Number.isFinite(o.chg))delete o.chg;this.q[s]=Object.assign(this.q[s]||{},o);ptMigConv(s,o.p);this.emit({k:'quote',s})},
 /* --- Historial antiguo: añade velas anteriores a las cargadas (hasta 4 años y MAXB velas). Devuelve las nuevas --- */
 MAXB:40000,Y4:4*365.25*86400,old:{},
 hasOld(s,l){const k=s+'|'+l,a=this.bars[k];return !!(a&&a.length&&!(this.old[k]||{}).done&&a.length<this.MAXB&&a[0].time>Date.now()/1000-this.Y4)},
 async older(s,l){const k=s+'|'+l,o=this.old[k]||(this.old[k]={}),a=this.bars[k];if(o.busy||Date.now()<(o.wait||0)||!this.hasOld(s,l))return[];o.busy=1;
  try{const t0=a[0].time,lim=Date.now()/1000-this.Y4,b=(await this.history(s,l,{n:TSY(s).src=='bn'?4000:5000,end:t0-1})).filter(x=>x.time<t0&&x.time>=lim);
   if(this.bars[k]!==a)return[];/* se recargó mientras tanto */if(!b.length){o.done=1;return[]}this.bars[k]=b.concat(a);return b}
  catch(e){o.wait=Date.now()+15e3;throw e}finally{o.busy=0}},
 /* --- Arranque / parada de las conexiones en vivo --- */
 start(chart,eng,list){this.want={chart,eng:[...new Set(eng||[])],list:list||[]};this.active=true;this.connectBn();this.syncPolls()},
 stop(){this.active=false;clearTimeout(this.rt);if(this.ws){try{this.ws.onclose=null;this.ws.close()}catch(e){}}this.ws=null;this.wsKey='';Object.keys(this.polls).forEach(s=>clearInterval(this.polls[s].id));this.polls={}},
 /* Binance: un solo WebSocket combinado. Velas de 1 minuto para el motor (y el precio) + el intervalo de la gráfica. */
 streams(){const w=this.want,L=[],bn=s=>(TSY(s)||{}).src=='bn';
  if(w.chart&&bn(w.chart.s)){L.push(w.chart.s.toLowerCase()+'@kline_1m');if(w.chart.i!='1m')L.push(w.chart.s.toLowerCase()+'@kline_'+TIV(w.chart.i)[3])}
  w.eng.filter(bn).forEach(s=>L.push(s.toLowerCase()+'@kline_1m'));w.list.filter(bn).forEach(s=>L.push(s.toLowerCase()+'@miniTicker'));return[...new Set(L)].sort()},
 connectBn(){const L=this.streams(),key=L.join('/');if(!this.active)return;
  if(!L.length){if(this.ws){try{this.ws.onclose=null;this.ws.close()}catch(e){}this.ws=null;this.wsKey=''}return}
  if(this.ws&&this.wsKey==key&&this.ws.readyState<2)return;
  if(this.ws){try{this.ws.onclose=null;this.ws.close()}catch(e){}}
  const syms=[...new Set(L.map(x=>x.split('@')[0].toUpperCase()))];syms.forEach(s=>{if(!this.st[s]||this.st[s].k!='live')this.setSt(s,'wait')});
  let ws;try{ws=new WebSocket(this.BN_WS[this.bnW%this.BN_WS.length]+'/stream?streams='+key)}catch(e){return this.reconnect()}
  this.ws=ws;this.wsKey=key;
  ws.onopen=()=>{this.retry=0;syms.forEach(s=>this.setSt(s,'live'))};
  ws.onmessage=e=>{let m;try{m=JSON.parse(e.data)}catch(x){return}const d=m&&m.data;if(d&&d.e=='24hrMiniTicker'){this.setQ(d.s,{p:+d.c,chg:(+d.c/+d.o-1)*100,vol:+d.q,t:Math.floor((d.E||Date.now())/1000)});return}if(!d||d.e!='kline'||!d.k)return;
   const k=d.k,lbl=(TINT.find(x=>x[3]==k.i)||[])[0];if(!lbl)return;
   this.onBar(d.s,lbl,{time:Math.floor(k.t/1000),open:+k.o,high:+k.h,low:+k.l,close:+k.c,volume:+k.v||0},Math.floor((d.E||Date.now())/1000))};
  ws.onerror=()=>{};
  ws.onclose=()=>{if(this.ws!==ws)return;this.ws=null;this.wsKey='';syms.forEach(s=>this.setSt(s,'off'));this.bnW++;this.reconnect()}},
 reconnect(){if(!this.active)return;clearTimeout(this.rt);const d=Math.min(30000,1000*Math.pow(2,this.retry++));this.rt=setTimeout(()=>this.connectBn(),d)},
 /* Vela entrante (WebSocket o sondeo): actualiza la vela en curso y, si es de 1 minuto, genera el tick para el motor
    con el rango de precios que realmente se tocó desde el mensaje anterior. */
 onBar(s,lbl,b,t){const key=s+'|'+lbl,arr=this.bars[key];
  if(arr){const l=arr[arr.length-1];if(!l||b.time>l.time)arr.push(b);else if(b.time==l.time)arr[arr.length-1]=b;if(arr.length>this.MAXB+2000)arr.splice(0,2000)}
  this.emit({k:'bar',s,i:lbl,bar:b});
  if(lbl!='1m')return;
  const pb=this.prev[key],pc=(this.last[s]||{}).price;let lo,hi;
  if(pb&&pb.time==b.time){lo=Math.min(Number.isFinite(pc)?pc:b.close,b.close,b.low<pb.low?b.low:Infinity);hi=Math.max(Number.isFinite(pc)?pc:b.close,b.close,b.high>pb.high?b.high:-Infinity)}
  else{lo=Math.min(Number.isFinite(pc)?pc:b.low,b.low);hi=Math.max(Number.isFinite(pc)?pc:b.high,b.high)}
  this.prev[key]=b;this.last[s]={price:b.close,time:t||Math.floor(Date.now()/1000)};ptMigConv(s,b.close);
  this.emit({k:'tick',s,price:b.close,lo,hi,t:this.last[s].time})},
 /* Twelve Data: sondeo del precio vía Worker (plan gratis: no hay WebSocket). Gráfica cada 20 s; resto cada 2 min. */
 syncPolls(){const w=this.want,td=s=>(TSY(s)||{}).src=='td',need={};
  if(w.chart&&td(w.chart.s))need[w.chart.s]=20000;w.eng.filter(td).forEach(s=>{if(!need[s])need[s]=120000});
  Object.keys(this.polls).forEach(s=>{if(this.polls[s].ms!==need[s]){clearInterval(this.polls[s].id);delete this.polls[s]}});
  Object.keys(need).forEach(s=>{if(this.polls[s])return;this.polls[s]={id:setInterval(()=>this.poll(s),need[s]),ms:need[s]};setTimeout(()=>this.poll(s),300)})},
 async poll(s){if(!this.active||!AI_PROXY)return;
  if(!mktOpen(TSY(s),Date.now())&&Number.isFinite(ptPx(s)))return;/* mercado cerrado: el precio no cambia, no gastar consultas */
  try{const r=await fetch(AI_PROXY+'market/price?s='+encodeURIComponent(s)+'&fid='+encodeURIComponent(BET.id||''),{cache:'no-store'}),j=await r.json().catch(()=>({}));
   if(!r.ok||!Number.isFinite(+j.price)){this.setSt(s,j.error=='no_key'?'nokey':j.error=='busy'||r.status==429?'busy':'err');return}
   const p=+j.price,t=+j.time||Math.floor(Date.now()/1000);this.setSt(s,'poll');{const o={p,t},pc=(this.q[s]||{}).pc;if(pc)o.chg=(p/pc-1)*100;this.setQ(s,o)}
   /* arma las velas en curso de 1 m y del intervalo de la gráfica a partir del precio */
   const lbls=['1m'];if(this.want.chart&&this.want.chart.s==s&&this.want.chart.i!='1m')lbls.push(this.want.chart.i);
   lbls.slice().reverse().forEach(lbl=>{const sec=TIV(lbl)[2],arr=this.bars[s+'|'+lbl],l=arr&&arr[arr.length-1],bt=l&&t>=l.time?l.time+Math.floor((t-l.time)/sec)*sec:Math.floor(t/sec)*sec;/* respeta el inicio de vela de la fuente (ej. acciones: 14:30) */
    const b=l&&l.time==bt?{time:bt,open:l.open,high:Math.max(l.high,p),low:Math.min(l.low,p),close:p,volume:l.volume||0}:{time:bt,open:l&&l.time<bt?l.close:p,high:Math.max(p,l&&l.time<bt?l.close:p),low:Math.min(p,l&&l.time<bt?l.close:p),close:p};
    if(lbl=='1m'&&!arr){const pc=(this.last[s]||{}).price;this.last[s]={price:p,time:t};this.emit({k:'tick',s,price:p,lo:Math.min(p,Number.isFinite(pc)?pc:p),hi:Math.max(p,Number.isFinite(pc)?pc:p),t});return}
    this.onBar(s,lbl,b,t)})}catch(e){this.setSt(s,'err')}}};

/* ======================= Motor de paper trading ======================= */
const PT_FEE=.001;/* comisión simulada 0.1 % al abrir y al cerrar */
function ptS(){if(!S.pt||typeof S.pt!='object')S.pt={o:[],h:[],ev:{},n:0,usd:1};['o','h','mig','nt','al'].forEach(k=>{if(!Array.isArray(S.pt[k]))S.pt[k]=[]});if(!S.pt.ev)S.pt.ev={};return S.pt}
const ptK=()=>1;/* la cuenta de inversiones está siempre en dólares */
const ptLong=x=>x.side=='buy';
const ptPnlUSD=(x,p)=>x.st=='open'&&Number.isFinite(p)?(ptLong(x)?p-x.ep:x.ep-p)*x.q:0;
const ptPrice=s=>{const l=MDS.last[s];return l&&Date.now()/1000-l.time<180?l.price:NaN};
/* Último precio real conocido (en vivo o guardado): solo para valorar, nunca para ejecutar */
const ptPx=s=>{const l=MDS.last[s],q=MDS.q[s];return l&&(!q||l.time>=q.t)?l.price:q?q.p:l?l.price:NaN};
const ptOpenSyms=()=>[...new Set(ptS().o.map(x=>x.s))];
function ptFloating(){return ptS().o.reduce((t,x)=>t+ptPnlUSD(x,ptPx(x.s))*ptK(),0)}
/* Valor total de lo invertido: margen + ganancia/pérdida abierta, reservas de órdenes pendientes y lo que falta por migrar */
function ptValue(){const pt=ptS(),k=ptK();return pt.o.reduce((t,x)=>t+(x.st=='open'?Math.max(0,x.m+ptPnlUSD(x,ptPx(x.s))*k):x.m+x.f),0)+pt.mig.reduce((t,x)=>t+x.v,0)}
const ptBalance=()=>+(S.inv+ptS().o.reduce((t,x)=>t+x.m+(x.st=='open'?0:x.f),0)+ptS().mig.reduce((t,x)=>t+x.cc,0)).toFixed(2);
function ptNote(x){const pt=ptS();pt.nt.unshift({t:Date.now(),x});pt.nt.length=Math.min(pt.nt.length,50)}
/* La cuenta de inversiones pasa a dólares una sola vez. Lo operado ya tenía cantidad y precio en USD: su costo se toma de ahí;
   el resto se convierte con la tasa del momento. Si aún no hay tasa real, fxFix() corrige el saldo cuando llegue. */
function invUsd(){if(S.pt&&S.pt.usd)return;const had=S.inv>0||(S.pt&&((S.pt.o||[]).length||(S.pt.h||[]).length))||Object.keys(S.pos||{}).length,pt=ptS();pt.usd=1;if(S.cur=='USD'||!had)return;
 const k=usdTo(S.cur),c=x=>+((+x||0)/k).toFixed(2),a=S.inv;pt.o.forEach(x=>{const v=x.q*(x.st=='open'?x.ep:x.px);x.m=v>0?+v.toFixed(2):c(x.m);x.f=c(x.f)});pt.mig.forEach(x=>{x.v=c(x.v);x.cc=c(x.cc)});
 pt.h.forEach(x=>x.pnl=c(x.pnl));pt.hd=c(pt.hd);pt.oa=c(pt.oa);Object.keys(S.pos||{}).forEach(s=>{if(S.pos[s].cc)S.pos[s].cc=c(S.pos[s].cc)});S.inv=c(a);if(!fxR(S.cur)&&a>0)pt.u0={a,k};
 ptNote(L('Tu cuenta de inversiones ahora está en dólares. Convertimos tu saldo de '+S.cur+' a USD.','Your investment account is now in dollars. We converted your balance from '+S.cur+' to USD.'))}
function fxFix(){const pt=S.pt,k=fxR(S.cur);if(!pt||!pt.u0||!k)return;S.inv=Math.max(0,+(S.inv+pt.u0.a/k-pt.u0.a/pt.u0.k).toFixed(2));delete pt.u0}
/* Migración de los mercados simulados anteriores (S.pos). Se conserva el valor que mostraba cada posición y su costo:
   cuando llega el primer precio REAL del activo se convierte en una posición con la misma ganancia o pérdida. */
const PT_MAP={EUR:'EUR/USD',XAU:'XAU/USD',BTC:'BTCUSDT'};
function invMigrate(){const ks=Object.keys(S.pos||{});if(!ks.length)return;const pt=ptS(),k=ptK();S.posOld=Object.assign({},S.posOld,JSON.parse(JSON.stringify(S.pos)));
 ks.forEach(sy=>{const p=S.pos[sy],a=MK(sy),v=a?+(p.q*pxUSD(sy)*k).toFixed(2):+p.cc||0,s=PT_MAP[sy]||sy;
  if(v>0&&TSY(s))pt.mig.push({s,v,cc:p.cc>0?+p.cc.toFixed(2):v,q:p.q,ld:p.ld||'',since:p.since||''});
  else if(v>0){S.inv=+(S.inv+v).toFixed(2);addU('Transferencia',v,1,L('Inversiones 2.0: ','Investments 2.0: ')+sy+L(' pasó a saldo disponible',' moved to available balance'))}
  delete S.pos[sy]});
 pt.migd=1;ptNote(L('Pasamos tus posiciones anteriores a la cuenta nueva con el mismo valor.','We moved your previous positions to the new account at the same value.'));save()}
function ptMigConv(s,p){const pt=ptS();if(!pt.mig.length||DRY||!(p>0))return;const it=pt.mig.filter(x=>x.s==s);if(!it.length)return;const k=ptK(),now=Date.now();
 pt.mig=pt.mig.filter(x=>x.s!=s);it.forEach(x=>pt.o.push({id:++pt.n,s,side:'buy',ty:'mkt',st:'open',q:x.v/k/p,px:0,ep:p*x.cc/x.v,sl:0,tp:0,m:x.cc,f:0,t:now,ot:Date.parse(x.since+'T00:00')||now,ld:x.ld,mig:1}));
 save();MDS.emit({k:'mig',s})}
const ptTyN=x=>x.ty=='lmt'?L('Límite','Limit'):x.ty=='stp'?'Stop':L('Mercado','Market');
const ptSideN=x=>ptLong(x)?L('Compra','Buy'):L('Venta','Sell');
/* Validación y alta de una orden (la llama run1('pt') después de autorizar con el código) */
function ptPlace(p){const a=TSY(p.s),E=x=>({ok:0,msg:x});if(!a)return E(L('Activo no disponible.','Asset not available.'));
 const side=p.side=='sell'?'sell':'buy',ty=['mkt','lmt','stp'].includes(p.ty)?p.ty:'mkt',amt=+p.a,cur=ptPrice(a.s),k=ptK(),pt=ptS();
 if(!(amt>0))return E(L('Escribe un monto mayor que 0.','Enter an amount greater than 0.'));
 const fee=+(amt*PT_FEE).toFixed(2);if(amt+fee>S.inv+1e-9)return E(L('No tienes suficiente efectivo para invertir (incluye la comisión de ','Not enough cash to invest (including the fee of ')+um(fee)+').');
 if(pt.o.length>=20)return E(L('Máximo 20 órdenes y posiciones activas.','Maximum 20 active orders and positions.'));
 let ref;if(ty=='mkt'){if(!Number.isFinite(cur))return E(L('Aún no hay precio en vivo para ','No live price yet for ')+a.lb+'.');if(!mktOpen(a,Date.now()))return E(L('El mercado de ','The market for ')+a.lb+L(' está cerrado: usa una orden Límite o Stop.',' is closed: use a Limit or Stop order.'));ref=cur}
 else{ref=+p.px;if(!(ref>0))return E(L('Escribe el precio de la orden.','Enter the order price.'));
  if(Number.isFinite(cur)){const up=ref>cur;if(ty=='lmt'&&(side=='buy'?up:!up))return E(side=='buy'?L('Una compra Límite va por debajo del precio actual (','A buy Limit goes below the current price (')+fmtP(a.s,cur)+L('). Para comprar más arriba usa Stop.','). To buy higher use Stop.'):L('Una venta Límite va por encima del precio actual (','A sell Limit goes above the current price (')+fmtP(a.s,cur)+L('). Para vender más abajo usa Stop.','). To sell lower use Stop.'));
   if(ty=='stp'&&(side=='buy'?!up:up))return E(side=='buy'?L('Una compra Stop va por encima del precio actual (','A buy Stop goes above the current price (')+fmtP(a.s,cur)+').':L('Una venta Stop va por debajo del precio actual (','A sell Stop goes below the current price (')+fmtP(a.s,cur)+').')}}
 const sl=+p.sl||0,tp=+p.tp||0;
 if(sl&&(side=='buy'?sl>=ref:sl<=ref))return E(side=='buy'?L('En una compra, el Stop Loss va por debajo de la entrada.','On a buy, the Stop Loss goes below the entry.'):L('En una venta, el Stop Loss va por encima de la entrada.','On a sell, the Stop Loss goes above the entry.'));
 if(tp&&(side=='buy'?tp<=ref:tp>=ref))return E(side=='buy'?L('En una compra, el Take Profit va por encima de la entrada.','On a buy, the Take Profit goes above the entry.'):L('En una venta, el Take Profit va por debajo de la entrada.','On a sell, the Take Profit goes below the entry.'));
 const q=amt/k/ref,id=++pt.n,now=Date.now();
 const x={id,s:a.s,side,ty,st:ty=='mkt'?'open':'pend',q,px:ty=='mkt'?0:ref,ep:ty=='mkt'?ref:0,sl,tp,m:amt,f:fee,t:now,ot:ty=='mkt'?now:0};
 S.inv=+(S.inv-amt-fee).toFixed(2);pt.o.push(x);
 addU('Transferencia',amt+fee,-1,L('Trading práctica: ','Practice trading: ')+ptSideN(x)+' '+a.lb+' · '+ptTyN(x)+(ty=='mkt'?' @ '+fmtP(a.s,ref):' '+fmtP(a.s,ref)));
 save();return{ok:1,msg:ty=='mkt'?L('Operación abierta','Position opened'):L('Orden pendiente creada','Pending order created')}}
function ptClose(x,price,why){const pt=ptS(),i=pt.o.indexOf(x);if(i<0)return;const k=ptK(),a=TSY(x.s)||{lb:x.s};
 if(x.st!='open'){pt.o.splice(i,1);S.inv=+(S.inv+x.m+x.f).toFixed(2);addU('Transferencia',x.m+x.f,1,L('Trading práctica: orden cancelada ','Practice trading: order cancelled ')+a.lb);pt.h.unshift({id:x.id,s:x.s,side:x.side,ty:x.ty,px:x.px,why:'cancel',ct:Date.now(),pnl:0});pt.h.slice(500).forEach(z=>pt.hd=+((pt.hd||0)+z.pnl).toFixed(2));pt.h.length=Math.min(pt.h.length,500);return}
 const pnl=ptPnlUSD(x,price)*k,cf=Math.abs(x.q*price*k*PT_FEE),back=Math.max(0,x.m+pnl-cf);
 pt.o.splice(i,1);S.inv=+(S.inv+back).toFixed(2);
 addU('Transferencia',back,1,L('Trading práctica: cierre ','Practice trading: close ')+a.lb+' @ '+fmtP(x.s,price)+' ('+({tp:'TP',sl:'SL',so:L('sin margen','stop-out'),man:L('manual','manual')}[why]||why)+')');
 pt.h.unshift({id:x.id,s:x.s,side:x.side,ty:x.ty,ep:x.ep,cp:price,q:x.q,why,ot:x.ot,ct:Date.now(),pnl:+(back-x.m-x.f).toFixed(2)});pt.h.slice(500).forEach(z=>pt.hd=+((pt.hd||0)+(z.why=='cancel'?0:z.pnl)).toFixed(2));pt.h.length=Math.min(pt.h.length,500)}
/* Un tick: precio actual y rango [lo, hi] tocado desde el tick anterior. Devuelve los eventos ocurridos. */
function ptTick(s,price,lo,hi,t){const pt=ptS(),evs=[];if(!Number.isFinite(lo)||!Number.isFinite(hi))return evs;
 pt.o.filter(x=>x.s==s).forEach(x=>{if(x.t/1000>t+1)return;/* nada de precios anteriores a la orden */
  if(x.st=='pend'){const hit=x.ty=='lmt'?(ptLong(x)?lo<=x.px:hi>=x.px):(ptLong(x)?hi>=x.px:lo<=x.px);
   if(hit){x.st='open';x.ep=x.px;x.ot=Date.now();evs.push({k:'fill',x});return}}/* recién ejecutada: SL/TP desde el próximo tick */
  if(x.st!='open')return;
  let why='',at=NaN;
  if(ptLong(x)){if(x.sl&&lo<=x.sl){why='sl';at=x.sl}else if(x.tp&&hi>=x.tp){why='tp';at=x.tp}}
  else{if(x.sl&&hi>=x.sl){why='sl';at=x.sl}else if(x.tp&&lo<=x.tp){why='tp';at=x.tp}}
  if(!why&&ptPnlUSD(x,price)*ptK()<=-x.m*.95){why='so';at=price}/* sin margen: cierre forzado */
  if(why){ptClose(x,at,why);evs.push({k:why,x,at})}});
 pt.ev[s]=Math.max(pt.ev[s]||0,t);return evs}
function ptNotify(evs){if(!evs.length)return;save();
 evs.forEach(e=>{const a=TSY(e.x.s)||{lb:e.x.s},h=ptS().h.find(z=>z.id==e.x.id),say=t=>{ptNote(t);toast(t)};
  if(e.k=='fill')say(L('Orden ejecutada: ','Order filled: ')+ptSideN(e.x)+' '+a.lb+' @ '+fmtP(e.x.s,e.x.ep));
  else say((e.k=='tp'?L('Take Profit alcanzado: ','Take Profit hit: '):e.k=='sl'?L('Stop Loss alcanzado: ','Stop Loss hit: '):L('Cierre por falta de margen: ','Margin stop-out: '))+a.lb+(h?' · '+(h.pnl>=0?'+':'')+um(h.pnl):''));
  try{chime(e.k!='sl'&&e.k!='so')}catch(x){}try{track('pt_'+e.k,{s:e.x.s})}catch(x){}});save();
 if((V=='trade'||V=='inv')&&!document.querySelector('.sh'))render()}
/* Puesta al día: al volver a la pantalla, revisa con velas lo que pasó mientras la app estaba cerrada */
async function ptCatchUp(){const pt=ptS(),now=Math.floor(Date.now()/1000);let evs=[];
 for(const s of ptOpenSyms()){const its=pt.o.filter(x=>x.s==s);if(!its.length)continue;
  const from=Math.max(pt.ev[s]||0,Math.min(...its.map(x=>Math.floor(x.t/1000))));const gap=now-from;if(gap<90)continue;
  const lbl=gap<=8*3600?'1m':gap<=4*86400?'15m':'1h';
  try{const bars=await MDS.history(s,lbl,{n:1000,start:from-TIV(lbl)[2]});bars.filter(b=>b.time>=from-TIV(lbl)[2]).forEach(b=>{evs=evs.concat(ptTick(s,b.close,b.low,b.high,b.time+TIV(lbl)[2]-1))})}catch(e){}}
 ptNotify(evs)}
MDS.on(ev=>{if(ev.k=='tick')ptNotify(ptTick(ev.s,ev.price,ev.lo,ev.hi,ev.t))});
function ptCtx(){const pt=ptS();return{capital:+invTotal().toFixed(2),operaciones_abiertas:pt.o.filter(x=>x.st=='open').map(x=>({activo:x.s,lado:x.side=='buy'?'compra':'venta',entrada:x.ep,sl:x.sl||null,tp:x.tp||null,pnl_flotante:+(ptPnlUSD(x,ptPx(x.s))*ptK()).toFixed(2)})),ordenes_pendientes:pt.o.filter(x=>x.st=='pend').length,cerradas_recientes:pt.h.slice(0,5).map(h=>({activo:h.s,motivo:h.why,pnl:h.pnl})),rendimiento:(z=>z.n?{operaciones:z.n,resultado_total:+z.t.toFixed(2),porcentaje_ganadas:Math.round(z.wr),ganancia_promedio:+z.aw.toFixed(2),perdida_promedio:+z.al.toFixed(2),peor_racha_perdidas:z.sn,mayor_caida:+z.dd.toFixed(2)}:'sin operaciones cerradas')(ptStats(pt.h.filter(x=>x.why!='cancel'))),
 riesgo:(r=>({abiertas_sin_stop_loss:r.sin,porcentaje_capital_invertido:Math.round(r.exp),mayor_concentracion:r.top?r.top+' '+Math.round(r.tp)+'%':'ninguna',perdida_si_tocan_todos_los_stop:+r.loss.toFixed(2)}))(ptRisk()),
 precios_reales:typeof qText=='function'?qText([...new Set(PTM.concat(ptOpenSyms(),['BTCUSDT','XAU/USD','US100','EUR/USD']))].slice(0,8)):''}}
let PTM=[];/* activos que el usuario acaba de mencionar a Fia */

/* ======================= Desempeño y riesgo (Rendimiento y Fia) ======================= */
function ptStats(h){const c=h.slice().sort((a,b)=>a.ct-b.ct),w=c.filter(x=>x.pnl>0),l=c.filter(x=>x.pnl<0),sum=a=>a.reduce((t,x)=>t+x.pnl,0);let n=0,v=0,sn=0,sv=0,t=0,pk=0,dd=0;
 c.forEach(x=>{if(x.pnl<0){n++;v+=x.pnl;if(n>sn||(n==sn&&v<sv)){sn=n;sv=v}}else{n=0;v=0}t+=x.pnl;pk=Math.max(pk,t);dd=Math.max(dd,pk-t)});
 return{n:c.length,t,w:w.length,l:l.length,wr:c.length?w.length/c.length*100:0,aw:w.length?sum(w)/w.length:0,al:l.length?sum(l)/l.length:0,sn,sv,dd}}
/* Pérdida neta si una orden toca su Stop Loss (con comisiones), en la moneda del usuario */
const ptLoss=(a,ref,sl)=>a*Math.abs(ref-sl)/ref+a*PT_FEE*(1+sl/ref);
function ptRisk(){const o=ptS().o.filter(x=>x.st=='open'),E=invTotal()||1,by={};o.forEach(x=>by[x.s]=(by[x.s]||0)+x.m);const top=Object.keys(by).sort((a,b)=>by[b]-by[a])[0];
 return{sin:o.filter(x=>!x.sl).length,exp:o.reduce((t,x)=>t+x.m,0)/E*100,top,tp:top?by[top]/E*100:0,loss:o.filter(x=>x.sl).reduce((t,x)=>t-Math.min(0,ptPnlUSD(x,x.sl)*ptK()),0)}}
/* Consejo con reglas propias (si Gemini no responde): solo datos del usuario, sin predicciones */
function ptAdvice(){const z=ptStats(ptS().h.filter(x=>x.why!='cancel')),r=ptRisk(),T=[];
 if(r.sin)T.push(L(r.sin+(r.sin>1?' operaciones abiertas no tienen':' operación abierta no tiene')+' Stop Loss: ponle uno para limitar la pérdida.',r.sin+' open position(s) have no Stop Loss: add one to limit the loss.'));
 if(r.tp>40)T.push(L('Tienes '+Math.round(r.tp)+'% de tu capital en '+TSY(r.top).lb+': repártelo o baja el monto.','You have '+Math.round(r.tp)+'% of your capital in '+TSY(r.top).lb+': spread it out or lower the amount.'));
 if(z.l&&z.w&&-z.al>z.aw)T.push(L('Tu pérdida promedio ('+um(-z.al)+') supera tu ganancia promedio ('+um(z.aw)+'): busca al menos 1:1.5 de riesgo/beneficio.','Your average loss ('+um(-z.al)+') is larger than your average profit ('+um(z.aw)+'): aim for at least 1:1.5 risk/reward.'));
 if(z.sn>=3)T.push(L('Tu peor racha fue de '+z.sn+' pérdidas seguidas: arriesga 1% por operación para aguantar rachas así.','Your worst streak was '+z.sn+' losses in a row: risk 1% per trade to survive streaks like that.'));
 if(z.n<20)T.push(L('Con '+z.n+' operaciones cerradas aún es pronto para sacar conclusiones.','With '+z.n+' closed trades it is still too early to draw conclusions.'));
 return(z.n?L('Resultado: '+(z.t>=0?'+':'')+um(z.t)+' en '+z.n+' operaciones, '+Math.round(z.wr)+'% ganadas.','Result: '+(z.t>=0?'+':'')+um(z.t)+' in '+z.n+' trades, '+Math.round(z.wr)+'% won.'):L('Aún no has cerrado operaciones.','You have not closed any trades yet.'))+'\n'+T.map(x=>'• '+x).join('\n')}

/* ======================= Órdenes propuestas por Fia ======================= */
/* Consulta un precio real puntual (en el chat no hay conexión en vivo) */
async function ptFresh(s){const a=TSY(s),l=MDS.last[s];if(!a)throw 0;if(l&&Date.now()/1000-l.time<45)return l.price;let p,t=Math.floor(Date.now()/1000);
 if(a.src=='bn'){let er;for(let k=0;k<2;k++)try{const r=await fetch(MDS.BN_REST[(MDS.bnR+k)%2]+'/api/v3/ticker/price?symbol='+s,{cache:'no-store'});if(!r.ok)throw 0;p=+(await r.json()).price;break}catch(e){er=e}if(!(p>0))throw er||0}
 else{if(!AI_PROXY)throw 0;const r=await fetch(AI_PROXY+'market/price?s='+encodeURIComponent(s)+'&fid='+encodeURIComponent(BET.id||''),{cache:'no-store'}),j=await r.json();if(!r.ok||!(+j.price>0))throw 0;p=+j.price;t=+j.time||t}
 const n=MDS.last[s];if(!n||t>=n.time)MDS.last[s]={price:p,time:t};const q=MDS.q[s]||{};MDS.setQ(s,{p,t,chg:q.pc?(p/q.pc-1)*100:undefined});return p}
const ptNz=x=>String(x||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const PT_ALI={XAUUSD:'XAU/USD',ORO:'XAU/USD',GOLD:'XAU/USD',BTC:'BTCUSDT',BTCUSD:'BTCUSDT',BITCOIN:'BTCUSDT',ETH:'ETHUSDT',ETHUSD:'ETHUSDT',SOL:'SOLUSDT',BNB:'BNBUSDT',XRP:'XRPUSDT',NASDAQ:'US100',QQQ:'US100',NAS100:'US100',SP500:'US500',SPX:'US500',SPY:'US500'};
const ptSym=x=>{const k=ptNz(x).toUpperCase().replace(/[^A-Z0-9]/g,'');return(TSYM.find(a=>a.s.replace('/','')==k)||{}).s||PT_ALI[k]||''};
/* Activos mencionados en un mensaje: máximo 2 */
function ptMention(q){const t=' '+ptNz(q).replace(/[^a-z0-9/]+/g,' ')+' ',o=[];TSYM.forEach(a=>{const nm=[].concat(a.n).map(ptNz).map(x=>x.replace(/[^a-z0-9/]+/g,' ').trim()).filter(x=>!/\//.test(x)),ks=[ptNz(a.s),ptNz(a.lb)].concat(nm,Object.keys(PT_ALI).filter(k=>PT_ALI[k]==a.s).map(ptNz)).filter(k=>k.length>2);if(ks.some(k=>t.includes(' '+k+' ')))o.push(a.s)});return o.slice(0,2)}
/* Acción recibida de Gemini → solo campos válidos. SL y TP llegan en % y se calculan con el precio real. */
function ptAct(x){const s=ptSym(x.s),ty=['mkt','lmt','stp'].includes(x.ty)?x.ty:'mkt',n=v=>Number.isFinite(+v)&&+v>0?+v:0;if(!s||!['buy','sell'].includes(x.side)||!(n(x.a)>0)||(ty!='mkt'&&!n(x.px)))return null;return{t:'pt',s,side:x.side,ty,a:n(x.a),px:ty=='mkt'?0:n(x.px),slp:Math.min(n(x.slp),50),tpp:Math.min(n(x.tpp),500)}}
/* Reglas de seguridad: precio real, Stop Loss obligatorio y como máximo 2% del capital en riesgo */
async function ptPrep(A){const out=[],nt=[];for(const x of A){if(x.t!='pt'||!('slp' in x)){out.push(x);continue}const a=TSY(x.s);
  if(!x.slp){nt.push(L('No preparé la orden de ','I did not prepare the order for ')+a.lb+L(' porque le faltaba el Stop Loss.',' because it had no Stop Loss.'));continue}
  if(x.ty=='mkt'&&!mktOpen(a,Date.now())){nt.push(L('El mercado de ','The market for ')+a.lb+L(' está cerrado ahora.',' is closed now.'));continue}
  let p;try{p=await ptFresh(x.s)}catch(e){nt.push(L('No pude obtener el precio real de ','I could not get the real price of ')+a.lb+L(', así que no preparé la orden.',', so I did not prepare the order.'));continue}
  const r=x.ty=='mkt'?p:+tFix(a,x.px),b=x.side=='buy',sl=+tFix(a,r*(1-(b?1:-1)*x.slp/100)),tp=x.tpp?+tFix(a,r*(1+(b?1:-1)*x.tpp/100)):0,mx=invTotal()*.02,u=ptLoss(1,r,sl);let am=+x.a.toFixed(2);
  if(am*u>mx+.005){am=Math.floor(mx/u*100)/100;nt.push(L('Bajé el monto de '+um(x.a)+' a '+um(am)+' para no arriesgar más del 2% de tu capital.','I lowered the amount from '+um(x.a)+' to '+um(am)+' so you risk no more than 2% of your capital.'))}
  if(!(am>0)){nt.push(L('Primero deposita en Inversiones para poder operar.','First deposit into Investments to be able to trade.'));continue}
  out.push({t:'pt',s:x.s,side:x.side,ty:x.ty,a:am,px:x.ty=='mkt'?0:r,sl,tp:tp>0?tp:0})}
 return{ac:out,nt}}

/* ======================= Alarmas de precio ======================= */
/* Los precios en vivo las disparan al momento; alCatch revisa con velas reales lo que pasó mientras no había conexión. */
function alFire(L0){if(!L0.length)return;const pt=ptS();L0.forEach(({x,t})=>{if(!pt.al.includes(x))return;pt.al=pt.al.filter(z=>z!==x);const late=t&&Date.now()/1000-t>300,s=L('Alarma: ','Alert: ')+TSY(x.s).lb+(x.d=='up'?L(' subió a ',' rose to '):L(' bajó a ',' fell to '))+fmtP(x.s,x.p)+(late?' · '+fd(t*1000)+' '+ft(t*1000):'');ptNote(s);toast(s);try{track('pt_alarm',{s:x.s})}catch(e){}});
 try{chime(1);if(navigator.vibrate)navigator.vibrate([200,100,200])}catch(e){}save();alSync();if(V=='trade')TC.lines();else if(V=='inv'&&!document.querySelector('.sh'))setTimeout(render,0)}
MDS.on(ev=>{if(ev.k!='tick'&&ev.k!='quote')return;const al=ptS().al;if(!al.length||DRY)return;const q=MDS.q[ev.s],p=ev.k=='tick'?ev.price:q&&q.p,t=ev.k=='tick'?ev.t:q&&q.t,now=Date.now()/1000,bn=(TSY(ev.s)||{}).src=='bn';
 alFire(al.filter(x=>{if(x.s!=ev.s||!(p>0)||t<x.t/1000-1)return false;const w=ev.k=='tick'&&now-x.t/1000>60,hit=x.d=='up'?(w?ev.hi:p)>=x.p:(w?ev.lo:p)<=x.p;/* el primer minuto solo cuenta el precio exacto, no el rango de la vela */if(bn&&now-x.ck<90)x.ck=Math.floor(now);return hit}).map(x=>({x,t:0})))});
const ALT={};
async function alCatch(){const pt=ptS(),now=Math.floor(Date.now()/1000);for(const s of new Set(pt.al.map(x=>x.s))){const a=TSY(s);if(!a)continue;const l=pt.al.filter(x=>x.s==s),gap=now-Math.min(...l.map(x=>x.ck)),bn=a.src=='bn';
  if(gap<(bn?90:600)||now-(ALT[s]||0)<(bn?55:600))continue;ALT[s]=now;const i=gap<3.4*86400?'1m':'15m',sec=TIV(i)[2];
  try{const b=await MDS.history(s,i,{n:Math.min(5000,Math.ceil(gap/sec)+3)});if(!b.length)continue;const F=[];l.forEach(x=>{const h=b.find(z=>z.time>=x.ck&&(x.d=='up'?z.high>=x.p:z.low<=x.p));if(h)F.push({x,t:h.time});else x.ck=Math.max(x.ck,b[b.length-1].time)});save();alFire(F)}catch(e){}}}
/* APK: copia las alarmas al teléfono para que Android las revise con la app cerrada (app/nativo). En la web no existe. */
const alNat=()=>{const C=window.Capacitor;return C&&C.isNativePlatform&&C.isNativePlatform()&&C.Plugins&&C.Plugins.FiosAlarm||null};
const alTxt=x=>TSY(x.s).lb+(x.d=='up'?L(' subió a ',' rose to '):L(' bajó a ',' fell to '))+fmtP(x.s,x.p);
let ALS='',ALD=0;
function alSync(){const N=alNat();if(!N||!ALD||S.ob!=9)return;const al=ptS().al.filter(x=>TSY(x.s)).map(x=>({id:x.id,s:x.s,p:x.p,d:x.d,ck:x.ck,src:TSY(x.s).src,tx:alTxt(x)})),o={al,url:AI_PROXY||'',fid:BET.id||'',title:L('Alarma de precio','Price alert')},k=JSON.stringify(o);if(k==ALS)return;ALS=k;N.sync(o).catch(()=>{ALS=''})}
/* Las que ya sonaron con la app cerrada se quitan aquí; siempre antes de volver a copiar la lista */
async function alDrain(){const N=alNat();if(!N)return;try{const l=((await N.fired())||{}).l||[],pt=ptS();ALD=1;if(!l.length)return;l.forEach(f=>{const x=pt.al.find(z=>z.id==f.id);if(!x)return;pt.al=pt.al.filter(z=>z!==x);ptNote(L('Alarma: ','Alert: ')+alTxt(x)+' · '+fd(f.t*1000)+' '+ft(f.t*1000));try{track('pt_alarm',{s:x.s,bg:1})}catch(e){}});save();if(V=='inv'&&!document.querySelector('.sh'))render()}catch(e){}}
const alTick=async()=>{try{if(document.hidden||S.ob!=9||S.sess===0)return;await alDrain();if(ptS().al.length)await alCatch();alSync()}catch(e){}};
setInterval(alTick,6e4);setTimeout(alTick,5000);document.addEventListener('visibilitychange',()=>{if(document.hidden)alSync();else setTimeout(alTick,1200)});



/* ======================= Pantalla completa y TradingChart ======================= */
let TSEL='BTCUSDT',TIL='15m',TCAT='cr',TKO=0,TFO=0,TED=null,TROT=0;
/* Orden en preparación. u: 'a' monto | 'l' lotes · rk: basado en riesgo · rp: % del capital */
const TK={side:'buy',ty:'mkt',u:'a',a:'',l:'',px:'',sl:'',tp:'',rk:0,rp:'1'};
const TCT=['candle','bar','line','area'];
const tLot=a=>a.cat=='fx'?1e5:a.cat=='cm'?100:1;
const tUnit=a=>a.src=='bn'?a.lb.split('/')[0]:a.cat=='cm'?'oz':a.cat=='fx'?a.lb.split('/')[0]:L('acciones','shares');
const tMin=a=>Math.pow(10,-a.dc);
const tFix=(a,v)=>String(+(+v).toFixed(a.dc));
/* Distancia entre dos precios: pips en divisas (0.0001) y oro (0.1); puntos de precio en lo demás */
function tDist(a,d){d=Math.abs(d);return a.cat=='fx'?(d/1e-4).toFixed(1)+' pips':a.cat=='cm'?(d/.1).toFixed(0)+' pips':fmtP(a.s,d)+' '+L('puntos','points')}
const tSg=v=>(v>=0?'+':'')+um(v);
const tRef=()=>TK.ty=='mkt'?ptPx(TSEL):+TK.px;
const tMaxA=()=>Math.max(0,Math.floor(S.inv/(1+PT_FEE)*100-1)/100);
/* Resultado neto (con comisiones) si una cantidad q entra en ref y sale en p */
const tNet=(side,q,ref,p)=>((side=='buy'?p-ref:ref-p)*q-(ref+p)*q*PT_FEE)*ptK();
/* Tamaño de la orden en preparación */
function tSize(){const a=TSY(TSEL),ref=tRef(),k=ptK(),mx=tMaxA();if(!(ref>0))return{a:0,q:0,ref};let amt=0,cap=0;
 if(TK.rk){const sl=+TK.sl,R=invTotal()*(+TK.rp||0)/100;if(sl>0&&R>0){const q=R/(k*(Math.abs(ref-sl)+PT_FEE*(ref+sl)));amt=q*k*ref;if(amt>mx){amt=mx;cap=1}}}
 else amt=TK.u=='l'?(+TK.l||0)*tLot(a)*ref*k:+TK.a||0;
 amt=Math.floor(amt*100+1e-6)/100;return{a:amt,q:amt/k/ref,ref,cap}}
const TC={f:null,ready:false,t:0,
 send(m){if(!this.f||!this.f.contentWindow||!this.ready)return;try{this.f.contentWindow.postMessage(Object.assign({fios:'tc'},m),location.origin)}catch(e){}},
 lines(){const a=TSY(TSEL),O=[],mm=tMin(a),cur=ptPx(TSEL),G='#2ecc71',R='#ff5a6e',Y='#ffb020',B='#2f6bff',its=ptS().o.filter(x=>x.s==TSEL);if(!its.some(x=>x.id==TFO))TFO=its.length?its[its.length-1].id:0;
  ptS().al.forEach(x=>{if(x.s==TSEL)O.push({id:'al:'+x.id,price:x.p,color:'#c9d6f2',style:'dotted',title:L('Alarma','Alert')})});
  its.forEach(x=>{const op=x.st=='open',lg=ptLong(x),foc=x.id==TFO&&!TKO,ed=TED&&TED.id==x.id?TED:{},v=k=>ed.k==k?ed.v:k=='px'?(op?x.ep:x.px):x[k],e=v('px'),ref=op?(cur||x.ep):e,q=op?x.q:x.m/ptK()/e,nt=p=>tSg(tNet(x.side,q,e,p));
   const o={id:x.id+':e',price:e,color:op?B:Y,style:op?'solid':'dashed',fit:foc,title:(op?'#':ptTyN(x)+' #')+x.id};
   if(!TKO){o.col=0;o.x=1;o.tag=(lg?L('C','B'):L('V','S'))+(op?'':' '+ptTyN(x));o.txt=op?tSg(ptPnlUSD(x,cur)*ptK()):um(x.m)}
   if(!op&&!TKO){o.drag=1;const buyLow=(x.ty=='lmt')==lg;let mn=mm,mx=Infinity;if(cur){if(buyLow)mx=cur-mm;else mn=cur+mm}const s1=v('sl'),t1=v('tp'),lo=lg?s1:t1,hi=lg?t1:s1;if(lo)mn=Math.max(mn,lo+mm);if(hi)mx=Math.min(mx,hi-mm);o.min=mn;if(mx<Infinity)o.max=mx}
   O.push(o);
   ['sl','tp'].forEach((k,n)=>{const p=v(k),dn=(k=='sl')==lg;if(!p&&!foc)return;const l={id:x.id+':'+k,price:p||e,color:k=='sl'?R:G,style:'dashed',title:k.toUpperCase()+' #'+x.id,fit:foc};if(foc){l.tag=k.toUpperCase();l.txt=p?nt(p):'';l.col=n+1;l.drag=1;l.ghost=!p;if(dn)l.max=ref-mm;else l.min=ref+mm}O.push(l)})});
  if(TKO){const z=tSize(),lg=TK.side=='buy',ref=z.ref;if(ref>0){const o={id:'d:e',price:ref,color:TK.ty=='mkt'?B:Y,style:'solid',tag:lg?L('Compra','Buy'):L('Venta','Sell'),txt:z.a?um(z.a):'',col:0,fit:1};
    if(TK.ty!='mkt'){o.drag=1;const low=(TK.ty=='lmt')==lg;if(cur){if(low)o.max=cur-mm;else o.min=cur+mm}}O.push(o);
    ['sl','tp'].forEach((k,n)=>{const p=+TK[k],dn=(k=='sl')==lg,l={id:'d:'+k,price:p||ref,color:k=='sl'?R:G,style:'dashed',tag:k.toUpperCase(),txt:p&&z.q?tSg(tNet(TK.side,z.q,ref,p)):'',col:n+1,drag:1,ghost:!p,fit:1};if(dn)l.max=ref-mm;else l.min=ref+mm;O.push(l)})}}
  this.send({cmd:'lines',lines:O})},
 soon(){if(this.t)return;this.t=setTimeout(()=>{this.t=0;if(V=='trade')this.lines()},300)},
 full(){const a=TSY(TSEL);if(!a)return;this.send({cmd:'init',dc:a.dc,daily:TIL=='1D',type:ptS().ct||'candle'});this.send({cmd:'setData',bars:MDS.bars[TSEL+'|'+TIL]||[],empty:L('Cargando datos…','Loading data…')});this.send({cmd:'inds',cfg:tInd()});this.send({cmd:'dopt',en:S.lang=='en',mag:ptS().dm,lock:ptS().dl});this.send({cmd:'drawings',sym:TSEL,list:(ptS().dr||{})[TSEL]||[]});if(TTL)this.send({cmd:'tool',tool:TTL});this.lines();this.status()},
 status(){const a=TSY(TSEL);this.send({cmd:'status',text:a?TIL+' · '+tStatusTxt((MDS.st[TSEL]||{}).k,a):''})}};
function tStatusTxt(k,a){if(k!='nokey'&&a&&!mktOpen(a,Date.now()))return L('mercado cerrado','market closed');return{live:L('en vivo','live'),poll:L('cada 20 s','every 20 s'),wait:L('conectando…','connecting…'),off:L('reconectando…','reconnecting…'),nokey:L('sin conexión a Twelve Data','Twelve Data not connected'),busy:L('límite de consultas, reintentando','rate limit, retrying'),err:L('sin datos, reintentando','no data, retrying')}[k]||L('cargando…','loading…')}
window.addEventListener('message',e=>{const f=document.getElementById('tcf');if(!f||e.source!==f.contentWindow||e.origin!==location.origin)return;const d=e.data;if(!d||d.fios!=='tc')return;
 if(d.ev=='ready'){TC.f=f;TC.ready=true;TC.full();return}
 if(d.ev=='more')return tMore();if(tDrEv(d))return;
 const id=String(d.id||'').split(':'),x=id[0]=='d'?null:ptS().o.find(z=>z.id==+id[0]),k=id[1];
 if(d.ev=='drag'&&Number.isFinite(d.price))tDrag(x,k=='e'?'px':k,d.price,d.end);
 else if(d.ev=='dragCancel'){tInfo('');if(x)TED=null;tPaint()}
 else if(d.ev=='tapLine'&&x){if(k=='e'){TFO=x.id;TC.lines()}else if(!TED)tEdit(x.id)}
 else if(d.ev=='x'){if(id[0]=='d')tOpen(0);else if(x)x.st=='open'?tCloseNow(x.id):tCancel(x.id)}});
/* Arrastre de una línea desde la gráfica */
function tDrag(x,k,p,end){const a=TSY(TSEL);if(!['px','sl','tp'].includes(k))return;let side,ref,q;
 if(x){if(k=='px'&&x.st=='open')return;TED={id:x.id,k,v:p};side=x.side;ref=k=='px'?p:x.st=='open'?x.ep:x.px;q=x.st=='open'?x.q:x.m/ptK()/ref}
 else{if(!TKO)return;TK[k]=tFix(a,p);const z=tSize();side=TK.side;ref=z.ref;q=z.q;const el=document.getElementById('tk-'+k);if(el)el.value=TK[k]}
 if(k=='px')tInfo(L('Precio de la orden','Order price')+' <b>'+fmtP(a.s,p)+'</b> · '+L('a ','')+tDist(a,p-ptPx(TSEL))+L(' del precio actual',' from the current price'));
 else{const n=tNet(side,q,ref,p),base=x?x.m:q*ref*ptK();tInfo((k=='sl'?'Stop Loss':'Take Profit')+' <b>'+fmtP(a.s,p)+'</b> · '+tDist(a,p-ref)+(q>0?'<br><b class="'+(n>=0?'pos':'neg')+'">'+tSg(n)+' ('+(n>=0?'+':'')+(n/base*100).toFixed(2)+'%)</b> '+L('de lo invertido','of the amount invested'):''))}
 if(end){tInfo('');if(x)tPaint();else{tPaint()}}else{tCalc();TC.soon()}}
function tInfo(h){const e=document.getElementById('tinfo');if(e){e.innerHTML=h;e.style.display=h?'block':'none'}}
/* Confirmar o deshacer un cambio hecho con el dedo sobre una orden existente */
function tEdOk(){const d=TED,x=d&&ptS().o.find(z=>z.id==d.id);if(!x){TED=null;return tPaint()}
 if(d.k=='px'){if(x.st!='pend'){TED=null;tPaint();return toast(L('La orden ya se ejecutó.','The order already filled.'))}const c=ptPx(x.s),low=(x.ty=='lmt')==ptLong(x);if(Number.isFinite(c)&&(low?d.v>=c:d.v<=c)){return toast(L('El precio ya pasó ese nivel. Muévelo otra vez.','The price already crossed that level. Move it again.'))}x.px=d.v;x.q=x.m/ptK()/d.v}
 else{const b=tBad(x,d.k=='sl'?d.v:0,d.k=='tp'?d.v:0);if(b)return toast(b);x[d.k]=d.v}
 TED=null;save();tPaint();toast(L('Cambio guardado','Change saved'))}
function tEdNo(){TED=null;tPaint()}
function tBad(x,sl,tp){const ref=x.st=='open'?(ptPx(x.s)||x.ep):x.px,lg=ptLong(x);
 if(sl&&(lg?sl>=ref:sl<=ref))return lg?L('El SL debe quedar por debajo de ','SL must be below ')+fmtP(x.s,ref):L('El SL debe quedar por encima de ','SL must be above ')+fmtP(x.s,ref);
 if(tp&&(lg?tp<=ref:tp>=ref))return lg?L('El TP debe quedar por encima de ','TP must be above ')+fmtP(x.s,ref):L('El TP debe quedar por debajo de ','TP must be below ')+fmtP(x.s,ref);return ''}
/* La gráfica pide más historial cuando el usuario se acerca al borde izquierdo */
function tMore(){const s=TSEL,i=TIL,a=TSY(s);if(TLOAD!=s+'|'+i||!MDS.hasOld(s,i)||(MDS.old[s+'|'+i]||{}).busy)return;TC.send({cmd:'status',text:L('Cargando historial…','Loading history…')});
 MDS.older(s,i).then(b=>{if(TSEL==s&&TIL==i&&b.length)TC.send({cmd:'prepend',bars:b})}).catch(()=>{if(a.src=='td')toast(L('Límite de consultas por minuto. Desliza otra vez en unos segundos.','Rate limit reached. Scroll again in a few seconds.'))}).finally(()=>TC.status())}
/* Rangos rápidos: elige la temporalidad adecuada y encuadra ese periodo */
let TRG=0;const TRNG=[[1,'5m'],[7,'1h'],[30,'4h'],[90,'4h'],[182,'1D'],[365,'1D'],[730,'1D'],[1461,'1D']];
function tRange(d,i){document.querySelectorAll('.sh').forEach(z=>z.remove());const from=Math.floor(Date.now()/1000)-d*86400;if(TIL==i&&(MDS.bars[TSEL+'|'+i]||[]).length){TC.send({cmd:'range',from});return}TRG=from;tTf(i);TRG=from}
function tRngs(){const n=[L('1 día','1 day'),L('1 semana','1 week'),L('1 mes','1 month'),L('3 meses','3 months'),L('6 meses','6 months'),L('1 año','1 year'),L('2 años','2 years'),L('4 años','4 years')];
 sheetHtml(L('Temporalidad y rango','Timeframe and range'),'<div class="tfg">'+TINT.map(x=>'<button class="'+(TIL==x[0]?'on':'')+'" onclick="document.querySelectorAll(\'.sh\').forEach(z=>z.remove());tTf(\''+x[0]+'\')">'+x[0]+'</button>').join('')+'</div><h2>'+L('Rango de fechas','Date range')+'</h2><div class="g2">'+TRNG.map((r,k)=>'<button class="btn s" style="margin:0" onclick="tRange('+r[0]+',\''+r[1]+'\')">'+n[k]+'</button>').join('')+'</div><button class="btn" onclick="document.querySelectorAll(\'.sh\').forEach(z=>z.remove());TC.send({cmd:\'auto\'})">'+L('Vista automática','Automatic view')+'</button><p class="mu sm" style="margin-top:12px">'+L('También puedes deslizar la gráfica hacia la derecha: el historial antiguo se carga solo. Llega a 4 años en 1h, 4h y 1D; en temporalidades más cortas, hasta 40,000 velas.','You can also drag the chart to the right: older history loads by itself. It reaches 4 years on 1h, 4h and 1D; on shorter timeframes, up to 40,000 candles.')+'</p>')}
let TLOAD='',TUNSUB=null;
/* Se llama después de cada render(): arranca/para los datos en vivo según la pantalla */
function tradeAfter(){if((V!='trade'&&V!='inv')||document.hidden){if(MDS.active)MDS.stop();if(V!='trade'){TC.ready=false;TC.f=null}TLOAD='';tradeAfter.ct=0;return}
 if(V=='inv'){TC.ready=false;TC.f=null;TLOAD='';if(typeof invAfter=='function')invAfter();tCatch();return}
 const f=document.getElementById('tcf');if(f!==TC.f){TC.f=f;TC.ready=false}/* iframe nuevo: esperará su 'ready' */
 MDS.start({s:TSEL,i:TIL},ptOpenSyms(),(TSY(TSEL).src=='bn'?[TSEL]:[]).concat(ptS().al.map(x=>x.s)));
 const key=TSEL+'|'+TIL;if(TLOAD!==key){TLOAD=key;const s=TSEL,i=TIL;TC.full();
  MDS.history(s,i,{n:i=='1D'?1470:1000}).then(b=>{const arr=MDS.bars[s+'|'+i]=b;MDS.old[key]={};const l=b[b.length-1];if(l&&!MDS.last[s])MDS.last[s]={price:l.close,time:Math.min(l.time,Math.floor(Date.now()/1000)-200)};
   if(V=='trade'&&TSEL==s&&TIL==i){TC.send({cmd:'setData',bars:arr});TC.lines();if(TRG){TC.send({cmd:'range',from:TRG});TRG=0}}tLive()})
  .catch(e=>{if(TLOAD==key)TLOAD='';const msg=String(e&&e.message||e);MDS.setSt(s,msg=='no_key'?'nokey':'err');TC.status();if(V=='trade'&&TSEL==s&&TIL==i){TC.send({cmd:'setData',bars:[],empty:msg=='no_key'?L('Sin conexión a Twelve Data','Twelve Data not connected'):L('Sin datos por ahora. Reintentando…','No data for now. Retrying…')});if(!TKO)tPaint()}setTimeout(()=>{if(V=='trade'&&TSEL==s&&TIL==i&&!TLOAD)tradeAfter()},msg=='no_key'?6e4:8000)})}
 if(!TUNSUB)TUNSUB=MDS.on(ev=>{if(V!='trade')return;
  if(ev.k=='bar'&&ev.s==TSEL&&ev.i==TIL)TC.send({cmd:'update',bar:ev.bar});
  if(ev.k=='mig')tPaint();
  if((ev.k=='tick'||ev.k=='quote')&&ev.s==TSEL){tLive();TC.soon()}if(ev.k=='status'){tLive();if(ev.s==TSEL)TC.status()}});
 tCatch();tLive()}
/* La puesta al día se hace al entrar o volver a la app, no en cada redibujo */
function tCatch(){if(tradeAfter.cu||Date.now()-(tradeAfter.ct||0)<18e4)return;tradeAfter.cu=1;tradeAfter.ct=Date.now();ptCatchUp().finally(()=>{tradeAfter.cu=0})}
document.addEventListener('visibilitychange',()=>{if(typeof V!='undefined'&&(V=='trade'||V=='inv')){if(document.hidden)MDS.stop();else{TLOAD='';tradeAfter.ct=0;tradeAfter()}}});
/* Actualiza solo los números en pantalla (sin volver a dibujar) */
const tTxt=(id,t,c)=>{const e=document.getElementById(id);if(e){if(e.textContent!=t)e.textContent=t;if(c!==undefined)e.className=c}};
function tLive(){if(V!='trade')return;const a=TSY(TSEL),p=ptPx(TSEL);tTxt('tpb',fmtP(TSEL,p));tTxt('tps',fmtP(TSEL,p));tTxt('tst',tStatusTxt((MDS.st[TSEL]||{}).k,a));tTxt('teq',uM(invTotal()));
 const it=ptS().o.filter(x=>x.s==TSEL&&x.st=='open'),f=it.reduce((t,x)=>t+ptPnlUSD(x,p)*ptK(),0);tTxt('tflt',tSg(f),f>=0?'pos':'neg');tCalc()}
function tCalc(){if(!TKO)return;const a=TSY(TSEL),z=tSize(),lg=TK.side=='buy',sl=+TK.sl,tp=+TK.tp,ref=z.ref,has=z.a>0;
 tTxt('tk-vol',has?um(z.a)+' ≈ '+z.q.toLocaleString('en-US',{maximumFractionDigits:z.q<1?6:z.q<100?4:2})+' '+tUnit(a)+' · '+(z.q/tLot(a)).toLocaleString('en-US',{maximumFractionDigits:5})+' '+L('lotes','lots'):L('Elige cuánto invertir','Choose how much to invest'));
 const R=invTotal()*(+TK.rp||0)/100;tTxt('tk-rk',!sl?L('Pon un Stop Loss para calcular el volumen.','Set a Stop Loss to calculate the volume.'):z.cap?L('Tu saldo no alcanza para arriesgar ','Your balance is not enough to risk ')+um(R)+L('; usamos todo lo disponible.','; using everything available.'):L('Pérdida máxima: ','Maximum loss: ')+um(R));
 const inf=(v,good)=>{if(!v||!(ref>0))return'';const w=(good==lg)?v>ref:v<ref;return !w?L('Está del lado equivocado del precio','It is on the wrong side of the price'):tDist(a,v-ref)+(has?' · '+tSg(tNet(TK.side,z.q,ref,v)):'')};
 tTxt('tk-sli',inf(sl,false));tTxt('tk-tpi',inf(tp,true));
 const fee=z.a*PT_FEE,okSl=sl&&(lg?sl<ref:sl>ref);tTxt('tk-m',has?um(z.a):'—');tTxt('tk-f',has?'≈ '+um(fee*2):'—');tTxt('tk-x',!has?'—':okSl?um(Math.abs(tNet(TK.side,z.q,ref,sl))):L('hasta ','up to ')+um(z.a+fee));
 const r=document.getElementById('tk-sr'),mx=tMaxA();if(r&&document.activeElement!==r)r.value=mx?Math.min(100,z.a/mx*100):0;
 tTxt('tk-go',(lg?L('Confirmar compra','Confirm buy'):L('Confirmar venta','Confirm sell'))+(has?' · '+um(z.a):''));
 tTxt('tk-gp',a.lb+' @ '+fmtP(TSEL,ref))}
/* ----- Acciones del ticket ----- */
function tSet(k,v){TK[k]=v;tCalc();TC.soon()}
function tOpen(side){if(!side){TKO=0;tPaint();return}
 const p=ptPx(TSEL);if(!Number.isFinite(p))return toast(L('Aún no hay precio para este activo.','No price for this asset yet.'));
 const pt=ptS();if(pt.o1&&pt.oa>0&&!TKO){const amt=Math.min(pt.oa,tMaxA()),r=run('pt',{s:TSEL,side,ty:'mkt',a:amt});toast(r.ok?ptSideN({side})+' '+TSY(TSEL).lb+' · '+um(amt):r.msg);if(r.ok)TFO=pt.n;render();return}
 if(TROT){TROT=0}TKO=1;TED=null;if(TTL)tTool('');TC.send({cmd:'desel'});if(TK.side!=side){TK.side=side;TK.sl='';TK.tp=''}if(TK.ty!='mkt')tDefPx();tPaint();TC.lines()}
/* Precio inicial de una orden pendiente: a 0.5% del precio, del lado correcto */
function tDefPx(){const a=TSY(TSEL),p=ptPx(TSEL),low=(TK.ty=='lmt')==(TK.side=='buy');TK.px=Number.isFinite(p)?tFix(a,p*(low?.995:1.005)):''}
function tTy(t){if(TK.ty==t)return;TK.ty=t;TK.sl='';TK.tp='';if(t!='mkt')tDefPx();tPaint()}
function tTog(k){const a=TSY(TSEL),ref=tRef(),lg=TK.side=='buy';if(TK[k]){TK[k]='';if(k=='sl')TK.rk=0}else if(ref>0){const s=+TK.sl,d=k=='tp'&&s?Math.abs(ref-s)*2:ref*.01;TK[k]=tFix(a,ref+((k=='tp')==lg?d:-d))}tPaint()}
function tRisk(){TK.rk=TK.rk?0:1;if(TK.rk&&!TK.sl)tTog('sl');else tPaint()}
function tRR(n){const a=TSY(TSEL),ref=tRef(),s=+TK.sl;if(!s)return toast(L('Primero pon el Stop Loss.','Set the Stop Loss first.'));TK.tp=tFix(a,ref+(TK.side=='buy'?1:-1)*Math.abs(ref-s)*n);tPaint()}
function tStep(k,d){const a=TSY(TSEL),ref=tRef();let v=+TK[k]||0;
 if(k=='a'){const s=v+d>=1000?100:v+d>=100?10:1;v=Math.max(0,Math.min(tMaxA(),v+d*s));TK.a=String(+v.toFixed(2))}
 else if(k=='l'){const s=a.cat=='st'||a.cat=='ix'?1:a.src=='bn'?(ref>1000?.001:1):.01;TK.l=String(+Math.max(0,v+d*s).toFixed(5))}
 else if(k=='rp')TK.rp=String(Math.max(.5,Math.min(100,v+d*.5)));
 else TK[k]=tFix(a,Math.max(tMin(a),(v||ref)+d*Math.max(tMin(a),ref*.0005)));
 const e=document.getElementById('tk-'+k);if(e)e.value=TK[k];tCalc();TC.soon()}
function tSlide(v){const a=tMaxA()*v/100,r=tRef();TK.a=String(Math.floor(a*100)/100);if(TK.u=='l'&&r>0)TK.l=String(+(a/ptK()/r/tLot(TSY(TSEL))).toFixed(5));const e=document.getElementById('tk-'+TK.u);if(e)e.value=TK[TK.u];tCalc();TC.soon()}
function tUn(u){if(TK.u==u)return;const z=tSize();TK.u=u;if(z.a){TK.a=String(z.a);TK.l=String(+(z.q/tLot(TSY(TSEL))).toFixed(5))}tPaint()}
function tGo(){const z=tSize(),P={t:'pt',s:TSEL,side:TK.side,ty:TK.ty,a:z.a,px:+TK.px||0,sl:+TK.sl||0,tp:+TK.tp||0},B=dry([P]);if(B){toast(B.msg);return}
 const done=o=>{toast(o.map(r=>r.msg).join(' · '));if(o.every(r=>r.ok)){const pt=ptS();pt.oa=z.a;TFO=pt.n;TKO=0;TK.a='';TK.l='';TK.px='';TK.sl='';TK.tp='';TK.rk=0;TK.ty='mkt'}render()};
 if(ptS().o1&&TK.ty=='mkt')done([run('pt',P)]);else authz([P],done)}
function tCancel(id){const x=ptS().o.find(z=>z.id==id);if(!x||!confirm(L('¿Cancelar la orden pendiente #','Cancel pending order #')+id+'?'))return;if(!ptS().o.includes(x)||x.st!='pend')return;ptClose(x,0,'cancel');TED=null;save();render();toast(L('Orden cancelada','Order cancelled'))}
function tCloseNow(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;const p=ptPrice(x.s),a=TSY(x.s);
 if(a&&!mktOpen(a,Date.now()))return toast(L('El mercado está cerrado.','The market is closed.'));
 if(!Number.isFinite(p))return toast(L('Sin precio en vivo para cerrar. Espera a que conecte.','No live price to close. Wait for the connection.'));
 if(!confirm(L('¿Cerrar la operación #','Close position #')+id+L(' a ',' at ')+fmtP(x.s,p)+'?'))return;ptClose(x,p,'man');TED=null;save();render();toast(L('Operación cerrada','Position closed'))}
function tEdit(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;const a=TSY(x.s);
 sheetHtml(L('SL y TP · #','SL and TP · #')+id,'<p class="mu sm" style="margin:4px 0 10px">'+ptSideN(x)+' '+a.lb+' · '+(x.st=='open'?L('entrada ','entry ')+fmtP(x.s,x.ep):ptTyN(x)+' '+fmtP(x.s,x.px))+L(' · precio actual ',' · current price ')+fmtP(x.s,ptPx(x.s))+'</p><label>Stop Loss</label><input id="te-sl" type="number" inputmode="decimal" step="any" value="'+(x.sl||'')+'" placeholder="'+L('Vacío = sin Stop Loss','Empty = no Stop Loss')+'"><label>Take Profit</label><input id="te-tp" type="number" inputmode="decimal" step="any" value="'+(x.tp||'')+'" placeholder="'+L('Vacío = sin Take Profit','Empty = no Take Profit')+'"><button class="btn" onclick="tEditSave('+id+')">'+L('Guardar','Save')+'</button>')}
function tEditSave(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;const sl=+(($('#te-sl')||{}).value)||0,tp=+(($('#te-tp')||{}).value)||0,b=tBad(x,sl,tp);if(b)return toast(b);
 x.sl=sl;x.tp=tp;TED=null;save();document.querySelectorAll('.sh').forEach(z=>z.remove());render();toast(L('SL y TP actualizados','SL and TP updated'))}
/* ----- Herramientas de dibujo e indicadores ----- */
let TTL='',TDS=null,TUND=0;/* herramienta activa, dibujo elegido y cuántos pasos se pueden deshacer */
const TCOL=['#5a95ff','#2ecc71','#ff5a6e','#ffb020','#c56bff','#ffffff'];
function tInd(){const pt=ptS(),d={sma:{on:0,n:20},ema:{on:0,n:50},rsi:{on:0,n:14},vol:{on:0}};if(!pt.ind)pt.ind=d;Object.keys(d).forEach(k=>{if(!pt.ind[k])pt.ind[k]=d[k]});return pt.ind}
function tDrEv(d){if(d.ev=='draw'){if(TSY(d.sym)&&Array.isArray(d.list)){const pt=ptS();pt.dr=pt.dr||{};if(d.list.length)pt.dr[d.sym]=d.list.slice(0,40);else delete pt.dr[d.sym];save()}TUND=+d.undo||0;tTools();return 1}
 if(d.ev=='undo'){TUND=+d.n||0;tTools();return 1}
 if(d.ev=='toolDone'){TTL='';clearTimeout(TIT);tInfo('');tTools();return 1}
 if(d.ev=='sel'){TDS=d.d||null;tTools();return 1}
 if(d.ev=='askText'){tText();return 1}
 if(d.ev=='full'){TTL='';TC.send({cmd:'tool',tool:''});tTools();toast(L('Máximo 40 dibujos por activo.','Maximum 40 drawings per asset.'));return 1}return 0}
const tTL=()=>[['','cur',L('Cursor','Cursor')],['tl','tln',L('Línea de tendencia','Trend line')],['hl','hln',L('Línea horizontal','Horizontal line')],['vl','vln',L('Línea vertical','Vertical line')],['re','rct',L('Rectángulo','Rectangle')],['fi','fib','Fibonacci'],['tx','txt',L('Texto','Text')],['me','rul',L('Regla de medición','Measuring ruler')]];
function tTool(k){const pt=ptS();if(k&&pt.dl)return toast(L('Los dibujos están bloqueados. Toca el candado.','Drawings are locked. Tap the padlock.'));TTL=TTL==k?'':k;TC.send({cmd:'tool',tool:TTL});tTools();
 if(TTL)tInfoFor(tTL().find(x=>x[0]==TTL)[2]+': '+({tl:1,re:1,fi:1,me:1}[TTL]?L('arrastra de un punto a otro, o toca dos puntos.','drag from one point to another, or tap two points.'):L('toca la gráfica.','tap the chart.')))}
let TIT=0;function tInfoFor(t){clearTimeout(TIT);tInfo(t);TIT=setTimeout(()=>tInfo(''),3200)}
function tDOpt(k){const pt=ptS();pt[k]=pt[k]?0:1;save();if(k=='dl'&&pt.dl&&TTL){TTL='';TC.send({cmd:'tool',tool:''})}TC.send({cmd:'dopt',en:S.lang=='en',mag:pt.dm,lock:pt.dl});tTools();toast(k=='dm'?(pt.dm?L('Imán activado: se pega a los precios de la vela','Magnet on: snaps to candle prices'):L('Imán desactivado','Magnet off')):(pt.dl?L('Dibujos bloqueados','Drawings locked'):L('Dibujos desbloqueados','Drawings unlocked')))}
function tDel(){if(TDS)return TC.send({cmd:'del'});const n=((ptS().dr||{})[TSEL]||[]).length;if(!n)return toast(L('No hay dibujos que borrar.','No drawings to delete.'));if(ptS().dl)return toast(L('Los dibujos están bloqueados. Toca el candado.','Drawings are locked. Tap the padlock.'));if(confirm(L('¿Borrar los dibujos de ','Delete the drawings on ')+TSY(TSEL).lb+' ('+n+')?'))TC.send({cmd:'clear'})}
function tText(){sheetHtml(L('Texto en la gráfica','Text on the chart'),'<input id="tdx" maxlength="60" value="'+escH((TDS||{}).x||'')+'" onfocus="this.select()"><button class="btn" onclick="tTextOk()">'+L('Guardar','Save')+'</button>');const e=document.getElementById('tdx');if(e)e.focus()}
function tTextOk(){const v=(document.getElementById('tdx')||{}).value||'';document.querySelectorAll('.sh').forEach(z=>z.remove());TC.send({cmd:'edit',x:v})}
function tSide(){const pt=ptS();pt.ds=pt.ds?0:1;save();if(!pt.ds&&TTL){TTL='';TC.send({cmd:'tool',tool:''})}tPaint()}
/* Barra lateral y opciones del dibujo elegido */
function tTools(){const e=document.getElementById('tf-s'),b=document.getElementById('tf-d'),pt=ptS();if(!e||!b)return;const on=pt.ds&&!TKO;e.style.display=on?'':'none';
 const t=(o,i,l,f,x)=>'<button class="'+(o?'on':'')+'" '+(x||'')+' aria-label="'+l+'" aria-pressed="'+!!o+'" onclick="'+f+'">{i:'+i+'}</button>',y=e.scrollTop;
 if(on){e.innerHTML=tr(tTL().map(x=>t(TTL==x[0],x[1],x[2],"tTool('"+x[0]+"')")).join('')+'<hr>'+t(pt.dm,'mag',L('Imán','Magnet'),"tDOpt('dm')")+t(pt.dl,'lock',L('Bloquear','Lock'),"tDOpt('dl')")+t(0,'und',L('Deshacer','Undo'),"TC.send({cmd:'undo'})",TUND?'':'disabled')+t(0,'bin',L('Borrar','Delete'),'tDel()'));e.scrollTop=y}
 b.style.display=TDS&&!TKO?'flex':'none';if(TDS&&!TKO)b.innerHTML=tr((TDS.k=='me'?'':TCOL.map(c=>'<button class="tc'+(c==TDS.c?' on':'')+'" aria-label="'+L('Color','Color')+' '+c+'" onclick="TC.send({cmd:\'edit\',c:\''+c+'\'})"><i style="background:'+c+'"></i></button>').join(''))+(TDS.k=='tx'?t(0,'txt',L('Cambiar texto','Change text'),'tText()'):'')+t(0,'bin',L('Borrar','Delete'),'tDel()')+'<button aria-label="'+L('Listo','Done')+'" onclick="TC.send({cmd:\'desel\'})">✓</button>')}
function tInds(){const I=tInd(),r=(k,n,d)=>'<div class="card"><div class="row"><span><b>'+n+'</b><br><span class="mu sm">'+d+'</span></span><button class="tsw '+(I[k].on?'on':'')+'" role="switch" aria-checked="'+!!I[k].on+'" aria-label="'+n+'" onclick="tIndT(\''+k+'\')"><i></i></button></div>'+(I[k].on&&k!='vol'?'<label class="row" style="margin-top:8px">'+L('Periodo (velas)','Period (candles)')+'<input type="number" inputmode="numeric" min="2" max="400" value="'+I[k].n+'" style="width:96px;text-align:center" onchange="tIndN(\''+k+'\',this.value)"></label>':'')+'</div>';
 sheetHtml(L('Indicadores','Indicators'),r('sma',L('Media móvil (MA)','Moving average (MA)'),L('Precio promedio de las últimas velas','Average price of the latest candles'))+r('ema','EMA',L('Media que da más peso a lo reciente','Average that gives more weight to recent prices'))+r('rsi','RSI',L('Fuerza del movimiento: sobre 70 alto, bajo 30 bajo','Strength of the move: above 70 high, below 30 low'))+r('vol',L('Volumen','Volume'),TSY(TSEL).cat=='fx'||TSY(TSEL).cat=='cm'?L('Este mercado no publica volumen','This market publishes no volume'):L('Cuánto se negoció en cada vela','How much was traded in each candle')))}
function tIndT(k){const I=tInd();I[k].on=I[k].on?0:1;save();TC.send({cmd:'inds',cfg:I});tInds()}
function tIndN(k,v){const I=tInd();I[k].n=Math.max(2,Math.min(400,parseInt(v)||I[k].n));save();TC.send({cmd:'inds',cfg:I});tInds()}
/* ----- Barra superior ----- */
function tPick(s){if(!TSY(s))return;document.querySelectorAll('.sh').forEach(z=>z.remove());if(s!=TSEL){TSEL=s;TCAT=TSY(s).cat;TK.px='';TK.sl='';TK.tp='';TK.l='';TK.rk=0;TK.ty='mkt';TKO=0;TED=null;TTL='';TDS=null}render()}
function tTf(i){TRG=0;TIL=i;ptS().tf=i;render()}
function tType(){const pt=ptS();pt.ct=TCT[(TCT.indexOf(pt.ct||'candle')+1)%TCT.length];save();TC.send({cmd:'type',type:pt.ct});tPaint();toast({candle:L('Velas','Candles'),bar:L('Barras','Bars'),line:L('Línea','Line'),area:L('Área','Area')}[pt.ct])}
function tRot(){TROT=TROT?0:1;if(TROT)TKO=0;tPaint()}
const tRowsS=q=>{const n=x=>x.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();return TSYM.filter(a=>n(a.lb+' '+[].concat(a.n).join(' ')).includes(n(q.trim()))).map(a=>'<button class="card row" onclick="tPick(\''+a.s+'\')"><span class="row" style="justify-content:flex-start">'+iGl(a.s)+'<span><b>'+a.lb+'</b><br><span class="mu sm">'+TSN(a)+'</span></span></span><b>'+fmtP(a.s,ptPx(a.s))+'</b></button>').join('')};
function tSyms(){sheetHtml(L('Elegir activo','Choose asset'),'<input type="search" placeholder="'+L('Buscar…','Search…')+'" oninput="document.getElementById(\'tsl\').innerHTML=tRowsS(this.value)"><div id="tsl">'+tRowsS('')+'</div>')}
function tMenu(){const pt=ptS();sheetHtml(L('Opciones','Options'),'<div class="card"><div class="row"><b>'+L('Modo "Un toque"','"One tap" mode')+'</b><button class="tsw '+(pt.o1?'on':'')+'" role="switch" aria-checked="'+!!pt.o1+'" aria-label="'+L('Modo Un toque','One tap mode')+'" onclick="tOne()"><i></i></button></div><p class="mu sm" style="margin-top:8px">'+L('Al tocar Compra o Venta se abre la operación al instante, sin confirmación ni código y sin Stop Loss, con el último monto que usaste','Tapping Buy or Sell opens the position instantly, without confirmation, code or Stop Loss, using your last amount')+(pt.oa?' ('+um(pt.oa)+')':'')+'.</p></div><button class="btn s" onclick="document.querySelectorAll(\'.sh\').forEach(z=>z.remove());IT=\'cta\';go(\'inv\')">'+L('Ver mis órdenes','See my orders')+'</button>'+(BET.ok?'<button class="btn s" onclick="document.querySelectorAll(\'.sh\').forEach(z=>z.remove());bugSheet()">'+L('Reportar un problema','Report a problem')+'</button>':'')+'<p class="mu sm" style="margin-top:12px">'+L('Práctica con dinero simulado y precios reales (cripto: Binance; lo demás: Twelve Data). Las órdenes se revisan mientras estás en Inversiones y se ponen al día al volver. Comisión simulada 0.1% al abrir y al cerrar. No es asesoría financiera. Gráficas: TradingView Lightweight Charts.','Practice with simulated money and real prices (crypto: Binance; the rest: Twelve Data). Orders are checked while you are in Investments and catch up when you come back. Simulated 0.1% fee on open and close. Not financial advice. Charts: TradingView Lightweight Charts.')+'</p>')}
function tOne(pf){const pt=ptS();if(!pt.o1&&!confirm(L('Con "Un toque", un toque accidental abre una operación. ¿Activarlo?','With "One tap", an accidental tap opens a position. Turn it on?')))return;pt.o1=pt.o1?0:1;save();if(pf)render();else{tMenu();tPaint()}}
/* Botón atrás del teléfono: primero cierra el ticket o la vista horizontal */
function tBack(){if(TTL){tTool('');return true}if(TDS){TC.send({cmd:'desel'});return true}if(TED){tEdNo();return true}if(TKO){tOpen(0);return true}if(TROT){tRot();return true}return false}
/* ----- Dibujo ----- */
function tradeScr(){const pt=ptS();{const f=pt.tf0||pt.tf;if(TINT.some(x=>x[0]==f))TIL=f}TKO=0;TED=null;TROT=0;TTL='';TDS=null;TUND=0;setTimeout(tPaint,0);
 return '<div class="tf" id="tf"><div id="tf-h"></div><div class="tf-m"><div class="tf-t" id="tf-s"></div><div class="tf-c"><iframe id="tcf" src="chart.html?v=4" title="'+L('Gráfica de precios','Price chart')+'"></iframe><div id="tinfo"></div><div class="tf-d" id="tf-d"></div></div></div><div id="tf-b"></div></div>'}
/* Redibuja barra y panel sin tocar la gráfica (así no se recarga ni pierde el zoom) */
function tPaint(){const R=document.getElementById('tf'),H=document.getElementById('tf-h'),B=document.getElementById('tf-b');if(!R||!H||!B)return;const a=TSY(TSEL),pt=ptS();
 R.className='tf'+(TROT&&innerHeight>innerWidth?' rot':'')+(TKO?' tk':'');
 H.innerHTML=tr('<div class="tf-1"><button class="tf-i" aria-label="'+L('Volver','Back')+'" onclick="goBack()">{i:back}</button><button class="tf-s" onclick="tSyms()">'+iGl(a.s)+'<span><b>'+a.lb+' ▾</b><span class="mu sm" id="tst"></span></span></button><button class="tf-e" onclick="tMenu()"><span class="mu sm">'+L('Práctica','Practice')+(pt.o1?' ⚡':'')+'</span><b id="teq"></b></button></div>'+
  '<div class="tf-2"><button class="tf-tf" aria-label="'+L('Temporalidad y rango','Timeframe and range')+'" onclick="tRngs()">'+TIL+' ▾</button><button class="tf-i" aria-label="'+L('Tipo de gráfica','Chart type')+'" onclick="tType()">{i:'+({line:'trend',area:'trend',bar:'bars'}[pt.ct]||'candle')+'}</button><button class="tf-i" aria-label="'+L('Indicadores','Indicators')+'" onclick="tInds()">{i:fx}</button><button class="tf-i" aria-label="'+L('Alarmas de precio','Price alerts')+'" onclick="invAlarms(TSEL)">{i:alarm}</button><button class="tf-i'+(pt.ds?' on':'')+'" aria-label="'+L('Herramientas de dibujo','Drawing tools')+'" onclick="tSide()">{i:pen}</button><button class="tf-i" aria-label="'+L('Girar pantalla','Rotate screen')+'" onclick="tRot()">{i:rot}</button><button class="tf-i" aria-label="'+L('Opciones','Options')+'" onclick="tMenu()">{i:gear}</button></div>');
 const y=(B.querySelector('.tkt')||{}).scrollTop||0;B.innerHTML=tr(TED?tEdBar():TKO?tTicket(a):tBtns(a));const t=B.querySelector('.tkt');if(t)t.scrollTop=y;tTools();tLive();TC.lines()}
function tBtns(){const it=ptS().o.filter(x=>x.s==TSEL),n=it.filter(x=>x.st=='open').length,p=it.length-n,nk=(MDS.st[TSEL]||{}).k=='nokey';
 return(nk?'<div class="sm" style="padding:0 0 8px">{i:warn} '+L('Este activo tendrá precio cuando se conecte Twelve Data.','This asset will have a price once Twelve Data is connected.')+'</div>':'')+(it.length?'<div class="row sm" style="padding:0 2px 8px"><span class="mu">'+[n?n+' '+L(n>1?'abiertas':'abierta','open'):'',p?p+' '+L(p>1?'pendientes':'pendiente','pending'):''].filter(Boolean).join(' · ')+'</span>'+(n?'<b id="tflt"></b>':'')+'</div>':'')+
 '<div class="tf-g"><button class="v" onclick="tOpen(\'sell\')">'+L('Venta','Sell')+'<b id="tps">—</b></button><button class="c" onclick="tOpen(\'buy\')">'+L('Compra','Buy')+'<b id="tpb">—</b></button></div>'}
function tEdBar(){const x=ptS().o.find(z=>z.id==TED.id)||{},a=TSY(x.s),k=TED.k,e=k=='px'?TED.v:x.st=='open'?x.ep:x.px,q=x.st=='open'?x.q:x.m/ptK()/e;
 return '<div class="row" style="padding:0 2px 10px"><span><span class="mu sm">'+({sl:'Stop Loss',tp:'Take Profit',px:L('Precio de la orden','Order price')}[k])+' #'+x.id+'</span><br><b style="font-size:18px">'+fmtP(x.s,TED.v)+'</b></span>'+(k=='px'?'':(v=>'<b class="'+(v>=0?'pos':'neg')+'">'+tSg(v)+'</b>')(tNet(x.side,q,e,TED.v)))+'</div><div class="tf-g"><button class="n" onclick="tEdNo()">'+L('Deshacer','Undo')+'</button><button class="c" onclick="tEdOk()">'+L('Confirmar','Confirm')+'</button></div>'}
function tTicket(a){const num=(k,ph)=>'<div class="tn"><button aria-label="'+L('Menos','Less')+'" onclick="tStep(\''+k+'\',-1)">−</button><input id="tk-'+k+'" type="number" inputmode="decimal" step="any" min="0" value="'+escH(TK[k])+'" placeholder="'+ph+'" oninput="tSet(\''+k+'\',this.value)"><button aria-label="'+L('Más','More')+'" onclick="tStep(\''+k+'\',1)">+</button></div>',
 sw=(on,f,l)=>'<button class="tsw '+(on?'on':'')+'" role="switch" aria-checked="'+!!on+'" aria-label="'+l+'" onclick="'+f+'"><i></i></button>',buy=TK.side=='buy',pend=TK.ty!='mkt';
 return '<div class="tkt"><div class="tt"><button class="'+(pend?'':'on')+'" onclick="tTy(\'mkt\')">'+L('De mercado','Market')+'</button><button class="'+(pend?'on':'')+'" onclick="tTy(TK.ty==\'mkt\'?\'lmt\':TK.ty)">'+L('Pendiente','Pending')+'</button></div>'+
 (pend?'<div class="row" style="margin-top:10px"><b>'+L('Precio de la orden','Order price')+'</b><span class="ts"><button class="'+(TK.ty=='lmt'?'on':'')+'" onclick="tTy(\'lmt\')">'+L('Límite','Limit')+'</button><button class="'+(TK.ty=='stp'?'on':'')+'" onclick="tTy(\'stp\')">Stop</button></span></div>'+num('px','0.00'):'')+
 '<div class="row" style="margin-top:12px"><b>'+L('Basado en riesgo','Risk based')+'</b>'+sw(TK.rk,'tRisk()',L('Basado en riesgo','Risk based'))+'</div>'+
 (TK.rk?'<div class="mu sm">'+L('% de tu capital que aceptas perder','% of your capital you accept losing')+'</div>'+num('rp','1')+'<div class="mu sm" id="tk-rk"></div>':
 '<div class="row" style="margin-top:8px"><span class="mu">'+L('Volumen','Volume')+'</span><span class="ts"><button class="'+(TK.u=='a'?'on':'')+'" onclick="tUn(\'a\')">'+L('Monto','Amount')+' USD</button><button class="'+(TK.u=='l'?'on':'')+'" onclick="tUn(\'l\')">'+L('Lotes','Lots')+'</button></span></div>'+num(TK.u,'0.00')+'<input id="tk-sr" type="range" min="0" max="100" step="1" value="0" aria-label="'+L('Porcentaje de tu saldo disponible','Percentage of your available balance')+'" oninput="tSlide(+this.value)">')+
 '<div class="sm" id="tk-vol" style="margin:2px 0 4px"></div>'+
 '<div class="row" style="margin-top:12px"><b>Stop Loss</b>'+sw(TK.sl,"tTog('sl')",'Stop Loss')+'</div>'+(TK.sl?num('sl','0.00')+'<div class="mu sm" id="tk-sli"></div>':'')+
 '<div class="row" style="margin-top:12px"><b>Take Profit</b>'+sw(TK.tp,"tTog('tp')",'Take Profit')+'</div>'+(TK.tp?num('tp','0.00')+'<div class="mu sm" id="tk-tpi"></div>':'')+
 (TK.sl?'<div class="row" style="margin-top:12px"><span class="mu sm">'+L('Riesgo / beneficio','Risk / reward')+'</span><span class="ts">'+[1,1.5,2,3].map(n=>'<button onclick="tRR('+n+')">1:'+n+'</button>').join('')+'</span></div>':'')+
 '<div class="tm3"><span>'+L('Margen','Margin')+'<b id="tk-m"></b></span><span>'+L('Comisiones','Fees')+'<b id="tk-f"></b></span><span>'+L('Pérdida máx.','Max. loss')+'<b id="tk-x"></b></span></div></div>'+
 '<div class="tf-g" style="grid-template-columns:1fr 2fr;margin-top:10px"><button class="n" onclick="tOpen(0)">'+L('Cancelar','Cancel')+'</button><button class="'+(buy?'c':'v')+'" onclick="tGo()"><span id="tk-go"></span><small id="tk-gp"></small></button></div>'}
