// One visible browser window with tabs. Runs cmd-N.js files from an exchange folder and writes out-N.txt.
// T.name is a tab. It never submits anything itself. Start: node data/forms/tabs.mjs FOLDER
import {chromium} from 'playwright';import {existsSync,readFileSync,writeFileSync} from 'fs';
const D=process.argv[2];const b=await chromium.launch({chromiumSandbox:true,headless:false});const c=await b.newContext({viewport:null});
const T={};const open=async(k,u)=>{T[k]??=await c.newPage();await T[k].goto(u,{waitUntil:'domcontentloaded',timeout:45000});await T[k].waitForTimeout(4000);return T[k]};
const dump=async p=>{let o='';for(const f of p.frames())try{const s=await f.evaluate(()=>{const A=[];const w=r=>{for(const e of r.querySelectorAll('*')){if(e.matches('input:not([type=hidden]),textarea,select,button,[role=combobox],[role=radio],[role=checkbox]'))A.push(e);if(e.shadowRoot)w(e.shadowRoot)}};w(document);
return A.filter(e=>e.getClientRects().length||e.type=='file').map(e=>(e.type||e.getAttribute('role'))+'|'+(e.name||e.id)+'|'+(e.labels?.[0]?.innerText||e.getAttribute('aria-label')||e.innerText||'').replace(/\s+/g,' ').slice(0,230)+' = '+(/checkbox|radio/.test(e.type)?e.checked:e.type=='password'?'':e.type=='file'?[...e.files].map(f=>f.name):e.options?[...e.selectedOptions].map(o=>o.text):String(e.value??'').slice(0,60))+(e.options?' {'+[...e.options].map(o=>o.text).slice(0,25).join(',')+'}':'')).join('\n')});if(s)o+='['+f.url().slice(0,110)+']\n'+s+'\n'}catch{}return o};
const text=async p=>(await p.evaluate(()=>document.body.innerText)).replace(/\s+/g,' ');
const AF=Object.getPrototypeOf(async()=>{}).constructor;
for(let n=1;b.isConnected();){const f=`${D}/cmd-${n}.js`;if(!existsSync(f)){await new Promise(r=>setTimeout(r,400));continue}
 let o;try{o=await new AF('T','open','dump','text','c',readFileSync(f,'utf8'))(T,open,dump,text,c)}catch(e){o='ERR '+String(e).slice(0,900)}
 writeFileSync(`${D}/out-${n}.txt`,String(o));n++}
