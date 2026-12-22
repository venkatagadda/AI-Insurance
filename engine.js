// Decimal product in cents. Round once at each priced state, ties to even.
function centsProduct(...values){
 let n=100n,d=1n
 for(const v of values){
   const [a,b='']=String(v).split('.')
   n*=BigInt(a+b)
   d*=10n**BigInt(b.length)
 }
 const q=n/d,rest=2n*(n%d)
 return Number(q+BigInt(rest>d||rest===d&&q%2n===1n))
}
const cent=n=>Math.round(n*100)
const factors=Object.keys(book.factors)
const columns=attrs.slice(1)
const bridge=['Exposure impact $',...columns.map(k=>k+' rate $'),...columns.map(k=>k+' selection impact $')]
const presets=i=>Object.fromEntries([...factors.map(k=>[k,book.factors[k][i]]),['Level',book.levels[i]]])
const classify=(d,b)=>bands.find(([,p,m])=>Math.abs(d)*100>=b*p||Math.abs(d)>=100*m)?.[0]||'Low'
const rc='Rate only materiality', pureCount=r=>r.filter(x=>x[rc]==='Critical').length
const original=rows.slice()
let imported=false
let activeCase={plan:presets(1),cap:null}
function price(x,plan,before=false){
 return centsProduct(book.base,term(x,'Exposure',before),...columns.map(k=>plan[k+': '+term(x,k,before)]),plan.Level)
}
function reprice(code,terms,segment){
 const x={[id]:code,Segment:segment,terms,Terms:attrs.map(k=>(k==='Tier'?'Risk tier':k)+' '+terms[k].join(' → ')).join(' · ')}
 const f=columns.map(k=>book.factors[k+': '+term(x,k,true)][0])
 const start=price(x,presets(0),true)
 let last=start
 const step=k=>{
   const next=centsProduct(book.base,term(x,'Exposure'),...f)
   x[k]=(next-last)/100
   last=next
 }
 step(bridge[0])
 const fixed=last
 for(const before of [true,false]){
   columns.forEach((k,i)=>{
     f[i]=book.factors[k+': '+term(x,k,before)][1]
     step(k+(before?' rate $':' selection impact $'))
   })
   if(before){
     x[rate]=(last-fixed)/100
     x['Rate only %']=percent(100*(last-fixed)/fixed)
     x[rc]=classify(last-fixed,fixed)
   }
 }
 x[old]=start/100
 x[cur]=last/100
 x[delta]=(last-start)/100
 x['Change %']=percent(100*(last-start)/start)
 x[mat]=classify(last-start,start)
 const biggest=bridge.slice().sort((a,b)=>Math.abs(x[b])-Math.abs(x[a]))[0]
 x['Largest driver']=x[biggest]?biggest:'None'
 x['Largest driver impact $']=x[biggest]
 sc.forEach((s,i)=>{
   const value=price(x,presets(i+2))
   x[key(s)]=value/100
   x[s+' change vs current $']=(value-last)/100
   x[s+' change vs current %']=percent(100*(value-last)/last)
   x[s+' materiality']=classify(value-last,last)
 })
 if(last-start!==bridge.reduce((s,k)=>s+cent(x[k]),0)||last!==price(x,presets(1)))throw Error(code+' did not reconcile.')
 return x
}
function audit(r){
 return r.every(x=>{
   const rebuilt=reprice(x[id],x.terms,x.Segment)
   return [old,cur,rate,delta,...sc.map(key),...bridge,rc,mat,...sc.map(s=>s+' materiality')].every(k=>x[k]===rebuilt[k])
 })
}
function simulate({plan,cap},r=rows){
 const items=r.map(x=>{
   const uncapped=price(x,plan)
   const ceiling=cap===null?uncapped:centsProduct(x[old],+((100+cap)/100).toFixed(4))
   const final=Math.min(uncapped,ceiling),diff=final-cent(x[cur])
   return {x,uncapped:uncapped/100,amount:final/100,cut:(uncapped-final)/100,diff:diff/100,grade:classify(diff,cent(x[cur]))}
 })
 const out={items,total:sum('amount',items),net:sum('diff',items),cut:sum('cut',items),capped:items.filter(i=>i.cut).length,
   higher:items.filter(i=>i.diff>0).length,lower:items.filter(i=>i.diff<0).length,same:items.filter(i=>!i.diff).length}
 return out
}
function planLabel({plan,cap}){
 const changes=Object.keys(plan).filter(k=>plan[k]!==presets(1)[k]).map(k=>k+' '+presets(1)[k]+' → '+plan[k])
 return (changes.join(' · ')||'New factors')+' · '+(cap===null?'No cap':cap+'% maximum increase vs old premium')
}
function caseText(spec,r=rows){
 const a=simulate(spec,r)
 return 'Hypothetical · '+countLabel(r.length)+' · '+planLabel(spec)+'\n'+money(sum(cur,r))+' → '+money(a.total)+' ('+money(a.net)+', '+pct(a.net/sum(cur,r))+' vs new). '+a.higher+' higher, '+a.lower+' lower, '+a.same+' unchanged. '+a.capped+' capped ('+money(a.cut)+' removed). New terms fixed. Human review required.'
}
function fixedTermsQuestion(t,ids){
 if(!/hold(?:ing)? |held |keep(?:ing)? |fixed |constant |unchanged (?:policy )?terms|(?:terms|coverage|exposure|deductible|tier|territory) (?:were |are |is |was |remained )?(?:constant|fixed)|like.for.like/.test(t))return null
 if(!/critical|material|how many|what if|simulate|total|net movement|premium impact/.test(t)||/scenario|factor|cap\b/.test(t))return null
 const fixed=/all (?:policy )?(?:terms|selections|attributes)|like.for.like|policy terms/.test(t)?attrs:attrs.filter(k=>t.includes(k.toLowerCase()))
 if(!fixed.length)return null
 const subset=rows.filter(x=>(!ids.length||ids.includes(x[id]))&&(!groups.some(g=>t.includes(g.toLowerCase()))||t.includes(x.Segment.toLowerCase())))
 if(!subset.length)return 'No matching policies.'
 const results=subset.map(x=>{
   const terms=Object.fromEntries(attrs.map(k=>[k,[term(x,k,true),term(x,k,fixed.includes(k))]]))
   return reprice(x[id],terms,terms.Territory[1])
 })
 const matches=results.filter(x=>t.includes('critical')?x[mat]==='Critical':t.includes('material')?x[mat]!=='Low':true)
 return keep(subset.filter(x=>matches.some(y=>x[id]===y[id])),'Hypothetical · held at old values · '+fixed.join(', ')+'. Other terms use new values.\n'+priceSummary(results)+' vs old. '+critical(results)+' critical across '+countLabel(results.length)+'.'+(matches.length!==results.length?'\n'+countLabel(matches.length)+' match · '+idsOf(matches):'')+'\nFollow-ups use the selected policies at actual terms. Human review required.')
}
function customRequest(t,ids){
 const held=fixedTermsQuestion(t,ids)
 if(held!==null)return held
 if(!/\d/.test(t)&&/\bcap(?:ped)?\b/.test(t)&&/how many|show|which|affected|who|impact|what is|what was/.test(t))t+=' capped custom scenario'
 const selected=ids.length?rows.filter(x=>ids.includes(x[id])):rows
 if(/(?:custom|my|active) (?:plan|scenario|simulation)|scenario lab/.test(t)){
   if(!activeCase)return 'Correct the highlighted scenario inputs first.'
   const subset=selected.filter(x=>!groups.some(g=>t.includes(g.toLowerCase()))||t.includes(x.Segment.toLowerCase()))
   if(!subset.length)return 'No matching policies in this group.'
   if(/by segment|per segment|each segment|by territory/.test(t))return keep(subset,groups.map(g=>[g,subset.filter(x=>x.Segment===g)]).filter(([,r])=>r.length).map(([g,r])=>g+' · '+caseText(activeCase,r)).join('\n\n'))
   let items=simulate(activeCase,subset).items
   const key=t.includes('capped')||t.includes('hit the cap')?'capped':/pay more|increase|higher/.test(t)?'higher':/pay less|decrease|lower/.test(t)?'lower':/unchanged|same/.test(t)?'unchanged':t.includes('critical')?'critical':''
   if(key)items=items.filter(i=>({capped:i.cut>0,higher:i.diff>0,lower:i.diff<0,unchanged:i.diff===0,critical:i.grade==='Critical'}[key]))
   const rank=t.match(/(?:top|most|biggest|largest|highest)(?: (\d+))?/)
   if(rank){
     const score=i=>(key==='capped'?i.cut:key==='higher'?i.diff:key==='lower'?-i.diff:Math.abs(i.diff))*(/percent|%/.test(t)?1/i.x[cur]:1)
     items=items.sort((a,b)=>score(b)-score(a)).slice(0,Number(rank[1]||1))
   }
   const lead=(key||rank?countLabel(items.length)+' '+(rank?'ranked by '+(key==='capped'?'cap reduction':'absolute movement')+' ':'')+key+(key==='capped'?' against old premium.\n':' vs new.\n'):'')
   return keep(items.map(i=>i.x),lead+caseText(activeCase,subset)+(/list|show|which|who/.test(t)||rank?'\n'+items.map(i=>i.x[id]+' '+money(i.amount)+' ('+money(i.diff)+', '+pct(i.diff/i.x[cur])+')'+(i.cut?' · cap reduction '+money(i.cut):'')).join('\n'):''))
 }
 const capped=/\bcap(?:s|ping|ped)?\b|maximum (?:premium )?increase|limit (?:the )?(?:premium )?increase/.test(t)
 const named=factors.filter(k=>new RegExp('\\b'+k.split(': ')[1].toLowerCase()+'\\b').test(t))
 const adjust=(/factor|multiplier|elevated|preferred|standard tier/.test(t)||named.length&&/from \d+(?:\.\d+)? to \d|to \d\.\d/.test(t))&&/\d/.test(t)&&/what if|simulate|set |adjust|reduce|decrease|increase|change |to \d|lower |raise /.test(t)&&!/how many|which polic|used?|what (?:was|is) (?:the )?(?:old|new)|compared/.test(t)
 if(!adjust&&!capped)return null
 if(/(?:what if|reduce|cut|set|change)/.test(t)&&/coastal/.test(t)&&/elevated/.test(t)&&!ids.length){
   const x=t.match(/coastal(?: territory)?(?: factor)? (?:to |at |is |from 1\.62 to )?(\d+(?:\.\d{1,4})?)(?=\s|,|$)/)
   const y=t.match(/(reduce|decrease|cut|lower|raise|increase) (?:the )?elevated(?: risk)?(?: tier)?(?: factor)? (?:by )?(\d+(?:\.\d{1,2})?)%/)
   const z=t.match(/(?:cap|maximum increase)(?: (?:the |premium )?increases?)? (?:at |to |of )?(\d+(?:\.\d{1,2})?)%|(\d+(?:\.\d{1,2})?)% (?:increase )?cap/)
   if(x&&y&&(!capped||z)&&named.length===2&&!/except|exclude|only |scenario [ab]\b/.test(t)){
     const spec={plan:presets(1),cap:capped?+(z[1]||z[2]):null}
     spec.plan['Territory: Coastal']=+x[1]
     spec.plan['Tier: Elevated']=+(spec.plan['Tier: Elevated']*(1+(/raise|increase/.test(y[1])?1:-1)*Number(y[2])/100)).toFixed(4)
     if(spec.cap<=100&&Object.values(spec.plan).every(v=>v>=.1&&v<=3)){
       if(typeof document!=='undefined')loadPlan(spec)
       else activeCase=spec
       return keep(rows.slice(),caseText(spec)+'\nSee Scenario lab for all policy effects.')
     }
   }
 }
 const tip='Use Scenario lab for combined edits. For one change, try “Set Coastal factor to 1.40”, “Reduce Elevated tier by 5%” or “Cap increases at 20%”.'
 if(ids.length||named.length>1||capped&&named.length||/these|those|except|exclude|only |scenario [ab]\b/.test(t))return tip
 const spec={plan:presets(1),cap:null}
 if(capped){
   const p=t.match(/(\d+(?:\.\d{1,2})?)%/)
   if(!p||+p[1]>100||/-\d|decrease|vs new|from new/.test(t)||(t.match(/\d+(?:\.\d+)?/g)||[]).length!==1)return tip
   spec.cap=Number(p[1])
 }else{
   if(named.length!==1)return tip
   const k=named[0], s=t.replace(k.split(': ')[1].toLowerCase(),'')
   const numbers=s.match(/-?\d+(?:\.\d+)?%?/g)||[]
   if(numbers.length===2&&/from \d+(?:\.\d+)? to \d/.test(s)){
     if(Number(numbers.shift())!==spec.plan[k])return 'The new '+k+' factor is '+spec.plan[k]+'. Check the starting value.'
   }
   if(numbers.length!==1)return tip
   const part=numbers[0]
   let v=parseFloat(part)
   if(part.endsWith('%')){
     if(!/reduce|lower|cut|decrease|increase|raise|-\d/.test(t)||/to \d+(?:\.\d+)?%/.test(t))return tip
     v=spec.plan[k]*(1+(/reduce|lower|cut|decrease/.test(t)?-Math.abs(v):v)/100)
   }else if(!/(?:to |at |of |= |is |was |were |be |from |factor )\d/.test(s)||/by \d/.test(s))return tip
   v=+v.toFixed(4)
   if(!(v>=.1&&v<=3))return 'Choose a multiplier from 0.1 through 3.'
   spec.plan[k]=v
 }
 if(typeof document!=='undefined')loadPlan(spec)
 else activeCase=spec
 return keep(rows.slice(),caseText(spec)+'\nSee Scenario lab for each policy. Each request starts from new rates.')
}
function criticalGap(r){
 const extra=r.filter(x=>x[mat]==='Critical'&&x[rc]!=='Critical')
 const reverse=r.filter(x=>x[mat]!=='Critical'&&x[rc]==='Critical')
 return critical(r)+' critical observed · '+pureCount(r)+' critical from rating alone.\n'+
   (extra.length?'Critical only on observed movement\n'+extra.map(x=>x[id]+' · '+bridge.filter(k=>!k.includes(' rate ')&&x[k]).map(k=>k.slice(0,-2)+' '+money(x[k])).join(', ')).join('\n'):'No additional observed cases.')+
   (reverse.length?'\nCritical only on rating movement · '+idsOf(reverse):'')
}
function executive(r=rows){
 const by=[...new Set(r.map(x=>x.Segment))].map(g=>[g,r.filter(x=>x.Segment===g)])
 const [g,z]=by.sort((a,b)=>Math.abs(sum(delta,b[1]))-Math.abs(sum(delta,a[1])))[0]
 const other=sum(delta,r)-sum(rate,r)
 return 'Synthetic portfolio · '+countLabel(r.length)+'\n'+priceSummary(r)+'. The rating update accounts for '+money(sum(rate,r))+'. Exposure and selections account for '+money(other)+'.\n'+criticalGap(r)+'\n'+g+' has the largest absolute segment movement at '+money(sum(delta,z))+' ('+pct(sum(delta,z)/sum(old,z))+').\n'+scenarioSummary(r,'Alternatives')+(activeCase?'\n'+caseText(activeCase,r):'')
}
const headerRow=['Policy ID','Segment',...metaNames,...['old','new'].flatMap(side=>[...attrs.map(k=>(k==='Tier'?'Risk tier':k)+' ('+side+')'),side==='old'?old:cur])]
const inputRow=x=>[x[id],x.Segment,...metaNames.map(k=>x[k]),...[0,1].flatMap(i=>[...attrs.map(k=>x.terms[k][i]),x[i?cur:old].toFixed(2)])]
function csvRows(text){
 const lines=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/)
 if(lines.length<2||lines.length>1000)throw Error('Use 1–999 policy rows and one header.')
 const split=line=>line.split(',').map(v=>v.trim().replace(/^"([^"]*)"$/,'$1').trim())
 const headers=split(lines.shift())
 if(headers.length!==headerRow.length||!headerRow.every(k=>headers.includes(k)))throw Error('Use the exact headers in the template. Leave premium cells empty to calculate them.')
 const seen=new Set()
 return lines.map((line,i)=>{
   const values=split(line)
   const err=reason=>{throw Error('Row '+(i+2)+' · '+reason)}
   if(values.length!==headers.length)err('Check column count and remove thousands separators.')
   const fields=Object.fromEntries(headers.map((h,j)=>[h,values[j]]))
   const code=fields[id]
   if(!/^SYN-\d{3}$/.test(code)||code==='SYN-000'||seen.has(code))err('Use unique IDs from SYN-001 through SYN-999.')
   seen.add(code)
   const terms=Object.fromEntries(attrs.map(k=>[k,['old','new'].map(side=>{
     const h=(k==='Tier'?'Risk tier':k)+' ('+side+')',v=fields[h]
     if(k==='Exposure'){
       if(!/^\d+(\.\d{1,4})?$/.test(v)||+v<.01||+v>10000)err(h+' must be 0.01–10000 with up to four decimals.')
       return Number(v)
     }
     if(!factors.includes(k+': '+v))err('Invalid '+h+'. See the factor table.')
     return k==='Deductible'||k==='Limit'?Number(v):v
   })]))
   if(fields.Segment!==terms.Territory[1])err('Segment must match new territory.')
   const x=reprice(code,terms,fields.Segment)
   if(book.auto)Object.assign(x,validateCar(fields,terms,err))
   for(const k of [old,cur])if(fields[k]&&(!/^\d+(\.\d{1,2})?$/.test(fields[k])||Number(fields[k])!==x[k]))err(k+' fails reconciliation. Expected '+money(x[k])+'.')
   return x
 })
}
