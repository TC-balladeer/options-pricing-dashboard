'use strict';
// European BSM, CRR benchmark, and risk analytics. All rates are annual decimals.
(function(root,factory){if(typeof module==='object')module.exports=factory();else root.Options=factory()})(globalThis,()=>{
const SQRT2PI=Math.sqrt(2*Math.PI),DAY=1/365;
const pdf=x=>Math.exp(-x*x/2)/SQRT2PI;
function cdf(x){if(x===0)return .5;const t=1/(1+.2316419*Math.abs(x));const upper=pdf(x)*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));return x>0?1-upper:upper}
function contract(input){let S=Number(input.spot),K=Number(input.strike),T=Number(input.years),r=Number(input.rate),q=Number(input.dividend??0),sigma=Number(input.volatility),type=input.type;
 if(!['call','put'].includes(type)||![S,K,T,r,q,sigma].every(Number.isFinite)||S<=0||K<=0||T<0||sigma<0)throw Error('Require call/put, positive spot/strike, nonnegative time and volatility, and finite rates.');
 return {spot:S,strike:K,years:T,rate:r,dividend:q,volatility:sigma,type};
}
function intrinsic(x){let z=contract(x);return Math.max(0,z.type==='call'?z.spot-z.strike:z.strike-z.spot)}
function bounds(input){let x=contract(input),s=x.spot*Math.exp(-x.dividend*x.years),k=x.strike*Math.exp(-x.rate*x.years);return x.type==='call'?{lower:Math.max(s-k,0),upper:s}:{lower:Math.max(k-s,0),upper:k}}
function bsm(input){let x=contract(input),{spot:S,strike:K,years:T,rate:r,dividend:q,volatility:v,type}=x,b=bounds(x),discountSpot=Math.exp(-q*T),discountStrike=Math.exp(-r*T);
 if(T===0||v===0){return {price:T===0?intrinsic(x):b.lower,delta:null,gamma:null,vega:null,theta:null,rho:null,d1:null,d2:null,lowerBound:b.lower,upperBound:b.upper};}
 let rootT=Math.sqrt(T),d1=(Math.log(S/K)+(r-q+v*v/2)*T)/(v*rootT),d2=d1-v*rootT;
 let N1=cdf(d1),N2=cdf(d2),n1=pdf(d1),call=type==='call';
 let price=call?S*discountSpot*N1-K*discountStrike*N2:K*discountStrike*cdf(-d2)-S*discountSpot*cdf(-d1);
 let delta=discountSpot*(call?N1:N1-1),gamma=discountSpot*n1/(S*v*rootT);
 let vega=S*discountSpot*n1*rootT*.01;
 let theta=(-S*discountSpot*n1*v/(2*rootT)+(call?-r*K*discountStrike*N2+q*S*discountSpot*N1:r*K*discountStrike*cdf(-d2)-q*S*discountSpot*cdf(-d1)))*DAY;
 let rho=(call?K*T*discountStrike*N2:-K*T*discountStrike*cdf(-d2))*.01;
 return {price:Math.min(b.upper,Math.max(b.lower,price)),delta,gamma,vega,theta,rho,d1,d2,lowerBound:b.lower,upperBound:b.upper};
}
function impliedVol(input,price){let x=contract(input),target=Number(price),b=bounds(x),eps=1e-10*Math.max(1,b.upper);
 if(x.years===0||!Number.isFinite(target)||target<=b.lower+eps||target>=b.upper-eps)throw Error('European price must be strictly inside discounted no-arbitrage bounds and time must be positive.');
 let low=1e-8,high=1,fn=v=>bsm({...x,volatility:v}).price;
 while(fn(high)<target&&high<8)high*=2;
 if(fn(high)<target)throw Error('Implied volatility exceeds numerical search ceiling (800%).');
 for(let i=0;i<100;i++){let mid=(low+high)/2,p=fn(mid);if(Math.abs(p-target)<eps)return mid;if(p<target)low=mid;else high=mid}
 return(low+high)/2;
}
function crr(input,steps=400,exercise='american'){let x=contract(input),{spot:S,strike:K,years:T,rate:r,dividend:q,volatility:v,type}=x;
 if(!['american','european'].includes(exercise))throw Error('Exercise style must be american or european.');
 if(!Number.isInteger(steps)||steps<10||steps>2000)throw Error('Tree requires 10–2000 integer steps.');
 if(T===0)return intrinsic(x);
 const payoff=s=>Math.max(0,type==='call'?s-K:K-s);
 if(v===0){let best=0;for(let i=0;i<=steps;i++){let t=T*i/steps,val=payoff(S*Math.exp((r-q)*t))*Math.exp(-r*t);if(exercise==='european'&&i===steps)return val;best=Math.max(best,val);}return best;}
 const dt=T/steps,du=v*Math.sqrt(dt),u=Math.exp(du),d=Math.exp(-du),disc=Math.exp(-r*dt),p=Math.expm1((r-q)*dt+du)/Math.expm1(2*du);
 if(!Number.isFinite(p)||p<0||p>1)throw Error('CRR probability outside [0,1]; increase steps or review assumptions.');
 let values=new Float64Array(steps+1);
 for(let j=0;j<=steps;j++){let s=S*Math.exp((2*j-steps)*du);values[j]=payoff(s)}
 for(let i=steps-1;i>=0;i--)for(let j=0;j<=i;j++){let cont=disc*((1-p)*values[j]+p*values[j+1]);values[j]=exercise==='american'?Math.max(cont,payoff(S*Math.exp((2*j-i)*du))):cont}
 if(!Number.isFinite(values[0]))throw Error('Tree numerical overflow; review input magnitudes.');
 return values[0];
}
function stress(input,scenario,steps=400){let x=contract(input),p=Number(scenario.spotPct??0),vol=Number(scenario.volPoints??0),bp=Number(scenario.rateBp??0),days=Number(scenario.days??0),style=scenario.style??'european';
 if(!['american','european'].includes(style)||![p,vol,bp,days].every(Number.isFinite)||p<=-1||days<0)throw Error('Invalid stress; spot shock must exceed −100%, elapsed days must be nonnegative.');
 const shocked={...x,spot:x.spot*(1+p),volatility:x.volatility+vol/100,rate:x.rate+bp/10000,years:Math.max(0,x.years-days*DAY)};
 contract(shocked);
 const a=bsm(x),b=bsm(shocked),start=style==='american'?crr(x,steps,style):a.price,end=style==='american'?crr(shocked,steps,style):b.price,ds=shocked.spot-x.spot;
 const approx=style==='european'&&a.delta!==null?a.delta*ds+.5*a.gamma*ds*ds+a.vega*vol+a.rho*bp/100+a.theta*Math.min(days,x.years*365):null;
 return {basePrice:start,shockedPrice:end,exactPnL:end-start,approxPnL:approx,residual:approx===null?null:approx-(end-start),shockedSpot:shocked.spot,shockedVolatility:shocked.volatility,shockedRate:shocked.rate,shockedYears:shocked.years};
}
function scale(input){let quantity=Number(input.quantity),multiplier=Number(input.multiplier);if(!Number.isFinite(quantity)||!Number.isFinite(multiplier)||multiplier<=0)throw Error('Finite signed quantity and positive contract multiplier required.');return quantity*multiplier}
function portfolio(positions){if(!Array.isArray(positions)||!positions.length)throw Error('Portfolio requires positions.');
 let first=contract(positions[0]);let totals={marketValue:0,delta:0,gamma:0,vega:0,theta:0,rho:0},rows=[];
 for(let p of positions){let x=contract(p);if(p.underlying!==positions[0].underlying||x.spot!==first.spot)throw Error('This engine aggregates one common underlying and spot only.');let n=scale(p),a=bsm(x);
 if(a.delta===null)throw Error('Portfolio Greek aggregation requires positive expiry and volatility.');
 let row={id:p.id,underlying:p.underlying,type:x.type,quantity:Number(p.quantity),multiplier:Number(p.multiplier),optionPrice:a.price,marketValue:n*a.price,delta:n*a.delta,gamma:n*a.gamma,vega:n*a.vega,theta:n*a.theta,rho:n*a.rho};
 for(let k of Object.keys(totals))totals[k]+=row[k];rows.push(row);}
 return {underlying:positions[0].underlying,spot:first.spot,positions:rows,totals};
}
function portfolioStress(positions,s){portfolio(positions);let rows=positions.map(p=>{let a=stress(p,{...s,style:'european'}),n=scale(p);return {id:p.id,baseValue:n*a.basePrice,shockedValue:n*a.shockedPrice,exactPnL:n*a.exactPnL,approxPnL:n*a.approxPnL,residual:n*a.residual}});let totals={baseValue:0,shockedValue:0,exactPnL:0,approxPnL:0,residual:0};for(let row of rows)for(let k of Object.keys(totals))totals[k]+=row[k];return {rows,totals}}
return {contract,cdf,pdf,intrinsic,bounds,bsm,impliedVol,crr,stress,portfolio,portfolioStress};
});

