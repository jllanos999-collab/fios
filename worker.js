/* Fi.OS · Servidor intermedio de Fia (Cloudflare Worker)
   La clave de Gemini vive AQUÍ como secreto, nunca en la web ni en GitHub.
   Secretos:   GEMINI_API_KEY (obligatorio) · GEMINI_API_KEY_PRO (opcional, para FiFi Ultra)
   Variable:   ALLOWED_ORIGIN = https://TU-USUARIO.github.io   (varios: separados por coma)
   Opcional:   DAILY_CAP = máximo de consultas por día (por defecto 1500) */
const MODELS=['gemini-3.5-flash','gemini-3.6-flash','gemini-3.5-flash-lite','gemini-2.5-flash-lite','gemini-3.7-flash','gemini-3.8-flash'];
const PRO=['gemini-3.5-pro','gemini-3.6-pro'];
const EXS=['neutral','happy','wink','think','concern','surprise'];
const hits=new Map();let day='',total=0;
const json=(o,s,c)=>new Response(JSON.stringify(o),{status:s,headers:{...c,'Content-Type':'application/json'}});
function sysP(ul,lang,ctx){return 'Eres '+(ul?'FiFi Ultra, la versión avanzada de Fia,':'Fia,')+' asistente financiera de la app Fi.OS (demo con datos ficticios). Responde en '+(lang=='en'?'inglés':'español')+', cálida y breve (máx. '+(ul?110:60)+' palabras), sin markdown. NUNCA ejecutas ni afirmas haber ejecutado movimientos de dinero: solo PROPONES acciones que el usuario autorizará aparte. Devuelve SOLO JSON: {"reply":string,"expression":"neutral|happy|wink|think|concern|surprise","actions":[{"t":"aho","a":monto,"i":indice_meta}|{"t":"rec","a":monto,"i":indice_meta,"d":dia_del_mes_1_a_31}|{"t":"tra","a":monto,"f":"ef|em|inv","to":"em|inv|de","deuda":"nombre_exacto_si_to_es_de"}'+(ul?'|{"t":"inv","a":monto}':'')+']}. Usa expression concern ante riesgos o negativas, happy o wink en saludos y buenas noticias, think ante dudas, surprise ante cifras enormes. El indice 0 es el fondo de emergencia. Los datos traen "deudas" y "gastos_fijos" con nombres escritos por el usuario: interpreta qué son (por ejemplo "Netflix" es una suscripción y "Préstamo del carro" es financiamiento) y, si no entiendes alguno, pregunta antes de aconsejar. Las deudas de tipo "cuotas" son una obligación mensual: priorízalas y recomienda pagarlas primero; después las libres, de la más pequeña a la más grande. Para abonar a una deuda concreta usa el campo "deuda" con su nombre exacto. '+(ul?'Puedes proponer inversiones SIMULADAS ({"t":"inv"}) solo con el fondo de emergencia completo y hasta el 30% del efectivo disponible; arma un plan breve y estructurado, resume noticias de mercado actuales (con fuente y fecha, usando búsqueda) y nunca prometas rendimientos. ':'No des asesoría de inversión específica ni garantías. ')+'Datos del usuario: '+ctx}
const parse=t=>{try{return JSON.parse(t)}catch(e){return JSON.parse(t.slice(t.indexOf('{'),t.lastIndexOf('}')+1))}};

/* ===== Programa Fundadores Beta (requiere base D1 enlazada como DB) ===== */
const AG_OK=['BETA-NDA-2026-12-v1'],brl=new Map();
const sha=async x=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x)))].map(b=>b.toString(16).padStart(2,'0')).join('');
const san=(x,n)=>String(x==null?'':x).replace(/[\u0000-\u001f\u007f]/g,' ').trim().slice(0,n);
const esc=x=>String(x==null?'':x).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function rl(ip,key,max){const k=ip+key,now=Date.now(),h=(brl.get(k)||[]).filter(x=>now-x<36e5);if(h.length>=max)return false;h.push(now);brl.set(k,h);return true}
const rid=()=>{const a='ABCDEFGHJKLMNPQRSTUVWXYZ23456789';let o='FND-';for(const b of crypto.getRandomValues(new Uint8Array(6)))o+=a[b%a.length];return o};
async function beta(req,env,path,cors,allow,origin){
 const J=(o,s)=>json(o,s||200,cors),DB=env.DB;
 if(req.method=='GET'&&path=='/beta/status'){let left=null;if(DB){try{left=Math.max(0,Number(env.MAX_FOUNDERS||30)-(await DB.prepare('SELECT COUNT(*) c FROM reg').first()).c)}catch(e){}}return J({open:env.BETA_OPEN!='0',spots_left:left})}
 if(req.method!='POST'||!allow.includes(origin))return J({error:'forbidden'},403);
 if(!DB)return J({error:'not_configured'},503);
 const ip=req.headers.get('CF-Connecting-IP')||'x',R=path.slice(6);
 if(!rl(ip,R,R=='register'?6:R=='events'?240:40))return J({error:'rate'},429);
 let b;try{b=await req.json()}catch(e){return J({error:'bad_request'},400)}
 try{
  if(R=='register'){
   if(env.BETA_OPEN=='0')return J({error:'closed'},403);
   const name=san(b.name,80),email=san(b.email,120).toLowerCase(),phone=san(b.phone,30),c=b.consent||{};
   if(name.length<5||!/\s/.test(name))return J({error:'name'},400);
   if(!/^\S+@\S+\.\S+$/.test(email))return J({error:'email'},400);
   if(phone&&!/^[+\d][\d\s().-]{6,19}$/.test(phone))return J({error:'phone'},400);
   if(san(b.typed,80).toLowerCase()!==name.toLowerCase())return J({error:'name_mismatch'},400);
   if(!['c1','c2','c3','c4','c5','c6'].every(k=>c[k]===true))return J({error:'consent'},400);
   const sig=String(b.sig||'');if(!/^data:image\/png;base64,[A-Za-z0-9+\/=]+$/.test(sig)||sig.length<800||sig.length>160000)return J({error:'signature'},400);
   if(!AG_OK.includes(b.agree_v)||!/^[a-f0-9]{64}$/.test(String(b.agree_hash||'')))return J({error:'agreement'},400);
   if((await DB.prepare('SELECT COUNT(*) c FROM reg').first()).c>=Number(env.MAX_FOUNDERS||30))return J({error:'full'},409);
   if(await DB.prepare('SELECT 1 x FROM reg WHERE email=?').bind(email).first())return J({error:'exists'},409);
   let id='';for(let i=0;i<6;i++){const x=rid();if(!(await DB.prepare('SELECT 1 x FROM reg WHERE id=?').bind(x).first())){id=x;break}}if(!id)return J({error:'server'},500);
   const st=new Date().toISOString(),sh=await sha(sig),ua=san(req.headers.get('User-Agent'),200),rc=await sha(JSON.stringify([id,name,email,phone,b.agree_v,b.agree_hash,sh,san(b.client_time,40),st,ip]));
   await DB.prepare('INSERT INTO reg(id,name,email,phone,city,device,why,agree_v,agree_hash,sig,sig_hash,client_time,server_time,tz,lang,ua,screen,ip,country,consent,receipt) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)').bind(id,name,email,phone,san(b.city,60),san(b.device,80),san(b.why,500),b.agree_v,b.agree_hash,sig,sh,san(b.client_time,40),st,san(b.tz,60),san(b.lang,10),san(b.ua,200)||ua,san(b.screen,30),ip,(req.cf&&req.cf.country)||'',JSON.stringify(c),rc).run();
   const n=(await DB.prepare('SELECT n FROM reg WHERE id=?').bind(id).first()).n;
   return J({ok:1,id,n,receipt:rc,server_time:st,apk:env.APK_URL||null})}
  if(R=='link'){const id=san(b.id,16).toUpperCase(),r=await DB.prepare('SELECT name,n FROM reg WHERE id=?').bind(id).first();if(!r)return J({error:'not_found'},404);const now=new Date().toISOString();await DB.prepare('UPDATE reg SET linked_at=COALESCE(linked_at,?),last_seen=? WHERE id=?').bind(now,now,id).run();return J({ok:1,name:r.name.split(' ')[0],n:r.n})}
  if(R=='events'){const id=san(b.id,16).toUpperCase();if(!/^(FND-[A-Z0-9]{6}|ANON-[A-Z0-9]{4,10})$/.test(id))return J({error:'id'},400);
   if(id.startsWith('FND-')&&!(await DB.prepare('SELECT 1 x FROM reg WHERE id=?').bind(id).first()))return J({error:'not_found'},404);
   const ev=Array.isArray(b.ev)?b.ev.slice(0,100):[],now=Date.now();let n=0;
   for(const e of ev){const ty=san(e&&e.ty,32);if(!/^[a-z0-9_]{2,32}$/.test(ty))continue;let t=+e.t;if(!(t>now-7*864e5&&t<now+864e5))t=now;let d=JSON.stringify((e&&e.d)||{});if(d.length>600)d='{}';await DB.prepare('INSERT INTO ev(id,t,ty,d,s,v) VALUES(?,?,?,?,?,?)').bind(id,t,ty,d,san(e.s,12),san(e.v,12)).run();n++}
   if(id.startsWith('FND-'))await DB.prepare('UPDATE reg SET last_seen=? WHERE id=?').bind(new Date().toISOString(),id).run();return J({ok:1,n})}
  if(R=='bug'){const id=san(b.id,16).toUpperCase(),ty=['bug','confusion','idea'].includes(b.type)?b.type:'bug';if(!/^(FND-[A-Z0-9]{6}|ANON-[A-Z0-9]{4,10})$/.test(id))return J({error:'id'},400);let cx=JSON.stringify(b.ctx||{});if(cx.length>4000)cx='{}';await DB.prepare('INSERT INTO bug(id,t,ty,comment,ctx) VALUES(?,?,?,?,?)').bind(id,Date.now(),ty,san(b.comment,700),cx).run();return J({ok:1})}
  if(R=='survey'){const id=san(b.id,16).toUpperCase();if(!/^(FND-[A-Z0-9]{6}|ANON-[A-Z0-9]{4,10})$/.test(id))return J({error:'id'},400);const a=b.ans||{},nps=+a.nps,cl=+a.cl;if(!(nps>=0&&nps<=10)||!(cl>=1&&cl<=5))return J({error:'answers'},400);let s=JSON.stringify({nps,cl,fn:(Array.isArray(a.fn)?a.fn:[]).slice(0,10).map(x=>san(x,30)),pr:san(a.pr,30),tx:san(a.tx,600)});await DB.prepare('INSERT OR REPLACE INTO survey(id,t,ans) VALUES(?,?,?)').bind(id,Date.now(),s).run();return J({ok:1})}
 }catch(e){return J({error:'server'},500)}
 return J({error:'not_found'},404)}
const MNAME={m1:'Simular salario',m2:'Regla 45/20/20/15',m3:'Bloquear monto hasta fin de mes',m4:'Probar a Fia',m5:'Bloquear una tarjeta',m6:'Gastos fijos y deudas'};
const FEAT=[['rule4520_applied','Regla 45/20/20/15 aplicada'],['goal_created','Metas con monto bloqueado'],['block_set','Bloqueos de tarjeta'],['automation_created','Automatizaciones creadas'],['fx_cover','Gastos fijos cubiertos'],['card_payment','Pagos con tarjeta Fi.OS'],['trade','Operaciones de mercado simuladas'],['debt_added','Deudas registradas'],['fia_msg','Mensajes a Fia'],['fia_auth','Propuestas de Fia autorizadas'],['bug_report','Reportes de bugs o confusiones']];
async function report(u,env){const k=u.searchParams.get('k')||'';if(!env.ADMIN_KEY||k.length!=env.ADMIN_KEY.length||[...k].reduce((a,c,i)=>a|(c.charCodeAt(0)^env.ADMIN_KEY.charCodeAt(i)),0))return new Response('forbidden',{status:403});
 if(!env.DB)return new Response('DB no configurada',{status:503});
 const q=async(sql,...a)=>(await env.DB.prepare(sql).bind(...a).all()).results||[],f1=async(sql,...a)=>(await q(sql,...a))[0]||{};
 const reg=await f1('SELECT COUNT(*) c,SUM(linked_at IS NOT NULL) l FROM reg'),a7=(await f1('SELECT COUNT(DISTINCT id) c FROM ev WHERE t>?',Date.now()-7*864e5)).c||0,users=(await f1("SELECT COUNT(DISTINCT id) c FROM ev")).c||0;
 const mis=await q("SELECT json_extract(d,'$.id') m,COUNT(DISTINCT id) u,AVG(json_extract(d,'$.sec')) s FROM ev WHERE ty='mission_complete' GROUP BY m ORDER BY m"),feat=await q('SELECT ty,COUNT(*) n,COUNT(DISTINCT id) u FROM ev GROUP BY ty');
 const ses=await f1("SELECT COUNT(*) n,AVG(json_extract(d,'$.dur')) a FROM ev WHERE ty='session_end'"),ab=await q("SELECT json_extract(d,'$.ob') ob,COUNT(*) n FROM ev WHERE ty='session_end' AND json_extract(d,'$.ab')=1 GROUP BY ob ORDER BY n DESC LIMIT 6"),scr=await q("SELECT json_extract(d,'$.v') v,COUNT(*) n FROM ev WHERE ty='screen' GROUP BY v ORDER BY n DESC LIMIT 8");
 const errs=(await f1("SELECT COUNT(*) c FROM ev WHERE ty IN ('js_error','fia_error')")).c||0,bugs=await q('SELECT ty,COUNT(*) n FROM bug GROUP BY ty'),lb=await q('SELECT id,ty,substr(comment,1,150) c FROM bug ORDER BY i DESC LIMIT 8'),ttf=(await f1("SELECT AVG(json_extract(d,'$.sec')) a FROM ev WHERE ty='first_action'")).a;
 const sv=(await q('SELECT ans FROM survey')).map(r=>{try{return JSON.parse(r.ans)}catch(e){return null}}).filter(Boolean),pc=(n,d)=>d?Math.round(n/d*100)+'%':'—',avg=a=>a.length?(a.reduce((s,x)=>s+x,0)/a.length).toFixed(1):'—',cnt=(a)=>a.reduce((o,x)=>(o[x]=(o[x]||0)+1,o),{});
 const pro=sv.filter(x=>x.nps>=9).length,det=sv.filter(x=>x.nps<=6).length,nps=sv.length?Math.round((pro-det)/sv.length*100):null,prC=cnt(sv.map(x=>x.pr)),fnC=cnt(sv.flatMap(x=>x.fn||[]));
 const fm=Object.fromEntries(feat.map(x=>[x.ty,x])),nU=users||1,compl=mis.length?mis.reduce((s,x)=>s+x.u,0)/(mis.length*nU):0;
 const rec=[];if(reg.c&&reg.l/reg.c<.7)rec.push('Menos del 70% vinculó su ID en la app: reforzar el aviso de inicio.');if(compl<.6)rec.push('Completación de misiones baja ('+Math.round(compl*100)+'%): simplificar o reordenar misiones.');if(ab[0])rec.push('Mayor abandono en el paso de registro "'+ab[0].ob+'": revisar esa pantalla.');if(nps!==null&&nps<30)rec.push('NPS bajo ('+nps+'): priorizar los comentarios de la encuesta.');if(errs>nU*3)rec.push('Muchos errores por usuario: revisar los reportes técnicos.');if(!rec.length)rec.push('Sin alertas automáticas: validar con las entrevistas.');
 const T=(h,rows)=>'<table><tr>'+h.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</table>';
 const html='<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Reporte de validación · Fi.OS Beta</title><style>body{font:13px/1.45 system-ui,sans-serif;color:#111;max-width:780px;margin:0 auto;padding:18px}h1{font-size:20px;margin:0}h2{font-size:15px;margin:16px 0 6px;border-bottom:2px solid #2f6bff;padding-bottom:3px}table{width:100%;border-collapse:collapse;margin:6px 0}th,td{border:1px solid #ccd;padding:4px 7px;text-align:left}th{background:#eef2ff}.k{display:flex;gap:10px;flex-wrap:wrap}.k div{flex:1;min-width:120px;border:1px solid #ccd;border-radius:8px;padding:8px}.k b{display:block;font-size:20px}.pg{page-break-after:always}@media print{body{padding:0}}</style></head><body><section class="pg"><h1>Reporte de validación · Programa Fundadores Beta</h1><div style="color:#555">Generado '+new Date().toISOString().slice(0,16).replace("T"," ")+' UTC</div><h2>1. Participación</h2><div class="k"><div><b>'+(reg.c||0)+'</b>registrados</div><div><b>'+(reg.l||0)+'</b>vincularon su ID ('+pc(reg.l||0,reg.c||0)+')</div><div><b>'+users+'</b>con uso registrado</div><div><b>'+a7+'</b>activos 7 días</div></div><h2>2. Misiones (semana 1)</h2>'+T(['Misión','Usuarios que la completaron','Tiempo medio'],Object.keys(MNAME).map(m=>{const x=mis.find(y=>y.m==m);return [MNAME[m],x?x.u+' ('+pc(x.u,nU)+')':'0',x&&x.s?Math.round(x.s/3600)+' h':'—']}))+'<h2>3. Uso de funciones clave</h2>'+T(['Función','Eventos','Usuarios'],FEAT.map(f=>[f[1],(fm[f[0]]||{}).n||0,(fm[f[0]]||{}).u||0]))+'<h2>4. Sesiones y abandonos</h2><div class="k"><div><b>'+(ses.n||0)+'</b>sesiones</div><div><b>'+(ses.a?Math.round(ses.a/60):0)+' min</b>duración media</div><div><b>'+(ttf?Math.round(ttf/60):0)+' min</b>hasta la primera acción</div></div>'+T(['Paso de registro donde se abandona','Sesiones'],ab.map(x=>['Paso '+x.ob,x.n]))+T(['Pantallas más vistas','Vistas'],scr.map(x=>[x.v,x.n]))+'</section><section><h2>5. Calidad</h2><p>Errores técnicos registrados: <b>'+errs+'</b></p>'+T(['Tipo de reporte','Cantidad'],bugs.map(x=>[x.ty,x.n]))+T(['ID','Tipo','Comentario'],lb.map(x=>[x.id,x.ty,x.c]))+'<h2>6. Encuesta final ('+sv.length+' respuestas)</h2><div class="k"><div><b>'+(nps===null?'—':nps)+'</b>NPS</div><div><b>'+avg(sv.map(x=>x.cl))+'/5</b>claridad de su situación financiera</div></div>'+T(['Disposición a pagar','Respuestas'],Object.entries(prC))+T(['Función que usarían cada mes','Menciones'],Object.entries(fnC))+'<h2>7. Conclusiones automáticas</h2><ul>'+rec.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul><p style="color:#777;font-size:11px">Para guardar como PDF: menú del navegador → Imprimir → Guardar como PDF (2 páginas).</p></section></body></html>';
 return new Response(html,{headers:{'Content-Type':'text/html;charset=utf-8','Cache-Control':'no-store'}})}
export default{async fetch(req,env){
 const origin=req.headers.get('Origin')||'',allow=(env.ALLOWED_ORIGIN||'').split(',').map(x=>x.trim()).filter(Boolean);
 const cors={'Access-Control-Allow-Origin':allow.includes(origin)?origin:(allow[0]||'null'),'Access-Control-Allow-Methods':'POST,OPTIONS','Access-Control-Allow-Headers':'Content-Type','Vary':'Origin'};
 if(req.method=='OPTIONS')return new Response(null,{status:204,headers:cors});
 const u=new URL(req.url);
 if(u.pathname=='/beta/report'&&req.method=='GET')return report(u,env);
 if(u.pathname.startsWith('/beta/'))return beta(req,env,u.pathname,cors,allow,origin);
 if(req.method!='POST'||!allow.includes(origin))return json({error:'forbidden'},403,cors);
 if(!env.GEMINI_API_KEY)return json({error:'not_configured'},500,cors);
 const today=new Date().toISOString().slice(0,10);if(day!=today){day=today;total=0}
 if(total>=Number(env.DAILY_CAP||1500))return json({error:'daily_cap'},429,cors);
 const ip=req.headers.get('CF-Connecting-IP')||'x',now=Date.now(),h=(hits.get(ip)||[]).filter(t=>now-t<6e4);
 if(h.length>=12)return json({error:'rate'},429,cors);h.push(now);hits.set(ip,h);total++;
 let b;try{b=await req.json()}catch(e){return json({error:'bad_request'},400,cors)}
 const q=String(b.q||'').slice(0,500);if(!q.trim())return json({error:'empty'},400,cors);
 const ul=b.ultra===true,lang=b.lang=='en'?'en':'es';let ctx='{}';try{ctx=JSON.stringify(b.ctx&&typeof b.ctx=='object'?b.ctx:{}).slice(0,2000)}catch(e){}
 const key=(ul&&env.GEMINI_API_KEY_PRO)||env.GEMINI_API_KEY,sys=sysP(ul,lang,ctx);let err='unavailable';
 for(const m of(ul?PRO.concat(MODELS):MODELS)){for(const tl of(ul&&PRO.includes(m)?[1,0]:[0])){try{
  const body={systemInstruction:{parts:[{text:sys}]},contents:[{role:'user',parts:[{text:q}]}],generationConfig:{temperature:.5,maxOutputTokens:ul?900:500}};
  if(tl)body.tools=[{google_search:{}}];else body.generationConfig.responseMimeType='application/json';
  const r=await fetch('https://generativelanguage.googleapis.com/v1beta/models/'+m+':generateContent',{method:'POST',headers:{'Content-Type':'application/json','x-goog-api-key':key},body:JSON.stringify(body),signal:AbortSignal.timeout(ul?60000:35000)});
  if(r.status==401||r.status==403)return json({error:'upstream_auth'},502,cors);
  if(!r.ok){err='http_'+r.status;continue}
  const j=await r.json(),t=((((j.candidates||[])[0]||{}).content||{}).parts||[]).map(p=>p.text||'').join(''),o=parse(t);
  if(!o||typeof o.reply!='string'||!o.reply.trim()){err='format';continue}
  return json({reply:o.reply.trim().slice(0,900),expression:EXS.includes(o.expression)?o.expression:'neutral',actions:Array.isArray(o.actions)?o.actions.slice(0,6):[]},200,cors)}catch(e){err='error'}}}
 return json({error:err},502,cors)}};
