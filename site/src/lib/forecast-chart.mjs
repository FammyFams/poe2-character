import { project, peak, dateFor } from './forecast.mjs';

const price = v => Number(v.toPrecision(4)).toLocaleString('en-US',{maximumSignificantDigits:4});
const models = [['astra','Astra 6.3','#c497ff','9 4'],['opus','Opus 5.5','#edcaff','3 4']];
const names = ['This league','Forbidden Rites','Runes of Aldur'];
const colors = ['var(--accent)','var(--chart-1)','var(--chart-2)'];

export function makePlot(series, day, end, unit, start, anchor, log=true) {
  const forecast = project(series,end,anchor,day);
  return {series:series.map(a=>a.filter(p=>p.day<=end)),day,end,unit,start,anchor,log,forecast};
}

export function summary(plot) {
  const {forecast:f,unit,start,end} = plot;
  if (!f.length) return 'Forecast unavailable for this time range or price history.';
  return models.map(([key,label])=>{
    const p=peak(f,key);
    const edge=p.day===f.at(-1).day ? ' · last day shown' : '';
    return `<span class="estimate"><b class="${key}">${label}</b> <strong>${price(p[key])} ${unit}</strong> · Day ${p.day} · ${dateFor(start,p.day)}${edge}</span>`;
  }).join('');
}

export function readDay(plot,day,enabled) {
  const values = plot.series.map((a,i)=>{
    const p=a.find(p=>p.day===day);
    return p && names[i]+' '+price(p.rate);
  }).filter(Boolean);
  if (day===plot.day && plot.anchor) values.push('Hourly '+price(plot.anchor));
  const p=enabled && plot.forecast.find(p=>p.day===day);
  if(p && day>plot.day) values.push('Astra '+price(p.astra),'Opus '+price(p.opus),'Scenarios '+price(p.low)+'–'+price(p.high));
  return ['Day '+day+' · '+plot.unit,...values].join(' · ');
}

export function render(plot,width=960,enabled=true,height=0) {
  const {series,day,end,unit,anchor,log} = plot;
  const f=enabled ? plot.forecast : [];
  const values=series.flatMap(a=>a.map(p=>p.rate));
  if(anchor) values.push(anchor);
  for(const p of f) values.push(p.low,p.high,p.astra,p.opus);
  if(!values.length) return '';
  const W=Math.max(240,Math.round(width)), small=W<560, H=height || (small?235:282);
  const L=52,R=W-16,T=26,B=H-29;
  const min=Math.min(...values), max=Math.max(...values);
  const lo=log?Math.log(min*.9):0, hi=log?Math.log(max*1.1):Math.ceil(max/10)*10;
  const X=d=>L+(R-L)*(d-1)/(end-1);
  const Y=v=>B-(B-T)*((log?Math.log(v):v)-lo)/(hi-lo);
  const path=(a,key)=>a.map((p,i)=>(i?'L':'M')+X(p.day).toFixed(2)+','+Y(p[key]).toFixed(2)).join('');
  const step=Math.max(10,Math.ceil(hi/80)*10);
  const ticks=log ? Array.from({length:5},(_,i)=>Math.exp(lo+i*(hi-lo)/4)) :
    Array.from({length:Math.floor(hi/step)},(_,i)=>(i+1)*step);
  let s=`<svg class="chart" role="img" aria-label="${unit} by league day${f.length?', including Astra and Opus predictions':''}" viewBox="0 0 ${W} ${H}">`;
  for(const v of ticks){
    s+=`<path d="M${L},${Y(v)}H${R}" stroke="var(--grid)"/><text x="${L-6}" y="${Y(v)+4}" text-anchor="end">${+v.toPrecision(3)}</text>`;
  }
  const days=end===21?[1,7,14,21]:small?[1,14,30,45,60]:[1,7,14,21,28,42,60];
  for(const d of days) s+=`<text x="${X(d)}" y="${B+20}" text-anchor="middle">${d===1?'Day 1':d}</text>`;
  if(day<=end) s+=`<path d="M${X(day)},${T}V${B}" stroke="var(--accent)" stroke-dasharray="3 3"/><text x="${X(day)}" y="15" text-anchor="middle" class="lab">Day ${day}</text>`;
  if(f.length) s+=`<path data-band="" d="${path(f,'low')+path([...f].reverse(),'high').replace('M','L')}Z" fill="#b68aff" opacity=".17"/>`;
  for(const i of [1,2,0]) s+=`<path d="${path(series[i],'rate')}" fill="none" stroke="${colors[i]}" stroke-width="${i?1.45:2.5}" stroke-linejoin="round"/>`;
  if(f.length) for(const [key,label,color,dash] of models){
    const p=peak(f,key);
    s+=`<path data-model="${key}" d="${path(f,key)}" fill="none" stroke="${color}" stroke-dasharray="${dash}" stroke-width="2.3"/><circle cx="${X(p.day)}" cy="${Y(p[key])}" r="3.6" fill="var(--surface)" stroke="${color}" stroke-width="2"><title>${label} peak ${price(p[key])} on day ${p.day}</title></circle>`;
  }
  if(anchor && day<=end) s+=`<circle cx="${X(day)}" cy="${Y(anchor)}" r="4" fill="var(--accent)"/>`;
  const dx=(R-L)/(end-1);
  for(let d=1;d<=end;d++) s+=`<rect data-day="${d}" x="${X(d)-dx/2}" y="${T}" width="${dx}" height="${B-T}" fill="transparent"><title>${readDay(plot,d,enabled)}</title></rect>`;
  return s+'</svg>';
}
