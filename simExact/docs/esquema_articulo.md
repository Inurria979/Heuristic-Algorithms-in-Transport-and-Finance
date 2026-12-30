# Guion del artículo: sim-exact para el VRPSD

**Título:** *The Sim-Exact Method for the Vehicle Routing Problem with Stochastic Demands: an Open-Source Replication*

Artículo: `docs/Sim-Exact Vehicle Routing Problem.tex` → `docs/Javier S Jesus I Sim-Exact Vehicle Routing Problem.pdf`. Diciembre de 2026.

## Requisito → dónde se cubre

No hay diapositiva de *Homework*: el encargo es el del usuario (replicar el caso de estudio de las transparencias).

| Requisito | Dónde |
|---|---|
| Replicar el VRPSD con sim-exact siguiendo las transparencias (3 etapas, algoritmo 1) | §2 y §3 |
| Primero simulación rápida y después intensiva | §3 (etapas 1 y 2) y §5, *Why the elite is simulated again* |
| Solver de código abierto (HiGHS) | §4 |
| Comparación con simheurísticas solo metodológica, sin cifras del TOP | §3, tabla 1 y párrafo siguiente |
| Decir por qué 8 de 16 instancias y que las 48 h son un máximo calculado | §1, tercer párrafo |
| SAA citado de los autores, sin comparar tiempos | §1 y §5, *Comparison with the authors* |
| El óptimo solo se garantiza para cada Z(δ) | Resumen, §3 y §6 |
| Decisiones que no vienen en el paper, contadas como nuestras | §2 (recurso) y §4 (paso, élite, regla de plan prometedor, tope de δ, sentido de las rutas) |

## Presupuesto

Resumen 130 palabras · §1 0,35 pág. · §2 0,4 · §3 0,45 con la tabla 1 · §4 0,3 · §5 1,2 con tabla y figura · §6 0,1 · referencias.

## Mensajes clave

1. El solver propone, la simulación juzga y corrige un solo parámetro, δ.
2. La garantía es de cada subproblema determinista, no del problema estocástico.
3. El stock de seguridad ayuda en 14 de 24 casos; depende de lo que cueste la holgura (P-n22-k8 frente a P-n20-k2).
4. La simulación intensiva y el riesgo cambian la elección (A-n32-k5, α = 0,75).
5. Los costes coinciden con los de los autores salvo por el sentido de las rutas y por otro plan en P-n20-k2.
6. El límite es el MILP, no la incertidumbre.

## Cifras y fuentes

| Cifra | Valor | Fuente |
|---|---|---|
| MILP distintos / demostrados / gaps del resto | 66 / 58 / 0,8–4,7 % | `results/milp.csv` (`optimal`, `gap_pct`) |
| Casos con mejora, media de los 24, media de los 14, máximo | 14 de 24, 1,57 %, 2,68 %, 6,15 % | `results/summary.csv`, `improvement_pct` |
| Fiabilidad media: determinista / sim-exact | 64,71 / 86,12 % | `summary.csv`, medias de `det_reliability` y `reliability` |
| Tabla 2, columnas propias | P-n40-k5 con α = 0,25: 7 MILP, 3 sin demostrar, 2206 s (corregido en r2) | `summary.csv` regenerado el 30-12 a las 15:56 |
| Tabla 2, *Authors* y *Diff.* (media −0,11 %; 19 de 24 a menos del 0,5 %; de −2,44 a +1,60) | — | `data/authors_all_solutions_stats.csv`, `method = SE`, `mean cost` |
| Mismo coste planificado que los autores | 21 de 24 | `planned` frente a `deterministic cost` |
| SAA de 50 escenarios: nuestros planes, más baratos | 1,18 / 2,15 / 3,99 % | mismo CSV, `method = SAA`, `Samples = 50`; cuaderno §8 |
| Recurso 2c₀ᵢ: costes máximos explicados | 165 de las 169 filas con fallos con 1 a 3 retornos; las otras 4, con 4 | `docs/notas_paper.md`; cálculo del revisor sobre las 16 instancias, `ignore/paper_loop/tmp/check_recourse_165.py` |
| Hasta 48 h | 16 × 3 × 1 h | cálculo, no medida; `notas_paper.md` |
| z = 10,6 / 0,09 / 0 | cargas 3925/4500, 159/160, 3000/3000 | `milp.csv` con δ = 0 (`max_load`) y Q de los `.vrp`; α = 0,75 |
| P-n22-k8: plan 0,10 % más largo | 589,39 frente a 588,79 | `milp.csv`, δ = 75 y δ = 0 |
| P-n20-k2: 96,9 % lleno, δ > 5 pide un tercer vehículo, +7,5 % | 310/320; 233,75 / 217,42 | demandas del `.vrp`; `milp.csv`, δ = 6 y δ = 0 |
| P-n19-k2: +3,8 % | 220,64 / 212,66 | `milp.csv`, δ = 8 y δ = 0 |
| A-n32-k5, α = 0,75, δ = 8 y 10 | rápida 863,06 y 864,24; intensiva 864,81 y 863,71; CVaR 1086,59 y 934,84 | `elites.csv` y `trace.csv` |
| A-n32-k5, α = 0,25, CVaR | 1052,04 y 964,17; 28 % de días sin fallos | `elites.csv`, δ = 0 y δ = 5 |
| P-n22-k2, α = 0,75 | falla el 53 % / +3,3 % y 5 %; CVaR 276,09 / 279,34 | `elites.csv`, δ = 0 y δ = 16 |
| P-n22-k2, sentido de la ruta | 31,62 (cliente 20) y 24,08 (cliente 6) | 2c₀ᵢ con el `.vrp`; los autores: `p95` 241,935 − coste 217,852 = 24,083 (α = 0,25) |
| Tiempo de solver, reparto | 6653 s, 94 % en dos instancias | `milp.csv`, `seconds` |
| Tiempo de reloj | unos 55 min | 3205 s + 97 s, `notas_paper.md` |
| Evaluaciones de δ | 213 | filas de `trace.csv` |
| Prueba de solvers | 2,3–10,0 % a 60 s; 4–86 s y 1,2 % a 240 s | `notas_paper.md`, tabla |
| Réplicas, paso, élite, límites, hilos | 1000 / 10 000, 5 %, 5, 10 min / 1 h, 6 × 2 | `src/model.py`, `src/simexact.py`, `src/solver.py` |
| Medias de las diapositivas | 2,80 / 3,31 / 3,37 % | diapositiva 15 |
| HiGHS 1.16.1, gap relativo 10⁻⁶ | — | `uv.lock`; `src/solver.py`, `mip_rel_gap` |
| Comprobaciones: 18 casos por enumeración, recurso a mano | 6 instancias × 3 δ | `src/checks.py`; pasan, según el coordinador, tras la corrección del código |

## Tablas y figura

- Tabla 1: comparación metodológica (diapositivas 6, 7 y 9 y README).
- Tabla 2: los 24 casos.
- Figura 1: `results/figures/tradeoff_and_risk.png`.

## Referencias

- Juan et al. (2026), *Mathematics* 14(9):1518: datos del README y de `notas_paper.md` (el PDF del paper no está en `docs/`).
  Los costes de los autores, incluido el SAA, salen del CSV de su repositorio, no de las tablas del paper; la URL va en esta referencia.
- Transparencias de `docs/`.
- Juan et al. (2019), WSC: PDF en `simTOP/docs/`; datos tomados del artículo de simTOP.
- Huangfu y Hall (2018): cita que pide HiGHS en los metadatos de `highspy` instalados en `.venv`.
- Clarke y Wright (1964): como en el artículo de VRP.

## Pendiente

- En P-n20-k2 (α = 0,25 y 0,75) el plan de los autores cuesta 234,59. Nuestros óptimos son 233,75 (capacidad de 149 a 154) y 239,36
  (hasta 148), y ambos aparecen en las filas SAA de los autores. El artículo no atribuye causas: solo dice que su plan es otro.
- La diapositiva 14 dice «< 40 nodos», pero P-n40-k5 tiene 40: el artículo dice «up to 40 nodes».
- El CSV de los autores trae 19 instancias (también A-n80-k10, P-n76-k4 y P-n76-k5); las diapositivas hablan de 16.
