// Small word-level neural language model, trained by train_caption.py.
// Constrain each next token to sentences licensed by that fact type.
// Substitute every fact from the calculator only after decoding.
const captionModel=CAPTION_MODEL
function sentence(kind,slots){
 const {corpus,words,output,weights,bias}=captionModel
 let candidates=corpus[kind].map(line=>line.split(' '))
 const kinds=Object.keys(corpus),prefix=['<start>','<start>']
 for(let i=0;i<40;i++){
   const features=[kinds.indexOf(kind),kinds.length+words.indexOf(prefix[prefix.length-2]),kinds.length+words.length+words.indexOf(prefix[prefix.length-1])]
   const hidden=bias[0].map((v,j)=>Math.tanh(features.reduce((s,k)=>s+weights[0][k][j],v)))
   function score(token){
     const k=output.indexOf(words.indexOf(token))
     return hidden.reduce((s,h,j)=>s+h*weights[1][j][k],bias[1][k])
   }
   const options=Array.from(new Set(candidates.map(line=>line[i])))
   const selected=options.sort((a,b)=>score(b)-score(a))[0]
   prefix.push(selected)
   candidates=candidates.filter(line=>line[i]===selected)
   if(candidates.some(line=>line.length===i+1))break
 }
 return prefix.slice(2).join(' ').replace(/@([a-zA-Z]+)/g,(_,k)=>String(slots[k]))
}
function localNarrative(r,includePlans=false){
 if(!r?.length)return ''
 const amount=cent(sum(delta,r)),model=cent(sum(rate,r)),other=amount-model
 const slots={change:money(Math.abs(amount)/100),new:money(sum(cur,r)),count:r.length===1?r[0][id]:countLabel(r.length),
   rate:money(model/100),other:money(other/100),observed:critical(r),pure:pureCount(r)}
 const out=['scope',amount>0?'up':amount<0?'down':'flat']
 const contributions=bridge.map(k=>[k,cent(sum(k,r))]).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
 const [driver,top]=contributions[0]
 if(top){
   slots.driver=driver.replace(/ (?:impact )?\$$/,'').toLowerCase()
   slots.amount=money(top/100)
   out.push('driver')
 }
 if(amount||model){
   const noSelection=contributions.every(([k,n])=>k.includes(' rate ')||!n)
   out.push(!model?'terms':noSelection?'model':'mixed')
 }
 if(r.length>1)out.push('severity')
 const segments=[...new Set(r.map(x=>x.Segment))].map(g=>[g,sum(delta,r.filter(x=>x.Segment===g))]).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
 if(segments.length>1){
   slots.segment=segments[0][0];slots.net=money(segments[0][1]);out.push('concentration')
 }
 if(includePlans){
   const gap=cent(sum(key(sc[0]),r))-cent(sum(key(sc[1]),r))
   Object.assign(slots,{lower:gap>0?'B':'A',higher:gap>0?'A':'B',gap:money(Math.abs(gap)/100),upA:scenario(sc[0],r)[4],upB:scenario(sc[1],r)[4]})
   if(gap)out.push('options')
   out.push('burden')
 }
 return 'Local AI draft · constrained to calculated facts\n'+out.map(k=>sentence(k,slots)).join(' ')+' Verify before use.'
}
