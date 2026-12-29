# BRTAOP — explicación del paper y especificación para implementarlo

> Nota interna (v3, 28-12-2026). Estado: **lista para implementar**. Solo queda fijar el máximo de épocas, que decide el usuario tras la prueba de velocidad (F7).
>
> Etiquetas de fuente:
> - **[paper p. X]**: Juan et al. (2026), página impresa (coincide con la del PDF).
> - **[G p. X]**: Guerrero et al. (2025), de donde el paper toma la red y el entrenamiento.
> - **[deducción]**: lo deduzco de los documentos.
> - **[usuario]**: decidido por el usuario. **[usuario, desviación]**: además se aparta del paper.
> - **[propuesta]**: detalle fijado por el lector y comunicado o visible aquí; el usuario puede cambiarlo.

## 1. Fuentes

| Documento | Páginas relevantes |
|---|---|
| `BRTAOP/docs/information-17-00504-v2.pdf`: Juan, Guerrero, Escoto, Panadero, Garcia-Sanchez y Resende (2026), *On the Use of Biased-Randomized Transformers as Data-Driven Heuristics for Agile Optimization*, Information 17, 504 | §4 método (p. 7), §5.1 TOP (pp. 7–9), §6 y §6.1 experimentos (pp. 10–11), §7.1 resultados (pp. 12–14), §7.3 (pp. 15–16) |
| `DTOP/docs/Guerrero 2025 - Using Transformers and RL for the TOP Under Dynamic Conditions.pdf`: Mathematics 13, 2313 | §4 instancias (pp. 5–6), §5.1 red (pp. 6–10), §5.2 entrenamiento (pp. 10–11), §5.3 tasa de aprendizaje (p. 11), §6.1 determinista (p. 12) |
| Kool, van Hoof y Welling (2019), *Attention, Learn to Solve Routing Problems!*, ICLR, arXiv 1803.08475v3 (no está en el repo) — etiqueta **[K p. X]**, página del PDF | red (pp. 3–4 y 13), entrenamiento (p. 6), número de capas (p. 15) |

**Enunciado:** no hay ninguno en `BRTAOP/docs/`.

**Alcance [usuario]:** entrenar un transformer para el TOP determinista y comparar tres formas de construir la solución con él: greedy, BR-Native y BR-Geo con β = 0,3 y β = 0,5. Solo condiciones deterministas; quedan fuera los casos dinámico y estocástico y la mochila (2KP).

`DTOP/` no tiene código: la red y el entrenamiento se programan desde cero a partir de lo que describe el paper.

## 2. El problema en dos minutos

Hay *m* vehículos y *n* nodos, cada uno con un premio. Cada vehículo sale del depósito inicial, visita algunos nodos y acaba en el depósito final sin recorrer más de Dmax. Cada nodo se visita como mucho una vez. Se maximiza el premio total.

Es difícil porque hay que decidir a la vez **qué** nodos se visitan, **qué vehículo** va a cada uno y **en qué orden**.

Ejemplo: con un vehículo, Dmax = 2 y dos nodos de premio 0,9 y 0,5 en direcciones opuestas, a distancia 0,8 del depósito, ir y volver a uno cuesta 1,6. No caben los dos, y se elige el de 0,9.

## 3. La idea del método (del paper)

Una heurística clásica ordena los candidatos con una regla escrita a mano (por ejemplo, los ahorros). Aquí los ordena una red ya entrenada: en cada paso da una probabilidad a cada nodo factible.

- **Greedy**: se coge siempre el más probable. Da una sola solución.
- **BR-Native**: se sortea con las probabilidades de la red.
- **BR-Geo**: se ordenan los candidatos por probabilidad y se sortea **la posición** con una geométrica. Se usa el orden de la red, pero no cuánto confía en él.

En los dos métodos aleatorios se construyen R soluciones en paralelo y se guarda la mejor.

**Por qué BR-Geo ayuda en el TOP** [paper p. 16]: la red suele dar p > 0,9 a un solo nodo, así que BR-Native casi repite la solución greedy. BR-Geo recupera la exploración.

**Qué realimenta a qué:** nada. Las R construcciones son independientes, no hay búsqueda local y la red no cambia durante la inferencia. El aprendizaje ocurre solo en el entrenamiento, que es previo.

### Embeddings, atención y RL

- **Embedding:** cada nodo entra como (x, y, r) y se multiplica por una matriz aprendida $W_n$ para obtener un vector de d_k números. Depósitos y vehículos usan $W_f$ y $W_v$ [G p. 7].
- **Atención:** de cada embedding salen tres vectores con matrices aprendidas: Q (qué busco), K (qué ofrezco) y V (qué información entrego). $\text{Atención} = \text{softmax}(QK^\top/\sqrt{d_k} + M_t)\,V$ [G p. 8]. $M_t$ vale −∞ para lo ya visitado, que queda con peso 0.
- **Encoder:** todos los elementos se miran entre sí; el vector de cada nodo pasa a describir también su entorno.
- **Decoder:** la consulta es el estado actual (nodo, distancia restante, depósitos). Una puntuación de tipo atención sobre los nodos factibles da la probabilidad de cada uno [G p. 9].
- **RL:** ajusta todas las matrices. Si una ruta supera al baseline, sube la probabilidad de sus decisiones; si no, baja.

## 4. Modelo formal

| Símbolo | Significado |
|---|---|
| n, m | número de nodos con premio y de vehículos |
| o, d | depósito inicial y final |
| (x_i, y_i), r_i | coordenadas y premio del nodo i |
| d_ij | distancia euclídea |
| Dmax | distancia máxima por vehículo, igual para todos |
| F_t | acciones factibles en el paso t |
| R | número de trayectorias por instancia |
| β | parámetro de la geométrica |

Objetivo: $\max \sum_{k}\sum_{i} r_i\,y_{ik}$, donde $y_{ik}=1$ si el vehículo k visita el nodo i. Restricciones [paper pp. 8–9, ec. 9–16]: cada nodo como mucho una vez, rutas continuas de o a d, longitud ≤ Dmax y sin subciclos.

## 5. Algoritmo

### 5a. El del paper

**Entrenamiento** [paper p. 9; G pp. 6–11]
1. Generar instancias aleatorias (§7).
2. Construir soluciones sorteando con las probabilidades de la red.
3. Actualizar los pesos con REINFORCE: $\nabla L = -\,\mathbb{E}\left[(R(\pi)-b(s))\,\nabla\log p_\theta(\pi|s)\right]$ (escrito como pérdida que se minimiza).
4. Tras cada época, evaluar en un conjunto aparte y guardar el modelo si mejora de forma significativa (test t bilateral, 0,05) [G p. 10].

El §3 del paper describe además un entrenamiento supervisado con soluciones de heurísticas BR. **No es el que usa para el TOP**, que se entrena con REINFORCE [paper p. 9].

**Red** [G pp. 7–9], en su variante determinista (sin módulo de predicción de costes)
1. Entrada: nodos (x, y, r), depósitos (x, y) y vehículos (x_o, y_o, x_d, y_d, Dmax), proyectados a dimensión d_k.
2. Encoder transformer, una vez por instancia.
3. En cada paso: atención con máscara de visitados y vehículos terminados; contexto con el nodo actual, la distancia restante, los depósitos y la media global; atención al contexto del paso anterior.
4. Máscara de factibilidad y probabilidad para cada acción factible.

**Inferencia** [paper pp. 7, 9 y 11]
1. Para cada una de las R = 512 trayectorias, repetir hasta que terminen todos los vehículos: calcular probabilidades, elegir acción según la estrategia y actualizar el estado.
2. Una de las trayectorias es siempre greedy.
3. Devolver la de mayor premio.

**No especificado** en ninguno de los dos: d_k, número de capas y cabezas, épocas totales, tasa de aprendizaje y sus parámetros (η0, γ, Ed, Ec), semillas y desempates.

### 5b. Nuestra versión

**F1. `feasible_mask(estado)`** [G p. 9]
- El nodo j es factible si no está visitado y $d_{cur,j} + d_{j,d} \le$ distancia restante (tolerancia 1e-6 [propuesta]). `cur` es la posición del vehículo actual.
- El depósito inicial nunca es factible; el final siempre lo es.

**F2. `step(estado, acción)`** [G Fig. 2, p. 7]
- Nodo: marcarlo visitado, sumar r, restar la distancia y moverse a él.
- Depósito final: cerrar la ruta y pasar al vehículo siguiente, desde o y con Dmax completo. Al cerrar el último, la trayectoria termina.

**F3. `select(probs, estrategia)`**
- `greedy`: argmax; en empate, el índice menor [propuesta].
- `native`: sorteo categórico con las probabilidades de la red.
- `geo(β)`: ordenar las acciones factibles de mayor a menor probabilidad y elegir la posición i con
  $P(i) = \dfrac{\beta(1-\beta)^{i-1}}{1-(1-\beta)^{|F_t|}}$, $i = 1,\dots,|F_t|$.

  «Cerrar la ruta» entra en la lista como una acción más: el paper ordena las «candidate actions», y volver al depósito es una de ellas [deducción, paper p. 9].

**F4. `solve(instancia, estrategia, R)`**: el encoder se calcula una vez y se construyen R trayectorias en lote, la primera greedy; devuelve la mejor. Con `greedy`, R = 1. Las trayectorias acabadas esperan sin sumar premio ni log-probabilidad. Como máximo hay n + m pasos.

**F5. Red**

*Encoder* [G p. 7; K pp. 3 y 13]
1. Secuencia de n + 2 + m vectores de 128, en el orden o, nodos, d, vehículos. Proyecciones lineales: nodos (x, y, r) con $W_n$; los dos depósitos (x, y) con la misma $W_f$; vehículos (x_o, y_o, x_d, y_d, Dmax) con $W_v$.
2. Tres capas iguales: atención de 8 cabezas + suma residual + BatchNorm; después feed-forward 128→512→128 con ReLU + suma residual + BatchNorm.
3. Salida: E, un vector por elemento, y su media ē.

*Decoder* [usuario, desviación; estructura de K p. 4]. En cada paso:
1. Contexto: concatenar ē, E del nodo actual, E del depósito final, E del vehículo actual, la distancia restante y los vehículos que quedan, incluido el actual, divididos por m (4·128 + 2 números), y proyectar a 128. **[usuario, 29-12-2026]** para los vehículos restantes: los embeddings de vehículo son idénticos y, con el decoder simplificado, se pierde la señal que [G p. 8] da al enmascarar los vehículos terminados.
2. Atención de 8 cabezas: Q = contexto; K y V = E de las acciones factibles (nodos y depósito final). Sin residual, BatchNorm ni feed-forward. Da un vector q de 128.
3. Puntuación de cada acción j, con una sola cabeza y otra proyección $k_j$ de E: $u_j = 10\tanh(q^\top k_j/\sqrt{128})$. Las no factibles pasan a −∞ **después** de la tanh.
4. Softmax de u: es la probabilidad de cada acción.

Se simplifica respecto a [G p. 8], que en cada paso recalcula la atención entre todos los elementos y atiende además al contexto del paso anterior.

**F6. Entrenamiento** (REINFORCE con greedy rollout) [paper p. 9; K pp. 5–6; usuario]. Para cada época:
1. Repetir 2700 pasos:
   1. generar un lote de 256 mapas (§7);
   2. construir una solución completa por mapa (todas las rutas) sorteando con las probabilidades de la red; guardar el premio R y la suma de log-probabilidades;
   3. calcular el baseline b: premio de la red de referencia (copia congelada) en greedy sobre los mismos mapas, sin gradiente. En la primera época, b = M, con M ← 0,8·M + 0,2·media(R);
   4. pérdida = media de −(R − b)·log p; paso de Adam, con la norma del gradiente limitada a 1 [propuesta].
2. Comparar en greedy la red actual con la de referencia en el conjunto de comparación. Si la actual es mejor (test t pareado unilateral, 5 %), sustituye a la de referencia y se genera un conjunto de comparación nuevo.
3. Medir el premio medio greedy en validación. Guardar siempre el último punto de control (red, referencia, optimizador, época, estado de los generadores y registro) y, aparte, la mejor red en validación, que es la que se usa al final.

**F7. Prueba de velocidad y épocas.** Antes del entrenamiento largo, medir en la GPU de Colab 200 pasos con el tamaño mayor (n = 36, m = 4) y extrapolar a una época. Con ese dato, el usuario fija el máximo de épocas según sus unidades. Parada: ese máximo o 10 épocas seguidas sin mejorar en validación [propuesta].

## 6. Parámetros

| Parámetro | Valor | Fuente | Comentario |
|---|---|---|---|
| Estrategias | greedy, native, geo | [usuario] | el paper prueba además temperatura, top-k y top-p (p. 12) |
| β | 0,3 y 0,5 | 0,3 [usuario, desviación]; 0,5 [paper p. 12] | el paper prueba 0,2, 0,5 y 0,7 (p. 11) y publica 0,5 |
| Convenio de β | P(1) ≈ β | [propuesta comunicada al usuario] | el del texto del paper y el de `TOP/` y `simTOP/`; ver abajo |
| R | 512 | [paper p. 11] | incluye la greedy |
| Nodos en entrenamiento | 18–36 | [G p. 10] | |
| Vehículos en entrenamiento | 2–4 | [G p. 10] | todas las configuraciones con igual frecuencia |
| Lote | 256 | [G p. 10] | reducible si falta memoria (sería desviación) |
| Pasos por época | 2700 | [G p. 10] | |
| Optimizador | Adam | [G p. 11] | |
| Baseline b(s) | greedy rollout de la mejor red hasta el momento | [paper p. 9; K p. 5], aceptado por el usuario | copia congelada durante la época; ver F6 |
| Conjuntos de comparación y de validación | 9 975 mapas cada uno (175 por cada una de las 57 combinaciones de n y m) | [propuesta]; K usa 10 000 (p. 5) | G usa 110 000 (p. 10) |
| Baseline en la 1.ª época | media móvil exponencial, 0,8 | [K p. 6], aceptado por el usuario | estabiliza el arranque |
| Límite de la norma del gradiente | 1 | [propuesta] | evita saltos bruscos |
| d_k (tamaño del embedding) | 128 | [K p. 3], aceptado por el usuario | ni el paper ni G dan estos valores |
| Capas del encoder | 3 | [K p. 6], aceptado por el usuario | K probó más: 3 es buen compromiso (p. 15) |
| Cabezas de atención | 8, de dimensión 16 | [K p. 3], aceptado por el usuario | |
| Capa feed-forward | 512, ReLU | [K p. 13], aceptado por el usuario | |
| Recorte de puntuaciones | C = 10 con tanh | [K p. 4], aceptado por el usuario | antes de aplicar la máscara |
| Tasa de aprendizaje | 1e-4 constante | [K p. 6], aceptado por el usuario | G usa un esquema propio sin dar valores (p. 11) |
| Épocas | se fijan con F7 | usuario, tras la medida | K usa 100 (p. 6) |
| Repeticiones de native y geo | 10 | [propuesta] | el paper no dice que repita |
| Semillas | entrenamiento 1234, comparación 2345, validación 4321, inferencia 2026 + repetición | [propuesta] | |

**El convenio de β importa.** El texto dice que β cerca de 1 es más greedy, pero la ec. 7, $(1-\beta)\beta^{i-1}$, hace lo contrario [paper p. 7]. Probabilidad de elegir las tres primeras posiciones con 10 candidatos:

| β | Según el texto (el que usamos) | Según la ec. 7 |
|---|---|---|
| 0,3 | 0,31 / 0,22 / 0,15 | 0,70 / 0,21 / 0,06 |
| 0,5 | 0,50 / 0,25 / 0,13 | 0,50 / 0,25 / 0,13 |

## 7. Datos e instancias

El paper no publica sus instancias; se generan [paper p. 11; G p. 6]:
- Coordenadas y premios U(0, 1). El paper añade una normalización mín-máx por instancia (p. 11).
- $D_{max} = \lVert s-e\rVert_2 + 1{,}5\,U(0,1) + 0{,}5$ (ec. 22, p. 11).
- **Prueba:** 10 instancias pequeñas (20–24 nodos, 2–3 vehículos) y 6 grandes (35–45 nodos, 3–4 vehículos).

**Decidido [usuario, 28-12-2026]:**
- Instancias deterministas.
- El modelo se prueba solo en instancias que no ha visto al entrenar (sin fuga de datos).
- Prueba con **tres instancias** (pequeña, mediana y grande), en lugar de las 16 del paper [usuario, desviación]. Son de Chao; ver abajo.
- Entrenamiento con muchas instancias generadas al azar, distintas de las de prueba.

**Decidido [usuario, desviación, 28-12-2026]:** entrenar con mapas al azar y probar en tres instancias de Chao (`TOP/data/top-data/`): **p2.3.k** (19 nodos con premio, Tmax 15,0, BKS 200), **p3.3.j** (31, 20,0, 380) y **p5.3.n** (64, 23,3, 755; por encima del rango de entrenamiento). Las tres con 3 vehículos y una BKS del 44–48 % del premio total. Las 387 contienen solo **7 mapas** (uno por conjunto, p1–p7); la letra cambia Tmax y el dígito central, el número de vehículos (2, 3 o 4). Comprobado sobre los ficheros:

| Conjunto | Instancias | Nodos con premio | Con BKS en `bks_chao.csv` |
|---|---|---|---|
| p1 | 54 | 30 | 48 |
| p2 | 33 | 19 | 33 |
| p3 | 60 | 31 | 60 |
| p4 | 60 | 98 | 56 |
| p5 | 78 | 64 | 74 |
| p6 | 42 | 62 | 24 |
| p7 | 60 | 100 | 58 |

Consecuencias: Z* es la BKS (mejor conocida, no necesariamente óptima); se usan **dos depósitos** (en p1–p6 inicio y fin no coinciden); y hay que escalar coordenadas, Tmax y premios al rango de entrenamiento.

Las tres instancias y sus BKS se copiarán en `BRTAOP/data/`.

### Generador de mapas de entrenamiento (propuesta aceptada por el usuario, 28-12-2026)

1. Por lote, sortear n ∈ {18,…,36} y m ∈ {2, 3, 4} uniformes [G p. 10]. Todo el lote comparte (n, m) para que los tensores tengan la misma forma [propuesta].
2. Coordenadas de nodos y depósitos U(0, 1) [G p. 6; depósitos, paper p. 11] y premios U(0, 1) [G p. 6]. Sin la normalización mín-máx, que solo menciona [paper p. 11] para sus instancias de prueba.
3. En la mitad de las instancias, depósito final = inicial; en la otra mitad, independientes [usuario, desviación]. Motivo: adaptar la red a nuestras instancias sin perder variedad; en p2, p3 y p5 los depósitos están a 0,12, 0,03 y 0,07 (escala unidad), y con dos puntos al azar una distancia ≤ 0,12 solo sale en torno al 4 % de las veces.
4. $D_{max} = \lVert o-d\rVert + 0{,}5 + 1{,}5\,U(0,1)$, igual para todos los vehículos [paper p. 11; G p. 6].
5. Los mapas se generan al vuelo y no se guardan; se guarda la semilla.

**Validación:** conjunto fijo de mapas al azar con otra semilla, para elegir el mejor modelo. Las tres de Chao no se usan para ninguna decisión de entrenamiento.

**Escalado de las de Chao al evaluar:** restar el mínimo de cada eje y dividir coordenadas y Tmax por el **mismo** factor, el mayor de los dos rangos, para no deformar las distancias; dividir los premios por el premio máximo. El resultado se informa en premios originales.

## 8. Experimentos y cifras de referencia

Tabla premio por instancia × método, más gap medio y tiempo. $Gap = 100\,(Z^*-Z)/Z^*$ [paper p. 11, ec. 21]. Z* es la BKS de `TOP/data/bks_chao.csv`; el paper usa el óptimo de Gurobi.

Cifras del paper [Tabla 2, p. 13]. La media total es la publicada; el desglose y el máximo están **recalculados** a partir de sus filas:

| Método | Gap medio | Pequeñas | Grandes | Máximo |
|---|---|---|---|---|
| Greedy | 4,51 % | 2,64 % | 7,63 % | 24,0 % |
| BR-Native | 3,23 % | 2,50 % | 4,44 % | 17,2 % |
| BR-Geo (0,5) | 1,65 % | 0,76 % | 3,13 % | 8,1 % |

Tiempo medio de inferencia: 0,08 s por instancia en una RTX 4060 [paper pp. 10 y 13].

**Nuestro experimento:** 3 instancias × {greedy, native, geo 0,3, geo 0,5}, todas con los mismos pesos.
- Greedy se ejecuta una vez; las demás, 10 veces con R = 512. Se informa la media, el mejor y el peor premio, y el gap de la media.
- Tiempo de una ejecución completa, indicando el equipo.
- Diagnóstico: porcentaje de pasos de la ruta greedy con probabilidad máxima > 0,9, para comprobar la explicación del paper (p. 16).

**Referencia propia**, de `TOP/results/best_solution.csv` (premios originales):

| Instancia | BKS | TOP determinista | TOP mejor con búsqueda local |
|---|---|---|---|
| p2.3.k | 200 | 200 | 200 |
| p3.3.j | 380 | 380 | 380 |
| p5.3.n | 755 | 645 | 745 |

Como las instancias y la red son otras que las del paper, se compara **el orden entre métodos**, no el valor exacto.

## 9. Guía de implementación

**Entorno.** PyTorch con uv en `BRTAOP/`; el mismo código debe funcionar en CPU y en CUDA. Comprobar que hay PyTorch para Python 3.14; si no, preguntar antes de fijar otra versión.

**Preparación (orquestador):** crear `data/`, `results/`, `ignore/`, `README.md` y el proyecto uv; copiar de `TOP/data/top-data/` las tres instancias y sus BKS; añadir BRTAOP a las tablas de `CLAUDE.md` y del README raíz.

**Módulos sugeridos en `src/`:** `instances.py` (generador, lectura y escalado de Chao), `env.py` (F1, F2), `model.py` (F5), `decoding.py` (F3, F4), `train.py` (F6, F7), `evaluate.py` y un notebook explicado.

**Orden:** instancias y entorno → `select` → red → entrenamiento corto en CPU con mapas diminutos → prueba de velocidad en Colab → entrenamiento largo → evaluación.

**Colab.** La CLI oficial (`google-colab-cli`) solo admite Linux y macOS: usar Debian en WSL (sin probar). El usuario inicia sesión. **Pedirle permiso antes de lanzar cualquier trabajo que gaste sus unidades.** Alternativa: un cuaderno que ejecute el usuario. Guardar los puntos de control fuera de la máquina de Colab en cada época.

**Salidas en `results/`:** `training_log.csv`, `model.pt`, `test_runs.csv` (una fila por ejecución), `test_summary.csv` y en `figures/` la curva de aprendizaje y las rutas de cada instancia.

**Puntos delicados**
- BatchNorm en modo evaluación para la red de referencia, la validación y la inferencia.
- Con inicio = fin, o y d tienen el mismo embedding; se distinguen por su índice, y o nunca es elegible.
- En `geo`, ordenar solo las acciones factibles.
- El premio final se recalcula con los datos originales, sin escalar.

**Comprobaciones**
- Ejemplo del §2: la única solución óptima vale 0,9.
- Toda ruta va de o a d, mide ≤ Dmax en la escala original y no repite nodos.
- La frecuencia de cada posición en `geo` coincide con la fórmula (β = 0,3 y 0,5).
- Con 5 nodos y 1 vehículo, ningún método supera el óptimo por enumeración.
- Native y geo nunca dan menos que greedy.
- Un premio mayor que la BKS indica casi seguro un error: revisar la ruta a mano.
- En validación, la red entrenada supera con claridad a la misma red sin entrenar.

## 10. Decisiones, dudas y cosas que chirrían

- **β invertido** entre el texto y la ec. 7 [paper p. 7]: ver §6.
- **Gaps cruzados en la Tabla 2** [paper p. 13]: con sus filas, top-k da 3,44 % y top-p 3,86 %, al revés de lo impreso. La Fig. 4 coincide con las filas.
- **Baseline distinto según el documento:** «roll-out baseline» en [paper p. 9]; instancias aumentadas en [G p. 10]. Usamos el primero.
- **Riesgo de β = 0,3:** con muchos candidatos solo se sigue a la red en torno al 30 % de los pasos, y a veces se cierra la ruta antes de tiempo. En rutas largas, las 511 trayectorias podrían no superar a la greedy. El riesgo es menor con 0,5.
- **p2.3.k y p3.3.j son fáciles:** la heurística determinista de `TOP/` ya alcanza la BKS. La diferencia entre métodos se verá sobre todo en p5.3.n, que queda fuera del rango de entrenamiento.
- **Premios discretos:** en p2.3.k un escalón de 10 es un 5 % de gap; habrá empates.
- **El texto del §3 y §4 del paper** habla de entrenar con soluciones de heurísticas BR, pero el caso del TOP usa REINFORCE (p. 9).
- El tamaño de la red de los autores se desconoce, así que no se puede decir si la nuestra es mayor o menor.
- **Vehículos restantes en el contexto** **[usuario, 29-12-2026]:** los embeddings de vehículo son idénticos y, con el decoder simplificado, se pierde la señal que [G p. 8] da al enmascarar los vehículos terminados; se añade (m − rutas cerradas)/m al contexto (F5).

## 11. Desviaciones del paper

| Qué hace el paper | Qué hacemos | Quién | Por qué | Consecuencia esperada |
|---|---|---|---|---|
| β ∈ {0,2; 0,5; 0,7}, publica 0,5 (pp. 11–12) | β = 0,3 y 0,5 | usuario | 0,3 es el valor usado en `TOP/` y `simTOP/`; 0,5 permite comparar | con 0,3, más exploración; solo 0,5 se compara con la Tabla 2 |
| Decoder de Guerrero, con atención recalculada en cada paso y memoria del paso anterior [G p. 8] | decoder de Kool, más simple; el contexto añade los vehículos restantes **[usuario, 29-12-2026]**, porque los embeddings de vehículo son idénticos y se pierde la señal del enmascarado de [G p. 8] | usuario | G no da detalle suficiente para reproducirlo; menos cálculo por paso | posible pérdida de calidad en los tres métodos |
| Validación con 110 000 mapas [G p. 10] | 9 975 | propuesta | coste | medida algo más ruidosa |
| Tasa de aprendizaje en dos fases [G p. 11] | constante, 1e-4 | usuario (valores de Kool) | G no da los valores | convergencia quizá más lenta |
| 16 instancias sintéticas de prueba, de la misma distribución que el entrenamiento, con óptimo de Gurobi (p. 11) | tres de Chao (p2, p3, p5), con gap respecto a la BKS | usuario | alcance; BKS ya disponible y comparación con `TOP/` | mapas de otra distribución: gaps probablemente mayores; con tres no se puede generalizar |
| Depósitos inicial y final siempre al azar en el entrenamiento [G p. 6] | mitad de los mapas con inicio = fin | usuario | en p2, p3 y p5 están casi juntos | mejor ajuste a la prueba; decidido antes de ver resultados |
| Seis estrategias (p. 12) | tres | usuario | alcance | no se compara con temperatura, que en el paper empata con BR-Geo |

**Deben contarse en el artículo y en la presentación:** toda la tabla anterior, el convenio de β, el uso de la BKS en lugar del óptimo y que con tres instancias no se puede generalizar.

## 12. Trabajo futuro

- Más letras de p2, p3 y p5: solo cuesta inferencia.
- Temperatura, top-k y top-p, sin reentrenar.
- Búsqueda local sobre la mejor solución, como sugiere el paper (p. 16).
- Casos dinámico y estocástico.
