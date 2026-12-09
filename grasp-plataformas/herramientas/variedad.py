#!/usr/bin/env python3
"""Mide cuanto se parecen entre si los niveles de una misma instancia generados con
semillas distintas (misma configuracion). Uso:
    python3 herramientas/variedad.py <instancia> [semillas=10] [alfa=0.3] [N=50]
Para cada par de semillas calcula, sobre la grilla de 16x150:
  - bloques: |A n B| / |A u B| de las celdas con bloque (misma columna y altura);
  - elementos: lo mismo para las celdas con enemigo u obstaculo;
Imprime la media y el maximo de los pares. Se ejecuta desde grasp-plataformas/.
Para comparar con otra configuracion, usar la variable GRASP (ruta del ejecutable)."""
import itertools, os, subprocess, sys, tempfile

def leer(ruta):
    with open(ruta) as f:
        lineas = f.read().splitlines()
    i = lineas.index(next(l for l in lineas if l.startswith("grilla")))
    filas = lineas[i + 1:i + 17]
    bloques, elem, alt = set(), set(), {}
    for r, fila in enumerate(filas):
        h = 15 - r                      # la fila 0 es la de arriba (h = 15)
        for x, c in enumerate(fila):
            if c == "#":                # S y G se dibujan sobre su bloque, no son bloques
                bloques.add((x, h)); alt[x] = h
            elif c in "EO":
                elem.add((x, h))
    return bloques, elem, alt

def jac(a, b):
    return len(a & b) / len(a | b) if a | b else 1.0

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    inst = sys.argv[1]
    try:
        k = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    except ValueError:
        sys.exit(__doc__)
    if k < 2:
        sys.exit("se necesitan al menos 2 semillas para comparar parejas")
    alfa = sys.argv[3] if len(sys.argv) > 3 else "0.3"
    n = sys.argv[4] if len(sys.argv) > 4 else "50"
    niv = []
    with tempfile.TemporaryDirectory() as d:
        for s in range(1, k + 1):
            ruta = os.path.join(d, f"s{s}.txt")
            subprocess.run([os.environ.get("GRASP", "./grasp"), inst, alfa, n, str(s), ruta],
                           check=True, stdout=subprocess.DEVNULL)
            niv.append(leer(ruta))
    res = {"bloques": [], "elementos": []}
    for (b1, e1, a1), (b2, e2, a2) in itertools.combinations(niv, 2):
        res["bloques"].append(jac(b1, b2))
        res["elementos"].append(jac(e1, e2))
    print(f"{inst}: {k} semillas, {len(res['bloques'])} pares (alfa={alfa}, N={n})")
    for nombre, v in res.items():
        print(f"  {nombre:10s} media {sum(v)/len(v):.3f}  max {max(v):.3f}")

main()
