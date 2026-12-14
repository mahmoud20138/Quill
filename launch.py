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
# Bind the optional launcher credential to this exact local provider only.
# Editing the list of presets must never redirect it to a different service.
LOCAL_KEY_BASE = 'http://localhost:20128/v1'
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

    def relay_stream(self,response):
        # A close-delimited response allows incremental SSE delivery over HTTP/1.0.
        # Never issue a second response if a stream ends unexpectedly.
        self.close_connection=True
        try:
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Connection','close')
            self.end_headers()
            remaining=LIMIT
            while remaining>0:
                part=response.read1(min(16384,remaining))
                if not part:
                    break
                self.wfile.write(part)
                self.wfile.flush()
                remaining-=len(part)
        except (OSError,HTTPException):
            return

    def handle_call(self):
        host = '127.0.0.1:'+str(self.server.server_port)
        if self.headers.get('Host') != host or self.headers.get('Origin','http://'+host) != 'http://'+host:
            return self.reply(403)
        if self.command=='GET' and self.path=='/':
            page=(ROOT/'index.html').read_bytes()
            tag=f'<meta name="quill-bridge" content="{SECRET}">'.encode()
            if os.environ.get('QUILL_LOCAL_API_KEY','').strip():
                tag+=f'<meta name="quill-local-key-base" content="{LOCAL_KEY_BASE}">'.encode()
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
        elif not detector and base==LOCAL_KEY_BASE:
            key=os.environ.get('QUILL_LOCAL_API_KEY','').strip()
            if key:
                if not key.isascii() or not key.isprintable() or ' ' in key:
                    return self.reply(400)
                headers['Authorization']='Bearer '+key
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
            chat=self.path=='/api/chat/completions'
            if chat and self.headers.get('Accept')=='text/event-stream':
                headers['Accept']='text/event-stream'
            req=Request(endpoint,data=body,headers=headers,method=self.command)
            # Bound upstream socket waits even after the browser has gone away.
            timeout=35 if detector else 70 if chat else 15
            with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=timeout) as response:
                if chat and response.headers.get_content_type()=='text/event-stream':
                    return self.relay_stream(response)
                payload=response.read(LIMIT+1)
        except HTTPError as exc:
            data=b'{}'
            # Forward only an explicit model error message, never an HTML page,
            # response headers, detector errors or unbounded provider metadata.
            with exc:
                if not detector and exc.headers.get_content_type()=='application/json':
                    try:
                        payload=json.loads(exc.read(16384))
                        error=payload.get('error') if isinstance(payload,dict) else None
                        message=error.get('message') if isinstance(error,dict) else error
                        if isinstance(message,str):
                            key=headers.get('Authorization','').removeprefix('Bearer ')
                            if key:
                                message=message.replace(key,'[redacted]')
                            data=json.dumps({'error':message[:512]}).encode()
                    except (OSError,HTTPException,ValueError,RecursionError):
                        pass
            return self.reply(exc.code if 400<=exc.code<600 else 502,data)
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
