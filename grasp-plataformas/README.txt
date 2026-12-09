GRASP - Generacion de Niveles de Plataformas
INF295 Inteligencia Artificial, 2-2026 - Joaquin Veliz

COMPILAR
  make          compila el ejecutable ./grasp
  make clean    elimina objetos y ejecutable
  make run      ejecuta las 6 instancias con parametros por defecto

EJECUTAR
  ./grasp <instancia> [alfas] [iteraciones] [semilla] [salida] [movimientos]
  ej: ./grasp instancias/inst1.txt 0,0.1,0.3 50 1 salidas/inst1_semilla1.txt
      ./grasp instancias/inst1.txt 0.3            (un solo alfa)
  Por defecto: alfas = 0,0.1,0.3,0.6,1, iteraciones = 50, semilla = 1,
  salida = salidas/<nombre_instancia>_semilla<semilla>.txt, p. ej.
  salidas/inst1_semilla1.txt (si la carpeta de salida no existe, se crea;
  asi se puede ejecutar desde cualquier directorio)
  Con varios alfas se corre un GRASP completo por cada uno (uno tras otro,
  con la misma semilla e iteraciones), se imprime una tabla comparativa
  (D inicial y final, violaciones, tiempo) y se guarda la mejor solucion de
  todas (menos violaciones; luego el criterio de linealidad con tope sobre D, ver
  mas abajo; si empatan, el primer alfa).
  Rangos validos: cada alfa real en [0, 1]; iteraciones entero >= 1; semilla
  entero en [0, 2^32). Si un argumento no es valido (o sobra texto, como
  "0.3x"), el programa muestra el uso y termina con codigo de salida 1.
  movimientos: busqueda local activa, digitos 1, 2, 3 sin separador (M1 cambiar
  altura, M2 desplazar en x, M3 reubicar un elemento y colocar un obstaculo
  faltante); por defecto 123; 0 = sin busqueda local. Ej: ... 50 1 out.txt 12
  Si la mejor solucion deja elementos sin ubicar (instancias casi imposibles),
  se avisa por stderr (cantidades o zona libre). Si ademas hay saltos invalidos
  entre bloques seguros (el nivel no seria completable; la construccion reintenta
  cuando se agota, asi que es muy raro) se avisa por separado. Codigo de salida 0.
  Si no se puede escribir el archivo de salida, el codigo de salida es 1.

FORMATO DE ENTRADA (definido por el estudiante; no hay formato oficial)
  Un archivo de texto con una linea:
    <plataformas> <enemigos> <obstaculos> <max|min>
  ej: 75 20 15 max
  Nada esta fijo en el codigo: para probar otra instancia basta con crear
  un archivo nuevo y pasarlo como primer argumento, por ejemplo:
    echo "60 10 25 min" > instancias/mia.txt
    ./grasp instancias/mia.txt
  Las instancias 1 a 6 del enunciado estan en instancias/inst1.txt..inst6.txt.
  Ademas hay 3 instancias propias para los experimentos (no son del enunciado):
    extra1  150 0 124 max   obstaculos muy densos (solo 26 bloques seguros)
    extra2  150 0 148 min   caso limite: casi todos los bloques son obstaculos
    extra3  120 40 50 min   muchos enemigos y obstaculos en un nivel mas corto
  La grilla es de 150 x 16 en todas las instancias (enunciado).
  Se rechaza la instancia, con un mensaje de error, si:
    - el formato no es valido o el objetivo no es "max" ni "min" (cualquier
      combinacion de mayusculas; se ignora una marca BOM al inicio);
    - alguna cantidad es negativa;
    - hay mas de 150 plataformas (a lo mas una por columna);
    - hay menos de 26 plataformas (con saltos de a lo mas 6 columnas no se
      alcanza a cruzar de x=0 a x=149);
    - enemigos + obstaculos > plataformas - 2 (no van en el inicio ni en la meta);
    - hay texto sobrante despues de la instancia (una sola instancia por archivo).
  Si la instancia pasa estas validaciones pero no tiene solucion con el modelo
  (por ejemplo, tantos obstaculos que los bloques seguros no alcanzan a cruzar
  el nivel), el programa igual entrega la mejor solucion encontrada e informa
  cuantas restricciones viola (los elementos que no pudo ubicar).
  Limitacion conocida: con muchos obstaculos la construccion puede dejar
  algunos sin ubicar aunque exista solucion (p. ej. "150 0 124 max": se
  puede con seguros en x = 0, 6, ..., 144, 149, pero el programa deja 1 a 2
  sin ubicar; "150 0 148 min" deja unos 40 con minimo posible 24; la zona
  libre de x < 10 reduce aun mas la capacidad). M1 y M2
  no insertan elementos; M3 repara parte de ellos, pero la construccion no
  reserva bloques seguros cada 6 columnas.

FORMATO DE SALIDA
  Resumen: instancia, objetivo, alfa con que se obtuvo la solucion,
  linealidad D y D_norm (= D / 15), variacion de alturas, cambios de altura,
  tramo plano maximo (bloques seguidos a la misma altura), violaciones,
  bloques por tercio del nivel y tiempo total en segundos;
  grilla de 16 x 150 (primera fila = techo) con:
    .  vacio      #  plataforma   E  enemigo   O  obstaculo
    S  inicio     G  meta
  y la lista de bloques "x h elemento" (0 = ninguno, 1 = enemigo, 2 = obstaculo).

EXPERIMENTO DE ALFA (Python 3, sin bibliotecas extra; despues de make)
  python3 herramientas/experimento_alfa.py [semillas]
  Corre alfa en {0, 0.1, 0.3, 0.6, 1} con N = 50 en las 6 instancias, para
  las semillas 1..k (por defecto 1). Deja las salidas y la tabla resumen en
  salidas/alfa/ (resumen.txt).

EXPERIMENTOS DE LA ENTREGA 2 (Python 3, sin bibliotecas extra; despues de make)
  python3 herramientas/experimentos.py [--semillas 10] [--jobs 3] [--solo e1,e2,e3,e4,e5]
                                       [--salida salidas/experimentos]
  Corre ./grasp con un solo alfa por corrida en las 6 instancias y las 3 propias:
    e1 alfa en {0, 0.1, 0.2, 0.3, 0.5, 0.7, 1} (N = 50)
    e2 N en {10, 50, 100, 200} (alfa = 0.3)
    e3 movimientos: sin busqueda local, M1, M1+M2, M1+M2+M3 (alfa = 0.3, N = 50)
    e4 tope de D en instancias min: {3.5, 4.5, 5.0, 5.5, sin tope} (compila un
       binario por tope con g++ -DD_TOPE_MIN; quedan en salidas/experimentos/bin)
    e5 tope de D en instancias max: D_TOPE_MAX en {0, 0.25, 0.5, 1.0} (0 = sin
       tope; en el CSV la columna 'tope' vale max0, max0.25, ...)
  Deja todas las corridas en salidas/experimentos/corridas.csv; es reanudable.
  python3 herramientas/resumen_experimentos.py
  Escribe salidas/experimentos/resumen.txt (tablas) y figuras/*.tex (diagramas
  de caja y curvas en pgfplots, para \input en el informe).
  En resultados/ (corridas.csv, resumen.txt, figuras/) estan los de la Entrega 2
  (10 semillas, modelo actual). Para regenerar las tablas sin volver a correr:
  python3 herramientas/resumen_experimentos.py --entrada resultados

GRAFICAR UN NIVEL (Python 3 con Pillow: pip install pillow)
  python3 herramientas/render.py salidas/inst1_semilla1.txt salidas/inst1_semilla1.png
  Con --fuera (opcional) marca los obstaculos que R6 prohibe (fuera del camino).
  Colores: celeste vacio, gris plataforma, rojo enemigo, naranja obstaculo,
  azul inicio, verde meta.

VARIEDAD ENTRE SEMILLAS (opcional)
  python3 herramientas/variedad.py instancias/inst1.txt [semillas=10] [alfa=0.3] [N=50]
  Compara por parejas los niveles de semillas distintas (interseccion sobre union
  de las celdas con bloque y con elemento) e imprime la media y el maximo.

ARCHIVOS
  src/instancia.*  lectura y validacion de la instancia
  src/solucion.*   representacion, restricciones, funcion de evaluacion, salida
  src/grasp.*      construccion greedy aleatorizada (RCL), busqueda local, ciclo GRASP
  src/main.cpp     parametros y ejecucion
  herramientas/render.py  (opcional) dibuja una salida como PNG
  herramientas/experimento_alfa.py  (opcional) corre el experimento de alfa
  herramientas/variedad.py  (opcional) mide cuanto se parecen niveles de semillas distintas
  herramientas/experimentos.py, resumen_experimentos.py  (opcional) experimentos de la Entrega 2

SUPUESTOS DEL MODELO (el enunciado no los fija)
  - A lo mas un bloque de plataforma por columna; inicio en x=0, meta en x=149.
  - Altura: las 16 filas son usables; un bloque puede estar en h = 0..15. Un
    elemento ocupa la celda h+1, asi que los bloques en h = 15 no llevan
    elemento (tampoco el inicio ni la meta, donde se dibuja el personaje).
  - Zona libre al inicio: ningun enemigo ni obstaculo en x < 10
    (INICIO_LIBRE, src/instancia.h). Se cuenta como violacion (R7). Si con 10
    columnas la mejor solucion deja violaciones, grasp() repite el GRASP con
    una columna menos hasta lograr 0 o llegar a 0 (la salida indica
    inicio_libre); las 6 oficiales no lo necesitan, pero las propias extra1 y
    extra2 si (la zona final queda en el campo inicio_libre de cada salida;
    corridas.csv no la guarda) y tardan 16 s y 49 s con N = 50.
  - Salto: altura maxima 4 y alcance horizontal maximo 6 a la altura del
    despegue (dx = x2 - x1 <= 6; mas si se cae, ver abajo),
    con control horizontal en el aire (se puede avanzar menos que el maximo).
    La trayectoria se adapta a la distancia (G1): para cada salto (dx, dy) el
    arco es la parabola de altura 4 que pasa por el aterrizaje; su vertice
    esta en c = dx / (1 + sqrt(1 - dy/4)) y c <= 3 (alcance 6 a la altura del
    despegue). Subir dy celdas permite avanzar a lo mas 3/4/5/5 columnas
    para dy = 4/3/2/1; a la misma altura, 6. Si se aterriza mas abajo la
    trayectoria sigue bajando y puede pasar de 6: dx <= 6, 6, 6, 7, 8, 9 para
    dy = -1, -2, -3, -4, -8, -15. Con -DBAJADA_EXTENDIDA=0 vuelve el modelo
    anterior (dx <= 6 siempre). Interpretacion de la observacion del
    ayudante ("la trayectoria debe extenderse por mas de 6 celdas hacia
    abajo"), confirmada por el ayudante.
  - Obstaculo: peligro sobre un bloque, NO se puede pisar. Se salta desde el
    bloque seguro anterior al siguiente y el arco debe pasar sobre el obstaculo.
  - Enemigo: celda sobre un bloque, se puede pisar (el bloque es transitable).
  - R6, obstaculo en el camino: un obstaculo no puede quedar por debajo de
    los dos bloques seguros entre los que se salta (h_obst >= min(h_a, h_b)).
    Sin R6, al maximizar D (instancias "min") la busqueda local dejaba
    obstaculos en el suelo debajo de un camino que iba arriba: el nivel era
    valido pero el jugador nunca los encontraba (8 de 15 en inst3, 12 de 35
    en inst6). Costo: en instancias "min" con muchisimos obstaculos (>= 130
    de 150 bloques) caben menos obstaculos que sin R6.
  - Variedad (retroalimentacion del Estado de Avance): (1) la ventana de ritmo
    de la construccion tiene holgura +-1 columna (HOLGURA_RITMO) solo en las
    instancias "max" (en "min" amontonaba hasta el 50 % de los bloques en un
    tercio), asi el espaciado de los bloques varia entre semillas; (2) en "max" cada
    construccion apunta a una recta objetivo de pendiente aleatoria (D no
    depende de la pendiente); (3) en "max" D se mide hasta D_TOPE_MAX = 0.25 (compromiso
    elegido con los experimentos, no un minimo teorico)
    (src/solucion.h, -DD_TOPE_MAX=...) y, bajo el tope, gana el nivel con
    tramos planos mas cortos ("descanso" = suma de largos al cuadrado). Se
    reporta tramo_plano_max en la salida. Costo: D en "max" queda ~0.25 y no 0.
  - Linealidad D (Smith & Whitehead 2010, sec. 4.2): recta de minimos
    cuadrados por los puntos (x_i, h_i) y D = (1/n) suma |h_i - recta(x_i)|.
    D = 0 es muy lineal. "max" linealidad minimiza D; "min" la maximiza.
    Se reporta tambien D_norm = D / 15 (normalizacion propia) y la
    variacion de alturas suma |h(i+1) - h(i)| (metrica anterior, solo para
    comparar). En "min" se maximiza min(D, D_TOPE_MIN) con D_TOPE_MIN = 5.0
    (src/solucion.h; se cambia con -DD_TOPE_MIN=...) y, a igual D, se prefieren
    mas cambios de altura (se informan como "cambios_altura"): sin el tope
    el nivel se reduce a dos mesetas con pocos cambios. Decision propia: el ayudante indico que la formula de la
    linealidad la define el estudiante.

ESTADO
  Implementado: lectura, solucion inicial greedy aleatorizada (plan de
  obstaculos y ventana de ritmo), evaluacion, salida, busqueda local con M1
  (cambiar la altura), M2 (desplazar en x) y M3 (reubicar un elemento y
  colocar un obstaculo faltante), y los experimentos de la Entrega 2.
  Las 6 instancias oficiales terminan con 0 violaciones.

USO DE IA
  Casi todo el codigo fue generado por un modelo de lenguaje (Claude Code, de
  Anthropic). El estudiante no lo modifico a mano: lo ejecuto, lo estudio y
  puede explicarlo. Las soluciones se validaron con un verificador independiente que solo lee la grilla de
  salida (modelo del Estado de Avance: 600 corridas, 6 instancias x 5 alfas x
  20 semillas; modelo del 16 nov: 48 corridas con arco adaptado, 0 violaciones).
  Los scripts de herramientas/ y la redaccion del informe tambien se
  hicieron con Claude Code; el detalle esta en la seccion "Uso LLMs" del informe.
