"""Controlador de la web: presenta datos del modelo a la vista."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, unquote, parse_qs
from Modelo.estadistica import ejecutar_experimentos, guardar_resultados, obtener_traza_anual, RAIZ

VISTA = RAIZ / 'Vista'
EXTENSIONES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
 '.js':'application/javascript; charset=utf-8','.png':'image/png','.svg':'image/svg+xml'}

class Controlador(BaseHTTPRequestHandler):
    def do_GET(self):
        solicitud = urlparse(self.path)
        ruta = unquote(solicitud.path)
        if ruta == '/api/traza':
            try:
                q = parse_qs(solicitud.query)
                s = int(q['s'][0]); objetivo = int(q['S'][0]); anio = int(q['anio'][0])
                dias = obtener_traza_anual(s, objetivo, anio)
                datos = json.dumps({'s': s, 'S': objetivo, 'anio': anio, 'dias': dias}, ensure_ascii=False).encode('utf8')
                self.responder(datos, 'application/json; charset=utf-8')
            except (KeyError, ValueError, IndexError):
                self.send_error(400, 'Parámetros de simulación inválidos')
            return
        if ruta == '/api/resultados':
            archivo = RAIZ / 'resultados' / 'resumen.json'
            self.responder(archivo.read_bytes(), 'application/json; charset=utf-8')
            return
        if ruta == '/': ruta = '/index.html'
        archivo = (VISTA / ruta.lstrip('/')).resolve()
        if not archivo.is_relative_to(VISTA) or not archivo.is_file():
            self.send_error(404, 'Archivo no encontrado')
            return
        self.responder(archivo.read_bytes(), EXTENSIONES.get(archivo.suffix,'application/octet-stream'))

    def responder(self, contenido, tipo):
        self.send_response(200)
        self.send_header('Content-Type',tipo)
        self.send_header('Content-Length',str(len(contenido)))
        self.end_headers()
        self.wfile.write(contenido)


def iniciar_servidor(puerto=8000):
    if not (RAIZ / 'resultados' / 'resumen.json').exists():
        print('Generando datos la primera vez...')
        resultados, replicas = ejecutar_experimentos()
        guardar_resultados(resultados, replicas)
    print(f'Abre en tu navegador: http://localhost:{puerto}')
    ThreadingHTTPServer(('127.0.0.1', puerto),Controlador).serve_forever()
