"""Serve Quill locally and forward chat requests only to supported endpoints."""
import json
import os
from http.client import HTTPException
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parent
BASES = {url.rstrip('/') for url in json.loads((ROOT/'providers.json').read_text()).values() if url}
SECRET = secrets.token_hex(24)
LIMIT = 8 * 1024 * 1024

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def allowed(base):
    if base in BASES:
        return True
    try:
        u = urlsplit(base)
        return (u.scheme in ('http','https') and u.hostname in ('127.0.0.1','localhost','::1')
                and not (u.username or u.password or u.query or u.fragment)
                and u.port is not None and u.path in ('','/v1'))
    except ValueError:
        return False

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data=b'{}', mime='application/json'):
        # Both end_headers and the body may hit a closed browser socket.
        try:
            self.send_response(status)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionError, TimeoutError):
            self.close_connection=True

    def handle(self):
        try:
            super().handle()
        except (ConnectionError, TimeoutError):
            self.close_connection=True

    def handle_call(self):
        host = '127.0.0.1:'+str(self.server.server_port)
        if self.headers.get('Host') != host or self.headers.get('Origin','http://'+host) != 'http://'+host:
            return self.reply(403)
        if self.command=='GET' and self.path=='/':
            page=(ROOT/'index.html').read_bytes()
            tag=f'<meta name="quill-bridge" content="{SECRET}">'.encode()
            return self.reply(200,page.replace(b'<title>',tag+b'<title>',1),'text/html; charset=utf-8')
        if (self.command,self.path) not in [('GET','/api/models'),('POST','/api/chat/completions'),('POST','/api/detect')]:
            return self.reply(404)
        base=self.headers.get('X-Quill-Base','')
        detector=self.path=='/api/detect'
        if self.headers.get('X-Quill-Bridge')!=SECRET or (not detector and not allowed(base)):
            return self.reply(403)
        headers={'Content-Type':'application/json'}
        if self.headers.get('Authorization'):
            headers['Authorization']=self.headers['Authorization']
        body=None
        if self.command=='POST':
            try:
                n=int(self.headers.get('Content-Length','0'))
            except ValueError:
                return self.reply(400)
            if not 0<n<=LIMIT:
                return self.reply(413)
            body=self.rfile.read(n)
            if len(body)!=n:
                self.close_connection=True
                return
        # Handle upstream errors separately. Never retry a failed browser write.
        try:
            endpoint='https://api.sapling.ai/api/v1/aidetect' if detector else base+self.path[4:]
            req=Request(endpoint,data=body,headers=headers,method=self.command)
            with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=600) as response:
                payload=response.read(LIMIT+1)
        except HTTPError as exc:
            exc.close()
            return self.reply(exc.code if 400<=exc.code<600 else 502)
        except TimeoutError:
            return self.reply(504)
        except (OSError,ValueError,HTTPException):
            return self.reply(502)
        if len(payload)>LIMIT:
            return self.reply(413)
        self.reply(200,payload)
    do_GET=do_POST=handle_call

if __name__=='__main__':
    # Saved profiles are scoped to the browser origin, including its port.
    try:
        port=int(os.environ.get('QUILL_PORT','49393'))
        if not 1 <= port <= 65535:
            raise ValueError
        server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    except ValueError:
        raise SystemExit('QUILL_PORT must be between 1 and 65535.')
    except OSError as exc:
        raise SystemExit(f'Cannot start Quill on port {port}. Close the other launcher or set QUILL_PORT. {exc}')
    with server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print('Quill is running at',url,'\nKeep this window open. Press Ctrl+C to stop.')
        webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
