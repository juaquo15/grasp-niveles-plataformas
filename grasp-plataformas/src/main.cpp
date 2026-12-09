// main.cpp
// Uso: ./grasp <instancia> [alfas] [iteraciones] [semilla] [archivo_salida] [movimientos]
// Ejemplo: ./grasp instancias/inst1.txt 0,0.1,0.3 50 1 salidas/inst1.txt
//
// Se puede dar un alfa o una lista separada por comas. Se corre un GRASP
// completo por cada alfa (uno tras otro, con la misma semilla e iteraciones,
// asi que cada uno da lo mismo que si se corriera solo), se muestra una tabla
// comparativa y se entrega la mejor solucion de todas (segun mejorQue).
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <string>
#include <vector>

#include "grasp.h"
#include "instancia.h"
#include "solucion.h"

static void mostrarUso(const char* prog) {
    std::cerr << "Uso: " << prog
              << " <instancia> [alfas] [iteraciones] [semilla] [salida] [movimientos]\n"
              << "  alfas:       un real en [0, 1] o una lista separada por comas,\n"
              << "               p. ej. 0,0.1,0.3      (por defecto 0,0.1,0.3,0.6,1)\n"
              << "  iteraciones: entero >= 1          (por defecto 50)\n"
              << "  semilla:     entero en [0, 2^32)  (por defecto 1)\n"
              << "  movimientos: busqueda local activa, subconjunto de 1,2,3 sin\n"
              << "               separadores (M1 altura, M2 desplazar, M3 reubicar\n"
              << "               elemento); p. ej. 12 = M1+M2, 0 = sin busqueda local\n"
              << "               (por defecto 123)\n";
}

// Convierte 'txt' a real. Falla si esta vacio, sobra texto (p. ej. "0.3x")
// o el valor no cabe en un double.
static bool leerReal(const char* txt, double& v) {
    char* fin;
    errno = 0;
    v = std::strtod(txt, &fin);
    return fin != txt && *fin == '\0' && errno == 0;
}

// Igual que leerReal, pero para enteros en base 10.
static bool leerEntero(const char* txt, long long& v) {
    char* fin;
    errno = 0;
    v = std::strtoll(txt, &fin, 10);
    return fin != txt && *fin == '\0' && errno == 0;
}

// Lee una lista de alfas separados por comas ("0.3" o "0,0.1,0.3").
// Falla si algun elemento esta vacio, no es un real o esta fuera de [0, 1].
static bool leerAlfas(const std::string& txt, std::vector<double>& alfas) {
    alfas.clear();
    size_t ini = 0;
    while (true) {
        size_t fin = txt.find(',', ini);
        std::string parte = txt.substr(ini, fin == std::string::npos ? std::string::npos : fin - ini);
        double a;
        // Se escribe como !(0 <= a <= 1) para rechazar tambien "nan"
        if (!leerReal(parte.c_str(), a) || !(a >= 0 && a <= 1)) return false;
        alfas.push_back(a);
        if (fin == std::string::npos) return true;
        ini = fin + 1;
    }
}

// Resultado de un GRASP completo con un alfa
struct Corrida {
    double alfa;
    Solucion inicial;   // primera solucion construida (antes de la busqueda local)
    Solucion mejor;     // mejor solucion de las N iteraciones
    double segundos;
};

int main(int argc, char** argv) {
    if (argc < 2 || argc > 7) {
        mostrarUso(argv[0]);
        return 1;
    }

    // Parametros opcionales: se validan antes de hacer cualquier trabajo
    ParametrosGrasp p;
    std::vector<double> alfas = {0, 0.1, 0.3, 0.6, 1};
    long long iter, semilla;
    if (argc > 2 && !leerAlfas(argv[2], alfas)) {
        std::cerr << "Error: alfa invalido '" << argv[2]
                  << "' (cada alfa debe estar en [0, 1], separados por comas)\n";
        mostrarUso(argv[0]);
        return 1;
    }
    if (argc > 3) {
        if (!leerEntero(argv[3], iter) || iter < 1 || iter > 1000000000) {
            std::cerr << "Error: iteraciones invalido '" << argv[3] << "' (debe ser >= 1)\n";
            mostrarUso(argv[0]);
            return 1;
        }
        p.iteraciones = (int)iter;
    }
    if (argc > 4) {
        if (!leerEntero(argv[4], semilla) || semilla < 0 || semilla > 4294967295LL) {
            std::cerr << "Error: semilla invalida '" << argv[4]
                      << "' (debe ser un entero en [0, 2^32))\n";
            mostrarUso(argv[0]);
            return 1;
        }
        p.semilla = (unsigned)semilla;
    }

    if (argc > 6) {
        std::string mv = argv[6];
        if (mv.empty()) {
            std::cerr << "Error: movimientos vacio (use digitos 1, 2, 3, o 0 para ninguno)\n";
            mostrarUso(argv[0]);
            return 1;
        }
        p.movimientos = 0;
        for (char ch : mv) {
            if (ch == '1') p.movimientos |= MOV_M1;
            else if (ch == '2') p.movimientos |= MOV_M2;
            else if (ch == '3') p.movimientos |= MOV_M3;
            else if (!(ch == '0' && mv.size() == 1)) {
                std::cerr << "Error: movimientos invalido '" << mv
                          << "' (use digitos 1, 2, 3, o 0)\n";
                mostrarUso(argv[0]);
                return 1;
            }
        }
    }

    Instancia inst;
    std::string error;
    if (!leerInstancia(argv[1], inst, error)) {
        std::cerr << "Error leyendo instancia: " << error << "\n";
        return 1;
    }

    // Nombre por defecto: salidas/<instancia>_semilla<semilla>.txt (G7)
    std::string salida = argc > 5 ? argv[5]
        : "salidas/" + inst.nombre + "_semilla" + std::to_string(p.semilla) + ".txt";

    std::cout << "Instancia " << inst.nombre << ": " << inst.plataformas
              << " plataformas, " << inst.enemigos << " enemigos, " << inst.obstaculos
              << " obstaculos, " << (inst.maximizarLinealidad ? "max" : "min")
              << " linealidad\n";
    std::cout << "iteraciones = " << p.iteraciones << ", semilla = " << p.semilla
              << ", alfas =";
    for (double a : alfas) std::cout << " " << a;
    std::cout << "\n";

    // Un GRASP completo por cada alfa
    std::vector<Corrida> corridas;
    double total = 0;
    for (double a : alfas) {
        std::cout << "--- alfa = " << a << " ---\n";
        p.alfa = a;
        Corrida c;
        c.alfa = a;
        auto t0 = std::chrono::steady_clock::now();
        c.mejor = grasp(inst, p, c.inicial);
        c.segundos = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        total += c.segundos;
        corridas.push_back(c);
    }

    // Mejor corrida segun el orden lexicografico; si empatan, gana la primera
    int g = 0;
    for (int k = 1; k < (int)corridas.size(); k++)
        if (mejorQue(corridas[k].mejor, corridas[g].mejor, inst)) g = k;

    // Tabla comparativa
    std::printf("\n  alfa | D inicial |  D final | D_norm | var. alt. | cambios | viol. | tiempo\n");
    for (int k = 0; k < (int)corridas.size(); k++) {
        const Corrida& c = corridas[k];
        std::printf("%6.2f | %9.4f | %8.4f | %6.4f | %9d | %7d | %5d | %5.2fs%s\n",
                    c.alfa, c.inicial.linealidad, c.mejor.linealidad,
                    normalizarLinealidad(c.mejor.linealidad), c.mejor.variacion, c.mejor.cambios,
                    c.mejor.violaciones, c.segundos, k == g ? "  <- mejor" : "");
    }
    std::printf("Tiempo total: %.2f s\n", total);

    // Crea la carpeta de salida si no existe (p. ej. al ejecutar desde otro
    // directorio, donde no hay una carpeta salidas/)
    std::filesystem::path carpeta = std::filesystem::path(salida).parent_path();
    std::error_code ec;
    if (!carpeta.empty()) std::filesystem::create_directories(carpeta, ec);
    if (!escribirSolucion(salida, corridas[g].mejor, inst, corridas[g].alfa, total)) {
        std::cerr << "No se pudo escribir " << salida << "\n";
        return 1;
    }
    std::cout << "Salida escrita en " << salida << "\n";
    // Instancias sin solucion exacta (o que la construccion no logra): el nivel
    // faltan elementos (o, raro, hay un salto invalido). Se avisa sin cambiar
    // el codigo de salida, porque la salida se escribio.
    if (corridas[g].mejor.saltosInvalidos > 0)
        std::cerr << "Aviso: la mejor solucion tiene " << corridas[g].mejor.saltosInvalidos
                  << " salto(s) invalido(s) entre bloques seguros: el nivel NO es completable.\n";
    if (corridas[g].mejor.violaciones - corridas[g].mejor.saltosInvalidos > 0)
        std::cerr << "Aviso: la mejor solucion deja "
                  << corridas[g].mejor.violaciones - corridas[g].mejor.saltosInvalidos
                  << " violaciones de cantidades o de zona libre (elementos sin ubicar).\n";
    return 0;
}
