from pathlib import Path
import json, re
import shutil
def publish(car):
    html=Path('auto.html' if car else 'Copilot.html').read_text(encoding='utf-8')
    html=html.replace('href="Copilot.html"', 'href="./"')
    start=html.index('const rows=')+len('const rows=')
    rows,end=json.JSONDecoder().raw_decode(html,start)
    assert len(rows)==30
    keys={'Policy ID','Segment','Old premium $','New premium $','Change $','Change %','Rating assumption impact $','Materiality','Largest driver','Largest driver impact $','Exposure impact $','Rate only %','Rate only materiality','MAE','Estimate','Terms','terms'}
    if car:keys.update(['Make','Model','Model year','Old annual miles','New annual miles'])
    data=[]
    for n,r in enumerate(rows,1):
        assert r['Policy ID']==('AUTO-' if car else 'SYN-')+f'{n:03}' and r['Segment'] in ('Coastal','Rural','Inland')
        assert keys<=r.keys()
        data.append({k:v for k,v in r.items() if k in keys or k.endswith((' rate $',' selection impact $')) or k.startswith('Scenario ')})
    html=html[:start]+json.dumps(data,separators=(',',':')).replace('<',r'\u003c')+html[end:]
    html=html[:html.index('<label id=ai hidden>')]+html[html.index('</aside>'):]
    html=html[:html.index(' if(!ai.hidden')]+ '}' +html[html.index('\nfunction spokenText'):]
    html=re.sub(r"if\(location.protocol.*?\n","",html)
    html=html.replace('Send ↑','Send').replace('See synthetic.xlsx for every multiplier. ','')
    html=html.replace('Try saying “Explain policy thirty” or “Compare scenarios.”','Ask about a policy or compare scenarios. For voice input, tap Talk and say “Explain policy thirty.”')
    html=html.replace('Microphone access was denied. Allow it in site settings or type your question.','Open this page directly in Chrome. In the address bar, select site controls, allow Microphone, then reload. You can also dictate using your keyboard in the question box.')
    html=html.replace('Try a supported browser on localhost or type your question.','Use keyboard dictation in the question box or type your question.')
    html=html.replace('Voice input needs a compatible browser such as Chrome on localhost or HTTPS. You can still type.','Open this link directly in Chrome for voice chat or use keyboard dictation in the question box.')
    html=html.replace('font:15px/1.5','font:16px/1.5').replace('font-size:13px','font-size:14px').replace('font-size:12px;letter-spacing:.06em','font-size:14px;letter-spacing:.02em')
    html=html.replace('<meta charset=utf-8>', '<meta charset=utf-8><meta name="robots" content="noindex,nofollow"><meta name="description" content="Compare premium changes on 30 synthetic insurance policies by voice or text.">')
    html=html.replace('</style>',"""
    #q{font-size:16px}
    .voiceBar label{font-size:14px}
    #log{height:320px}
    @media(max-width:600px){
     header small{font-size:12px}
     .stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:14px 0}
     .stats div{min-width:0;padding:10px}
     .stats strong{font-size:clamp(14px,4.45vw,19px)}
     .stats label{font-size:13px}
     main{padding-top:16px}
     article,aside{padding:12px}
     #log{height:225px}
    }
    </style>""")
    html=html.replace('Try Chrome on localhost','Open this page directly in Chrome')
    assert not any(x in html for x in ['Ollama','localhost','/interpret','Run ID','synthetic.xlsx','127.0.0.1','http://','https://','fetch('])
    Path('docs','auto.html' if car else 'index.html').write_text(html,encoding='utf-8')

if __name__=='__main__':
    Path('docs').mkdir(exist_ok=True)
    for car in (False,True):publish(car)
    for name in ('evidence.pdf','auto-evidence.pdf','synthetic-auto.csv'):
        if Path(name).exists():shutil.copyfile(name,Path('docs',name))
