"""Visualizador didactico del GRASP de niveles de plataformas.

NO es parte de la entrega: sirve para estudiar el algoritmo. Ejecuta el
programa en C++ (../grasp-plataformas/grasp) con los parametros que se
ingresan en el navegador y muestra el nivel generado y sus valores.

Uso (Python 3, sin bibliotecas extra):
    python3 visualizador/visualizador.py [puerto]
Abre http://127.0.0.1:8000 (o el puerto indicado) en el navegador.

Lo que se calcula aqui en Python (recta de minimos cuadrados, D, saltos
validos, residuos) es una copia de la logica del C++ para poder dibujarla
y explicarla. Si D o la validez de un salto no coinciden con el C++, la
pagina lo avisa.
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
CODIGO = os.path.normpath(os.path.join(AQUI, '..', 'grasp-plataformas'))
BINARIO = os.path.join(CODIGO, 'grasp')
ANCHO, ALTO, H_MAX = 150, 16, 15
SALTO_ALTO, SALTO_LARGO = 4, 6   # altura maxima del salto y alcance a la misma altura
NOMBRE_ELEM = {0: 'ninguno', 1: 'enemigo', 2: 'obstaculo'}


# ---------------------------------------------------------------------------
# Copia en Python de las funciones del modelo (solucion.cpp)
# ---------------------------------------------------------------------------
def altura_arco(dx, dy, d):
    """Parabola de altura maxima 4 que pasa por el aterrizaje (dx, dy), como
    alturaArco en solucion.cpp: vertice en c = dx / (1 + sqrt(1 - dy/4))."""
    c = dx / (1.0 + math.sqrt(1.0 - dy / SALTO_ALTO))
    return SALTO_ALTO - SALTO_ALTO * (d - c) ** 2 / (c * c)


def max_dx(dy):
    """maxDx(dy) = floor(3 * (1 + sqrt(1 - dy/4))): 3, 4, 5, 5 al subir 4, 3, 2, 1;
    6 a la misma altura; 6, 6, 6, 7, 8, 9 al bajar 1, 2, 3, 4, 8, 15 (la
    parabola sigue bajando; BAJADA_EXTENDIDA = 1 en el C++)."""
    if dy > SALTO_ALTO:
        return 0
    medio = SALTO_LARGO / 2.0
    return int(math.floor(medio * (1.0 + math.sqrt(1.0 - dy / SALTO_ALTO)) + 1e-9))


def revisar_salto(B, a, b):
    """Igual que saltoValido(B, a, b), pero devuelve el motivo si falla."""
    dx = B[b]['x'] - B[a]['x']
    dy = B[b]['h'] - B[a]['h']
    if dx < 1:
        return False, 'dx < 1'
    if dx > max_dx(dy):
        return False, f'dx = {dx} > maxDx({dy}) = {max_dx(dy)}'
    hmin = min(B[a]['h'], B[b]['h'])
    for k in range(a + 1, b):
        d = B[k]['x'] - B[a]['x']
        if altura_arco(dx, dy, d) < B[k]['h'] - B[a]['h'] + 1:
            return False, f'el arco no pasa sobre el obstaculo en x = {B[k]["x"]}'
        if B[k]['h'] < hmin:
            return False, f'R6: obstaculo en x = {B[k]["x"]} bajo el camino'
    return True, 'ok'


def recta(B):
    """Recta de minimos cuadrados h^(x) = corte + pend * x (calcularLinealidad)."""
    n = len(B)
    if n < 2:
        return 0.0, 0.0
    sx = sum(b['x'] for b in B)
    sh = sum(b['h'] for b in B)
    sxh = sum(b['x'] * b['h'] for b in B)
    sxx = sum(b['x'] * b['x'] for b in B)
    pend = (n * sxh - sx * sh) / (n * sxx - sx * sx)
    corte = (sh - pend * sx) / n
    return corte, pend


def analizar(B, inst):
    """Valores didacticos de una solucion (lista de bloques)."""
    n = len(B)
    corte, pend = recta(B)
    for i, b in enumerate(B):
        b['i'] = i
        b['residuo'] = b['h'] - (corte + pend * b['x'])
    D = sum(abs(b['residuo']) for b in B) / n if n >= 2 else 0
    seguros = [i for i, b in enumerate(B) if b['e'] != 2]
    saltos = []
    for a, b in zip(seguros, seguros[1:]):
        ok, motivo = revisar_salto(B, a, b)
        saltos.append({
            'a': a, 'b': b, 'xa': B[a]['x'], 'xb': B[b]['x'],
            'ha': B[a]['h'], 'hb': B[b]['h'],
            'dx': B[b]['x'] - B[a]['x'], 'dy': B[b]['h'] - B[a]['h'],
            'maxDx': max_dx(B[b]['h'] - B[a]['h']),
            'obstaculos': b - a - 1, 'ok': ok, 'motivo': motivo,
        })
    ne = sum(1 for b in B if b['e'] == 1)
    no = sum(1 for b in B if b['e'] == 2)
    hs = [b['h'] for b in B]
    dxs = [B[i + 1]['x'] - B[i]['x'] for i in range(n - 1)]
    return {
        'corte': corte, 'pend': pend, 'D': D, 'D_norm': D / H_MAX,
        'variacion': sum(abs(hs[i + 1] - hs[i]) for i in range(n - 1)),
        'cambios_altura': sum(1 for i in range(n - 1) if hs[i + 1] != hs[i]),
        'alturas_distintas': len(set(hs)),
        'n': n, 'enemigos': ne, 'obstaculos': no,
        'delta_plat': abs(n - inst['plataformas']),
        'delta_enem': abs(ne - inst['enemigos']),
        'delta_obst': abs(no - inst['obstaculos']),
        'saltos': saltos,
        'saltos_invalidos': sum(1 for s in saltos if not s['ok']),
        'seguros': len(seguros),
        'dx_hist': {d: dxs.count(d) for d in range(1, 10)},
        'tercios': [sum(1 for b in B if b['x'] * 3 // ANCHO == t) for t in range(3)],
    }


# ---------------------------------------------------------------------------
# Ejecucion del programa en C++ y lectura de su salida
# ---------------------------------------------------------------------------
def leer_salida(texto):
    """Lee el archivo que escribe escribirSolucion."""
    L = texto.splitlines()
    res = {}
    i = 0
    while i < len(L) and not L[i].startswith('grilla'):
        partes = L[i].split()
        if len(partes) >= 2:
            res[partes[0]] = ' '.join(partes[1:])
        i += 1
    j = next(k for k, l in enumerate(L) if l.startswith('bloques '))
    n = int(L[j].split()[1])
    B = []
    for l in L[j + 1:j + 1 + n]:
        x, h, e = map(int, l.split())
        B.append({'x': x, 'h': h, 'e': e})
    res['grilla'] = L[i + 1:i + 1 + ALTO] if i < len(L) else []
    return res, B


def leer_consola(texto):
    """Lee la consola de ./grasp: mejoras por iteracion y tabla de alfas."""
    historia, tabla, actual = {}, [], None
    for l in texto.splitlines():
        m = re.match(r'--- alfa = (\S+) ---', l)
        if m:
            actual = m.group(1)
            historia[actual] = []
            continue
        m = re.match(r'\s+iter (\d+): nueva mejor solucion, D = (\S+), violaciones = (\d+)', l)
        if m and actual is not None:
            historia[actual].append({'iter': int(m.group(1)), 'D': float(m.group(2)),
                                     'viol': int(m.group(3))})
            continue
        m = re.match(r'\s*([\d.]+) \|\s*([\d.]+) \|\s*([\d.]+) \|\s*([\d.]+) \|\s*(\d+) \|\s*(\d+) \|\s*([\d.]+)s(.*)', l)
        if m:
            tabla.append({'alfa': m.group(1), 'D_ini': float(m.group(2)),
                          'D_fin': float(m.group(3)), 'D_norm': float(m.group(4)),
                          'variacion': int(m.group(5)), 'viol': int(m.group(6)),
                          't': float(m.group(7)), 'mejor': 'mejor' in m.group(8)})
    return historia, tabla


def compilar():
    if not os.path.exists(BINARIO):
        r = subprocess.run(['make'], cwd=CODIGO, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError('make fallo:\n' + r.stdout + r.stderr)


def ejecutar(p):
    """Corre ./grasp con los parametros del formulario (sin shell)."""
    try:
        P, E, O = int(p['plataformas']), int(p['enemigos']), int(p['obstaculos'])
        it, sem = int(p['iteraciones']), int(p['semilla'])
    except (KeyError, ValueError):
        return {'error': 'plataformas, enemigos, obstaculos, iteraciones y semilla deben ser enteros'}
    obj = p.get('objetivo', 'max')
    alfas = str(p.get('alfas', '0.3')).replace(' ', '')
    if obj not in ('max', 'min') or not re.fullmatch(r'[0-9.,]+', alfas):
        return {'error': 'objetivo debe ser max o min, y alfas una lista como 0,0.3,1'}
    compilar()
    with tempfile.TemporaryDirectory() as tmp:
        f_inst = os.path.join(tmp, 'visual.txt')
        f_sal = os.path.join(tmp, 'salida.txt')
        with open(f_inst, 'w') as f:
            f.write(f'{P} {E} {O} {obj}\n')
        cmd = [BINARIO, f_inst, alfas, str(it), str(sem), f_sal]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            return {'error': 'el programa tardo mas de 5 minutos'}
        if r.returncode != 0 or not os.path.exists(f_sal):
            return {'error': (r.stderr or r.stdout).strip() or 'el programa fallo'}
        with open(f_sal) as f:
            texto = f.read()
    inst = {'plataformas': P, 'enemigos': E, 'obstaculos': O, 'objetivo': obj}
    res, B = leer_salida(texto)
    historia, tabla = leer_consola(r.stdout)
    return {
        'comando': './grasp <instancia> ' + ' '.join(cmd[2:5]),
        'instancia': inst, 'resumen': res, 'bloques': B,
        'analisis': analizar(B, inst), 'historia': historia, 'tabla': tabla,
        'iteraciones': it, 'archivo_salida': texto,
    }


def abrir_salida(ruta_rel):
    """Abre un archivo de salidas/ ya generado (sin volver a ejecutar)."""
    base = os.path.join(CODIGO, 'salidas')
    ruta = os.path.normpath(os.path.join(base, ruta_rel))
    if not ruta.startswith(base + os.sep) or not os.path.isfile(ruta):
        return {'error': 'archivo no encontrado'}
    with open(ruta) as f:
        texto = f.read()
    res, B = leer_salida(texto)
    # La instancia no esta en la salida: se toman las cantidades reales del nivel
    nombre = res.get('instancia', '')
    inst = {'plataformas': len(B), 'enemigos': sum(b['e'] == 1 for b in B),
            'obstaculos': sum(b['e'] == 2 for b in B),
            'objetivo': res.get('objetivo', 'max_').split('_')[0]}
    f_inst = os.path.join(CODIGO, 'instancias', nombre + '.txt')
    if os.path.isfile(f_inst):
        P, E, O, obj = open(f_inst).read().split()[:4]
        inst = {'plataformas': int(P), 'enemigos': int(E), 'obstaculos': int(O), 'objetivo': obj}
    return {'comando': 'archivo ' + ruta_rel, 'instancia': inst, 'resumen': res,
            'bloques': B, 'analisis': analizar(B, inst), 'historia': {}, 'tabla': [],
            'archivo_salida': texto}


def listar_salidas():
    base = os.path.join(CODIGO, 'salidas')
    out = []
    for raiz, _, archivos in os.walk(base):
        for a in sorted(archivos):
            if a.endswith('.txt') and a != 'resumen.txt':
                out.append(os.path.relpath(os.path.join(raiz, a), base))
    return sorted(out)


# ---------------------------------------------------------------------------
# Servidor web
# ---------------------------------------------------------------------------
class Manejador(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        datos = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def do_GET(self):
        if self.path == '/':
            datos = PAGINA.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
        elif self.path == '/api/salidas':
            self._json(listar_salidas())
        else:
            self.send_error(404)

    def do_POST(self):
        largo = int(self.headers.get('Content-Length', 0))
        try:
            p = json.loads(self.rfile.read(largo) or b'{}')
            if self.path == '/api/ejecutar':
                self._json(ejecutar(p))
            elif self.path == '/api/abrir':
                self._json(abrir_salida(p.get('archivo', '')))
            else:
                self.send_error(404)
        except Exception as e:  # se muestra en la pagina
            self._json({'error': f'{type(e).__name__}: {e}'})

    def log_message(self, *args):
        pass


PAGINA = r'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Visualizador GRASP</title>
<style>
:root { --fondo:#f5f6f8; --panel:#fff; --texto:#1d2330; --suave:#5d6677; --borde:#dde1e8;
        --acento:#2f5bd3; --ok:#1e8a4c; --mal:#c62828; }
@media (prefers-color-scheme: dark) {
  :root { --fondo:#15181e; --panel:#1e222a; --texto:#e4e7ee; --suave:#9aa3b5; --borde:#323844;
          --acento:#7ea2ff; --ok:#5cc98c; --mal:#ff7b7b; } }
* { box-sizing:border-box; }
body { margin:0; font:14px/1.45 system-ui, sans-serif; background:var(--fondo); color:var(--texto); }
header { padding:14px 20px; border-bottom:1px solid var(--borde); background:var(--panel); }
header h1 { margin:0; font-size:18px; }
header p { margin:2px 0 0; color:var(--suave); font-size:13px; }
main { padding:16px 20px; display:grid; gap:16px; }
main > *, .dos > * { min-width:0; }
.panel { background:var(--panel); border:1px solid var(--borde); border-radius:8px; padding:14px; }
.panel h2 { margin:0 0 10px; font-size:15px; }
form { display:flex; flex-wrap:wrap; gap:10px 14px; align-items:end; }
label { display:flex; flex-direction:column; font-size:12px; color:var(--suave); gap:3px; }
input, select, button { font:inherit; padding:5px 8px; border:1px solid var(--borde); border-radius:5px;
  background:var(--fondo); color:var(--texto); }
input[type=number] { width:88px; }
button { background:var(--acento); color:#fff; border:none; cursor:pointer; padding:7px 14px; }
button.sec { background:transparent; color:var(--acento); border:1px solid var(--acento); }
.presets button { padding:3px 8px; font-size:12px; }
.tarjetas { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:8px; }
.tarjeta { border:1px solid var(--borde); border-radius:6px; padding:8px 10px; }
.tarjeta .v { font-size:20px; font-weight:600; font-variant-numeric:tabular-nums; }
.tarjeta .t { font-size:12px; color:var(--suave); }
.tarjeta .d { font-size:11px; color:var(--suave); }
.ok { color:var(--ok); } .mal { color:var(--mal); }
#lienzo-caja { overflow-x:auto; border:1px solid var(--borde); border-radius:6px; }
canvas { display:block; }
.controles { display:flex; flex-wrap:wrap; gap:14px; margin:8px 0; font-size:13px; align-items:center; }
.controles label { flex-direction:row; align-items:center; color:var(--texto); font-size:13px; }
#info { min-height:42px; font-size:13px; color:var(--suave); margin-top:6px; font-variant-numeric:tabular-nums; }
.leyenda span { display:inline-block; width:12px; height:12px; margin:0 4px -2px 10px; border-radius:2px; }
table { border-collapse:collapse; font-size:12.5px; font-variant-numeric:tabular-nums; }
th, td { padding:3px 8px; border-bottom:1px solid var(--borde); text-align:right; }
th { color:var(--suave); font-weight:500; }
.dos { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
@media (max-width: 900px) { .dos { grid-template-columns:1fr; } }
.scroll { max-height:340px; overflow:auto; }
pre { font:11px/1.2 ui-monospace, monospace; overflow-x:auto; margin:0; }
details summary { cursor:pointer; color:var(--acento); }
#estado { color:var(--suave); font-size:13px; }
.nota { font-size:12px; color:var(--suave); margin:6px 0 0; }
</style>
</head>
<body>
<header>
  <h1>Visualizador GRASP — Niveles de plataformas</h1>
  <p>Herramienta de estudio: ejecuta <code>grasp-plataformas/grasp</code> y muestra el nivel y sus valores. No es parte de la entrega.</p>
</header>
<main>
<section class="panel">
  <h2>Instancia y parámetros</h2>
  <form id="form">
    <label>Plataformas <input type="number" name="plataformas" value="75" min="26" max="150"></label>
    <label>Enemigos <input type="number" name="enemigos" value="20" min="0"></label>
    <label>Obstáculos <input type="number" name="obstaculos" value="15" min="0"></label>
    <label>Linealidad <select name="objetivo"><option value="max">max</option><option value="min">min</option></select></label>
    <label>Alfas (lista) <input name="alfas" value="0,0.1,0.3,0.6,1" style="width:140px"></label>
    <label>Iteraciones N <input type="number" name="iteraciones" value="50" min="1"></label>
    <label>Semilla <input type="number" name="semilla" value="1" min="0"></label>
    <button type="submit">Generar nivel</button>
    <span id="estado"></span>
  </form>
  <div class="presets" style="margin-top:10px">Instancias oficiales:
    <button class="sec" data-i="75 20 15 max">1</button>
    <button class="sec" data-i="50 20 15 max">2</button>
    <button class="sec" data-i="75 20 15 min">3</button>
    <button class="sec" data-i="100 20 15 min">4</button>
    <button class="sec" data-i="50 20 15 min">5</button>
    <button class="sec" data-i="75 15 35 min">6</button>
    &nbsp; o abrir una salida ya generada:
    <select id="salidas"><option value="">—</option></select>
  </div>
</section>

<section class="panel" id="res" hidden>
  <h2 id="titulo"></h2>
  <div class="tarjetas" id="tarjetas"></div>
</section>

<section class="panel" id="nivel" hidden>
  <h2>Nivel generado (150 × 16)</h2>
  <div class="controles">
    <label><input type="checkbox" id="vRecta" checked> recta de mínimos cuadrados ĥ(x)</label>
    <label><input type="checkbox" id="vResid"> residuos |h − ĥ| (los que promedia D)</label>
    <label><input type="checkbox" id="vSaltos" checked> saltos entre bloques seguros</label>
    <label><input type="checkbox" id="vRejilla" checked> rejilla</label>
    <label>tamaño de celda <input type="range" id="zoom" min="5" max="22" value="9"></label>
  </div>
  <div class="leyenda">
    <span style="background:#3c3c3c"></span>plataforma
    <span style="background:#dc2828"></span>enemigo (se puede pisar)
    <span style="background:#f08c28"></span>obstáculo (se salta)
    <span style="background:#1e3cdc"></span>inicio
    <span style="background:#28c83c"></span>meta
    <span style="background:#8a2be2"></span>recta
    <span style="background:#e0a800"></span>salto válido
    <span style="background:#c62828"></span>salto inválido
  </div>
  <div id="lienzo-caja" style="margin-top:8px"><canvas id="lienzo"></canvas></div>
  <div id="info">Pasa el mouse sobre una columna para ver el bloque y el salto que llega a él.</div>
  <p class="nota">Arco dibujado: la parábola de altura máxima 4 que pasa por el bloque de aterrizaje (vértice en c = dx / (1 + √(1 − dy/4))). Si se aterriza más abajo el arco sigue bajando y el alcance puede llegar a 9 columnas.</p>
</section>

<section class="dos" id="tablas" hidden>
  <div class="panel">
    <h2>Comparación de alfas (consola de ./grasp)</h2>
    <div id="tablaAlfas"></div>
    <h2 style="margin-top:14px">Evolución: nuevas mejores soluciones por iteración</h2>
    <canvas id="evol" width="520" height="200"></canvas>
    <p class="nota">Cada punto es una iteración GRASP en que apareció una mejor solución (para cada α).</p>
  </div>
  <div class="panel">
    <h2>Distribución</h2>
    <div id="distrib"></div>
  </div>
  <div class="panel">
    <h2>Saltos (pares de bloques seguros consecutivos)</h2>
    <div class="scroll" id="tablaSaltos"></div>
  </div>
  <div class="panel">
    <h2>Bloques</h2>
    <div class="scroll" id="tablaBloques"></div>
  </div>
  <div class="panel" style="grid-column:1/-1">
    <details><summary>Archivo de salida tal como lo escribe escribirSolucion</summary><pre id="crudo"></pre></details>
  </div>
</section>
</main>

<script>
const ANCHO = 150, ALTO = 16, H_MAX = 15;
const COL = { cielo:'#b2e0fa', plat:'#3c3c3c', enem:'#dc2828', obst:'#f08c28', ini:'#1e3cdc', meta:'#28c83c' };
let datos = null;
const $ = id => document.getElementById(id);
const fmt = (v, d=3) => Number(v).toLocaleString('es-CL', {minimumFractionDigits:d, maximumFractionDigits:d});
// Parabola de altura maxima 4 por el aterrizaje (dx, dy): igual que alturaArco en solucion.cpp
const y = (dx, dy, d) => { const c = dx / (1 + Math.sqrt(1 - dy/4)); return 4 - 4 * (d - c) ** 2 / (c * c); };

document.querySelectorAll('.presets button').forEach(b => b.onclick = () => {
  const [p, e, o, obj] = b.dataset.i.split(' ');
  const f = $('form');
  f.plataformas.value = p; f.enemigos.value = e; f.obstaculos.value = o; f.objetivo.value = obj;
  f.requestSubmit();
});

fetch('/api/salidas').then(r => r.json()).then(l => {
  for (const s of l) { const o = document.createElement('option'); o.value = o.textContent = s; $('salidas').appendChild(o); }
});
$('salidas').onchange = e => { if (e.target.value) pedir('/api/abrir', {archivo: e.target.value}); };

$('form').onsubmit = e => {
  e.preventDefault();
  pedir('/api/ejecutar', Object.fromEntries(new FormData($('form'))));
};

async function pedir(url, cuerpo) {
  $('estado').textContent = 'Ejecutando…';
  const t0 = performance.now();
  try {
    const r = await (await fetch(url, {method:'POST', body:JSON.stringify(cuerpo)})).json();
    if (r.error) { $('estado').innerHTML = '<span class="mal">Error: ' + esc(r.error) + '</span>'; return; }
    datos = r;
    $('estado').textContent = 'Listo en ' + fmt((performance.now() - t0) / 1000, 2) + ' s';
    mostrar();
  } catch (err) { $('estado').innerHTML = '<span class="mal">' + esc(String(err)) + '</span>'; }
}
const esc = s => String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));

function tarjeta(t, v, d, cls='') {
  return `<div class="tarjeta"><div class="t">${t}</div><div class="v ${cls}">${v}</div><div class="d">${d||''}</div></div>`;
}

function mostrar() {
  const {instancia:I, resumen:R, analisis:A} = datos;
  ['res','nivel','tablas'].forEach(id => $(id).hidden = false);
  $('titulo').textContent = `Instancia ${I.plataformas} ${I.enemigos} ${I.obstaculos} ${I.objetivo} — ${datos.comando}`;
  const viol = Number(R.violaciones);
  const f = A.delta_plat + A.delta_enem + A.delta_obst;
  const Dcpp = Number(R.linealidad_D);
  const coincide = Math.abs(Dcpp - A.D) < 1e-4;
  $('tarjetas').innerHTML = [
    tarjeta('Violaciones (C++)', viol, viol === 0 ? 'factible' : 'restricciones incumplidas', viol === 0 ? 'ok' : 'mal'),
    tarjeta('f = Δplat + Δenem + Δobst', f, `${A.delta_plat} + ${A.delta_enem} + ${A.delta_obst}`, f === 0 ? 'ok' : 'mal'),
    tarjeta('Linealidad D', fmt(Dcpp), (I.objetivo === 'max' ? 'se minimiza (max linealidad)' : 'se maximiza (min linealidad)') +
            (coincide ? '' : ` · Python: ${fmt(A.D)} ¡no coincide!`), coincide ? '' : 'mal'),
    tarjeta('D / 15', fmt(A.D_norm), 'normalización propia'),
    tarjeta('Recta ĥ(x) = a + b·x', `a=${fmt(A.corte,2)}`, `b = ${fmt(A.pend,4)} por columna`),
    tarjeta('Σ|Δh|', A.variacion, 'variación de alturas'),
    tarjeta('Cambios de altura', A.cambios_altura, `de ${A.n - 1} pares; ${A.alturas_distintas} alturas distintas`),
    tarjeta('Plataformas', A.n, `pedidas: ${I.plataformas}`, A.delta_plat ? 'mal' : 'ok'),
    tarjeta('Enemigos', A.enemigos, `pedidos: ${I.enemigos}`, A.delta_enem ? 'mal' : 'ok'),
    tarjeta('Obstáculos', A.obstaculos, `pedidos: ${I.obstaculos}`, A.delta_obst ? 'mal' : 'ok'),
    tarjeta('Bloques seguros', A.seguros, 'sin obstáculo (se pueden pisar)'),
    tarjeta('Saltos inválidos', A.saltos_invalidos, `de ${A.saltos.length} saltos (revisados en Python)`, A.saltos_invalidos ? 'mal' : 'ok'),
    tarjeta('Bloques por tercio', A.tercios.join(' / '), 'x en 0–49 / 50–99 / 100–149'),
    tarjeta('α de la solución', R.alfa ?? '—', 'el que dio la mejor'),
    tarjeta('Tiempo (C++)', R.tiempo_s ? fmt(R.tiempo_s, 2) + ' s' : '—', 'todos los α'),
  ].join('');
  dibujar();
  tablas();
}

// ----------------------------------------------------------------- nivel
function dibujar() {
  const cs = Number($('zoom').value), cv = $('lienzo'), ctx = cv.getContext('2d');
  const B = datos.bloques, A = datos.analisis;
  cv.width = ANCHO * cs; cv.height = ALTO * cs;
  const px = x => x * cs, py = lvl => (ALTO - lvl) * cs;   // lvl: altura en celdas desde el suelo
  ctx.fillStyle = COL.cielo; ctx.fillRect(0, 0, cv.width, cv.height);
  if ($('vRejilla').checked) {
    ctx.strokeStyle = 'rgba(0,0,0,0.07)'; ctx.lineWidth = 1;
    for (let x = 0; x <= ANCHO; x++) { ctx.beginPath(); ctx.moveTo(px(x)+.5, 0); ctx.lineTo(px(x)+.5, cv.height); ctx.stroke(); }
    for (let h = 0; h <= ALTO; h++) { ctx.beginPath(); ctx.moveTo(0, py(h)+.5); ctx.lineTo(cv.width, py(h)+.5); ctx.stroke(); }
    ctx.fillStyle = 'rgba(0,0,0,0.35)'; ctx.font = `${Math.max(8, cs-2)}px sans-serif`;
    for (let x = 0; x < ANCHO; x += 10) ctx.fillText(x, px(x)+2, cv.height - 2);
  }
  // celdas
  B.forEach((b, i) => {
    ctx.fillStyle = COL.plat; ctx.fillRect(px(b.x), py(b.h+1), cs, cs);
    let c = null;
    if (i === 0) c = COL.ini; else if (i === B.length - 1) c = COL.meta;
    else if (b.e === 1) c = COL.enem; else if (b.e === 2) c = COL.obst;
    if (c) { ctx.fillStyle = c; ctx.fillRect(px(b.x), py(b.h+2), cs, cs); }
  });
  // residuos
  if ($('vResid').checked) {
    ctx.strokeStyle = 'rgba(138,43,226,0.55)'; ctx.lineWidth = 1;
    B.forEach(b => {
      const lh = A.corte + A.pend * b.x;
      ctx.beginPath(); ctx.moveTo(px(b.x+.5), py(b.h+.5)); ctx.lineTo(px(b.x+.5), py(lh+.5)); ctx.stroke();
    });
  }
  // recta
  if ($('vRecta').checked) {
    ctx.strokeStyle = '#8a2be2'; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(px(.5), py(A.corte + .5)); ctx.lineTo(px(149.5), py(A.corte + A.pend*149 + .5)); ctx.stroke();
    ctx.setLineDash([]);
  }
  // saltos
  if ($('vSaltos').checked) {
    for (const s of A.saltos) {
      ctx.strokeStyle = s.ok ? '#e0a800' : '#c62828'; ctx.lineWidth = s.ok ? 1.5 : 2.5;
      ctx.beginPath();
      const pies = s.ha + 1;
      for (let t = 0; t <= s.dx; t += 0.1) {
        const X = px(s.xa + .5 + Math.min(t, s.dx)), Y = py(pies + y(s.dx, s.dy, Math.min(t, s.dx)));
        t === 0 ? ctx.moveTo(X, Y) : ctx.lineTo(X, Y);
      }
      ctx.lineTo(px(s.xb + .5), py(pies + y(s.dx, s.dy, s.dx)));
      ctx.lineTo(px(s.xb + .5), py(s.hb + 1));        // caida al bloque de destino
      ctx.stroke();
    }
  }
  if (selCol !== null) {
    ctx.strokeStyle = '#2f5bd3'; ctx.lineWidth = 2; ctx.strokeRect(px(selCol)+1, 1, cs-2, cv.height-2);
  }
}
let selCol = null;
['vRecta','vResid','vSaltos','vRejilla','zoom'].forEach(id => $(id).oninput = () => datos && dibujar());
$('lienzo').onmousemove = e => {
  const cs = Number($('zoom').value), r = $('lienzo').getBoundingClientRect();
  const x = Math.floor((e.clientX - r.left) / cs);
  if (x === selCol) return;
  selCol = x; dibujar(); infoColumna(x);
};
$('lienzo').onmouseleave = () => { selCol = null; dibujar(); };

function infoColumna(x) {
  const B = datos.bloques, A = datos.analisis;
  const b = B.find(b => b.x === x);
  const lh = A.corte + A.pend * x;
  if (!b) { $('info').textContent = `x = ${x}: columna vacía (hueco). ĥ(${x}) = ${fmt(lh,2)}`; return; }
  const nom = ['ninguno','enemigo','obstáculo'][b.e];
  let t = `Bloque #${b.i}: x = ${b.x}, h = ${b.h}, elemento = ${nom}` +
          (b.i === 0 ? ' (INICIO)' : b.i === B.length - 1 ? ' (META)' : '') +
          ` · ĥ(x) = ${fmt(lh,2)}, residuo = ${fmt(b.residuo,2)} (aporta ${fmt(Math.abs(b.residuo)/A.n,3)} a D)`;
  const s = A.saltos.find(s => s.b === b.i);
  if (s) t += ` · llega con un salto desde x = ${s.xa}: dx = ${s.dx}, dy = ${s.dy}, maxDx(${s.dy}) = ${s.maxDx}` +
               (s.obstaculos ? `, pasa sobre ${s.obstaculos} obstáculo(s)` : '') + (s.ok ? ' ✓' : ` ✗ ${s.motivo}`);
  if (b.e === 2) {
    const s2 = A.saltos.find(s => s.a < b.i && s.b > b.i);
    if (s2) t += ` · se salta desde x = ${s2.xa} hasta x = ${s2.xb}; arco a d = ${b.x - s2.xa}: y = ${fmt(y(s2.dx, s2.dy, b.x - s2.xa),2)} ≥ ${b.h - s2.ha + 1} necesario`;
  }
  $('info').textContent = t;
}

// ----------------------------------------------------------------- tablas
function tablas() {
  const A = datos.analisis, T = datos.tabla;
  $('tablaAlfas').innerHTML = T.length ? `<table><tr><th>α</th><th>D inicial</th><th>D final</th><th>D/15</th><th>Σ|Δh|</th><th>viol.</th><th>tiempo</th><th></th></tr>` +
    T.map(r => `<tr><td>${r.alfa}</td><td>${fmt(r.D_ini)}</td><td>${fmt(r.D_fin)}</td><td>${fmt(r.D_norm,4)}</td><td>${r.variacion}</td>` +
      `<td class="${r.viol ? 'mal' : 'ok'}">${r.viol}</td><td>${fmt(r.t,2)} s</td><td>${r.mejor ? '← mejor' : ''}</td></tr>`).join('') + '</table>' +
    '<p class="nota">D inicial: primera construcción (antes de la búsqueda local). D final: mejor de las N iteraciones.</p>'
    : '<p class="nota">(Salida abierta desde archivo: no hay consola.)</p>';
  evolucion();
  const maxH = Math.max(...Object.values(A.dx_hist), 1);
  $('distrib').innerHTML = '<table><tr><th>dx entre bloques consecutivos</th><th>cantidad</th><th></th></tr>' +
    Object.entries(A.dx_hist).map(([d, c]) => `<tr><td>${d}</td><td>${c}</td><td style="text-align:left"><div style="background:var(--acento);height:9px;width:${120*c/maxH}px"></div></td></tr>`).join('') +
    '</table><p class="nota">La ventana de ritmo busca dx ≈ 149 / (bloques − 1).</p>' +
    `<p class="nota">Alturas usadas: ${[...new Set(datos.bloques.map(b => b.h))].sort((a,b)=>a-b).join(', ')}</p>`;
  $('tablaSaltos').innerHTML = '<table><tr><th>desde x</th><th>hasta x</th><th>h</th><th>dx</th><th>dy</th><th>maxDx</th><th>obst. saltados</th><th>válido</th></tr>' +
    A.saltos.map(s => `<tr><td>${s.xa}</td><td>${s.xb}</td><td>${s.ha}→${s.hb}</td><td>${s.dx}</td><td>${s.dy}</td><td>${s.maxDx}</td><td>${s.obstaculos}</td>` +
      `<td class="${s.ok ? 'ok' : 'mal'}">${s.ok ? '✓' : '✗ ' + esc(s.motivo)}</td></tr>`).join('') + '</table>';
  $('tablaBloques').innerHTML = '<table><tr><th>#</th><th>x</th><th>h</th><th>elemento</th><th>ĥ(x)</th><th>residuo</th></tr>' +
    datos.bloques.map(b => `<tr><td>${b.i}</td><td>${b.x}</td><td>${b.h}</td><td style="text-align:left">${['—','enemigo','obstáculo'][b.e]}</td>` +
      `<td>${fmt(A.corte + A.pend*b.x,2)}</td><td>${fmt(b.residuo,2)}</td></tr>`).join('') + '</table>';
  $('crudo').textContent = datos.archivo_salida;
}

function evolucion() {
  const cv = $('evol'), ctx = cv.getContext('2d'), H = datos.historia;
  ctx.clearRect(0, 0, cv.width, cv.height);
  const series = Object.entries(H).filter(([, v]) => v.length);
  if (!series.length) return;
  const N = datos.iteraciones || 50;
  const todos = series.flatMap(([, v]) => v.map(p => p.D));
  let lo = Math.min(...todos), hi = Math.max(...todos); if (hi - lo < 1e-9) { hi += 1; lo -= 1; }
  const m = {l:44, r:10, t:10, b:24}, W = cv.width - m.l - m.r, Hh = cv.height - m.t - m.b;
  const X = it => m.l + W * it / Math.max(1, N - 1), Y = d => m.t + Hh * (1 - (d - lo) / (hi - lo));
  const estilo = getComputedStyle(document.body);
  ctx.strokeStyle = estilo.getPropertyValue('--borde'); ctx.fillStyle = estilo.getPropertyValue('--suave');
  ctx.font = '11px sans-serif';
  ctx.beginPath(); ctx.moveTo(m.l, m.t); ctx.lineTo(m.l, m.t + Hh); ctx.lineTo(m.l + W, m.t + Hh); ctx.stroke();
  ctx.fillText(fmt(hi, 2), 2, m.t + 8); ctx.fillText(fmt(lo, 2), 2, m.t + Hh);
  ctx.fillText('iteración →', m.l + W - 60, cv.height - 6); ctx.fillText('0', m.l, cv.height - 8);
  const paleta = ['#2f5bd3', '#e0a800', '#1e8a4c', '#c62828', '#8a2be2', '#00838f'];
  series.forEach(([a, v], k) => {
    ctx.strokeStyle = ctx.fillStyle = paleta[k % paleta.length]; ctx.lineWidth = 1.5;
    ctx.beginPath();
    v.forEach((p, j) => { j ? ctx.lineTo(X(p.iter), Y(v[j-1].D)) : ctx.moveTo(X(p.iter), Y(p.D)); ctx.lineTo(X(p.iter), Y(p.D)); });
    ctx.lineTo(X(N - 1), Y(v[v.length - 1].D)); ctx.stroke();
    v.forEach(p => { ctx.beginPath(); ctx.arc(X(p.iter), Y(p.D), 2.5, 0, 7); ctx.fill(); });
    ctx.fillText('α=' + a, m.l + 8 + k * 62, m.t + Hh - 6);
  });
}
</script>
</body>
</html>
'''


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    compilar()
    srv = ThreadingHTTPServer(('127.0.0.1', puerto), Manejador)
    url = f'http://127.0.0.1:{puerto}'
    print(f'Visualizador en {url}  (Ctrl+C para salir)')
    threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('\nchao')


if __name__ == '__main__':
    main()
