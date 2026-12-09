"""Dibuja un archivo de salida del programa como PNG (para las diapositivas).
No es parte de la solucion en C++; solo sirve para visualizar.

Uso: python3 herramientas/render.py salidas/inst1.txt salidas/inst1.png [--fuera]
  --fuera  marca con un recuadro magenta los obstaculos "fuera del camino"
           (mas bajos que los dos bloques seguros que los rodean, lo que
           prohibe la restriccion R6). Sirve para la figura del antes/despues.
"""
import sys
from PIL import Image, ImageDraw

COLORES = {
    '.': (178, 224, 250),  # cielo
    '#': (60, 60, 60),     # plataforma
    'E': (220, 40, 40),    # enemigo
    'O': (240, 140, 40),   # obstaculo
    'S': (30, 60, 220),    # inicio
    'G': (40, 200, 60),    # meta
}
CELDA = 8

lineas = open(sys.argv[1]).read().splitlines()
i = next(k for k, l in enumerate(lineas) if l.startswith('grilla'))
alto, ancho = map(int, lineas[i].split()[1:])
grilla = lineas[i + 1:i + 1 + alto]

img = Image.new('RGB', (ancho * CELDA, alto * CELDA))
d = ImageDraw.Draw(img)
for y, fila in enumerate(grilla):
    for x, c in enumerate(fila):
        d.rectangle([x * CELDA, y * CELDA, (x + 1) * CELDA - 1, (y + 1) * CELDA - 1],
                    fill=COLORES.get(c, (255, 0, 255)))

if '--fuera' in sys.argv:
    # Lista de bloques "x h elemento" (2 = obstaculo) al final del archivo
    j = next(k for k, l in enumerate(lineas) if l.startswith('bloques '))
    B = [tuple(map(int, l.split())) for l in lineas[j + 1:j + 1 + int(lineas[j].split()[1])]]
    for k, (x, h, e) in enumerate(B):
        if e != 2:
            continue
        a = k - 1
        while B[a][2] == 2:
            a -= 1
        b = k + 1
        while B[b][2] == 2:
            b += 1
        if h < min(B[a][1], B[b][1]):
            y = alto - 2 - h  # fila de la celda del obstaculo (h + 1) en la imagen
            d.rectangle([(x - 1) * CELDA, (y - 1) * CELDA, (x + 2) * CELDA - 1,
                         (y + 3) * CELDA - 1], outline=(220, 0, 200), width=2)
img.save(sys.argv[2])
