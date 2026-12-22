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
const TINT=[['1m','1min',60,'1m'],['5m','5min',300,'5m'],['15m','15min',900,'15m'],['1h','1h',3600,'1h'],['1D','1day',86400,'1d']];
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
  if(a.src=='bn'){let err;for(let k=0;k<this.BN_REST.length;k++){const host=this.BN_REST[(this.bnR+k)%this.BN_REST.length];
    try{const r=await fetch(host+'/api/v3/klines?symbol='+s+'&interval='+iv[3]+'&limit='+Math.min(1000,n)+(o.start?'&startTime='+o.start*1000:''),{cache:'no-store'});
     if(!r.ok)throw new Error('http '+r.status);const j=await r.json();this.bnR=(this.bnR+k)%this.BN_REST.length;
     return j.map(x=>({time:Math.floor(x[0]/1000),open:+x[1],high:+x[2],low:+x[3],close:+x[4]}))}catch(e){err=e}}throw err||new Error('bn')}
  if(!AI_PROXY)throw new Error('no_proxy');
  const r=await fetch(AI_PROXY+'market/candles?s='+encodeURIComponent(s)+'&i='+iv[1]+'&n='+Math.min(1000,n)+(o.start?'&start='+o.start:'')+'&fid='+encodeURIComponent(BET.id||''),{cache:'no-store'});
  const j=await r.json().catch(()=>({}));if(!r.ok||!Array.isArray(j.bars))throw new Error(j.error||('http '+r.status));return j.bars},
 setQ(s,o){if(!TSY(s)||!Number.isFinite(o.p)||!(o.p>0))return;if(!Number.isFinite(o.chg))delete o.chg;this.q[s]=Object.assign(this.q[s]||{},o);ptMigConv(s,o.p);this.emit({k:'quote',s})},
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
   this.onBar(d.s,lbl,{time:Math.floor(k.t/1000),open:+k.o,high:+k.h,low:+k.l,close:+k.c},Math.floor((d.E||Date.now())/1000))};
  ws.onerror=()=>{};
  ws.onclose=()=>{if(this.ws!==ws)return;this.ws=null;this.wsKey='';syms.forEach(s=>this.setSt(s,'off'));this.bnW++;this.reconnect()}},
 reconnect(){if(!this.active)return;clearTimeout(this.rt);const d=Math.min(30000,1000*Math.pow(2,this.retry++));this.rt=setTimeout(()=>this.connectBn(),d)},
 /* Vela entrante (WebSocket o sondeo): actualiza la vela en curso y, si es de 1 minuto, genera el tick para el motor
    con el rango de precios que realmente se tocó desde el mensaje anterior. */
 onBar(s,lbl,b,t){const key=s+'|'+lbl,arr=this.bars[key];
  if(arr){const l=arr[arr.length-1];if(!l||b.time>l.time)arr.push(b);else if(b.time==l.time)arr[arr.length-1]=b;if(arr.length>1500)arr.splice(0,arr.length-1500)}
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
   lbls.slice().reverse().forEach(lbl=>{const sec=TIV(lbl)[2],bt=Math.floor(t/sec)*sec,arr=this.bars[s+'|'+lbl],l=arr&&arr[arr.length-1];
    const b=l&&l.time==bt?{time:bt,open:l.open,high:Math.max(l.high,p),low:Math.min(l.low,p),close:p}:{time:bt,open:l&&l.time<bt?l.close:p,high:Math.max(p,l&&l.time<bt?l.close:p),low:Math.min(p,l&&l.time<bt?l.close:p),close:p};
    if(lbl=='1m'&&!arr){const pc=(this.last[s]||{}).price;this.last[s]={price:p,time:t};this.emit({k:'tick',s,price:p,lo:Math.min(p,Number.isFinite(pc)?pc:p),hi:Math.max(p,Number.isFinite(pc)?pc:p),t});return}
    this.onBar(s,lbl,b,t)})}catch(e){this.setSt(s,'err')}}};

/* ======================= Motor de paper trading ======================= */
const PT_FEE=.001;/* comisión simulada 0.1 % al abrir y al cerrar */
function ptS(){if(!S.pt||typeof S.pt!='object')S.pt={o:[],h:[],ev:{},n:0};['o','h','mig','nt'].forEach(k=>{if(!Array.isArray(S.pt[k]))S.pt[k]=[]});if(!S.pt.ev)S.pt.ev={};return S.pt}
const ptK=()=>usdTo(S.cur);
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
/* Migración de los mercados simulados anteriores (S.pos). Se conserva el valor que mostraba cada posición y su costo:
   cuando llega el primer precio REAL del activo se convierte en una posición con la misma ganancia o pérdida. */
const PT_MAP={EUR:'EUR/USD',XAU:'XAU/USD',BTC:'BTCUSDT'};
function invMigrate(){const ks=Object.keys(S.pos||{});if(!ks.length)return;const pt=ptS(),k=ptK();S.posOld=Object.assign({},S.posOld,JSON.parse(JSON.stringify(S.pos)));
 ks.forEach(sy=>{const p=S.pos[sy],a=MK(sy),v=a?+(p.q*pxUSD(sy)*k).toFixed(2):+p.cc||0,s=PT_MAP[sy]||sy;
  if(v>0&&TSY(s))pt.mig.push({s,v,cc:p.cc>0?+p.cc.toFixed(2):v,q:p.q,ld:p.ld||'',since:p.since||''});
  else if(v>0){S.inv=+(S.inv+v).toFixed(2);add('Transferencia',v,1,L('Inversiones 2.0: ','Investments 2.0: ')+sy+L(' pasó a saldo disponible',' moved to available balance'))}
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
 const fee=+(amt*PT_FEE).toFixed(2);if(amt+fee>S.inv+1e-9)return E(L('No tienes suficiente efectivo para invertir (incluye la comisión de ','Not enough cash to invest (including the fee of ')+m(fee)+').');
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
 add('Transferencia',amt+fee,-1,L('Trading práctica: ','Practice trading: ')+ptSideN(x)+' '+a.lb+' · '+ptTyN(x)+(ty=='mkt'?' @ '+fmtP(a.s,ref):' '+fmtP(a.s,ref)));
 save();return{ok:1,msg:ty=='mkt'?L('Operación abierta','Position opened'):L('Orden pendiente creada','Pending order created')}}
function ptClose(x,price,why){const pt=ptS(),i=pt.o.indexOf(x);if(i<0)return;const k=ptK(),a=TSY(x.s)||{lb:x.s};
 if(x.st!='open'){pt.o.splice(i,1);S.inv=+(S.inv+x.m+x.f).toFixed(2);add('Transferencia',x.m+x.f,1,L('Trading práctica: orden cancelada ','Practice trading: order cancelled ')+a.lb);pt.h.unshift({id:x.id,s:x.s,side:x.side,ty:x.ty,px:x.px,why:'cancel',ct:Date.now(),pnl:0});pt.h.length=Math.min(pt.h.length,500);return}
 const pnl=ptPnlUSD(x,price)*k,cf=Math.abs(x.q*price*k*PT_FEE),back=Math.max(0,x.m+pnl-cf);
 pt.o.splice(i,1);S.inv=+(S.inv+back).toFixed(2);
 add('Transferencia',back,1,L('Trading práctica: cierre ','Practice trading: close ')+a.lb+' @ '+fmtP(x.s,price)+' ('+({tp:'TP',sl:'SL',so:L('sin margen','stop-out'),man:L('manual','manual')}[why]||why)+')');
 pt.h.unshift({id:x.id,s:x.s,side:x.side,ty:x.ty,ep:x.ep,cp:price,q:x.q,why,ot:x.ot,ct:Date.now(),pnl:+(back-x.m-x.f).toFixed(2)});pt.h.length=Math.min(pt.h.length,500)}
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
  else say((e.k=='tp'?L('Take Profit alcanzado: ','Take Profit hit: '):e.k=='sl'?L('Stop Loss alcanzado: ','Stop Loss hit: '):L('Cierre por falta de margen: ','Margin stop-out: '))+a.lb+(h?' · '+(h.pnl>=0?'+':'')+m(h.pnl):''));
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
function ptCtx(){const pt=ptS();return{operaciones_abiertas:pt.o.filter(x=>x.st=='open').map(x=>({activo:x.s,lado:x.side=='buy'?'compra':'venta',entrada:x.ep,sl:x.sl||null,tp:x.tp||null,pnl_flotante:+(ptPnlUSD(x,ptPx(x.s))*ptK()).toFixed(2)})),ordenes_pendientes:pt.o.filter(x=>x.st=='pend').length,cerradas_recientes:pt.h.slice(0,5).map(h=>({activo:h.s,motivo:h.why,pnl:h.pnl}))}}

/* ======================= Pantalla y TradingChart ======================= */
let TSEL='BTCUSDT',TIL='15m',TCAT='cr',TLF='px';
const TK={side:'buy',ty:'mkt',a:'',px:'',sl:'',tp:''};
const TC={win:null,ready:false,
 send(m){const f=document.getElementById('tcf');if(!f||!f.contentWindow||!this.ready)return;try{f.contentWindow.postMessage(Object.assign({fios:'tc'},m),location.origin)}catch(e){}},
 lines(){const L0=[];ptS().o.filter(x=>x.s==TSEL).forEach(x=>{
   if(x.st=='pend')L0.push({id:x.id+':o',price:x.px,title:(ptLong(x)?L('Compra ','Buy '):L('Venta ','Sell '))+ptTyN(x),color:'#ffb020',style:'dashed'});
   else L0.push({id:x.id+':e',price:x.ep,title:L('Entrada','Entry')+' #'+x.id,color:'#2f6bff',style:'solid'});
   if(x.sl)L0.push({id:x.id+':sl',price:x.sl,title:'SL #'+x.id,color:'#ff5a6e',style:'dashed'});
   if(x.tp)L0.push({id:x.id+':tp',price:x.tp,title:'TP #'+x.id,color:'#2ecc71',style:'dashed'})});this.send({cmd:'lines',lines:L0})},
 full(){const a=TSY(TSEL);if(!a)return;this.send({cmd:'init',dc:a.dc,daily:TIL=='1D'});this.send({cmd:'setData',bars:MDS.bars[TSEL+'|'+TIL]||[]});this.lines();this.status()},
 status(){const st=(MDS.st[TSEL]||{}).k,a=TSY(TSEL);this.send({cmd:'status',text:a?a.lb+' · '+TIL+' · '+tStatusTxt(st,a):''})}};
function tStatusTxt(k,a){if(k!='nokey'&&a&&!mktOpen(a,Date.now()))return L('mercado cerrado','market closed');return{live:L('en vivo','live'),poll:L('cada 20 s','every 20 s'),wait:L('conectando…','connecting…'),off:L('reconectando…','reconnecting…'),nokey:L('sin conexión a Twelve Data','Twelve Data not connected'),busy:L('límite de consultas, reintentando','rate limit, retrying'),err:L('sin datos, reintentando','no data, retrying')}[k]||L('cargando…','loading…')}
window.addEventListener('message',e=>{const f=document.getElementById('tcf');if(!f||e.source!==f.contentWindow||e.origin!==location.origin)return;const d=e.data;if(!d||d.fios!=='tc')return;
 if(d.ev=='ready'){TC.ready=true;TC.full()}
 else if(d.ev=='tap'&&Number.isFinite(d.price)){const a=TSY(TSEL),v=+d.price.toFixed(a?a.dc:2),fld=TK.ty=='mkt'&&TLF=='px'?'sl':TLF;TK[fld]=String(v);const el=document.getElementById('tk-'+fld);if(el){el.value=TK[fld];el.focus()}toast((fld=='px'?L('Precio de la orden','Order price'):fld.toUpperCase())+': '+fmtP(TSEL,v))}});
let TLOAD='',TUNSUB=null;
/* Se llama después de cada render(): arranca/para los datos en vivo según la pantalla */
function tradeAfter(){if((V!='trade'&&V!='inv')||document.hidden){if(MDS.active)MDS.stop();TC.ready=false;TLOAD='';tradeAfter.ct=0;return}
 if(V=='inv'){TC.ready=false;TLOAD='';if(typeof invAfter=='function')invAfter();tCatch();return}
 TC.ready=false;/* el iframe se vuelve a crear con cada render: esperará su 'ready' */
 MDS.start({s:TSEL,i:TIL},ptOpenSyms());
 const key=TSEL+'|'+TIL;if(TLOAD!==key){TLOAD=key;const s=TSEL,i=TIL;
  MDS.history(s,i,{n:500}).then(b=>{const arr=MDS.bars[s+'|'+i]=b;if(TSEL==s&&TIL==i){TC.send({cmd:'setData',bars:arr});TC.lines()}
   const l=b[b.length-1];if(l&&!MDS.last[s])MDS.last[s]={price:l.close,time:Math.floor(Date.now()/1000)-150};tLive()})
  .catch(e=>{TLOAD='';const msg=String(e&&e.message||e);if(msg=='no_key')MDS.setSt(s,'nokey');else MDS.setSt(s,'err');TC.status();setTimeout(()=>{if(V=='trade'&&TSEL==s&&TIL==i&&!MDS.bars[s+'|'+i])tradeAfter()},msg=='no_key'?6e4:8000)})}
 if(!TUNSUB)TUNSUB=MDS.on(ev=>{if(V!='trade')return;
  if(ev.k=='bar'&&ev.s==TSEL&&ev.i==TIL)TC.send({cmd:'update',bar:ev.bar});
  if(ev.k=='tick'||ev.k=='status')tLive();if(ev.k=='status'&&ev.s==TSEL){TC.status();if(ev.st=='nokey'&&!document.querySelector('.sh'))render()}});
 tCatch();tLive()}
/* La puesta al día se hace al entrar o volver a la app, no en cada redibujo */
function tCatch(){if(tradeAfter.cu||Date.now()-(tradeAfter.ct||0)<18e4)return;tradeAfter.cu=1;tradeAfter.ct=Date.now();ptCatchUp().finally(()=>{tradeAfter.cu=0})}
document.addEventListener('visibilitychange',()=>{if(typeof V!='undefined'&&(V=='trade'||V=='inv')){if(document.hidden)MDS.stop();else{TLOAD='';tradeAfter.ct=0;tradeAfter()}}});
/* Actualiza solo los números en pantalla (sin volver a dibujar todo) */
function tLive(){const a=TSY(TSEL),p=ptPx(TSEL),e=document.getElementById('tpx');if(e)e.textContent=Number.isFinite(p)?fmtP(TSEL,p):'—';
 const st=document.getElementById('tst');if(st)st.textContent=tStatusTxt((MDS.st[TSEL]||{}).k,a);
 ptS().o.forEach(x=>{const el=document.getElementById('tpl-'+x.id);if(!el)return;const v=ptPnlUSD(x,ptPx(x.s))*ptK();el.textContent=x.st=='open'?(v>=0?'+':'')+m(v):L('pendiente','pending');el.className='sm '+(x.st!='open'?'mu':v>=0?'pos':'neg')});
 const f=ptFloating(),tf=document.getElementById('tflt');if(tf){tf.textContent=(f>=0?'+':'')+m(f);tf.className=f>=0?'pos':'neg'}
 const est=document.getElementById('tk-est');if(est)est.textContent=tEst()}
function tEst(){const a=TSY(TSEL),amt=+TK.a,ref=TK.ty=='mkt'?ptPx(TSEL):+TK.px;if(!(amt>0)||!(ref>0))return'';const q=amt/ptK()/ref;return '≈ '+q.toLocaleString('en-US',{maximumFractionDigits:q<1?6:q<100?4:2})+' '+(a.src=='bn'?a.lb.split('/')[0]:a.lb)+L(' · comisión ',' · fee ')+m(amt*PT_FEE)}
function tSet(k,v){TK[k]=v;if(k=='a'||k=='px')tLive()}
function tPick(s){if(!TSY(s))return;TSEL=s;TCAT=TSY(s).cat;TK.px='';TK.sl='';TK.tp='';render()}
function tGo(){const P={t:'pt',s:TSEL,side:TK.side,ty:TK.ty,a:+TK.a||0,px:+TK.px||0,sl:+TK.sl||0,tp:+TK.tp||0},B=dry([P]);if(B){toast(B.msg);return}
 authz([P],o=>{toast(o.map(r=>r.msg).join(' · '));if(o.every(r=>r.ok)){TK.a='';TK.px='';TK.sl='';TK.tp=''}render()})}
function tCancel(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;ptClose(x,0,'cancel');save();render();toast(L('Orden cancelada','Order cancelled'))}
function tCloseNow(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;const p=ptPrice(x.s),a=TSY(x.s);
 if(!Number.isFinite(p))return toast(L('Sin precio en vivo para cerrar. Espera a que conecte.','No live price to close. Wait for the connection.'));
 if(a&&!mktOpen(a,Date.now()))return toast(L('El mercado está cerrado.','The market is closed.'));
 if(!confirm(L('¿Cerrar la operación #','Close position #')+id+L(' a ',' at ')+fmtP(x.s,p)+'?'))return;ptClose(x,p,'man');save();render();toast(L('Operación cerrada','Position closed'))}
function tEdit(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;const a=TSY(x.s);
 sheetHtml(L('SL y TP · #','SL and TP · #')+id,'<p class="mu sm" style="margin:4px 0 10px">'+ptSideN(x)+' '+a.lb+' · '+(x.st=='open'?L('entrada ','entry ')+fmtP(x.s,x.ep):ptTyN(x)+' '+fmtP(x.s,x.px))+L(' · precio actual ',' · current price ')+fmtP(x.s,ptPx(x.s))+'</p><label>Stop Loss</label><input id="te-sl" type="number" inputmode="decimal" step="any" value="'+(x.sl||'')+'" placeholder="'+L('Opcional','Optional')+'"><label>Take Profit</label><input id="te-tp" type="number" inputmode="decimal" step="any" value="'+(x.tp||'')+'" placeholder="'+L('Opcional','Optional')+'"><button class="btn" onclick="tEditSave('+id+')">'+L('Guardar','Save')+'</button>')}
function tEditSave(id){const x=ptS().o.find(z=>z.id==id);if(!x)return;const sl=+(($('#te-sl')||{}).value)||0,tp=+(($('#te-tp')||{}).value)||0,ref=x.st=='open'?(ptPx(x.s)||x.ep):x.px,lg=ptLong(x);
 if(sl&&(lg?sl>=ref:sl<=ref))return toast(lg?L('El SL debe quedar por debajo de ','SL must be below ')+fmtP(x.s,ref):L('El SL debe quedar por encima de ','SL must be above ')+fmtP(x.s,ref));
 if(tp&&(lg?tp<=ref:tp>=ref))return toast(lg?L('El TP debe quedar por encima de ','TP must be above ')+fmtP(x.s,ref):L('El TP debe quedar por debajo de ','TP must be below ')+fmtP(x.s,ref));
 x.sl=sl;x.tp=tp;save();document.querySelectorAll('.sh').forEach(z=>z.remove());render();toast(L('SL y TP actualizados','SL and TP updated'))}
function tradeScr(){const a=TSY(TSEL)||TSYM[0],pt=ptS(),k=ptK(),p=ptPx(a.s),cats=[['cr','Cripto'],['fx',L('Divisas','Forex')],['cm',L('Oro','Gold')],['st',L('Acciones','Stocks')],['ix',L('Índices','Indices')]];
 const inp=(id,ph)=>'<input id="tk-'+id+'" type="number" inputmode="decimal" step="any" min="0" value="'+escH(TK[id])+'" placeholder="'+ph+'" onfocus="TLF=\''+id+'\'" oninput="tSet(\''+id+'\',this.value)">';
 const act=pt.o,open=act.filter(x=>x.st=='open'),pend=act.filter(x=>x.st=='pend'),used=pt.o.reduce((t,x)=>t+x.m,0);
 const row=x=>{const b=TSY(x.s)||{lb:x.s};return '<div class="card"><div class="row"><span><b>'+b.lb+'</b> <span class="badge" style="'+(ptLong(x)?'':'background:#3a0d18;color:#ff9aa8')+'">'+ptSideN(x)+'</span> <span class="mu sm">#'+x.id+'</span></span><b id="tpl-'+x.id+'" class="sm mu">—</b></div>'+
  '<div class="mu sm" style="margin-top:4px">'+(x.st=='open'?L('Entrada ','Entry ')+fmtP(x.s,x.ep):ptTyN(x)+' '+fmtP(x.s,x.px))+' · '+m(x.m)+(x.sl?' · SL '+fmtP(x.s,x.sl):'')+(x.tp?' · TP '+fmtP(x.s,x.tp):'')+'</div>'+
  '<div class="row" style="gap:8px;margin-top:8px">'+(x.s!=TSEL?'<button class="btn s" style="margin:0;padding:8px" onclick="tPick(\''+x.s+'\')">'+L('Ver','View')+'</button>':'')+'<button class="btn s" style="margin:0;padding:8px" onclick="tEdit('+x.id+')">SL/TP</button>'+(x.st=='open'?'<button class="btn s" style="margin:0;padding:8px" onclick="tCloseNow('+x.id+')">'+L('Cerrar','Close')+'</button>':'<button class="btn s" style="margin:0;padding:8px" onclick="tCancel('+x.id+')">'+L('Cancelar','Cancel')+'</button>')+'</div></div>'};
 const why={tp:'TP',sl:'SL',man:L('Manual','Manual'),so:L('Sin margen','Stop-out'),cancel:L('Cancelada','Cancelled')};
 return hd(L('Trading en vivo','Live trading'),L('Precios reales · dinero de práctica','Real prices · practice money'))+
 '<div class="pill">'+cats.map(c=>'<button class="'+(TCAT==c[0]?'on':'')+'" onclick="TCAT=\''+c[0]+'\';tPick(TSYM.find(z=>z.cat==\''+c[0]+'\').s)">'+c[1]+'</button>').join('')+'</div>'+
 '<div class="pill" style="margin-top:-4px">'+TSYM.filter(z=>z.cat==TCAT).map(z=>'<button class="'+(TSEL==z.s?'on':'')+'" onclick="tPick(\''+z.s+'\')">'+z.lb+'</button>').join('')+'</div>'+
 '<div class="card" style="padding:12px 14px"><div class="row"><span><b>'+a.lb+'</b> <span class="mu sm">'+TSN(a)+'</span></span><span class="sm mu" id="tst">'+tStatusTxt((MDS.st[a.s]||{}).k,a)+'</span></div><div class="big" style="font-size:26px" id="tpx">'+fmtP(a.s,p)+'</div>'+
 '<div class="pill" style="margin:8px 0 8px">'+TINT.map(x=>'<button class="'+(TIL==x[0]?'on':'')+'" onclick="TIL=\''+x[0]+'\';render()">'+x[0]+'</button>').join('')+'</div>'+
 '<div style="position:relative;height:330px;margin:0 -8px;border-radius:12px;overflow:hidden;border:1px solid var(--bd)"><iframe id="tcf" src="chart.html?v=1" title="'+L('Gráfica de ','Chart of ')+a.lb+'" style="position:absolute;inset:0;width:100%;height:100%;border:0;background:#050a1c"></iframe></div>'+
 '<div class="mu sm" style="margin-top:6px">'+L('Toca la gráfica para poner el precio en el campo que estés llenando.','Tap the chart to set the price in the field you are filling.')+'</div></div>'+
 ((MDS.st[a.s]||{}).k=='nokey'?'<div class="card" style="border-color:var(--wa)">'+L('Divisas, oro, acciones e índices se activan cuando el administrador conecte Twelve Data. Cripto ya funciona en vivo.','Forex, gold, stocks and indices turn on once the admin connects Twelve Data. Crypto already works live.')+'</div>':'')+
 '<div class="card"><div class="pill" style="margin:0 0 10px">'+[['buy',L('Comprar','Buy')],['sell',L('Vender','Sell')]].map(x=>'<button class="'+(TK.side==x[0]?'on':'')+'" style="'+(TK.side==x[0]&&x[0]=='sell'?'background:#ff5a6e;border-color:#ff5a6e':'')+'" onclick="TK.side=\''+x[0]+'\';render()">'+x[1]+'</button>').join('')+'</div>'+
 '<div class="pill" style="margin:0 0 6px">'+[['mkt',L('Mercado','Market')],['lmt',L('Límite','Limit')],['stp','Stop']].map(x=>'<button class="'+(TK.ty==x[0]?'on':'')+'" onclick="TK.ty=\''+x[0]+'\';render()">'+x[1]+'</button>').join('')+'</div>'+
 (TK.ty!='mkt'?'<label>'+L('Precio de la orden','Order price')+'</label>'+inp('px',fmtP(a.s,p).replace(/,/g,'')):'')+
 '<label>'+L('Monto','Amount')+' ('+S.cur+')</label>'+inp('a','0.00')+'<div class="mu sm" id="tk-est">'+tEst()+'</div>'+
 '<div class="row" style="gap:10px"><span style="flex:1"><label>Stop Loss</label>'+inp('sl',L('Opcional','Optional'))+'</span><span style="flex:1"><label>Take Profit</label>'+inp('tp',L('Opcional','Optional'))+'</span></div>'+
 '<button class="btn" style="'+(TK.side=='sell'?'background:#ff5a6e':'')+'" onclick="tGo()">'+(TK.side=='buy'?L('Comprar ','Buy '):L('Vender ','Sell '))+a.lb+'</button>'+
 '<div class="row mu sm" style="margin-top:8px"><span>'+L('Efectivo para invertir: ','Cash to invest: ')+m(S.inv)+'</span><span>'+L('En uso: ','In use: ')+m(used)+'</span></div>'+
 '<div class="row sm" style="margin-top:4px"><span class="mu">'+L('Ganancia/pérdida flotante','Floating P/L')+'</span><b id="tflt">'+m(0)+'</b></div></div>'+
 (open.length?'<h2>'+L('Operaciones abiertas','Open positions')+'</h2>'+open.map(row).join(''):'')+
 (pend.length?'<h2>'+L('Órdenes pendientes','Pending orders')+'</h2>'+pend.map(row).join(''):'')+
 (pt.h.length?'<h2>'+L('Historial','History')+'</h2>'+pt.h.slice(0,10).map(h=>{const b=TSY(h.s)||{lb:h.s};return '<div class="card row sm"><span><b>'+b.lb+'</b> '+(h.side=='buy'?L('Compra','Buy'):L('Venta','Sell'))+' · '+(why[h.why]||h.why)+(h.cp?'<br><span class="mu">'+fmtP(h.s,h.ep)+' → '+fmtP(h.s,h.cp)+'</span>':'')+'</span><b class="'+(h.pnl>=0?'pos':'neg')+'">'+(h.why=='cancel'?'—':(h.pnl>=0?'+':'')+m(h.pnl))+'</b></div>'}).join(''):'')+
 '<p class="mu sm">'+L('Práctica con dinero simulado y precios reales (cripto: Binance, en vivo; divisas, oro, acciones e índices: Twelve Data, cada 20 s). Las órdenes se revisan mientras esta pantalla está abierta y se ponen al día al volver. Comisión simulada 0.1% al abrir y al cerrar. No es asesoría financiera. Gráficas: TradingView Lightweight Charts.','Practice with simulated money and real prices (crypto: Binance, live; forex, gold, stocks and indices: Twelve Data, every 20 s). Orders are checked while this screen is open and catch up when you come back. Simulated 0.1% fee on open and close. Not financial advice. Charts: TradingView Lightweight Charts.')+'</p>'}
