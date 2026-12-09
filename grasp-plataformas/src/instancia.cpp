// instancia.cpp
#include "instancia.h"

#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>

bool leerInstancia(const std::string& ruta, Instancia& inst, std::string& error) {
    std::error_code ec;  // sin excepciones: un enlace ciclico no debe abortar el programa
    if (std::filesystem::is_directory(ruta, ec)) {
        error = ruta + " es un directorio, no un archivo de instancia";
        return false;
    }
    std::ifstream f(ruta);
    if (!f) {
        error = "no se pudo abrir " + ruta;
        return false;
    }
    // Algunos editores (Windows) anteponen una marca BOM UTF-8 (EF BB BF):
    // se descarta para que no cuente como parte del primer numero.
    if (f.peek() == 0xEF) {
        char bom[3] = {0, 0, 0};
        f.read(bom, 3);
        if (!(bom[0] == (char)0xEF && bom[1] == (char)0xBB && bom[2] == (char)0xBF)) {
            error = "formato invalido (se espera: plataformas enemigos obstaculos max|min)";
            return false;
        }
    }
    std::string objetivo;
    if (!(f >> inst.plataformas >> inst.enemigos >> inst.obstaculos >> objetivo)) {
        error = "formato invalido (se espera: plataformas enemigos obstaculos max|min)";
        return false;
    }
    // 'max' y 'min' se aceptan en cualquier combinacion de mayusculas
    std::transform(objetivo.begin(), objetivo.end(), objetivo.begin(),
                   [](unsigned char c) { return (char)std::tolower(c); });
    if (objetivo == "max") inst.maximizarLinealidad = true;
    else if (objetivo == "min") inst.maximizarLinealidad = false;
    else {
        error = "objetivo debe ser 'max' o 'min', se leyo '" + objetivo + "'";
        return false;
    }
    // El archivo debe tener una sola instancia: no se acepta texto sobrante
    std::string sobra;
    if (f >> sobra) {
        error = "texto sobrante despues de la instancia: '" + sobra + "'";
        return false;
    }

    // Validaciones basicas de factibilidad
    // - Cantidades no negativas.
    // - A lo mas un bloque por columna.
    // - Con saltos de a lo mas 6 columnas, se necesitan al menos
    //   ceil(149/6)+1 = 26 bloques para ir de x=0 a x=149.
    // - Los elementos no van en el bloque de inicio ni en el de meta.
    if (inst.plataformas < 0 || inst.enemigos < 0 || inst.obstaculos < 0) {
        error = "las cantidades no pueden ser negativas";
        return false;
    }
    if (inst.plataformas > ANCHO) {
        error = "mas plataformas que columnas";
        return false;
    }
    if ((inst.plataformas - 1) * SALTO_LARGO < ANCHO - 1) {
        error = "muy pocas plataformas para cruzar el nivel";
        return false;
    }
    // Suma en long long para que cantidades enormes no desborden int
    if ((long long)inst.enemigos + inst.obstaculos > inst.plataformas - 2) {
        error = "mas elementos que bloques disponibles";
        return false;
    }

    // Nombre de la instancia = nombre del archivo sin ruta ni extension
    std::string base = ruta.substr(ruta.find_last_of("/\\") + 1);
    inst.nombre = base.substr(0, base.find_last_of('.'));
    return true;
}
