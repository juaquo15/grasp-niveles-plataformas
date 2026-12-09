# Generación de niveles de plataformas con GRASP

Generador de niveles para un juego de plataformas 2D de desplazamiento lateral, al estilo de Super Mario Bros. Recibe cuántas plataformas, enemigos y obstáculos debe tener el nivel y si su linealidad se maximiza o se minimiza, y devuelve un nivel de 150 × 16 celdas que siempre se puede completar.

Proyecto semestral de INF295 Inteligencia Artificial (UTFSM, segundo semestre de 2026), hecho por Joaquín Veliz Carmona. Escrito en C++, sin dependencias externas.

![Nivel generado para la instancia 1](presentacion/figuras/inst1.png)

## Cómo funciona

- **GRASP**: en cada iteración se construye un nivel con un procedimiento greedy aleatorizado, controlado por el parámetro α, y después se mejora con búsqueda local (cambiar alturas, desplazar bloques y reubicar elementos).
- **Completable por construcción**: el nivel se arma de izquierda a derecha, con una plataforma como máximo por columna. Cada bloque se coloca solo si se puede alcanzar con el salto del personaje (4 celdas de alto y 6 de alcance), y la completitud se verifica en tiempo lineal. No hay penalizaciones ni simulación con un agente.
- **Linealidad**: se mide como la desviación respecto de la recta de mínimos cuadrados. Un tope sobre esa desviación y unos criterios de variedad evitan niveles monótonos.

## Resultados

- 1530 ejecuciones sobre las seis instancias oficiales del curso y tres propias, con diez semillas por configuración.
- En las seis instancias oficiales se obtuvo siempre un nivel completable con las cantidades exactas, con tiempos medios de 0,07 a 0,29 s.
- Las instancias propias, muy densas en obstáculos, muestran los límites del método: dejan elementos sin ubicar.

El detalle está en el [informe](informe/Entrega2.pdf) y en la [presentación final](presentacion/presentacion.pdf).

## Uso

Requisitos: `g++` y `make`. Para dibujar los niveles hace falta Python 3 con Pillow.

```bash
cd grasp-plataformas
make                                        # compila ./grasp
make run                                    # resuelve las 6 instancias
./grasp instancias/inst1.txt 0.3 50 1       # instancia, alfa, iteraciones, semilla
python3 herramientas/render.py salidas/inst1_semilla1.txt inst1.png
```

Una instancia es un archivo de una línea: `<plataformas> <enemigos> <obstáculos> <max|min>`, por ejemplo `75 20 15 max`. Las opciones y el formato de salida están en [`grasp-plataformas/README.txt`](grasp-plataformas/README.txt).

El [visualizador](visualizador/) es una página web local (solo biblioteca estándar de Python) para cambiar los parámetros y ver el nivel generado: `python3 visualizador/visualizador.py`.

## Contenido

| Carpeta | Qué hay |
|---|---|
| `grasp-plataformas/` | Código C++ del algoritmo, instancias, scripts de experimentos y resultados |
| `visualizador/` | Visualizador web para estudiar el algoritmo |
| `estado-del-arte/` | Primera entrega: revisión del estado del arte (LaTeX y PDF) |
| `informe/` | Informe final: modelo, algoritmo, experimentos y conclusiones (LaTeX y PDF) |
| `presentacion/` | Láminas de la presentación final (Beamer y PDF) |
| `experimento-e5/` | Experimento del tope de linealidad ampliado a seis instancias |

El uso de herramientas de IA durante el proyecto está declarado en la sección correspondiente del informe.
