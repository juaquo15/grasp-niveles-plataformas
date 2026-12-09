// solucion.h
// Representacion de una solucion (un nivel), restricciones y funcion de
// evaluacion.
//
// Representacion: lista de bloques de plataforma ordenada por columna x,
// con a lo mas un bloque por columna. Cada bloque tiene una altura h y
// puede tener un elemento (enemigo u obstaculo) en la celda de encima.
//   - bloques[0]     = inicio (x = 0)
//   - bloques.back() = meta   (x = 149)
//
// Supuestos de jugabilidad:
//   - Enemigo: se puede pisar, el bloque sigue siendo transitable.
//   - Obstaculo: es un peligro, NO se puede pisar. El personaje salta desde
//     el ultimo bloque "seguro" (sin obstaculo) hasta el siguiente, y el arco
//     del salto debe pasar por encima de cada obstaculo intermedio.
// Como hay un solo bloque por columna, el personaje avanza de bloque seguro
// en bloque seguro: basta revisar pares consecutivos de bloques seguros
// (chequeo O(n)).
#ifndef SOLUCION_H
#define SOLUCION_H

#include <string>
#include <vector>

#include "instancia.h"

enum Elemento { NINGUNO = 0, ENEMIGO = 1, OBSTACULO = 2 };

struct Bloque {
    int x;              // columna 0..149
    int h;              // altura 0..H_MAX (15)
    Elemento elem;      // elemento sobre el bloque (celda h+1)
};

struct Solucion {
    std::vector<Bloque> bloques;
    double linealidad = 0;  // D de Smith & Whitehead (menor D = mas lineal)
    int variacion = 0;      // suma |h(i+1) - h(i)|, solo para reportar
    int cambios = 0;        // pares consecutivos con h distinta (cambios de altura)
    int tramoMax = 0;       // mayor cantidad de bloques seguidos a la misma altura
    int descanso = 0;       // suma de (largo de tramo plano)^2: penaliza los tramos largos
    int violaciones = 0;    // restricciones incumplidas
    int saltosInvalidos = 0;  // parte de las violaciones: saltos entre seguros que no se pueden hacer (R3)
    int inicioLibre = INICIO_LIBRE;  // zona libre con que se obtuvo (ver grasp())
};

// Tolerancia para comparar valores de D (numeros reales): una diferencia
// menor que EPS se considera empate, para no aceptar "mejoras" que solo son
// error de redondeo (la busqueda local podria ciclar).
const double EPS = 1e-9;

// Altura del arco del salto (relativa al despegue) a d columnas del despegue.
// Parabola de altura 4 y alcance 6: y(0) = y(6) = 0, maximo y(3) = 4.
//   y(d) = 4 - (4/9) (d - 3)^2
double alturaSalto(double d);

// Alturas del arco para un salto (dx, dy): parabola de altura maxima 4 sobre el
// despegue que pasa por el aterrizaje (dx, dy). Su vertice esta en
// c = dx / (1 + sqrt(1 - dy/4)), asi que la trayectoria SE ADAPTA a la
// distancia (salto corto = arco angosto) y, si se cae (dy < 0), continua
// bajando mas alla del alcance de 6. Requiere dy <= 4.
//   y(d) = 4 - 4 (d - c)^2 / c^2
double alturaArco(int dx, int dy, double d);

// Maximo avance horizontal dx para un cambio de altura dy (dy > 0 = subir).
// El arco mas ancho permitido es el de alcance 6 a la altura del despegue
// (c = 3); aterrizar en dy es posible hasta dx <= floor(3 + 3 sqrt(1 - dy/4)):
//   dy:    >4   4   3   2   1   0   -1  -2  -3  -4  -8  -15
//   maxDx:  0   3   4   5   5   6    6   6   6   7   8    9
// (con BAJADA_EXTENDIDA = 0 las bajadas quedan en 6).
int maxDx(int dy);

// Zona libre vigente (columnas sin elementos al inicio). Parte en INICIO_LIBRE
// y grasp() la baja de a una si la instancia no cabe. Es una variable global
// (el programa es de un solo hilo) porque vecindadValida no recibe la instancia.
extern int inicioLibreActual;

// true si el bloque puede llevar un elemento: su celda h+1 cae dentro de la
// grilla (h <= H_ELEM) y no esta en la zona libre del inicio (x >= inicioLibreActual).
bool admiteElemento(const Bloque& b);

// true si el bloque se puede pisar (no tiene obstaculo)
bool esSeguro(const Bloque& b);

// true si el personaje puede saltar del bloque seguro B[a] al bloque seguro
// B[b] (a < b), pasando por encima de los obstaculos de B[a+1..b-1].
// R6 (obstaculo en el camino): cada obstaculo intermedio k debe cumplir
// h(k) >= min(h(a), h(b)). Sin R6, al maximizar D (instancias "min") la
// busqueda local bajaba obstaculos al suelo, debajo de un camino que iba
// arriba: el nivel era valido pero el jugador nunca los encontraba
// (p. ej. 8 de 15 obstaculos en inst3).
bool saltoValido(const std::vector<Bloque>& B, int a, int b);

// Revisa solo los saltos afectados por el bloque i (los que lo usan como
// despegue o aterrizaje, o que pasan por encima de el). Sirve para validar
// en O(1) amortizado un cambio local (construccion y busqueda local).
bool vecindadValida(const std::vector<Bloque>& B, int i);

// Linealidad D (Smith & Whitehead 2010, "Analyzing the Expressive Range of a
// Level Generator", seccion 4.2). Se ajusta una recta por minimos cuadrados
// a los puntos (x_i, h_i) de los bloques, h^(x) = a + b x, y se mide la
// desviacion vertical media respecto de ella:
//   D = (1/n) * suma |h_i - h^(x_i)|        (D = 0 si n < 2)
// Interpretacion (escala del paper): D = 0 es un nivel muy lineal (todos los
// bloques sobre una recta, aunque sea inclinada, p. ej. una escalera pareja);
// D grande es un nivel muy no lineal. Maximizar linealidad = minimizar D.
// El paper usa el centro de cada plataforma; aqui cada bloque mide 1 celda y
// su centro es x + 0.5. Desplazar todos los puntos lo mismo no cambia los
// residuos, asi que usar x_i da exactamente el mismo D.
// Complejidad: O(n) (una pasada para las sumas y otra para los residuos).
// Aislada en una sola funcion por si el ayudante define otra formula.
double calcularLinealidad(const std::vector<Bloque>& B);

// D normalizado a [0, 1] para REPORTAR: D_norm = D / (H_MAX - 0), el rango de
// alturas permitido. Decision propia: el paper dice que normaliza a [0, 1]
// pero no dice como. La optimizacion usa D sin normalizar.
double normalizarLinealidad(double D);

// Metrica antigua: suma |h(i+1) - h(i)| sobre bloques consecutivos.
// Solo se reporta para comparar; no se usa en la optimizacion.
int variacionAlturas(const std::vector<Bloque>& B);

// Cantidad de cambios de altura: pares de bloques consecutivos con h distinta.
// En las instancias "min" desempata una vez alcanzado el tope de D (ver
// D_TOPE_MIN): mas cambios = nivel menos monotono.
int cambiosAltura(const std::vector<Bloque>& B);

// Tope de D en las instancias "min". Maximizar D a secas lleva a dos mesetas
// (h = 0 y h = 15) con pocos cambios de altura, aunque el enunciado describe la
// baja linealidad como "multiples cambios de altura". Por eso, en "min" se
// compara min(D, D_TOPE_MIN) y, a igual valor, gana el nivel con mas cambios.
// El valor se fija con los experimentos de la Entrega 2.
#ifndef D_TOPE_MIN
#define D_TOPE_MIN 5.0
#endif

// Tramos planos: grupos de bloques consecutivos a la misma altura ("plataformas
// de descanso"). 'tramoMax' es el mayor y 'descanso' la suma de los cuadrados
// de sus largos (cada division de un tramo largo la baja, aunque haya otro
// igual de largo). En "max", bajo el tope de D desempata: menos es mejor.
void tramosPlanos(const std::vector<Bloque>& B, int& tramoMax, int& descanso);

// Tope de D en las instancias "max" (analogo a D_TOPE_MIN). Sin tope, minimizar
// D lleva a niveles perfectamente planos (D = 0) y casi iguales entre
// semillas. Con tope, un nivel con D <= D_TOPE_MAX ya cuenta como "lo mas
// lineal posible" y la busqueda no lo aplana mas. D = 0,25 es un compromiso elegido con los experimentos (no un minimo teorico: con alturas enteras hay niveles con D algo menor); sigue siendo casi
// una recta (escala de Smith & Whitehead). Se fija con los experimentos.
#ifndef D_TOPE_MAX
#define D_TOPE_MAX 0.25
#endif

// Distribucion de los bloques a lo ancho del nivel, solo para reportar:
// cuantos bloques caen en cada tercio (x en 0..49, 50..99, 100..149).
std::vector<int> bloquesPorTercio(const std::vector<Bloque>& B);

// Calcula linealidad D, variacion de alturas y violaciones de la solucion.
void evaluar(Solucion& s, const Instancia& inst);

// Funcion objetivo lexicografica: true si 'a' es mejor que 'b'.
//   1. Menos violaciones es mejor (f = delta plat + delta enem + delta obst
//      y las demas restricciones: lo primero es que el nivel sea valido).
//   2. Con las mismas violaciones, decide la linealidad D:
//      instancia "max" -> menor max(D, D_TOPE_MAX) es mejor y, si empatan,
//                         menor 'descanso' (tramos planos mas cortos).
//      instancia "min" -> mayor min(D, D_TOPE_MIN) es mejor y, si empatan
//      (p. ej. ambos sobre el tope), mas cambios de altura es mejor.
// No hay un valor escalar con penalizacion: asi una solucion con
// violaciones nunca le gana a una factible, sin importar cuanto valga D.
bool mejorQue(const Solucion& a, const Solucion& b, const Instancia& inst);

// Escribe la solucion en un archivo de texto (resumen + grilla 16x150).
// 'alfa' es el alfa con que se obtuvo la solucion y 'segundos' el tiempo
// total de la ejecucion.
bool escribirSolucion(const std::string& ruta, const Solucion& s,
                      const Instancia& inst, double alfa, double segundos);

#endif
