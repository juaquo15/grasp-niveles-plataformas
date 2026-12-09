// grasp.h
// GRASP (Greedy Randomized Adaptive Search Procedure):
//   repetir N iteraciones:
//     1. Construccion greedy aleatorizada (lista restringida de candidatos, RCL)
//     2. Busqueda local sobre la solucion construida
//     3. Guardar la mejor solucion encontrada
#ifndef GRASP_H
#define GRASP_H

#include <random>

#include "instancia.h"
#include "solucion.h"

// Movimientos de la busqueda local (se combinan con |). Permiten medir el
// aporte de cada uno en los experimentos (solo M1, M1+M2, M1+M2+M3, ...).
const int MOV_M1 = 1;   // cambiar la altura de un bloque
const int MOV_M2 = 2;   // desplazar un bloque en x
const int MOV_M3 = 4;   // reubicar un elemento y colocar un obstaculo faltante
const int MOV_TODOS = MOV_M1 | MOV_M2 | MOV_M3;

struct ParametrosGrasp {
    double alfa = 0.3;        // 0 = puramente greedy, 1 = puramente aleatorio
                              // (main.cpp lo fija para cada alfa de la lista)
    int iteraciones = 50;     // iteraciones GRASP
    unsigned semilla = 1;
    int movimientos = MOV_TODOS;  // movimientos de la busqueda local activos (mascara)
};

// Fase 1: construye una solucion completa (bloques + elementos).
// Retorna false si no logro ubicar todos los elementos.
bool construir(Solucion& s, const Instancia& inst, double alfa, std::mt19937& rng);

// Fase 2: busqueda local (primera mejora). Retorna cantidad de mejoras.
int busquedaLocal(Solucion& s, const Instancia& inst, std::mt19937& rng,
                  int movimientos = MOV_TODOS);

// Ciclo GRASP completo. 'inicial' recibe la primera solucion construida
// (antes de la busqueda local) para poder reportarla.
Solucion grasp(const Instancia& inst, const ParametrosGrasp& p, Solucion& inicial);

#endif
