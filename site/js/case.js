/* One hour to restock, from the design system's preview page. */
/* CASE: the curve in the week 1 generator, exponential with a 900 s scale over one hour */
const TOTAL=1e6,Z=1-Math.exp(-4),upto=m=>TOTAL*(1-Math.exp(-m/15))/Z,rate=m=>TOTAL*Math.exp(-m/15)/900/Z,hh=m=>m>=60?'01:00':'00:'+String(m).padStart(2,'0');
const burst=stage($('#burst'),(c,W,H)=>{const m=+$('#clk').value,g=W<600?1.5:4,w=(W+g)/60,top=upto(1),u=Math.max(3,Math.min(w-g,9)),rows=Math.floor(H/(u+2));for(let i=0;i<60;i++){const n=(upto(i+1)-upto(i))/top*rows;for(let r=0;r<n;r++){box(c,i*w,H-(r+1)*(u+2),w-g,u,1.5);c.fillStyle=i<m?'#fff':'rgb(255 255 255/.26)';c.fill()}}});
const SEE=[['Stream','an event at a time',m=>m],['Every five minutes','small batches',m=>Math.floor(m/5)*5],['Every hour','one batch, at 01:00',m=>m>=60?60:0],['Every night','one batch, at 02:00',()=>0]];
$('#see').innerHTML=SEE.map(s=>`<li><span><strong>${s[0]}</strong><small>${s[1]}</small></span><div class="trk"><i></i></div><b></b></li>`).join('');
function drawClock(){const m=+$('#clk').value;$('#ctime').textContent=hh(m);$('#ct2').textContent=hh(m);$('#csofar').textContent=nf(upto(m)/1000)+(m?' thousand':'');if(m>=60)$('#csofar').textContent='1 million';$('#crate').textContent=nf(rate(m));$('#clk').setAttribute('aria-valuetext',hh(m));$$('#see li').forEach((l,i)=>{const v=upto(SEE[i][2](m));l.querySelector('i').style.transform=`scaleX(${v/TOTAL})`;l.querySelector('b').textContent=v?nf(v/1000)+'k':'Nothing'});burst.paint()}
$('#clk').oninput=drawClock;drawClock();
burst.held=true;
