'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),O=require('./options');
const data=JSON.parse(fs.readFileSync('market_data/option_quote_examples.json','utf8').replace(/^\uFEFF/,''));
let tested=0;
for(const c of data.cases){
 let t=(Date.parse(c.expiry)-Date.parse(c.quoteDate))/86400000/365,dividend=c.dividends.reduce((a,b)=>a+b,0)/c.spot;
 for(const q of c.options){
  let x={spot:c.spot,strike:c.strike,years:t,rate:c.rate,dividend,type:q.type,volatility:q.reportedIV},mid=(q.bid+q.ask)/2,b=O.bounds(x);
  assert.ok(mid>b.lower&&mid<b.upper,'Mid outside European theoretical bounds: '+q.id);
  let iv=O.impliedVol(x,mid);
  assert.ok(Math.abs(O.bsm({...x,volatility:iv}).price-mid)<.000001,'Midpoint IV calibration failed: '+q.id);
  assert.ok(Number.isFinite(O.crr(x,1000,'american')),'American price non-finite');
  console.log('PASS '+q.id+' sourced midpoint IV inversion and numerical American valuation');tested++;
 }
}
console.log(tested+' historical quote input/calibration checks passed. These checks do not establish prediction accuracy or force vendor IV price agreement.');
