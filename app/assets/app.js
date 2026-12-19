'use strict';
const $=id=>document.getElementById(id);
const svgD={
down:'m6 9 6 6 6-6',up:'m6 15 6-6 6 6',plus:'M5 12h14M12 5v14',minus:'M5 12h14',close:'m6 6 12 12M6 18 18 6',
sliders:'M4 6h7m4 0h5M4 12h2m4 0h10M4 18h10m4 0h2M15 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0M10 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0m8 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
list:'M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5',bookmark:'M6 4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17l-6-4.5L6 21Z',slashes:'M10 4 4 20M20 4l-6 16',
locate:'M12 2v4m0 12v4M2 12h4m12 0h4M12 5a7 7 0 1 1-.01 0m.01 7h.01',
text:'M4 6h16M4 12h10M4 18h13',
tree:'M9 3h6v5H9zM12 8v4M5 16v-4h14v4M2 16h6v5H2zM16 16h6v5h-6z',
book:'M12 6C10 4 5 4 2 4v15c4-1 7.5-.5 10 1 3-1.5 6-2 10-1V4c-3 0-7 0-10 2zm0 0v14',
play:'M7 4 20 12 7 20Z',pause:'M6 4h4v16H6zM14 4h4v16h-4z',
prev:'M5 5h1v14H5zM19 5 8 12l11 7Z',next:'M18 5h1v14h-1zM5 5l11 7-11 7Z',
replay:'M4 4v6h6M4 10a8.5 8.5 0 1 1 .6 6',
repeat:'m15 2 4 4-4 4M3 11V9a3 3 0 0 1 3-3h13m-10 16-4-4 4-4m12-1v2a3 3 0 0 1-3 3H5m6-7 1-1v4',
echo:'M3 10v4m4-9v14m5-11v8m5-12v16m4-11v6',
speaker:'M3 9h4l5-4v14l-5-4H3zM15.5 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14',
trash:'M4 6h16M7 6l1 15h8l1-15m-8 0V3h6v3'
};
const svg=n=>'<svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" fill="'+(['prev','next','play','pause'].includes(n)?'currentColor':'none')+'" aria-hidden="true"><path d="'+svgD[n]+'"/></svg>';
function icon(el,n){el.innerHTML=svg(n)}
document.querySelectorAll('i[data-icon]').forEach(el=>icon(el,el.dataset.icon));
document.querySelectorAll('button[title]').forEach(el=>el.setAttribute('aria-label',el.title));
function node(tag,cls,txt){const el=document.createElement(tag);if(cls)el.className=cls;if(txt!=null)el.textContent=txt;return el}
const txt=(id,t)=>$(id).textContent=t,clamp=(v,min,max)=>Math.min(max,Math.max(min,v));
const vp=$('viewport'),paper=$('paper'),audio=$('audio'),synth=window.speechSynthesis,dlg=$('drawer'),dbody=$('drawerBody');
function on(id,fn){$(id).onclick=fn}
function get(k,d){try{return JSON.parse(localStorage.getItem('paper.listen.portable.v1.'+k))??d}catch{return d}}
function set(k,v){try{localStorage.setItem('paper.listen.portable.v1.'+k,JSON.stringify(v))}catch{}}
function toggle(id,on){$(id).classList.toggle('on',on);$(id).setAttribute('aria-pressed',String(on))}
let toastT=0;
function toast(t,long=false){txt('toast',t);clearTimeout(toastT);$('toast').hidden=false;toastT=setTimeout(()=>$('toast').hidden=true,long?5400:2400)}
const prefs={rate:1,loop:false,echo:false,show:true,voice:'',pause:0.45,big:false,stop:false,...get('config',{})};
const enc64=t=>Uint8Array.from(atob(t),c=>c.charCodeAt(0));
const initial=JSON.parse($('edition').textContent);$('edition').remove();
let live=null,doc=null,seq=[],pg=[],index=0,zoom=1,first=0,bookmarks=new Set(),renderToken=0,visiblePage=0,stage=0;
let editionId='',phase='init',mode='',playToken=0,timer,utterance,sourceURL='',loadedIndex=-1,playedAt=0,endAt=0,focusT,stopAtEnd=false;
const noMotion=matchMedia('(prefers-reduced-motion:reduce)').matches;
const fmt=(v)=>Number.isInteger(v)?v.toFixed(1):String(v);
function syncPrefs(){
  set('config',prefs);toggle('slash',prefs.show);toggle('loop',prefs.loop);toggle('echo',prefs.echo);
  txt('rate',fmt(prefs.rate)+'×');paper.classList.toggle('hideDividers',!prefs.show);$('right').style.setProperty('--size',prefs.big?'24px':'');$('right').style.setProperty('--small',prefs.big?'16px':'')
}
function anchor(i){
 const a=seq[i];if(!a)return null;
 return [a.r[0][0],a.r[0][1],a.r[0][2],a.t.toLowerCase().replace(/[^a-z0-9]+/g,'').slice(0,45)]
}
function restoreAnchor(key,fallback){
 if(!key)return fallback;
 const [n,x,y,t]=key;let best=Infinity,pick=fallback;
 for(let i=0;i<seq.length;i++){
  const a=seq[i],r=a.r[0];if(r[0]!==n)continue;
  if(t&&t.length>10&&a.t.toLowerCase().replace(/[^a-z0-9]+/g,'').startsWith(t))return i;
  for(const row of a.r){if(row[0]!==n)continue;
   const d=Math.abs(row[2]-y)+.25*Math.max(0,row[1]-x,x-row[3]);
   if(d<best){best=d;pick=i}
  }
 }
 return pick
}
function save(){if(live&&phase!=='loading'){
 const k='item:'+editionId;set(k,{index,b:[...bookmarks],size:seq.length})
}}
let nlp,lex;
function grammar(){if(!nlp)nlp=window.initGrammar();return nlp}
async function dictionary(){
 if(!lex)lex=(async()=>{const g=enc64($('lexicon').textContent);const stream=new Blob([g]).stream().pipeThrough(new DecompressionStream('gzip'));return await new Response(stream).json()})();
 return await lex
}
function words(t){
 const m=grammar(),doc=m.readDoc(t),tokens=doc.tokens(),p=tokens.out(m.its.pos),a=tokens.out(m.its.lemma);
 return tokens.out().map((w,i)=>({w,p:p[i],l:(a[i]||w).toLowerCase()}))
}
function def(d,x){
 for(let w of [x.l,x.w.toLowerCase(),x.l.replace(/isation/g,'ization').replace(/ise$/,'ize').replace(/our$/,'or')]){
  if(Object.hasOwn(d,w)&&d[w][x.p])return d[w][x.p].slice(0,2)
 }
 return []
}
function autoGrammar(ws){
 const t=ws.map(x=>x.w).join(' ').replace(/ +([.,;!?])/g,'$1');
 const initialModifier=ws[0]?.p==='VERB'&&/(ed|en|ing)$/i.test(ws[0].w)&&['NOUN','PROPN'].includes(ws[1]?.p);
 let v=ws.findIndex((x,i)=>['VERB','AUX'].includes(x.p)&&(!initialModifier||i>0));
 let s=[];
 if(initialModifier)s.push('Try reading “'+ws[0].w+' '+ws[1].w+'” as a noun phrase. What does the opening word tell you about “'+ws[1].w+'”?');
 if(v<0){
  const adv=ws.findIndex((x,i)=>i>0&&x.p==='ADV'&&ws[i+1]?.p==='NOUN'&&ws[i+2]?.p==='DET');
  if(adv>0)s.push('What action follows “'+ws[adv].w+'”? Look for its object after “'+ws[adv+1].w+'”.')
 }
 if(v>=0){
  let end=v;
  while(end<ws.length-1&&['AUX','VERB','ADV','PART'].includes(ws[end+1].p)&&end-v<4)end++;
  const group=ws.slice(v,end+1).map(t=>t.w).join(' ');
  s.push('Look for the verb group “'+group+'”.');
  const prev=ws.slice(0,v).filter(x=>['NOUN','PROPN','PRON'].includes(x.p)).pop();
  if(prev&&v<6)s.push('Check whether “'+prev.w+'” belongs to its subject.');
 }
 const lead=t.match(/^(Although|While|If|When|Whereas|Since|Because|Unless|As|Despite|By)\b/i);
 if(lead)s.push('The opening “'+lead[0]+'” sets up the next clause. Read up to the comma first.');
 else if(/\b(which|who|whose|whom)\b/i.test(t))s.push('Trace the relative clause back to the noun or idea it describes.');
 else if(/\b(may|might|could|can)\b/i.test(t))s.push('The modal verb marks possibility or ability. Consider how strong the claim is.');
 else if(/\b(however|whereas|but|yet)\b/i.test(t))s.push('Identify the two ideas being contrasted.');
 else if(/\b(such as|for example|including)\b/i.test(t))s.push('Separate the examples from the broader claim they illustrate.');
 return s.join(' ')||'This passage may be a heading or a fragment. Use the words below to identify its central idea.'
}
function round(x){return Math.round(x*100)/100}
const mctx=document.createElement('canvas').getContext('2d');
function orderLines(list,W,H){
 // Preserve printed order within columns. Treat full-width lines as separators.
 const left=list.filter(x=>x.x+ x.w<W*.52&&x.x<W*.24),right=list.filter(x=>x.x>W*.47&&x.x+x.w>W*.74);
 if(left.length<6||right.length<6)return list.sort((a,b)=>a.y-b.y||a.x-b.x);
 const wide=list.filter(x=>x.x<W*.33&&x.x+x.w>W*.66).sort((a,b)=>a.y-b.y);
 const other=list.filter(x=>!wide.includes(x)).sort((a,b)=>a.y-b.y);
 let res=[],start=0;
 for(const sep of wide.concat({y:Infinity})){
  let end=start;while(end<other.length&&other[end].y<sep.y)end++;
  const band=other.slice(start,end);res.push(...band.filter(l=>l.x<W*.47),...band.filter(l=>l.x>=W*.47));
  if(sep.y!==Infinity)res.push(sep);start=end
 }return res
}
async function pageWords(page){
 const view=page.getViewport({scale:1}),data=await page.getTextContent(),lines=[];
 let line;
 for(const item of data.items){
  if(!item.str?.trim()||item.width<=0)continue;
  const tr=PDFJS.Util.transform(view.transform,item.transform);
  const h=Math.hypot(tr[2],tr[3]),x=tr[4],y=tr[5],w=item.width;
  if(h<3||Math.abs(tr[1])>Math.abs(tr[0])*.45)continue;
  const style=data.styles[item.fontName]||{};
  const top=y-h*(style.ascent||.87);
  if(!line||Math.abs(line.y-y)>h*.38||x>line.x+line.w+h*2.2||x<line.x+line.w-h*.8){
   line={x,y,w,h,parts:[]};lines.push(line)
  }
  mctx.font='100px '+(style.fontFamily||'serif');
  const unit=w/(mctx.measureText(item.str).width||1);
  for(const m of item.str.matchAll(/\S+/g)){
   const a=x+unit*mctx.measureText(item.str.slice(0,m.index)).width;
   const b=a+unit*mctx.measureText(m[0]).width;
   let last=line.parts.at(-1);
   if(last&&a-last.b<h*.1&&a>=last.a&&!m.index){last.text+=m[0];last.b=b;continue}
   line.parts.push({a,b,top,bottom:top+h*1.04,text:m[0].normalize('NFKC')})
  }
  line.w=x+w-line.x;line.h=Math.max(h,line.h);
 }
 const ordered=orderLines(lines,view.width,view.height);
 for(const l of ordered){l.label=l.parts.map(w=>w.text).join(' ');l.margin=l.y<view.height*.085||l.y>view.height*.92;l.norm=l.label.replace(/\d+/g,'#').trim().toLowerCase()}
 return ordered
}
async function readLocal(pdf,token){
 let pages=[],dup=new Map(),height={};
 for(let i=1;i<=pdf.numPages;i++){
  if(stage!==token)throw Error('cancel');
  txt('state','Reading PDF  '+i+' / '+pdf.numPages);
  const p=await pdf.getPage(i),rows=await pageWords(p);
  for(const l of rows){
   l.pg=i;if(l.margin)dup.set(l.norm,(dup.get(l.norm)||0)+1);
   height[Math.round(l.h)]=(height[Math.round(l.h)]||0)+l.label.length
  }
  pages.push(rows)
 }
 // Remove isolated publication metadata above a clear first-page abstract.
 const abs=pages[0]?.findIndex(l=>/^abstract\s*[:.]?$/i.test(l.label.trim()))??-1;
 if(abs>0&&pages[0].slice(0,abs).reduce((n,l)=>n+l.label.length,0)<1800)pages[0]=pages[0].slice(abs);
 const main=+Object.keys(height).sort((a,b)=>height[b]-height[a])[0]||10;
 let seq=[],t='',boxes=[],prior=null,section='Text',refs=false;
 function finish(){
  t=t.trim().replace(/\u00ad/g,'');
  if(t&&boxes.length&&/[a-zA-ZÀ-ž\u3040-\u9fff]/.test(t))seq.push({t,r:boxes,s:section});
  t='';boxes=[];
 }
 for(const l of pages.flat()){
  if(/^(?:keywords?|key words?|index terms)\b[:. —–]?/i.test(l.label)&&l.pg<3){finish();prior=null;continue}
  if((l.margin&&((dup.get(l.norm)||0)>1||/^(?:page )?\d+(?: of \d+)?$/i.test(l.label)))||l.h<main*.65)continue;
  if(/^(?:\d{1,2}\.?\s*)?(?:references|bibliography|literature cited)\s*$/i.test(l.label.trim())&&seq.length>4){finish();refs=true}
  if(refs)continue;
  if(l.h>main*1.16||/^(introduction|abstract[:.]?|discussion|conclusions?|methods|results|background|limitations|acknowledge?ments|objectives?|summary)$/i.test(l.label)){
   finish();if(l.label.length<70)section=l.label;
   if(l.label.length<55){prior=null;continue}
  }
  if(prior&&(l.y-prior.y>l.h*2.0&&l.pg===prior.pg&&t.length>8||t.length>600))finish();
  for(let i=0;i<l.parts.length;i++){
   const w=l.parts[i];const lw=w.text;
   if(t&&/[.!?。]["'”’)\]]*$/.test(t)&&!/(?:\b(?:Fig|Figs|Prof|Dr|Mr|Mrs|Ms|vs|al|e\.g|i\.e|i|cf|et|No|Sect|Eq|Inc)|\b[A-Z])\.$/i.test(t.replace(/\b[a-z]{1}\.$/,'x.'))&&!/^[a-z]/.test(lw))finish();
   if(t&&i===0&&/[-\u00ad]$/.test(t)&&/^[a-z]/.test(lw))t=t.slice(0,-1);
   else if(t&&!/^[.,?!:;)]/.test(lw))t+=' ';
   t+=lw;
   const last=boxes.at(-1);
   if(last&&last[0]===l.pg&&Math.abs(last[2]-w.top)<l.h*.42&&w.a>=last[1])last[3]=round(w.b);
   else boxes.push([l.pg,round(w.a),round(w.top),round(w.b),round(w.bottom)]);
  }
  prior=l;
 }
 finish();
 return seq;
}
function titleOf(t){return t.replace(/\.pdf$/i,'').replace(/_/g,' ')}
let layoutObserver;
const $page=n=>pg[n-1];
async function load(book,idx){
 const token=++stage;
 silence();phase='loading';showState();txt('title',book.title);$('play').disabled=true;sourceReset();
 let temp;
 try{
  const bytes=typeof book.pdf==='string'?enc64(book.pdf):new Uint8Array(book.pdf.slice(0));
  temp=await PDFJS.getDocument({data:bytes,isEvalSupported:false,disableAutoFetch:true,useSystemFonts:true,stopAtErrors:false,useWasm:false,enableXfa:false,isOffscreenCanvasSupported:false}).promise;
  if(token!==stage)return;
  const sizes=[];
  for(let i=1;i<=temp.numPages;i++){
   const page=await temp.getPage(i),v=page.getViewport({scale:1});
   sizes.push({page,w:v.width,h:v.height,rows:[],serial:0});
  }
  let chunks=book.chunks||await readLocal(temp,token);
  if(token!==stage)return;
  if(!Array.isArray(chunks)||chunks.some(c=>typeof c.t!=='string'||!Array.isArray(c.r)||!c.r.length||c.r.some(r=>r.length!==5||!r.every(Number.isFinite)||!sizes[r[0]-1])))throw Error('Invalid reading data');
  if(doc)doc.destroy().catch(()=>{});
  layoutObserver?.disconnect();pg=sizes;doc=temp;live=book;editionId=book.id;seq=chunks;
  const saved=get('item:'+editionId,{});
  first=seq[0]?.kind==='title'&&seq.length>1?1:0;
  const remap=saved.size!=null&&saved.size!==seq.length;
  index=clamp(idx??(remap?restoreAnchor(saved.start,saved.index):saved.index)??first,0,Math.max(0,seq.length-1));
  bookmarks=new Set((saved.b||[]).map((i,j)=>remap?restoreAnchor(saved.marks?.[j],i):i).filter(i=>seq[i]));
  zoom=1;visiblePage=0;
  document.title=book.title+' · Paper Listen';txt('title',book.title);
  $('pageNumber').max=pg.length;txt('pageTotal',pg.length);$('seek').max=Math.max(0,seq.length-1);
  const frag=document.createDocumentFragment();
  pg.forEach((p,j)=>{
   p.el=node('div','page');p.el.dataset.page=j+1;p.el.style.aspectRatio=p.w+'/'+p.h;
   const c=node('canvas');p.canvas=c;p.el.append(c);
   p.el.setAttribute('aria-label','PDF page '+(j+1));frag.append(p.el);
  });
  seq.forEach((s,i)=>s.r.forEach(([n,x,y,b,bm],j)=>$page(n).rows.push({i,j,x,y,b,bm})));
  paper.replaceChildren(frag);vp.scrollTop=vp.scrollLeft=0;
  layoutObserver=new IntersectionObserver(entries=>{
   entries.forEach(e=>{
    const p=$page(+e.target.dataset.page);
    if(p?.el!==e.target)return;
    p.visible=e.isIntersecting;
    if(p.visible)renderPage(p);else unrender(p);
   })
  },{root:vp,rootMargin:'100% 0px'});
  resize(false);pg.forEach(p=>layoutObserver.observe(p.el));
  phase=seq.length?'paused':'empty';$('play').disabled=!seq.length;
  for(const id of ['loop','again','echo','star','seek','follow','prev','skip'])$(id).disabled=!seq.length;
  if(seq.length){selectSentence(index,false,true);if(index===first&&seq[index].r[0][0]===1&&seq[index].r[0][4]*pg[0].el.clientWidth/pg[0].w<vp.clientHeight*.87)vp.scrollTop=0;}
  else{txt('sentence','No transcript available for this PDF.');txt('syntax','');txt('terms','');txt('pos','');txt('section','PDF');txt('previous','');txt('next','');$('lookup').hidden=true;showState()}
  updatePage();save();return true;
 }catch(err){
  if(token!==stage)return;
  console.error(err);phase=live?'paused':'init';$('play').disabled=!seq.length;showState();txt('title',live?.title||'Paper Listen');toast(err.name==='PasswordException'?'This PDF is password protected.':'Unable to open this paper. Reload the page to try again.',true);return false
 }
}
let sizeTimer=0;
function resize(keep=true){
 if(!pg.length)return;
 const prev=paper.offsetWidth,W=Math.max(245,Math.min(1200,vp.clientWidth-(vp.clientWidth<600?14:38))*zoom);
 const top=vp.scrollTop;
 paper.style.width=W+'px';txt('fit',Math.round(zoom*100)+'%');
 $('in').disabled=zoom>=2.25;$('out').disabled=zoom<=.7;
 if(keep&&prev){vp.scrollTop=top*(W/prev);vp.scrollLeft=Math.max(0,(W-vp.clientWidth)/2)}
 for(const p of pg)if(p.visible)renderPage(p)
}
window.addEventListener('resize',()=>{clearTimeout(sizeTimer);sizeTimer=setTimeout(()=>resize(),100)});
function unrender(p){
 p.serial++;p.task?.cancel();p.canvas.width=0;p.canvas.height=0;p.px=0;
 if(p.layer){p.layer.remove();p.layer=null}
 p.el.querySelector('.atline')?.remove()
}
function renderPage(p){
 const target=Math.round(p.el.clientWidth*Math.min(2.3,window.devicePixelRatio>1?window.devicePixelRatio:1.75));
 if(p.px===target)return;
 p.px=target;p.task?.cancel();
 const serial=++p.serial;
 const view=p.page.getViewport({scale:target/p.w}),canvas=node('canvas');
 canvas.width=Math.ceil(view.width);canvas.height=Math.ceil(view.height);
 p.task=p.page.render({canvasContext:canvas.getContext('2d',{alpha:false}),viewport:view,annotationMode:PDFJS.AnnotationMode.DISABLE});
 p.task.promise.then(()=>{if(p.serial!==serial)return;p.canvas.replaceWith(canvas);p.canvas=canvas;p.task=null}).catch(e=>{if(e.name!=='RenderingCancelledException')console.error(e)});
 if(!p.layer){
  p.layer=node('div','layer');
  for(const row of p.rows){
   const {i,j,x,y,b,bm}=row,h=(bm-y)*.90;
   const r=node('span','hit'+(!j?' start':'')+(i===index?' current':''));
   r.style.cssText='left:'+x*100/p.w+'%;top:'+(y+.04*h)*100/p.h+'%;height:'+h*100/p.h+'%;width:'+Math.max(1,b-x)*100/p.w+'%';
   r.dataset.i=i;p.layer.appendChild(r)
  }
  p.el.appendChild(p.layer)
 }
 marker(p);
}
function marker(p){
 p.el.querySelector('.atline')?.remove();
 if(!seq[index]||!p.layer)return;
 const [n,x,y,b,bm]=seq[index].r[0];if($page(n)!==p)return;
 const el=node('button','atline');el.dataset.i=index;el.title='Play from this sentence';
 const i=node('i');icon(i,'play');el.append(i);el.style.left=Math.max(15,Math.min(x-12,Math.min(...p.rows.map(r=>r.x))-12))/p.w*100+'%';el.style.top=(y+bm)*50/p.h+'%';p.el.appendChild(el)
}
function updatePage(){
 const top=vp.getBoundingClientRect().top+vp.clientHeight*.38;
 let k=pg.findIndex(p=>p.el.getBoundingClientRect().bottom>=top);
 k=k===-1?pg.length:k+1;
 if(document.activeElement!==$('pageNumber'))$('pageNumber').value=k;
 visiblePage=k;$('prevPage').disabled=k<=1;$('nextPage').disabled=k===pg.length;
}
let scheduled=false;vp.onscroll=()=>{if(!scheduled){scheduled=true;requestAnimationFrame(()=>{updatePage();scheduled=false})}};
function toPage(n){
 const p=$page(clamp(Math.floor(n)||1,1,pg.length));if(!p)return;
 vp.scrollTo({top:p.el.offsetTop-10,behavior:noMotion?'instant':'smooth'});
}
function follow(fromStart=false,ins=false){
 const r=seq[index]?.r;if(!r)return;
 const [n,x,y]=r[0],p=$page(n),scale=p.el.clientWidth/p.w;
 const start=p.el.offsetTop+y*scale, end=p.el.offsetTop+r.filter(a=>a[0]===n).at(-1)[4]*scale;
 const h=vp.clientHeight;let top=vp.scrollTop;
 if(start<top+20||end>top+h-38||fromStart)top=Math.max(0,start-h*.28);
 if(ins&&n===1&&index<=first&&end<h-24)top=0;
 let left=vp.scrollLeft;
 if(x*scale<left||x*scale>left+vp.clientWidth*.86)left=Math.max(0,x*scale-vp.clientWidth*.15);
 vp.scrollTo({top,left,behavior:ins||noMotion?'instant':'smooth'});
}
function fillTerm(w,gloss){
 const holder=node('div','term'),button=node('button','word',w);
 const i=node('i');icon(i,'speaker');button.append(i);button.title='Listen to this expression';button.onclick=()=>sayPhrase(w);
 holder.append(button,node('div','sense',gloss));$('terms').append(holder)
}
function strongly(el,t){
 el.replaceChildren();
 for(const part of t.split(/(“[^”]+”)/g))el.append(part.startsWith('“')?node('strong','',part):document.createTextNode(part))
}
function lookupWords(){
 const idx=index,src=seq[idx];if(!src)return;
 $('tokens').replaceChildren();$('meaning').replaceChildren();
 const ws=words(src.t);
 ws.filter(x=>x.p!=='PUNCT').forEach(x=>{
  const el=node('button','token',x.w);el.onclick=async()=>{
   const d=await dictionary();if(index!==idx)return;
   const defs=def(d,x);
   $('tokens').querySelectorAll('.on').forEach(v=>v.classList.remove('on'));el.classList.add('on');
   $('meaning').replaceChildren(node('b','',x.l+'  '),node('small','',x.p.toLowerCase()+' · WordNet'));
   for(const value of defs.length?defs:['No entry in this offline dictionary.'])$('meaning').append(node('p','',value))
   $('right').scrollTop=$('right').scrollHeight;sayPhrase(x.w)
  };
  $('tokens').append(el)
 })
}
$('lookup').ontoggle=()=>{if($('lookup').open)lookupWords()};
function present(prev,animate){
 const a=seq[index];if(!a)return;
 const has=Array.isArray(a.note)&&a.note.length>=3;
 txt('section',a.s||'Reading');txt('pos',(index+1)+' / '+seq.length);
 txt('previous',seq[index-1]?.t||'');txt('next',seq[index+1]?.t||'');
 $('previous').hidden=index===0;$('next').hidden=index===seq.length-1;
 $('sentence').replaceChildren();
 const phr=has?a.note[1]:'',loc=phr?a.t.toLowerCase().indexOf(phr.toLowerCase()):-1;
 if(loc>=0){$('sentence').append(document.createTextNode(a.t.slice(0,loc)),node('mark','',a.t.slice(loc,loc+phr.length)),document.createTextNode(a.t.slice(loc+phr.length)))}
 else if(phr&&/\s(?:A|B|…)\s/.test(phr)){
   const chunks=phr.split(/\s(?:A|B|…)\s/).map(t=>t.replace(/\sB$/,''));
   let start=0;
   for(let chunk of chunks){
    const k=a.t.toLowerCase().indexOf(chunk.toLowerCase(),start);
    if(k<0)continue;
    $('sentence').append(document.createTextNode(a.t.slice(start,k)),node('mark','',a.t.slice(k,k+chunk.length)));start=k+chunk.length
   }
   $('sentence').append(document.createTextNode(a.t.slice(start)))
  }else txt('sentence',a.t);
 $('lookup').hidden=false;$('lookup').open=false;$('terms').replaceChildren();$('right').scrollTop=0;
 if(has){
  strongly($('syntax'),a.note[0]);txt('tag','');
  for(let i=1;i<a.note.length-1;i+=2)fillTerm(a.note[i],a.note[i+1]);
 }else{
  txt('tag','Auto · estimate');txt('syntax','');const pos=index;
  dictionary().then(d=>{
   if(index!==pos||a!==seq[index])return;
   const ws=words(a.t);txt('syntax',autoGrammar(ws));
   const seen=new Set();
   for(const x of ws.filter(x=>x.w.length>=4&&['NOUN','VERB','ADJ','ADV'].includes(x.p)).sort((a,b)=>b.l.length-a.l.length)){
    if(seen.has(x.l))continue;
    const entry=def(d,x)[0];if(!entry)continue;
    seen.add(x.l);fillTerm(x.w,entry);if(seen.size===2)break
   }
   if(!seen.size)txt('terms','Select a word in Explore words for its part of speech.')
  }).catch(()=>txt('syntax','English notes are unavailable for this passage.'))
 }
 if(animate&&!noMotion){
  $('read').getAnimations().forEach(a=>a.cancel());$('read').animate([{transform:'translateY('+(index>prev?32:-32)+'px)',opacity:.38},{transform:'translateY(0px)',opacity:1}],{duration:340,easing:'cubic-bezier(.15,.7,.21,1)'});
  $('explain').animate([{opacity:.2},{opacity:1}],{duration:310})
 }
 toggle('star',bookmarks.has(index));txt('count',bookmarks.size||'');$('prev').disabled=!index;$('skip').disabled=index===seq.length-1;
 $('seek').value=index;$('seek').style.setProperty('--done',index*100/Math.max(1,seq.length-1)+'%');$('seek').setAttribute('aria-valuetext',(index+1)+' / '+seq.length)
}
function selectSentence(i,animated=true,ins=false){
 if(!seq[i])return;
 const prev=index;index=i;
 paper.querySelectorAll('.current').forEach(v=>v.classList.remove('current'));
 paper.querySelectorAll('.hit[data-i="'+index+'"]').forEach(v=>v.classList.add('current'));
 pg.filter(p=>p.layer).forEach(marker);present(prev,animated&&prev!==index);
 save();follow(false,ins);showState()
}
function showState(){
 const work=['playing','gap','echo'].includes(phase);
 document.body.classList.toggle('playing',phase==='playing'||phase==='phrase');icon($('play'),work||phase==='phrase'?'pause':'play');
 $('play').setAttribute('aria-label',work?'Pause':'Play');
 txt('state',({loading:'Loading PDF…',paused:'Pause',playing:'Playing',end:'End of paper',empty:'PDF only',phrase:'Playing phrase',echo:'Repeat aloud',gap:'Playing',init:'Getting ready'})[phase]);
 const clip=seq[index];
 txt('hint',phase==='echo'?'Playback resumes automatically':phase==='loading'?'':work?'Double-click to pause':'Select a sentence or press Space to resume');
 if(phase==='paused'&&index===first&&loadedIndex===-1){txt('state','Select a sentence to play');txt('hint','Double-click to pause · ← → to navigate')}
 if(phase==='playing'&&clip)txt('state',clip.a&&!prefs.voice&&mode!=='tts'?'Playing  ·  Kokoro':'Playing  ·  Device voice')
}
function sourceReset(){
 audio.pause();audio.removeAttribute('src');if(sourceURL)URL.revokeObjectURL(sourceURL);sourceURL='';loadedIndex=-1
}
function silence(){
 playToken++;clearTimeout(timer);clearTimeout(focusT);audio.onended=audio.onerror=null;audio.pause();
 if(utterance){utterance.onend=utterance.onerror=null;utterance=null;synth?.cancel()}
 if(mode==='tts')synth?.cancel();mode=''
}
function pauseReading(){
 if(!seq.length||phase==='loading')return;
 silence();phase='paused';showState()
}
function go(i,resume=false){
 if(!seq[i]||phase==='loading')return;
 let oldPhase=phase;
 silence();const token=playToken;
 const stay=resume&&i===loadedIndex&&oldPhase==='paused'&&audio.currentTime>0&&!audio.ended;
 if(i!==index||!resume)selectSentence(i);else follow();
 const a=seq[i];phase='playing';showState();
 if(a.a&&!prefs.voice){
  mode='mp3';
  if(loadedIndex!==i){
   sourceReset();sourceURL=URL.createObjectURL(new Blob([enc64(a.a)],{type:'audio/mpeg'}));
   audio.src=sourceURL;loadedIndex=i
  }
  if(!stay)audio.currentTime=0;
  audio.playbackRate=prefs.rate;audio.preservesPitch=true;
  audio.onended=()=>finished(token,audio.duration/prefs.rate);
  const fallback=()=>{if(token===playToken&&mode==='mp3'){audio.onerror=null;browserVoice(a.t,token)}};
  audio.onerror=fallback;
  audio.play().then(()=>{
   if(token!==playToken)return;
   if(a.r[0][0]!==a.r.at(-1)[0]){
    const n=a.r[0][0],remaining=a.r.filter(q=>q[0]===n).length/a.r.length;
    focusT=setTimeout(()=>{if(token===playToken)toPage(n+1)},Math.max(0,(audio.duration*remaining-audio.currentTime)*1000/prefs.rate))
   }
  }).catch(e=>{if(token!==playToken)return;if(e.name==='NotAllowedError'){pauseReading();toast('Press Play to start listening.')}else fallback()})
 }else{sourceReset();browserVoice(a.t,token)}
}
function voices(){
 return (synth?.getVoices()||[]).filter(v=>v.localService&&/^en[-_]/i.test(v.lang)).sort((a,b)=>{
 const rank=v=>/Samantha|Ava|Karen|Daniel|Serena|Moira|Zoe|Aria/i.test(v.name)?0:/Albert|Bahh|Ralph|Jester|Boing|Bells|Rocko|Bubbles|Moan|Whisper/i.test(v.name)?4:v.default?1:2;
 return rank(a)-rank(b)})
}
function browserVoice(t,token,phrase=false,tries=0){
 if(token!==playToken)return;
 mode='tts';showState();const available=voices();
 if(synth&&!available.length&&!synth.getVoices().length&&tries<6){timer=setTimeout(()=>browserVoice(t,token,phrase,tries+1),180);return}
 if(!synth||!available.length){
  pauseReading();toast('Install an English voice on your device to hear individual words.',true);return
 }
 const u=new SpeechSynthesisUtterance(t);
 const voice=available.find(v=>v.voiceURI===prefs.voice)||available[0];u.lang=voice?.lang||'en-US';if(voice)u.voice=voice;
 u.rate=prefs.rate;
 u.onstart=()=>{playedAt=performance.now()};
 u.onend=()=>{if(token!==playToken)return;utterance=null;if(phrase){phase='paused';showState()}else finished(token,Math.max(1,(performance.now()-playedAt)/1000))};
 u.onerror=e=>{if(token!==playToken)return;utterance=null;pauseReading();toast('Unable to play. Choose a different voice in Settings.',true)};
 utterance=u;synth.speak(u);
}
function sayPhrase(t){silence();phase='phrase';showState();browserVoice(t,playToken,true)}
function finished(token,duration){
 if(token!==playToken)return;
 if((!prefs.loop&&index===seq.length-1)||prefs.stop){phase=index===seq.length-1?'end':'paused';showState();return}
 phase=prefs.echo?'echo':'gap';showState();
 const time=prefs.echo?Math.max(1.5,duration||5):prefs.pause;
 timer=setTimeout(()=>{if(token===playToken)go(prefs.loop?index:index+1)},time*1000)
}
function togglePlay(){
 if(!seq.length)return;
 if(phase==='paused')go(index,true);
 else if(phase==='end')go(first);
 else pauseReading()
}
on('play',togglePlay);on('again',()=>go(index));on('skip',()=>go(index+1));on('prev',()=>go(index-1));
on('follow',()=>follow(true));on('slash',()=>{prefs.show=!prefs.show;syncPrefs()});
on('loop',()=>{prefs.loop=!prefs.loop;if(prefs.loop)prefs.stop=false;syncPrefs();toast(prefs.loop?'Repeating this sentence':'Continuous playback')});
on('echo',()=>{prefs.echo=!prefs.echo;if(prefs.echo)prefs.stop=false;syncPrefs();toast(prefs.echo?'Playback will pause after each sentence for you to repeat it.':'Shadowing off')});
on('in',()=>{zoom=Math.min(2.25,zoom+.15);resize()});
on('out',()=>{zoom=Math.max(.7,zoom-.15);resize()});on('fit',()=>{zoom=1;resize()});
on('prevPage',()=>toPage(visiblePage-1));on('nextPage',()=>toPage(visiblePage+1));
$('pageNumber').onchange=e=>toPage(+e.target.value);$('pageNumber').onkeydown=e=>{if(e.key==='Enter'){e.target.blur()}};
$('seek').oninput=e=>{pauseReading();selectSentence(+e.target.value,false,true)};
$('seek').onchange=()=>go(index);
on('star',()=>{
 if(!seq[index])return;
 if(bookmarks.has(index)){bookmarks.delete(index);toast('Sentence removed')}else{bookmarks.add(index);toast('Sentence saved')}
 toggle('star',bookmarks.has(index));txt('count',bookmarks.size||'');save()
});
let hovered;
paper.onpointerover=e=>{
 const el=e.target.closest('[data-i]');if(hovered===el?.dataset.i)return;
 paper.querySelectorAll('.hot').forEach(el=>el.classList.remove('hot'));hovered=el?.dataset.i;
 if(hovered!=null)paper.querySelectorAll('.hit[data-i="'+hovered+'"]').forEach(el=>el.classList.add('hot'))
};
paper.onpointerleave=()=>{hovered=null;paper.querySelectorAll('.hot').forEach(el=>el.classList.remove('hot'))};
let clickT,lastClick=-2000,origin,point;
function sentenceHit(el){
 const part=el.closest('[data-i]');if(part)return Number(part.dataset.i);
 if(el.closest('#sentence'))return index;if(el.closest('#previous'))return index-1;if(el.closest('#next'))return index+1;
 return -1
}
document.addEventListener('click',e=>{
 if(dlg.open||!seq.length)return;
 const id=sentenceHit(e.target);
 if(e.detail===0){if(id>=0&&seq[id])go(id);return}
 const quick=performance.now()-lastClick<430&&point&&Math.hypot(e.clientX-point.x,e.clientY-point.y)<7;
 clearTimeout(clickT);
 if(quick&&(e.detail>=2||(id>=0&&origin.hit>=0))){
  e.preventDefault();e.stopPropagation();lastClick=-2000;
  if(origin.playing){pauseReading();if(index!==origin.i)selectSentence(origin.i,false)}
  else go(origin.i);
  return
 }
 lastClick=performance.now();point={x:e.clientX,y:e.clientY};origin={i:index,hit:id,playing:!['paused','end'].includes(phase)};
 if(id>=0&&seq[id]){e.preventDefault();e.stopPropagation();const token=stage;clickT=setTimeout(()=>{if(token===stage&&seq[id])go(id)},265)}
},true);
document.addEventListener('dblclick',e=>{if(!dlg.open)e.preventDefault()},true);
let lastTouch={t:0};
document.addEventListener('touchend',e=>{
 if(dlg.open||!seq.length||e.changedTouches.length!==1)return;
 const p=e.changedTouches[0],t=performance.now();
 if(t-lastTouch.t<310&&Math.hypot(p.clientX-lastTouch.x,p.clientY-lastTouch.y)<20){
  if(e.cancelable)e.preventDefault();clearTimeout(clickT);if(lastTouch.playing)pauseReading();else go(lastTouch.i);lastTouch={t:0};return
 }
 lastTouch={x:p.clientX,y:p.clientY,t,i:index,playing:!['paused','end'].includes(phase)}
},{passive:false});
document.addEventListener('keydown',e=>{
 if(dlg.open||!seq.length||e.ctrlKey||e.altKey||e.metaKey||['INPUT','SELECT','TEXTAREA'].includes(e.target.tagName))return;
 if(e.key==='Enter'&&e.target===$('sentence')){go(index);return}
 const fn=({' ':togglePlay,'ArrowLeft':()=>go(index-1),'ArrowRight':()=>go(index+1),r:()=>go(index),b:()=>$('star').click(),l:()=>$('loop').click(),'/':toc,Escape:pauseReading})[e.key];
 if(fn){e.preventDefault();clearTimeout(clickT);fn()}
});
function drawer(title){
 txt('drawerTitle',title);dbody.replaceChildren();if(!dlg.open)dlg.showModal();dbody.scrollTop=0
}
on('close',()=>dlg.close());dlg.addEventListener('click',e=>{if(e.target===dlg&&e.clientX<dlg.getBoundingClientRect().left)dlg.close()});
function entry(t,desc,cb,active=false,parent=dbody){
 const el=node('button','entry'+(active?' active':''),t);
 if(desc)el.append(node('small','',desc));el.onclick=cb;parent.append(el);return el
}
function para(t){dbody.append(node('p','',t))}
function h3(t){dbody.append(node('h3','',t))}
function opt(t,key,options){
 const label=node('label','row option',t),el=node('select');
 for(const [v,name] of options)el.add(new Option(name,v,false,String(v)===String(prefs[key])));
 el.onchange=()=>{prefs[key]=typeof prefs[key]==='number'?Number(el.value):typeof prefs[key]==='boolean'?el.value==='true':el.value;
 if(key==='stop'&&prefs.stop)prefs.loop=prefs.echo=false;
 if(key==='voice'&&seq.length){pauseReading();sourceReset()}
 syncPrefs()};label.append(el);dbody.append(label)
}
on('settings',()=>{
 drawer('Playback and display');
 opt('Voice','voice',[['',seq[index]?.a?'Kokoro · af_heart':'Device voice'],...voices().map(v=>[v.voiceURI,v.name+' · '+v.lang])]);
 opt('Pause between sentences','pause',[[0,'None'],[.45,'0.45 s'],[1,'1 s'],[2,'2 s'],[4,'4 s']]);
 opt('Playback','stop',[[false,'Continuous playback'],[true,'Stop after each sentence']]);
 opt('Note size','big',[[false,'Default'],[true,'Large']]);
 h3('How to listen');
 para('Select a sentence in the PDF or transcript to hear it. Double-click to pause or restart that sentence.');
 para('Press Space to pause or resume, ← or → to move, R to replay, L to loop, B to save a sentence and / to search.');
 para('Select the waveform to pause after each sentence for speaking practice. Your device reads individual words aloud.');
 h3('About this edition');
 para(live?.info||'Check extracted text and study notes against the original.');
 para('Paper bookmarks, saved sentences and reading positions stay in this browser. Use the bookmark in the top bar to save the whole paper.');
 entry('Open original PDF','',()=>{
  const blob=new Blob([typeof live.pdf==='string'?enc64(live.pdf):live.pdf],{type:'application/pdf'});
  const u=URL.createObjectURL(blob);window.open(u,'_blank','noopener');setTimeout(()=>URL.revokeObjectURL(u),90000)
 });
 entry('Credits and licenses','',()=>{drawer('Credits');const p=node('p','',$('notices').textContent);p.style.whiteSpace='pre-wrap';p.style.overflowWrap='anywhere';dbody.append(p)})
});
on('rate',()=>{
 drawer('Playback speed');
 for(const v of [.6,.7,.8,.9,1,1.1,1.2,1.3,1.5,1.75,2]){
  entry(fmt(v)+'×',v===1?'Default':'',()=>{prefs.rate=v;syncPrefs();audio.playbackRate=v;dlg.close();if(phase==='playing'&&mode==='tts')go(index)},v===prefs.rate)
 }
});
function toc(){
 drawer('Contents and search');
 const input=node('input');input.type='search';input.placeholder='Search this paper';input.setAttribute('aria-label','Search this paper');
 const list=node('div');dbody.append(input,list);
 function fill(){
  list.replaceChildren();const q=input.value.toLowerCase().trim();
  let last='',page=0;
  for(const [i,a] of seq.entries()){
   const p=a.r[0][0];
   if(q){if(!a.t.toLowerCase().includes(q))continue}
   else if(a.note?last===a.s:p===page)continue;
   last=a.s;page=p;
   entry(q?a.t:(a.note?a.s:a.t.slice(0,80)+'…'),'p. '+p+'   ·   '+(i+1)+' / '+seq.length,()=>{dlg.close();pauseReading();selectSentence(i,true,true)},i===index,list)
  }
  if(!list.childElementCount)list.append(node('p','','No matching sentences.'));
 }
 input.oninput=fill;fill();input.focus()
}
on('sect',toc);on('toc',toc);
on('marks',()=>{
 drawer('Saved sentences');
 if(!bookmarks.size)para('Press B or select the star beside a sentence to save it here.');
 for(const i of [...bookmarks].sort((a,b)=>a-b)){
  const a=seq[i];entry(a.t,'p. '+a.r[0][0]+'   ·   '+(i+1)+' / '+seq.length,()=>{dlg.close();go(i)},i===index)
 }
});

on('books',()=>{pauseReading();location.assign('./index.html')});
window.addEventListener('pagehide',()=>{save();pauseReading()});
syncPrefs();voices();load(initial).catch(()=>txt('hint','Reload this page to try again.'));
