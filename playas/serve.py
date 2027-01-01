"""Transferencia de archivos del servidor: GET/PUT bajo /root/x con clave en la cabecera X-K."""
import http.server,os,shutil
K=os.environ['CLAVE']; R='/root/x'; os.makedirs(R,exist_ok=True)
class H(http.server.BaseHTTPRequestHandler):
    def ok(s):
        p=os.path.realpath(R+s.path.split('?')[0])
        if s.headers.get('X-K')!=K or not p.startswith(R+'/'): s.send_response(403); s.end_headers(); return None
        return p
    def do_GET(s):
        p=s.ok()
        if not p: return
        if not os.path.isfile(p): s.send_response(404); s.end_headers(); return
        n=os.path.getsize(p); a,b=0,n-1; r=s.headers.get('Range')
        if r: q=r.split('=')[1].split('-'); a=int(q[0]); b=min(n-1,int(q[1])) if q[1] else n-1
        s.send_response(206 if r else 200); s.send_header('Content-Length',str(b-a+1)); s.end_headers()
        with open(p,'rb') as f:
            f.seek(a); k=b-a+1
            while k>0: d=f.read(min(1<<20,k)); s.wfile.write(d); k-=len(d)
    def do_PUT(s):
        p=s.ok()
        if not p: return
        os.makedirs(os.path.dirname(p),exist_ok=True); n=int(s.headers['Content-Length'])
        with open(p+'.t','wb') as f:
            while n>0: d=s.rfile.read(min(1<<20,n)); f.write(d); n-=len(d)
        os.replace(p+'.t',p); s.send_response(200); s.end_headers()
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('0.0.0.0',8000),H).serve_forever()
