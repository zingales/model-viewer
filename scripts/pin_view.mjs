// node pin_view.mjs URL want.json got.json picture.jpg
// For comments.py: opens the live page unseen, puts a pin on the surface, faces it, looks whether anything is in front of it, and takes the picture.
import {spawn} from 'node:child_process';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';
const [,,url,want,got,out]=process.argv;if(!out)throw Error('usage: node pin_view.mjs URL want.json got.json picture.jpg');
const exe=[process.env.CHROME,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/google-chrome','/usr/bin/chromium','/opt/pw-browsers/chromium','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p=>p&&fs.existsSync(p));
if(!exe)throw Error('Chrome not found. Set CHROME to its full path.');
const prof=fs.mkdtempSync(path.join(os.tmpdir(),'viewer-')),ch=spawn(exe,['--headless=new','--remote-debugging-port=0','--user-data-dir='+prof,'--no-first-run','--window-size=1400,900',...(process.platform==='linux'?['--no-sandbox']:[]),'about:blank'],{stdio:['ignore','ignore','pipe']});
const addr=await new Promise((r,no)=>{let s='';ch.stderr.on('data',d=>{s+=d;const m=s.match(/ws:\/\/\S+/);if(m)r(m[0])});ch.on('exit',()=>no(Error('Chrome did not start: '+s)))});
const page=(await(await fetch(`http://127.0.0.1:${new URL(addr).port}/json`)).json()).find(t=>t.type==='page'),ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
let id=0;const wait={},nap=t=>new Promise(r=>setTimeout(r,t));ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.id)wait[m.id](m)};
const cdp=(method,params={})=>new Promise(r=>{wait[++id]=r;ws.send(JSON.stringify({id,method,params}))});
const js=async x=>{const r=(await cdp('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true})).result;if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value};
// runs in the page
const aim=async w=>{api=async()=>{};N=[];news();const find=([a,b])=>{const m=L.models.findIndex(M=>M.name===a),v=m<0?-1:L.models[m].versions.findIndex(V=>V.name===b);if(v<0)throw Error(`${a}, ${b} is not on the live page yet. Run serve.py start first.`);return{m,v}};
 S.sel=w.sel.map(find);S.open=S.sel[0].m;await show();if(S.sel.some(s=>!geo(s)))throw Error('a model did not open');
 const s=find([w.pin.model,w.first]);if(!ready[s.m]?.[s.v])throw Error('a model did not open');const g=ready[s.m][s.v].build(),X=g.xyz,I=g.I,P=w.at,sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],at=i=>[X[3*i],X[3*i+1],X[3*i+2]];
 const near=(a,b,c)=>{const ab=sub(b,a),ac=sub(c,a),ap=sub(P,a),d1=dot(ab,ap),d2=dot(ac,ap);if(d1<=0&&d2<=0)return a;const bp=sub(P,b),d3=dot(ab,bp),d4=dot(ac,bp);if(d3>=0&&d4<=d3)return b;const mix=(p,q,t)=>p.map((x,i)=>x+(q[i]-x)*t),vc=d1*d4-d3*d2;if(vc<=0&&d1>=0&&d3<=0)return mix(a,b,d1/(d1-d3)||0);
  const cp=sub(P,c),d5=dot(ab,cp),d6=dot(ac,cp);if(d6>=0&&d5<=d6)return c;const vb=d5*d2-d1*d6;if(vb<=0&&d2>=0&&d6<=0)return mix(a,c,d2/(d2-d6)||0);const va=d3*d6-d5*d4;if(va<=0&&d4-d3>=0&&d5-d6>=0)return mix(b,c,(d4-d3)/((d4-d3)+(d5-d6))||0);const k=1/(va+vb+vc);return a.map((x,i)=>x+ab[i]*vb*k+ac[i]*vc*k)};
 let best=Infinity,q=null,n=null;for(let t=0;t<I.length;t+=3){const a=at(I[t]);let far=0;const b=at(I[t+1]),c=at(I[t+2]);for(let k=0;k<3;k++){const lo=Math.min(a[k],b[k],c[k])-P[k],hi=P[k]-Math.max(a[k],b[k],c[k]),o=Math.max(lo,hi,0);far+=o*o}if(far>=best)continue;const p=near(a,b,c),d=sub(p,P),e=dot(d,d),m=cross(sub(b,a),sub(c,a));if(e<best&&dot(m,m)>0&&p.every(Number.isFinite)){best=e;q=p;n=m}}
 if(!q)throw Error('no surface found');const unit=v=>{const l=Math.hypot(...v)||1;return v.map(x=>x/l)};n=unit(n);
 const show_=w.show||Math.max(...g.hi.map((h,a)=>h-g.lo[a]))*.12,r=w.circle||show_*.14,sum=[0,0,0];
 /* face the area, not one tiny triangle of it */
 for(let t=0;t<I.length;t+=3){const a=at(I[t]);if(Math.abs(a[0]-q[0])>r||Math.abs(a[1]-q[1])>r||Math.abs(a[2]-q[2])>r||Math.hypot(...sub(a,q))>r)continue;const m=cross(sub(at(I[t+1]),a),sub(at(I[t+2]),a));if(dot(m,n)>0)for(let k=0;k<3;k++)sum[k]+=m[k]}
 const f=Math.hypot(...sum)>0?unit(sum):n,[yaw,pitch]=w.dir||[Math.atan2(-f[0],f[2])*180/Math.PI,Math.max(-89.9,Math.min(89.9,Math.atan2(f[1],Math.hypot(f[0],f[2]))*180/Math.PI))];
 const pin={...w.pin,id:w.id,status:'open',published:'x',point:q,normal:f,radius:r,view:{sel:w.sel,yaw,pitch,roll:0,span:show_,show:show_,t:q.map((x,a)=>x+g.off[a]),mode:'side',cut:w.cut}};
 N=[pin];if(!await go(pin,false))throw Error('the view did not open');$('newpin').hidden=true;for(let i=0;i<200&&S.sel.some(s=>geo(s).skin&&!geo(s).skin.on);i++)await new Promise(r=>setTimeout(r,50));settle(pin);paint();
 const covered=[],R=rot(),depth=(p,o)=>[0,1,2].reduce((a,k)=>a+R[6+k]*(p[k]+o[k]),0);
 S.sel.forEach((s,i)=>{if(!strength(pin,s))return;const G=geo(s),p=panes()[i],d=q.map((x,a)=>x+G.off[a]-S.t[a]),v=[0,1].map(j=>R[3*j]*d[0]+R[3*j+1]*d[1]+R[3*j+2]*d[2]),h=pick([p.x+p.w/2+v[0]*p.h/S.span,p.y+p.h/2-v[1]*p.h/S.span]),name=L.models[s.m].versions[s.v].name;
  if(!h)covered.push(name+' (nothing is there, or it is cut away)');
  /* on its own version the point lies exactly on the surface, so anything else at that spot is in front, however thin the part */
  else if(depth(h.normal,[0,0,0])<=0||depth(f,[0,0,0])<=0||Math.abs(depth(h.point,G.off)-depth(q,G.off))>(s.v===find([w.pin.model,w.first]).v?big()*1e-3:r*.35))covered.push(name)});
 viewed=null;return{point:q,normal:f,radius:r,view:{...pin.view,t:[...S.t]},moved:Math.sqrt(best),covered}};
let code=0;try{await cdp('Page.enable');await cdp('Emulation.setDeviceMetricsOverride',{width:1400,height:900,deviceScaleFactor:2,mobile:false});await cdp('Page.navigate',{url});
 for(let i=0;i<150&&!await js(`typeof ready!=='undefined'&&typeof settle==='function'&&!!document.querySelector('.model')`).catch(()=>0);i++)await nap(100);
 const r=await js(`(${aim})(${fs.readFileSync(want,'utf8')})`);fs.writeFileSync(got,JSON.stringify(r));await nap(300);
 const b=await js(`(()=>{const r=$('stage').getBoundingClientRect();return[r.x,r.y,r.width,r.height]})()`),p=await cdp('Page.captureScreenshot',{format:'jpeg',quality:86,clip:{x:b[0],y:b[1],width:b[2],height:b[3],scale:.8}});fs.writeFileSync(out,Buffer.from(p.result.data,'base64'));
}catch(e){console.error(e.message);code=1}
finally{const end=new Promise(r=>ch.exitCode===null?ch.on('exit',r):r());cdp('Browser.close');await Promise.race([end,nap(5000)]);if(ch.exitCode===null)ch.kill();await nap(300);try{fs.rmSync(prof,{recursive:true,force:true})}catch{}}
process.exit(code);
