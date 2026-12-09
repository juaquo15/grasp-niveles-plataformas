CXX      = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra -MMD -MP
SRC      = src/main.cpp src/instancia.cpp src/solucion.cpp src/grasp.cpp
OBJ      = $(SRC:.cpp=.o)
BIN      = grasp

all: $(BIN)

$(BIN): $(OBJ)
	$(CXX) $(CXXFLAGS) -o $@ $^

src/%.o: src/%.cpp
	$(CXX) $(CXXFLAGS) -c $< -o $@

# Ejecuta las 6 instancias con parametros por defecto
run: $(BIN)
	@for i in 1 2 3 4 5 6; do ./$(BIN) instancias/inst$$i.txt || exit 1; echo; done

clean:
	rm -f $(OBJ) $(OBJ:.o=.d) $(BIN)

.PHONY: all run clean

# Dependencias de cabeceras generadas por -MMD (recompilan si cambia un .h)
-include $(OBJ:.o=.d)
