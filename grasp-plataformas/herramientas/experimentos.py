"""Experimentos de la Entrega 2: corre ./grasp en muchas configuraciones y deja
todas las corridas en un solo CSV. No es parte de la solucion en C++; solo
automatiza las corridas. Solo usa la biblioteca estandar de Python.

Uso (desde grasp-plataformas/, despues de make):
  python3 herramientas/experimentos.py [--semillas 10] [--jobs 3] [--solo e1,e2,e3,e4]
                                       [--salida salidas/experimentos]

Experimentos (cada corrida usa UN solo alfa, con una semilla):
  e1  alfa:       alfa en {0, 0.1, 0.2, 0.3, 0.5, 0.7, 1}, N = 50, M1+M2+M3
  e2  iteraciones: N en {10, 50, 100, 200}, alfa = 0.3, M1+M2+M3
  e3  movimientos: sin busqueda local, M1, M1+M2, M1+M2+M3 (alfa = 0.3, N = 50)
  e4  tope de D:  D_TOPE_MIN en {3.5, 4.5, 5.0, 5.5, sin tope} (solo instancias
                  "min"; alfa = 0.3, N = 50, M1+M2+M3)
  e5  tope de D en max: D_TOPE_MAX en {0, 0.25, 0.5, 1.0} (solo instancias "max";
                  alfa = 0.3, N = 50, M1+M2+M3). En el CSV, la columna 'tope'
                  vale 'max<valor>' (0 = sin tope: niveles planos).
Instancias: las 6 oficiales (inst1..inst6) y 3 propias (extra1..extra3).

El CSV es reanudable: si se interrumpe, al volver a correr se saltan las
corridas ya hechas. Los tiempos se miden con varias corridas en paralelo
(--jobs), asi que son algo mayores que en una corrida aislada.
Luego: python3 herramientas/resumen_experimentos.py
"""
import argparse
import csv
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

OFICIALES = [f'inst{i}' for i in range(1, 7)]
EXTRAS = ['extra1', 'extra2', 'extra3']
INSTANCIAS = OFICIALES + EXTRAS
ALFAS = ['0', '0.1', '0.2', '0.3', '0.5', '0.7', '1']
ITERS = ['10', '50', '100', '200']
MOVS = ['0', '1', '12', '123']
TOPES = ['3.5', '4.5', '5.0', '5.5', '1000']   # 1000 = sin tope
TOPES_MAX = ['0', '0.25', '0.5', '1.0']        # D_TOPE_MAX (se guarda como 'max<valor>')
ALFA_BASE, N_BASE, MOV_BASE = '0.3', '50', '123'
CAMPOS = ['instancia', 'objetivo', 'alfa', 'iter', 'movs', 'tope', 'semilla',
          'D', 'D_norm', 'cambios', 'variacion', 'violaciones',
          'tercio1', 'tercio2', 'tercio3', 'tramo_plano', 'tiempo_s']


def tope_defecto():
    """Valor por defecto de D_TOPE_MIN en src/solucion.h."""
    txt = open('src/solucion.h').read()
    return re.search(r'#define D_TOPE_MIN\s+([0-9.]+)', txt).group(1)


def configuraciones(solo, instancias=None):
    """Conjunto de configuraciones (instancia, alfa, N, movs, tope) sin repetir:
    la configuracion base la comparten los cuatro experimentos."""
    td = tope_defecto()
    cfg = set()
    objetivo = {i: open(f'instancias/{i}.txt').read().split()[3].lower() for i in INSTANCIAS}
    for i in (instancias or INSTANCIAS):
        if 'e1' in solo:
            cfg |= {(i, a, N_BASE, MOV_BASE, td) for a in ALFAS}
        if 'e2' in solo:
            cfg |= {(i, ALFA_BASE, n, MOV_BASE, td) for n in ITERS}
        if 'e3' in solo:
            cfg |= {(i, ALFA_BASE, N_BASE, m, td) for m in MOVS}
        if 'e4' in solo and objetivo[i] == 'min':
            cfg |= {(i, ALFA_BASE, N_BASE, MOV_BASE, t) for t in TOPES}
        if 'e5' in solo and objetivo[i] == 'max':
            cfg |= {(i, ALFA_BASE, N_BASE, MOV_BASE, 'max' + t) for t in TOPES_MAX}
    return sorted(cfg), objetivo


def compilar_topes(topes, td, carpeta):
    """Un binario por cada tope distinto del valor por defecto (-DD_TOPE_MIN)."""
    bins = {td: './grasp'}
    os.makedirs(carpeta, exist_ok=True)
    for t in topes:
        if t == td:
            continue
        # 'max<v>' = D_TOPE_MAX; cualquier otro valor = D_TOPE_MIN
        flag = f'-DD_TOPE_MAX={t[3:]}' if t.startswith('max') else f'-DD_TOPE_MIN={t}'
        exe = os.path.join(carpeta, f'grasp_tope{t}')
        subprocess.run(['g++', '-std=c++17', '-O2', flag, '-o', exe,
                        'src/main.cpp', 'src/instancia.cpp', 'src/solucion.cpp',
                        'src/grasp.cpp'], check=True)
        bins[t] = exe
    return bins


def leer_resumen(ruta):
    d = {}
    for linea in open(ruta):
        if linea.startswith('grilla'):
            break
        clave, valor = linea.split(' ', 1)
        d[clave] = valor.strip()
    return d


def correr(tarea):
    (inst, alfa, n, movs, tope, sem), exe, tmp, objetivo = tarea
    ruta = os.path.join(tmp, f'{inst}_{alfa}_{n}_{movs}_{tope}_{sem}.txt')
    subprocess.run([exe, f'instancias/{inst}.txt', alfa, n, sem, ruta, movs],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = leer_resumen(ruta)
    os.remove(ruta)
    t = d['bloques_por_tercio'].split()
    return {'instancia': inst, 'objetivo': objetivo, 'alfa': alfa, 'iter': n,
            'movs': movs, 'tope': tope, 'semilla': sem,
            'D': d['linealidad_D'], 'D_norm': d['linealidad_D_norm'],
            'cambios': d['cambios_altura'], 'variacion': d['variacion_alturas'],
            'violaciones': d['violaciones'], 'tercio1': t[0], 'tercio2': t[1],
            'tercio3': t[2], 'tramo_plano': d['tramo_plano_max'], 'tiempo_s': d['tiempo_s']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--semillas', type=int, default=10)
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--solo', default='e1,e2,e3,e4,e5')
    ap.add_argument('--salida', default='salidas/experimentos')
    ap.add_argument('--instancias', default='', help='lista separada por comas (por defecto todas)')
    a = ap.parse_args()
    solo = set(a.solo.split(','))
    os.makedirs(a.salida, exist_ok=True)
    csv_ruta = os.path.join(a.salida, 'corridas.csv')

    cfgs, objetivo = configuraciones(solo, [x for x in a.instancias.split(',') if x] or None)
    td = tope_defecto()
    bins = compilar_topes({c[4] for c in cfgs}, td, os.path.join(a.salida, 'bin'))

    hechas = set()
    if os.path.exists(csv_ruta):
        for f in csv.DictReader(open(csv_ruta)):
            hechas.add((f['instancia'], f['alfa'], f['iter'], f['movs'], f['tope'], f['semilla']))
    tareas = []
    tmp = tempfile.mkdtemp(prefix='exp_', dir=a.salida)
    for c in cfgs:
        for s in range(1, a.semillas + 1):
            clave = c + (str(s),)
            if clave not in hechas:
                tareas.append((clave, bins[c[4]], tmp, objetivo[c[0]]))
    print(f'{len(cfgs)} configuraciones x {a.semillas} semillas; '
          f'{len(tareas)} corridas por hacer ({len(hechas)} ya estaban)')

    nuevo = not os.path.exists(csv_ruta)
    with open(csv_ruta, 'a', newline='') as fh, ThreadPoolExecutor(a.jobs) as ex:
        w = csv.DictWriter(fh, CAMPOS)
        if nuevo:
            w.writeheader()
        for k, fila in enumerate(ex.map(correr, tareas), 1):
            w.writerow(fila)
            fh.flush()
            if k % 50 == 0 or k == len(tareas):
                print(f'  {k}/{len(tareas)}', flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('Listo:', csv_ruta)


if __name__ == '__main__':
    main()
