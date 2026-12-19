import {createRequire} from 'module';const {chromium}=createRequire(import.meta.url)('playwright');
import http from 'http';import fs from 'fs';import path from 'path';import {execSync} from 'child_process';
const ROOT='/home/user/fios',HERE=path.dirname(new URL(import.meta.url).pathname);
const UA='Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
export async function setup(){
 const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);let f=u.startsWith('/__/')?path.join(HERE,u.slice(4)):path.join(ROOT,u);if(f.endsWith('/'))f+='index.html';
  fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':f.endsWith('.html')?'text/html; charset=utf-8':f.endsWith('.png')?'image/png':f.endsWith('.json')||f.endsWith('.webmanifest')?'application/json':'application/octet-stream'});r.end(d)})}).listen(8790);
 const b=await chromium.launch();
 const ctx=await b.newContext({viewport:{width:540,height:960},deviceScaleFactor:2,userAgent:UA,locale:'es-DO',timezoneId:'America/Santo_Domingo'});
 await ctx.addInitScript(()=>{if(window!==window.top){try{Object.defineProperty(navigator,'standalone',{get:()=>!!window.top.__SA})}catch(e){}}});
 await ctx.route('**/fios.manueljllanos999.workers.dev/**',async r=>{const u=r.request().url();const J=(o,s=200)=>r.fulfill({status:s,contentType:'application/json',body:JSON.stringify(o)});
  if(u.includes('/beta/link'))return J({ok:1,name:'Ana',n:4});if(u.includes('/beta/status'))return J({open:true,spots_left:21});if(u.includes('/beta/'))return J({ok:1});
  const bd=JSON.parse(r.request().postData()||'{}');await new Promise(z=>setTimeout(z,1400));return J(globalThis.FIA_REPLY?globalThis.FIA_REPLY(bd):{reply:'¡Claro!',expression:'happy',actions:[]})});
 const page=await ctx.newPage();page.on('pageerror',e=>console.log('PAGEERR',e.message));
 await page.goto('http://localhost:8790/__/stage.html');
 const S={b,srv,page,ctx};
 S.fr=()=>page.frames().find(f=>f!==page.mainFrame());
 S.wait=ms=>page.waitForTimeout(ms);
 S.load=async(url,sa)=>{await page.evaluate(sa=>{window.__SA=sa},!!sa);await page.evaluate(u=>new Promise(r=>{const f=document.getElementById('fr');f.onload=r;f.src=u}),url);await S.wait(900)};
 S.T=(c,t,s)=>page.evaluate(([c,t,s])=>setT(c,t,s),[c,t,s]);
 S.sub=s=>page.evaluate(s=>setSub(s),s);
 S.loc=sel=>{const f=S.fr();return typeof sel=='string'?f.locator(sel).first():sel(f)};
 S.show=async sel=>{const l=S.loc(sel);await l.evaluate(e=>e.scrollIntoView({block:'center',behavior:'smooth'}));await S.wait(650)};
 S.tap=async(sel,after=750)=>{const l=S.loc(sel);await l.waitFor({state:'attached',timeout:8000});await l.evaluate(e=>{const r=e.getBoundingClientRect();if(r.top<70||r.bottom>780)e.scrollIntoView({block:'center',behavior:'smooth'})});await S.wait(450);
  const p=await l.evaluate(e=>{const r=e.getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]});await page.evaluate(p=>tapAt(p[0],p[1]),p);await S.wait(260);await l.evaluate(e=>{e.focus&&e.focus();e.click()});await S.wait(after)};
 S.type=async(sel,txt,d=65)=>{const l=S.loc(sel);await S.tap(sel,200);for(const ch of txt){await l.evaluate((e,ch)=>{e.value+=ch;e.dispatchEvent(new Event('input',{bubbles:true}))},ch);await S.wait(d)}await l.evaluate(e=>e.dispatchEvent(new Event('change',{bubbles:true})));await S.wait(300)};
 S.js=(fn,a)=>S.fr().evaluate(fn,a);
 S.scroll=async(y,ms=900)=>{await S.js(y=>{(document.scrollingElement||document.body).scrollBy({top:y,behavior:'smooth'})},y);await S.wait(ms)};
 // grabación por CDP screencast
 const cdp=await page.context().newCDPSession(page);let frames=null,dir=null,n=0;
 cdp.on('Page.screencastFrame',async f=>{if(frames){const fn=path.join(dir,String(n++).padStart(5,'0')+'.jpg');fs.writeFileSync(fn,Buffer.from(f.data,'base64'));frames.push([fn,f.metadata.timestamp])}try{await cdp.send('Page.screencastFrameAck',{sessionId:f.sessionId})}catch(e){}});
 S.rec=async name=>{dir=path.join(HERE,'fr_'+name);fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir);frames=[];n=0;S.name=name;await cdp.send('Page.startScreencast',{format:'jpeg',quality:92,maxWidth:1080,maxHeight:1920,everyNthFrame:1});await S.wait(150)};
 S.stop=async()=>{await S.wait(400);await cdp.send('Page.stopScreencast');const fr=frames;frames=null;const end=fr[fr.length-1][1]+0.6;
  const lst=fr.map((x,i)=>`file '${x[0]}'\nduration ${Math.max(0.001,((fr[i+1]?fr[i+1][1]:end)-x[1])).toFixed(4)}`).join('\n')+`\nfile '${fr[fr.length-1][0]}'\n`;fs.writeFileSync(path.join(dir,'list.txt'),lst);
  const out=path.join(HERE,'out',S.name+'.mp4');fs.mkdirSync(path.join(HERE,'out'),{recursive:true});
  execSync(`ffmpeg -y -loglevel error -f concat -safe 0 -i ${dir}/list.txt -vf "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p" -c:v libx264 -preset medium -crf 18 -movflags +faststart ${out}`);
  const dur=execSync(`ffprobe -v error -show_entries format=duration -of csv=p=0 ${out}`).toString().trim();console.log('CLIP',S.name,dur+'s',fr.length+' frames');fs.rmSync(dir,{recursive:true,force:true});return out};
 S.close=async()=>{await b.close();srv.close()};
 return S}
