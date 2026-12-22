"""Generate a two-page PDF for the bundled synthetic auto example."""
import csv,json
from decimal import Decimal as D
from pathlib import Path
import report_layout as g
from report_layout import page,table,para,section,note
r=list(csv.DictReader(open('auto-results.csv')))
book=json.loads(Path('auto-factors.json').read_text())
assert len(r)==30
assert [sum(D(x[k]) for x in r) for k in ['Old premium $','New premium $','Rating assumption impact $','Scenario A premium $','Scenario B premium $']]==list(map(D,['42057.57','52205.57','8923.00','47204.35','47766.34']))
g.start('auto-evidence.pdf','AUTO',2)
page(1,'Auto findings','Auto premium changes','The 30 synthetic personal auto policies rose from $42,057.57 to $52,205.57, up $10,148.00 (+24.13%). Premiums increased for 16 policies, decreased for 13 and stayed flat for one.')
note(139,76,'Separate the rating update from policy changes','New rating factors contributed $8,923.00. Exposure and selections added $1,225.00. Twenty policies were critical overall and 17 were critical from the model alone. All eight Coastal policies met both tests.')
section(243,'Six policies isolate changes in customer circumstances')
table(257,23,['Policy','Change','Old premium','New premium','Difference'],[
['AUTO-025','10,500 to 18,200 miles','$1,000.00','$1,200.00','+$200.00'],
['AUTO-026','Safe driver discount added','$1,000.00','$880.00','-$120.00'],
['AUTO-027','$50,000 to $250,000 limit','$900.00','$1,240.00','+$340.00'],
['AUTO-028','$500 to $1,000 deductible','$1,500.00','$1,305.00','-$195.00'],
['AUTO-029','Half to full year of exposure','$500.00','$1,000.00','+$500.00'],
['AUTO-030','Basic to Plus coverage','$1,000.00','$1,500.00','+$500.00']],[72,174,90,96,94])
para(438,'All six have zero rating-only movement. The limit, exposure and coverage examples account for the three additional critical cases. AUTO-022 illustrates the dollar test. Its $549.96 increase qualifies even though its 26.36% change is below 30%.')
section(503,'Hypothetical alternatives compared with the new premiums')
table(518,24,['Plan','Total premium','Difference','Change','Higher','Lower','Flat'],[
 ['A','$47,204.35','-$5,001.22','-9.58%',13,14,3],
 ['B','$47,766.34','-$4,439.23','-8.50%',17,13,0]],[64,108,98,77,64,62,53])
para(610,'A costs $561.99 less overall than B. Compared directly, A costs less on 18 policies and B costs less on 12. Both plans keep the new selections and exposure fixed.')
note(657,72,'Custom test for SUVs','Reducing the SUV multiplier from 1.21 to 1.15 brings the portfolio to $51,219.43. Seven premiums fall and 23 stay unchanged. All other factors remain at the new settings. This is an illustration for actuarial review.')
g.c.showPage()
page(2,'Auto controls','Reproduce the auto rating','Multiply $1,000 by vehicle-years, each selected multiplier below and the plan level. Round each priced state to cents, with ties to even. Make, model and year are descriptive.')
table(134,16.3,['Multiplier','Old','New','A','B'],[[k,*[f'{v:.2f}' for v in vals]] for k,vals in [*book['factors'].items(),('Plan level',book['levels'])]],[190,84,84,84,84])
para(560,'Light mileage is below 7,500 miles per year. Typical covers 7,500 to 14,999 and Heavy starts at 15,000. Limits are combined liability amounts in USD. One discount applies per policy.')
para(600,'Change exposure first. Replace rates in table order on the original selections, then update selections in the same order. Later steps absorb interactions. Use the old price for observed changes and the old rates at new exposure for the rating-only baseline.')
para(655,'For auto, Critical begins at 30% or $500, High at 20% or $300 and Medium at 10% or $150. Use the highest qualifying absolute band, otherwise Low. These illustrative thresholds reflect smaller premiums.')
para(698,'The leave-one-out random forest has a mean absolute error of 7.26 percentage points on this small sample. Verify explanations and calculations. An actuary must assess adequacy, fairness and compliance before any pricing decision.',size=9.3,lead=13)
g.c.showPage()
g.c.save()
