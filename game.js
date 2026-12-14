const prices=[35,160,650,2700,12500,65000,280000,1250000,6200000,32000000,160000000,900000000],profits=[1,4,14,52,220,1100,4500,21000,100000,510000,2600000,15000000];
function fresh(t){return {b:0,total:0,e:120,t,l:prices.map(()=>0),taps:0,day:-1,done:0,boost:0,refs:0}}
const gifts=[40,75,150,250,500,750,1500]
const today=t=>Math.floor((t+18000)/86400)
const limits=[0,1e4,1e5,1e6,1e7,1e8,1e9,1e11],ranks=['Oddiy bola','Savdogar','Tadbirkor','Biznesmen','Millioner','Magnat','Milliarder','BOY AKA']
function rank(s){return limits.filter(v=>s.total>=v).length-1}
const items=[250, 2500, 18000, 90000, 800000, 9000000, 12000, 150000, 2500000, 30000000, 600, 40000, 150000000, 500000000],bonuses=[5, 8, 10, 12, 15, 20, 8, 12, 16, 25, 5, 10, 30, 40],plans=[[100, 300, 20], [5000, 1800, 1500], [100000, 7200, 50000]]
const bits=n=>n.toString(2).split('1').length-1
function trio(d){let pool=prices.map((_,i)=>i),m=0;for(let j=0;j<3;j++){d=d*48271%2147483647;m|=1<<pool.splice(d%pool.length,1)[0]}return m}
function eventIndex(s,t){let n=s.l.filter(Boolean).length;return n?((Math.floor(t/900)+17)*48271%2147483647)%n:-1}
function calendar(s,t){
 const day=today(t),week=Math.floor((day+3)/7)
 if(s.week!==week)Object.assign(s,{week,weekly:0})
 if(s.comboDay!==day)Object.assign(s,{comboDay:day,raised:0,solved:0,won:0,hint:-1})
}
function badges(s){return [s.taps>=100,s.man.some(Boolean),s.l.filter(Boolean).length>=3,s.l.some(x=>x>=10),s.total>=1000000,s.l.every(Boolean)]}
function expand(s){
 for(let [k,v] of Object.entries({items:0,bonus:0,plan:-1,end:0,region:-1,slot:-1,hot:-1,until:0}))s[k]??=v
 calendar(s,s.t)
 for(let k of ['gems','medals','claimed','partners','record','days'])s[k]??=0
for(let k of ["up","man","phase","bank"])s[k]??=prices.map(()=>0);while(s.l.length<prices.length)s.l.push(0)}
function available(s,i){return s.l[i]>0||s.l.slice(0,i).every(v=>v>0)}
function power(s){return (1+s.l.reduce((a,b)=>a+b,0))*(1+s.partners)}
function ready(s){return [s.taps>=25,s.l[0]>0,rate(s)>=10]}
function earn(s,n){s.b+=n;s.total+=n;s.weekly+=n}
const valid=i=>Number.isInteger(i)&&i>=0&&i<prices.length
const tiers={man:[3,24],up:[5,15,45,135,405]}
function span(s,i){return (4+2*(i%4))/(s.man[i]?2:1)}
function income(s,i){return Math.ceil(s.l[i]*profits[i]*(1+s.partners)*(100+s.bonus)/100)*(1<<s.man[i])*(1+s.up[i])}
function actual(s,i){return income(s,i)*(s.hot===i&&s.until>s.t?10:1)}
function currentRate(s){return prices.reduce((v,_,i)=>v+actual(s,i),0)}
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
 expand(s);t=Math.max(s.t,t);calendar(s,t)
 let d=Math.min(7200,t-s.t),extra=Math.max(0,Math.min(d,s.until-s.t))
 s.e=Math.min(120,s.e+(t-s.t)*2);s.t=t
 for(let i=0;i<12;i++)if(s.l[i]){
 let elapsed=s.phase[i]+d,period=span(s,i),boosted=s.hot===i?extra:0
 s.bank[i]+=(d+9*boosted)*income(s,i)
 if(elapsed>=period){
 let rest=elapsed%period,keep=(rest+9*Math.max(0,boosted-(d-rest)))*income(s,i)
 earn(s,s.bank[i]-keep);s.bank[i]=keep
 }
 s.phase[i]=elapsed%period
 }
}
function act(s,t,a,i){
 sync(s,t);t=s.t
 if(a==='item'&&items[i]&&!(s.items>>i&1)&&s.b>=items[i]){s.items|=1<<i;s.bonus+=bonuses[i];s.b-=items[i]}
 if(a==='project'&&plans[i]&&s.plan<0&&s.b>=plans[i][0]){s.b-=plans[i][0];s.plan=i;s.end=t+plans[i][1]}
 if(a==='collect'&&s.plan>=0&&s.end<=t){let [p,_,n]=plans[s.plan];s.b+=p;earn(s,n);s.plan=-1;s.end=0}
 if(a==='event'&&i>=0&&i===eventIndex(s,t)&&s.slot!==Math.floor(t/900)&&t>=s.until)Object.assign(s,{hot:i,until:t+60,slot:Math.floor(t/900)})
 if(a==='guess'&&i>0&&i<4096&&bits(i)===3&&!s.solved){s.hint=bits(i&trio(today(t)));if(s.hint===3)s.solved=i}
 if(a==='region'&&i>=0&&i<14&&s.region===-1)s.region=i
 if(a==='tap'&&s.e>0){s.e--;s.taps++;earn(s,power(s))}
 if(valid(i)){
 const mode=({buy:1,buy5:5,buy10:10,buyMax:20})[a]
 if(typeof mode==='number'&&available(s,i)){
 let q=quote(s,i,mode)
 if(q.count&&s.b>=q.price){s.b-=q.price;s.l[i]+=q.count;s.raised|=1<<i}
 }
 }
 if((a==='man'||a==='up')&&Number.isInteger(i)&&i>=0&&i<12*tiers[a].length){
  const k=Math.floor(i/12),j=i%12,p=prices[j]*tiers[a][k]
  if(s.l[j]&&s[a][j]===k&&s.b>=p){
   s.b-=p;s[a][j]++;s.raised|=1<<j
   if(a==='man'&&!k)s.phase[j]=Math.floor(s.phase[j]/2)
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
  s.hot=-1;s.until=0;s.b=35;s.e=120;s.partners++
 }
 s.l.forEach((v,j)=>{if(v>=20)s.raised|=1<<j})
 if(a==='combo'&&s.solved&&!s.won&&(s.raised&s.solved)===s.solved){earn(s,Math.max(500,rate(s)*600));s.gems+=5;s.won=1}
 if(a==='boost'&&t>=s.boost&&s.e<=60){s.e+=60;s.boost=t+60}
}
if(typeof module!=='undefined')module.exports={fresh,act,sync}
