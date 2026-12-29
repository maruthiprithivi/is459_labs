/* Concepts: three questions that lead to one of four designs */
{const q=$('#choose'),out=$('#chosen'),ASK={
 start:['Does someone act on the answer within minutes?',['Yes, within minutes','history'],['No, tomorrow is fine','batch']],
 history:['Do you also need exact answers over the full history?',['Yes, both','replay'],['No, only what is happening now','streaming']],
 replay:['Can you keep every event in a log and read it again?',['Yes, the log keeps everything','kappa'],['No, or a separate batch job must stay','lambda']]};
const END=JSON.parse($('#ends').textContent);
function show(at,path){const a=ASK[at];q.textContent='';out.textContent='';
  if(a){const h=document.createElement('h3');h.textContent=a[0];h.tabIndex=-1;q.append(h);const r=document.createElement('div');r.className='row';
    a.slice(1).forEach(([label,to])=>{const b=document.createElement('button');b.type='button';b.className='btn';b.textContent=label;b.onclick=()=>{show(to,[...path,at]);(q.querySelector('h3')||out.querySelector('a')).focus()};r.append(b)});
    q.append(r)}
  else{const h=document.createElement('h3'),p=document.createElement('p'),l=document.createElement('a');h.textContent='Start with '+END[at][0].toLowerCase();p.textContent=END[at][1];l.className='btn main';l.href=at+'.html';l.textContent='Read how it works';out.append(h,p,l)}
  if(path.length){const b=document.createElement('button');b.type='button';b.className='btn';b.textContent='Back';b.onclick=()=>{show(path.at(-1),path.slice(0,-1));q.querySelector('h3').focus()};(q.querySelector('.row')||out).append(b)}}
show('start',[])}
