import {setup} from './lib.mjs';
const S=await setup();
const go=async(name,c,h,p,ms)=>{await S.page.goto('about:blank');await S.rec(name);await S.page.goto('http://localhost:8790/__/card.html?'+new URLSearchParams({c,h,p}));await S.wait(ms);await S.stop()};
await go('00-intro','TUTORIAL · FUNDADORES BETA','Cómo usar <b>Fi.OS</b>','Hola, soy Fia. Te enseño a instalar la app<br>y a sacarle provecho en tu beta.',5200);
await go('09-cierre','¡BIENVENIDO, FUNDADOR!','Tu prueba <b>empieza hoy</b>','Cumple tus misiones, cuéntanos todo<br>y cualquier duda, escríbenos.',5200);
await S.close();
