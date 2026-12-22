import pandas as pd
from decimal import Decimal as D
from math import prod

tables = {
 'Coverage': {'Basic':[1]*4,'Plus':[1.5]*4},
 'Deductible': {'500':[1]*4,'1000':[.9,.87,.89,.87]},
 'Territory': {'Coastal':[1.2,1.62,1.38,1.5],'Inland':[1]*4,'Rural':[1,.76,.85,.78]},
 'Tier': {'Standard':[1]*4,'Elevated':[1.2,1.38,1.32,1.26],'Preferred':[.95,.81,.88,.83]}}
rows=[['SYNTHETIC • USD • hypothetical'],['Base',1000],['A',1],['B',1.02],[],['Factor','Old v1','New v2','A','B']]
rows.extend([k+': '+v,*f] for k,t in tables.items() for v,f in t.items())
policies=[]
for i in range(1,31):
    p={'Policy ID':f'SYN-{i:03}','Segment':'Coastal' if i<=8 else 'Rural' if i<=16 else 'Inland','Synthetic':True}
    for j,s in enumerate(['old','new']):
        e=(10+i*3)%65+1 if i!=29 else 20+10*j
        vals=['Plus' if i==30 and j or i%4==0 else 'Basic',1000 if i%3==0 and i<26 or i==28 and j else 500,p['Segment'],'Elevated' if i<=6 or i==27 and j else 'Preferred' if 9<=i<=14 else 'Standard']
        p['Exposure ('+s+')']=e
        for k,v in zip(['Coverage','Deductible','Territory','Risk tier'],vals):
            p[k+' ('+s+')']=v
        p[s.title()+' premium $']=float(round(1000*e*prod(D(str(t[str(v)][j])) for t,v in zip(tables.values(),vals)),2))
    policies.append(p)
with pd.ExcelWriter('synthetic.xlsx',engine='openpyxl') as w:
    pd.DataFrame(rows).to_excel(w,sheet_name='Assumptions',index=False,header=False)
    pd.DataFrame(policies).to_excel(w,sheet_name='Portfolio',index=False)
    for sheet in w.book:
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width=max(len(str(c.value)) for c in col)+4
        sheet.freeze_panes='B2'
