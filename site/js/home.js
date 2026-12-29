/* Home page figures, from the design system's preview page. */
/* HERO: the same 168 events in eight arrangements, one for each week, drawn by figures.js */
const WEEKS=[
['5Vs','A flash sale opens','A million events in the first hour, most of them near midnight. Which products do you restock at 00:15?','Each column is five minutes. White squares are one shopper',k=>byTime(k)],
['APIs','Prices arrive in pages','A public API hands over history one page at a time. Ask, wait, follow the cursor, respect the limit.','Each block is one page',k=>pages(k,6)],
['Landing','Messages land in the lake','Some orders are broken, late or sent twice. Good ones go to their day; broken ones are set aside.','Coral squares are set aside',FIGURES['week-3'][1][2][3]],
['Schemas','The lake becomes a star','Facts sit in the middle, with the dates, products and customers that explain them around the edge.','One fact table, three dimensions',k=>star(k)],
['Spark','The work is split up','The same job runs as many small tasks at once. Your laptop’s cores stand in for a cluster.','Each group is one core’s share',k=>cores(k,0)],
['Hadoop','Every block has two spares','HDFS cuts a file into blocks and keeps each one on three machines. One machine stops and nothing is lost.','Coral outlines were on the lost machine',k=>nodes(k,1)],
['Kafka','One log, many readers','Events are written once. Each team moves through them at the speed it likes, and a triangle marks where it stopped.','Keyed by shopper, so the white squares share a partition',k=>lanes(k,[[.34,.5,.42],[.62,.86,.74]])],
['Tuning','One core gets the most work','Rows with the same key go to one task. If one key is very busy, three cores wait for the fourth.','The dashed frame is the busy core',FIGURES['week-8'][1][1][3]]];
let wk=0,prev=null,cur=null,mt0=-9,paused=still,next=0;
const hero=stage($('#morph'),(c,W,H,t)=>{
  if(!cur||cur.W!==W||cur.H!==H||cur.wk!==wk){const same=cur&&cur.W===W&&cur.H===H;prev=same?cur:null;cur=kit(W,H);WEEKS[wk][4](cur);cur.wk=wk;mt0=same&&!still?t:-9}
  frame(c,cur,prev,t-mt0,t);
  if(!paused&&!still&&t>next){if(next)setWeek((wk+1)%WEEKS.length);next=t+5.5}});
function setWeek(k){wk=k;const w=WEEKS[k];$('#mt').textContent=w[1];$('#mp').textContent=w[2];$('#mn').textContent=w[3];const go=$('#mgo');go.href=`labs/week-${k+1}.html`;go.textContent=`Open the week ${k+1} lab`;$$('#weeks button').forEach((b,i)=>b.setAttribute('aria-pressed',i===k));if(still)hero.paint()}
$('#weeks').innerHTML=WEEKS.map((w,i)=>`<button aria-label="Week ${i+1}, ${w[0]}"><b>${i+1}</b><span>${w[0]}</span></button>`).join('');
function setPause(v){paused=v;$('#mpause').textContent=v?'Play':'Pause';$('#mpause').setAttribute('aria-pressed',v);next=performance.now()/1000+2}
$$('#weeks button').forEach((b,i)=>b.onclick=()=>{setPause(true);setWeek(i)});$('#mpause').onclick=()=>setPause(!paused);if(still)$('#mpause').hidden=true;setWeek(0);next=performance.now()/1000+3.5;
/* DATANODES */
const PLACE=[['A','B','C'],['A','B','D'],['A','C','D'],['B','C','D']];let down=-1,copies=[];
function drawNodes(){$('#nodes').innerHTML=PLACE.map((b,i)=>`<button aria-pressed="${i===down}" aria-label="DataNode ${i+1}, ${i===down?'stopped':'running'}">Node ${i+1}${b.map(x=>`<span class="blk">${x}</span>`).join('')}${copies.filter(c=>c[1]===i).map(c=>`<span class="blk new">${c[0]}</span>`).join('')}<em>${i===down?'Stopped':'Running'}</em></button>`).join('');$$('#nodes button').forEach((b,i)=>b.onclick=()=>stop(i))}
let ntimer;function stop(i){clearTimeout(ntimer);if(i===down)return back();down=i;copies=[];drawNodes();$('#nmsg').textContent=`Node ${i+1} stopped. Blocks ${PLACE[i].join(', ')} are down to two copies, and every file can still be read.`;
  ntimer=setTimeout(()=>{copies=PLACE[i].map(b=>[b,PLACE.findIndex((p,j)=>j!==i&&!p.includes(b))]);drawNodes();$('#nmsg').textContent=`The cluster copied ${PLACE[i].join(', ')} onto machines that didn’t have them. Every block is back to three copies.`;
    if(!still)$$('#nodes .new').forEach(n=>{const src=[...$$('#nodes button')[i].querySelectorAll('.blk')].find(x=>x.textContent===n.textContent);const live=$$('#nodes button').filter((_,j)=>j!==i).flatMap(x=>[...x.querySelectorAll('.blk:not(.new)')]).find(x=>x.textContent===n.textContent)||src,a=live.getBoundingClientRect(),b=n.getBoundingClientRect();n.animate([{transform:`translate(${a.left-b.left}px,${a.top-b.top}px)`},{transform:'none'}],{duration:900,easing:'cubic-bezier(.16,1,.3,1)'})})},still?0:1500)}
function back(){clearTimeout(ntimer);down=-1;copies=[];drawNodes();$('#nmsg').textContent='All four DataNodes are up. Press one to stop it.'}
$('#nreset').onclick=back;drawNodes();

/* VELOCITY LANES */
stage($('#vel'),(c,W,H,t)=>{const L=[['Solana','about 2.5 slots a second',2.5],['Bluesky','about 25 posts a second',25],['Wikipedia','about 1 edit every 3 seconds',.3]],lh=H/3,sp=Math.max(90,W/8);t+=100;if(still)t=100;L.forEach(([n,d,r],i)=>{const y=i*lh+44;text(c,n,0,y-20,17,'#fff',700);c.font=`700 17px ${FONT}`;text(c,d,c.measureText(n).width+12,y-20,15,'#c3c9d3',500);box(c,0,y-8,W,36,8);c.fillStyle='#222836';c.fill();const n1=Math.floor(t*r);for(let j=n1;j>=0;j--){const x=(t-j/r)*sp+((Math.sin(j*91.7)*.5)*sp/r*.6);if(x>W+20)break;const s=r>10?8:20,yy=r>10?y-1+((j*7)%5)*4.4:y;if(x>-s&&x<W-s){box(c,x,yy,s,s,r>10?2:4);c.fillStyle=i?'#9dbbff':'#fff';c.fill()}}})});

