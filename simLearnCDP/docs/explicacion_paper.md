# simLearnCDP — explicación del paper y especificación para implementarlo

Plan cerrado con el usuario el 28-12-2026.

Etiquetas: **[paper p. X]** (página impresa; página del PDF = impresa − 24246), **[código autores]**
(`ignore/repo_autores/`), **[deducción]**, **[usuario]**, **[usuario, desviación]**.

## 1. Fuentes

- Ghorbani, Gomez, Panadero y Juan (2024), *A sim-learnheuristic algorithm for solving a capacitated
  dispersion problem under stochastic and non-static conditions*, AIMS Mathematics 9(9), 24247–24270:
  `docs/math-09-09-1180.pdf`.
- Código de los autores: `ignore/repo_autores/` (no se sube; procedencia en `docs/scratchpad.md`). Solo
  sirve para aclarar lo que el paper calla: tiene errores (§10) y no hay que copiarlo.
- En `docs/` no hay enunciado de la práctica. Alcance fijado por el usuario: §8.

## 2. El problema en dos minutos

Hay que elegir qué instalaciones abrir para que estén **lo más separadas posible** (maximizar la distancia
mínima entre dos elegidas) y que entre todas reúnan una capacidad de al menos B. La dificultad es que la
capacidad real no se conoce al decidir:

- **nodos pares, estocásticos**: su capacidad es una log-normal de media `c`;
- **nodos impares, no estáticos**: dan toda su capacidad o nada, según una probabilidad oculta.

Ejemplo: con B = 1000, {A (600), B (500)} a distancia 10 cumple sobre el papel, pero si A falla el 20 % de
los días su valor es 10 × 0,8 = 8. Añadir C (500) a distancia 9 permite que falle uno cualquiera de los
tres: vale casi 9. Compensa perder algo de distancia para ganar fiabilidad.

## 3. La idea del método

Tres piezas en un bucle:

- **Metaheurística: propone.** Construye soluciones con aleatorización sesgada (BR) y las mejora.
- **Simulación: examina.** Sortea capacidades muchas veces y mide la fiabilidad (proporción de veces que se llega a B).
- **Aprendizaje: afina.** La **caja negra** es el «mundo»: sortea si un nodo impar funciona, con unas β que
  el algoritmo no conoce. La **caja blanca** es una regresión logística que estima esa probabilidad a partir
  de los sorteos vistos, y con ella se puntúan los nodos al construir. La blanca decide; la negra examina.

La simulación guía la búsqueda en dos sentidos: elige qué soluciones se guardan y da los datos con los que
se aprende.

## 4. Modelo formal

| Símbolo | Significado |
|---|---|
| `n`, `V` | número y conjunto de nodos |
| `c_i`, `d_ij` | capacidad media y distancia |
| `B` | capacidad mínima exigida |
| `S` | nodos elegidos |
| `f(S)` | distancia mínima entre dos nodos de `S` |
| `sd_i`, `od_i` | demanda estacional e interrupción operativa del nodo, 0/1 (1 = favorable) [paper p. 24253] |
| `p_i` | probabilidad verdadera de que funcione un nodo impar (caja negra) |
| `p̂_i` | la que estima la caja blanca |

- Determinista [paper p. 24251, ec. 3.1–3.3]: $\max \min_{i<j \in S} d_{ij}$ sujeto a $\sum_{i\in S} c_i \ge B$.
- Fiabilidad [paper p. 24252, ec. 3.5, y p. 24260]: $R(S) = P(\sum_{i \in S} C_i \ge B)$.
- Caja negra [paper p. 24252, ec. 3.10]:
  $p_i = 1 / (1 + e^{-(\beta_0 + \beta_1 c_i + \beta_2 sd_i + \beta_3 od_i)})$; la capacidad es $c_i$ con probabilidad $p_i$ y 0 si no.
- Tipos [paper p. 24261]: impar = no estático, par = estocástico. Se usa el **índice desde 0**, como en el
  [código autores] (`setCapType`).
- Valor de una solución: $f(S) \cdot R(S)$ [código autores, `simulation_1`; coherente con las tablas 3–4]. El paper no escribe la fórmula.

## 5. Algoritmo

### 5a. El del paper

1. Sustituir lo aleatorio por su valor esperado [p. 24260].
2. Mientras quede tiempo [Fig. 4, p. 24260]:
   1. Construir [pp. 24253–24255, Fig. 2]: arista inicial con sorteo geométrico sobre la lista de aristas de
      mayor a menor (en el caso no estático, con la ec. 4.2); después, añadir nodos por sorteo geométrico
      sobre la lista ordenada por la ec. 4.3, hasta que S sea factible.
   2. Mejorar [pp. 24255–24257, Fig. 3]: quitar el nodo más antiguo, añadir el de máxima distancia mínima a
      S, guardar si mejora f y parar tras `MaxIt` iteraciones sin mejora.
   3. Componente de aprendizaje.
   4. Si es prometedora, simulación corta y actualización de la lista de mejores.
3. Simulación larga de las élite, fiabilidad y devolver la mejor.

**No especifica:** parámetro de la geométrica, δ, `MaxIt`, qué es «prometedora», tamaño de la lista élite,
cómo se generan `sd` y `od`, qué margen de fiabilidad se exige al construir, cuándo se reajusta la regresión
ni qué hacer si el cambio de nodo deja S por debajo de B.

### 5b. Nuestra versión

```mermaid
flowchart TD
    A[Leer instancia, fijar sd y od, blanca con p = 0.5] --> G[Greedy + mejora + 100 sim. rápidas]
    G --> T{¿Queda tiempo?}
    subgraph HILO [12 hilos a la vez, 60 s o 180 s]
        T -- Sí --> B1[Tomar la siguiente beta: 0.2 ... 0.7]
        B1 --> C[Construir con BR usando c · p estimada]
        C --> M[Mejorar: sale el más antiguo, entra el más alejado]
        M --> P{¿f mayor que el peor valor de la élite?}
        P -- No --> T
        P -- Sí --> F[100 simulaciones rápidas]
        F --> E[Actualizar élite: 10 mejores por f · R]
        F --> W[Sumar datos y reajustar la regresión]
        E --> T
        W --> T
    end
    X[(Compartido: caja blanca + élite)]
    E -.-> X
    W -.-> X
    X -. p estimada .-> C
    T -- No --> L[1000 simulaciones nuevas a las 10 élite]
    L --> R[Devolver la de mayor f · R]
```

**Principal**

```
RESOLVER(instancia, nivel, semilla):
    p_real ← caja negra con las β del nivel          # solo la ven los simuladores
    COMPARTIDO: intentos[n] = 0, aciertos[n] = 0, p̂[impares] = 0.5, p̂[pares] = 1, élite = ∅
    greedy ← MEJORAR(CONSTRUIR(beta = ninguna)); EXAMINAR(greedy)
    lanzar 12 hilos con TRABAJADOR y el mismo límite de tiempo; esperar
    para cada S en élite: R ← SIMULAR(S, 1000, sorteos nuevos); valor ← f(S)·R
    devolver la de mayor valor

TRABAJADOR(h):
    mientras tiempo < límite:
        beta ← siguiente de [0.2, …, 0.7] en rotación;  δ ← U(0.6, 0.9)
        p̂_local ← copia de p̂ compartida
        S ← MEJORAR(CONSTRUIR(beta, δ, p̂_local));  soluciones_h += 1
        si élite no está llena o f(S) > peor valor de la élite: EXAMINAR(S)

EXAMINAR(S):
    R, intentos_S, aciertos_S ← SIMULAR(S, 100)
    con cerrojo: sumar los contadores; p̂ ← AJUSTAR(); insertar S en la élite si no está repetida y
                 su f·R entra entre las 10 mejores
```

**Bloques**

```
CONSTRUIR(beta, δ, p̂):
    puntuar aristas: δ·d_ij/max d + (1−δ)/2·(p̂_i c_i + p̂_j c_j)/max c       # ec. 4.2, normalizada como la 4.3
    S ← extremos de la arista en la posición GEOMETRICA(beta) (greedy: la primera)
    mientras no FIABLE(S):
        para cada candidato i: nota = δ·dmin_i/max dmin + (1−δ)·c_i·p̂_i/max c_candidatos   # ec. 4.3
        añadir el candidato en la posición GEOMETRICA(beta); actualizar dmin
MEJORAR(S):
    mejor ← S; k ← 0
    mientras k < 50:
        k += 1; quitar el nodo más antiguo u de S
        añadir el nodo (≠ u) con mayor distancia mínima a S; repetir mientras no FIABLE(S)
        si f(S) > f(mejor): mejor ← S; k ← 0         # si no mejora, se sigue desde S
FIABLE(S):   20 simulaciones y ningún fallo (parar en el primero)
SIMULAR(S, R): R veces, sumar log-normal (pares) y 0 ó c con p_real (impares); fiabilidad = llegan a B / R;
               contar además intentos y aciertos de cada nodo impar
GEOMETRICA(beta): floor(ln U / ln(1−beta)) mod tamaño, con U en (0, 1]
AJUSTAR(): regresión logística binomial con aciertos/intentos por nodo y variables 1, c/1000, sd, od
```

- Desempates: menor índice de nodo (o de arista `(i, j)`, i < j).
- Si se acaban los candidatos sin ser fiable, se devuelve S tal cual.
- En MEJORAR, `u` sigue excluido durante esa iteración y vuelve a ser candidato en la siguiente.
- Los datos de FIABLE también se suman a los contadores al llamar a EXAMINAR [código autores: se guardan todos los sorteos].
- Sorteos: un generador por hilo, derivado con `SeedSequence.spawn`; otro distinto para la simulación larga.

**Por qué compartir la caja blanca** [usuario]: todos los hilos aprenden de los datos de los demás y salen
antes de la fase inicial con p̂ = 0,5. Como `c`, `sd` y `od` son fijos por nodo, basta con guardar
`intentos` y `aciertos` por nodo: el ajuste tiene como mucho n/2 filas y da lo mismo que con todas las filas.

## 6. Parámetros

| Parámetro | Valor | Fuente |
|---|---|---|
| β caja negra, nivel alto | −1,5; 0,005; 2,0; 1,0 | paper p. 24261, Tabla 2 |
| β caja negra, nivel bajo | −0,7; 0,010; 0,8; 1,0 | paper p. 24261, Tabla 2 |
| Log-normal | media `c`, **varianza** 10·c (alto) y 5·c (bajo) | valores: Tabla 2, que los llama σ; significado: código autores, `random_value` |
| Tiempo | 60 s (n < 500), 180 s (n = 500) | paper p. 24262 |
| Simulaciones corta / larga | 100 / 1000 | paper p. 24261 |
| betas de la geométrica | 0,2 a 0,7 de 0,1 en 0,1, más una greedy | usuario (el paper no lo da; código autores: 0,3) |
| Finalistas | 10 | usuario |
| Hilos | 12, los que expone el equipo | usuario (paralelizar al máximo) |
| δ | U(0,6, 0,9) en cada construcción | código autores, `constructBRSol_capacity`; aceptado por el usuario |
| `MaxIt` | 50 | código autores, `run.txt`; aceptado por el usuario |
| Test FIABLE | 20 simulaciones sin fallos | código autores (δ = 0,9 y 20 réplicas equivalen a 20/20); aceptado por el usuario |
| p̂ inicial | 0,5 | código autores |
| `sd`, `od` | Bernoulli(0,5) por nodo, fijas por instancia con semilla | propuesta aceptada por el usuario |

Log-normal con media m y varianza v: $\sigma^2 = \ln(1 + v/m^2)$, $\mu = \ln m - \sigma^2/2$.

## 7. Datos

40 instancias `b02` en `data/`: GKD-b 11–20 (n = 50) y 41–50 (n = 150), GKD-c 01–10 y MDG-b 01–10
(n = 500). Formato: `n`; `B`; `n` capacidades; matriz n × n, con tabuladores y líneas en blanco entre bloques.
Las capacidades van de 1 a 1000 y B es el 20 % de su suma. En MDG-b hay pares con distancia 0.

## 8. Experimentos [usuario]

**E1. Nuestro sim-learn frente al suyo.** Las 40 instancias, niveles alto y bajo, una ejecución de cada una.
Se compara nuestro valor final con su columna *MSBR-Sim-ML (d)*: gap = 100 · (nuestro − suyo) / suyo.
Guardar por ejecución: f, R, valor, nodos, semilla, soluciones generadas, soluciones simuladas, instante de la
mejor, β estimadas y error máximo de p̂. Tiempo: 80 min por nivel, 160 min en total, con las instancias de una en una.

**E2. Rendimiento** [usuario]. Es la aportación principal: con el mismo tiempo de reloj, generar muchas más
soluciones gracias a Numba y a los hilos. Mismo algoritmo y límite de tiempo en cuatro configuraciones:

| | 1 hilo | 12 hilos |
|---|---|---|
| Python puro | base | efecto de los hilos |
| Numba | efecto de Numba | los dos juntos (la de E1) |

Se comparan las soluciones generadas y el valor final. Tres instancias (GKD-b_11, GKD-b_41,
GKD-c_01), nivel alto: 20 min.

La base es nuestro Python puro con 1 hilo: el método del paper sin acelerar. **No se ejecuta el código de los
autores** [usuario]. Por tanto, en el artículo se dice «N veces más soluciones que la misma implementación en
Python puro con un hilo», no «N veces más que los autores»: el paper no da su número de soluciones.

**Cifras de referencia** [paper pp. 24265–24266, Tablas 3 y 4]. Extraídas del PDF; las medias coinciden con las impresas.

| Instancia | Determinista | (d) alto | Fiab. alto | (d) bajo | Fiab. bajo |
|---|---|---|---|---|---|
| GKD-b_11 | 147.2 | 143.4 | 0.99 | 137.3 | 1.00 |
| GKD-b_12 | 178.1 | 166.8 | 0.99 | 166.1 | 1.00 |
| GKD-b_13 | 96.1 | 89.2 | 0.97 | 92.2 | 1.00 |
| GKD-b_14 | 84.6 | 79.6 | 0.99 | 81.2 | 1.00 |
| GKD-b_15 | 154.9 | 143.7 | 0.98 | 148.7 | 0.99 |
| GKD-b_16 | 77.7 | 60.8 | 0.87 | 71.3 | 0.94 |
| GKD-b_17 | 41.8 | 26.9 | 0.76 | 34.6 | 1.00 |
| GKD-b_18 | 108.5 | 96.7 | 0.99 | 103.7 | 0.99 |
| GKD-b_19 | 119.1 | 110.6 | 0.99 | 111.6 | 1.00 |
| GKD-b_20 | 115.3 | 104.9 | 0.97 | 111.8 | 1.00 |
| GKD-b_41 | 163.9 | 152.8 | 1.00 | 154.4 | 0.99 |
| GKD-b_42 | 84.0 | 79.9 | 1.00 | 79.0 | 1.00 |
| GKD-b_43 | 62.5 | 54.7 | 1.00 | 58.5 | 0.99 |
| GKD-b_44 | 100.6 | 95.9 | 1.00 | 95.6 | 0.99 |
| GKD-b_45 | 104.4 | 94.4 | 0.95 | 101.5 | 0.98 |
| GKD-b_46 | 123.3 | 115.7 | 1.00 | 115.4 | 1.00 |
| GKD-b_47 | 162.8 | 153.8 | 1.00 | 157.0 | 0.99 |
| GKD-b_48 | 99.8 | 93.1 | 1.00 | 93.6 | 1.00 |
| GKD-b_49 | 166.3 | 152.1 | 0.94 | 163.4 | 1.00 |
| GKD-b_50 | 110.1 | 98.8 | 0.94 | 106.5 | 1.00 |
| MDG-b_01 | 52.0 | 23.1 | 0.97 | 39.4 | 0.95 |
| MDG-b_02 | 43.6 | 26.4 | 1.00 | 26.2 | 0.98 |
| MDG-b_03 | 43.6 | 29.7 | 0.99 | 31.9 | 1.00 |
| MDG-b_04 | 44.5 | 21.4 | 0.63 | 24.9 | 1.00 |
| MDG-b_05 | 46.5 | 26.5 | 1.00 | 32.6 | 1.00 |
| MDG-b_06 | 45.3 | 30.3 | 0.99 | 27.4 | 0.99 |
| MDG-b_07 | 42.6 | 24.5 | 1.00 | 28.0 | 0.99 |
| MDG-b_08 | 48.0 | 33.6 | 0.93 | 40.3 | 1.00 |
| MDG-b_09 | 49.4 | 26.5 | 1.00 | 29.5 | 0.99 |
| MDG-b_10 | 50.9 | 27.1 | 0.98 | 38.9 | 0.98 |
| GKD-c_01 | 9.1 | 8.6 | 1.00 | 8.8 | 0.99 |
| GKD-c_02 | 9.3 | 8.3 | 0.97 | 9.0 | 1.00 |
| GKD-c_03 | 9.2 | 8.3 | 0.99 | 8.5 | 0.97 |
| GKD-c_04 | 9.0 | 8.4 | 0.98 | 8.7 | 0.99 |
| GKD-c_05 | 9.0 | 8.5 | 1.00 | 8.6 | 0.99 |
| GKD-c_06 | 9.0 | 8.5 | 0.99 | 8.6 | 1.00 |
| GKD-c_07 | 9.1 | 8.6 | 0.99 | 8.4 | 0.99 |
| GKD-c_08 | 9.3 | 8.9 | 1.00 | 8.8 | 1.00 |
| GKD-c_09 | 9.0 | 8.7 | 0.99 | 8.7 | 1.00 |
| GKD-c_10 | 9.1 | 8.7 | 1.00 | 8.7 | 1.00 |
| **Media** | 71,5 | 61,7 | 0,97 | 64,7 | 0,99 |

**Límites de la comparación** (decirlos en el artículo): no conocemos sus `sd` y `od`, así que los mundos no son
idénticos; su equipo es otro (i3 a 2 GHz); y nosotros usamos 12 hilos durante el mismo tiempo de reloj, es decir,
más cálculo (en una prueba en este equipo, 12 hilos rindieron como 6; no como 12).

## 9. Guía de implementación

- **Python 3.14 free-threaded** (`3.14t` en `.python-version`), con uv, numpy, numba, pandas y matplotlib. No 3.15:
  el 28-12-2026 Numba 0.68.1 no tenía paquete precompilado para `3.15t` en Windows.
- **Hilos, no procesos**: la caja blanca y la élite se comparten en memoria. Comprobar al arrancar que
  `sys._is_gil_enabled()` es `False`: una librería incompatible puede reactivar el GIL.
- Reparto en cinco módulos (`src/model.py`, `src/heuristic.py`, `src/search.py`, `src/experiments.py`, `src/checks.py`) y notebook aparte (`src/simlearncdp.ipynb`).
- Núcleos con `@njit(nogil=True, cache=True)`; los 12 hilos son `threading` de Python y el cerrojo se toma solo
  para leer o actualizar lo compartido. Así el mismo código, sin compilar, sirve para E2: sin GIL, los hilos de Python puro también corren a la vez.
- Compilar todo **antes** de poner en marcha el reloj.
- Reloj: tiempo real (`time.perf_counter`), comprobado en cada solución.
- Arista inicial: sortear primero la posición k y usar `np.partition`; ordenar 124 750 aristas cada vez es caro.
- Mantener `dmin` incremental al añadir; al quitar un nodo, recalcular solo los candidatos que lo tenían como más cercano.
- AJUSTAR: Newton con una regularización muy pequeña (1e-6), por si un nodo tiene todo aciertos.
- Reproducibilidad: con límite de tiempo e hilos compartiendo datos, dos ejecuciones no serán idénticas. Para
  pruebas, incluir un modo de un hilo y número fijo de soluciones, que sí debe serlo.

**Comprobaciones**

1. Media y varianza de la log-normal con 10⁶ sorteos.
2. `p_real` frente a la Fig. 5 (p. 24262): nivel alto, c = 10: 0,19 en (0,0) y 0,82 en (1,1); nivel bajo, c = 100: 0,57 y 0,89.
3. f(S) y R recalculados de forma independiente para cada solución final.
4. β estimadas cercanas a las reales. En una prueba previa, con 22 000–360 000 filas, el error máximo de p̂ fue 0,04.
5. Con y sin Numba, misma solución con la misma semilla y número fijo de soluciones.

## 10. Dudas y cosas que chirrían del paper

- La figura 5 intercambia las etiquetas: el coeficiente 2,0 aparece sobre *operational disruption*, no sobre
  *seasonal demand* como en la ec. 3.10. Seguimos la ecuación y la Tabla 2.
- La Tabla 2 llama σ a lo que en el código es un factor de varianza.
- La Fig. 3 vuelve a «añadir nodo» sin quitar otro; el texto (p. 24256) quita uno en cada iteración. Seguimos el texto.
- Las tablas llaman (c) a la determinista y (a) a MSBR-Sim; el texto (p. 24262) dice lo contrario para (a), (b) y (c).
- Código de los autores: la caja blanca copia un único coeficiente a las tres variables y se entrena con la
  capacidad en vez de con 0/1; el bucle estocástico acepta como mucho una mejora; `sd` y `od` se sortean de nuevo
  con cada solución. No se reproducen.

## 11. Decisiones y desviaciones del paper

| Qué hace el paper | Qué hacemos | Quién | Por qué | Consecuencia |
|---|---|---|---|---|
| 60/180 s, sin mencionar paralelismo (p. 24262) | Mismo tiempo de reloj con 12 hilos | usuario, desviación | Paralelizar al máximo | Unas 6 veces más cálculo que con un hilo: ventaja nuestra |
| Compara determinista, sim, ML y sim-ML (p. 24261) | Solo sim-ML | usuario, desviación | Comparar mejor con mejor | No se mide cuánto aporta el aprendizaje |
| «Hasta que S sea factible» (p. 24254) | Hasta pasar 20 simulaciones sin fallos | usuario, desviación | Con el valor esperado justo se fallaría a menudo; es lo que hace su código | Más nodos, más fiabilidad, algo menos de distancia |

No especificado en el paper y decidido aquí: «prometedora» = f(S) mayor que el peor valor f·R de la élite. Como
R ≤ 1, no se descarta ninguna solución que pudiera entrar. Aceptado por el usuario.

**Nuestras mejoras** [usuario] (para el artículo y la presentación):

1. Rendimiento, la principal: Numba e hilos sin GIL, para generar más soluciones en el mismo tiempo (se mide en E2).
2. Varias betas en el BR (0,2 a 0,7) en vez de una fija.
3. Caja blanca compartida entre los hilos: consecuencia de paralelizar; cada hilo aprende de todos.

E2 mide la 1. Las mejoras 2 y 3 no tienen experimento propio: se describen, pero no se puede afirmar cuánto
aportan por separado. Guardar en E1 qué beta produjo cada finalista, para informar de cuáles ganan.

**Trabajo futuro:** repetir E1 sin aprender (p̂ igual para todos) y con una determinista con margen (B aumentada).
