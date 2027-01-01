# Servidor de archivos con ruta secreta (solo lectura)
import http.server,os,sys
T=os.environ['TOK']; R='/root/work/out'
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(s,p):
        p=p.split('?')[0].lstrip('/').split('/',1)
        if p[0]!=T or len(p)<2 or '..' in p[1]: return '/nonexistent'
        return os.path.join(R,p[1])
    def list_directory(s,p): s.send_error(404)
http.server.ThreadingHTTPServer(('0.0.0.0',8000),H).serve_forever()
