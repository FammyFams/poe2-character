// node site/scripts/test-forecast.mjs   (sanity checks; model scores: node site/scripts/score-models.mjs)
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
import {project, dateFor, peak, MODEL_KEYS, CAP} from '../src/lib/forecast.mjs';
import {holdouts, scores} from '../src/lib/forecast-backtest.mjs';
import {makePlot, detail, render} from '../src/lib/forecast-chart.mjs';

const flat = Array.from({length:60},(_,i)=>({day:i+1,rate:2}));
const sample = flat.slice(0,5);
const predict=(s=sample,anchor=3)=>project([s,flat,flat],60,anchor,5);
assert.deepEqual(MODEL_KEYS,['astra','opus','neon']);
assert.equal(predict().length,56);
for (const k of MODEL_KEYS) assert.equal(predict()[0][k],3);
assert.deepEqual(predict(sample.slice(1)),[]);          // anchor day must be the last observed day
assert.deepEqual(project([sample,flat,[]],60,3,5),[]);  // needs two past leagues with data
assert.deepEqual(project([flat,flat,flat],60,3,60),[]);
assert.ok(project([sample,flat,flat,[]],60,3,5).length===56); // an empty league is skipped, not fatal
assert.equal(dateFor('2026-12-11T20:00:00Z',32),'Jan 11, 2027');
const surge=flat.map(p=>({...p, rate:p.day>5?1e12:2}));
for(const p of project([sample,surge,surge],60,2,5)){
  for (const k of MODEL_KEYS) assert.ok(p[k]<=2*CAP && p[k]>=2/CAP, k);
  assert.ok(p.low<=p.high);
}
const plot=makePlot([sample,flat,flat],5,60,'Ex','2026-12-11T20:00:00Z',3);
assert.ok(render(plot).includes('data-hover') && detail(plot,9).includes('Astra') && detail(plot,9).includes('Neon'));
assert.ok(peak(plot.forecast,'astra').day>5);

const file=new URL('../../currency/data/cx-daily.json',import.meta.url);
if(existsSync(file)){
  const rows=holdouts(JSON.parse(readFileSync(file)));
  assert.ok(rows.length>0 && rows.every(r=>Object.values(r.log).every(Number.isFinite)));
  console.log('backtest', rows.length, scores(rows));
}
console.log('forecast tests passed');
