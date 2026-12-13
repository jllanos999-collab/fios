import {setup} from './lib.mjs';
const S=await setup();const only=process.argv[2];const want=n=>!only||only.split(',').includes(n);
const sel=async(s,v)=>{await S.tap(s,250);await S.loc(s).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}))},v);await S.wait(450)};
const dbg=async n=>S.page.screenshot({path:'dbg_'+n+'.png'});
const APP='http://localhost:8790/';
async function fresh(sa){await S.load(APP,sa);await S.js(()=>{localStorage.clear();sessionStorage.clear()});await S.load(APP,sa)}
async function gatePass(fast){await S.type('#gid','FND-ABC234',fast?15:90);for(const c of ['#c1','#c2','#c3'])await S.tap(c,fast?80:350);await S.tap('text=Continuar',fast?600:1600)}
try{
/* 1. ANDROID: solicitar acceso + instalar APK */
if(want('android')){await S.page.evaluate(()=>cards(null));await S.load('http://localhost:8790/beta.html');
 await S.T('ANDROID · PASO 1','Solicita tu <b>acceso</b>','Abre el enlace que te enviamos');await S.rec('02-android');await S.wait(1600);
 await S.scroll(420,1300);await S.scroll(-420,700);await S.tap('#go',1100);
 await S.sub('Llena tus datos');await S.type('#fn','Ana Pérez',55);await S.type('#fe','ana@correo.com',40);await S.type('#fp','809 555 1234',50);await S.type('#fc','Santo Domingo',40);await S.type('#fd','Samsung A54',50);
 await S.type('#fw','Quiero organizar mejor mi dinero',30);await S.tap('#nx',1400);
 await S.sub('Lee el acuerdo completo, hasta el final');await S.js(async()=>{const a=document.getElementById('ag');for(let i=0;i<5;i++){a.scrollBy({top:a.scrollHeight/4,behavior:'smooth'});await new Promise(z=>setTimeout(z,520))}a.dispatchEvent(new Event('scroll'))});await S.wait(700);await S.sub('Marca las casillas');
 for(let k=1;k<=6;k++){const l=S.loc('#c'+k);if(await l.count())await S.tap('#c'+k,220)}
 await S.sub('Escribe tu nombre y firma con el dedo');await S.type('#ty','Ana Pérez',60);await S.show('#sig');
 await S.js(async()=>{const c=document.getElementById('sig'),r=c.getBoundingClientRect(),ev=(t,x,y)=>c.dispatchEvent(new PointerEvent(t,{bubbles:true,clientX:r.left+x*r.width,clientY:r.top+y*r.height,pointerId:1,pointerType:'touch',isPrimary:true,buttons:1}));
  const pts=[];for(let i=0;i<=60;i++){const t=i/60;pts.push([.12+.76*t,.55+.22*Math.sin(t*Math.PI*5)*(1-t*.4)-.1*t])}
  ev('pointerdown',pts[0][0],pts[0][1]);for(const p of pts){ev('pointermove',p[0],p[1]);await new Promise(z=>setTimeout(z,22))}ev('pointerup',pts[pts.length-1][0],pts[pts.length-1][1])});
 await S.wait(700);await S.show('text=Firmar y enviar solicitud');await S.sub('Toca <b>Firmar y enviar solicitud</b>');await S.wait(1600);
 await S.T('ANDROID · PASO 2','Instala la <b>app</b>','Cuando te aprobemos, te llega un mensaje');
 await S.page.evaluate(()=>cards(['Abre el enlace del APK que te enviamos<small>Por WhatsApp o correo, junto con tu ID</small>','Toca <b>Descargar</b><small>Si Android pregunta, toca “Descargar de todos modos”</small>','Abre el archivo y toca <b>Instalar</b><small>Si lo pide, permite instalar apps de esta fuente</small>','Abre <b>Fi.OS</b> desde tu pantalla<small>Y escribe tu ID de fundador</small>']));
 for(let i=0;i<4;i++){await S.page.evaluate(i=>cardOn(i),i);await S.wait(1700)}await S.wait(900);await S.stop();await S.page.evaluate(()=>cards(null))}
/* 2. iPHONE: instalar desde Safari */
if(want('iphone')){await fresh(false);
 await S.T('IPHONE · PASO 1','En iPhone se instala desde <b>Safari</b>','No necesitas App Store');await S.rec('03-iphone');await S.wait(1800);
 await S.scroll(300,1400);await S.scroll(-300,800);
 await S.T('IPHONE · PASO 2','Agrégala a tu <b>pantalla de inicio</b>','');
 await S.page.evaluate(()=>cards(['Abre el enlace en <b>Safari</b><small>Si lo abriste desde WhatsApp, cópialo y pégalo en Safari</small>','Toca <b>Compartir</b><small>El cuadrito con la flecha hacia arriba</small>','Toca <b>Agregar a pantalla de inicio</b><small>Desliza un poco si no lo ves</small>','Toca <b>Agregar</b> y abre Fi.OS<small>Desde el nuevo ícono, no desde Safari</small>']));
 for(let i=0;i<4;i++){await S.page.evaluate(i=>cardOn(i),i);await S.wait(1700)}
 await S.wait(500);await S.page.evaluate(()=>cards(null));await S.T('IMPORTANTE','Usa la app desde su <b>ícono</b>','Lo que hagas en Safari no pasa a la app');await S.wait(2600);await S.stop()}
/* 3. ENTRAR CON ID */
if(want('id')||want('bienvenida')||want('perfil')||want('gastos')||want('fia')||want('misiones')){await fresh(true);
 if(want('id')){await S.T('PASO 3','Entra con tu <b>ID de fundador</b>','Lo recibes cuando aprobamos tu solicitud');await S.rec('04-entrar-id');await S.wait(1500);
  await S.scroll(400,1000);await gatePass(false);await S.wait(800);await S.stop()} else await gatePass(true)}
/* 4. BIENVENIDA */
if(want('bienvenida')||want('perfil')||want('gastos')||want('fia')||want('misiones')){
 if(want('bienvenida')){await S.T('¿QUÉ ES FI.OS?','Tu dinero y tus metas, <b>en un solo lugar</b>','');await S.rec('01-que-es-fios');await S.wait(2200);
  for(let k=1;k<4;k++){await S.tap(`.dts i:nth-child(${k+1})`,2300)}await S.stop()}
/* 5. CONFIGURAR PERFIL */
 const P=want('perfil');if(P){await S.T('PASO 4','Configura tu <b>perfil</b>','Usa cifras realistas, pero no datos del banco');await S.rec('05-configurar')}
 const d=P?1:0.15;
 await S.tap('text=Registrarme',900*d+100);await S.tap('text=Cuenta Personal',900*d+100);
 if(P)await S.sub('Elige tu moneda');await S.tap('text=DOP',500*d+100);await S.tap('button.btn >> text=Continuar',900*d+100);
 if(P)await S.sub('Tus ingresos netos del mes');await S.type('#inc0','45000',P?110:5);await S.tap('button.btn >> text=Continuar',900*d+100);
 if(P)await S.sub('Tus deudas, si tienes');await S.type('#debt','15000',P?110:5);await S.tap('button.btn >> text=Continuar',900*d+100);
 if(P)await S.sub('Tu fondo de emergencia');await S.loc('#ess').evaluate(e=>{e.value=''});await S.type('#ess','25000',P?110:5);await S.tap('text=6 Meses',900*d+100);await S.tap('text=Comenzar a usar Fi.OS',900*d+100);
 if(P)await S.sub('Crea tu usuario y contraseña');await S.type('#us','ana',P?90:5);await S.type('#em','ana@correo.com',P?40:5);await S.type('#pw','Fundadora2026!',P?50:5);await S.tap('#pw ~ button.btn, button.btn >> nth=0',900*d+100);
 await S.tap('text=Completar registro',1600*d+200);
 if(P){await S.sub('¡Listo! Este es tu resumen');await S.scroll(500,1800);await S.scroll(-500,1200);await S.stop()}}
/* 6. GASTOS FIJOS */
if(want('gastos')){await S.js(()=>{S.ef=32000;save();V='home';HS=[];render()});await S.T('PASO 5','Anota tus <b>gastos fijos</b>','Mensuales o quincenales');await S.rec('06-gastos-fijos');await S.wait(1200);
 await S.tap('#nav button:nth-child(2)',1300);await S.tap('text=Efectivo',1400);await S.scroll(500,1000);
 await S.tap('text=+ Añadir gasto fijo',1000);await S.type('#dn','Alquiler',80);await S.type('#a','18000',100);await S.type('#ddy','30',120);await S.tap('button.btn >> text=Confirmar',1500);
 await S.sub('¿Te cobran dos veces al mes? Elige <b>Quincenal</b>');
 await S.tap('text=+ Añadir gasto fijo',1000);await S.type('#dn','Préstamo carro',70);await sel('#dfq','q');await S.type('#a','6500',100);await sel('#dq1','15');await sel('#dq2','30');await S.tap('button.btn >> text=Confirmar',1500);
 await S.sub('Marca cada cobro cuando lo pagues');await S.show('text=Préstamo carro');await S.wait(1400);
 await S.sub('Y mira el mes o solo la quincena');await S.tap('text=Quincena actual',1600);await S.tap('button >> text=/^Mes$/',1500);await S.stop()}
/* 7. FIA */
if(want('fia')){globalThis.FIA_REPLY=()=>({reply:'¡Claro, Ana! Tus gastos fijos ya se llevan cerca del 69% de tus ingresos. Te sugiero empezar con 2,000 al mes para tu fondo de emergencia y revisar si puedes bajar algún servicio. ¿Te preparo ese aporte mensual?',expression:'happy',actions:[]});
 await S.T('PASO 6','Pregúntale a <b>Fia</b>','Tu asistente con inteligencia artificial');await S.js(()=>{V='home';HS=[];render()});await S.rec('07-fia');await S.wait(1200);
 await S.tap('#nav button:nth-child(4)',1200);await S.tap('text=Fia',1600);await S.type('#qi','¿Cómo puedo ahorrar más este mes?',45);await S.tap('button.snd',7500);
 await S.sub('Fia nunca mueve tu dinero sin que tú lo autorices');await S.wait(2500);await S.stop()}
/* 8. MISIONES + REPORTAR */
if(want('misiones')){await S.T('PASO 7','Cumple tus <b>misiones</b>','Y cuéntanos lo que veas');await S.js(()=>{V='home';HS=[];render()});await S.rec('08-misiones-reportes');await S.wait(1000);
 await S.tap('#nav button:nth-child(4)',1200);await S.tap('text=Misiones',1600);await S.scroll(450,1600);await S.scroll(-450,900);
 await S.sub('¿Algo falló o no se entiende? Usa este botón');await S.tap('#bugb',1400);await sel('#bgt','confusion');await S.type('#bgc','No entendí cómo marcar un gasto como pagado',35);await S.tap('text=Enviar reporte',1800);await S.stop()}
}catch(e){console.log('ERR',e.message.split('\n')[0]);await dbg('err')}
await S.close();
