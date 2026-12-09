// solucion.cpp
#include "solucion.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>

double alturaSalto(double d) {
    double medio = SALTO_LARGO / 2.0;                  // 3
    return SALTO_ALTO - SALTO_ALTO / (medio * medio) * (d - medio) * (d - medio);
}

double alturaArco(int dx, int dy, double d) {
    double r = std::sqrt(1.0 - dy / (double)SALTO_ALTO);
    double c = dx / (1.0 + r);                       // posicion del vertice
    return SALTO_ALTO - SALTO_ALTO * (d - c) * (d - c) / (c * c);
}

int maxDx(int dy) {
    if (dy > SALTO_ALTO) return 0;   // imposible: mas alto que el salto
    if (!BAJADA_EXTENDIDA && dy <= 0) return SALTO_LARGO;
    double medio = SALTO_LARGO / 2.0;
    // 1e-9: que 3 * (1 + 1) = 6 no caiga a 5 por redondeo
    return (int)std::floor(medio * (1.0 + std::sqrt(1.0 - dy / (double)SALTO_ALTO)) + 1e-9);
}

int inicioLibreActual = INICIO_LIBRE;

bool admiteElemento(const Bloque& b) {
    return b.h <= H_ELEM && b.x >= inicioLibreActual;
}

bool esSeguro(const Bloque& b) {
    return b.elem != OBSTACULO;
}

bool saltoValido(const std::vector<Bloque>& B, int a, int b) {
    int dx = B[b].x - B[a].x;
    int dy = B[b].h - B[a].h;
    if (dx < 1 || dx > maxDx(dy)) return false;
    // Cada obstaculo intermedio ocupa la celda h+1 de su bloque: los pies del
    // personaje (h(a)+1 + arco) deben quedar sobre ella, en h(k)+2.
    // R6: ademas el obstaculo debe estar EN EL CAMINO, no por debajo de los
    // dos bloques entre los que se salta (h(k) >= min(h(a), h(b))).
    int hMin = std::min(B[a].h, B[b].h);
    for (int k = a + 1; k < b; k++) {
        int d = B[k].x - B[a].x;
        if (alturaArco(dx, dy, d) < B[k].h - B[a].h + 1) return false;
        if (B[k].h < hMin) return false;
    }
    return true;
}

bool vecindadValida(const std::vector<Bloque>& B, int i) {
    int n = (int)B.size();
    if (B[i].elem != NINGUNO && !admiteElemento(B[i])) return false;
    int p = i - 1, q = i + 1;                 // bloques seguros vecinos
    while (p >= 0 && !esSeguro(B[p])) p--;
    while (q < n && !esSeguro(B[q])) q++;
    if (esSeguro(B[i]))                       // i es despegue/aterrizaje
        return (p < 0 || saltoValido(B, p, i)) && (q >= n || saltoValido(B, i, q));
    // i es un obstaculo: hay que saltarlo desde p hasta q
    return p >= 0 && q < n && saltoValido(B, p, q);
}

double calcularLinealidad(const std::vector<Bloque>& B) {
    int n = (int)B.size();
    if (n < 2) return 0;
    // Sumas para la recta de minimos cuadrados h^(x) = a + b x
    double sx = 0, sh = 0, sxh = 0, sxx = 0;
    for (const Bloque& b : B) {
        sx += b.x;
        sh += b.h;
        sxh += (double)b.x * b.h;
        sxx += (double)b.x * b.x;
    }
    // Los x son distintos (un bloque por columna), asi que el denominador > 0
    double pend = (n * sxh - sx * sh) / (n * sxx - sx * sx);
    double corte = (sh - pend * sx) / n;
    // Desviacion vertical media respecto de la recta
    double suma = 0;
    for (const Bloque& b : B) suma += std::fabs(b.h - (corte + pend * b.x));
    return suma / n;
}

double normalizarLinealidad(double D) {
    return D / H_MAX;
}

int variacionAlturas(const std::vector<Bloque>& B) {
    int V = 0;
    for (int i = 0; i + 1 < (int)B.size(); i++) V += std::abs(B[i + 1].h - B[i].h);
    return V;
}

int cambiosAltura(const std::vector<Bloque>& B) {
    int c = 0;
    for (int i = 0; i + 1 < (int)B.size(); i++) c += B[i + 1].h != B[i].h;
    return c;
}

void tramosPlanos(const std::vector<Bloque>& B, int& tramoMax, int& descanso) {
    tramoMax = 0;
    descanso = 0;
    int largo = 0;
    for (int i = 0; i < (int)B.size(); i++) {
        largo = (i > 0 && B[i].h == B[i - 1].h) ? largo + 1 : 1;
        // Se cierra el tramo al llegar al ultimo bloque o a un cambio de altura
        if (i + 1 == (int)B.size() || B[i + 1].h != B[i].h) {
            tramoMax = std::max(tramoMax, largo);
            descanso += largo * largo;
        }
    }
}

std::vector<int> bloquesPorTercio(const std::vector<Bloque>& B) {
    std::vector<int> t(3, 0);
    for (const Bloque& b : B) t[b.x * 3 / ANCHO]++;
    return t;
}

void evaluar(Solucion& s, const Instancia& inst) {
    const std::vector<Bloque>& B = s.bloques;
    int n = (int)B.size();
    int viol = 0;

    // R1: cantidad exacta de bloques (se suma la diferencia, como en f)
    viol += std::abs(n - inst.plataformas);

    // R2: inicio en x = 0 y meta en x = 149
    if (n == 0 || B.front().x != 0) viol++;
    if (n == 0 || B.back().x != ANCHO - 1) viol++;

    // R3: completitud. Cada par de bloques seguros consecutivos debe estar
    // unido por un salto valido (que ademas pase sobre los obstaculos).
    int saltosMalos = 0;
    int prev = 0;
    while (prev < n && !esSeguro(B[prev])) prev++;
    for (int j = prev + 1; j < n; j++) {
        if (!esSeguro(B[j])) continue;
        if (!saltoValido(B, prev, j)) { viol++; saltosMalos++; }
        prev = j;
    }
    // R4: cantidad exacta de enemigos y obstaculos;
    // R5: no puede haber elementos en el bloque de inicio ni en la meta
    int ne = 0, no = 0;
    for (int i = 0; i < n; i++) {
        if (B[i].elem == ENEMIGO) ne++;
        if (B[i].elem == OBSTACULO) no++;
        if (B[i].elem != NINGUNO && (i == 0 || i == n - 1)) viol++;
        // R7: el elemento debe caber en la grilla y fuera de la zona libre del inicio
        else if (B[i].elem != NINGUNO && !admiteElemento(B[i])) viol++;
    }
    viol += std::abs(ne - inst.enemigos) + std::abs(no - inst.obstaculos);

    s.saltosInvalidos = saltosMalos;
    double D = calcularLinealidad(B);
    s.linealidad = D;
    s.variacion = variacionAlturas(B);
    s.cambios = cambiosAltura(B);
    tramosPlanos(B, s.tramoMax, s.descanso);
    s.violaciones = viol;
}

bool mejorQue(const Solucion& a, const Solucion& b, const Instancia& inst) {
    if (a.violaciones != b.violaciones) return a.violaciones < b.violaciones;
    if (inst.maximizarLinealidad) {
        // "max": D se mide hasta D_TOPE_MAX; bajo el tope todos los niveles son
        // igual de lineales y no se prefiere el mas plano (variedad)
        double da = std::max(a.linealidad, (double)D_TOPE_MAX);
        double db = std::max(b.linealidad, (double)D_TOPE_MAX);
        if (std::abs(da - db) > EPS) return da < db;
        return a.descanso < b.descanso;
    }
    // "min": D se mide hasta D_TOPE_MIN; sobre el tope deciden los cambios de altura
    double da = std::min(a.linealidad, (double)D_TOPE_MIN);
    double db = std::min(b.linealidad, (double)D_TOPE_MIN);
    if (std::abs(da - db) > EPS) return da > db;
    return a.cambios > b.cambios;
}

bool escribirSolucion(const std::string& ruta, const Solucion& s,
                      const Instancia& inst, double alfa, double segundos) {
    std::ofstream f(ruta);
    if (!f) return false;

    f << "instancia " << inst.nombre << "\n";
    f << "objetivo " << (inst.maximizarLinealidad ? "max" : "min") << "_linealidad\n";
    f << "alfa " << alfa << "\n";
    f << "linealidad_D " << s.linealidad << "\n";
    f << "linealidad_D_norm " << normalizarLinealidad(s.linealidad) << "\n";
    f << "variacion_alturas " << s.variacion << "\n";
    f << "cambios_altura " << s.cambios << "\n";
    f << "tramo_plano_max " << s.tramoMax << "\n";
    f << "violaciones " << s.violaciones << "\n";
    f << "inicio_libre " << s.inicioLibre << "\n";
    std::vector<int> t = bloquesPorTercio(s.bloques);
    f << "bloques_por_tercio " << t[0] << " " << t[1] << " " << t[2] << "\n";
    f << "tiempo_s " << segundos << "\n";

    // Grilla: fila 0 del archivo = techo (y = 15), ultima fila = suelo (y = 0)
    //   '.' vacio   '#' plataforma   'E' enemigo   'O' obstaculo
    //   'S' inicio (personaje)       'G' meta
    std::vector<std::string> g(ALTO, std::string(ANCHO, '.'));
    int n = (int)s.bloques.size();
    for (int i = 0; i < n; i++) {
        const Bloque& b = s.bloques[i];
        g[b.h][b.x] = '#';
        if (b.elem == ENEMIGO) g[b.h + 1][b.x] = 'E';
        if (b.elem == OBSTACULO) g[b.h + 1][b.x] = 'O';
    }
    if (n > 0) {
        g[s.bloques.front().h + 1][s.bloques.front().x] = 'S';
        g[s.bloques.back().h + 1][s.bloques.back().x] = 'G';
    }
    f << "grilla " << ALTO << " " << ANCHO << "\n";
    for (int y = ALTO - 1; y >= 0; y--) f << g[y] << "\n";

    // Lista de bloques: x h elemento
    f << "bloques " << n << "\n";
    for (const Bloque& b : s.bloques) f << b.x << " " << b.h << " " << b.elem << "\n";

    // Un fallo de escritura (disco lleno, limite de tamano, etc.) deja el
    // flujo en error pero no lanza excepcion: se comprueba tras cerrar para no
    // informar exito con un archivo incompleto, y se borra el archivo parcial.
    f.close();
    if (f.fail()) {
        std::remove(ruta.c_str());
        return false;
    }
    return true;
}
