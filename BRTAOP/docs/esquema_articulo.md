# Esquema del artículo de BRTAOP (PDF, 3 páginas)

**Título:** *A Biased-Randomised Transformer for the Team Orienteering Problem: Sampling by Probability or by Rank*

Ficheros: `docs/Biased-Randomised Transformer for the Team Orienteering Problem.tex` → `docs/Javier S Jesus I
Biased-Randomised Transformer for the Team Orienteering Problem.pdf`. Figuras: `results/figures/learning_curve.png` y
`results/figures/routes_p5.3.n.png`.

## Requisito → dónde se cubre

No hay enunciado en `docs/`. Hacen de enunciado el alcance (§1) y el §11 de `explicacion_paper.md`, más las notas del
usuario.

| Requisito | Dónde se cubre |
|---|---|
| Solo TOP determinista, sin mochila | §1, segundo párrafo |
| Tres estrategias: greedy, BR-Native, BR-Geo con β = 0,3 y 0,5 | §3 *Decoding*, ec. 2 |
| Red y entrenamiento propios | §3 *Network* y *Training*, §4 *Training* |
| Las tres instancias y la BKS como referencia | §1, §4 (iv), Tabla 1 |
| Desviaciones del paper (§11 completo) | §4 *Departures from the paper*, (i)–(vi); en (v), las tres estrategias omitidas |
| Convenio de β | §4 (vi) |
| Resultado contrario al paper, sin maquillarlo | Abstract, §5 *BR-Native vs. BR-Geo*, §6 |
| β = 0,3 no mejora a la greedy en p5.3.n | §5, Tablas 1 y 2 |
| Diagnóstico hecho después de ver los resultados; causa sin comprobar | §5 *Why BR-Geo fails* («After seeing these results», «Our hypothesis, which we have not tested») |
| Tres instancias y un entrenamiento: no se generaliza | Abstract, §6 |
| Límite de 100 épocas por coste; parada sola en la 51; red de la 41 | §4 *Training*, §5 *Training* |

## Presupuesto

Abstract 120–135 palabras; §1 0,35 pág.; §2 0,3; §3 0,5; §4 0,5; §5 1 pág. con dos tablas y una figura doble; §6 0,15.

## Mensajes clave

1. La red ordena los movimientos; la aleatorización sesgada la convierte en un generador de soluciones.
2. BR-Native conserva la confianza de la red; BR-Geo, solo el orden.
3. El orden del paper se invierte: 2,82 % frente a 5,67 y 7,06 %.
4. Casi toda la diferencia sale de p5.3.n; p2.3.k no distingue los métodos.
5. Hipótesis sin probar: los desvíos por rango se acumulan en rutas largas y ajustadas.
6. Tres instancias y un entrenamiento no permiten generalizar.

## Cifras y fuentes

`runs` = `results/test_runs.csv`; `summary` = `results/test_summary.csv`; `log` = `results/training_log.csv`; cuaderno =
`src/brtaop.ipynb` (salidas guardadas, celdas contadas desde 0). «Cálculo» = `ignore/paper_loop/tmp/stats.py`, que solo lee.

| Cifra | Valor | Fuente |
|---|---|---|
| Tabla 1: premio medio, mejor, gap y media de gaps | ver tabla | `summary`: `mean_prize`, `best_prize`, `gap`, filas `all` |
| Tabla 1: PJS y PJS+LS | 200/380/645 y 200/380/745 | `data/top_reference.csv` |
| Mejor de 21 valores del parámetro (PJS) | 21 α | artículo de `TOP/docs`, leyenda de su Tabla 1 |
| Tabla 1: fila *Paper* | 4,51 / 3,23 / 1,65 % | paper, Tabla 2, p. 13 |
| n, Dmax, BKS | 19/31/64; 15/20/23,3; 200/380/755 | `data/*.txt`, `data/bks_chao.csv` |
| Origen de las BKS | Dang et al. (2013) | artículo de `TOP/docs`, §1 |
| Nodos alcanzables al empezar | 12 de 19, 25 de 31, 64 de 64 | cálculo sobre `data/*.txt` |
| p2.3.k: los 12 alcanzables suman 200 | todas las soluciones visitan 12 nodos y valen 200 | `runs`: `visited`, `prize`; cálculo |
| BKS alcanzada en p3.3.j | 2, 1 y 0 de 10 | `runs`: `prize` |
| p5.3.n: peor native 700, mejor geo 680, geo 0,3 siempre 615 | — | `summary`: `worst_prize`, `best_prize`; `runs` |
| Tabla 2 completa | ver tabla | cuaderno, celda 42 |
| 48 y 67 %; 15,5 % | 100 − 51,72; 100 − 33,26; 100 − 84,46 | cuaderno, celda 42 |
| Unos 28 movimientos por solución | 25 nodos + 3 cierres | cuaderno, celdas 42 y 43 |
| Pasos con p > 0,9 | 73, 65 y 61 % | `summary`: `greedy_confident_steps_pct` |
| Épocas, horas | 51; 6,8 h | `log`: filas y suma de `seconds` |
| Premio de validación | 7,96 (ép. 1), 8,51 (ép. 4), 8,68 (ép. 41) | `log`: `valid_prize` |
| GPU T4 de Colab, PyTorch preinstalado | — | `README.md`, *Usage* |
| Pesos de la red | 726 272 | cuaderno, celda 7 |
| Tiempos | 0,02–0,05 s; 0,07–0,23 s; 3,3–5,1 veces | `summary`: `seconds` y cocientes |
| Temperatura en el paper; valores de β probados | 1,60 %; 0,2, 0,5 y 0,7 | paper, Tabla 2, p. 13, y p. 11 |
| Tiempo del paper | 0,08 s, RTX 4060 | paper, pp. 10 y 13 |
| Paper por instancias: geo 6, native 2 (P12 y P13), 8 empates | — | cálculo sobre la Tabla 2 del paper |
| «Resultados similares con otros β» | — | paper, p. 12 |
| p > 0,9 y native ≈ greedy | — | paper, p. 16 |
| Ec. 7 y texto sobre β | — | paper, p. 7 |
| Mapas de entrenamiento, 2700 × 256, 110 000, tasa en dos fases | — | Guerrero et al. (2025), pp. 6, 10 y 11 |
| 128, 3 capas, 8 cabezas, 512, C = 10, 1e-4, 0,8 | — | `src/model.py`, `src/train.py`; Kool et al., arXiv:1803.08475v3, pp. 3–6 |
| 9975 mapas, norma 1, 5 %, paciencia 10, semillas, R = 512 | — | `src/train.py`, `src/evaluate.py`, `src/decoding.py` |
| P(2) ≈ 21 y 25 % | β(1 − β) | ec. 2 |
| Python 3.14, PyTorch 2.16 | — | `.python-version`, `uv.lock` |
| Ryzen 5 5500U, 4 hilos | «Family 23 Model 104», 4 threads | `summary`: `device`; equipo confirmado por el orquestador |

## Figuras y tablas

- Tabla 1: premio y gap por instancia y estrategia, con PJS y la media del paper.
- Tabla 2: diagnóstico de las trayectorias de p5.3.n.
- Figura 1: curva de aprendizaje y mejor solución de p5.3.n.

## Referencias

| Entrada | Dónde se ha comprobado |
|---|---|
| Juan et al. (2026) | `docs/information-17-00504-v2.pdf`, p. 1; número 5 por el DOI (info17050504) |
| Guerrero et al. (2025) | PDF de `DTOP/docs`, p. 1; número 14 por el DOI (math13142313) |
| Kool et al. (2019) | referencia 23 del paper y arXiv:1803.08475 (no está en el repositorio) |
| Chao et al. (1996), Panadero et al. (2021), Dang et al. (2013) | bibliografía del artículo de `TOP/docs`; el número de Dang et al., 229(2), en Crossref |

Son seis, una más de lo habitual: Dang et al. es la fuente de las BKS y Panadero et al., la de la heurística con la que se compara.

## Pendiente


- Prosa de unas 2150 palabras, por encima de 1950, pero en el rango de los artículos recientes (2015–2369) y dentro de 3 páginas.
- Dudas para los autores en `docs/preguntas_abiertas.md`.
