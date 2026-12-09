// instancia.h
// Lectura y almacenamiento de una instancia del problema de
// Generacion de Niveles de Plataformas.
//
// Formato del archivo de instancia (una linea, separada por espacios):
//   <plataformas> <enemigos> <obstaculos> <max|min>
// Ejemplo (instancia 1):  75 20 15 max
#ifndef INSTANCIA_H
#define INSTANCIA_H

#include <string>

// Dimensiones fijas para todas las instancias (enunciado del proyecto)
const int ANCHO = 150;   // columnas: x = 0 .. 149
const int ALTO  = 16;    // filas:    y = 0 (suelo) .. 15 (techo)

// Fisica del salto (enunciado): altura maxima 4, alcance horizontal maximo 6.
// El alcance se mide como dx = x(destino) - x(origen) <= 6.
const int SALTO_ALTO  = 4;
const int SALTO_LARGO = 6;   // maximo dx de un salto

// Altura maxima de un bloque de plataforma: las 16 filas son usables (G5 de la
// retroalimentacion: no se reserva ninguna fila como espacio vacio).
const int H_MAX = ALTO - 1;  // 15

// Un elemento (enemigo/obstaculo) ocupa la celda h+1, que debe caer dentro de
// la grilla: los bloques en h = 15 pueden existir, pero no llevan elemento.
const int H_ELEM = ALTO - 2; // 14

// Zona libre al comienzo del nivel (G6): ningun enemigo ni obstaculo en las
// columnas x < INICIO_LIBRE. Es el valor inicial: si con el la instancia no
// queda sin violaciones, grasp() lo reduce de a una columna hasta 0.
const int INICIO_LIBRE = 10;

// G1 (retroalimentacion del Estado de Avance): si el aterrizaje es mas bajo que
// el despegue, la trayectoria sigue bajando y puede avanzar mas de 6 columnas.
// 1 = parabola de altura 4 y alcance 6 a la altura del despegue, prolongada
// hacia abajo; 0 = modelo anterior (dx <= 6 siempre). Se cambia con
// -DBAJADA_EXTENDIDA=0.
#ifndef BAJADA_EXTENDIDA
#define BAJADA_EXTENDIDA 1
#endif

// Mayor dx posible de cualquier salto: caer H_MAX celdas (de 15 a 0) da
// floor(3 + 3 sqrt(1 + 15/4)) = 9.
const int DX_ABS = BAJADA_EXTENDIDA ? 9 : SALTO_LARGO;

struct Instancia {
    std::string nombre;
    int plataformas = 0;          // cantidad exacta de bloques de plataforma
    int enemigos = 0;             // cantidad exacta de enemigos
    int obstaculos = 0;           // cantidad exacta de obstaculos
    bool maximizarLinealidad = true;
};

// Lee la instancia desde 'ruta'. Retorna false (y escribe el motivo en
// 'error') si el archivo no existe o el formato es invalido.
bool leerInstancia(const std::string& ruta, Instancia& inst, std::string& error);

#endif
