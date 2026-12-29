import { ix } from './talk.mjs';
let bad=0, n=0; const P=A.parts(ix); const T=(c,m)=>{ if(!c){bad++; console.log('✗',m);} };
for (const use of ['gaming','work']) for (const extra of [{}, {white:1}, {have:['case']}, {have:['gpu']}, {have:['gpu'],ig:1}, {cpu:{tier:7}}, {cpu:{brand:'amd'}}, {gpu:'rtx4060ti'}]) for (let b=5000;b<=30000;b+=250) {
  const r=A.build(ix,{budget:b,use,...extra}); if(!r.kit) { T(r.none||r.short>0,'no answer '+b); continue; } n++;
  for (const k of [r.kit,r.up,r.down].filter(Boolean)) { const l=k.list, c=l.cpu?.[0], m=l.mobo?.[0], ram=l.ram?.[0], g=l.gpu?.[0], ps=l.psu?.[0], cs=l.case?.[0], co=l.cool?.[0];
    T(c.socket===m.socket,'socket'); T(ram.ddr===m.ddr,'ddr'); T(m.grade>1||c.gen<=12,'h610'); T(!c.key.match(/^14[79]00/)||m.grade===3,'vrm'); if(cs) T(cs.atx||!m.atx,'case size'), T(cs.rad>=(co?.rad||0),'radiator'), T(!g||g.score<200||cs.len>=345,'gpu length'); if(ps) T(ps.watt>=(g?g.psu:450),'watts '+g?.key); T(extra.ig?c.ig:true,'igpu'); T(g||extra.have?.includes('gpu'),'needs gpu');
    T(A.items(k).reduce((a,x)=>a+x.p.price*x.q,0)===k.total,'sum'); T(A.items(k).every(x=>x.p.stock==='available'),'stock'); }
  T(r.kit.total<=b,'over budget'); if(r.up) T(r.up.total>b,'up'); if(r.down) T(r.down.total<r.kit.total,'down'); }
console.log('kits',n,'bad',bad);
