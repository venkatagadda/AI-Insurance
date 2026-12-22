"""Synthetic personal auto rating example. All amounts in USD. No live data."""
from decimal import Decimal as D, ROUND_HALF_EVEN
from math import prod
from pathlib import Path
import csv, json
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import LeaveOneOut,cross_val_predict

TABLE={
    'Coverage': {'Basic':[1]*4,'Plus':[1.5]*4},
    'Deductible': {500:[1]*4,1000:[.9,.87,.89,.87]},
    'Territory': {'Coastal':[1.2,1.62,1.38,1.50],'Inland':[1]*4,'Rural':[1,.76,.85,.78]},
    'Tier': {'Standard':[1]*4,'Elevated':[1.2,1.38,1.32,1.26],'Preferred':[.95,.81,.88,.83]},
    'Vehicle': {'Sedan':[1]*4,'SUV':[1.10,1.21,1.16,1.12],'Pickup':[1.15,1.22,1.18,1.20],'Hatchback':[.95,.92,.94,.93]},
    'Mileage': {'Light':[.9,.86,.88,.89],'Typical':[1]*4,'Heavy':[1.12,1.20,1.16,1.18]},
    'Limit': {50000:[.90]*4,100000:[1]*4,250000:[1.20,1.24,1.22,1.21]},
    'Discount': {'None':[1]*4,'Safe driver':[.90,.88,.89,.90],'Bundle':[.94,.92,.93,.94]}}
ATTR=['Exposure',*TABLE]
BANDS=[['Critical',30,500],['High',20,300],['Medium',10,150]]
BOOK={'auto':True,'bands':BANDS,'base':1000,'levels':[1,1,1,1.02],'attrs':ATTR,
      'factors':{f'{k}: {v}':rates for k,group in TABLE.items() for v,rates in group.items()}}
CARS={'Sedan':[('Toyota','Camry'),('Honda','Accord'),('Nissan','Altima')],
      'SUV':[('Toyota','RAV4'),('Honda','CR-V'),('Ford','Escape')],
      'Hatchback':[('Honda','Civic'),('Toyota','Corolla'),('Mazda','Mazda3')],
      'Pickup':[('Ford','F-150'),('Toyota','Tacoma'),('Chevrolet','Silverado')]}
def band(miles):
    return 'Light' if miles<7500 else 'Typical' if miles<15000 else 'Heavy'
def price(units,factors,level=1):
    return (D(BOOK['base'])*D(str(units))*D(str(level))*prod(D(str(f)) for f in factors)).quantize(D('0.01'),ROUND_HALF_EVEN)
def severity(change,base):
    return next((tag for tag,p,d in BANDS if abs(change)>=d or 100*abs(change)>=p*base),'Low')
def pct(d,b):
    return f'{d*100/b:.2f}%'
def sample(i):
    segment='Coastal' if i<=8 else 'Rural' if i<=16 else 'Inland'
    kind=['SUV','Pickup','SUV','Sedan','SUV','SUV','Pickup','Hatchback',
          'Sedan','Hatchback','Pickup','Hatchback','SUV','Sedan','Sedan','Hatchback',
          'SUV','Pickup','Hatchback','Sedan','SUV','Pickup','Hatchback','Sedan'][i-1] if i<=24 else 'Sedan'
    make,model=CARS[kind][(i//2+i%2)%3]
    miles=[17500,12000,15300,9600,6800,13200,18000,10800,6100,4500,10500,7200,6100,9200,16400,13800,13500,17500,4900,10200,6450,15200,5900,9800][i-1] if i<=24 else 10500
    meta={'Make':make,'Model':model,'Model year':2017+((3*i+i//4)%9),'Old annual miles':miles,'New annual miles':18200 if i==25 else miles}
    old=dict(Exposure=1,Coverage='Plus' if i in [1,2,4,6,7,10,11,14,15,17,18,21,22,28] else 'Basic',
             Deductible=1000 if i in [2,3,7,9,11,12,16,19,22] else 500,
             Territory=segment,Tier='Elevated' if i<=6 or i in [17,22] else 'Preferred' if 9<=i<=14 else 'Standard',
             Vehicle=kind,Mileage=band(miles),Limit=250000 if i in [1,3,7,11,14,17,18] else 50000 if i in [9,10,16,21,27] else 100000,
             Discount='Safe driver' if i in [3,5,7,9,11,12,14,20,23] else 'Bundle' if i in [2,6,10,13,16,18,21] else 'None')
    new=old.copy()
    if i==25:new['Mileage']=band(meta['New annual miles'])
    if i==26:new['Discount']='Safe driver'
    if i==27:new['Limit']=250000
    if i==28:new['Deductible']=1000
    if i==29:old['Exposure']=.5
    if i==30:new['Coverage']='Plus'
    return f'AUTO-{i:03}',meta,old,new

def rate_policy(code,meta,before,after):
    """Reprice and record the ordered contribution of each rating and selection step."""
    terms={k:[before[k],after[k]] for k in ATTR}
    x={'Policy ID':code,'Segment':after['Territory'],**meta,'terms':terms,
       'Terms':' · '.join(f'{k} {a} → {b}' for k,(a,b) in terms.items())}
    units=after['Exposure']
    def factors(values,index):
        return [TABLE[k][values[k]][index] for k in TABLE]
    f=factors(before,0)
    old=price(before['Exposure'],f)
    fixed=price(units,f)
    steps={'Exposure impact $':fixed-old}
    current=fixed
    for mode,values in [(' rate $',before),(' selection impact $',after)]:
        for j,k in enumerate(TABLE):
            f[j]=TABLE[k][values[k]][1]
            next_price=price(units,f)
            steps[k+mode]=next_price-current
            current=next_price
        if values is before:
            rating=current-fixed
    assert current==price(units,factors(after,1))
    net=current-old
    assert sum(steps.values())==net
    largest=max(steps,key=lambda k:abs(steps[k]))
    x.update({'Old premium $':float(old),'New premium $':float(current),'Change $':float(net),'Change %':pct(net,old),
              'Materiality':severity(net,old),'Rating assumption impact $':float(rating),'Rate only %':pct(rating,fixed),
              'Rate only materiality':severity(rating,fixed),'Largest driver':largest if steps[largest] else 'None',
              'Largest driver impact $':float(steps[largest]),**{k:float(v) for k,v in steps.items()}})
    for i,label in enumerate(['Scenario A','Scenario B'],2):
        a=price(units,factors(after,i),BOOK['levels'][i])
        x.update({label+' premium $':float(a),label+' change vs current $':float(a-current),
                  label+' change vs current %':pct(a-current,current),label+' materiality':severity(a-current,current)})
    return x

def input_record(x):
    record={k:x[k] for k in ['Policy ID','Segment','Make','Model','Model year','Old annual miles','New annual miles']}
    for i,side in enumerate(['old','new']):
        record.update({('Risk tier' if k=='Tier' else k)+' ('+side+')':v[i] for k,v in x['terms'].items()})
        name=side.title()+' premium $'
        record[name]=f'{x[name]:.2f}'
    return record
def write_csv(path,records):
    with Path(path).open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
def portfolio():
    rows=[rate_policy(*sample(n)) for n in range(1,31)]
    inputs=[input_record(x) for x in rows]
    frame=pd.DataFrame(inputs)
    y=pd.Series([x['Rating assumption impact $']/(x['Old premium $']+x['Exposure impact $']) for x in rows])
    X=pd.get_dummies(frame.filter(regex=r'\(old\)$'))
    model=RandomForestRegressor(n_estimators=48,min_samples_leaf=2,random_state=42)
    predictions=cross_val_predict(model,X,y,cv=LeaveOneOut())
    for r,estimate in zip(rows,predictions,strict=True):
        r.update(Estimate=float(estimate),MAE=float(abs(y-predictions).mean()))
    write_csv('synthetic-auto.csv',inputs)
    write_csv('auto-results.csv',[{'Synthetic':True,**{k:v for k,v in r.items() if k!='terms'}} for r in rows])
    Path('auto-factors.json').write_text(json.dumps(BOOK,indent=2))
    return rows
if __name__=='__main__':
    r=portfolio()
    print('Synthetic auto',len(r),'policies. USD')
    for k in ['Old premium $','New premium $','Change $','Rating assumption impact $','Scenario A premium $','Scenario B premium $']:
        print(k,round(sum(x[k] for x in r),2))
    for x in r:print(x['Policy ID'],x['terms']['Vehicle'][1],x['Change $'],x['Change %'],x['Materiality'],x['Rate only materiality'])
