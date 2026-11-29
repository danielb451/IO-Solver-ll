from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, webbrowser
import numpy as np
from solver import SOLVERS
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(Path(__file__).parent/'static'),**kw)
    def do_POST(self):
        try:
            if self.path not in ['/api/'+k for k in SOLVERS]: raise ValueError('Ruta desconocida.')
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=1000000: raise ValueError('Solicitud demasiado grande o vacía.')
            data=json.loads(self.rfile.read(size)); out=SOLVERS[self.path.split('/')[-1]](data)
            status=200
            body=json.dumps(out,ensure_ascii=False,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else list(x)).encode()
        except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,np.linalg.LinAlgError) as e:
            status=400; body=json.dumps({'error':str(e)},ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
if __name__=='__main__':
    port=int(os.environ.get('PORT','8000')); print(f'IO Solver II: http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
