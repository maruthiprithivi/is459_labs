/* Shared by every page: storage, laptop switch, copy, progress, notes, search and canvas stages.
   Storage lives in this browser only. Keys: is459-os, is459-steps ({"7":[1,2]}), is459-notes ({"7":{"1":"text"}}),
   is459-plan (["1.1"]) and, written by the exercises, is459-play-hdfs and is459-play-kafka. */
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],still=matchMedia('(prefers-reduced-motion:reduce)').matches;
const store={get(k,d){try{return JSON.parse(localStorage.getItem('is459-'+k))??d}catch{return d}},set(k,v){try{localStorage.setItem('is459-'+k,JSON.stringify(v))}catch{}}};
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),ease=t=>1-Math.pow(1-clamp(t,0,1),4),nf=n=>Math.round(n).toLocaleString('en-US');

/* Canvas: sized to its box, drawn only while on screen. Set `held` on a stage that only changes when told to. */
const stages=[];
function stage(el,draw){const s={el,draw,on:false,held:false,w:0,h:0,ctx:el.getContext('2d')};
  s.paint=()=>{if(!s.w)return;s.ctx.setTransform(s.d,0,0,s.d,0,0);s.ctx.clearRect(0,0,s.w,s.h);draw(s.ctx,s.w,s.h,performance.now()/1000)};
  new ResizeObserver(()=>{s.d=Math.min(2,devicePixelRatio||1);s.w=el.clientWidth;s.h=el.clientHeight;el.width=s.w*s.d;el.height=s.h*s.d;s.paint()}).observe(el);
  new IntersectionObserver(e=>{s.on=e[0].isIntersecting}).observe(el);stages.push(s);return s}
const FONT='"DM Sans",Arial,sans-serif';
function box(c,x,y,w,h,r){c.beginPath();c.roundRect(x,y,w,h,r)}
function text(c,s,x,y,size=15,col='#fff',weight=600,al='left'){c.font=`${weight} ${size}px ${FONT}`;c.fillStyle=col;c.textAlign=al;c.textBaseline='alphabetic';c.fillText(s,x,y)}

/* Laptop switch. Both commands are in the page; html[data-os] shows one of them. */
function setOS(o){document.documentElement.dataset.os=o;store.set('os',o);$$('[data-set-os]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.setOs===o))}
$$('[data-set-os]').forEach(b=>{b.onclick=()=>setOS(b.dataset.setOs)});
setOS(document.documentElement.dataset.os||'mac');
$$('.copy').forEach(b=>{b.onclick=async()=>{
  const c=[...b.parentNode.querySelectorAll('code')].find(x=>x.offsetParent);
  try{await navigator.clipboard.writeText(c.textContent);b.textContent='Copied'}catch{b.textContent='Select it'}
  setTimeout(()=>{b.textContent='Copy'},1600)}});

/* Progress: a week is done when its in-class steps are finished. Homework steps are extra. */
let steps=store.get('steps',{});
if(Array.isArray(steps)||!steps)steps={};
const isDone=(w,n)=>(steps[w]||[]).includes(n);
function drawProgress(){
  $$('[data-step]').forEach(b=>{const [w,n]=b.dataset.step.split('-').map(Number),d=isDone(w,n);b.textContent=d?'Finished. Undo':'Mark as finished';b.classList.toggle('main',!d)});
  $$('[data-prog]').forEach(p=>{const w=+p.dataset.prog,all=JSON.parse(p.dataset.all),n=all.filter(x=>isDone(w,x)).length;
    p.innerHTML=`<span>${n} of ${all.length} finished</span>`+all.map(x=>`<i class="${isDone(w,x)?'on':''}"></i>`).join('')});
  $$('[data-week]').forEach(a=>{const need=JSON.parse(a.dataset.need),n=need.filter(x=>isDone(+a.dataset.week,x)).length;
    a.classList.toggle('done',n===need.length);const s=a.querySelector('.state');if(s)s.textContent=n===need.length?'Finished':n?`${n} of ${need.length} steps`:''});
  $$('.lane').forEach(l=>{const cells=[...l.querySelectorAll('.cells>*')],r=l.querySelector('.reader svg');if(!r)return;
    let at=-1;cells.forEach((c,i)=>{if(c.classList.contains('done'))at=i});
    r.style.left=at<0?'0':`calc(${(at+.5)*100/cells.length}% - 10px)`})}
$$('[data-step]').forEach(b=>{b.onclick=()=>{const [w,n]=b.dataset.step.split('-').map(Number),l=steps[w]||[];
  steps[w]=l.includes(n)?l.filter(x=>x!==n):[...l,n].sort();store.set('steps',steps);drawProgress()}});
drawProgress();
$$('.cells [data-play]').forEach(a=>{const n=store.get('play-'+a.dataset.play,{})?.done?.length||0,all=+a.dataset.steps;a.classList.toggle('done',n>=all);a.querySelector('.state').textContent=n>=all?'Finished':n?`${n} of ${all} steps`:''});

/* Study plan */
const plan=new Set(store.get('plan',[])||[]);
function drawPlan(){$$('[data-plan]').forEach(b=>{const d=plan.has(b.dataset.plan);b.textContent=d?'Finished. Undo':'Mark as finished';b.classList.toggle('main',!d);b.setAttribute('aria-pressed',d)});
  $$('[data-plan-all]').forEach(p=>{const all=$$('[data-plan]');p.innerHTML=`<span>${all.filter(b=>plan.has(b.dataset.plan)).length} of ${all.length} finished</span>`+all.map(b=>`<i class="${plan.has(b.dataset.plan)?'on':''}"></i>`).join('')})}
$$('[data-plan]').forEach(b=>{b.onclick=()=>{const k=b.dataset.plan;plan.has(k)?plan.delete(k):plan.add(k);store.set('plan',[...plan]);drawPlan()}});drawPlan();

/* Answers to the discussion questions: kept in this browser, copied as text */
const notes=store.get('notes',{})||{};
$$('textarea[data-note]').forEach(t=>{const [w,q]=t.dataset.note.split('-');t.value=notes[w]?.[q]||'';
  t.oninput=()=>{(notes[w]??={})[q]=t.value;store.set('notes',notes)}});
$$('[data-copy-notes]').forEach(b=>{const label=b.textContent;b.onclick=async()=>{
  const all=$$('textarea[data-note]').map((t,i)=>`${i+1}. ${t.value.trim()||'(no answer yet)'}`).join('\n\n');
  try{await navigator.clipboard.writeText(`${document.title}\n\n${all}`);b.textContent='Copied'}catch{b.textContent='Your browser blocked the copy'}
  setTimeout(()=>{b.textContent=label},1800)}});

/* Fix a problem: type part of the error */
const find=$('#find');
if(find){const items=$$('.fixes details'),msg=$('#found');
  find.oninput=()=>{const q=find.value.toLowerCase().split(/\s+/).filter(Boolean);let n=0;
    items.forEach(d=>{const hit=q.every(w=>d.textContent.toLowerCase().includes(w));d.hidden=!hit;d.open=false;if(hit)n++});
    $$('.fixes section').forEach(s=>{s.hidden=![...s.querySelectorAll('details')].some(d=>!d.hidden)});
    if(q.length&&n===1)items.find(d=>!d.hidden).open=true;
    msg.textContent=!q.length?'':n?`${n} ${n===1?'fix':'fixes'} found`:'Nothing matches. Try one word from the error, or run the doctor and post its report in the course Slack.'}}
function openTarget(){const e=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));if(e?.tagName==='DETAILS'){e.open=true;e.scrollIntoView()}}
addEventListener('hashchange',openTarget);openTarget();
$$('.term').forEach(b=>{b.onclick=()=>{const d=document.getElementById(b.getAttribute('aria-controls'));d.hidden=!d.hidden;b.setAttribute('aria-expanded',!d.hidden)}});

document.fonts?.ready.then(()=>stages.forEach(s=>s.paint()));
(function tick(){if(!document.hidden&&!still)for(const s of stages)if(s.on&&!s.held)s.paint();requestAnimationFrame(tick)})();
