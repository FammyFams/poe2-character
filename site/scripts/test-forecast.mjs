// node site/scripts/test-forecast.mjs
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {project, dateFor, peak} from '../src/lib/forecast.mjs';
const {leagues}=JSON.parse(readFileSync(new URL('../../currency/data/ninja-history.json',import.meta.url)));
import {holdouts,scores} from '../src/lib/forecast-backtest.mjs';
const flat = Array.from({length:60},(_,i)=>({day:i+1,rate:2}));
const sample = flat.slice(0,5);
const predict=(s=sample,anchor=3)=>project([s,flat,flat],60,anchor,5);
assert.equal(predict().length,56);
assert.equal(predict()[0].astra,3);
assert.equal(predict()[0].opus,3);
assert.deepEqual(predict(sample.slice(1)),[]);
assert.deepEqual(project([sample,flat,[]],60,3,5),[]);
assert.deepEqual(project([flat,flat,flat],60,3,60),[]);
assert.equal(peak(predict(),'astra').day,6);
assert.equal(dateFor('2026-12-11T20:00:00Z',32),'Jan 11, 2027');
const surge=flat.map(p=>({...p, rate:p.day>5?1e12:2}));
for(const p of project([sample,surge,surge],60,2,5)){
  assert.ok(p.astra<=8 && p.opus<=8 && p.low<=p.high);
}
const errors=holdouts(leagues);
assert.ok(errors.length>0 && errors.every(row=>row.errors.every(Number.isFinite)));
function report(label,rows){
  console.log(label,rows.length,...scores(rows));
}
console.log('Median absolute percentage error | n | Astra | Opus | flat');
for(const h of [1,3,7,14,30]) report(h+' days',errors.filter(r=>r.h===h));
for(const pair of new Set(errors.map(r=>r.quote+'/'+r.item))) report(pair,errors.filter(r=>r.quote+'/'+r.item===pair));
report('Overall',errors);
