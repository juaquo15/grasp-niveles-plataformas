# Visualizador GRASP (herramienta de estudio)

Herramienta de estudio, no forma parte del código entregado. Sirve para estudiar el algoritmo: ejecuta `../grasp-plataformas/grasp`
con los parámetros que se ingresan en el navegador y muestra el nivel generado con todos sus valores.
No modifica el código de la entrega (si falta el ejecutable, solo corre `make` en `grasp-plataformas/`).

## Uso

```
python3 visualizador/visualizador.py          # abre http://127.0.0.1:8000
python3 visualizador/visualizador.py 8080     # otro puerto
```

Solo usa la biblioteca estándar de Python 3. `Ctrl+C` lo cierra.

## Qué muestra

- **Formulario:** plataformas, enemigos, obstáculos, max/min, lista de α, iteraciones N y semilla.
  Hay botones para las 6 instancias oficiales y una lista para abrir salidas ya generadas en `grasp-plataformas/salidas/`.
- **Tarjetas:** violaciones (C++), f = Δplat + Δenem + Δobst, D, D/13, la recta ĥ(x) = a + b·x, Σ|Δh|,
  cambios de altura, cantidades pedidas y obtenidas, bloques seguros, saltos inválidos, bloques por tercio, α y tiempo.
- **Nivel:** la grilla de 150 × 16, la recta de mínimos cuadrados, los residuos que promedia D y el arco
  y(d) = 4 − (4/9)(d − 3)² de cada salto entre bloques seguros (rojo si no es válido). Al pasar el mouse por
  una columna se ve el bloque, su residuo, cuánto aporta a D y el salto que llega a él (dx, dy, maxDx, obstáculos saltados).
- **Tablas:** comparación de α (la tabla de la consola), un gráfico de las nuevas mejores soluciones por iteración,
  la distribución de dx, la lista de saltos y la lista de bloques. Al final está el archivo de salida tal cual.

## Cómo se calcula

D, la recta y la validez de los saltos se **recalculan en Python** con una copia de `calcularLinealidad`,
`maxDx` y `saltoValido`, para poder dibujarlos. Si D no coincide con el valor del C++, la tarjeta lo marca en rojo.
