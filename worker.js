/* Fi.OS · Servidor intermedio (Cloudflare Worker)
   Las claves viven AQUÍ como secretos, nunca en la web, en la app ni en GitHub.
   Secretos (Settings → Variables and Secrets → Type: Secret):
     GEMINI_API_KEY        obligatorio · Fia para los testers
     GEMINI_API_KEY_PRO    opcional    · FiFi Ultra
     GEMINI_API_KEY_ADMIN  opcional    · análisis del panel de analíticas (si falta, usa GEMINI_API_KEY)
     SUPABASE_URL          obligatorio · https://xxxx.supabase.co
     SUPABASE_SECRET_KEY   obligatorio · sb_secret_...
     ALLOWED_ORIGIN        obligatorio · web de GitHub Pages y https://localhost (separados por coma)
   Opcional: DAILY_CAP = máximo de consultas a Fia por día (por defecto 1500) */

/* ===== Modelos de Fia: se prueban en este orden estricto hasta que uno responda ===== */
const FREE=[
 {label:'Gemini 3.5 Flash-Lite',ids:['gemini-3.5-flash-lite'],rx:/gemini-3\.5-flash-lite/},
 {label:'Gemma 4 (31B)',ids:['gemma-4-31b-it','gemma-4-31b'],rx:/gemma-4-31b/},
 {label:'Gemini 3.1 Flash-Lite',ids:['gemini-3.1-flash-lite','gemini-3.1-flash-lite-preview'],rx:/gemini-3\.1-flash-lite/},
 {label:'Gemini 3.8 Flash',ids:['gemini-3.8-flash'],rx:/gemini-3\.8-flash(?!-lite)/},
 {label:'Gemini 4 Hydrogen',ids:['gemini-4-hydrogen'],rx:/gemini-4-hydrogen/}];
const PRO=[
 {label:'Gemini 3.5 Pro',ids:['gemini-3.5-pro'],rx:/gemini-3\.5-pro/},
 {label:'Gemini 3.6 Pro',ids:['gemini-3.6-pro'],rx:/gemini-3\.6-pro/}];
const GAPI='https://generativelanguage.googleapis.com/v1beta/';
const EXS=['neutral','happy','wink','think','concern','surprise'];
const hits=new Map(),brl=new Map(),known=new Map(),mcache={};let day='',total=0;
const json=(o,s,c)=>new Response(JSON.stringify(o),{status:s||200,headers:{...c,'Content-Type':'application/json'}});
const parse=t=>{try{return JSON.parse(t)}catch(e){const a=t.indexOf('{'),b=t.lastIndexOf('}');if(a<0||b<a)return null;try{return JSON.parse(t.slice(a,b+1))}catch(x){return null}}};
const norm=x=>String(x||'').toLowerCase().replace(/^models\//,'').replace(/[\s_()]+/g,'-').replace(/-+/g,'-');

/* Traduce cada nombre comercial al ID técnico exacto que publica Google para tu clave
   (lista de modelos en caché 6 h). Si la lista no está disponible, usa el ID previsto. */
async function resolve(list,key){
 const c=mcache[key.slice(-8)];let models=c&&Date.now()-c.t<216e5?c.m:null;
 if(!models){try{const r=await fetch(GAPI+'models?pageSize=1000',{headers:{'x-goog-api-key':key},signal:AbortSignal.timeout(8000)});
  if(r.ok){models=((await r.json()).models||[]).filter(m=>(m.supportedGenerationMethods||[]).includes('generateContent')).map(m=>({id:String(m.name||'').replace(/^models\//,''),dn:norm(m.displayName)}));mcache[key.slice(-8)]={t:Date.now(),m:models}}}catch(e){}}
 return list.map(w=>{if(!models||!models.length)return{label:w.label,id:w.ids[0],found:null};
  const exact=w.ids.find(i=>models.some(m=>m.id==i));if(exact)return{label:w.label,id:exact,found:true};
  const bad=/(tts|image|audio|live|embed|vision-only|robotics|computer-use)/;
  const c=models.filter(m=>(w.rx.test(m.id)||w.rx.test(m.dn))&&!bad.test(m.id)).sort((a,b)=>(/preview|exp/.test(a.id)?1:0)-(/preview|exp/.test(b.id)?1:0)||b.id.localeCompare(a.id));
  return c.length?{label:w.label,id:c[0].id,found:true}:{label:w.label,id:w.ids[0],found:false}})}

/* Llama a Gemini probando los modelos en orden; salta al siguiente ante cualquier fallo. */
async function gemini({key,models,sys,q,json:wantJson,maxTokens,search,budget,valid,audio}){
 const end=Date.now()+budget;let err='unavailable',auth=0,tried=0;
 for(const m of models){for(const tl of(search&&/pro/.test(m.id)?[1,0]:[0])){
  const left=end-Date.now();if(left<3000)return{error:err};tried++;
  const gemma=/^gemma/.test(m.id);if(audio&&gemma)continue;/* Gemma no escucha audio */
  const body={contents:[{role:'user',parts:(audio?[{inline_data:{mime_type:audio.mime,data:audio.data}}]:[]).concat([{text:gemma?sys+'\n\n---\n\n'+q:q}])}],generationConfig:{temperature:.5,maxOutputTokens:maxTokens}};
  if(!gemma)body.systemInstruction={parts:[{text:sys}]};
  if(tl)body.tools=[{google_search:{}}];else if(wantJson&&!gemma)body.generationConfig.responseMimeType='application/json';
  try{const r=await fetch(GAPI+'models/'+m.id+':generateContent',{method:'POST',headers:{'Content-Type':'application/json','x-goog-api-key':key},body:JSON.stringify(body),signal:AbortSignal.timeout(Math.min(left,budget>60000?40000:18000))});
   if(!r.ok){if(r.status==401||r.status==403)auth++;err='http_'+r.status;continue}
   const j=await r.json(),t=((((j.candidates||[])[0]||{}).content||{}).parts||[]).filter(p=>!p.thought).map(p=>p.text||'').join(''),o=parse(t);
   if(!o||!valid(o)){err='format';continue}
   return{o,model:m.id}}catch(e){err=e&&e.name=='TimeoutError'?'timeout':'error'}}}
 return{error:auth&&auth==tried?'upstream_auth':err}}

function sysP(ul,lang,ctx){return 'Eres '+(ul?'FiFi Ultra, la versión avanzada de Fia,':'Fia,')+' asistente financiera de la app Fi.OS (demo con datos ficticios). Responde en '+(lang=='en'?'inglés':'español')+', cálida y breve (máx. '+(ul?110:60)+' palabras), sin markdown. NUNCA ejecutas ni afirmas haber ejecutado movimientos de dinero: solo PROPONES acciones que el usuario autorizará aparte. Devuelve SOLO JSON: {"reply":string,"expression":"neutral|happy|wink|think|concern|surprise","actions":[{"t":"aho","a":monto,"i":indice_meta}|{"t":"rec","a":monto,"i":indice_meta,"d":dia_del_mes_1_a_31}|{"t":"tra","a":monto,"f":"ef|em|inv","to":"em|inv|de","deuda":"nombre_exacto_si_to_es_de"}|{"t":"recd","a":monto,"deuda":"nombre_exacto","d":dia_del_mes}|{"t":"recset","n":numero_de_automatizacion,"a":monto_nuevo}|{"t":"freq","f":"m|q","d":dia_de_cobro_si_es_mensual}'+(ul?'|{"t":"inv","a":monto}':'')+'|{"t":"pt","s":"simbolo","side":"buy|sell","ty":"mkt|lmt|stp","a":monto,"px":precio_solo_si_lmt_o_stp,"slp":stop_loss_en_%,"tpp":take_profit_en_%}]}. Usa expression concern ante riesgos o negativas, happy o wink en saludos y buenas noticias, think ante dudas, surprise ante cifras enormes. El indice 0 es el fondo de emergencia. Los datos traen "deudas" y "gastos_fijos" con nombres escritos por el usuario: interpreta qué son (por ejemplo "Netflix" es una suscripción y "Préstamo del carro" es financiamiento) y, si no entiendes alguno, pregunta antes de aconsejar. "ingresos_mensuales" es el ingreso que el usuario planea recibir cada mes, no un movimiento: no lo cuentes como dinero ya recibido ni lo sumes al efectivo; "ingreso_del_mes_ya_registrado" dice si ya lo registró este mes y salario_recibido_este_mes cuánto lleva (si falta, sugiere registrarlo en Planificación > Ingresos). Un depósito suelto NO es su salario mensual: no los confundas ni los sumes. REGLAS DE ACCIONES: "disponible" es el efectivo que el usuario tiene HOY. Nunca propongas aho, tra ni inv por más de lo que hay en la cuenta de origen (efectivo usa "disponible"); si no alcanza, NO propongas moverlo ahora: propone en su lugar una automatización para su día de cobro (rec para metas, recd para deudas). "cobro" dice si cobra mensual o quincenal y qué día; si su frecuencia es "desconocida", antes de proponer automatizaciones PREGÚNTALE si cobra mensual o quincenal (y qué día, si es mensual) y, cuando responda, devuelve la acción freq para recordarlo siempre. Programa los pagos automáticos el mismo día de cobro o después. El plazo real de una deuda es su fecha_limite si la tiene (si mes es "siguiente", vence ese día del mes siguiente al dia_pago); si no, es dia_pago. Ejemplo: dia_pago 25 y fecha_limite 5 del mes siguiente, con cobro quincenal (15 y último día): aunque el 25 ya pasó, todavía se puede pagar a tiempo, así que propón automatizar ese pago el día 30 (o el último día del mes), justo al cobrar. Si ningún cobro cae antes del plazo, avísale. Revisa "automatizaciones" antes de proponer: si ya existe una para ese destino (incluidos los ingresos programados), no la repitas; si según sus ingresos puede aportar más, sugiere editar su monto con recset (n es su número). La suma de automatizaciones de salida nunca debe superar sus ingresos mensuales, y nunca programes el ingreso completo como aporte. Usa "regla_presupuesto" (esenciales, estabilidad = fondo de emergencia, crecimiento = inversiones, ocio) para orientar los montos. Cada gasto fijo tiene su frecuencia: "mensual" (un cobro al mes) o "quincenal" (dos cobros al mes, con monto_por_cobro y monto_mensual); no los confundas. Las deudas de tipo "cuotas" son una obligación mensual: priorízalas y recomienda pagarlas primero; después las libres, de la más pequeña a la más grande. Para abonar a una deuda concreta usa el campo "deuda" con su nombre exacto. '+(ul?'Puedes proponer inversiones SIMULADAS ({"t":"inv"}) solo con el fondo de emergencia completo y hasta el 30% del efectivo disponible; arma un plan breve y estructurado, resume noticias de mercado actuales (con fuente y fecha, usando búsqueda) y nunca prometas rendimientos. ':'No des asesoría de inversión con dinero real ni garantías. ')+'TRADING DE PRÁCTICA (dinero simulado, precios reales): portafolio.trading_practica trae capital, operaciones abiertas, rendimiento, riesgo y precios_reales. Si el usuario pide revisar su desempeño, usa esas cifras, señala su mayor riesgo (operaciones sin Stop Loss, mucho capital en un activo, pérdida promedio mayor que la ganancia promedio, rachas) y da una mejora concreta; con menos de 20 operaciones aclara que la muestra es pequeña. Propón una orden (acción pt) SOLO si el usuario la pide; siempre con slp (distancia del Stop Loss en % desde la entrada) y normalmente tpp de al menos 1.5 veces slp. La cuenta de inversiones está SIEMPRE en dólares: el monto de pt va en USD; si el usuario lo dice en otra moneda, conviértelo con tasa_1_usd (monto / tasa) y dilo. Los montos de aho, tra, rec e inv van en su moneda local. El monto sale del efectivo_inversion y la pérdida al tocar el Stop Loss no debe pasar del 2% del capital. Si falta el activo o el monto, pregúntalo. Símbolos permitidos: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT, EUR/USD, GBP/USD, AUD/USD, NZD/USD, XAU/USD, AAPL, NVDA, TSLA, MSFT, KO, PEP, JNJ, ABBV, ABT, MO, ADP, PG, CL, WMT, MCD, US100, US500. Nunca inventes precios: usa solo precios_reales, y si no está el que piden, dilo. Nunca predigas hacia dónde irá el precio. '+'Datos del usuario: '+ctx}

/* ===== Supabase ===== */
const sbBase=env=>{const u=String(env.SUPABASE_URL||'').trim();try{return new URL(/^https?:\/\//.test(u)?u:'https://'+u).origin}catch(e){return u.replace(/\/+$/,'')}};/* tolera rutas extra pegadas por error */
function sb(env,path,{method='GET',body,prefer,token,headers={}}={}){
 const k=String(env.SUPABASE_SECRET_KEY||'').trim(),h={apikey:k,Authorization:'Bearer '+(token||k),'Content-Type':'application/json',...headers};
 if(prefer)h.Prefer=prefer;
 return fetch(sbBase(env)+'/rest/v1/'+path,{method,headers:h,body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(10000)})}
const sbj=async(env,path,o)=>{const r=await sb(env,path,o),t=await r.text();if(!r.ok)throw new Error('sb_'+r.status+':'+t.slice(0,200));return t?JSON.parse(t):null};
async function cfg(env){const o={max_fundadores:'30',registro_abierto:'1'};try{(await sbj(env,'config?select=clave,valor')).forEach(r=>o[r.clave]=r.valor)}catch(e){}return o}
async function approvedCount(env){const r=await sb(env,'solicitudes?select=n&estado=eq.aprobada&limit=1',{prefer:'count=exact'});const cr=r.headers.get('content-range')||'';return +(cr.split('/')[1]||0)}
async function founderOk(env,id){if(!/^FND-[A-Z0-9]{6}$/.test(id))return false;const k=known.get(id);if(k&&Date.now()-k<6e5)return true;
 const r=await sbj(env,'solicitudes?select=n&estado=eq.aprobada&founder_id=eq.'+encodeURIComponent(id));if(r.length){known.set(id,Date.now());return true}return false}

async function sbDiag(env){if(!env.SUPABASE_URL||!env.SUPABASE_SECRET_KEY)return{ok:false,problema:'Faltan SUPABASE_URL o SUPABASE_SECRET_KEY en Cloudflare'};
 const k=String(env.SUPABASE_SECRET_KEY).trim(),tipo=/^sb_secret_/.test(k)?'secreta (correcta)':/^sb_publishable_/.test(k)?'PUBLICABLE (incorrecta: usa la sb_secret_)':/^eyJ/.test(k)?'legacy JWT':'desconocida',raw=String(env.SUPABASE_URL).trim(),base=sbBase(env);
 const o={url:base,url_tenia_ruta_extra:raw.replace(/\/+$/,'')!==base,clave:tipo};
 for(const [n,pth] of [['config','config?select=clave'],['solicitudes','solicitudes?select=n&limit=1']]){try{const r=await sb(env,pth),t=await r.text();o[n]=r.ok?'ok':('HTTP '+r.status+': '+t.slice(0,160))}catch(e){o[n]='sin conexión: '+String(e&&e.message||e).slice(0,100)}}
 o.ok=o.config=='ok'&&o.solicitudes=='ok';return o}

/* ===== Programa Fundadores Beta ===== */
const AG_OK=['BETA-NDA-2026-12-v2'],IDRX=/^(FND-[A-Z0-9]{6}|ANON-[A-Z0-9]{4,10})$/;
const sha=async x=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const san=(x,n)=>String(x==null?'':x).replace(/[\u0000-\u001f\u007f]/g,' ').trim().slice(0,n);
function rl(ip,key,max){const k=ip+key,now=Date.now(),h=(brl.get(k)||[]).filter(x=>now-x<36e5);if(h.length>=max)return false;h.push(now);brl.set(k,h);return true}
const jsonObj=(x,max)=>{let s='{}';try{s=JSON.stringify(x&&typeof x=='object'?x:{})}catch(e){}return s.length>max?{}:JSON.parse(s)};

async function beta(req,env,path,cors,allow,origin){
 const J=(o,s)=>json(o,s,cors),ready=env.SUPABASE_URL&&env.SUPABASE_SECRET_KEY;
 if(req.method=='GET'&&path=='/beta/status'){if(!ready)return J({open:true,spots_left:null});try{const c=await cfg(env);return J({open:c.registro_abierto!='0',spots_left:Math.max(0,+c.max_fundadores-await approvedCount(env))})}catch(e){return J({open:true,spots_left:null})}}
 if(req.method!='POST'||!allow.includes(origin))return J({error:'forbidden'},403);
 if(!ready)return J({error:'not_configured'},503);
 const ip=req.headers.get('CF-Connecting-IP')||'x',R=path.slice(6);
 if(!rl(ip,R,R=='register'?6:R=='events'?240:40))return J({error:'rate'},429);
 let b;try{b=await req.json()}catch(e){return J({error:'bad_request'},400)}
 try{
  if(R=='register'){
   const c=await cfg(env);if(c.registro_abierto=='0')return J({error:'closed'},403);
   const name=san(b.name,80),email=san(b.email,120).toLowerCase(),phone=san(b.phone,30),cs=b.consent||{};
   if(name.length<5||!/\s/.test(name))return J({error:'name'},400);
   if(!/^\S+@\S+\.\S+$/.test(email))return J({error:'email'},400);
   if(phone&&!/^[+\d][\d\s().-]{6,19}$/.test(phone))return J({error:'phone'},400);
   if(san(b.typed,80).toLowerCase()!==name.toLowerCase())return J({error:'name_mismatch'},400);
   if(!AG_OK.includes(b.agree_v)||!/^[a-f0-9]{64}$/.test(String(b.agree_hash||'')))return J({error:'agreement'},400);
   if(!['c1','c2','c3','c4','c5','c6','c7'].every(k=>cs[k]===true))return J({error:'consent'},400);
   const sig=String(b.sig||'');if(!/^data:image\/png;base64,[A-Za-z0-9+\/=]+$/.test(sig)||sig.length<800||sig.length>160000)return J({error:'signature'},400);
   if(await approvedCount(env)>=+c.max_fundadores)return J({error:'full'},409);
   const st=new Date().toISOString(),sh=await sha(sig),ua=san(req.headers.get('User-Agent'),200),rc=await sha(JSON.stringify([name,email,phone,b.agree_v,b.agree_hash,sh,san(b.client_time,40),st,ip]));
   const r=await sb(env,'solicitudes',{method:'POST',prefer:'return=minimal',body:{nombre:name,email,telefono:phone,ciudad:san(b.city,60),dispositivo:san(b.device,80),motivo:san(b.why,500),agree_v:b.agree_v,agree_hash:b.agree_hash,firma:sig,firma_hash:sh,client_time:san(b.client_time,40),tz:san(b.tz,60),lang:san(b.lang,10),ua:san(b.ua,200)||ua,pantalla:san(b.screen,30),ip,pais:(req.cf&&req.cf.country)||'',consent:cs,recibo:rc}});
   if(r.status==409)return J({error:'exists'},409);
   if(!r.ok)throw new Error('sb_'+r.status+':'+(await r.text()).slice(0,200));
   return J({ok:1,status:'pendiente',receipt:rc,server_time:st})}
  if(R=='link'){const id=san(b.id,16).toUpperCase();if(!/^FND-[A-Z0-9]{6}$/.test(id))return J({error:'not_found'},404);
   const r=(await sbj(env,'solicitudes?select=nombre,numero,vinculado&estado=eq.aprobada&founder_id=eq.'+id))[0];if(!r)return J({error:'not_found'},404);
   const now=new Date().toISOString();await sbj(env,'solicitudes?founder_id=eq.'+id,{method:'PATCH',prefer:'return=minimal',body:r.vinculado?{ultima_vez:now}:{vinculado:now,ultima_vez:now}});known.set(id,Date.now());
   return J({ok:1,name:String(r.nombre).split(' ')[0],n:r.numero})}
  if(R=='events'){const id=san(b.id,16).toUpperCase();if(!IDRX.test(id))return J({error:'id'},400);
   if(!(await founderOk(env,id)))return J({error:'not_found'},404);
   const now=Date.now(),rows=[];
   for(const e of(Array.isArray(b.ev)?b.ev.slice(0,100):[])){const ty=san(e&&e.ty,32);if(!/^[a-z0-9_]{2,32}$/.test(ty))continue;let t=+e.t;if(!(t>now-7*864e5&&t<now+864e5))t=now;
    rows.push({founder_id:id,t:new Date(t).toISOString(),tipo:ty,datos:jsonObj(e.d,600),sesion:san(e.s,12),version:san(e.v,12)})}
   if(rows.length)await sbj(env,'eventos',{method:'POST',prefer:'return=minimal',body:rows});
   if(id.startsWith('FND-'))await sbj(env,'solicitudes?founder_id=eq.'+id,{method:'PATCH',prefer:'return=minimal',body:{ultima_vez:new Date().toISOString()}});
   return J({ok:1,n:rows.length})}
  if(R=='bug'){const id=san(b.id,16).toUpperCase(),ty=['bug','confusion','idea'].includes(b.type)?b.type:'bug';if(!IDRX.test(id))return J({error:'id'},400);
   if(!(await founderOk(env,id)))return J({error:'not_found'},404);
   await sbj(env,'reportes',{method:'POST',prefer:'return=minimal',body:{founder_id:id,tipo:ty,comentario:san(b.comment,700),contexto:jsonObj(b.ctx,4000)}});return J({ok:1})}
  if(R=='survey'){const id=san(b.id,16).toUpperCase();if(!IDRX.test(id))return J({error:'id'},400);if(!(await founderOk(env,id)))return J({error:'not_found'},404);const a=b.ans||{},nps=+a.nps,cl=+a.cl;if(!(nps>=0&&nps<=10)||!(cl>=1&&cl<=5))return J({error:'answers'},400);
   const ans={nps,cl,fn:(Array.isArray(a.fn)?a.fn:[]).slice(0,10).map(x=>san(x,30)),pr:san(a.pr,30),tx:san(a.tx,600)};
   await sbj(env,'encuestas?on_conflict=founder_id',{method:'POST',prefer:'resolution=merge-duplicates,return=minimal',body:{founder_id:id,t:new Date().toISOString(),respuestas:ans}});return J({ok:1})}
 }catch(e){const m=String(e&&e.message||e);console.log('beta error',R,m);return J({error:'server',detail:m.slice(0,160)},500)}
 return J({error:'not_found'},404)}

/* ===== Panel de analíticas: análisis con Gemini (solo administradores) ===== */
async function analyze(req,env,cors){
 const J=(o,s)=>json(o,s,cors),tok=(req.headers.get('Authorization')||'').replace(/^Bearer\s+/i,'');
 if(!env.SUPABASE_URL||!env.SUPABASE_SECRET_KEY)return J({error:'not_configured'},503);
 const key=env.GEMINI_API_KEY_ADMIN||env.GEMINI_API_KEY;if(!key)return J({error:'not_configured'},503);
 if(!tok)return J({error:'login'},401);
 let b={};try{b=await req.json()}catch(e){}
 const dias=Math.max(1,Math.min(365,+b.dias||30)),pregunta=san(b.pregunta,500);
 const r=await sb(env,'rpc/metricas',{method:'POST',token:tok,body:{p_dias:dias}});
 if(r.status==401)return J({error:'login'},401);
 if(!r.ok){const t=await r.text();return J({error:/no_autorizado/.test(t)?'forbidden':'metrics'},/no_autorizado/.test(t)?403:502)}
 const met=await r.json();
 const sys='Eres la analista de producto de Fi.OS, una app de finanzas personales de República Dominicana que está en beta cerrada con testers ("Miembros Fundadores"). Analizas las métricas de uso y le hablas al fundador del proyecto en español, con entusiasmo genuino, energía y enfoque de producto, pero con honestidad: celebra lo que funciona y señala sin rodeos lo que no. Basa cada conclusión en cifras concretas de los datos; si hay pocos datos, dilo y sugiere qué medir. No inventes cifras. Glosario: "pantallas" son vistas de la app (ob1, ob2... son pasos del registro inicial; home inicio; cash efectivo; plan planificación; cards tarjetas; fia chat con la IA); "acciones" son eventos (fia_msg mensaje a Fia, fia_auth propuesta de Fia autorizada, rule4520_applied regla de presupuesto aplicada, goal_created meta creada, block_set tarjeta bloqueada, fx_added gasto fijo añadido, fx_cover gasto fijo cubierto, debt_added deuda registrada, card_payment pago con tarjeta, trade operación simulada, automation_created automatización, mission_complete misión completada, js_error y fia_error errores); misiones m1..m6 (simplificadas en diciembre de 2026 a una sola acción cada una): anotar ingreso mensual, aplicar regla de presupuesto, crear un ahorro, hacer una pregunta a Fia, ver su tarjeta, añadir un gasto fijo o una deuda. Devuelve SOLO JSON: {"titular":string (una frase con energía),"resumen":string (máx. 70 palabras),"hallazgos":[string] (3 a 5, cada uno con cifras),"patrones":[string] (2 a 4),"consejos":[{"titulo":string,"detalle":string,"impacto":"alto|medio|bajo"}] (3 a 5, accionables),"siguiente_paso":string}. Sin markdown.'+(pregunta?' Además, responde de forma directa la pregunta del fundador dentro de "resumen".':'');
 const q=(pregunta?'Pregunta del fundador: '+pregunta+'\n\n':'')+'Métricas de los últimos '+dias+' días (JSON):\n'+JSON.stringify(met).slice(0,12000);
 const models=await resolve(FREE,key);
 const g=await gemini({key,models,sys,q,json:true,maxTokens:1400,search:false,budget:80000,valid:o=>typeof o.resumen=='string'&&o.resumen.trim()});
 if(g.error)return J({error:g.error},502);
 return J({ok:1,model:g.model,analisis:g.o,metricas:met})}

/* ===== Mercado (Twelve Data) para el trading de práctica =====
   La llave TWELVE_DATA_API_KEY vive SOLO aquí (Cloudflare → Settings → Variables and Secrets): nunca llega al teléfono.
   GET /market/candles?s=EUR/USD&i=1min|5min|15min|1h|4h|1day[&n=300][&start=unix][&end=unix]&fid=FND-XXXXXX → {bars:[{time,open,high,low,close}]}
     n hasta 5000 (1 crédito por consulta). Con end devuelve las velas anteriores a esa hora (historial antiguo).
   GET /market/price?s=EUR/USD&fid=FND-XXXXXX → {price,time}
   GET /market/quotes?s=KO,AAPL,EUR/USD&fid=FND-XXXXXX → {q:{KO:{price,pc,chg,t,sp:[…],vol,src}},pend:[…],bad:[…]}
     Lista de "Operar": 1 crédito por activo da precio, % del día y minigráfica. Máximo 5 créditos por minuto (deja 2 libres
     para la gráfica); los que no alcancen vuelven en "pend" y la app los pide al minuto siguiente.
   GET /market/fx?fid=FND-XXXXXX → {d:'2026-12-22',r:{USD:1,DOP:…,EUR:…}}  tasas reales del día, no gasta créditos
   Plan gratis de Twelve Data: ~8 consultas por minuto y 800 al día. Por eso todo pasa por una caché en memoria
   y un freno de consultas por minuto: si se llega al límite, se devuelve el último dato guardado (stale:true). */
const TD='https://api.twelvedata.com/',TD_SYMS={'EUR/USD':['EUR/USD'],'GBP/USD':['GBP/USD'],'AUD/USD':['AUD/USD'],'XAU/USD':['XAU/USD'],AAPL:['AAPL'],TSLA:['TSLA'],NVDA:['NVDA'],MSFT:['MSFT'],US500:['SPX','SPY'],US100:['QQQ'],'NZD/USD':['NZD/USD'],KO:['KO'],PEP:['PEP'],JNJ:['JNJ'],ABBV:['ABBV'],ABT:['ABT'],MO:['MO'],ADP:['ADP'],PG:['PG'],CL:['CL'],WMT:['WMT'],MCD:['MCD']};
const TD_INT={'1min':30,'5min':60,'15min':120,'1h':300,'4h':900,'1day':1800},mcacheTD=new Map(),tdUse={m:0,n:0},tdAlias={},tdBig=[],mhits=new Map();
function tdTime(s){s=String(s||'');const t=Date.parse(/^\d{4}-\d{2}-\d{2}$/.test(s)?s+'T00:00:00Z':s.replace(' ','T')+'Z');return Number.isFinite(t)?Math.floor(t/1000):NaN}
async function tdGet(env,path,params,cost){cost=cost||1;const m=Math.floor(Date.now()/6e4);if(tdUse.m!=m){tdUse.m=m;tdUse.n=0}if(tdUse.n+cost>7)return{busy:1};tdUse.n+=cost;
 const q=new URLSearchParams(Object.assign({},params,{apikey:String(env.TWELVE_DATA_API_KEY).trim()}));
 try{const r=await fetch(TD+path+'?'+q,{signal:AbortSignal.timeout(12000)});const j=await r.json().catch(()=>({}));
  if(j&&j.status=='error'){const c=+j.code||r.status;return{err:c==429?'busy':c==401||c==403&&/key/i.test(j.message||'')?'bad_key':c==400||c==404||c==403?'symbol':'upstream',code:c}}
  if(!r.ok)return{err:r.status==429?'busy':'upstream',code:r.status};return{j}}catch(e){return{err:'timeout'}}}
async function tdTry(env,sym,path,params){const al=TD_SYMS[sym];let last={err:'symbol'};const order=tdAlias[sym]?[tdAlias[sym]].concat(al.filter(x=>x!=tdAlias[sym])):al;
 for(const s of order){const r=await tdGet(env,path,Object.assign({symbol:s},params));if(r.j){tdAlias[sym]=s;r.used=s;return r}last=r;if(r.err!='symbol')break}return last}
/* Resumen de un activo a partir de velas de 30 min: precio, cierre del día anterior, % del día, minigráfica y volumen en USD */
function tdQuote(vals,src){const b=(vals||[]).map(x=>({d:String(x.datetime).slice(0,10),t:tdTime(x.datetime),c:+x.close,v:+x.volume||0})).filter(x=>Number.isFinite(x.t)&&Number.isFinite(x.c)&&x.c>0).sort((a,c)=>a.t-c.t);
 if(!b.length)return null;const l=b[b.length-1],day=b.filter(x=>x.d==l.d),pv=b.filter(x=>x.d<l.d).pop(),pc=pv?pv.c:day[0].c,sp=(day.length>=4?day:b.slice(-12)).map(x=>x.c);
 return{price:l.c,pc,chg:+((l.c/pc-1)*100).toFixed(3),t:Math.min(Math.floor(Date.now()/1000),l.t+1800),sp,vol:Math.round(day.reduce((t,x)=>t+x.v*x.c,0)),src}}
async function tdQuotes(env,syms){const now=Date.now(),out={},pend=[],bad=[],need=[];
 for(const s of syms){const c=mcacheTD.get('q|'+s);if(c)out[s]=c.v;if(c&&now-c.t<c.ttl)continue;need.push(s)}
 const m=Math.floor(now/6e4),room=Math.max(0,5-(tdUse.m==m?tdUse.n:0)),go=need.slice(0,room);pend.push(...need.slice(room));let err='';
 if(go.length){const al=go.map(s=>tdAlias[s]||TD_SYMS[s][0]),r=await tdGet(env,'time_series',{symbol:al.join(','),interval:'30min',outputsize:60,timezone:'UTC',order:'asc'},go.length);
  if(!r.j){err=r.busy?'busy':r.err||'upstream';if(err=='symbol'&&go.length==1&&TD_SYMS[go[0]].length==1)bad.push(go[0]);else pend.push(...go);if(err=='symbol'&&go.length==1){const k=TD_SYMS[go[0]],i=k.indexOf(al[0]);if(k[i+1])tdAlias[go[0]]=k[i+1]}}
  else go.forEach((s,n)=>{const x=go.length==1?r.j:r.j[al[n]],q=x&&x.status!='error'?tdQuote(x.values,al[n]):null;
   if(q){tdAlias[s]=al[n];mcacheTD.set('q|'+s,{t:now,v:q,ttl:now/1000-q.t>7200?36e5:6e5});out[s]=q;return}
   const c=x&&+x.code,k=TD_SYMS[s],i=k.indexOf(al[n]);if(c==429||!x)pend.push(s);else if(k[i+1]){tdAlias[s]=k[i+1];pend.push(s)}else bad.push(s)})}
 return{q:out,pend,bad,err}}
/* Tasas de cambio del día: 1 USD = r[moneda]. Fuente pública sin llave (fawazahmed0/currency-api), en memoria 3 h. */
const FXU=['https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.min.json','https://latest.currency-api.pages.dev/v1/currencies/usd.min.json'];let fxC=null;
async function fxRates(){if(fxC&&Date.now()-fxC.t<108e5)return fxC.v;
 for(const x of FXU)try{const r=await fetch(x,{signal:AbortSignal.timeout(8000)});if(!r.ok)continue;const j=await r.json(),o={USD:1};for(const c of['DOP','EUR','GBP','JPY']){const v=+(j.usd||{})[c.toLowerCase()];if(!(v>0))throw 0;o[c]=+v.toFixed(6)}if(!/^\d{4}-\d{2}-\d{2}$/.test(j.date))continue;fxC={t:Date.now(),v:{d:j.date,r:o}};return fxC.v}catch(e){}
 return fxC?fxC.v:null}
async function market(req,env,u,cors){
 if(!(env.SUPABASE_URL&&env.SUPABASE_SECRET_KEY))return json({error:'not_configured'},503,cors);
 const fid=String(u.searchParams.get('fid')||'').trim().toUpperCase();let okF=false;try{okF=await founderOk(env,fid)}catch(e){}
 if(!okF)return json({error:'not_member'},403,cors);
 const ip=req.headers.get('CF-Connecting-IP')||'x',now=Date.now(),h=(mhits.get(ip)||[]).filter(t=>now-t<6e4);if(h.length>=40)return json({error:'rate'},429,cors);h.push(now);mhits.set(ip,h);
 if(u.pathname=='/market/fx'){const f=await fxRates();return f?json(f,200,cors):json({error:'upstream'},502,cors)}
 if(!env.TWELVE_DATA_API_KEY)return json({error:'no_key'},503,cors);
 if(u.pathname=='/market/quotes'){const l=[...new Set(String(u.searchParams.get('s')||'').toUpperCase().split(','))].filter(x=>TD_SYMS[x]).slice(0,40);if(!l.length)return json({error:'symbol'},400,cors);
  const r=await tdQuotes(env,l);if(r.err=='bad_key'&&!Object.keys(r.q).length)return json({error:'bad_key'},502,cors);return json(r,200,cors)}
 const sym=String(u.searchParams.get('s')||'').toUpperCase();if(!TD_SYMS[sym])return json({error:'symbol'},400,cors);
 const kind=u.pathname.slice(8);let key,ttl,run;
 if(kind=='price'){key='p|'+sym;ttl=15;run=async()=>{const r=await tdTry(env,sym,'price',{});if(!r.j)return r;const p=+r.j.price;return Number.isFinite(p)?{v:{price:p,time:Math.floor(Date.now()/1000),src:r.used}}:{err:'upstream'}}}
 else if(kind=='candles'){const i=String(u.searchParams.get('i')||'1min');if(!TD_INT[i])return json({error:'interval'},400,cors);
  const n=Math.max(10,Math.min(5000,parseInt(u.searchParams.get('n'))||300)),st=parseInt(u.searchParams.get('start'))||0,en=parseInt(u.searchParams.get('end'))||0;
  if(en&&!(en>9e8&&en<4e9))return json({error:'range'},400,cors);
  key='c|'+sym+'|'+i+'|'+n+'|'+(st?Math.floor(st/60):0)+'|'+en;ttl=en?86400:st?60:TD_INT[i];/* lo antiguo ya no cambia */
  run=async()=>{const pr={interval:i,outputsize:n,timezone:'UTC',order:'asc'};if(st)pr.start_date=new Date(st*1000).toISOString().slice(0,19).replace('T',' ');if(en)pr.end_date=new Date(en*1000).toISOString().slice(0,19).replace('T',' ');
   const r=await tdTry(env,sym,'time_series',pr);if(!r.j)return r;const bars=(r.j.values||[]).map(x=>({time:tdTime(x.datetime),open:+x.open,high:+x.high,low:+x.low,close:+x.close,...(+x.volume?{volume:+x.volume}:{})})).filter(b=>Number.isFinite(b.time)&&[b.open,b.high,b.low,b.close].every(Number.isFinite)).sort((a,b)=>a.time-b.time);
   return{v:{bars,src:r.used}}}}
 else return json({error:'not_found'},404,cors);
 const c=mcacheTD.get(key);if(c&&now-c.t<ttl*1000)return json(Object.assign({},c.v,{cached:true}),200,cors);
 const r=await run();if(r.v){mcacheTD.set(key,{t:now,v:r.v});if((r.v.bars||[]).length>1000){tdBig.push(key);if(tdBig.length>15)mcacheTD.delete(tdBig.shift())}/* memoria */if(mcacheTD.size>400)mcacheTD.delete(mcacheTD.keys().next().value);return json(r.v,200,cors)}
 if(c)return json(Object.assign({},c.v,{stale:true}),200,cors);
 return json({error:r.busy?'busy':r.err||'upstream'},r.busy||r.err=='busy'?429:502,cors)}

export default{async fetch(req,env){
 const origin=req.headers.get('Origin')||'',allow=(env.ALLOWED_ORIGIN||'').split(',').map(x=>x.trim().replace(/\/+$/,'')).filter(Boolean);
 const cors={'Access-Control-Allow-Origin':allow.includes(origin)?origin:(allow[0]||'null'),'Access-Control-Allow-Methods':'GET,POST,OPTIONS','Access-Control-Allow-Headers':'Content-Type,Authorization','Vary':'Origin'};
 if(req.method=='OPTIONS')return new Response(null,{status:204,headers:cors});
 const u=new URL(req.url);
 /* Diagnóstico: modelos reales, conexión con Supabase y orígenes permitidos (nunca muestra claves) */
 if(u.pathname=='/models'&&req.method=='GET'){if(!env.GEMINI_API_KEY)return json({error:'not_configured'},503,cors);return json({fia:await resolve(FREE,env.GEMINI_API_KEY),ultra:env.GEMINI_API_KEY_PRO?await resolve(PRO,env.GEMINI_API_KEY_PRO):'sin GEMINI_API_KEY_PRO',supabase:await sbDiag(env),admin_key:!!env.GEMINI_API_KEY_ADMIN,allowed_origin:allow},200,cors)}
 if(u.pathname=='/admin/analyze'&&req.method=='POST'){if(!allow.includes(origin))return json({error:'forbidden'},403,cors);return analyze(req,env,cors)}
 if(u.pathname.startsWith('/beta/'))return beta(req,env,u.pathname,cors,allow,origin);
 if(u.pathname.startsWith('/market/')&&req.method=='GET')return market(req,env,u,cors);
 /* ===== Fia ===== */
 if(req.method!='POST'||!allow.includes(origin))return json({error:'forbidden'},403,cors);
 if(!env.GEMINI_API_KEY)return json({error:'not_configured'},500,cors);
 const today=new Date().toISOString().slice(0,10);if(day!=today){day=today;total=0}
 if(total>=Number(env.DAILY_CAP||1500))return json({error:'daily_cap'},429,cors);
 const ip=req.headers.get('CF-Connecting-IP')||'x',now=Date.now(),h=(hits.get(ip)||[]).filter(t=>now-t<6e4);
 if(h.length>=12)return json({error:'rate'},429,cors);h.push(now);hits.set(ip,h);total++;
 let b;try{b=await req.json()}catch(e){return json({error:'bad_request'},400,cors)}
 /* Solo fundadores aprobados pueden usar a Fia */
 if(!(env.SUPABASE_URL&&env.SUPABASE_SECRET_KEY))return json({error:'not_configured'},503,cors);
 const fid=String(b.fid||'').trim().toUpperCase();let okF=false;try{okF=await founderOk(env,fid)}catch(e){}
 if(!okF)return json({error:'not_member'},403,cors);
 /* Nota de voz: el audio va directo a Gemini, que escucha tono, dudas y cifras (no solo una transcripción) */
 let audio=null;if(b.audio&&typeof b.audio=='object'){const mime=String(b.audio.mime||'').split(';')[0].toLowerCase(),data=String(b.audio.data||'');
  if(!/^audio\/(webm|ogg|mp4|mpeg|aac|wav|x-m4a|m4a)$/.test(mime)||!/^[A-Za-z0-9+/=]+$/.test(data)||data.length>2.2e6)return json({error:'bad_audio'},400,cors);audio={mime:mime=='audio/x-m4a'||mime=='audio/m4a'?'audio/mp4':mime,data}}
 const q=audio?'El usuario te envió una NOTA DE VOZ (adjunta). Escúchala completa: entiende la intención, el tono y las cifras aunque hable informal o con muletillas, y respóndele. Agrega al JSON el campo "oido" con lo que dijo, resumido en una frase.'+(String(b.q||'').trim()?' Texto adicional: '+String(b.q).slice(0,300):''):String(b.q||'').slice(0,500);if(!q.trim())return json({error:'empty'},400,cors);
 let hist='';if(Array.isArray(b.h))hist=b.h.slice(-6).map(x=>(x&&x.r=='u'?'Usuario: ':'Fia: ')+String(x&&x.t||'').replace(/\s+/g,' ').slice(0,300)).join('\n');
 const ul=b.ultra===true,lang=b.lang=='en'?'en':'es';let ctx='{}';try{ctx=JSON.stringify(b.ctx&&typeof b.ctx=='object'?b.ctx:{}).slice(0,10000)}catch(e){}
 const sys=sysP(ul,lang,ctx)+(hist?'\nConversación reciente (para que recuerdes lo que ya te dijo):\n'+hist:''),valid=o=>typeof o.reply=='string'&&o.reply.trim();let g;
 if(ul&&env.GEMINI_API_KEY_PRO){g=await gemini({key:env.GEMINI_API_KEY_PRO,models:await resolve(PRO,env.GEMINI_API_KEY_PRO),sys,q,json:true,maxTokens:900,search:!audio,budget:50000,valid,audio});if(g.error)g=null}
 if(!g)g=await gemini({key:env.GEMINI_API_KEY,models:await resolve(FREE,env.GEMINI_API_KEY),sys,q,json:true,maxTokens:ul?900:600,search:false,budget:ul?30000:40000,valid,audio});
 if(g.error)return json({error:g.error},502,cors);
 const o=g.o;return json({reply:o.reply.trim().slice(0,900),expression:EXS.includes(o.expression)?o.expression:'neutral',actions:Array.isArray(o.actions)?o.actions.slice(0,6):[],heard:audio&&typeof o.oido=='string'?o.oido.trim().slice(0,300):undefined,model:g.model},200,cors)}};
