import subprocess, sys, tempfile
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from reprice import classify_materiality

assert classify_materiality(-1,-.3,[('Critical',30,25000)])=='Critical'
assert classify_materiality(25000,.01,[('Critical',30,25000)])=='Critical'
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/'policies.csv'
    cmd=[sys.executable,'reprice.py','--output',str(out)]
    for mode in ['observed','hold-constant']:
        subprocess.run(cmd+['--exposure-mode',mode],check=True,stdout=subprocess.DEVNULL)
        d=pd.read_csv(out).set_index('Policy ID')
        assert len(d)==30
        assert d.at['SYN-029','Exposure impact $']==(10000 if mode=='observed' else 0)
        assert d.at['SYN-030','Coverage selection impact $']==18000
        assert d.at['SYN-030','Rating assumption impact $']==0
        assert (d.filter(regex=r' rate \$$').sum(axis=1)-d['Rating assumption impact $']).abs().max()<.001
        assert (d['Exposure impact $']+d['Rating assumption impact $']+d.filter(regex=r' selection impact \$$').sum(axis=1)-d['Change $']).abs().max()<.001
        for _,s in pd.read_csv(out.parent/'scenario_summary.csv').iterrows():
            assert abs(d[s['Scenario']+' premium $'].sum()-s['Scenario premium $'])<.001
    w=load_workbook('synthetic.xlsx')
    sheet=w['Portfolio']
    sheet.cell(2,[c.value for c in sheet[1]].index('Old premium $')+1).value=1
    bad=Path(tmp)/'invalid.xlsx'
    w.save(bad)
    assert 'premium mismatch' in subprocess.run(cmd+['--input',str(bad)],capture_output=True,text=True).stderr
print('All calculation checks passed')
