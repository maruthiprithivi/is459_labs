/* Moving figures. The same squares, one square per event, take a new shape in each chapter.
   A figure is a list of chapters: [title, sentence, seconds, draw]. draw(k) fills k with squares and frames.
   A copy says which square it was copied `from`, and starts there.
   Everything is worked out from the time, so a figure can be paused, scrubbed and tested.
   Squares: k.put(id, x, y, size, look). Looks: 0 event, 1 set aside, 2 lost, 3 not yet or not needed, 4 chosen, 5 event with nobody picked out. */
const EVENTS=168;
/* a fixed shuffle, so one shopper’s 14 white squares spread out until a key gathers them in Kafka’s partition 1 */
const MIX=[...Array(EVENTS).keys()];{let r=459;for(let i=EVENTS-1;i>0;i--){r=(r*48271)%2147483647;const j=r%(i+1);[MIX[i],MIX[j]]=[MIX[j],MIX[i]]}}
const MINE=new Set([57,61,62,68,71,75,79,84,88,91,97,100,103,109]);
const SLOT=[];MIX.forEach((s,id)=>{SLOT[s]=id});                       // which event sits in mixed place s

function kit(W,H){const nar=W<620,g=nar?2:4,k={W,H,nar,g,P:[],B:[],L:[],T:[],R:[]};let order=0;
  k.put=(id,x,y,u,look=0,from)=>{k.P[id]=[x,y,u,look,order++,from]};
  /* a frame with n places in rows of cols; ids fills them in order. room keeps the size of a larger n */
  k.panel=(x,y,w,h,cols,ids,label,o={})=>{const n=o.room||ids.length,rows=Math.ceil(n/cols),u=Math.max(3,Math.min((w-20)/cols-g,(h-40)/rows-g,nar?15:30)),bw=cols*(u+g)-g,bh=rows*(u+g)-g,bx=x+(w-bw)/2,by=y+(h-bh+18)/2,f=[bx-10,by-30,bw+20,bh+40];
    k.B.push([...f,label,o.style||0]);ids.forEach((id,i)=>id>=0&&k.put(id,bx+(i%cols)*(u+g),by+(i/cols|0)*(u+g),u,typeof o.look==='function'?o.look(i,id):o.look||0,o.from&&o.from(id)));return f};
  k.grid=(list,cols=4)=>{const cs=nar?Math.min(2,cols):cols,rs=Math.ceil(list.length/cs);return list.map((p,i)=>k.panel((i%cs)*W/cs,(i/cs|0)*H/rs,W/cs,H/rs,p.cols||(nar?6:7),p.ids,p.label,p))};
  k.arrow=(a,b)=>nar||k.L.push([a[0]+a[2],a[1]+a[3]/2,b[0],a[1]+a[3]/2,1]);
  k.log=(ids,label)=>{const cols=nar?14:28;return k.panel(0,H*.12,W,H*.7,cols,ids,label)};
  return k}
const run=(a,b)=>Array.from({length:b-a},(_,i)=>a+i),mixed=(a,b)=>run(a,b).map(s=>SLOT[s]);
const byTime=(k,look)=>{const c=[49,35,25,18,13,9,7,5,3,2,1,1],{W,H,g,nar}=k,cw=W/12,q=nar?2:4,u=Math.min((cw-6)/q-g,(H-34)/Math.ceil(49/q)-g,28);let s=0;
  c.forEach((n,i)=>{for(let j=0;j<n;j++){k.put(SLOT[s],i*cw+(j%q)*(u+g),H-28-u-(j/q|0)*(u+g),u,look?look(i):0);s++}});
  k.T.push(['00:00',0,H-6],['00:15',3*cw,H-6],['00:30',6*cw,H-6],['00:45',9*cw,H-6]);k.L.push([0,H-23,W,H-23]);return cw};
const lanes=(k,at)=>{const {W,H,nar,g}=k,per=nar?14:28,rows=56/per,lh=H/3,u=Math.min(W/per-g-1,(lh-40)/rows-g,42);
  for(let p=0;p<3;p++){const y=p*lh+22;k.T.push(['Partition '+p,0,y-7]);for(let i=0;i<56;i++)k.put(p*56+i,(i%per)*(u+g),y+(i/per|0)*(u+g),u);
    (at||[]).forEach((f,t)=>k.R.push([Math.round(f[p]*per)*(u+g)-u/2-g,y+rows*(u+g)+(nar?8:12),t?'#a9c2ff':'#fff']))}};
const star=(k,look)=>{const {W,H,nar}=k,dw=nar?W*.29:W*.2,f=k.panel(W*.32,0,W*.36,H*.96,nar?6:12,mixed(0,96),'fact_sales',{look}),d=(x,y,a,l)=>k.panel(x,y,dw,H*.42,nar?4:6,mixed(a,a+24),l,{look:look&&(()=>0)});
  const a=d(0,0,96,nar?'date':'dim_date'),b=d(0,H*.52,120,nar?'customer':'dim_customer'),c=d(W-dw,H*.26,144,nar?'product':'dim_product');
  k.L.push([a[0]+a[2],a[1]+a[3]/2,f[0],a[1]+a[3]/2,1],[b[0]+b[2],b[1]+b[3]/2,f[0],b[1]+b[3]/2,1],[c[0],c[1]+c[3]/2,f[0]+f[2],c[1]+c[3]/2,1])};
const pages=(k,n,refused)=>{const p=k.grid(run(0,6).map(i=>({ids:i<n?mixed(i*28,i*28+28):[],room:28,cols:k.nar?7:4,label:i===refused?(k.nar?'Refused':'Refused: 429'):'Page '+(i+1),style:i===refused?1:i<n?0:2})),6);p.forEach((b,i)=>{if(p[i+1]&&i+1<n)k.arrow(b,p[i+1])})};
const cores=(k,look,counts=[42,42,42,42],style=[0,0,0,0])=>{let s=0;k.grid(counts.map((n,i)=>{const ids=mixed(s,s+n);s+=n;return{ids,room:Math.max(...counts),label:'Core '+(i+1),look,style:style[i]}}))};
/* HDFS: blocks A to D, 14 squares each. Copies 56 to 167 start on top of the block they come from. */
const COPY=[['A','B','C'],['A','B','D'],['A','C','D'],['B','C','D']],AGAIN=[['D',0],['C',1],['A',3]];
const blockIds={};{const seen={};COPY.forEach((m,i)=>m.forEach(b=>{const c=seen[b]=(seen[b]??-1)+1,at='ABCD'.indexOf(b);blockIds[i+b]=run(0,14).map(j=>c*56+at*14+j)}))}
const nodes=(k,down,again)=>k.grid(COPY.map((m,i)=>{const extra=again?AGAIN.findIndex(a=>a[1]===i):-1;return{ids:[...m.flatMap(b=>blockIds[i+b]),...(extra>=0?run(168+extra*14,182+extra*14):[])],from:id=>id<168?id%56:'ABCD'.indexOf(AGAIN[(id-168)/14|0][0])*14+(id-168)%14,room:56,label:i===2&&down?(k.nar?'3, stopped':'Machine 3, stopped'):'Machine '+(i+1),style:i===2&&down?1:0,look:i===2&&down?2:5}}));

const FIGURES={
'week-1':['Shop events arriving in one hour, sorted by time, then only the first fifteen minutes',[
  ['Events arrive','Each square is one event from the sale. White squares are one shopper.',4,k=>k.log(run(0,EVENTS),'Everything, in the order it arrived')],
  ['Sort by time','Each column is five minutes. Most of the sale happens near midnight.',4,k=>{byTime(k)}],
  ['Decide at 00:15','At 00:15 this is all you know. Which products do you restock?',4,k=>{const x=3*byTime(k,i=>i<3?0:3);k.L.push([x-3,0,x-3,k.H-23])}]]],
'week-2':['Pages of prices arriving from an API one at a time, one request refused, then the rest',[
  ['Ask for a page','A public API gives you one page at a time.',3.5,k=>pages(k,1)],
  ['Follow the cursor','Each answer says where the next page starts.',4,k=>pages(k,4)],
  ['Ask too fast','The server refuses with status 429 and tells you how long to wait.',4,k=>pages(k,4,4)],
  ['Wait, then go on','A polite client waits, asks again and gets the rest.',4,k=>pages(k,6)]]],
'week-3':['Messages in a queue, checked, then stored by day with the broken ones set aside',[
  ['A queue fills up','Order messages wait in the queue. Some are broken, late or sent twice.',4,k=>k.log(run(0,EVENTS),'Orders queue')],
  ['Check each one','Good messages go on. Broken ones are set aside, so that someone can look at them.',4,k=>k.grid([{ids:mixed(0,156),cols:k.nar?14:13,label:'Good'},{ids:mixed(156,168),cols:4,room:156,label:'Set aside',style:1,look:1,cols:k.nar?14:13}],2)],
  ['Land by day','Each good message goes to the folder for its day.',4,k=>k.grid([['12 Dec',0,64],['13 Dec',64,120],['14 Dec',120,156],['Set aside',156,168]].map((d,i)=>({ids:mixed(d[1],d[2]),cols:8,room:64,label:d[0],style:+(i===3),look:+(i===3)})))]]],
'week-4':['Raw files becoming a star schema, then a query reading only the days it needs',[
  ['Files land','Orders, customers and products arrive as separate files.',4,k=>k.grid([{ids:mixed(0,120),cols:12,label:'orders, CSV'},{ids:mixed(120,144),cols:12,room:120,label:'customers, JSON'},{ids:mixed(144,168),cols:12,room:120,label:'products, CSV'}],3)],
  ['Build the star','Numbers go in the middle. What explains them goes around the edge.',4.5,k=>star(k)],
  ['Read less','Stored by day, the fact table lets a query skip the days it doesn’t need.',4.5,k=>star(k,i=>i<36?4:3)]]],
'week-5':['One file cut into partitions, planned, run on four cores and written as folders',[
  ['One large file','Too large to read comfortably in one go.',3.5,k=>k.log(run(0,EVENTS),'events.parquet')],
  ['Cut it, on paper','Spark plans one task for each partition. So far nothing has run, and the squares are empty.',4.5,k=>cores(k,3)],
  ['Ask for a result','Now every core works on its share at the same time.',4,k=>cores(k,0)],
  ['Write by time slot','The result is saved in one folder for each ten minutes.',4,k=>k.grid(run(0,6).map(i=>({ids:mixed(i*28,i*28+28),cols:k.nar?7:4,label:`00:${i}0`})),6)]]],
'week-6':['A file cut into blocks, copied to machines, one machine stopping, and its blocks copied again',[
  ['Cut into blocks','HDFS cuts a file into blocks. This drawing uses four.',4,k=>{k.grid('ABCD'.split('').map((b,i)=>({ids:run(i*14,i*14+14),room:28,label:'Block '+b})))}],
  ['Keep three copies','Each block is written to three different machines.',4.5,k=>nodes(k)],
  ['One machine stops','Its copies are gone. Every block still has two others.',4,k=>nodes(k,1)],
  ['Copy again','Machines that still hold a block send it to one that doesn’t.',4.5,k=>nodes(k,1,1)]]],
'week-7':['One log cut into partitions by key, then two teams reading it at their own speed',[
  ['One log','Orders are written once, at the end of a topic.',3.5,k=>k.log(run(0,EVENTS).map(s=>SLOT[s]),'orders')],
  ['Add a key','Events with the same key go to the same partition. The white squares are one shopper.',4.5,k=>lanes(k)],
  ['Two teams read','Each triangle is a team’s place in the log. Nothing is removed when it is read.',4,k=>lanes(k,[[.15,.08,.08],[.38,.3,.22]])],
  ['Each at its own speed','A team commits its place, and starts there again next time.',4,k=>lanes(k,[[.5,.42,.36],[.93,.79,.72]])]]],
'week-8':['Four cores with equal shares, then one with most of the rows, then equal again',[
  ['Equal shares','A Spark job is split into tasks. With equal shares, all cores finish together.',4,k=>cores(k,0)],
  ['One busy key','Rows with the same key go to one task. If one key has most of the rows, three cores wait for the fourth.',5,k=>cores(k,0,[108,20,20,20],[1,0,0,0])],
  ['Split the big share','Cut the large share into smaller tasks, and every core has work again.',4,k=>cores(k,0)]]],

'batch':['A day of events collected in a lake, processed at night and stored in tables',[
  ['Collect all day','Events pile up in the lake. Nobody has an answer yet.',4,k=>k.log(run(0,EVENTS),'Data lake, today')],
  ['Run one job at night','The job reads the whole day at once, on every machine it has.',4,k=>cores(k,0)],
  ['Read it in the morning','Clean tables, ready for questions. They will not change until tonight.',4,k=>k.grid([['Sales by region',0,60],['Sales by product',60,120],['Sales by hour',120,168]].map(d=>({ids:mixed(d[1],d[2]),room:60,cols:10,label:d[0]})),3)]]],
'streaming':['Events grouped into one-minute windows, with one arriving late',[
  ['Events never stop','They are handled one by one, as they arrive.',4,k=>k.log(run(0,140),'Broker')],
  ['Group them in windows','A total needs an end, so the stream is cut into minutes.',4,k=>k.grid(run(0,6).map(i=>({ids:i<5?mixed(i*28,i*28+28).filter(x=>x<140):[],room:28,cols:k.nar?7:4,label:'Minute '+(i+1),style:i<5?0:2})),6)],
  ['Some come late','These belong to minute 2, but arrive in minute 6. Wait, correct the total or drop them: you decide before it happens.',5,k=>k.grid(run(0,6).map(i=>({ids:i<5?mixed(i*28,i*28+28).filter(x=>x<140):run(140,146),room:28,cols:k.nar?7:4,label:i<5?'Minute '+(i+1):'Late',style:i<5?0:1,look:i<5?0:1})),6)]]],
'lambda':['Each event copied to a batch layer and a speed layer, then both answering one question',[
  ['Every event arrives once','The queue takes it and keeps it safe.',3.5,k=>k.log(run(0,84),'Queue')],
  ['Then it goes two ways','The batch layer keeps everything. The speed layer keeps only what is recent.',4.5,k=>k.grid([{ids:run(0,84),cols:12,label:'Batch layer'},{ids:run(168,252),from:id=>id-168,cols:12,label:'Speed layer',look:i=>i<60?3:0}],2)],
  ['One question, two views','The exact view up to last night, plus the fast view since then.',4.5,k=>k.grid([{ids:run(0,60),cols:12,room:84,label:'Exact, until last night'},{ids:run(228,252),cols:12,room:84,label:'Fast, since then',look:4}],2)]]],
'kappa':['A log read into a view, then read again from the start into a new view',[
  ['Keep the log','Every event stays in the log, in order.',3.5,k=>k.log(run(0,84),'Event log')],
  ['Build a view from it','One program reads the log and keeps the answer up to date.',4,k=>k.grid([{ids:run(0,84),cols:12,label:'Event log'},{ids:run(168,252),from:id=>id-168,cols:12,label:'View, version 1'}],2)],
  ['Change the logic','Start version 2 beside it, and read the log again from the first event.',4.5,k=>k.grid([{ids:run(0,84),cols:12,label:'Event log'},{ids:run(168,252),cols:12,label:'Version 1'},{ids:run(252,300),from:id=>id-252,room:84,cols:12,label:'Version 2, catching up'}],3)],
  ['Switch over','When version 2 has caught up, readers move to it and version 1 can go.',4,k=>k.grid([{ids:run(0,84),cols:12,label:'Event log'},{ids:run(168,252),cols:12,label:'Version 1',look:3,style:2},{ids:run(252,336),from:id=>id-252,cols:12,label:'Version 2',look:4}],3)]]],
'star-schema':['Rows of sales with everything repeated, then split into a fact table and three dimensions',[
  ['One wide table','Every sale repeats the customer, the product and the date.',4,k=>k.log(run(0,EVENTS),'Everything in one table')],
  ['Split it','Amounts go in the fact table. The words that explain them go in dimensions.',4.5,k=>star(k)]]],
'snowflake-schema':['A star schema whose dimensions are split into smaller tables',[
  ['Start with a star','One join from the fact table to each dimension.',4,k=>star(k)],
  ['Split the dimensions','Repeated words move out to their own tables. Each is written once, and is one more step away.',5,k=>{const {W,H,nar}=k,w=W*(nar?.24:.16),f=k.panel(W*.36,0,W*.28,H*.96,nar?6:8,mixed(0,96),'fact_sales'),d=(x,y,a,l)=>k.panel(x,y,w,H*.42,nar?3:4,mixed(a,a+12),l);
    const n=nar?['customer','region','product','category','date']:['dim_customer','dim_region','dim_product','dim_category','dim_date'];
    const a=d(nar?0:W*.18,0,96,n[0]),b=nar?d(0,H*.5,108,n[1]):d(0,0,108,n[1]),c=d(nar?W-w:W*.66,0,120,n[2]),e=nar?d(W-w,H*.5,132,n[3]):d(W-w,0,132,n[3]),t=nar?null:k.panel(W*.18,H*.52,w,H*.42,6,mixed(144,168),n[4]);
    if(!nar)k.L.push([b[0]+b[2],b[1]+b[3]/2,a[0],b[1]+b[3]/2,1],[a[0]+a[2],a[1]+a[3]/2,f[0],a[1]+a[3]/2,1],[f[0]+f[2],c[1]+c[3]/2,c[0],c[1]+c[3]/2,1],[c[0]+c[2],c[1]+c[3]/2,e[0],c[1]+c[3]/2,1],[t[0]+t[2],t[1]+t[3]/2,f[0],t[1]+t[3]/2,1])}]]],
'mapreduce':['Lines of a file mapped on three machines, moved by key to four reducers, then added up',[
  ['Split the file','Each machine starts with the part it already holds.',4,k=>k.grid(run(0,3).map(i=>({ids:mixed(i*56,i*56+56),cols:8,label:'Split '+(i+1)})),3)],
  ['Map','Each line becomes a key and a value. The white squares now share a key.',4,k=>k.grid(run(0,3).map(i=>({ids:mixed(i*56,i*56+56),cols:8,label:'Map task '+(i+1),look:(j,id)=>MINE.has(id)?4:0})),3)],
  ['Shuffle','Equal keys travel to the same reducer. This is the step that crosses the network.',4.5,k=>k.grid(run(0,3).map(i=>({ids:run(i*56,i*56+56),cols:8,label:'Reducer '+(i+1)})),3)],
  ['Reduce','Each reducer adds up its keys and writes one short answer.',4,k=>k.grid(run(0,3).map(i=>({ids:run(i*56,i*56+56).filter(x=>x%8===(i===1?4:0)),cols:8,room:56,label:'Output '+(i+1),look:4})),3)]]],
'spark':['Partitions planned, processed on four cores, and regrouped by key',[
  ['Cut into partitions','Each square sits in one partition. One task will handle one partition.',4,k=>cores(k,3)],
  ['Run a stage','Filter and select need only their own partition, so every core works alone.',4,k=>cores(k,0)],
  ['Move between stages','To bring equal keys together, rows change place. The white squares meet on one core.',4.5,k=>{const byKey=[...MINE,...run(0,EVENTS).filter(x=>!MINE.has(x))];k.grid(run(0,4).map(i=>({ids:byKey.slice(i*42,i*42+42),label:'Core '+(i+1)})))}]]]
};

/* Draw one moment: from layout a (or nothing) to layout b, e seconds after the change began */
const FILL=['#8fb0ff','#ff9b80',null,null,'#fff','#8fb0ff'];
function frame(c,b,a,e,t){
  const furniture=(f,al)=>{if(al<=0)return;c.globalAlpha=al;
    for(const q of f.B){box(c,q[0],q[1],q[2],q[3],10);const s=q[5];c.strokeStyle=s===1?'#ffb39c':'rgb(255 255 255/.5)';c.lineWidth=2;c.setLineDash(s?[7,5]:[]);c.stroke();c.setLineDash([]);text(c,q[4],q[0]+10,q[1]+20,14,s===1?'#ffd3c6':'#fff')}
    c.strokeStyle='rgb(255 255 255/.6)';c.lineWidth=2;for(const l of f.L){c.beginPath();c.moveTo(l[0],l[1]);c.lineTo(l[2],l[3]);c.stroke();if(l[4]&&!still){const q=(t*.7+l[1]*.01)%1;c.fillStyle='#fff';box(c,l[0]+(l[2]-l[0])*q-4,l[1]-4,8,8,2);c.fill()}}
    for(const x of f.T)text(c,x[0],x[1],x[2],14);c.globalAlpha=1};
  if(a)furniture(a,1-clamp(e/.25,0,1));furniture(b,clamp((e-(a?.6:0))/.4,0,1));
  const n=Math.max(b.P.length,a?a.P.length:0),fresh=b.P.filter((q,i)=>q&&!(a&&(a.P[i]||a.P[q[5]]))).length;let nth=0;
  for(let i=0;i<n;i++){const p=a&&a.P[i],q=b.P[i];if(!p&&!q)continue;
    let x,y,s,look,al=1;
    if(!q){[x,y,s,look]=p;al=1-clamp(e/.4,0,1)}                                              // it has left
    else{const src=p||(a&&q[5]!==undefined&&a.P[q[5]]);
      if(src){const w=ease((e-(i%29)*.012-(i%EVENTS)*.0016)/.95),far=Math.abs(src[0]-q[0])+Math.abs(src[1]-q[1])>1;   // rearrange, or copy
        x=src[0]+(q[0]-src[0])*w;y=src[1]+(q[1]-src[1])*w-(far?Math.sin(w*Math.PI)*14:0);s=src[2]+(q[2]-src[2])*w;look=w>.6?q[3]:src[3];if(!p)al=clamp(w*6,0,1)}
      else{const w=ease((e-nth++*(1.5/fresh))/.6);x=q[0]+70*(1-w);y=q[1];s=q[2];look=q[3];al=clamp(w*3,0,1)}}             // append
    if(al<=0)continue;c.globalAlpha=al;box(c,x,y,s,s,Math.min(4,s*.22));
    if(look===2||look===3){c.strokeStyle=look===2?'#ffb39c':'rgb(255 255 255/.45)';c.lineWidth=1.5;c.stroke()}else{c.fillStyle=look===0&&MINE.has(i)?'#fff':FILL[look];c.fill()}}
  c.globalAlpha=1;
  b.R.forEach((r,i)=>{const o=a&&a.R[i]||r,w=ease(e/1.6),steps=8,x=o[0]+(r[0]-o[0])*(Math.round(w*steps)/steps),y=r[1];c.globalAlpha=a&&a.R[i]?1:clamp((e-.6)/.4,0,1);c.fillStyle=r[2];c.beginPath();c.moveTo(x,y-10);c.lineTo(x+7,y+2);c.lineTo(x-7,y+2);c.fill();c.globalAlpha=1})}

function layout(chapter,W,H){const k=kit(W,H);chapter[3](k);return k}
/* A figure with Play, a time bar and chapters */
function player(root){const [alt,chapters]=FIGURES[root.dataset.figure],starts=[];let len=0;for(const ch of chapters){starts.push(len);len+=ch[2]}
  const cv=root.querySelector('canvas'),bar=root.querySelector('input'),go=root.querySelector('.go'),say=root.querySelector('.say-now'),clock=root.querySelector('.clock');
  let at=still?len:0,on=false,last=0,seen=-1,cache={};cv.setAttribute('role','img');cv.setAttribute('aria-label',alt);bar.max=len;
  const idx=()=>Math.max(0,starts.findLastIndex(s=>at>=s-1e-6)),mmss=t=>`0:${String(Math.floor(t)).padStart(2,'0')}`;
  const buttons=chapters.map((ch,i)=>{const b=document.createElement('button');b.type='button';b.innerHTML='<small></small>';b.firstChild.textContent=mmss(starts[i]);b.append(ch[0]);b.onclick=()=>{if(still){at=starts[i]+ch[2]-.01;sync();s.paint()}else{at=starts[i];play(true)}};root.querySelector('.chap').append(b);return b});
  root.querySelector('.chap').style.setProperty('--n',chapters.length);
  function sync(){const i=idx();bar.value=at;bar.setAttribute('aria-valuetext',`${chapters[i][0]}, ${mmss(at)} of ${mmss(len)}`);clock.textContent=`${mmss(at)} / ${mmss(len)}`;if(i!==seen){seen=i;say.textContent=chapters[i][1];buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===i))}}
  function play(v){if(v&&at>=len)at=0;on=v;last=performance.now()/1000;go.textContent=v?'Pause':at>=len?'Play again':'Play';sync()}
  const s=stage(cv,(c,W,H,t)=>{if(on){at=Math.min(len,at+Math.min(.1,t-last));last=t;if(at>=len)play(false);else sync()}
    if(cache.W!==W||cache.H!==H)cache={W,H,k:chapters.map(ch=>layout(ch,W,H))};const i=idx();frame(c,cache.k[i],i?cache.k[i-1]:null,still?9:at-starts[i],t)});
  go.onclick=()=>play(!on);bar.oninput=()=>{on&&play(false);at=+bar.value;sync();go.textContent=at>=len?'Play again':'Play';s.paint()};
  if(still){go.hidden=true;root.querySelector('.vbar').classList.add('still')}
  sync();
  if(!still){let first=true;new IntersectionObserver(e=>{if(e[0].isIntersecting&&first){first=false;play(true)}else if(!e[0].isIntersecting&&on)play(false)},{threshold:.45}).observe(cv)}
  root.seek=v=>{on=false;at=v;sync();s.paint()}}
$$('[data-figure]').forEach(player);
