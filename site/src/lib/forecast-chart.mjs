import { project, peak, dateFor, MODELS } from './forecast.mjs';

const price = v => Number(v.toPrecision(4)).toLocaleString('en-US',{maximumSignificantDigits:4});
const pct = v => (v>=0?'+':'−')+Math.abs(v).toFixed(Math.abs(v)<10?1:0)+'%';
const STYLE = {astra:['#c497ff','9 4'],opus:['#edcaff','3 4'],neon:['#72d3e6','12 3 2 3']};
export const models = MODELS.map(m=>[m.meta.key,m.meta.label,...(STYLE[m.meta.key]||['#c497ff','6 3'])]);
const names = ['This league','Forbidden Rites','Runes of Aldur'];
const colors = ['var(--accent)','var(--chart-1)','var(--chart-2)'];

// past: [{name, points}] used for the forecasts, the shading and the hover panel (defaults to the drawn past leagues).
export function makePlot(series, day, end, unit, start, anchor, log=true, past=null) {
  const pastList = past || series.slice(1).map((points,i)=>({name:names[i+1],points}));
  const forecast = project(series,end,anchor,day,pastList.map(p=>p.points));
  return {series:series.map(a=>a.filter(p=>p.day<=end)),day,end,unit,start,anchor,log,forecast,
    past:pastList.map(p=>({name:p.name,points:p.points.filter(q=>q.day<=end)}))};
}

export function summary(plot) {
  const {forecast:f,unit,start} = plot;
  if (!f.length) return 'Forecast unavailable for this time range or price history.';
  return models.map(([key,label])=>{
    const p=peak(f,key);
    const edge=p.day===f.at(-1).day ? ' · last day shown' : '';
    return `<span class="estimate"><b class="${key}">${label}</b> <strong>${price(p[key])} ${unit}</strong> · Day ${p.day} · ${dateFor(start,p.day)}${edge}</span>`;
  }).join('');
}

// Geometry shared by render() and the hover layer.
export function layout(plot,width=960,enabled=true,height=0) {
  const {series,end,anchor,log} = plot;
  const f=enabled ? plot.forecast : [];
  const values=series.flatMap(a=>a.map(p=>p.rate));
  if(anchor) values.push(anchor);
  for(const p of f) values.push(p.low,p.high,...models.map(([k])=>p[k]));
  if(!values.length) return null;
  const W=Math.max(240,Math.round(width)), small=W<560, H=height || (small?235:282);
  const L=52,R=W-16,T=26,B=H-29;
  const min=Math.min(...values), max=Math.max(...values);
  const lo=log?Math.log(min*.9):0, hi=log?Math.log(max*1.1):Math.ceil(max/10)*10;
  const X=d=>L+(R-L)*(d-1)/(end-1);
  const Y=v=>B-(B-T)*((log?Math.log(v):v)-lo)/(hi-lo);
  return {W,H,L,R,T,B,X,Y,lo,hi,small,f};
}

export function render(plot,width=960,enabled=true,height=0) {
  const g=layout(plot,width,enabled,height);
  if(!g) return '';
  const {series,day,end,unit,anchor,log} = plot;
  const {W,H,L,R,T,B,X,Y,lo,hi,small,f}=g;
  const path=(a,key)=>a.map((p,i)=>(i?'L':'M')+X(p.day).toFixed(2)+','+Y(p[key]).toFixed(2)).join('');
  const step=Math.max(10,Math.ceil(hi/80)*10);
  const ticks=log ? Array.from({length:5},(_,i)=>Math.exp(lo+i*(hi-lo)/4)) :
    Array.from({length:Math.floor(hi/step)},(_,i)=>(i+1)*step);
  let s=`<svg class="chart" data-hover data-w="${W}" data-h="${H}" data-enabled="${enabled?1:0}" role="img" aria-label="${unit} by league day${f.length?', including '+models.map(m=>m[1]).join(', ')+' predictions':''}. Hover or drag for each day's prices." viewBox="0 0 ${W} ${H}">`;
  for(const v of ticks){
    s+=`<path d="M${L},${Y(v)}H${R}" stroke="var(--grid)"/><text x="${L-6}" y="${Y(v)+4}" text-anchor="end">${+v.toPrecision(3)}</text>`;
  }
  const days=end===21?[1,7,14,21]:small?[1,14,30,45,60]:[1,7,14,21,28,42,60];
  for(const d of days) s+=`<text x="${X(d)}" y="${B+20}" text-anchor="middle">${d===1?'Day 1':d}</text>`;
  if(day<=end) s+=`<path d="M${X(day)},${T}V${B}" stroke="var(--accent)" stroke-dasharray="3 3"/><text x="${X(day)}" y="15" text-anchor="middle" class="lab">Day ${day}</text>`;
  if(f.length) s+=`<path data-band="" d="${path(f,'low')+path([...f].reverse(),'high').replace('M','L')}Z" fill="#b68aff" opacity=".17"/>`;
  for(const i of [1,2,0]) if(series[i]?.length) s+=`<path d="${path(series[i],'rate')}" fill="none" stroke="${colors[i]}" stroke-width="${i?1.45:2.5}" stroke-linejoin="round"/>`;
  if(f.length) for(const [key,label,color,dash] of models){
    const p=peak(f,key);
    s+=`<path data-model="${key}" d="${path(f,key)}" fill="none" stroke="${color}" stroke-dasharray="${dash}" stroke-width="2.3"/><circle cx="${X(p.day)}" cy="${Y(p[key])}" r="3.6" fill="var(--surface)" stroke="${color}" stroke-width="2"/>`;
  }
  if(anchor && day<=end) s+=`<circle cx="${X(day)}" cy="${Y(anchor)}" r="4" fill="var(--accent)"/>`;
  s+=`<g class="hover-layer" pointer-events="none"></g><rect class="hover-target" x="${L}" y="${T}" width="${R-L}" height="${B-T}" fill="transparent"/>`;
  return s+'</svg>';
}

// League day under a pointer position, for an svg made by render().
export function dayAt(plot,svg,clientX) {
  const W=+svg.dataset.w, box=svg.getBoundingClientRect();
  const x=(clientX-box.left)*W/box.width, L=52, R=W-16;
  return Math.max(1,Math.min(plot.end,Math.round(1+(x-L)/(R-L)*(plot.end-1))));
}

// Crosshair and dots for one day.
export function hoverMarks(plot,svg,day) {
  const g=layout(plot,+svg.dataset.w,svg.dataset.enabled==='1',+svg.dataset.h);
  if(!g) return '';
  const {X,Y,T,B,f}=g;
  let s=`<path d="M${X(day)},${T}V${B}" stroke="var(--soft)" stroke-width="1"/>`;
  plot.series.forEach((a,i)=>{
    const p=a.find(p=>p.day===day);
    if(p) s+=`<circle cx="${X(day)}" cy="${Y(p.rate)}" r="3.4" fill="${colors[i]}" stroke="var(--surface)" stroke-width="1.5"/>`;
  });
  const p=f.find(p=>p.day===day);
  if(p && day>plot.day) for(const [key,,color] of models) s+=`<circle cx="${X(day)}" cy="${Y(p[key])}" r="3.4" fill="${color}" stroke="var(--surface)" stroke-width="1.5"/>`;
  if(day===plot.day && plot.anchor) s+=`<circle cx="${X(day)}" cy="${Y(plot.anchor)}" r="5" fill="none" stroke="var(--accent)" stroke-width="1.5"/>`;
  return s;
}

const row=(swatch,label,value,extra='')=>`<span class="k">${swatch}${label}</span><span class="v">${value}</span><span class="x">${extra}</span>`;
const sw=(color,dash)=>`<i style="border-top:2px ${dash?'dashed':'solid'} ${color}"></i>`;

// HTML for the hover panel.
export function detail(plot,day,enabled=true) {
  const {unit,start,anchor}=plot;
  const now=anchor ?? plot.series[0]?.find(p=>p.day===plot.day)?.rate;
  let s=`<div class="tip-head"><b>Day ${day}</b> · ${dateFor(start,day)}<span>${unit}</span></div><div class="tip-grid">`;
  const own=plot.series[0]?.find(p=>p.day===day);
  if(own) s+=row(sw(colors[0]),'This league',price(own.rate),now && day!==plot.day?pct(100*(own.rate/now-1))+' vs now':'daily');
  if(day===plot.day && anchor) s+=row(sw(colors[0]),'Latest hourly',price(anchor),'forecast start');
  const p=enabled && plot.forecast.find(p=>p.day===day);
  if(p && day>plot.day){
    s+=`<span class="sep">Forecast from ${price(now)} on day ${plot.day}</span>`;
    for(const [key,label,color] of models) s+=row(sw(color,1),label,price(p[key]),pct(100*(p[key]/now-1)));
    s+=row(`<i class="band"></i>`,'Past leagues',price(p.low)+'–'+price(p.high),`${p.n} leagues, from today`);
  }
  const past=(plot.past||[]).map(l=>[l.name,l.points.find(q=>q.day===day)]).filter(([,q])=>q);
  if(past.length){
    s+=`<span class="sep">Same day in past leagues</span>`;
    for(const [name,q] of past){
      const i=names.indexOf(name);
      s+=row(i>0?sw(colors[i]):'<i class="off"></i>',name,price(q.rate),'');
    }
  }
  return s+'</div>';
}
