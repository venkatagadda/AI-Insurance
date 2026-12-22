"""Optional local GenAI layer. Serves only the built dashboard."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
import json, os

DASHBOARD = Path(__file__).resolve().with_name("Copilot.html")

class Handler(BaseHTTPRequestHandler):
    def reply(self,content,kind):
        self.send_response(200)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma','no-cache')
        self.send_header('Expires','0')
        self.send_header('X-Dashboard-Path',str(DASHBOARD))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        file=urlsplit(self.path).path
        types={'/factor-audit.js':'application/javascript; charset=utf-8','/auto.html':'text/html; charset=utf-8','/auto-evidence.pdf':'application/pdf','/synthetic-auto.csv':'text/csv'}
        if file in types:
            target=DASHBOARD.with_name(file[1:].split('?')[0])
            if target.is_file():return self.reply(target.read_bytes(),types[file])
            return self.send_error(404)
        if urlsplit(self.path).path == "/evidence.pdf":
            pdf = DASHBOARD.with_name("evidence.pdf")
            if pdf.is_file():
                return self.reply(pdf.read_bytes(), "application/pdf")
            return self.send_error(404)
        if urlsplit(self.path).path not in ('/', '/Copilot.html', '/index.html'):
            return self.send_error(404)
        if not DASHBOARD.is_file():
            return self.send_error(404, "Extract Copilot.html and serve.py into the same folder")
        script_version = str(int(DASHBOARD.with_name('factor-audit.js').stat().st_mtime))
        content=DASHBOARD.read_bytes().replace(b'</html>',('<script src="/factor-audit.js?v='+script_version+'"></script></html>').encode())
        self.reply(content,'text/html; charset=utf-8')

    def do_POST(self):
        if (self.path!='/interpret' or self.headers.get('Origin')!='http://127.0.0.1:8777'
                or self.headers.get('Content-Type')!='application/json'):
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=8192:
                return self.send_error(413)
            evidence=json.loads(self.rfile.read(size))['evidence']
            body=dict(model=os.getenv('OLLAMA_MODEL','llama3.2:3b'),stream=False,
                      system='Explain the supplied synthetic insurance evidence in two plain English sentences. Then add an exact heading “Factors affected for this policy” and list each affected factor with INCREASED/DECREASED/UNCHANGED and its percentage in brackets. Include the old and new premium calculations. Distinguish observed, model and non-rating effects. Never approve, quote or recommend a rate.',
                      prompt=evidence,options=dict(temperature=0,num_predict=160))
            req=Request('http://127.0.0.1:11434/api/generate',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=90) as response:
                output=json.load(response)['response']
            self.reply(json.dumps(dict(response=output)).encode(),'application/json')
        except (OSError,ValueError,TypeError,KeyError):
            self.send_error(502)

if __name__=='__main__':
    if not DASHBOARD.is_file():
        raise SystemExit("Extract the entire ZIP before running serve.py. Copilot.html must be beside serve.py.")
    try:
        server = ThreadingHTTPServer(('127.0.0.1',8777),Handler)
    except OSError as exc:
        raise SystemExit(f"Could not start the local server on port 8777. Close any earlier copy and retry. {exc}")
    print('Open http://127.0.0.1:8777 in Chrome. Leave this window open. Press Ctrl+C to stop.',flush=True)
    with server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
