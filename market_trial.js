'use strict';
const fs=require('node:fs'),path=require('node:path'),O=require('./options');
const input=process.argv[2]||path.join(__dirname,'market_data','option_quote_examples.json');
const dataset=JSON.parse(fs.readFileSync(input,'utf8').replace(/^\uFEFF/,''));
if(!Array.isArray(dataset.cases)||!dataset.cases.length)throw Error('Provide nonempty cases using option_quote_examples.json schema.');
const out=path.join(__dirname,'results');fs.mkdirSync(out,{recursive:true});
const rows=[],pairChecks=[],scenarioRows=[];
const dateMs=s=>Date.parse(s+'T00:00:00Z');
const inside=(v,bid,ask)=>v>=bid&&v<=ask;
for(const c of dataset.cases){
  const years=(dateMs(c.expiry)-dateMs(c.quoteDate))/86400000/365;
  if(!Number.isFinite(years)||years<=0)throw Error('Quote date must precede expiry.');
  const dividend=c.dividends.reduce((a,b)=>a+b,0)/c.spot;
  const common={spot:c.spot,strike:c.strike,years,rate:c.rate,dividend};
  for(const q of c.options){
    if(![q.bid,q.ask,q.reportedIV].every(Number.isFinite)||q.bid<0||q.ask<q.bid||q.reportedIV<=0)throw Error('Invalid bid, ask or reported IV for '+q.id);
    const x={...common,type:q.type,volatility:q.reportedIV},a=O.bsm(x),tree=O.crr(x,1000,'american'),mid=(q.bid+q.ask)/2;
    const recovered=O.impliedVol(x,mid);
    rows.push({underlying:c.underlying,contract:q.id,quote_date:c.quoteDate,expiry:c.expiry,spot:c.spot,strike:c.strike,type:q.type,tenor_days:years*365,rate_pct:c.rate*100,dividend_proxy_pct:dividend*100,bid:q.bid,ask:q.ask,mid,vendor_iv_pct:q.reportedIV*100,bsm_at_vendor_iv:a.price,bsm_error:a.price-mid,bsm_inside_spread:inside(a.price,q.bid,q.ask),american_tree_at_vendor_iv:tree,american_error:tree-mid,american_inside_spread:inside(tree,q.bid,q.ask),european_mid_iv_pct:recovered*100,iv_gap_points:(recovered-q.reportedIV)*100,delta:a.delta,gamma:a.gamma,vega_per_point:a.vega,theta_per_day:a.theta,rho_per_100bp:a.rho});
    for(const s of [{name:'spot_down_5pct',spotPct:-.05},{name:'spot_up_5pct',spotPct:.05},{name:'vol_up_5_points',volPoints:5},{name:'combined_downside',spotPct:-.10,volPoints:5,days:5}])scenarioRows.push({contract:q.id,scenario:s.name,...O.stress({...x,volatility:recovered},s)});
  }
  const call=c.options.find(x=>x.type==='call'),put=c.options.find(x=>x.type==='put');
  if(call&&put){
    let cm=(call.bid+call.ask)/2,pm=(put.bid+put.ask)/2,callIv=O.impliedVol({...common,type:'call',volatility:call.reportedIV},cm),putTest=O.bsm({...common,type:'put',volatility:callIv}).price;
    pairChecks.push({underlying:c.underlying,call_mid:cm,put_mid:pm,call_calibrated_iv_pct:callIv*100,put_price_using_call_iv:putTest,put_error:putTest-pm,put_inside_spread:inside(putTest,put.bid,put.ask),european_parity_residual:cm-pm-(c.spot*Math.exp(-dividend*years)-c.strike*Math.exp(-c.rate*years))});
  }
}
function csv(file,rows){const keys=Object.keys(rows[0]),esc=v=>'"'+String(typeof v==='number'?v.toFixed(10):v??'').replaceAll('"','""')+'"';fs.writeFileSync(path.join(out,file),[keys.map(esc).join(','),...rows.map(r=>keys.map(k=>esc(r[k])).join(','))].join('\n')+'\n')}
const mae=k=>rows.reduce((s,r)=>s+Math.abs(r[k]),0)/rows.length;
csv('market_quote_trial.csv',rows);csv('market_pair_crosscheck.csv',pairChecks);csv('market_quote_scenarios.csv',scenarioRows);
console.table(rows.map(x=>({contract:x.contract,mid:x.mid,bsm:x.bsm_at_vendor_iv.toFixed(4),american:x.american_tree_at_vendor_iv.toFixed(4),bsm_inside:x.bsm_inside_spread,american_inside:x.american_inside_spread,iv_gap_pp:x.iv_gap_points.toFixed(4)})));
console.table(pairChecks);
console.log({bsmMAE:mae('bsm_error'),americanMAE:mae('american_error')});
fs.writeFileSync(path.join(out,'market_quote_trial.json'),JSON.stringify({provenance:dataset.provenance,rows,pairChecks,scenarioRows,bsmMAE:mae('bsm_error'),americanMAE:mae('american_error')},null,2));
