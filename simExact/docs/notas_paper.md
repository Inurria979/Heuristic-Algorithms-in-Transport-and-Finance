# simExact: notas sobre el paper y decisiones

Fuentes: las diapositivas de `docs/` (son imágenes, sin texto extraíble) y la página web del paper, Juan, Uguina, Escoto y
Medina (2026), *Mathematics* 14(9), 1518 (<https://www.mdpi.com/2227-7390/14/9/1518>), leída el 30-12-2026. Las tablas del paper son
imágenes y **no** se han leído; los costes por instancia salen del CSV de su repositorio (`data/authors_all_solutions_stats.csv`).

## Lo que dice el paper

- Modelo: flujo de una mercancía, `0 ≤ f_ij ≤ (Q − δ) x_ij`; no indica restricción sobre el número de vehículos.
- Recurso: volver al depósito, recargar y seguir desde el último cliente. Sin fórmula de coste.
- Algoritmo 1: `δ` crece de `s` en `s` hasta fiabilidad 1 (`δ_UB`); `δ_LB = 0`; mientras `δ_UB − δ_LB > 1`, se resuelve el punto medio, que sustituye a
  `δ_UB` si `E_LB ≤ E_UB` y a `δ_LB` si no. No da el valor de `s`.
- 1000 réplicas por solución y 10 000 para las finales. 10 min por iteración y 1 h en total. Gurobi 11.0, Python 3.13, Threadripper 7970X.
- `D_i` lognormal, `E = d_i`, `Var = α d_i`, `α` ∈ {0,05; 0,25; 0,75}.
- Mejora media sobre la mejor solución determinista conocida: sim-exact 2,80 / 3,31 / 3,37 %; simheurística 2,85 / 3,59 / 3,63 % (diapositiva 15).
  Sin diferencias significativas entre ambas en la mayoría de los casos.
- El SAA se degrada con la varianza y suele agotar la hora.

## Decisiones nuestras

- **[usuario]** Solver de código abierto (HiGHS; OSQP, el de POP, no admite variables enteras). 8 de las 16 instancias: el objetivo es aprender la
  metodología. SAA citado de los autores, no programado. Comparación con las simheurísticas **solo metodológica**. Sin barrido completo de `δ`.
- **[usuario]** Paso `s` = 5 % de `Q` y 5 soluciones élite (propuestos por Claude y aprobados).
- **[código]** Recurso `2 c_0i` por fallo, deducido de los datos publicados (una suma de 1 a 3 retornos explica el coste máximo de 165 de las 169 filas con fallos; las 4 restantes, con 4 retornos).
  Flota libre y distancias sin redondear, coherentes con sus costes en E-n22-k4 y E-n30-k3.
- **[código]** `δ ≤ Q − max d_i`; un óptimo de `Z(δ)` que cabe en menos capacidad se reutiliza; las tres varianzas comparten los MILP; cortes de capacidad y
  solución inicial con ahorros sesgados + 2-opt; sentido de cada ruta fijado por una regla (el cliente extremo de menor índice va primero).
- «Hasta 48 h» para las 16 instancias es un máximo calculado (16 × 3 × 1 h de solver), **no una medida**. Lo medido: 3 205 s de reloj para la
  ejecución principal más 97 s de la previa con las seis instancias pequeñas (`ignore/run.log`), con hasta 6 MILP a la vez, 2 hilos cada uno; 6 653 s de solver en total.
- CVaR95 = media del 5 % de días más caros. En el CSV de los autores el CVaR95 coincide a veces con la media: no se compara.

## Prueba de solvers (δ = 0, una ejecución por caso)

| Solver | E-n30-k3 | A-n32-k5 | P-n40-k5 | A-n38-k5 |
|---|---|---|---|---|
| HiGHS, modelo de las diapositivas, 60 s | 7,5 % | 5,2 % | 2,3 % | 10,0 % |
| HiGHS + cortes, 45 s (las dos últimas, 240 s) | 4 s | 31 s | 86 s | 1,2 % |
| CP-SAT, 6 hilos, 45 s (la última, 240 s) | 4 s | 43 s | 32 s | 1,5 % |
| SCIP + cortes, 45 s | 3 s | 0,6 % | 5,3 % | 5,6 % |

Tiempo hasta demostrar el óptimo, o gap al parar. Hilos distintos según el solver: sirve para elegir, no como ranking.
