import {daily, project, median} from './forecast.mjs';

export function holdouts(leagues) {
  const past=['Forbidden Rites','Runes of Aldur'];
  const errors=[];
  for (const [item,quote] of [['divine','chaos'],['divine','exalted'],['chaos','exalted']]) {
    const series=past.map(l=>{
      const pairs=leagues?.[l]?.items?.[item]?.pairs || [];
      const h=pairs.find(p=>p.id===quote)?.history || [];
      return daily(h,Math.min(...h.map(p=>Date.parse(p.timestamp))));
    });
    for (const [i,target] of series.entries()){
      // Only the other league is visible beyond d. Test days overlap.
      for(let d=4;d<=55;d++){
        const observed=target.filter(p=>p.day<=d);
        const last=observed.at(-1)?.rate;
        const result=project([observed,series[1-i]],60,last,d);
        for(const h of [1,3,7,14,30]){
          if(d+h>60) continue;
          const actual=target.find(p=>p.day===d+h)?.rate;
          if(!actual || !result[h] || observed.at(-1)?.day!==d) continue;
          const {astra,opus}=result[h];
          errors.push({item,quote,h,errors:[astra,opus,last].map(v=>100*Math.abs(v/actual-1))});
        }
      }
    }
  }
  return errors;
}
export function scores(rows) {
  return [0,1,2].map(i=>median(rows.map(r=>r.errors[i])).toFixed(1));
}
