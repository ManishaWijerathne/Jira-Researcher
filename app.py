"""Run: python app.py [--port 8765] ; synthetic local-only demonstration."""
from __future__ import annotations
import argparse
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import knowledge

STATIC = Path(__file__).parent / 'static'
class Handler(BaseHTTPRequestHandler):
    db = knowledge.DEFAULT_DB
    allow_reset = True
    def _json(self,obj,status=200):
        raw=json.dumps(obj,ensure_ascii=False,indent=2).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers();self.wfile.write(raw)
    def _html(self):
        raw=(STATIC/'index.html').read_bytes()
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'")
        self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        url=urlparse(self.path);p=url.path;q=parse_qs(url.query)
        try:
            if p=='/': return self._html()
            if p=='/static/app.js':return self._static('app.js','text/javascript; charset=utf-8')
            if p=='/static/style.css':return self._static('style.css','text/css; charset=utf-8')
            if p=='/api/summary':return self._json({**knowledge.overview(self.db), 'demo_mode':self.allow_reset})
            if p=='/api/cases':return self._json(knowledge.cases(self.db))
            if p=='/api/search':return self._json(knowledge.search(q.get('q',[''])[0],include_leads=q.get('leads',['false'])[0]=='true', db=self.db))
            if p.startswith('/api/cases/'):
                d=knowledge.case_detail(p.split('/')[-1],self.db);return self._json(d,200 if d else 404)
            if p.startswith('/api/evidence/'):
                d=knowledge.evidence_detail(p.split('/')[-1],self.db);return self._json(d,200 if d else 404)
            if p.startswith('/api/reviews/'):
                return self._json(knowledge.review_history(p.split('/')[-1],self.db))
            return self._json({'error':'Not found'},404)
        except (ValueError,KeyError) as exc:return self._json({'error':str(exc)},400)
        except Exception:
            self.log_error('Internal request failure');return self._json({'error':'Internal error'},500)
    def _static(self,name,mime):
        raw=(STATIC/name).read_bytes();self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        try:
            media_type=self.headers.get('Content-Type','').split(';')[0].strip().lower()
            if media_type!='application/json':
                return self._json({'error':'JSON content type required'},415)
            origin=self.headers.get('Origin')
            allowed={f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}
            if origin and origin not in allowed:
                return self._json({'error':'Cross-origin writes disabled'},403)
            length=int(self.headers.get('Content-Length','0'))
            if length<1 or length>40_000: return self._json({'error':'Invalid request size'},413)
            body=json.loads(self.rfile.read(length))
            if not isinstance(body,dict):raise ValueError('Expected JSON object')
            if self.path=='/api/plan/patch':return self._json(knowledge.plan_patch(str(body.get('patch','')),str(body.get('topic','waiver')),include_leads=bool(body.get('include_leads'))))
            if self.path=='/api/plan/jira':return self._json(knowledge.plan_jira(str(body.get('issue_key','')),include_leads=bool(body.get('include_leads'))))
            if self.path=='/api/review':return self._json(knowledge.review_decision(str(body.get('claim_id','')),str(body.get('verdict','')),str(body.get('note','')),str(body.get('proposed_statement','')),db=self.db))
            if self.path=='/api/reset':
                if not self.allow_reset: return self._json({'error':'Reset is disabled for imported knowledge packs'},403)
                knowledge.initialize(self.db,reset=True);return self._json({'ok':True,'message':'Synthetic demo reset'})
            return self._json({'error':'Not found'},404)
        except (json.JSONDecodeError,ValueError,TypeError) as exc:return self._json({'error':str(exc)},400)
        except Exception:
            self.log_error('Internal request failure');return self._json({'error':'Internal error'},500)
    def log_message(self, fmt, *args):
        # This demo deliberately avoids logging posted payloads.
        sys.stderr.write('[demo] '+fmt%args+'\n')

def main():
    parser=argparse.ArgumentParser(description='Synthetic Jira knowledge and test intelligence demo')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--db',type=Path,default=knowledge.DEFAULT_DB,help='Local SQLite path (pre-imported packs supported)')
    parser.add_argument('--seed-demo',action='store_true',help='Populate fictional sample cases in a custom DB')
    args=parser.parse_args()
    if not 1024<=args.port<=65535:parser.error('Port must be 1024..65535')
    demo_mode=args.seed_demo or args.db.resolve()==knowledge.DEFAULT_DB.resolve()
    knowledge.initialize(args.db,seed_demo=demo_mode)
    Handler.db=args.db
    Handler.allow_reset=demo_mode
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    print(f'Demo running on http://127.0.0.1:{args.port} (local-only knowledge; do not expose on a network)',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
