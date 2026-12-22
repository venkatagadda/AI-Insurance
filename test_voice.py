"""Exercise browser UI in isolation using mock speech events, never a real microphone."""
from http.server import ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
from serve import Handler

MOCK = """
window.audio=[];
window.recCount=0;
Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>({getTracks:()=>[{stop(){}}]})}});
class FakeMic {
  start(){window.recCount++;window.mic=this;this.onstart()}
  result(text,final=true){
    this.onresult({results:[Object.assign([{transcript:text}],{isFinal:final})]})
  }
  abort(){this.aborted=true;this.onend()}
  stop(){this.onend()}
}
Object.defineProperty(window,'SpeechRecognition',{value:undefined});
Object.defineProperty(window,'webkitSpeechRecognition',{value:FakeMic});
Object.defineProperty(window,'SpeechSynthesisUtterance',{value:class {constructor(text){this.text=text}}});
Object.defineProperty(window,'speechSynthesis',{value:{
  speak(u){window.nowPlaying=u;audio.push(u.text);u.onstart()},
  cancel(){window.nowPlaying?.onerror()}
}});
window.finishPlayback=()=>{
 for(let n=0;n<50&&document.querySelector('#listen').ariaPressed==='true';n++)window.nowPlaying.onend()
}
"""
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
errors=[]
try:
    with sync_playwright() as pw:
        import shutil
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        def load(setup):
            page=browser.new_page()
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.set_default_timeout(2500)
            page.add_init_script(setup)
            page.goto(url)
            return page
        page=load(MOCK)
        ev=page.evaluate
        assert ev('recCount===0 && audio.length===0 && window.isSecureContext')
        assert page.locator('#talk').is_enabled()
        assert page.is_checked('#speakReplies')
        page.fill('#q','Explain policy 29')
        page.press('#q','Enter')
        ev('finishPlayback()')
        assert ev("audio.join(' ').includes('10,000 dollars') && recCount===0")
        page.reload()
        assert ev('recCount===0 && audio.length===0')
        page.fill('#q','Keep my draft')
        page.click('#talk')
        assert page.locator('#talk').inner_text()=='Cancel'
        ev("mic.result('Explain',false)")
        assert page.locator('#log div').count()==1
        ev("mic.result('Explain policy number thirty.')")
        assert page.locator('#q').input_value()=='Keep my draft'
        assert 'SYN-030' in page.locator('#log div').last.inner_text()
        ev('finishPlayback()')
        print(ev("audio.join(' ')"))
        assert ev("audio.join(' ').includes('18,000 dollars') && audio.join(' ').includes('Coverage selection')")
        for query in ['Explain S Y N zero three zero','Explain SYN-030','policy 030','Policy thirty','policy number 30?','policy id 30']:
            assert page.evaluate("x=>answer(x).startsWith('SYN-030')",query),query
        assert ev("answer('why did policy twenty-nine go up?').startsWith('SYN-029')")
        assert ev("answer('policy 80').startsWith('Unknown policy')")
        assert ev("answer('Approve policy 30').includes('human review')")
        assert ev("answer('show me the critical policies').startsWith('17 critical')")
        assert ev("rows.every(x=>spokenText(answer(x['Policy ID'])).startsWith('policy '+Number(x['Policy ID'].slice(4))+','))")
        ev("audio.length=0")
        page.click('#talk')
        ev("mic.result('Compare scenarios.');finishPlayback()")
        print(ev("audio.join(' ')"))
        assert ev("audio.join(' ').includes('minus 20,410 dollars and 60 cents') && audio.join(' ').includes('minus 2.42 percent')")
        assert page.locator('#listen').inner_text()=='Play reply'
        page.click('#listen')
        assert page.locator('#listen').inner_text()=='Stop'
        page.click('#talk')
        assert page.locator('#listen').is_disabled()
        count=page.locator('#log div').count()
        page.keyboard.press('Escape')
        ev("mic.result('Explain policy one')")
        assert page.locator('#log div').count()==count
        assert ev('mic.aborted')
        for error in ['not-allowed','network','no-speech','audio-capture']:
            page.click('#talk')
            page.evaluate("err=>mic.onerror({error:err})",error)
            assert page.locator('#voiceStatus').get_attribute('data-error')=='true'
            assert page.locator('#talk').inner_text()=='Talk'
        page.click('#listen')
        ev("nowPlaying.onerror({error:'not-allowed'})")
        assert 'Tap Play reply' in page.locator('#voiceStatus').inner_text()
        page.click('#listen')
        ev("nowPlaying.onerror()")
        assert 'Playback failed' in page.locator('#voiceStatus').inner_text()
        page.click('#listen')
        page.uncheck('#speakReplies')
        assert page.locator('#listen').inner_text()=='Play reply'
        page.reload()
        assert not page.is_checked('#speakReplies')
        ev("audio.length=0")
        page.fill('#q','Critical policies')
        page.press('#q','Enter')
        assert ev("audio.length===0")
        page.click('#listen')
        assert ev("audio[0].startsWith('17 critical policies')")
        page.click('#listen')
        assert page.locator('#listen').inner_text()=='Play reply'
        for w in [320,375,768,951,1280]:
            page.set_viewport_size(dict(width=w,height=850))
            assert ev("document.documentElement.scrollWidth<=innerWidth"),w
            assert ev("document.querySelector('.voiceBar').scrollWidth<=document.querySelector('.voiceBar').clientWidth"),w
        fallback=load("""
          for(const name of ['SpeechRecognition','webkitSpeechRecognition','speechSynthesis','SpeechSynthesisUtterance']){
            Object.defineProperty(window,name,{value:undefined})
          }
        """)
        assert fallback.locator('#talk').is_disabled() and fallback.locator('#listen').is_disabled()
        assert not fallback.is_checked('#speakReplies')
        fallback.fill('#q','Explain policy 29')
        fallback.press('#q','Enter')
        assert 'Exposure impact $10,000' in fallback.locator('#log div').last.inner_text()
        assert not errors,errors
        browser.close()
finally:
    server.shutdown()
    server.server_close()
print('Voice UI checks passed with simulated browser speech.')
