# Experimento E5 ampliado (presentación final)

**Por qué:** la rúbrica de la Presentación Final pide que cada evaluación use al menos 5 instancias.
En la Entrega 2, el E5 (tope de D en instancias `max`) solo tenía 3 (inst1, inst2, extra1), porque las oficiales solo traen dos `max`.

**Qué se hizo (27 nov 2026):**
- Se usó el código entregado (`../grasp-plataformas/`) sin modificar el C++.
- Se agregaron 3 instancias `max` propias, en `instancias/`: `extra4` (100 20 15), `extra5` (120 30 30) y `extra6` (60 10 20).
- Para correrlas, copia esas instancias a `grasp-plataformas/instancias/` y agrega sus nombres a la lista `EXTRAS` de `grasp-plataformas/herramientas/experimentos.py`. Después, desde `grasp-plataformas/`:
  `python3 herramientas/experimentos.py --solo e5 --semillas 10 --jobs 3 --instancias inst1,inst2,extra1,extra4,extra5,extra6 --salida ../experimento-e5/resultados`
- Son 240 corridas (6 instancias × 4 topes × 10 semillas), con α = 0,3, N = 50 y M1+M2+M3. Quedan en `resultados/corridas.csv`.

**Resultado (media de 10 semillas):**

| Instancia | Tramo plano máx. (sin tope / 0,25 / 0,5 / 1,0) | Cambios de altura (sin tope / 0,25 / 0,5 / 1,0) |
|---|---|---|
| inst1 | 71,6 / 8,1 / 3,9 / 1,0 | 1,3 / 25,3 / 57,6 / 74,0 |
| inst2 | 47,1 / 5,8 / 3,4 / 1,0 | 1,4 / 15,9 / 37,4 / 49,0 |
| extra1 | 76,0 / 26,3 / 10,9 / 2,0 | 4,5 / 14,9 / 93,3 / 144,8 |
| extra4 | 85,2 / 12,3 / 3,7 / 1,0 | 3,8 / 37,7 / 76,7 / 99,0 |
| extra5 | 114,6 / 12,0 / 4,9 / 1,0 | 2,0 / 49,7 / 90,9 / 119,0 |
| extra6 | 57,9 / 6,3 / 4,0 / 1,0 | 1,0 / 18,4 / 45,5 / 59,0 |

- Hay 0 violaciones en todo, salvo `extra1` (1,4 / 1,7 / 3,5 / 3,5): con topes mayores, la heurística dejó más obstáculos sin ubicar. El tope no cambia qué niveles son factibles, porque solo actúa en el desempate.
- **Comprobación:** inst1 con tope 0,25 da 25,3 cambios, igual que en la Entrega 2.
- **Conclusión:** en las 6 instancias, sin tope el nivel es casi plano (tramos de 47 a 115 bloques). Con tope 1,0 queda en zigzag: tramo máximo 1 en cinco instancias y 2 en `extra1`. El tope 0,25 es el punto intermedio en todas. En `extra1`, con topes mayores la heurística dejó más obstáculos sin ubicar (es una observación, no una cota de capacidad).
