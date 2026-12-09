// grasp.cpp
#include "grasp.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>

// Holgura (en columnas) de la ventana de ritmo de la construccion. Con 0 el
// avance queda casi fijo (en inst1, un bloque cada 2 columnas: patron muy
// evidente y niveles iguales entre semillas); con 1 el espaciado varia.
#ifndef HOLGURA_RITMO
#define HOLGURA_RITMO 1
#endif

// Candidato para el siguiente bloque durante la construccion
struct Candidato {
    int x, h;
    int costo;        // costo greedy (menor es mejor)
    bool obstaculo;   // true si el bloque llevara un obstaculo
};

// Arma la RCL: candidatos con costo <= cmin + alfa * (cmax - cmin)
// y elige uno al azar.
static int elegirDeRCL(const std::vector<int>& costos, double alfa, std::mt19937& rng) {
    int cmin = *std::min_element(costos.begin(), costos.end());
    int cmax = *std::max_element(costos.begin(), costos.end());
    double umbral = cmin + alfa * (cmax - cmin);
    std::vector<int> rcl;
    for (int i = 0; i < (int)costos.size(); i++)
        if (costos[i] <= umbral) rcl.push_back(i);
    std::uniform_int_distribution<int> d(0, (int)rcl.size() - 1);
    return rcl[d(rng)];
}

// ---------------------------------------------------------------------
// Planificacion de obstaculos: decide QUE bloques (por indice) llevaran
// obstaculo, antes de construir. Asi la construccion de bloques puede
// dejar cada obstaculo a una distancia saltable de sus vecinos seguros.
// Candidatos: indices interiores libres, sin un obstaculo al lado (si ya
// no quedan, se permite que sean contiguos).
// Costo greedy: -(distancia en indices al obstaculo mas cercano) ->
// repartirlos a lo largo del nivel.
// ---------------------------------------------------------------------
static std::vector<bool> planificarObstaculos(const Instancia& inst, double alfa,
                                              std::mt19937& rng) {
    int n = inst.plataformas;
    std::vector<bool> plan(n, false);
    std::vector<int> elegidos;
    for (int o = 0; o < inst.obstaculos; o++) {
        std::vector<int> cand, costos;
        for (int pasada = 0; pasada < 2 && cand.empty(); pasada++) {
            // Los primeros indices quedan en la zona libre del inicio (x >= indice,
            // y con ritmo ~2 columnas por bloque x ~ 2*indice): se omiten.
            for (int i = std::max(1, inicioLibreActual / 2); i < n - 1; i++) {
                if (plan[i]) continue;
                if (pasada == 0 && (plan[i - 1] || plan[i + 1])) continue;
                int dist = n;
                for (int j : elegidos) dist = std::min(dist, std::abs(i - j));
                cand.push_back(i);
                costos.push_back(-dist);
            }
        }
        if (cand.empty()) break;   // no caben mas (leerInstancia lo evita)
        int i = cand[elegirDeRCL(costos, alfa, rng)];
        plan[i] = true;
        elegidos.push_back(i);
    }
    return plan;
}

// ---------------------------------------------------------------------
// Construccion de los bloques de plataforma, de izquierda a derecha,
// siguiendo el plan de obstaculos. 's' = ultimo bloque seguro colocado.
// Candidatos: (x', h') con 0 <= h' <= H_MAX y x' dentro de la VENTANA DE
// RITMO: si faltan R columnas para llegar a x = 149 y quedan k bloques
// (incluido este), el avance ideal es R/k y se permite
// floor(R/k) - h <= x' - x_anterior <= min(6, ceil(R/k) + h), con h = HOLGURA_RITMO
// en "max" y h = 0 en "min".
// Sin la ventana, en las instancias "max" todos los dx a la misma altura
// empatan (costo 0) y se eligen al azar entre 1 y 6 (media ~3, cuando el
// ritmo necesario es ~2): el nivel avanzaba muy rapido al principio y se
// amontonaba al final con dx = 1 (en inst1, 42 de 75 bloques en el ultimo
// tercio). M2 no lo corregia porque D no premia el espaciado.
// La ventana es una preferencia: si con ella no hay candidatos (p. ej. varios
// obstaculos seguidos, que deben ir a dx = 1), se reintenta con el alcance
// completo 1..6 ANTES de renunciar al obstaculo planificado.
// Ademas los candidatos deben mantener factible terminar exacto en x = 149:
//   - minimo: cada bloque restante avanza al menos 1 columna;
//   - maximo: cada bloque SEGURO restante avanza a lo mas 6 desde el
//     ultimo seguro (los obstaculos no agregan alcance).
//   Bloque seguro:    el salto desde 's' debe ser valido (saltoValido).
//   Bloque obstaculo: debe quedar a <= 5 columnas de 's' (para que exista
//     donde aterrizar a <= 6), menos una por cada obstaculo planificado que
//     le sigue en la misma racha (para que tambien quepan), el arco desde
//     's' debe pasarle por encima y
//     no puede estar mas bajo que 's' (R6, obstaculo en el camino).
// Si un obstaculo planificado no tiene candidatos, el bloque queda seguro y
// el obstaculo se intenta ubicar despues (ubicarElementos).
// Costo greedy: en "max", distancia a una recta objetivo aleatoria entre la
//              altura de inicio y una de llegada al azar (x10, enteros);
//              en "min", -|dy| (preferir cambios grandes de altura).
// Decision de diseno: la linealidad D depende de una recta ajustada a TODO el
// nivel, que no existe mientras el nivel se construye. Por eso la
// construccion usa estas heuristicas locales y D solo se usa al evaluar la
// solucion completa.
// La holgura de la ventana (HOLGURA_RITMO, +-1) se aplica solo en "max".
// Si se agotan los candidatos se usa un bloque de respaldo y construir()
// repite la construccion (ver construir()).
// ---------------------------------------------------------------------
// Devuelve false si se agotaron los candidatos y hubo que usar el bloque de
// respaldo (que puede dejar un salto invalido); construir() reintenta.
static bool construirBloques(Solucion& s, const Instancia& inst,
                             std::vector<bool> plan, double alfa,
                             std::mt19937& rng) {
    bool sinRespaldo = true;
    std::vector<Bloque>& B = s.bloques;
    int n = inst.plataformas;
    B.clear();
    std::uniform_int_distribution<int> hIni(0, H_ELEM);  // inicio: personaje en h+1 <= 15
    B.push_back({0, hIni(rng), NINGUNO});
    // Instancias "max": recta objetivo aleatoria entre la altura de inicio y una
    // altura de llegada al azar. D no depende de la pendiente (solo de cuanto
    // se alejan los bloques de SU recta), asi que un nivel inclinado es tan
    // lineal como uno plano; la pendiente al azar da niveles distintos entre
    // semillas y evita las largas plataformas de descanso a una sola altura.
    const double hFin = hIni(rng);
    const double h0 = B[0].h;
    auto objetivo = [&](int x) { return h0 + (hFin - h0) * x / (double)(ANCHO - 1); };
    int sIdx = 0;  // indice del ultimo bloque seguro

    // segurosDesde[k] = cantidad de bloques seguros planificados en k..n-1
    std::vector<int> segurosDesde(n + 1, 0);
    auto contarSeguros = [&]() {
        for (int k = n - 1; k >= 0; k--)
            segurosDesde[k] = segurosDesde[k + 1] + (plan[k] ? 0 : 1);
    };
    contarSeguros();

    for (int k = 1; k < n; k++) {
        int restantes = n - 1 - k;                 // bloques despues de este
        const Bloque ant = B.back();
        const Bloque seg = B[sIdx];
        // Ventana de ritmo: avance ideal = columnas que faltan / bloques que
        // faltan (incluido este); se permite dx entre su piso y su techo.
        double ideal = (ANCHO - 1 - ant.x) / (double)(restantes + 1);
        // La holgura solo se usa en "max": ahi evita el patron fijo de un bloque
        // cada 2 columnas. En "min" la construccion no prefiere ningun dx y la
        // holgura amontonaba hasta el 50 % de los bloques en un tercio (inst4).
        int holgura = inst.maximizarLinealidad ? HOLGURA_RITMO : 0;
        int dxMin = std::max(1, (int)std::floor(ideal) - holgura);
        int dxMax = std::min(SALTO_LARGO, (int)std::ceil(ideal) + holgura);
        std::vector<Candidato> cand;
        while (true) {
            int seguros = segurosDesde[k + 1];     // seguros despues de este
            // Obstaculos planificados justo despues de este (misma racha):
            // cada uno necesita al menos una columna mas antes de d = 5.
            // Se reserva espacio solo mientras este obstaculo aun quepa en
            // la columna siguiente (ant.x + 1); los de la racha que no
            // quepan se resuelven al llegar a ellos (quedan seguros).
            int racha = 0;
            while (k + 1 + racha < n && plan[k + 1 + racha]) racha++;
            racha = std::max(0, std::min(racha, SALTO_LARGO - 1 - (ant.x + 1 - seg.x)));
            // Orden de intentos (se para en el primero que tenga candidatos):
            //   0: obstaculo con ventana     1: obstaculo sin ventana (1..6)
            //   2: seguro con ventana        3: seguro sin ventana
            // Si no hay obstaculo planificado se parte en 2. Asi la ventana
            // nunca convierte un obstaculo en bloque seguro: primero se
            // relaja la ventana y solo despues se renuncia al obstaculo.
            for (int intento = plan[k] ? 0 : 2; intento < 4 && cand.empty(); intento++) {
                bool obstaculo = intento < 2;
                bool ventana = intento % 2 == 0;
                int desde = ventana ? dxMin : 1;
                // Un bloque seguro mas bajo puede estar a mas de 6 columnas (G1);
                // saltoValido descarta lo que no se alcance. Los obstaculos
                // siguen a <= 5 de 's' (necesitan un aterrizaje a continuacion).
                int hasta = ventana ? dxMax : (obstaculo ? SALTO_LARGO : DX_ABS);
                for (int nx = ant.x + desde; nx <= ant.x + hasta; nx++) {
                    if (restantes == 0 && nx != ANCHO - 1) continue;
                    if (nx + restantes > ANCHO - 1) continue;
                    int alcance = (obstaculo ? seg.x : nx) + SALTO_LARGO * seguros;
                    if (restantes > 0 && alcance < ANCHO - 1) continue;
                    for (int nh = 0; nh <= H_MAX; nh++) {
                        if (restantes == 0 && nh > H_ELEM) continue;  // meta: personaje en h+1
                        if (obstaculo) {
                            if (nh > H_ELEM || nx < inicioLibreActual) continue;
                            int d = nx - seg.x;
                            if (d > SALTO_LARGO - 1 - racha) continue;
                            if (alturaSalto(d) < nh - seg.h + 1) continue;
                            // R6: aun no se conoce el siguiente bloque seguro,
                            // asi que se exige h' >= h(s), que siempre cumple
                            // h' >= min(h(s), h(siguiente)).
                            if (nh < seg.h) continue;
                        } else {
                            B.push_back({nx, nh, NINGUNO});   // probar
                            bool ok = saltoValido(B, sIdx, k);
                            B.pop_back();                     // deshacer
                            if (!ok) continue;
                        }
                        int dy = nh - ant.h;
                        // max: acercarse a la recta objetivo (x10 para usar enteros)
                        int c = inst.maximizarLinealidad
                                    ? (int)std::lround(10 * std::fabs(nh - objetivo(nx)))
                                    : -std::abs(dy);
                        cand.push_back({nx, nh, c, obstaculo});
                    }
                }
            }
            if (!cand.empty()) break;
            // Sin candidatos ni siquiera sin ventana: con los obstaculos planificados ya no alcanza
            // para llegar a la meta. Se quita del plan el siguiente obstaculo
            // (un bloque seguro mas = 6 columnas mas de alcance) y se reintenta.
            // Ese obstaculo se intenta ubicar despues en ubicarElementos.
            int j = k + 1;
            while (j < n && !plan[j]) j++;
            if (j >= n) break;
            plan[j] = false;
            contarSeguros();
        }
        // Respaldo (caso raro): bloque seguro a la altura de 's'. Puede dejar un
        // salto invalido; se avisa con el retorno y construir() reintenta.
        if (cand.empty()) {
            sinRespaldo = false;
            cand.push_back({restantes == 0 ? ANCHO - 1 : ant.x + 1, seg.h, 0, false});
        }
        std::vector<int> costos;
        for (const Candidato& c : cand) costos.push_back(c.costo);
        const Candidato& elegido = cand[elegirDeRCL(costos, alfa, rng)];
        B.push_back({elegido.x, elegido.h, elegido.obstaculo ? OBSTACULO : NINGUNO});
        if (!elegido.obstaculo) sIdx = k;
    }
    return sinRespaldo;
}

// ---------------------------------------------------------------------
// Ubicacion de los elementos que faltan: los obstaculos que la construccion
// no pudo dejar (pocos o ninguno) y luego todos los enemigos (se pueden
// pisar, no restringen los saltos).
// Candidatos: bloques interiores libres; un obstaculo solo si mantiene
// valido el salto que debe pasar por encima de el (ver vecindadValida).
// Costo greedy: -(distancia al elemento mas cercano) -> repartir los
// elementos a lo largo del nivel.
// ---------------------------------------------------------------------
static bool ubicarElementos(Solucion& s, const Instancia& inst, double alfa,
                            std::mt19937& rng) {
    std::vector<Bloque>& B = s.bloques;
    int n = (int)B.size();
    std::vector<int> ocupados;  // x de los bloques con elemento
    int obstYa = 0;
    for (const Bloque& b : B)
        if (b.elem == OBSTACULO) { obstYa++; ocupados.push_back(b.x); }
    std::vector<Elemento> porUbicar(std::max(0, inst.obstaculos - obstYa), OBSTACULO);
    porUbicar.insert(porUbicar.end(), inst.enemigos, ENEMIGO);

    bool todos = true;          // false si algun elemento no se pudo ubicar
    for (Elemento e : porUbicar) {
        std::vector<int> cand, costos;
        for (int i = 1; i < n - 1; i++) {
            if (B[i].elem != NINGUNO || !admiteElemento(B[i])) continue;
            if (e == OBSTACULO) {
                B[i].elem = OBSTACULO;  // probar
                bool ok = vecindadValida(B, i);
                B[i].elem = NINGUNO;    // deshacer
                if (!ok) continue;
            }
            int dist = ANCHO;
            for (int x : ocupados) dist = std::min(dist, std::abs(B[i].x - x));
            cand.push_back(i);
            costos.push_back(-dist);
        }
        // Sin lugar valido: se deja sin ubicar (la evaluacion lo cuenta como
        // violacion) y se sigue con los demas elementos.
        if (cand.empty()) { todos = false; continue; }
        int i = cand[elegirDeRCL(costos, alfa, rng)];
        B[i].elem = e;
        ocupados.push_back(B[i].x);
    }
    return todos;
}

bool construir(Solucion& s, const Instancia& inst, double alfa, std::mt19937& rng) {
    // Si la construccion agota los candidatos (caso raro), se repite con otro
    // plan y otras elecciones, hasta MAX_REINTENTOS veces. Los reintentos usan
    // un generador aparte (sembrado con el estado previo) y 'rng' queda como
    // si solo se hubiera hecho el primer intento: asi el azar del resto de la
    // corrida no cambia. Si siempre falla, se conserva la ultima y evaluar()
    // cuenta el salto invalido como violacion.
    const int MAX_REINTENTOS = 200;
    std::mt19937 previo = rng;
    std::vector<bool> plan = planificarObstaculos(inst, alfa, rng);
    if (!construirBloques(s, inst, plan, alfa, rng)) {
        std::mt19937 reintentos(previo());
        for (int intento = 0; intento < MAX_REINTENTOS; intento++) {
            plan = planificarObstaculos(inst, alfa, reintentos);
            if (construirBloques(s, inst, plan, alfa, reintentos)) break;
        }
    }
    bool ok = ubicarElementos(s, inst, alfa, rng);
    evaluar(s, inst);
    return ok;
}

// ---------------------------------------------------------------------
// Busqueda local, primera mejora. Un cambio se acepta solo si la solucion
// resultante es mejor segun el orden lexicografico (mejorQue).
// Para cada bloque interior i (en orden aleatorio) se prueban:
//   M1: cambiar su altura h a cualquier otra en 0..H_MAX.
//   M2: desplazarlo a otra columna x entre la del bloque anterior y la del
//       siguiente (exclusive). Asi se mantiene el orden por x, un bloque por
//       columna, la cantidad de bloques y los extremos fijos (x = 0 y 149).
// En ambos casos solo se aceptan cambios que mantienen validos los saltos
// afectados (vecindadValida), por lo que la solucion sigue siendo factible.
//   M3: reubicar un elemento y colocar un obstaculo faltante (ver abajo).
//       Solo actua si la solucion tiene obstaculos sin ubicar.
// ---------------------------------------------------------------------
// ---------------------------------------------------------------------
// M3: reubicar un elemento y colocar un obstaculo faltante.
// Con el objetivo lexicografico, mover un elemento solo es neutro: no cambia
// D ni las cantidades. Por eso M3 es un movimiento compuesto de reparacion:
//   1. se toma un elemento (enemigo u obstaculo) del bloque i y se lleva a
//      otro bloque interior libre j;
//   2. se busca un bloque libre k donde ahora SI quepa un obstaculo de los
//      que faltan.
// Se acepta solo si ambos pasos son validos (vecindadValida en i, j y k), asi
// que la solucion sigue siendo factible y las violaciones bajan en 1.
// - Mover un obstaculo cambia que bloques son seguros (libera un salto que
//   estaba bloqueado por el).
// - Mover un enemigo libera su bloque, que no admitia un obstaculo.
// Retorna true si logro colocar un obstaculo mas. Costo: O(n^2) movimientos
// por O(n) lugares, pero solo se invoca con obstaculos sin ubicar.
// ---------------------------------------------------------------------
static bool m3ReubicarYColocar(Solucion& s, const Instancia& inst, std::mt19937& rng) {
    std::vector<Bloque>& B = s.bloques;
    int n = (int)B.size();
    int obst = 0;
    for (const Bloque& b : B) obst += b.elem == OBSTACULO;
    if (obst >= inst.obstaculos) return false;     // no falta ningun obstaculo

    std::vector<int> origenes;                     // bloques interiores con elemento
    for (int i = 1; i < n - 1; i++)
        if (B[i].elem != NINGUNO) origenes.push_back(i);
    std::shuffle(origenes.begin(), origenes.end(), rng);

    for (int i : origenes) {
        Elemento e = B[i].elem;
        for (int j = 1; j < n - 1; j++) {
            if (j == i || B[j].elem != NINGUNO || !admiteElemento(B[j])) continue;
            B[i].elem = NINGUNO;
            B[j].elem = e;
            // El obstaculo movido cambia los saltos en i (ahora seguro) y j
            if (e == OBSTACULO && !(vecindadValida(B, i) && vecindadValida(B, j))) {
                B[j].elem = NINGUNO; B[i].elem = e;
                continue;
            }
            // Buscar un lugar libre donde ahora quepa el obstaculo que falta
            for (int k = 1; k < n - 1; k++) {
                if (B[k].elem != NINGUNO || !admiteElemento(B[k])) continue;
                B[k].elem = OBSTACULO;
                if (vecindadValida(B, k)) {
                    evaluar(s, inst);
                    return true;
                }
                B[k].elem = NINGUNO;
            }
            B[j].elem = NINGUNO;                   // deshacer el movimiento
            B[i].elem = e;
        }
    }
    return false;
}

int busquedaLocal(Solucion& s, const Instancia& inst, std::mt19937& rng,
                  int movimientos) {
    std::vector<Bloque>& B = s.bloques;
    int n = (int)B.size();
    std::vector<int> orden;
    for (int i = 1; i < n - 1; i++) orden.push_back(i);

    int mejoras = 0;
    bool mejoro = true;
    bool reparo = true;
    while (mejoro || reparo) {
        // M3 antes de M1/M2: si faltan obstaculos, ubicarlos pesa mas que D
        reparo = false;
        if ((movimientos & MOV_M3) && s.violaciones > 0 && m3ReubicarYColocar(s, inst, rng)) {
            reparo = true; mejoras++;
        }
        mejoro = false;
        std::shuffle(orden.begin(), orden.end(), rng);
        for (int i : orden) {
            int hOrig = B[i].h;
            Solucion actual = s;  // para comparar y para deshacer
            // M1: cambiar la altura
            for (int nh = 0; (movimientos & MOV_M1) && nh <= H_MAX && !mejoro; nh++) {
                if (nh == hOrig) continue;
                B[i].h = nh;
                if (vecindadValida(B, i)) {
                    evaluar(s, inst);
                    if (mejorQue(s, actual, inst)) { mejoro = true; mejoras++; break; }
                }
                B[i].h = hOrig;  // deshacer
            }
            // M2: desplazar en x entre los bloques vecinos
            int xOrig = B[i].x;
            for (int nx = B[i - 1].x + 1; (movimientos & MOV_M2) && nx < B[i + 1].x && !mejoro; nx++) {
                if (nx == xOrig) continue;
                B[i].x = nx;
                if (vecindadValida(B, i)) {
                    evaluar(s, inst);
                    if (mejorQue(s, actual, inst)) { mejoro = true; mejoras++; break; }
                }
                B[i].x = xOrig;  // deshacer
            }
            if (mejoro) break;
            s = actual;          // restaurar valores de la solucion original
        }
    }
    return mejoras;
}

// Un GRASP completo (N iteraciones) con la zona libre vigente (inicioLibreActual)
static Solucion graspUnaZona(const Instancia& inst, const ParametrosGrasp& p,
                             Solucion& inicial) {
    std::mt19937 rng(p.semilla);
    Solucion mejor;
    for (int it = 0; it < p.iteraciones; it++) {
        Solucion s;
        construir(s, inst, p.alfa, rng);
        if (it == 0) inicial = s;
        busquedaLocal(s, inst, rng, p.movimientos);
        if (it == 0 || mejorQue(s, mejor, inst)) {
            mejor = s;
            std::cout << "  iter " << it << ": nueva mejor solucion, D = "
                      << mejor.linealidad
                      << ", violaciones = " << mejor.violaciones << "\n";
        }
    }
    return mejor;
}

// Zona libre decreciente: se parte con INICIO_LIBRE columnas sin elementos; si
// la mejor solucion deja violaciones (la instancia no cabe con esa zona), se
// repite el GRASP con una columna menos, hasta lograr 0 violaciones o llegar a
// 0. Se entrega la solucion con menos violaciones y, a igual cantidad, la de
// zona mas grande (la primera que se encontro).
Solucion grasp(const Instancia& inst, const ParametrosGrasp& p, Solucion& inicial) {
    Solucion mejor;
    for (int zona = INICIO_LIBRE; zona >= 0; zona--) {
        inicioLibreActual = zona;
        if (zona < INICIO_LIBRE)
            std::cout << "  con " << zona + 1 << " columnas libres quedan "
                      << mejor.violaciones << " violaciones; se prueba con " << zona << "\n";
        Solucion ini;
        Solucion s = graspUnaZona(inst, p, ini);
        s.inicioLibre = zona;
        if (zona == INICIO_LIBRE) { inicial = ini; mejor = s; }
        else if (s.violaciones < mejor.violaciones) mejor = s;
        if (mejor.violaciones == 0) break;
    }
    inicioLibreActual = mejor.inicioLibre;
    return mejor;
}
