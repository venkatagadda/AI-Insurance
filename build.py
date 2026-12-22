"""Build a portable dashboard from the bundled synthetic portfolio."""
import json, subprocess, sys
from pathlib import Path
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import LeaveOneOut, cross_val_predict

subprocess.run([sys.executable,'reprice.py','--input','synthetic.xlsx','--exposure-mode','observed'],check=True)
d=pd.read_csv('data/pnc_repricing_results.csv')
p=pd.read_excel('synthetic.xlsx',sheet_name='Portfolio')
assert p['Policy ID'].tolist()==d['Policy ID'].tolist()
x=pd.get_dummies(p.filter(regex=r'\(old\)$'))
y=d['Rating assumption impact $']/(d['Old premium $']+d['Exposure impact $'])
model=RandomForestRegressor(n_estimators=48,min_samples_leaf=2,random_state=42)
pred=cross_val_predict(model,x,y,cv=LeaveOneOut())
d['Estimate']=pred
d['MAE']=abs(pred-y).mean()
d['Terms']=p.apply(lambda r:' · '.join(f"{k} {r[k+' (old)']} → {r[k+' (new)']}" for k in ['Exposure','Coverage','Deductible','Territory','Risk tier']),axis=1)
fields=['Exposure','Coverage','Deductible','Territory','Risk tier']
d['terms']=[{k.replace('Risk tier','Tier'):[row[f'{k} ({side})'] for side in ('old','new')] for k in fields} for row in p.to_dict(orient='records')]
a=pd.read_excel('synthetic.xlsx',sheet_name='Assumptions',header=None)
book={'base':float(a.iloc[1,1]), 'levels':[1,1,float(a.iloc[2,1]),float(a.iloc[3,1])], 'factors':{row[0]:list(map(float,row[1:5])) for row in a.iloc[6:22].values if pd.notna(row[0])}}
from auto import portfolio, BOOK
from render import render
Path('Copilot.html').write_text(render(json.loads(d.to_json(orient='records')),book))
Path('auto.html').write_text(render(portfolio(),BOOK))
