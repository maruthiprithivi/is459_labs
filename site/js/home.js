/* Home page figures, from the design system's preview page. */
/* HERO: the same 168 events in seven arrangements */
const N=168,WEEKS=[
['5Vs','A flash sale opens','A million events in the first hour, most of them near midnight. Which products do you restock at 00:15?','Each column is five minutes. White squares are one shopper'],
['APIs','Prices arrive in pages','A public API hands over history one page at a time. Ask, wait, follow the cursor, respect the limit.','Each block is one page'],
['Landing','Messages land in the lake','Some orders are broken, late or sent twice. Good ones go to their day; broken ones are set aside.','Coral squares are set aside'],
['Schemas','The lake becomes a star','Facts sit in the middle, with the dates, products and customers that explain them around the edge.','One fact table, three dimensions'],
['Spark','The work is split up','The same job runs as many small tasks at once. Your laptop’s cores stand in for a cluster.','Each group is one core’s share'],
['Hadoop','Every block has two spares','HDFS cuts a file into blocks and keeps each one on three machines. One machine stops and nothing is lost.','Coral outlines were on the lost node'],
['Kafka','One log, many readers','Events are written once. Each team moves through them at the speed it likes, and a triangle marks where it stopped.','Keyed by shopper, so the white squares share a partition']];
function form(k,W,H){const P=[],B=[],L=[],T=[],nar=W<620,g=nar?2:4;
  const fill=(x,y,cols,n,u,st=0,gap=g)=>{for(let i=0;i<n;i++)P.push([x+(i%cols)*(u+gap),y+(i/cols|0)*(u+gap),u,st])};
  const panel=(x,y,w,h,cols,n,label,st=0,style=0)=>{const rows=Math.ceil(n/cols),u=Math.min((w-20)/cols-g,(h-40)/rows-g,nar?15:34),bw=cols*(u+g)-g,bh=rows*(u+g)-g,bx=x+(w-bw)/2,by=y+(h-bh+18)/2;B.push([bx-10,by-30,bw+20,bh+40,label,style]);fill(bx,by,cols,n,u,st);return[bx-10,by-30,bw+20,bh+40]};
  if(k===0){const c=[49,35,25,18,13,9,7,5,3,2,1,1],cw=W/12,q=nar?2:4,u=Math.min((cw-6)/q-g,(H-34)/Math.ceil(49/q)-g,28);c.forEach((n,i)=>{for(let j=0;j<n;j++)P.push([i*cw+(j%q)*(u+g),H-28-u-(j/q|0)*(u+g),u,0])});T.push(['00:00',0,H-6],['00:15',3*cw,H-6],['00:30',6*cw,H-6],['00:45',9*cw,H-6]);L.push([0,H-23,W,H-23])}
  if(k===1){const cs=nar?2:6,rs=6/cs,r=[];for(let i=0;i<6;i++)r.push(panel((i%cs)*W/cs,(i/cs|0)*H/rs,W/cs,H/rs,nar?7:4,28,'Page '+(i+1)));r.forEach((b,i)=>{const n=r[i+1];if(n&&(i%cs)<cs-1)L.push([b[0]+b[2],b[1]+b[3]/2,n[0],b[1]+b[3]/2,1])})}
  if(k===2){const a=[['12 Dec',64,0,0],['13 Dec',56,0,0],['14 Dec',36,0,0],['Set aside',12,1,1]],cs=nar?2:4;a.forEach((b,i)=>panel((i%cs)*W/cs,(i/cs|0)*H/(4/cs),W/cs,H/(4/cs),nar?8:8,b[1],b[0],b[2],b[3]))}
  if(k===3){const dw=nar?W*.29:W*.2,fh=H*.96,f=panel(nar?W*.32:W*.32,0,nar?W*.36:W*.36,fh,nar?6:12,96,'fact_sales'),d=(x,y,l)=>panel(x,y,dw,H*.42,nar?4:6,24,l);const a=d(0,0,nar?'date':'dim_date'),b=d(0,H*.52,nar?'customer':'dim_customer'),c=d(W-dw,H*.26,nar?'product':'dim_product');L.push([a[0]+a[2],a[1]+a[3]/2,f[0],a[1]+a[3]/2,1],[b[0]+b[2],b[1]+b[3]/2,f[0],b[1]+b[3]/2,1],[c[0],c[1]+c[3]/2,f[0]+f[2],c[1]+c[3]/2,1])}
  if(k===4){const cs=nar?2:4;for(let i=0;i<4;i++)panel((i%cs)*W/cs,(i/cs|0)*H/(4/cs),W/cs,H/(4/cs),nar?7:7,42,'Core '+(i+1))}
  if(k===5){const cs=nar?2:4;for(let i=0;i<4;i++)panel((i%cs)*W/cs,(i/cs|0)*H/(4/cs),W/cs,H/(4/cs),7,42,i===2?(nar?'Node 3, stopped':'DataNode 3, stopped'):'DataNode '+(i+1),i===2?2:0,i===2?1:0)}
  if(k===6){const per=nar?14:28,rows=56/per,lh=H/3,u=Math.min(W/per-g-1,(lh-40)/rows-g,42);for(let p=0;p<3;p++){const y=p*lh+22;T.push(['Partition '+p,0,y-7]);fill(0,y,per,56,u);const w=per*(u+g)-g,yy=y+rows*(u+g);[[.34,.62],[.5,.86],[.42,.74]][p].forEach((f,i)=>{const n=Math.round(f*per);T.push(['▲',n*(u+g)-u/2-g,yy+(nar?8:12),i?'#a9c2ff':'#fff'])})}}
  return{P:k===6?P:MIX.map(j=>P[j]),B,L,T}}
/* a fixed shuffle, so one shopper’s 14 white squares spread out until a key gathers them in Kafka’s partition 1 */
const MIX=[...Array(N).keys()];{let r=459;for(let i=N-1;i>0;i--){r=(r*48271)%2147483647;const j=r%(i+1);[MIX[i],MIX[j]]=[MIX[j],MIX[i]]}}
const MINE=new Set([57,61,62,68,71,75,79,84,88,91,97,100,103,109]);
let wk=0,prev=null,cur=null,mt0=-9,paused=still,next=0;
const hero=stage($('#morph'),(c,W,H,t)=>{
  if(!cur||cur.W!==W||cur.H!==H||cur.k!==wk){const same=cur&&cur.W===W&&cur.H===H;prev=same?cur:null;cur={...form(wk,W,H),W,H,k:wk};mt0=same&&!still?t:-9}
  const e=t-mt0,fa=clamp((e-.75)/.5,0,1),out=prev?1-clamp(e/.25,0,1):0;
  const furniture=(f,a)=>{if(a<=0)return;c.globalAlpha=a;for(const b of f.B){box(c,b[0],b[1],b[2],b[3],10);c.strokeStyle=b[5]?'#ffb39c':'rgb(255 255 255/.5)';c.lineWidth=2;c.setLineDash(b[5]?[7,5]:[]);c.stroke();c.setLineDash([]);text(c,b[4],b[0]+10,b[1]+20,14,b[5]?'#ffd3c6':'#fff')}
    c.strokeStyle='rgb(255 255 255/.6)';c.lineWidth=2;for(const l of f.L){c.beginPath();c.moveTo(l[0],l[1]);c.lineTo(l[2],l[3]);c.stroke();if(l[4]&&!still){const q=(t*.7+l[1]*.01)%1;c.fillStyle='#fff';box(c,l[0]+(l[2]-l[0])*q-4,l[1]-4,8,8,2);c.fill()}}
    for(const x of f.T)x[0]==='▲'?(c.fillStyle=x[3],c.beginPath(),c.moveTo(x[1],x[2]-10),c.lineTo(x[1]+7,x[2]+2),c.lineTo(x[1]-7,x[2]+2),c.fill()):text(c,x[0],x[1],x[2],14);c.globalAlpha=1};
  if(prev)furniture(prev,out);furniture(cur,prev?fa:1);
  for(let i=0;i<N;i++){const b=cur.P[i],a=prev?prev.P[i]:b,q=prev?ease((e-(i%29)*.012-i*.0016)/.95):1,s=a[2]+(b[2]-a[2])*q,x=a[0]+(b[0]-a[0])*q,y=a[1]+(b[1]-a[1])*q-Math.sin(q*Math.PI)*14,st=q>.6?b[3]:a[3];
    box(c,x,y,s,s,Math.min(4,s*.22));if(st===2){c.strokeStyle='#ffb39c';c.lineWidth=1.5;c.stroke()}else{c.fillStyle=st===1?'#ff9b80':MINE.has(i)?'#fff':'#8fb0ff';c.fill()}}
  if(!paused&&!still&&t>next){if(next)setWeek((wk+1)%7);next=t+5.5}});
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

