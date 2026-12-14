const prices=[35,160,650,2700,12500,65000,280000,1250000,6200000,32000000,160000000,900000000],profits=[1,4,14,52,220,1100,4500,21000,100000,510000,2600000,15000000];
function fresh(t){return {b:0,total:0,e:120,t,l:prices.map(()=>0),taps:0,day:-1,done:0,boost:0,refs:0}}
const gifts=[40,75,150,250,500,750,1500]
const today=t=>Math.floor((t+18000)/86400)
function rank(s){return [35,10000,1000000].filter(v=>s.total>=v).length}
function badges(s){return [s.taps>=100,s.man.some(Boolean),s.l.filter(Boolean).length>=3,s.l.some(x=>x>=10),s.total>=1000000,s.l.every(Boolean)]}
function expand(s){
 for(let k of ['gems','medals','claimed','partners','record','days'])s[k]??=0
for(let k of ["up","man","phase","bank"])s[k]??=prices.map(()=>0);while(s.l.length<prices.length)s.l.push(0)}
function available(s,i){return s.l[i]>0||s.l.slice(0,i).every(v=>v>0)}
function power(s){return (1+s.l.reduce((a,b)=>a+b,0))*(1+s.partners)}
function ready(s){return [s.taps>=25,s.l[0]>0,rate(s)>=10]}
function earn(s,n){s.b+=n;s.total+=n}
const valid=i=>Number.isInteger(i)&&i>=0&&i<prices.length
function span(s,i){return (4+2*(i%4))/(s.man[i]?2:1)}
function income(s,i){return s.l[i]*profits[i]*(s.man[i]?2:1)*(s.up[i]?2:1)*(1+s.partners)}
function rate(s){return prices.reduce((v,_,i)=>v+income(s,i),0)}
function quote(s,i,mode){
 let count=0,price=0
 for(let j=s.l[i];j<20&&count<mode;j++){
 let n=Math.ceil(prices[i]*1.65**j)
 if(mode===20&&price+n>s.b&&count)break
 price+=n;count++
 }
 return {price,count}
}
function sync(s,t){
 expand(s);let d=Math.max(0,t-s.t);s.t=Math.max(s.t,t);s.e=Math.min(120,s.e+d*2)
 for(let i=0;i<prices.length;i++)if(s.l[i]){
 let elapsed=s.phase[i]+Math.min(7200,d),period=span(s,i)
 s.bank[i]+=Math.min(7200,d)*income(s,i)
 if(elapsed>=period){
 let rest=elapsed%period,keep=Math.min(d,rest)*income(s,i)
 earn(s,s.bank[i]-keep);s.bank[i]=keep
 }
 s.phase[i]=elapsed%period
 }
}
function act(s,t,a,i){
 sync(s,t)
 if(a==='tap'&&s.e>0){s.e--;s.taps++;earn(s,power(s))}
 if(valid(i)){
 const mode=({buy:1,buy5:5,buy10:10,buyMax:20})[a]
 if(typeof mode==='number'&&available(s,i)){
 let q=quote(s,i,mode)
 if(q.count&&s.b>=q.price){s.b-=q.price;s.l[i]+=q.count}
 }
 if(s.l[i]&&['up','man'].includes(a)&&!s[a][i]){
 let price=prices[i]*(a==='man'?3:5)
 if(s.b>=price){s.b-=price;s[a][i]=1;if(a==='man')s.phase[i]=Math.floor(s.phase[i]/2)}
 }
 }
 if(a==='task'&&Number.isInteger(i)&&ready(s)[i]&&!(s.done&(1<<i))){s.done|=1<<i;earn(s,[30,50,250][i])}
 if(a==='daily'&&s.day<today(t)){
  let j=s.days%7;s.day=today(t);s.days++;earn(s,gifts[j]);s.gems+=j===6?5:1
 }
 s.record|=badges(s).reduce((mask,v,j)=>mask|(v?1<<j:0),0)
 if(a==='badge'&&Number.isInteger(i)&&i>=0&&i<6&&(s.record>>i&1)&&!(s.medals>>i&1)){s.medals|=1<<i;s.gems+=3}
 if(a==='friends'&&s.refs>s.claimed){s.gems+=2*(s.refs-s.claimed);s.claimed=s.refs}
 if(a==='rush'&&s.gems>=3&&rate(s)>0){s.gems-=3;earn(s,rate(s)*300)}
 if(a==='invest'&&i===s.partners&&i<5&&s.l.slice(0,6+i).every(Boolean)){
  for(let k of ['l','up','man','phase','bank'])s[k].fill(0)
  s.b=35;s.e=120;s.partners++
 }
 if(a==='boost'&&t>=s.boost&&s.e<=60){s.e+=60;s.boost=t+60}
}
if(typeof module!=='undefined')module.exports={fresh,act,sync}
