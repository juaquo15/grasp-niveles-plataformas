"""Experimento de alfa: corre ./grasp con alfa en {0, 0.1, 0.3, 0.6, 1},
N = 50 iteraciones, en las 6 instancias, y escribe una tabla resumen.
No es parte de la solucion en C++; solo automatiza las corridas.

Uso (desde grasp-plataformas/, despues de make):
  python3 herramientas/experimento_alfa.py [semillas]
  semillas: cantidad de semillas 1..k (por defecto 1)
Salidas: salidas/alfa/inst<i>_alfa<a>_s<semilla>.txt y salidas/alfa/resumen.txt
"""
import os
import statistics
import subprocess
import sys

ALFAS = ['0', '0.1', '0.3', '0.6', '1']
INSTANCIAS = range(1, 7)
N = '50'
semillas = range(1, int(sys.argv[1]) + 1 if len(sys.argv) > 1 else 2)
os.makedirs('salidas/alfa', exist_ok=True)


def leer(ruta):
    """Lee el resumen de un archivo de salida como diccionario."""
    d = {}
    for linea in open(ruta):
        if linea.startswith('grilla'):
            break
        clave, valor = linea.split(' ', 1)
        d[clave] = valor.strip()
    return d


filas = []
for a in ALFAS:
    celdas = []
    for i in INSTANCIAS:
        D, viol, tiempo = [], 0, []
        for s in semillas:
            ruta = f'salidas/alfa/inst{i}_alfa{a}_s{s}.txt'
            subprocess.run(['./grasp', f'instancias/inst{i}.txt', a, N, str(s), ruta],
                           check=True, stdout=subprocess.DEVNULL)
            d = leer(ruta)
            D.append(float(d['linealidad_D']))
            viol += int(d['violaciones'])
            tiempo.append(float(d['tiempo_s']))
        txt = f'{statistics.mean(D):.3f}'
        if len(D) > 1:
            txt += f' +- {statistics.pstdev(D):.3f}'
        celdas.append(f'{txt} (v={viol}, {statistics.mean(tiempo):.2f}s)')
    filas.append(f'{a:>4} | ' + ' | '.join(celdas))

encabezado = (f'D final (promedio de {len(semillas)} semilla(s)), N = {N}; '
              'v = violaciones sumadas; tiempo medio\n'
              'alfa | ' + ' | '.join(f'inst{i}' for i in INSTANCIAS))
tabla = encabezado + '\n' + '\n'.join(filas) + '\n'
open('salidas/alfa/resumen.txt', 'w').write(tabla)
print(tabla)
