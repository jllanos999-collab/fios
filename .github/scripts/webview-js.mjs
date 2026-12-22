/* Ejecuta JavaScript en la página de la app (puerto 9222) cuando ya cargó y muestra el resultado. Reintenta solo la conexión. */
const listo="location.href.startsWith('https://localhost')&&!!(window.Capacitor&&Capacitor.Plugins&&Capacitor.Plugins.FiosAlarm&&typeof ptS=='function')";
async function ev(x){const l=await (await fetch('http://127.0.0.1:9222/json',{signal:AbortSignal.timeout(5000)})).json(),p=l.find(x=>x.type=='page');if(!p)throw new Error('sin página');
 const w=new WebSocket(p.webSocketDebuggerUrl);try{return await new Promise((a,b)=>{const t=setTimeout(()=>b(new Error('sin respuesta')),20000),end=f=>v=>{clearTimeout(t);f(v)};w.onerror=end(()=>b(new Error('conexión')));w.onclose=end(()=>b(new Error('conexión cerrada')));
  w.onopen=()=>w.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:x,awaitPromise:true,returnByValue:true}}));w.onmessage=e=>{const j=JSON.parse(e.data);if(j.id==1)end(a)(j.result||{exceptionDetails:j.error})}})}finally{w.onclose=null;w.close()}}
let ok=0,err='';for(let i=0;i<30&&!ok;i++){try{const r=await ev(listo);ok=r.result&&r.result.value===true;err='la página no terminó de cargar'}catch(e){err=e.message}if(!ok)await new Promise(z=>setTimeout(z,2000))}
if(!ok){console.error('no se pudo entrar a la app: '+err);process.exit(1)}
const r=await ev(process.argv[2]);if(r.exceptionDetails){console.error(JSON.stringify(r.exceptionDetails));process.exit(1)}console.log(r.result.value);process.exit(0);
