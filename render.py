"""Build the two self-contained pages from the common HTML and JavaScript sources."""
import json
from pathlib import Path
def inline(value):
    return json.dumps(value,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')

def render(rows,book):
    car=book.get('auto',False)
    switch=''.join(f'<a href="{url}"'+(' aria-current="page"' if selected else '')+f'>{name}</a>' for url,name,selected in
                   [('Copilot.html','P&amp;C portfolio',not car),('auto.html','Auto policies',car)])
    page=Path('template.html').read_text().replace('PORTFOLIO_SWITCH',switch)
    for name,src in {'QUERY_CODE':'queries.js','VEHICLE_CODE':'vehicle.js','ENGINE_CODE':'engine.js','LOCAL_AI_CODE':'local_ai.js','LAB_UI':'lab.html','LAB_CODE':'lab.js'}.items():
        page=page.replace(name,Path(src).read_text())
    if 'CAPTION_MODEL' in page:
        page=page.replace('CAPTION_MODEL',Path('caption-model.json').read_text().strip())
    if car:
        edits=[
          ('Meridian · Rating copilot','Meridian · Auto rating copilot'),
          ('SYNTHETIC P&amp;C','SYNTHETIC AUTO'),('SYN-','AUTO-'),
          ('<h1>Rating dislocation analysis</h1>','<h1>Auto policy analysis</h1>'),
          ('Compare rating versions and investigate policy changes.', 'Explore vehicle classes, annual mileage, coverage limits and discounts.'),
          ("'Segments','Scenarios','Estimates']", "'Segments','Scenarios','Estimates','Vehicles']"),
          ("['Policy','Segment','Old','New','Change'", "['Policy','Vehicle','Old','New','Change'"),
          ('[x[id],x.Segment,money(x[old])','[x[id],x.terms.Vehicle[1],money(x[old])'),
          ('Average by segment','Average new premium by vehicle'),
          ("'Top 3 decreases','Observed vs model critical'","'How many SUVs are critical?','Which policies changed discount?'"),
          ('Why are there 17 observed critical but 14 model-only critical?', "Explain AUTO-026','Set SUV factor to 1.15','How many vehicles have a $250,000 limit?','Average annual miles by vehicle','Why are there 20 observed critical but 17 model-only critical?"),
          ('territory and tier selections','territory, tier, vehicle, mileage, limit and discount selections'),
          ('× tier ×','× tier × vehicle × mileage × limit × discount ×'),
          ('tier factor × level','tier factor × vehicle factor × mileage factor × limit factor × discount factor × level'),
          ('See synthetic.xlsx for every multiplier.', 'Exposure is measured in vehicle-years. Annual miles set the band. Light is below 7,500, Typical is 7,500 to 14,999 and Heavy starts at 15,000. Make, model and year are descriptive. The limit is combined liability coverage in USD. Each policy uses a single discount class.'),
          ('$25,000','$500'),('$15,000','$300'),('$5,000','$150'),
          ('The evidence brief documents the original 30-policy demonstration.', 'The evidence brief covers the original synthetic auto sample.'),
          ('evidence.pdf','auto-evidence.pdf'),('synthetic-policies.csv','synthetic-auto.csv'),('synthetic-rating-results.csv','auto-rating-results.csv'),
          ('Segment must equal new territory.', 'Segment must equal new territory. Use whole annual miles with matching mileage bands. Light is below 7,500, Typical is 7,500 to 14,999 and Heavy starts at 15,000.'),
          ('Sample · ', 'Auto sample · '),('Meridian · Synthetic rating review','Meridian · Synthetic auto review'),
          ('old and new exposure, coverage, deductible, territory and tier,','vehicle make, model, year, annual miles, coverage limit, discount, old and new exposure, coverage, deductible, territory and tier,'),
          ('Ask about the synthetic policies.', 'Ask about synthetic auto policies. Try “How many SUVs have a safe driver discount?” or “Explain AUTO-027”.'),
          ('Scenarios use new premium.', 'Auto scenarios use new premium.'),
          ('Use the exact headers','Use the exact auto headers')]
        for a,b in edits:
            page=page.replace(a,b)
    return page.replace('RATING_BOOK',inline(book)).replace('DATA_ROWS',inline(rows))
