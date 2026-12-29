# Esquema del artículo de simLearnCDP (PDF, 3 páginas)

**Título:** *A Parallel Sim-Learnheuristic for the Capacitated Dispersion Problem with Stochastic and
Non-Static Capacities*

Ficheros: `docs/Capacitated Dispersion Problem.tex` → `docs/Javier S Jesus I Capacitated Dispersion
Problem.pdf`. Figura: `results/figures/e1_gap.png`.

## Requisito → dónde se cubre

No hay enunciado en `docs/`. Hacen de enunciado el alcance (§8) y las desviaciones (§11) de
`explicacion_paper.md`, más el encargo del orquestador.

| Requisito | Dónde se cubre |
|---|---|
| Describir el problema y el método (§2–§5) | §1, §2 (ec. 1–2), §3 (cinco pasos, ec. 3) |
| Solo la variante sim-ML; no se mide el aprendizaje (§11) | §1, final del primer párrafo; §6 |
| E1: 40 instancias, dos niveles, frente a la columna (d) | Tabla 1, Figura 1, §5 *Comparison with the paper* |
| Media y mediana, desglose por familia (MDG-b) | Abstract, Tabla 1, §5 |
| E2: Numba e hilos frente a nuestro Python con un hilo | Tabla 2, §5 *Speed* y *More solutions, similar value* |
| Límites de la comparación: 12 hilos, equipo, `sd`/`od` (§8) | Abstract, §4, §5, §6 |
| Test de 20 simulaciones en lugar de «hasta que sea factible» (§11) | §3 pasos 1 y 2, §4 *Departures from the text of the paper* |
| Valores no especificados por el paper (§6, §11) | §4 *What the paper does not specify* |
| Ec. 4.2 normalizada (no está en §11) | §4 *Departures from the text of the paper* |
| Una sola ejecución por caso | §4 *Protocol*, leyenda de la Tabla 2 |
| 100 simulaciones pueden ser pocas: hipótesis sin probar | §5, último párrafo («which we have not tested») |

## Presupuesto

Abstract 120–135 palabras; §1 0,35 pág.; §2 0,5; §3 0,5; §4 0,4; §5 1 pág. con dos tablas y una figura;
§6 0,15.

## Mensajes clave

1. El valor de una solución es dispersión × fiabilidad: añadir nodos quita distancia y da margen.
2. La metaheurística propone, la simulación examina y la regresión aprende.
3. Medianas de +4,72 y +5,13 % sobre el paper; la media la infla MDG-b.
4. La comparación no es equivalente: no demuestra que el método sea mejor.
5. Numba y 12 hilos dan 686–984 veces más soluciones por segundo, pero el valor apenas cambia.
6. La columna determinista del paper no es óptima en 9 instancias.

## Cifras y fuentes

E1 = `results/e1_simlearn.csv`; E2 = `results/e2_performance.csv`; `_verified` = su recálculo. Agregados
hechos con `ignore/paper_loop/tmp/stats.py`, `extra.py` y `q.py`, que solo leen.

| Cifra | Valor | Fuente |
|---|---|---|
| Gap medio / mediano, alto y bajo | 19,60 / 4,72; 15,86 / 5,13 % | E1, `gap` |
| Gap medio sin MDG-b | 5,14; 4,17 % | E1, `gap`, 30 instancias por nivel |
| Por debajo / empate | 4 / 0; 1 / 1 | E1, `gap` |
| Tabla 1: valores, gaps, fiabilidad, *Gen.* | ver tabla | E1: `paper_det`, `paper_value`, `value`, `gap`, `paper_R`, `R`, `generated` |
| Tabla 1: *Nodes*, *Spare* | 50,6 y 12,5 %; 48,6 y 5,6 % | E1 `nodes` + capacidades y B de `data/` |
| GKD-b_16 y 17, alto | 24,73 y 28,73 %; fiab. 0,87 y 0,76 | E1; `docs/paper_reference.csv` |
| Valor / determinista | paper MDG-b 58 y 68 %, resto 89–95 %; nosotros en MDG-b 93 y 101 % | E1, media de cocientes por grupo |
| f mayor que la determinista | 9 en nivel bajo, 8 en MDG-b; capacidad ≥ B | E1; cuaderno, celda 91 |
| Nodos no estáticos | 46 y 49 %; 39,6 % en GKD-b n = 50 alto | E1 `nodes`, media por instancia |
| Error de la caja blanca, sorteos | ≤ 1,8e-4; ≥ 4,67e8 (GKD-b_48, bajo) | E1 `p_error`, `observations` |
| Verificación | diferencia de R 0,01241 (≤ 0,013); medianas 4,70 y 5,00 % | E1 `_verified`; cuaderno, celda 98 |
| Tabla 2, 686–984, 101–111, 5,8–6,3, 6,8–9,0 | ver tabla | E2 `per_second`, `value` |
| GKD-b_11: f = 136,3; solución en < 0,1 s | 0,0009 s | E2 `f`, `time_best` |
| Décima finalista, configuración más lenta → más rápida | GKD-b_11 133,71 → 124,47; GKD-b_41 152,10 → 154,45; GKD-c_01 8,57 → 8,87 (solo baja en una) | E2 `finalist_values` |
| b = 0,3 en el código de los autores | columna `Beta` | `ignore/repo_autores/test/` |
| f = 142,9; R 0,96 → 0,911 | prueba de 1000 soluciones | cuaderno, celdas 65 y 70 |
| p con c = 500 | 73,1 y 98,7 % | cálculo con la ec. 3.10 y la Tabla 2 del paper |
| Desviación con c = 500 | 71 y 50 | √(k·c) |
| Distancia máxima en GKD-c; capacidades | 23,8; 1–1000 | `data/` |
| Parámetros | b, δ, 50, 20, 100, 1000, 10, 12 | `src/model.py`, `heuristic.py`, `search.py` |
| Tiempos, i3 a 2 GHz | 60 / 180 s | paper, p. 24262 |
| Versiones | NumPy 2.5.5, Numba 0.68.1, 3.14t | `uv.lock`, `.python-version` |

Ec. 4.2 comprobada: el paper (p. 24254) suma δ·d y (1−δ)/2·(p·c + p·c) sin dividir; `edge_scores` en
`src/heuristic.py` divide por la distancia y la capacidad máximas.

## Figuras y tablas

- Tabla 1: E1 por nivel y familia. Tabla 2: E2, cuatro configuraciones por tres instancias.
- Figura 1: `e1_gap.png`, gap por instancia.

## Referencias

Ghorbani et al. (2024): primera página del PDF. Rosenkrantz et al. (2000), Martí et al. (2010), Duarte y
Martí (2007) y Grasas et al. (2017): lista de referencias de ese PDF, nn. 29, 21, 7 y 14.

## Pendiente

- La §11 de `explicacion_paper.md` no recoge la normalización de la ec. 4.2.
- Preguntas para los autores: `docs/preguntas_abiertas.md`.
