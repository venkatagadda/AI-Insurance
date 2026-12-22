"""Create the synthetic demonstration brief after validating the portfolio."""
import csv, json
from pathlib import Path
from decimal import Decimal
import report_layout as layout
from report_layout import start,page,box,line,para,section,table,note,teal,navy,pale,muted
rows=list(csv.DictReader(open('data/pnc_repricing_results.csv')))
meta=json.loads(Path('data/run_metadata.json').read_text())
assert len(rows)==30 and sum(r['Rate only materiality']=='Critical' for r in rows)==14
assert sum(r['Materiality']=='Critical' for r in rows)==17
assert [sum(Decimal(r[k]) for r in rows) for k in ('Old premium $','New premium $','Rating assumption impact $','Scenario A premium $','Scenario B premium $')]==list(map(Decimal,('1071831.50','1109160.60','4919.10','1088750','1082372.80')))
assert meta['input_sha256'].startswith('ff5c62ce1fe1b345')
start('evidence.pdf')
c=layout.c
page(1,'Portfolio findings','What the portfolio total hides','Evidence, controls and value brief for the original 30 synthetic policies. Premiums rose for 11 policies, fell for 12 and stayed flat for 7.')
for i,(title,value) in enumerate([('OLD PREMIUM','$1,071,831.50'),('NEW PREMIUM','$1,109,160.60'),('NET MOVEMENT','+$37,329.10')]):
 x=43+i*178
 box(x,139,170,61,'#F0F5F7' if i<2 else pale)
 line(x+10,159,title,8.8,muted,True)
 line(x+10,185,value,16,navy if i<2 else teal,True)
section(230,'A 3.48% rise conceals opposing segment movements')
table(245,25,['Segment','Policies','Change','Change %','Critical¹','Rate only¹'],[
 ['Coastal',8,'+$140,087.03','+47.22%',8,8],
 ['Rural',8,'-$132,137.93','-32.21%',6,6],
 ['Inland',14,'+$29,380.00','+8.05%',3,0],
 ['Portfolio',30,'+$37,329.10','+3.48%',17,14]],[99,65,115,83,81,83],True)
para(387,'¹ Counts of critical policies on observed and rating-only movement. Percentages divide the segment change by its old premium total.',size=9.1,lead=13,col=muted)
section(439,'Why the critical count falls from 17 to 14')
para(460,'New rating factors account for $4,919.10 of the portfolio increase. Changes in exposure and policy choices account for the remaining $32,410.00. All three additional critical cases are in Inland and have zero rating impact.')
table(510,23,['Policy','Change in terms','Observed change','Rating effect','Severity'],[
 ['SYN-027','Standard to Elevated','+$10,260.00','$0.00','Critical'],
 ['SYN-028','$500 to $1,000 deductible','-$5,850.00','$0.00','Medium'],
 ['SYN-029','20 to 30 exposure units','+$10,000.00','$0.00','Critical'],
 ['SYN-030','Basic to Plus coverage','+$18,000.00','$0.00','Critical']],[75,156,114,95,86])
note(647,77,'Review priority','Inspect Coastal first. All eight policies are critical on rating alone. For SYN-030, the change from $36,000 to $54,000 comes entirely from coverage. Including it as a model-driven increase would misstate the impact of repricing.')
c.showPage()
page(2,'Calculation evidence','Reproduce each premium','Old v1 and New v2 use the same units. Each alternative uses the new policy terms. Prices are in USD and round to cents at each priced state, with ties to even.')
note(136,65,'Premium formula','Multiply $1,000 by exposure, coverage, deductible, territory, risk tier and plan level. The table shows every multiplier. No additional discounts, fees, taxes or minimum premiums apply.')
table(215,18.8,['Multiplier','Old v1','New v2','Scenario A','Scenario B'],[
 ['Coverage · Basic','1.00','1.00','1.00','1.00'],['Coverage · Plus','1.50','1.50','1.50','1.50'],
 ['Deductible · $500','1.00','1.00','1.00','1.00'],['Deductible · $1,000','0.90','0.87','0.89','0.87'],
 ['Territory · Coastal','1.20','1.62','1.38','1.50'],['Territory · Inland','1.00','1.00','1.00','1.00'],['Territory · Rural','1.00','0.76','0.85','0.78'],
 ['Tier · Standard','1.00','1.00','1.00','1.00'],['Tier · Elevated','1.20','1.38','1.32','1.26'],['Tier · Preferred','0.95','0.81','0.88','0.83'],['Plan level','1.00','1.00','1.00','1.02']],[168,78,78,101,101])
section(468,'How the calculation separates each effect')
para(489,'First update exposure at old rates. With old selections and new exposure, replace the rates for coverage, deductible, territory and tier in that order. Then apply new selections in the same order. Each step is the difference between successive premiums. Later steps absorb interaction effects, so changing the order can change the allocation.')
section(570,'Worked example   /   SYN-004')
para(590,'Old premium = $1,000 × 23 × 1.50 × 1.00 × 1.20 × 1.20 = $49,680.00. The territory update adds $17,388.00. The tier update adds $10,060.20. New premium = $77,128.20. The increase is $27,448.20 (+55.25%) with $0.00 unexplained.')
note(644,88,'Demonstration thresholds use absolute dollars or percentages','Critical starts at 30% or $25,000, High at 20% or $15,000 and Medium at 10% or $5,000. Use the highest qualifying band, otherwise Low. Observed movement uses old premium as the base. Rating-only movement uses old rates and old selections at new exposure. Alternatives use new premium.')
c.showPage()
page(3,'Controls and value','Weigh the alternatives','A moderates the territory and tier changes. B also changes the overall level to 1.02. Counts show how many policyholders pay more, less or the same compared with New v2.')
table(139,24,['Plan','Total premium','vs new','Change %','Higher','Lower','Flat'],[
 ['A','$1,088,750.00','-$20,410.60','-1.84%',12,9,9],
 ['B','$1,082,372.80','-$26,787.80','-2.42%',21,9,0],
 ['Example','$1,003,366.37','-$105,794.23','-9.54%',0,11,19]],[75,112,103,77,58,55,46])
para(253,'B reduces the total by $6,377.20 more than A, yet 21 policies pay more under B compared with 12 under A. Compare both distribution and revenue before deciding which trade-off to study.')
para(294,'The combined example sets Coastal to 1.40 and reduces Elevated by 5% to 1.311. A 20% cap against each old premium then removes $31,662.40 across nine policies. The cap also limits increases caused by changes in terms. The lab allows multipliers from 0.1 to 3 and optional caps from 0% to 100%.')
section(361,'Controls for a reproducible review')
para(382,'The browser reproduced all 120 Python prices for Old, New, A and B. The 30 ordered bridges closed with zero residual. Import checks reject duplicate IDs, unknown factors, invalid exposure and inconsistent reference premiums. Keep the input, assumptions and results CSV together for review.')
para(442,'The sample estimate uses a 48-tree random forest trained on old policy attributes. Each of 30 policies was held out in turn. Mean absolute error was 1.55 percentage points for rating-only movement. This small, constructed sample provides no evidence of performance on real customers.')
para(502,'The calculator supplies the figures. Optional on-device AI can rephrase questions or draft an explanation. Check its interpretation, filters and wording against the underlying rows. Speech services may process audio online. Use synthetic data only.')
note(559,84,'Human sign-off and scope','An actuary should verify the source, review outliers, test adequacy and fairness, and document constraints. Pricing and compliance reviewers must sign off before any real change. The demo cannot approve or file rates, issue quotes or change a customer premium.')
section(668,'Expected productivity benefit')
para(687,'Automated repricing and reconciliation can reduce repeated lookups and spreadsheet checks. Time the same portfolio review with and without the tool. Track minutes, unresolved differences and corrections to explanations. Time savings have not been measured.',size=9.8,lead=13)
line(43,736,'Source    synthetic.xlsx    /    SHA-256 prefix  ff5c62ce1fe1b345    /    Rating engine  synthetic-rating-v1.0',8.1,muted)
c.showPage()
c.save()
