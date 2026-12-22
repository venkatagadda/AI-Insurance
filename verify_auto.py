"""Compare the actual browser data and calculated auto premiums with independent CSV repricing."""
from decimal import Decimal as D, ROUND_HALF_EVEN
from pathlib import Path
import sys, json, csv, subprocess
app = Path(sys.argv[1] if len(sys.argv)>1 else 'auto.html')
html=app.read_text()
program=html.split('<script>')[1].split('</script>')[0]
program=program[:program.index('stats.innerHTML')]+program[program.index('function summary'):program.index('const views')]+program[program.index('function detail'):program.index('function say')]
program+="""
answer('Set SUV factor to 1.15')
console.log(JSON.stringify(rows.map((x,i)=>[x[id],x[old],x[cur],x[key(sc[0])],x[key(sc[1])],simulate(activeCase,[x]).items[0].amount,x[rate],...bridge.map(k=>x[k])])))
"""
js=json.loads(subprocess.check_output(['node'],input=program,text=True),parse_float=D)
f=json.loads(Path('auto-factors.json').read_text(),parse_float=D)
def amount(exposure,terms,columns,level=1,suv=False):
    n=D(exposure)*1000*level
    for k,v in terms.items():
        label=k+': '+v
        n*=D('1.15') if suv and label=='Vehicle: SUV' else f['factors'][label][columns[k]]
    return n.quantize(D('0.01'),ROUND_HALF_EVEN)
def selection(record,side):
    return {k:record[('Risk tier' if k=='Tier' else k)+' ('+side+')'] for k in f['attrs'][1:]}
with open('synthetic-auto.csv') as stream:
 for x,line in zip(csv.DictReader(stream),js,strict=True):
    a,b=selection(x,'old'),selection(x,'new')
    c={k:0 for k in a}
    units=x['Exposure (new)']
    old=amount(x['Exposure (old)'],a,c)
    stages=[old,amount(units,a,c)]
    for k in c:
        c[k]=1
        stages.append(amount(units,a,c))
    pure=stages[-1]-stages[1]
    for k,v in b.items():
        a[k]=v
        stages.append(amount(units,a,c))
    new=stages[-1]
    moves=[right-left for left,right in zip(stages,stages[1:])]
    alternatives=[amount(units,b,{k:i for k in b},f['levels'][i]) for i in (2,3)]
    assert [x['Policy ID'],old,new,*alternatives,amount(units,b,c,suv=True),pure,*moves]==line,x['Policy ID']
    assert old==D(x['Old premium $']) and new==D(x['New premium $']) and sum(moves)==new-old
assert len(js)==30
print('Auto verification passed for 150 premiums and 510 contribution amounts.')
