/* Ejecuta JavaScript en la página abierta en el puerto 9222 y muestra el resultado. */
const l=await (await fetch('http://127.0.0.1:9222/json')).json(),p=l.find(x=>x.type=='page');if(!p)throw new Error('sin página');
const w=new WebSocket(p.webSocketDebuggerUrl);await new Promise((a,b)=>{w.onopen=a;w.onerror=b});
const r=await new Promise(a=>{w.onmessage=e=>{const j=JSON.parse(e.data);if(j.id==1)a(j.result)};w.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:process.argv[2],awaitPromise:true,returnByValue:true}}))});
w.close();if(r.exceptionDetails){console.error(JSON.stringify(r.exceptionDetails));process.exit(1)}console.log(r.result.value);
