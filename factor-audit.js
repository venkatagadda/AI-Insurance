(function(){
  function percentChange(oldValue,newValue){
    if(!oldValue)return 0
    return ((newValue-oldValue)/oldValue)*100
  }
  function formatChange(change){
    if(Math.abs(change)<0.005)return 'UNCHANGED — 0.00%'
    return (change>0?'INCREASED — +':'DECREASED — -')+Math.abs(change).toFixed(2)+'%'
  }
  function factorChanges(x){
    const rows=[]
    const exposureChange=percentChange(x.terms.Exposure[0],x.terms.Exposure[1])
    rows.push(['Exposure',x.terms.Exposure[0],x.terms.Exposure[1],formatChange(exposureChange)+' [Exposure]'])
    for(const k of ['Coverage','Deductible','Territory','Tier']){
      const oldValue=x.terms[k][0],newValue=x.terms[k][1]
      const oldFactor=book.factors[k+': '+oldValue][0]
      const newFactor=book.factors[k+': '+newValue][1]
      rows.push([k,oldValue+' / '+oldFactor,newValue+' / '+newFactor,formatChange(percentChange(oldFactor,newFactor))+' ['+k+' factor]'])
    }
    return rows
  }
  function auditForPolicy(x){
    const factorText=factorChanges(x).map(r=>r[0]+': '+r[1]+' → '+r[2]+' — '+r[3]).join('\n')
    const oldCalc='$1,000 × '+x.terms.Exposure[0]+' × '+book.factors['Coverage: '+x.terms.Coverage[0]][0]+' × '+book.factors['Deductible: '+x.terms.Deductible[0]][0]+' × '+book.factors['Territory: '+x.terms.Territory[0]][0]+' × '+book.factors['Tier: '+x.terms.Tier[0]][0]+' × '+book.levels[0]+' = '+money(x['Old premium $'])
    const newCalc='$1,000 × '+x.terms.Exposure[1]+' × '+book.factors['Coverage: '+x.terms.Coverage[1]][1]+' × '+book.factors['Deductible: '+x.terms.Deductible[1]][1]+' × '+book.factors['Territory: '+x.terms.Territory[1]][1]+' × '+book.factors['Tier: '+x.terms.Tier[1]][1]+' × '+book.levels[1]+' = '+money(x['New premium $'])
    return '\nPremium calculation\nOld: '+oldCalc+'\nNew: '+newCalc+'\nFactors affected for this policy\n'+factorText
  }

  function renderAudit(){
    const panel=document.getElementById('dataPanel')
    if(!panel)return
    let section=document.getElementById('judgeFactorAudit')
    if(!section){
      section=document.createElement('section')
      section.id='judgeFactorAudit'
      section.innerHTML='<h3>Policy factor audit</h3><p>Percentage change compares the old rating factor with the new rating factor.</p><div class="overflow"><table id="policyFactors"></table></div>'
      panel.append(section)
    }
    const table=document.getElementById('policyFactors')
    if(!table)return
    table.replaceChildren()
    const addRow=(cells,header=false)=>{
      const tr=table.insertRow()
      cells.forEach(value=>{
        const cell=tr.insertCell()
        cell.textContent=value
        if(header)cell.style.fontWeight='700'
      })
    }
    addRow(['Policy','Factor','Old value / factor','New value / factor','Movement'],true)
    rows.forEach(x=>{
      factorChanges(x).forEach((r,index)=>addRow([index===0?x['Policy ID']:'',r[0],r[1],r[2],r[3]]))
    })
  }

  const originalDetail=typeof window.detail==='function'?window.detail:null
  if(originalDetail){
    window.detail=function(x){return originalDetail(x)+auditForPolicy(x)}
  }

  const nativeFetch=window.fetch
  window.fetch=function(url,options){
    if(url==='/interpret'&&options&&options.body){
      try{
        const body=JSON.parse(options.body)
        const selected=rows.filter(x=>body.evidence.includes(x['Policy ID']))
        const selectedPolicies=selected.length?selected:rows
        body.evidence+=selectedPolicies.slice(0,4).map(auditForPolicy).join('\n')
        options={...options,body:JSON.stringify(body)}
      }catch{}
    }
    return nativeFetch.call(this,url,options)
  }

  const observer=new MutationObserver(renderAudit)
  observer.observe(document.body,{childList:true,subtree:true})
  renderAudit()
})();