"""Exercise the standalone package. No externally hosted data or services required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
import shutil, csv, io
from http.server import ThreadingHTTPServer
from threading import Thread
from serve import Handler
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
root=Path(__file__).resolve().parent
with sync_playwright() as pw, TemporaryDirectory() as temp:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'))
 p=b.new_page(viewport={'width':1440,'height':1000})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(4500)
 p.add_init_script("Object.defineProperty(window,'LanguageModel',{configurable:true,value:undefined})")
 p.goto('http://127.0.0.1:'+str(server.server_port))
 def goto(name):p.click('[data-pane='+name+'Panel]')
 def save(name):
  with p.expect_download() as event:p.click('#'+name)
  dest=Path(temp)/event.value.suggested_filename
  event.value.save_as(dest)
  return dest.read_text(encoding='utf-8-sig')
 def load(text):
  p.set_input_files('#importCSV',{'name':'test.csv','mimeType':'text/csv','buffer':text.encode()})
  p.wait_for_timeout(150)
 def ask(q):
  p.fill('#q',q)
  p.press('#q','Enter')
  return p.locator('#log div').last.inner_text()
 def snap(name):
  if (root/'lab-screens').is_dir():p.screenshot(path=str(root/'lab-screens'/(name+'.png')))
 assert p.locator('#tbl tr').count()==31
 snap('default')
 goto('impact')
 assert p.locator('#distribution button').count()==7
 assert p.locator('#heat tr').count()==4
 p.locator('#heat button').first.click()
 assert 'SYN-004' in p.inner_text('#heatResult')
 p.select_option('#chartBasis',index=1)
 p.select_option('#waterScope','SYN-004')
 assert '$17,388.00' in p.inner_text('#waterfall') and '$10,060.20' in p.inner_text('#waterfall')
 p.select_option('#waterScope','SYN-030')
 assert 'Coverage choice' in p.inner_text('#waterfall') and '$18,000' in p.inner_text('#waterfall')
 snap('chart')
 goto('case')
 p.click('[data-plan="2"]')
 assert '$1,088,750.00' in p.inner_text('#caseNote')
 p.click('[data-plan="3"]')
 assert '$1,082,372.80' in p.inner_text('#caseNote')
 p.fill('#edit4','5')
 assert p.is_hidden('#caseResults')
 p.click('#sampleCase')
 assert '$1,003,366.37' in p.inner_text('#caseNote')
 p.select_option('#caseFilter','Capped')
 assert p.locator('#caseTable tbody tr').count()==9
 snap('scenario')
 assert '$1,049,848.73' in ask('Set Coastal factor to 1.4')
 assert '1.4'==p.input_value('#edit4')
 assert '$1,092,304.55' in ask('Reduce elevated tier by 5%')
 p.click('#sampleCase')
 goto('report')
 assert '120 prices' in p.inner_text('#checks')
 results=list(csv.DictReader(io.StringIO(save('exportCsv'))))
 assert len(results)==30 and all(float(r['Residual $'])==0 for r in results)
 assert round(sum(float(r['Custom premium $']) for r in results),2)==1003366.37
 p.click('#genSummary')
 p.wait_for_function("document.querySelector('#aiDraft').textContent.includes('Local AI draft')")
 p.evaluate("window.print=()=>window.printed=true")
 p.click('#printResults')
 assert p.evaluate('window.printed')
 assert 'SYN-030' in p.text_content('#analysisPrint')
 p.pdf(path=str(root/'lab-screens'/'print.pdf') if (root/'lab-screens').is_dir() else str(Path(temp)/'out.pdf'),prefer_css_page_size=True)
 p.evaluate("""window.LanguageModel={availability:async()=>'available',create:async()=>({destroy(){},prompt:async()=>window.replyMock})};window.replyMock='Exposure and selections explain much of the net change.';detectModel()""")
 p.click('#genSummary')
 p.wait_for_function("document.querySelector('#aiDraft').dataset.ok==='yes'")
 p.evaluate("window.replyMock='Approve a 99% increase.'")
 p.click('#genSummary')
 p.wait_for_function("document.querySelector('#aiDraft').textContent.includes('did not pass')")
 p.check('#aiMode')
 ask('Explain policy 30')
 p.wait_for_function("document.querySelector('#log').lastChild.textContent.includes('did not pass')")
 p.uncheck('#aiMode')
 goto('data')
 sample=save('csvTemplate')
 load(sample)
 assert '30 policies verified' in p.inner_text('#importNote'),p.inner_text('#importNote')
 load(sample.replace('SYN-002','SYN-001'))
 assert 'unique' in p.inner_text('#importNote')
 assert p.evaluate('rows.length')==30
 header,line1,line2=sample.splitlines()[:3]
 load(header+'\n'+line1.replace('Coastal','<img>'))
 assert 'invalid' in p.inner_text('#importNote').lower()
 load(header+'\n'+line1.rsplit(',',1)[0]+',1.23')
 assert 'fails reconciliation' in p.inner_text('#importNote')
 line1=line1.replace('SYN-001','SYN-800')
 load(header+'\n'+line1+'\n'+line2)
 assert p.evaluate('rows.length')==2 and '2 policies verified' in p.inner_text('#importNote')
 assert 'SYN-800' in ask('Explain SYN-800')
 assert 'only available' in ask('Estimates')
 assert 'No matching' in ask('How many Rural policies?')
 assert '2 policies' in ask('Summary')
 goto('report')
 assert '8 prices' in p.inner_text('#checks')
 goto('data')
 p.click('#restore')
 assert p.evaluate('rows.length')==30
 p.set_viewport_size({'width':375,'height':812})
 for pane in ('base','impact','case','report','data'):
  goto(pane)
  p.evaluate('window.scrollTo(0,0)')
  snap('small'+pane)
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),pane
 assert not errors,errors
 b.close()
 print('Package checks passed for charts, simulations, print, AI fallback and mock drafts, imports, exports and mobile layout.')
# The auto page has a separate vehicle view, uploader, and analysis settings.
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'))
 p=b.new_page(viewport={'width':1320,'height':950})
 p.set_default_timeout(4500)
 p.add_init_script("Object.defineProperty(window,'LanguageModel',{configurable:true,value:undefined})")
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://127.0.0.1:'+str(server.server_port))
 p.click('a[href="auto.html"]')
 p.wait_for_selector('#tbl tr')
 assert p.locator('#tbl tbody tr').count()>=30
 p.get_by_role('button',name='Vehicles',exact=True).click()
 assert 'Honda' in p.inner_text('#tbl') and 'SUV' in p.inner_text('#tbl')
 p.check('#aiMode')
 ask('Explain AUTO-026')
 p.wait_for_function("document.querySelector('#log').lastChild.textContent.includes('Local AI draft')")
 assert 'discount selection' in p.locator('#log div').last.inner_text().lower()
 p.uncheck('#aiMode')
 assert '$51,219.43' in ask('Set SUV factor to 1.15')
 goto('case')
 assert '$51,219.43' in p.inner_text('#caseNote')
 goto('impact')
 p.select_option('#waterScope','AUTO-026')
 assert 'Discount choice' in p.inner_text('#waterfall')
 goto('report')
 assert '120 prices' in p.inner_text('#checks')
 p.click('#genSummary')
 p.wait_for_function("document.querySelector('#aiDraft').dataset.ok==='yes'")
 assert '$8,923.00' in p.inner_text('#aiDraft')
 assert p.request.get('http://127.0.0.1:'+str(server.server_port)+'/auto-evidence.pdf').ok
 goto('data')
 load((root/'synthetic-auto.csv').read_text())
 assert '30 policies verified' in p.inner_text('#importNote')
 assert '2 policies' in ask('How many SUVs have a safe driver discount?')
 for pane in ('base','impact','case','report','data'):
  p.set_viewport_size({'width':375,'height':812})
  goto(pane)
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),pane
 p.click('a[href="Copilot.html"]')
 assert 'SYN-004' in p.inner_text('#tbl')
 assert not errors,errors
 print('Auto navigation, CSV, AI, scenarios, mobile layout and evidence passed.')
 b.close()
server.shutdown()
