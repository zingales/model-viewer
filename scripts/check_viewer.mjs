// node check_viewer.mjs viewer.html PICTURE_FOLDER
// Opens the page in Chrome, checks every version still has exactly the triangles of its source file, and tries the controls.
import {spawn} from 'node:child_process';import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import {pathToFileURL} from 'node:url';
const [,,html,out]=process.argv;const web=/^http:/.test(html);if(!out)throw Error('usage: node check_viewer.mjs viewer.html PICTURE_FOLDER');fs.mkdirSync(out,{recursive:true});
const exe=[process.env.CHROME,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/google-chrome','/usr/bin/chromium','/opt/pw-browsers/chromium','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p=>p&&fs.existsSync(p));
if(!exe)throw Error('Chrome not found. Set CHROME to its full path.');
const prof=fs.mkdtempSync(path.join(os.tmpdir(),'viewer-')),ch=spawn(exe,['--headless=new','--remote-debugging-port=0','--user-data-dir='+prof,'--no-first-run','--window-size=1500,900',...(process.platform==='linux'?['--no-sandbox']:[]),'about:blank'],{stdio:['ignore','ignore','pipe']});
const url=await new Promise((r,no)=>{let s='';ch.stderr.on('data',d=>{s+=d;const m=s.match(/ws:\/\/\S+/);if(m)r(m[0])});ch.on('exit',()=>no(Error('Chrome did not start: '+s)))});
const page=(await(await fetch(`http://127.0.0.1:${new URL(url).port}/json`)).json()).find(t=>t.type==='page'),ws=new WebSocket(page.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0,parts0=null,data0='';const wait={},errs=[];
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method==='Network.requestWillBeSent')parts0?.(m.params.request.url);if(m.id)wait[m.id](m);else if(m.method==='Runtime.exceptionThrown')errs.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);else if(m.method==='Runtime.consoleAPICalled'&&m.params.type==='error')errs.push(JSON.stringify(m.params.args.map(a=>a.value??a.description)));else if(m.method==='Network.requestWillBeSent'&&/^https?:/.test(m.params.request.url)&&!(web&&m.params.request.url.startsWith(html)))errs.push('went online: '+m.params.request.url)};
const cdp=(method,params={})=>new Promise(r=>{wait[++id]=r;ws.send(JSON.stringify({id,method,params}))});
const js=async x=>{const r=(await cdp('Runtime.evaluate',{expression:x,awaitPromise:true,returnByValue:true})).result;if(r.exceptionDetails)throw Error(r.exceptionDetails.exception.description);return r.result.value};
const nap=t=>new Promise(r=>setTimeout(r,t)),shot=async n=>{await nap(250);const r=await cdp('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(out,n+'.png'),Buffer.from(r.result.data,'base64'))};
const size=(width,height,mobile=false)=>cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile});
const sum=(n,bit)=>{let a=0,b=0;for(let t=0;t<n;t++){const h=[0,1,2].map(k=>{let x=0x811c9dc5|0;for(let c=0;c<3;c++){x=Math.imul(x^bit(t,k,c),0x9E3779B1);x^=x>>>15}return x});
 for(let k=0;k<3;k++){let e=Math.imul(h[k],0x85EBCA6B)^h[(k+1)%3];e=Math.imul(e^e>>>13,0xC2B2AE35);a=a+(e^e>>>16)|0}let g=Math.imul(h[0],h[1])+Math.imul(h[1],h[2])+Math.imul(h[2],h[0])|0;b=b+(g^g>>>11)|0}return n+':'+(a>>>0)+':'+(b>>>0)};
const click=n=>js(`[...document.querySelectorAll('button')].find(b=>b.textContent===${JSON.stringify(n)}).click()`);
let bad=0;const ok=(n,c,x='')=>{if(!c)bad++;console.log(c?'ok  ':'FAIL',n,x)};
try{await cdp('Runtime.enable');await cdp('Network.enable');await cdp('Page.enable');await size(1500,900);
 const t0=Date.now();await cdp('Page.navigate',{url:web?html:pathToFileURL(path.resolve(html)).href});for(let i=0;i<300&&!await js(`typeof ready!=='undefined'&&!!ready[0]`).catch(()=>0);i++)await nap(200);
 ok('opened',await js('!!ready[0]'),((Date.now()-t0)/1000).toFixed(1)+' s');await shot('1_start');
 ok('loading circle gone once open',await js(`document.querySelectorAll('.ring').length===0`));
 if(web){ // download again at a slow speed and watch the circles; then break the connection and try again
  data0=await js('L.models[0].data');const two=await js('Math.min(2,L.models.length)'),bytes=await js(`L.models.slice(0,${two}).reduce((a,m)=>a+m.size,0)`),net=(offline,s)=>cdp('Network.emulateNetworkConditions',{offline,latency:0,downloadThroughput:s?bytes/s:-1,uploadThroughput:-1}),again=`for(const m of[0,1]){delete ready[m];delete loads[m]}S.sel=L.models.slice(0,2).map((M,m)=>({m,v:M.now}));show();1`;
  await cdp('Network.setCacheDisabled',{cacheDisabled:true});await net(false,6);await js(again);const seen=[];let most=0;
  for(let i=0;i<200&&!await js(`S.sel.every(s=>ready[s.m])`);i++){const r=JSON.parse(await js(`JSON.stringify([...document.querySelectorAll('.ring')].map(e=>[e.getAttribute('aria-label'),+e.getAttribute('aria-valuenow'),e.querySelector('.mb')?.textContent]))`));most=Math.max(most,r.length);const f=r.find(x=>x[1]>0&&/ of /.test(x[2]));if(f){if(!seen.length||seen.at(-1)[1]!==f[1])seen.push(f);if(seen.length===4)await shot('0_loading')}await nap(100)}
  ok('a circle for each model, with total size',most===two&&seen.length>3,seen.slice(0,12).map(x=>x[1]+'% '+x[2]).join(', '));
  await net(true);const n=errs.length;await js('NET.wait=30;1');await js(again);await nap(2500);ok('says so when the connection is lost',await js(`document.querySelectorAll('.ring.err button').length`)===two);await shot('0_lost');errs.length=n;
  await net(false,6);await click('Try again');for(let i=0;i<100&&await js('!held[0]||held[0].filter(Boolean).length<Math.min(3,held[0].length-1)&&!ready[0]');i++)await nap(100);await net(true);await nap(2500);
  if(await js('!ready[0]')){const kept=await js('held[0].filter(Boolean).length'),asked=[];parts0=u=>asked.push(u);await net(false);await click('Try again');for(let i=0;i<200&&!await js('!!ready[0]');i++)await nap(100);parts0=null;const total=await js('Math.ceil(L.models[0].size/L.part)'),mine=asked.filter(u=>u.includes(data0)).length;ok('Try again only fetches missing parts',kept>0&&mine===total-kept,`${kept} kept, ${mine} fetched of ${total}`)}
  await net(false);errs.length=n;await js('show();1');for(let i=0;i<200&&!await js(`S.sel.every(s=>geo(s))`);i++)await nap(200);ok('Try again opens it',await js(`S.sel.every(s=>geo(s))&&!document.querySelector('.ring')`));await cdp('Network.setCacheDisabled',{cacheDisabled:false})}
 // a second copy of the page's own data, one model at a time, so big sets don't fill memory
 await js('window.sum='+sum+';1');const M=JSON.parse(await js('JSON.stringify(L.models.map(m=>[m.name,m.versions.map(v=>v.name),m.sums]))'));let same=0,all=0;
 for(const[m,[name,vs,want]]of M.entries()){const got=await js(`load(${m}).then(o=>{const r=o.map((g,v)=>{const was=!!g.va,x=new Int32Array(g.build().xyz.buffer),r=sum(g.n,(t,k,c)=>x[3*g.I[3*t+k]+c]);if(!was)g.free();return r});if(${m}){delete ready[${m}];delete loads[${m}]}return r})`);
  want.forEach((w,v)=>{all++;if(w===got[v])same++;else ok(`${name}, ${vs[v]}: same triangles as the source file`,false,got[v]+' not '+w)})}
 ok('versions with exactly the triangles of their source file',same===all,`${same} of ${all}`);
 await js(`S.sel=L.models[0].versions.map((_,v)=>({m:0,v})).slice(-4);show()`);await nap(300);
 if(await js('S.sel.length>1')){await click('Show changes');await shot('2_changes');await click('Show changes')}
 if(await js(`S.sel=S.sel.slice(-2);show().then(()=>S.sel.length===2)`)){await click('Slider');await shot('3_slider');await click('Side by side')}
 if(await js(`!!document.querySelector('.opts>button')`)){await js(`document.querySelector('.opts>button').click()`);await nap(1500);ok('compares a set of options',await js('S.sel.length')>1);await shot('3b_options');await js(`document.querySelector('.notesw').click()`);await shot('3c_notes');await js(`[...document.querySelectorAll('.ver small button')].at(-1).click()`);await nap(800);ok('shows a version beside the one it came from',await js('S.sel.length===2&&L.models[S.sel[1].m].versions[S.sel[1].v].p===S.sel[0].v'))}
 const z=await js(`$('spots').querySelectorAll('button')[1].textContent`);await click(z);await shot('4_zoom');await click('Whole');await click('Bottom');await shot('5_bottom');
 await js(`(()=>{const c=$('cut');c.value=500;c.oninput({target:c})})()`);await click('Tilted');await shot('6_cut');await js(`(()=>{const c=$('cut');c.value=0;c.oninput({target:c})})()`);await click('Front');
 const a=await js('[S.yaw,S.span]'),ev=(type,x,y,o={})=>cdp('Input.dispatchMouseEvent',{type,x,y,button:'left',buttons:1,clickCount:1,...o}),drag=async o=>{await ev('mousePressed',900,500,o);await ev('mouseMoved',960,520,o);await ev('mouseReleased',960,520,o)};
 await drag();const b=await js('[S.yaw,S.span]');ok('drag turns',b[0]!==a[0]);await cdp('Input.dispatchMouseEvent',{type:'mouseWheel',x:900,y:500,deltaX:0,deltaY:-300});await nap(200);ok('scroll zooms',await js('S.span')<b[1]);
 const t=await js('S.t.join()');await drag({modifiers:8});ok('shift-drag moves',await js('S.t.join()')!==t);
 const t2=await js('[S.t.join(),S.yaw]');await js(`document.querySelector('[data-t=move]').click()`);await drag();const t3=await js('[S.t.join(),S.yaw]');ok('Move tool moves without turning',t3[0]!==t2[0]&&t3[1]===t2[1]);
 const scroll=async o=>{const a=await js('[S.t.join(),S.span]');await cdp('Input.dispatchMouseEvent',{type:'mouseWheel',x:900,y:500,deltaX:30,deltaY:40,...o});await nap(200);const b=await js('[S.t.join(),S.span]');return[a[0]!==b[0],a[1]!==b[1]]};
 await js(`document.querySelector('[data-w=move]').click()`);let q=await scroll({});ok('two-finger scroll moves, does not zoom',q[0]&&!q[1]);q=await scroll({modifiers:2});ok('pinch zooms',q[1]);await js(`document.querySelector('[data-w=zoom]').click()`);
 if(!web||process.env.TEST_COMMENTS){await js(`S.sel=S.sel.slice(-1);show()`);await click('Front');await click('Whole');await click('Comment');const before=await js('N.length');
  // the middle of a model can be a hole, so look for a spot that is on it
  const at=await js(`(()=>{const r=cv.getBoundingClientRect();for(let i=0;i<400;i++){const p=[r.width*(.4+.2*Math.random()),r.height*(.3+.4*Math.random())],h=pick(p);if(h){const v=h.point.map((c,a)=>c+geo(h.s).off[a]-S.t[a]),R=rot(),x=r.width/2+(R[0]*v[0]+R[1]*v[1]+R[2]*v[2])*r.height/S.span;return[p[0]+r.left,p[1]+r.top,Math.abs(x-p[0])]}}return null})()`);
  ok('finds the surface under the pointer',at&&at[2]<.5,at?at[2].toFixed(3)+' px off':'');await ev('mousePressed',at[0],at[1]);await ev('mouseMoved',at[0]+45,at[1]);await ev('mouseReleased',at[0]+45,at[1]);
  await js(`(()=>{const t=document.querySelector('#notes textarea');t.value='Test <b>comment</b>';t.oninput()})()`);await shot('9_comment');await click('Save');await nap(700);ok('comment saved',await js('N.length')===before+1&&await js('!note'));
  await js('S.yaw=90;draw()');await nap(100);await js(`document.querySelector('.note>button').click()`);await nap(400);ok('comment brings its view back',Math.abs(await js('S.yaw'))<.1);await shot('10_saved');await click('Turn');await js(`notes(false)`)}
 // versions with textures: wait for them, then look for color that the plain gray view never has
 const skins=JSON.parse(await js(`JSON.stringify(L.models.flatMap((M,m)=>Object.keys(M.skins||{}).map(v=>[m,+v,M.name])))`));let worn=0;
 for(const[m,v,name]of skins){await js(`S.mode='side';S.sel=[{m:${m},v:${v}},...(L.models[${m}].now!==${v}?[{m:${m},v:L.models[${m}].now}]:[])];spot=[0,1];show()`);for(let i=0;i<150&&!await js(`!!geo(S.sel[0])?.skin?.on`);i++)await nap(100);
  const dots=await js(`(()=>{paint();const b=new Uint8Array(4*cv.width*cv.height);gl.readPixels(0,0,cv.width,cv.height,gl.RGBA,gl.UNSIGNED_BYTE,b);const c=new Set;let n=0;for(let i=0;i<b.length;i+=4)if(Math.abs(b[i]-42)+Math.abs(b[i+1]-46)+Math.abs(b[i+2]-49)>12){n++;c.add(b[i]>>3<<10|b[i+1]>>3<<5|b[i+2]>>3)}return[n,c.size,gl.getError()]})()`);
  if(dots[0]>200&&dots[1]>60&&!dots[2])worn++;else ok(name+': textures show',false,dots.join(', '));await click('Front');await shot('11_render_'+name.replace(/\W+/g,'_'))}
 if(skins.length)ok('versions with textures show them',worn===skins.length,`${worn} of ${skins.length}`);
 if(skins.length){await js(`S.sel=[{m:0,v:0}];show()`);await nap(300);ok('textures are let go when not shown',await js(`Object.values(ready).flat().filter(g=>g.skin?.on&&!S.sel.some(s=>geo(s)===g)).length===0`))}
 if(M.length>1){await js(`S.sel=L.models.slice(0,4).map((M,m)=>({m,v:M.now}));spot=[0,1];show()`);await click('Front');await shot('7_models')}
 await size(390,844,true);await nap(300);await shot('8_phone');ok('no errors, nothing fetched online',!errs.length,errs.join('\n'));
}finally{const gone=new Promise(r=>ch.exitCode===null?ch.on('exit',r):r());cdp('Browser.close');await Promise.race([gone,nap(5000)]);if(ch.exitCode===null)ch.kill();await nap(500);try{fs.rmSync(prof,{recursive:true,force:true})}catch{}}
console.log(bad?bad+' FAILED':'all passed');process.exit(bad?1:0);
