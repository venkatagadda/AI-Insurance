"""Independent check of browser simulations against the workbook using Decimal."""
from decimal import Decimal as D, ROUND_HALF_EVEN
import json, subprocess
from openpyxl import load_workbook
from pathlib import Path
from sys import argv
html=Path(argv[1] if len(argv)>1 else 'Copilot.html')
code=html.read_text().split('<script>')[1].split('</script>')[0]
logic=code[:code.index('stats.innerHTML')]+code[code.index('function summary'):code.index('const views')]+code[code.index('function detail'):code.index('function say')]
logic+="""
const results=[]
for(const cmd of ['Set Coastal to 1.4','Reduce Elevated tier by 5%','Cap increases at 20%','Set Coastal to 1.40, reduce Elevated by 5% and cap increases at 20%']){
 const msg=answer(cmd)
 if(!msg.startsWith('Hypothetical'))throw Error(msg)
 results.push(simulate(activeCase).items.map(i=>[i.x[id],i.amount,i.cut]))
}
console.log(JSON.stringify(results))
"""
exports=json.loads(subprocess.check_output(['node'],input=logic,text=True),parse_float=D)
wb=load_workbook('synthetic.xlsx',data_only=True)
w=wb['Assumptions']
factors={row[0]:D(str(row[2])) for row in list(w.values)[6:]}
hdr,*items=wb['Portfolio'].values
for i,result in enumerate(exports):
 total,removed,capped=0,0,0
 params=factors.copy()
 if i in (0,3):params['Territory: Coastal']=D('1.40')
 if i in (1,3):params['Tier: Elevated']*=D('0.95')
 for record,(code,premium,cut) in zip(items,result,strict=True):
    data=dict(zip(hdr,record))
    amount=D(str(w['B2'].value))*D(str(data['Exposure (new)']))
    for name in ['Coverage','Deductible','Territory','Risk tier']:
        amount*=params[name.replace('Risk tier','Tier')+': '+str(data[name+' (new)'])]
    raw=amount.quantize(D('0.01'),ROUND_HALF_EVEN)
    ceiling=(D(str(data['Old premium $']))*D('1.20')).quantize(D('0.01'),ROUND_HALF_EVEN)
    final=min(raw,ceiling) if i in (2,3) else raw
    assert code==data['Policy ID'] and premium==final and cut==raw-final,(code,premium,final)
    total+=final
    removed+=raw-final
    capped+=int(raw>final)
 print(i+1,'verified',len(result),'policies. Total',total,'capped',capped,'removed',removed)
assert total==D('1003366.37') and capped==9 and removed==D('31662.40')
