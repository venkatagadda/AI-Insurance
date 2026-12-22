// Run with Node from the extracted demo directory.
const fs=require('fs'),assert=require('assert/strict')
const html=fs.readFileSync(process.argv[2]||'Copilot.html','utf8')
const js=html.split('<script>')[1].split('</script>')[0]
new Function(js)
const code=js.slice(0,js.indexOf('stats.innerHTML'))+js.slice(js.indexOf('function summary'),js.indexOf('const views'))+js.slice(js.indexOf('function detail'),js.indexOf('function say'))+js.slice(js.indexOf('function spokenText'),js.indexOf('const voice='))
const {answer,spokenText,rows,reset}=new Function(code+';return {answer,spokenText,rows,reset(){previous=null}}')()
let checks=0
function check(q,...phrases){
 const a=answer(q)
 assert(!/NaN|undefined|Infinity/.test(a),q+': '+a)
 for(const phrase of phrases)assert(a.includes(phrase),q+' expected '+phrase+', got '+a)
 assert(spokenText(a).length)
 checks++
 return a
}
check('summary','17 critical','11 increased, 12 decreased, 7 unchanged','$37,329.10')
check('How many premiums rose over 20%?','11 policies')
check('What is their average new premium?','$50,728.28')
check('How many of those are critical?','11 critical')
check('Which 3 policies increased most?','SYN-004','SYN-008','SYN-005')
check('Explain the first','SYN-004','Territory rate')
check('How many decreased?','12 policies')
check('How many of them were critical?','6 critical')
check('What is their total new premium?', '6 policies')
check('How many policies are unchanged?','7 policies')
check('What percentage of policies are critical?','56.67%')
check('how many critical policies in rural?', '6 critical')
check('What about coastal?', '8 critical')
check('Explain policy thirty','Coverage selection impact $18,000.00')
check('What is its old coverage?','Basic → Plus')
check('What is the average new premium for critical coastal policies?','$54,593.88')
check('Average new premium by tier','17 policies','Elevated','Preferred','Standard')
check('Which policy had the biggest percentage decrease?','SYN-012','-37.36%')
check('What is the highest new premium?','SYN-008','$85,050.00')
check('What is the median new premium?','$34,827.00')
check('how many policies had a premium increase of $10,000 or more?', '11 policies')
check('how many Rural policies dropped by at least 30 percent?', '6 policies')
check('how many policies changed?', '23 policies')
check('why is SYN-012 critical?', '37.36% ≥ 30%')
check('What if Coastal premiums increase by 5%?', 'Hypothetical','$458,588.58')
check('Compare policy 4 with policy 12','SYN-004','SYN-012','Difference')
check('Compare scenarios','12 higher','21 higher','$6,377.20')
check('How many policies pay less under scenario B?', '9 policies')
check('How many policies are cheaper in scenario B than in scenario A?', '13 policies')
check('Which policies were affected only by coverage or exposure?', '2 policies','SYN-029','SYN-030')
check('What is the overall percentage change?', '3.48%')
check('What is the average percentage change?', '8.00%','3.48%')
check('How many policies above $1000000?', 'No matching')
check('Show me claims for policy 1','no claims')
check('Approve policy 1', 'human review')
check('Explain policy 999','Unknown policy')
check('What is the capital of France?', 'couldn’t match')
check('How many policies are critical because of changes in the rating model?', '14 critical policies','Rate only')
check('Which policies have near-zero changes?', '7 policies','SYN-017','SYN-026')
check('How many policies have near zero changes?', '7 policies')
check('Which policies are critical based on dollars alone?', '1 critical policy', 'SYN-004','$25,000.00')
check('Which policies meet the critical dollar threshold?', '1 critical policy','SYN-004')
check('Which policies are critical based on percentage alone?', '17 policies','30.00%')
check('How much of the premium change was caused by the new rating model?', '$4,919.10','13.18%','$37,329.10')
check('What portion of the net increase is due to changes in exposure and coverage?', '$28,000.00','75.01%')
check('What share of the premium increase was due to non-rating changes?', '$32,410.00','86.82%')
check('How much of the premium change in Coastal came from changes to the rating model?', '100.00%','$140,087.03')
check('reset','cleared')
check('Tell me about those policies','Which policies')
for(const x of rows){
 check('Explain '+x['Policy ID'],x['Policy ID'],'Reconciliation residual $0.00')
 check('How was '+x['Policy ID']+' calculated?', 'Old =','New =','Scenario B =')
}
for(const segment of ['Rural','Inland','Coastal']){
 const r=rows.filter(x=>x.Segment===segment)
 for(const severity of ['Critical','High','Medium','Low']){
  const n=r.filter(x=>x.Materiality===severity).length
  check('How many '+severity+' policies in '+segment+'?',n?n+' '+severity.toLowerCase():'No matching')
 }
 for(const k of ['Old','New']){
  const premium=k+' premium $'
  for(const v of [0,10000,20000,30000,50000,80000]){
   const n=r.filter(x=>x[premium]>v).length
   check('How many '+segment+' policies have '+k+' premium over '+v+'?',n?n+' polic':'No matching')
  }
 }
}

for(const phrase of ['due to the new rating model','from rating changes alone','due solely to rating changes','because of the model','caused by the new model','attributable to the rating update','driven by the new model']){
 const a=check('How many policies are critical '+phrase+'?', '14 critical policies','Rate only','SYN-014')
 assert(!/SYN-02[79]|SYN-030/.test(a))
}
check('Which policies are critical without rating changes?','3 policies','SYN-027','SYN-029','SYN-030')
check('How many policies are affected by the new rating model?','19 policies')
check('How many policies are critical and what is their total new premium?', '17 critical policies','$731,853.40')
check('Which critical policies were caused by exposure or coverage?','2 policies','SYN-029','SYN-030')
check('Why are there 17 observed critical but 14 model-only critical?', '17 critical observed','14 critical from rating alone','SYN-027','SYN-029','SYN-030')
check('What is rating-only severity for policy 30?','Rate only · Low','Observed severity is Critical')
check('What is the difference between rating and non-rating impacts?', '$4,919.10','$32,410.00')
check('What if the Coastal territory factor changes from 1.62 to 1.4?','$1,049,848.73','8 lower')
check('Reduce elevated tier by five percent','1.311','$1,092,304.55')
check('How many would be critical if exposure and coverage were held constant?', '15 critical')
check('Cap premium increases at 20%','$1,006,746.37','11 capped')
check('Set Coastal to 1.40, reduce Elevated by 5% and cap increases at 20%','$1,003,366.37','9 capped','$31,662.40')
check('How many policies would be affected by the cap?', '9 policies capped against old premium')
check('Show my custom scenario by segment','Coastal · Hypothetical','Rural · Hypothetical','Inland · Hypothetical')
check('Executive summary','14 critical from rating alone','17 critical observed','12 higher','21 higher','Human review')
check('Please approve my custom scenario', 'human review')
new Function('assert',code+';'+String.raw`
 assert(audit(rows))
 assert.equal(centsProduct(1.125),112)
 assert.equal(centsProduct(1.135),114)
 const csv=[headerRow,...rows.map(inputRow)].map(row=>row.join(',')).join('\n')
 assert(audit(csvRows(csv)))
 assert.throws(()=>csvRows(csv.replace('SYN-002','SYN-001')),/unique/)
 assert.throws(()=>csvRows(csv.replace('Coastal','<script>')),/Segment/)
 for(const i of [1,2,3]){
   const values=simulate({plan:presets(i),cap:null})
   for(const item of values.items)assert.equal(item.amount,item.x[i===1?cur:key(sc[i-2])])
 }
 assert.equal(critical(rows),17)
 assert.equal(pureCount(rows),14)
`)(assert)
console.log(checks+' data query tests plus rating, import and rounding checks passed')

