// Personal auto fields are separate from the rating model version.
const metaNames=book.auto?['Make','Model','Model year','Old annual miles','New annual miles']:[]
function validateCar(fields,terms,err){
 const meta={}
 for(const k of ['Make','Model']){
   const v=fields[k]
   if(!/^[a-z0-9][a-z0-9 .-]{0,35}$/i.test(v))err('Invalid vehicle '+k.toLowerCase()+'.')
   meta[k]=v
 }
 if(!/^\d{4}$/.test(fields['Model year'])||+fields['Model year']<1950||+fields['Model year']>2027)err('Model year must be 1950–2027.')
 meta['Model year']=Number(fields['Model year'])
 for(const [i,k] of ['Old annual miles','New annual miles'].entries()){
   if(!/^\d{1,6}$/.test(fields[k]))err('Use whole annual miles up to 999,999.')
   const miles=meta[k]=Number(fields[k])
   const band=miles<7500?'Light':miles<15000?'Typical':'Heavy'
   if(terms.Mileage[i]!==band)err(k+' should have a '+band+' mileage band.')
 }
 return meta
}
function describeCar(x){
 const d=term(x,'Discount'),factor=book.factors['Discount: '+d][1]
 return x['Model year']+' '+x.Make+' '+x.Model+' · '+term(x,'Vehicle')+' · '+num(x['New annual miles'])+' annual miles\n'+
 'Limit '+money(term(x,'Limit'))+' · Deductible '+money(term(x,'Deductible'))+' · '+(d==='None'?'No discount':d+' discount ('+num(100*(1-factor))+'%)')
}
function autoWords(t){
 return t.replace(/\b(?:auto(?: policy)?|a u t o|car number|vehicle number)\s*[-# ]?\s*(?=\d{1,3}\b)/g,'syn ')
  .replace(/\b(?:car|vehicle|auto|body) (?:types?|classes?|styles?)\b/g,'vehicle')
  .replace(/\b(?:vehicle model year|year of manufacture)\b/g,'model year')
  .replace(/\b(?:coverage|liability|policy) limits?\b/g,'limit')
  .replace(/\b(?:sports? utility vehicles?|s\.? ?u\.? ?v\.?s?)\b/g,'suv')
  .replace(/\b(?:pick[ -]?up(?: trucks?)?|trucks?)s?\b/g,'pickup')
  .replace(/\bsedans\b/g,'sedan').replace(/\bhatchbacks\b/g,'hatchback')
  .replace(/\bsafe[ -]driver\b/g,'safe driver').replace(/\bbundled\b/g,'bundle')
  .replace(/\bhigh[ -]mileage\b/g,'heavy mileage').replace(/\blow[ -]mileage\b/g,'light mileage')
  .replace(/\b(?:vehicles|cars|autos)\b/g,'policies')
}
function autoField(t,M,stat=false){
 if(/premium|impact|effect|contribut|attribut|severity|scenario|ratio|factor|change|rate only|rating|increase|decrease/.test(t))return null
 const before=/\bold\b/.test(t)
 if(/annual miles|mileage|miles driven/.test(t))return field((before?'Old':'New')+' annual miles',x=>x[before?'Old annual miles':'New annual miles'],num)
 if(/\blimit\b/.test(t))return field((before?'Old':'New')+' coverage limit',x=>term(x,'Limit',before))
 if(/model year/.test(t))return field('Model year',x=>x['Model year'],x=>String(Math.round(x)))
 if(/discount/.test(t)&&stat)return field('Discount %',x=>100*(1-book.factors['Discount: '+term(x,'Discount',before)][before?0:1]),percent)
 return null
}
function carFilters(text,filter,oldTerms){
 let t=text
 const mileKey=oldTerms?'Old annual miles':'New annual miles'
 const compare=(n,op,b)=>op==='>'?n>b:op==='<'?n<b:op==='>='?n>=b:op==='<='?n<=b:n===b
 function apply(k,op,v){
   const limit=k.startsWith('limit'),year=k==='model year'||k==='year'
   const label=limit?'Limit':year?'Model year':mileKey
   filter(label+' '+(op||'=')+' '+(limit?money(v):v),x=>compare(limit?term(x,'Limit',oldTerms):x[label],op,v))
 }
 t=t.replace(/\b(annual miles|miles driven|mileage|miles|limits?|model year|year)(?: (?:of|is|are|at))?\s*(>=|<=|>|<|=)?\s*\$?(\d+)\b/g,(_,k,op,n)=>{apply(k,op,Number(n));return 'policies'})
 t=t.replace(/(>=|<=|>|<|=)?\s*\$?(\d+) (annual miles|miles(?: per year)?|limits?|model year)\b/g,(_,op,n,k)=>{apply(k,op,Number(n));return ' policies'})
 if(!/threshold|premium.*(?:>=|<=|<|>)|(?:>=|<=|<|>) *\$?\d{4}/.test(t))t=t.replace(/\b((?:19|20)\d{2})\b/g,(_,n)=>{apply('year','=',Number(n));return 'policies'})
 const search=' '+t.replace(/[.]/g,' ')+' '
 for(const k of ['Make','Model']){
   const values=[...new Set(rows.map(x=>x[k]))].filter(v=>search.includes(' '+v.toLowerCase()+' ')&&!['model','year','driver','safe','tier','rating','coverage','old','new','policies'].includes(v.toLowerCase()))
   if(values.length)filter(k+' '+values.join(' or '),x=>values.includes(x[k]))
 }
 const noDiscount=/\bno discount|without (?:a |any )?discount|undiscounted/.test(t)
 if(noDiscount)filter('no discount',x=>term(x,'Discount',oldTerms)==='None')
 else if(!/safe driver|bundle|by discount|discount (?:changed|change|rate)|change(?:s)? in discount/.test(t)&&/discounted|(?:get|have|receive|with|received|got|has) (?:any |a )?discount/.test(t))filter('discounted',x=>term(x,'Discount',oldTerms)!=='None')
 return t
}
