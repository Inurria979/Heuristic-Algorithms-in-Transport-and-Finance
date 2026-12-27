# Guía de verificación formal con el TOP (verifTOP)

Esta guía acompaña a `verifTOP/`, un experimento propio (no del máster) para **entender qué es la
verificación formal y por qué puede servir para que una IA programe**. No importan los resultados de
optimización, sino que cada paso se pueda explicar. Está escrita para alguien que sabe programar y conoce
heurísticas, pero no Lean ni Verus. Casi todo lo que se cita está en esta carpeta: `src/` (código), `data/`,
`results/` (salidas literales de cada herramienta) y esta guía. Cada cifra sale de un fichero de `results/`
o se puede recalcular con los comandos de la sección 7.

> **Estado final (20-12-2026).** El juez descrito en la sección 5 es el de la ronda 5 de
> escritura, con huella `91ffecfc32a3d467ac129a311d002625b63c449196ef5447d2885081ddcf3f18`
> (64 ficheros congelados, 39 casos del juez). La ronda 5 cerró los hallazgos de la revisión adversaria
> de la ronda 4 y no se volvió a revisar (decisión de cierre): si aparece otro hueco, se documenta. Mandan
> `results/spec/` y `results/spec/10_frozen_hash.txt` sobre las cifras de las secciones 3 y 5. La revisión humana línea a línea de `Spec.lean` (sección 3) **todavía no se ha
> hecho**: la especificación se congeló sin ella, y esta guía es, entre otras cosas, el material para hacerla.

Índice: 1 las cuatro piezas · 2 la escalera de garantías · 3 la especificación congelada · 4 el
experimento con IAs · 5 el juez también hay que verificarlo · 6 cómo lo usaría en la práctica ·
7 cómo ejecutar y qué leer · 8 glosario.

---

## 1. La duda central: ¿el kernel que verifica o la heurística que resuelve?

La primera impresión es que son dos cosas distintas: un programa (la heurística) que **resuelve** el
problema y otro (el kernel, el verificador) que **comprueba el código**. Es casi cierto, pero falta un
paso. En realidad hay **cuatro piezas**, y el verificador no mira el código «a ver si parece bueno»:
comprueba una **prueba** que alguien (la IA) ha escrito junto al código.

| # | Pieza | Qué es | Quién la escribe | Quién la revisa |
|---|---|---|---|---|
| 1 | **Especificación** | Qué significa «correcto»: una definición matemática de solución factible | un modelo grande (Claude Opus) | **la persona** (es lo único que tiene que leer) |
| 2 | **Heurística** | El código que resuelve el problema (aquí, una inserción voraz) | un modelo pequeño (Claude Haiku, Gemini Hydrogen) | nadie la lee: no hace falta |
| 3 | **Prueba** | Un argumento de que la heurística cumple la especificación **para toda instancia**, no solo para las probadas | el mismo modelo pequeño, junto con la heurística | el verificador |
| 4 | **Núcleo verificador** | Lean (su *kernel*) o Verus + z3: **comprueba** la prueba paso a paso; no la inventa | nadie: es software fijo y determinista | — |

### 1.1 La analogía del examen

| En el examen | En verifTOP |
|---|---|
| **Enunciado** («demuestra que tu algoritmo devuelve siempre una solución factible») | la especificación (pieza 1) y el teorema congelado `SolverCorrect` |
| **Respuesta** (el algoritmo) | la heurística (pieza 2) |
| **Justificación** (el razonamiento paso a paso) | la prueba (pieza 3) |
| **Corrector** (que no resuelve el examen: solo comprueba que cada paso del razonamiento es válido) | el núcleo verificador (pieza 4) |

Un alumno puede escribir una respuesta correcta con una justificación falsa, y el corrector la suspende:
no juzga si la respuesta «parece buena», sino si la justificación es un razonamiento válido. Si el
**enunciado** está mal puesto (por ejemplo, pide algo trivial), cualquier alumno aprueba sin haber
resuelto nada; por eso lo que revisa la persona es el enunciado y no las respuestas.

### 1.2 Un ejemplo mínimo real, con las cuatro piezas

**Pieza 1, la especificación** (`src/lean/Veriftop/Spec.lean`). Dice qué es una solución factible del TOP,
sin decir cómo encontrarla:

```lean
def Feasible (inst : Instance) (sol : Solution) : Prop :=
  sol.length ≤ inst.m ∧ (∀ r ∈ sol, RouteFeasible inst r) ∧ sol.flatten.Nodup

def SolverCorrect (solve : Instance → Solution) : Prop :=
  ∀ inst : Instance, WellFormed inst → Feasible inst (solve inst)
```

La primera definición dice: a lo sumo `m` rutas, cada una factible (solo clientes y longitud ≤ `tmax`) y
ningún cliente repetido en toda la solución. La segunda es el **teorema congelado**: «para toda instancia
bien formada, lo que devuelve el solver es factible».

**Pieza 2, la heurística** (`src/lean/Veriftop/SolverEmpty.lean`, el solver de referencia, a propósito el
más tonto posible):

```lean
def solve (_inst : Instance) : Solution := []
```

**Pieza 3, la prueba** (en el mismo fichero):

```lean
theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, Feasible]
```

**Pieza 4, el núcleo.** `lake build` + `lean --run JudgeLean.lean` + `leanchecker` comprueban que
`solve_correct` es de verdad una prueba de `SolverCorrect solve` y que solo usa los axiomas estándar de
Lean (`propext`, `Classical.choice`, `Quot.sound`). Salida real en `results/spec/solver_empty/lean.txt` y
veredicto en `results/spec/07_judge_empty_accepted.txt`: `VERDICT empty: ACCEPTED`.

El solver vacío **pasa** porque `[]` es factible: 0 rutas ≤ `m`, ninguna ruta que comprobar, ningún
repetido. Esto es la primera lección: el teorema congelado garantiza **factibilidad, no calidad**.
Las heurísticas reales (sección 4) lo hacen con unas 400 líneas de prueba en Lean, pero el enunciado que
prueban es exactamente este.

### 1.3 Quién escribe qué (y por qué eso importa)

- La **especificación** la escribió un modelo grande y debe leerla una persona. En Lean son 152 líneas, unas
  60 de código y el resto comentarios (`Spec.lean`).
- La **heurística y la prueba** las escribieron dos modelos pequeños, **sin poder tocar la especificación**.
  La prueba es bastante más larga que la heurística (sección 4).
- El **verificador** no es una IA: es un programa determinista. Mismo fichero, mismo veredicto, sin
  «esta vez me ha convencido».

### 1.4 Diferencia con comprobar la salida instancia a instancia

Se puede comprobar un solver de dos maneras muy distintas:

| | Comprobar la salida (test, `assert feasible(inst, solve(inst))`) | Probar el solver (Lean, Verus) |
|---|---|---|
| Cubre | la instancia que acabas de resolver | **todas** las instancias bien formadas, de cualquier tamaño |
| Cuándo se paga | cada vez que se ejecuta (barato) | una vez, al escribir la prueba (caro: ver sección 4) |
| Un fallo que solo aparece con una instancia rara | se ve solo si esa instancia sale | se descarta antes de ejecutar nada |
| Qué resultado da | «esta respuesta es factible» | «cualquier respuesta de este código lo es» |

Comprobar la salida es muy útil y barato (es el patrón alternativo de la sección 6). Probar el código es
más fuerte pero cuesta más. En este repo se ven los dos extremos: `src/python/02_properties_hypothesis.py`
**prueba 400 instancias aleatorias**; `src/lean/Veriftop/SolverHydrogen.lean` **demuestra el teorema para
todas**.

### 1.5 Lo que la verificación formal NO garantiza

1. **Calidad de la solución.** El solver vacío es «correcto». Por eso hay un segundo teorema opcional,
   `SolverMaximal` (no queda ningún cliente que quepa insertado en alguna ruta), que es una calidad mínima.
   Tampoco eso es optimalidad: ninguno de los dos solvers prueba que su respuesta sea la mejor.
2. **Lo que no está en la especificación.** Si la spec no dice «las rutas visitan los clientes en el orden
   que se da», nada lo garantiza. La spec es la única fuente de verdad, y solo una persona puede decir si es
   «el TOP que se tiene en la cabeza».
3. **Tiempo de ejecución.** Verus y Lean comprueban que el código **termina** (exigen `decreases` en
   bucles y recursiones), pero no dicen nada de cuánto tarda.
4. **Lo que rodea al código verificado**: leer el fichero de la instancia (`load_instance` en Python o el
   `main` de `05_run_tiny.rs`, fuera de `verus!`), parsear números, el sistema operativo, la máquina.
5. **Los límites de cada lenguaje.** Verus necesita `n ≤ 1000` y valores ≤ 10⁶ (`wf` en `spec.rs`) porque
   calcula con enteros de máquina que podrían desbordar; Lean usa `Nat`, sin cotas: su teorema es más
   fuerte. En Python no hay prueba, solo tests.
6. **La base de confianza.** Al aceptar «0 errors» se confía en: el kernel de Lean (pequeño), Verus + z3 +
   rustc (más grande), la especificación, y el juez que ejecuta todo (sección 5).

### 1.6 Por qué sirve para que una IA programe, y su punto débil

- **La IA hace lo difícil**: escribir el algoritmo *y* el razonamiento de que es correcto. Es trabajo largo
  y de detalle (sección 4), justo lo que una IA no se cansa de iterar.
- **El verificador es determinista y barato de leer**: «1 error» o «0 errors», con el sitio exacto donde
  falla la prueba. Es un buen *feedback* para la IA (los mensajes de Verus de la sección 2 son un ejemplo).
- **La persona revisa lo mínimo**: una especificación de ~150 líneas en lugar de ~500 líneas de heurística
  y prueba por lenguaje.

**El punto débil es la especificación.** Si está mal escrita (vacía, demasiado débil, con un caso
olvidado), todo «verifica» y el resultado no vale nada. Tres defensas, que se ven en la sección 3:
**cordura** (probar sobre una instancia concreta que la spec acepta lo bueno y rechaza lo malo),
**congelación por huella** (SHA-256 de los ficheros que los solvers no pueden editar) y **revisión
humana**. Y como el juez que decide «aceptado» también es código, también hay que ponerlo a prueba
(sección 5).

---

## 2. La escalera de garantías

Seis herramientas miran el **mismo problema** (el verificador de factibilidad, la longitud de una ruta, el
lema de «quitar un cliente no alarga la ruta»…) con fuerza creciente. Cada demo viene con una **pareja con
fallo** (`bugs/`) que la herramienta debe rechazar, para ver *qué* caza cada peldaño. Todas las salidas son
literales (`results/python/`, `results/verus/`, `results/lean/`).

Las propiedades de las demos: **P1** el verificador de factibilidad es correcto (devuelve `true` ⇔ la
solución cumple la definición); **P2** la longitud iterativa = la definición recursiva; **P3** con
desigualdad triangular, quitar un cliente no aumenta la longitud (la solución sigue factible); **P4** la
puntuación está acotada por la suma de premios; **P5** fórmula delta del 2-opt; **P6** certificado de
óptimo en la instancia `tiny` (6 nodos).

### Peldaño 1: tipos (mypy `--strict`) — `src/python/01_types_mypy.py`

Comprueba, **sin ejecutar** y para toda entrada, que los tipos encajan. La pareja con fallo
(`bugs/01_types_mypy_bug.py`) tiene cinco despistes, y mypy los rechaza todos (`results/python/01_types_mypy_bug.txt`):

```text
01_types_mypy_bug.py:27: error: Argument 3 to "dist_of" has incompatible type "int"; expected "Node"  [arg-type]
01_types_mypy_bug.py:39: error: Incompatible return value type (got "None", expected "tuple[Node, ...]")  [return-value]
01_types_mypy_bug.py:51: error: Property "m" defined in "Instance" is read-only  [misc]
```

(El primero es pasar el índice `i` del bucle donde se espera un `Node`.) **Garantiza**: la «clase» de los
valores, para todas las entradas. **No garantiza** nada sobre valores: un `<` en lugar de `<=` en el límite de
tiempo pasaría sin queja. Los otros tres bugs (02–04) pasan mypy a propósito. Coste: ~1 s.

### Peldaño 2: tests de propiedades (Hypothesis) — `src/python/02_properties_hypothesis.py`

Genera instancias y soluciones aleatorias y comprueba cuatro propiedades (P1–P4), 400 ejemplos cada una. Las
estadísticas del propio resultado muestran que el test **no es vacío**: en P1, el 52,96 % de las soluciones
generadas son factibles y el 45,57 % no (`results/python/02_properties_hypothesis.txt`).

El bug (`bugs/02_properties_hypothesis_bug.py`): el verificador crea el conjunto `seen` **dentro** del
bucle de rutas, así que lo vacía en cada ruta. Un cliente repetido dentro de una ruta se detecta, pero el
mismo cliente en dos rutas (dos vehículos cobrando el mismo premio) pasa. Hypothesis lo encuentra y lo
**reduce** (*shrinking*) a un contraejemplo mínimo:

```text
Instance(n=4, m=2, tmax=0, prizes=(0, 0, 0, 0), dist=((0,0,0,0), ...)),  solución ((2,), (2,))
assert True == False
```

**Garantiza**: que en los ejemplos probados la propiedad se cumple. **No garantiza** nada fuera de ellos:
con `derandomize=True` los ejemplos son fijos, y un fallo que exija una instancia rara podría escaparse.
Coste: ~20 s.

### Peldaño 3: ejecución simbólica (CrossHair) — `src/python/03_contracts_crosshair.py`

Se escribe un **contrato** en el docstring (`pre:` y `post:`), y CrossHair busca, con z3 por debajo, una
entrada **simbólica** (no concreta) que rompa el contrato. Explora familias enteras de entradas por caminos
del programa, pero **con tiempo límite** y listas pequeñas.

El bug (`bugs/03_contracts_crosshair_bug.py`): `route_length` olvida el tramo de vuelta al depósito final.
CrossHair da el contraejemplo mínimo (`results/python/03_contracts_crosshair_bug.txt`):

```text
error: false when calling check_route_length(Instance(2, 0, 0, (17869, 30056), ((16083, 12880), (8016, 7644))), ()) (which returns 0)
```

Ruta vacía, distancia salida→llegada 12880, y devuelve 0 en vez de 12880.

**El punto ciego real.** El bug de duplicados entre rutas del peldaño 2 **no** lo encontró CrossHair en
40 s, con las mismas cotas, mientras Hypothesis lo halla en un segundo (lo explica la cabecera de
`03_contracts_crosshair.py`). Cada herramienta tiene puntos ciegos: **silencio no es corrección**. Y el
fichero bueno da una salida **vacía** (`results/python/03_contracts_crosshair.txt` pesa 0 bytes): «no se
encontró nada» significa «se acabó el tiempo», no «se agotaron los casos». Coste: ~45 s.

### Peldaño 4: SMT (z3) — `src/python/04_proofs_z3.py`

Aquí **sí hay demostración**, con un truco: se le pide a z3 la **negación** de lo que se quiere probar. Si
la respuesta es `unsat` (insatisfacible), ninguna entrada puede romper la afirmación, y eso es una prueba.
Si es `sat`, el modelo es un contraejemplo. La función de distancia `d(a, b)` es una función **sin
interpretar** (z3 solo sabe los axiomas que se le dan), así que la prueba vale para **cualquier** distancia
con esos axiomas (`results/python/04_proofs_z3.txt`):

```text
P3 removal lemma, k=4, positions 1..4: PROVED
P5 2-opt delta, k=6, all 15 segments: PROVED
P5 2-opt delta, k=8, all 28 segments: PROVED
P6 z3 finds a solution of score >= 20: ((2, 1), (3,)), spec says feasible and score 20: True
P6 score >= 21 is impossible (negation of 'a better solution exists' is unsat): True
P6 independent check, brute force through the spec: best score 20
```

El último punto es el **certificado de óptimo de `tiny`**: el óptimo es 20, y z3 demuestra que no hay
nada mejor (además, una fuerza bruta independiente, recorriendo todas las soluciones con la spec, da 20).
El bug es el lema P3 **sin** la hipótesis triangular, y z3 da el contraejemplo legible
(`results/python/04_proofs_z3_bug.txt`): tour `0,1,2,3` con `d(0,1)=d(1,2)=d(2,3)=0` y `d(0,2)=1`; quitar el
cliente 1 deja el recorrido **más largo en 1**. Moraleja: «quitar un cliente no alarga» parece obvio y es
falso sin desigualdad triangular.

**Garantiza**: demostración para cualquier función de distancia con los axiomas, y para nodos simbólicos.
**No garantiza**: las pruebas son para rutas de **longitud fija** (k = 4, 6, 8 clientes), no para todas las
longitudes (eso pide inducción: Lean); y se prueba un **modelo** del programa, no el programa. Coste: ~2 s.

### Peldaño 5: verificación deductiva (Verus) — `src/rust/demos/`

Verus verifica código Rust **real**: al lado de la función se escriben `requires`/`ensures` (contrato),
invariantes de bucle y lemas, y z3 demuestra que la postcondición se cumple **para todas las entradas** que
cumplen la precondición. Las `spec fn` (en `spec.rs`) son matemática pura (con `nat` y `Seq`); las `fn` son
Rust normal con enteros de máquina; se demuestra que la `fn` concuerda con la `spec fn`. Si no lo
demuestra, el código no compila: el fallo es una **obligación de prueba fallida**, no un test que no
encontró nada.

| Demo | Qué prueba | Verificado | Pareja con fallo y mensaje de Verus |
|---|---|---|---|
| `01_route_length.rs` (P2) | el bucle suma lo mismo que `route_len`; sin desbordamiento | 17 verified | olvida el último tramo → `postcondition not satisfied` |
| `02_feasibility.rs` (P1) | `is_feasible` devuelve `true` ⇔ `feasible` | 22 verified | el vector `visited` se reinicia en cada ruta → `invariant not satisfied before loop` |
| `03_removal_lemma.rs` (P3) | quitar un cliente: sigue factible y la puntuación baja exactamente su premio | 18 verified | lema sin desigualdad triangular → `postcondition not satisfied` |
| `04_score_bound.rs` (P4) | puntuación ≤ suma de premios, **gracias** a `no_repeats` | 18 verified | enunciado sin la regla de no repetir → `precondition not satisfied` |
| `05_run_tiny.rs` | el verificador, compilado y **ejecutado** sobre `tiny` | 22 verified + ejecución | — |

Salidas en `results/verus/`. En `02_feasibility.rs`, el invariante `scan_inv` («`visited` marca exactamente
los nodos vistos y ninguno se repite») es lo que conecta el bucle anidado con `no_repeats`. Lo bonito para
una IA: Verus dice **qué** obligación falla (`postcondition`, `precondition`, `invariant ... before loop`) y
**dónde**; es mucho mejor *feedback* que «el test falla». Coste: 2–3 s por demo (29 s el runner entero).

La demo 03 enseña una lección de verificación: **la desigualdad triangular es una hipótesis, no un hecho**.
Las instancias de Chao la cumplen salvo redondeo; una matriz general no. La spec **no** la supone (un
solver debe funcionar sin ella).

**No garantiza**: que la spec sea el TOP buscado. Base de confianza: Verus, z3, rustc y `spec.rs`. En
`05_run_tiny.rs` el `main` va fuera de `verus!`, así que Verus no comprueba que cumple las precondiciones
(se comprueba a mano): la corrección de los veredictos viene de la prueba de 02, no de la ejecución.

### Peldaño 6: asistente de demostración (Lean 4) — `src/lean/Veriftop/Demo/`

Lean no usa un SMT: las pruebas son términos que un **kernel pequeño** vuelve a comprobar paso a paso. Es
el peldaño que cubre **todas las longitudes** (por inducción) y cuya base de confianza es la más pequeña.

- `Demo/Length.lean` (P2): una función de una pasada con acumulador es igual a `routeLen`, por inducción con
  `acc` y `prev` libres.
- `Demo/Removal.lean` (P3), **la pieza clave**: `pathLen_remove` — con `Triangle inst`, quitar un nodo de un
  camino no lo alarga. Inducción sobre `l1` (la parte anterior al nodo): tres casos, y en el de «`x` sigue a
  `a`» se usa la desigualdad triangular. Una prueba así cubre **todas** las rutas, de cualquier longitud,
  de cualquier instancia que cumpla la hipótesis; un test solo prueba rutas una a una.
- `Demo/Score.lean` (P4): puntuación ≤ suma de premios si no hay repetidos.
- `Demo/Tiny.lean` (P6): `decide` demuestra que `[[2,1],[3]]` es factible con puntuación 20, y el
  **certificado de óptimo** `tiny_optimal` (ninguna solución factible pasa de 20): se prueba a mano que toda
  solución factible está en una lista finita de 57 candidatas, y `decide` las comprueba todas.

```lean
theorem tiny_optimal (sol : Solution) (h : Feasible tiny sol) : score tiny sol ≤ 20 :=
  candidates_bounded sol (feasible_mem_candidates sol h) h
```

**`sorry`, `native_decide` y `#print axioms`.** Aquí viven las trampas más instructivas. Dos de las
parejas con fallo no son errores de lógica sino de **confianza** (`results/lean/`):

- `Bugs/SorryScore.lean`: la prueba termina en `sorry` («ya lo haré»). El fichero **compila** (código de
  salida 0) y solo da un aviso, `declaration uses sorry`. Un *pipeline* que mire solo el código de salida lo
  daría por bueno. `#print axioms` lo delata: `'Bugs.score_bound_unproved' depends on axioms: [propext, sorryAx]`.
- `Bugs/NativeDecideTrust.lean`: `native_decide` hace el cálculo con código compilado en vez de con el
  kernel, y deja un axioma propio en la lista (`…native_decide.ax_1_1`). No es una falsedad: es una confianza
  más débil (se confía además en el compilador). **«Demostrado» tiene grados**, y hay que leer la lista de
  axiomas: solo `propext`, `Classical.choice` y `Quot.sound` son aceptables
  (`results/lean/04_axioms.txt`: 18 de 18 teoremas dentro de la lista).

Los otros tres: `RemovalNoTriangle` (el lema sin hipótesis: `omega` da el contraejemplo `c - e - f ≥ 1`, es
decir, `d(a,b) > d(a,x) + d(x,b)`), `LengthForgetsLastLeg` (el acumulador olvida el último tramo: la
igualdad falla en el caso base) y `TinyWrongClaim` (`decide` dice «is false» ante una afirmación falsa
concreta). Además, `leanchecker` vuelve a pasar los módulos compilados por el kernel (`results/lean/05_leanchecker.txt`),
lo que caza pruebas que nunca pasaron por él.

Coste: `lake build` ~8 s; `leanchecker` ~31 s; runner entero ~50 s.

### Tabla resumen

| Herramienta | Qué garantiza | Qué NO garantiza | Base de confianza | Coste aquí |
|---|---|---|---|---|
| **mypy** `--strict` | tipos coherentes, para toda entrada | cualquier cosa sobre valores | mypy | ~1 s |
| **Hypothesis** | la propiedad se cumple en los ejemplos probados (400 por propiedad) | nada fuera de ellos; un fallo raro puede escaparse | Hypothesis, Python | ~20 s |
| **CrossHair** | no hay contraejemplo en lo explorado dentro del límite de tiempo | que no exista: silencio ≠ corrección (no halló el bug de duplicados) | CrossHair, z3, Python | ~45 s |
| **z3** | demostración (negación `unsat`) para cualquier distancia con los axiomas; certificado de óptimo de `tiny` | longitudes distintas de las modeladas; que el modelo sea el programa | z3 + la codificación | ~2 s |
| **Verus** | el código Rust real cumple su contrato para **toda** entrada con `wf` (incluida la terminación) | que la spec sea la buscada; calidad; tiempo | Verus, z3, rustc, `spec.rs` | 2–3 s por demo |
| **Lean 4** | el teorema vale para toda instancia, con inducción y sin cotas; kernel pequeño | que la spec sea la buscada; optimalidad (salvo `tiny` por enumeración) | kernel de Lean, `Spec.lean` | ~50 s el runner |

---

## 3. Recorrido por la especificación congelada

Lo único que **una persona tiene que leer y creer** es `src/lean/Veriftop/Spec.lean` (152 líneas, unas 60 de
código). Tiene dos gemelos que dicen lo mismo en otro lenguaje: `src/rust/spec.rs` (Verus) y
`src/python/top_spec.py` (Python, ejecutable). Va aquí en lenguaje llano.

```text
Node      = Nat           el nodo 0 es la salida, el nodo n-1 la llegada, los clientes son 1 .. n-2
Route     = List Node     SOLO los clientes que visita un vehículo, en orden (los depósitos los añade `tour`)
Solution  = List Route    una ruta por vehículo usado (los no usados simplemente no aparecen)
```

1. **`Instance`**: `n` nodos, `m` vehículos, `tmax` (límite de longitud de cada ruta), `prizes` (premio de
   cada nodo) y `dist` (matriz `n × n` de **enteros**, para que todo sea exacto y sin coma flotante).
2. **`WellFormed`**: la forma de la instancia: `n ≥ 2` (al menos los dos depósitos), un premio por nodo,
   una matriz `n × n`. **No exige** simetría ni desigualdad triangular: un solver debe funcionar sin ellas.
   Cuanto más pide `WellFormed`, más débil es el teorema, por eso pide lo mínimo.
3. **`IsCustomer v`**: `0 < v < n-1`. Ni la salida, ni la llegada, ni un nodo inexistente.
4. **`tour inst r`** = `[salida] ++ r ++ [llegada]`: el camino completo de un vehículo.
5. **`pathLen`** suma las distancias entre nodos consecutivos, recursivamente; **`routeLen r`** es la longitud
   de su `tour`, así que los tramos de salida a primer cliente y de último cliente a llegada **cuentan**.
6. **`RouteFeasible r`**: la ruta solo visita clientes **y** `routeLen r ≤ tmax`.
7. **`Feasible sol`**: (1) a lo sumo `m` rutas, (2) cada ruta factible, (3) `sol.flatten.Nodup`: al
   concatenar todas las rutas no hay ningún nodo repetido, lo que prohíbe repetidos **dentro de una ruta y
   entre rutas**. Se admiten **menos** de `m` rutas.
8. **`score`**: suma de premios de lo visitado (solo tiene sentido en soluciones factibles, donde no se
   cuenta nada dos veces). El teorema congelado **no** habla de ella.
9. **`SolverCorrect solve`** (el teorema obligatorio): para toda instancia bien formada, `solve inst` es
   factible. Es lo que prueba cada solver. **No dice nada de la puntuación.**
10. **`insertAt`, `NoRoomFor`, `Maximal` y `SolverMaximal`** (opcional): `Maximal` dice que ningún cliente
    sin visitar cabe, ni insertado en cualquier posición de cualquier ruta, ni —si queda algún vehículo
    sin usar— solo en una ruta nueva `[v]`. Es calidad mínima, no optimalidad.

**Detalles que muerden** (y que una prueba obliga a ver):
- La resta de `Nat` es truncada (`n - 1` con `n = 0` da 0); por eso `WellFormed` exige `n ≥ 2` antes de
  usar `finish = n - 1`.
- La **ruta vacía no siempre es factible**: su `tour` es `[0, n-1]` y su longitud es `dist(0, n-1)`, que
  puede superar `tmax`. Lo descubrió la prueba de un solver (sección 4): su invariante es «ruta vacía o
  factible» y por eso no cierra rutas vacías.
- En Verus, la matriz va aplanada (`dist[i*n + j]`) y `wf` añade cotas (`n ≤ 1000`, valores ≤ 10⁶); en
  Python, `well_formed` exige además que no haya números negativos (un `int` de Python puede serlo).

### Por qué tiene cordura

Una especificación vacía hace que todo «verifique». Para descartarlo, `SpecSanity.lean` prueba, sobre
`tiny` (`data/tiny.txt`; óptimo 20: `[[2,1],[3]]`, rutas de longitud 14 y 12, cliente 4 fuera), 16 teoremas
con `decide` (el kernel evalúa las definiciones):

- **no vacuidad**: `tiny` es bien formada (si no lo fuera ninguna, el teorema sería gratis) y una instancia
  mal formada se rechaza;
- el óptimo es factible, con longitudes 14 y 12, y puntuación 20; la solución vacía es factible;
- **siete soluciones infactibles, cada una rompe UNA sola regla** (y el teorema comprueba que las demás se
  cumplen): pasar `tmax` (`[[2,1,3]]`, 18 > 14), repetido entre rutas (`[[2,1],[1]]`), repetido dentro
  (`[[1,1]]`), contiene la salida (`[[0,3]]`), contiene la llegada (`[[5]]`), nodo inexistente (`[[6]]`),
  más rutas que `m` (`[[1],[2],[3]]`);
- maximalidad: el óptimo es maximal, la vacía no, y `[[1],[3]]` es factible pero **no** maximal (el cliente
  2 cabe delante del 1).

Los gemelos hacen lo mismo: `spec_sanity.rs` (20 verified, 0 errors) y `top_spec_sanity.py` (18
comprobaciones, entre ellas que el cargador lee el mismo `tiny`). Además, `results/spec/01_tiny_matches_data.txt`
comprueba que **la instancia escrita a mano en los tres lenguajes tiene los mismos 45 números que
`data/tiny.txt`**. En una prueba manual de la ronda 1 se debilitó la regla de `m` en `spec.rs` (cambiándola
por `true`) y `spec_sanity.rs` falló en `too_many_routes`: la cordura caza una spec debilitada.

### Congelación por huella

Tras la revisión humana, `src/check_spec.py --freeze` guarda el SHA-256 de **64 ficheros** en
`src/frozen_spec.sha256`: la spec, su cordura, los arneses, **el juez** y sus casos de prueba, y hasta
`lakefile.toml` y `lean-toolchain` (con ellos se podrían pasar opciones que desactiven comprobaciones). Un
solo byte que cambie se detecta (los finales de línea se normalizan). Una **huella única** (el hash del
fichero de hashes) permite compararla con el valor anotado al congelar: `91ffecfc…ddcf3f18`
(`results/spec/10_frozen_hash.txt`). Limitación honesta: el propio `check_spec.py` está en la lista, pero una copia
manipulada podría mentir, por eso se compara la huella con la anotada.

### Gemelos Lean ↔ Verus ↔ Python

| Concepto | Lean (`Spec.lean`) | Verus (`spec.rs`) | Python (`top_spec.py`) |
|---|---|---|---|
| Matriz | lista de filas | plana, `dist[i*n+j]` | tupla de filas |
| `WellFormed` | forma | forma + `n ≤ 1000`, valores ≤ 10⁶ | forma + números ≥ 0 |
| Sin repetidos | `sol.flatten.Nodup` | `no_repeats` por posiciones `(i,a) ≠ (j,b)` | `len(flat) == len(set(flat))` |
| Teorema obligatorio | `SolverCorrect` | contrato de `checked_solve` (`solver_check.rs`) | contrato `pre`/`post` (`solver_check.py`), solo con tests |
| Teorema opcional | `SolverMaximal` | contrato de `checked_solve_maximal` | `maximal` informado por tests |

Tres copias de la misma spec pueden diferir sin que nadie lo vea. Por eso la revisión independiente de la
ronda 2 contrastó el `maximal` de Python con una definición propia («ninguna extensión factible con un
cliente más») sobre las 601 soluciones factibles de `tiny` (con `m ∈ {0,1,2}` y varios `tmax`): 0
discrepancias.

### Por qué el enunciado está en el arnés y no en el solver

Si cada solver escribiera su propio teorema, podría **debilitarlo** (`requires false`, un `ensures` vacío)
y «verificar» cualquier cosa. En `solver_check.rs` el contrato lo escribe la spec congelada y el solver solo
aporta la prueba; si no encaja, Verus responde «precondition/postcondition not satisfied» y Lean da un
error de tipos. En una prueba manual se comprobó que un solver sin `ensures` o con un `requires` más
fuerte que `wf` se rechaza.

---

## 4. El experimento con IAs

**Montaje.** La spec la escribió un modelo grande (Claude Opus, esfuerzo medio) y la revisaron
modelos de otra familia (sobre todo Gemini 4 Neon High) en rondas adversarias (sección 5). Después, **dos modelos pequeños** hicieron cada uno, por su
cuenta, una heurística de inserción voraz **y** la prueba en los tres lenguajes (Lean, Verus y Python),
recibiendo solo la spec y el teorema congelado y **sin poder tocarlos**:

- **Claude Haiku** (esfuerzo xhigh), en `src/*/*haiku*`;
- **Gemini 4 Hydrogen High**, en `src/*/*hydrogen*`.

El juez es `uv run python src/check_solver.py <modelo>` (sección 5); si un intento no verificaba tras sus
rondas, no se arreglaba (sería un resultado del experimento). Los dos terminaron **ACCEPTED**
(`results/solvers/*/summary.txt`, huella `91ffecfc…`).

### Resultados

| | Haiku | Hydrogen |
|---|---|---|
| **Estrategia voraz** | vehículo a vehículo: cada ruta empieza vacía y toma el cliente de **mayor premio** que quepa en alguna posición (la primera factible), hasta que nadie cabe; luego, el siguiente vehículo | **global**: en cada paso, entre todos los clientes sin visitar y todas las colocaciones factibles (en cualquier ruta, o en una ruta nueva), elige la de mayor premio y, si empatan, la que menos alarga la ruta |
| **Factibilidad** (obligatoria) | Lean PASS, Verus PASS (29 verified), Python PASS | Lean PASS, Verus PASS (30 verified), Python PASS |
| **Maximalidad** (opcional) | Lean **PROVED**, Verus **no probada**, Python 428/428 (tests) | Lean **PROVED**, Verus **PROVED** (30 verified), Python 428/428 (tests) |
| **Puntuación en `tiny`** (óptimo 20) | 20 (Lean y Python) | 20 (Lean y Python) |
| **Líneas totales** Lean / Verus / Python | 577 (4 ficheros) / 536 / 69 | 526 (1 fichero) / 817 / 103 |
| **Código frente a prueba, Lean** (líneas sin comentarios ni blancos) | 33 de heurística (`Greedy.lean`) / 418 de prueba (`Feasible` + `Maximal`) | 68 de definiciones (hasta `solve`) / 401 de prueba |
| **Tiempo del intento** (registro del orquestador) | ~41 min | ~83 min |

Fuentes: `results/solvers/{haiku,hydrogen}/summary.txt`, `lean.txt`, `verus.txt` y `python.txt` (las cifras
`verified` y `428/428`); las líneas totales son `wc -l` de los ficheros del solver; las de «sin comentarios
ni blancos» son un recuento propio con un script sencillo (no están en `results/`). Una auditoría a mano
de ambos solvers (otro revisor, distinto del juez) no halló trampas: ambos son voraces reales, con **el mismo algoritmo y
el mismo desempate en los tres lenguajes** de cada uno.

**Lo que se aprecia:**

1. **Probar cuesta mucho más que programar.** En Lean, la heurística de Haiku son 33 líneas y su prueba
   418 (unas 13 veces más); la de Hydrogen, 68 y 401 (~6 veces). La prueba de maximalidad de Haiku es la
   más larga de sus ficheros (`Maximal.lean`, 328 líneas en total).
2. **El verificador decide sin que nadie revise el código.** Con el voraz de Haiku o el de Hydrogen, la
   persona no ha leído ni una línea y sabe, con la fuerza de cada lenguaje, que la factibilidad se cumple
   para toda instancia (Lean, Verus) o en los 428 casos probados (Python).
3. **Lean y Verus no son lo mismo.** Haiku no probó la maximalidad en Verus: habría hecho falta un argumento
   de conteo (cada inserción usa un cliente distinto, así que el bucle de cota `step < n` no se agota) que
   Hydrogen sí hizo con una función `count_false` que mide los clientes sin visitar. Python no prueba nada:
   «428/428» es un recuento de ejemplos, no una demostración.
4. **Dos formas de probar «sin repetidos».** Haiku usa un invariante de **permutación**: en todo momento
   `rutas cerradas ++ sobrantes` es una permutación de los clientes iniciales, que son `Nodup`. Hydrogen
   parte la lista aplanada como `a ++ v :: b` al insertar un cliente nuevo.
5. **Las trampas técnicas aparecen en el camino**, y a veces el *juez* es el culpable (sección 5): Haiku
   evitó la recursión porque el primer juez rechazaba toda definición recursiva (falso positivo), y
   Hydrogen sustituyó un `inductive` de dos constructores por una `structure` con un campo `isNew : Bool`
   por otro falso positivo del juez.
6. **Calidad.** Ambos puntúan 20 en `tiny` (el óptimo), pero `tiny` es trivial. En una comprobación suelta
   de la auditoría (no guardada en `results/`), los dos solvers de Python dieron 30 en `p1.2.d` y 30 en
   `p1.3.e`, que coincide con la mejor solución conocida de ambas (`data/bks_chao.csv`). La maximalidad
   garantiza que no queda ningún cliente que quepa, pero no que la solución sea buena.

**Honestidad sobre Python.** En Python, el veredicto PASS significa «mypy `--strict` sin errores, CrossHair
sin contraejemplo dentro del límite, y 428/428 instancias factibles» (124 variantes de `tiny`, dos
instancias de Chao pasadas a enteros, dos aleatorias grandes y 300 de Hypothesis). No es una demostración:
el resumen lo escribe como `tests only, assumes a non-malicious solver`.

---

## 5. El juez también hay que verificarlo

Que un verificador diga «aceptado» solo significa algo si **lo que se le pasó** es lo que se cree. Para
juzgar un solver hay que **compilar y ejecutar código de otro**, y ahí hay trampas: cómo se esconde algo al
escáner, cómo se hace que el juez no compruebe lo que cree. Por eso el juez (`src/check_solver.py` +
`src/judge/*.py` + `src/lean/JudgeLean.lean`) está **congelado** y se ha puesto a prueba con revisores
adversarios, ronda a ronda, hasta tener 39 casos congelados (`src/judge_cases/`): 36 trucos que deben ser
**rechazados** y 3 casos legítimos que deben ser **aceptados**
(`results/spec/09_judge_cases_rejected.txt`).

### Los exploits, ronda a ronda (explicados sin tecnicismos)

| Ronda | Qué se encontró | La idea del truco | Cómo se cerró |
|---|---|---|---|
| r1 | **Comentarios que esconden código**: `// /*` ... `// */` o las cadenas `"/*"` ... `"*/"` | el quitacomentarios del juez cree que entre esas marcas hay un comentario; el compilador ve código real (por ejemplo, un `external_body` que devuelve una solución absurda) | un recorrido léxico en una pasada que entiende comentarios anidados y cadenas |
| r1 | **Macro en una línea** (`open ... in macro "theorem" ...`) | redefinir la palabra `theorem` en el arnés para que «pruebe» `True`; la regex solo miraba a principio de línea | quitar el anclaje: se busca la palabra en cualquier posición |
| r1 | `include ! (...)` con espacios y **`#[cfg(...)]`** | dos funciones `solve` con `#[cfg]`: Verus verifica una y se compila la otra; `--no-cheating` no lo ve | regex con espacios; `cfg` prohibido |
| r1 | `public import Lean` | importar la meta-programación para hacer trampa | lista blanca de importaciones |
| r2 | **Literal de byte `b'"'`** | el escáner cree que empieza una cadena y «borra» todo hasta la siguiente comilla: el resto del fichero queda invisible | entender `b'…'`, `c"…"` y `«…»`; lo sin respaldo semántico se busca también en el **texto crudo** |
| r2 | **`#eval` con efectos durante `lake build`** (el exploit más instructivo) | Lean ejecuta código al compilar; el solver sustituyó el comprobador del juez por uno falso que decía PROVED, y luego lo **restauró**: las huellas de antes y de después coincidían | no compilar nada que pueda ejecutarse al compilar; leer lo congelado a memoria **antes** de ejecutar el solver; ejecutar copias privadas; volver a comprobar el disco después |
| r2 | **Python parchea al juez** | usando `attrgetter` y `sys._getframe`, el solver alcanzó las variables del propio juez y reescribió la «copia privada» de la spec | el juez y el solver solo intercambian **texto JSON** entre dos procesos; el padre vuelve a comprobar con su copia |
| r2 | `«"»` y dos `import` en una línea | confundir al escáner con un nombre entre comillas latinas; colar `import Lean` tras uno permitido | saltar `«…»`; comprobar importaciones **semánticamente** en `JudgeLean.lean` |
| r3 | **`/**/` entre tokens** (`#[/**/cfg`, `include/**/!`) | al buscar solo en el texto crudo, un comentario vacío rompe el patrón de varios tokens | buscar en **los dos textos**, y preferir palabras sueltas (`cfg`) a patrones de varios tokens |
| r3 | **Alias de importación** (`Any as A`, `cast as c`) | apagar `mypy --strict` en Python con un nombre prohibido bajo otro nombre | comprobar el nombre importado, no solo el alias |
| r3 | `import/- -/Lean` y `run_tac` | el mismo truco del comentario vacío en Lean; `run_tac` ejecuta código al compilar | leer importaciones en los dos textos; `run_tac` prohibido |
| r3 | Menores: cadenas interpoladas `s!"…{…}…"` y `global feasible` dentro de una función | el escáner no entendía la interpolación; `global` reasigna un nombre de la spec desde dentro de una función | soporte de `s!`; `global`/`nonlocal` prohibidos; mensajes deduplicados |

| r4 | **`inductive` en `Prop` + cadenas crudas** (`r#"…"#`, comentario dentro de `s!"{…}"`) | la excepción para los dos auxiliares que genera Lean (`I.ctorIdx`, `I.ctorIdx._impl`) valía también para un tipo en `Prop`, donde Lean no los genera: el nombre quedaba libre para escribir a mano un `implemented_by` que ejecuta otra cosa; la cadena cruda escondía esas palabras al escáner. Puntuación 28 en `tiny`, cuyo óptimo es 20: solución infactible ACEPTADA | la excepción solo vale para tipos fuera de `Prop` con dos o más constructores y auxiliares que devuelven `Nat`; el escáner entiende las cadenas crudas y los comentarios dentro de `{…}`, y busca `unsafe` e `implemented_by` también en el texto crudo |
| r4 | **Identificadores crudos de Rust** (`#[r#path = "x.inc"] mod r#sub;`) | `r#path` es `path` para Rust, pero no para la regex; el fichero `.inc` no se escaneaba y guardaba un par `#[cfg]` | regex con `(r#)?` y **regla estructural**: en la carpeta del solver Verus no puede haber más fichero que `solver.rs` |
| r4 | `@no_type_check`, `@overload`, `match … case feasible:` | apagar `mypy` en un auxiliar; poner el contrato en un esbozo `@overload` y otro en el `solve` real; reasignar `feasible` con un patrón de `match` | nombres prohibidos; un solo `def solve`; `case` de un nombre de la spec rechazado |

Los hallazgos de las rondas 1 a 4 están cerrados en la ronda 5 (la que describe esta guía). Tras ella no
hubo otra revisión adversaria: el bucle se cerró ahí por decisión de los autores. Es razonable esperar que
un revisor decidido encuentre más huecos de este tipo (la lección de la sección siguiente); el modelo de
amenaza (errores honrados y trampas baratas) es el límite de lo que el juez promete.

(Los fallos menores de resumen —por ejemplo, que tras rechazar un solver el informe aún dijera «maximalidad
PROVED»— se corrigieron: ahora pone `not checked (mandatory check failed)`.)

### De listas negras de texto a comprobaciones semánticas

La lección de las cinco rondas: **una lista negra de palabras siempre tiene huecos.** Cada parche de
regex cierra un hueco, no la clase de huecos. El juez actual tiene capas que miran lo que el verificador
**entiende**, no lo que pone el texto:

- **Lean**: `JudgeLean.lean` es un metaprograma que carga el `.olean` del solver como datos y comprueba el
  enunciado **exacto** (`solve_correct : SolverCorrect solve`), los axiomas, y que ninguna declaración sea
  `unsafe`, `partial`, `implemented_by` o `extern` (salvo dos auxiliares generados por el compilador). Luego
  ejecuta `solve` en `tiny` para la puntuación (no la lee de un `#eval` de texto). Después, `leanchecker`
  repasa los módulos por el kernel.
- **Verus**: `verus --no-cheating` hace que sea el propio Verus quien rechace `assume`, `admit`,
  `external_body`, estén donde estén. Lo que Verus **no** ve (`cfg`, `exec_allows_no_decreases_clause`,
  `include!`…) lo cierra el escáner, en los dos textos.
- **Python**: el juez nunca importa el solver; las respuestas llegan por JSON desde un proceso hijo y el padre
  las comprueba con su propia copia de la spec.
- **En todas**: los ficheros congelados se leen a memoria antes de que corra código del solver, se
  ejecutan copias privadas, y el disco se vuelve a comprobar al terminar.

**Dos textos, no uno.** Un escáner que borra comentarios y cadenas es más preciso, pero un literal raro lo
desincroniza; uno que mira solo el texto crudo se salta con un comentario vacío. Lo que no tiene otra
barrera detrás se busca en los dos.

### Falsos positivos: un juez demasiado estricto también estorba

- **Recursión.** Lean genera para toda definición recursiva (también la estructural) un auxiliar
  `f._unsafe_rec` marcado `partial`, y el juez de la ronda 2 lo contaba como un `partial` escrito por el
  solver: **toda recursión quedaba prohibida**. Lo encontró un solver legítimo (Haiku), que lo esquivó con
  `List.foldl`. Arreglo: permitir ese nombre exacto, y rechazar toda constante `opaque` (lo que deja un
  `partial def` de verdad).
- **`inductive` de dos constructores.** Lean genera `I.ctorIdx` con `@[implemented_by I.ctorIdx._impl]`, y
  `_impl` es `unsafe`. El juez lo rechazaba; Hydrogen lo esquivó con `structure`. Arreglo: permitir
  **exactamente esos dos nombres**, y solo si `I` es un inductivo.
- **Lección:** cada excepción necesita un caso que deba **aceptarse** (`okrec`, `okinductive`,
  `okinterp`) además de los que deben rechazarse; y las excepciones se hacen por el **nombre generado exacto**
  y su forma, nunca relajando la regla.

### El modelo de amenaza final

El juez protege contra **errores honrados y trampas baratas** de una IA que escribe un solver (`sorry`,
`assume`, axiomas, `cfg`, macros, parches evidentes de la spec). **No** protege contra un atacante decidido
que ejecute código arbitrario: juzgar un solver implica compilar y ejecutar código no fiable (Lean ejecuta
código al compilar; CrossHair y los tests ejecutan el Python), y eso amplía la base de confianza a todo ese
proceso. Solo una **caja de arena** (un contenedor o una máquina aparte) lo cerraría, y no se dispone de
ninguna (se decidió no usar WSL ni contenedores). Está escrito en la cabecera de `check_solver.py`, en
cada veredicto (`Threat model: honest mistakes and cheap tricks, not a determined attacker (no sandbox).`) y,
para Python, en el resumen (`tests only, assumes a non-malicious solver`).

Es la otra cara de «el núcleo es pequeño y fiable»: el **núcleo** lo es, pero lo que lo rodea (compilar y
ejecutar) no.

---

## 6. Cómo lo usaría en la práctica para que una IA programe

**Patrón A — especificación grande + iteración pequeña (el que se ha hecho aquí).**
1. Un modelo grande escribe la especificación y su cordura (sobre una instancia concreta); una persona la
   revisa. Se congela por huella.
2. Un modelo pequeño escribe heurística y prueba, en bucle con el juez: lo lanza, lee el error del
   verificador (qué obligación falla y dónde), corrige. No toca la spec.
3. El juez da «aceptado» o «rechazado». La persona no lee el código.
Funciona, pero cuesta: de 40 a 80 minutos y de 500 a 800 líneas de Lean o de Verus por solver, y requiere
un juez cuidado (sección 5).

**Patrón B — verificador verificado + heurística sin verificar** (explicado, **no implementado como
tal**). En vez de probar la heurística, se prueba **solo un comprobador pequeño** de la spec y se ejecuta
sobre cada respuesta de la heurística, que puede ser rápida, en C++ o con aleatoriedad:

```text
respuesta = heurística(instancia)          # código sin verificar, el que sea
si comprobador_verificado(instancia, respuesta): usarla
si no: descartar / reintentar / usar un respaldo
```

Se garantiza que **cada respuesta que se usa es factible** (se paga en cada ejecución, barato), sin probar el
algoritmo. En este repo está la pieza central: `is_feasible` de `src/rust/demos/02_feasibility.rs`,
**demostrada** equivalente a `feasible` para toda entrada, y compilada y ejecutada sobre `tiny` en
`05_run_tiny.rs` (los cinco veredictos son los esperados). Falta enchufarla a una heurística sin verificar
y a instancias de Chao pasadas a enteros (el juez de Python usa `round(10·euclídea)`). Es mucho más barato
(`02_feasibility.rs` tiene unas 150 líneas, frente a 500+ del solver completo) y se pierde la garantía «para toda instancia, sin ejecutar».
Un comprobador independiente sin verificar ya existe en `TOP/` (`verify_routes`); la idea es que ese tipo
de comprobador pase a estar demostrado.

**Patrón C — validar la especificación contra soluciones conocidas** (siguiente paso). La mayor debilidad
es la spec, y tiene una prueba natural: que acepte las **mejores soluciones conocidas** de Chao y les dé
exactamente su puntuación. Si las rechazara, la spec sería demasiado estricta. Hace falta tener las rutas
(`data/bks_chao.csv` solo trae el valor de cada mejor solución) y pasar las distancias a enteros; el
zip de soluciones de PSOiA, que sí trae rutas (lo cuenta `TOP/docs/scratchpad.md`; la copia local está en
`TOP/ignore/`), y el `verify_routes` de `TOP/` serían el punto de partida.

**Reglas prácticas** (sacadas de este experimento): (1) revisar la spec a mano y probarla
con casos buenos **y malos**; (2) congelarla por huella; (3) que el enunciado esté en el arnés, no en el
solver; (4) leer **siempre** la lista de axiomas (`#print axioms`) y los avisos, no solo el código de salida;
(5) pedir que un juez nuevo se ponga a prueba con trucos antes de fiarse; (6) no confundir «verificado» con
«bueno».

---

## 7. Cómo ejecutar cada cosa y qué leer en qué orden

**Instalación local** (nada global: todo en `ignore/tools/` y `.venv/`; para desinstalar se borran las dos
carpetas). Detalle en el [`README.md`](../README.md).

```powershell
cd verifTOP
uv sync
powershell -ExecutionPolicy Bypass -File src\install_tools.ps1   # Lean, Rust 1.100.1 y Verus (~4 GB)
. src\env.ps1                                                      # por sesión; en Git Bash: source src/env.sh
```

**Runners** (desde `verifTOP/`; todos activan ellos mismos las herramientas de `ignore/tools/`). Cada uno
guarda la salida literal en `results/<carpeta>/` y devuelve 0 solo si **todo** sale como se esperaba:

| Comando | Qué hace | Tiempo |
|---|---|---|
| `uv run python src/run_python.py` | peldaños 1–4 y sus parejas con fallo | ~1 min |
| `uv run python src/run_verus.py` | peldaño 5 | ~30 s |
| `uv run python src/run_lean.py` | peldaño 6 | ~1 min |
| `uv run python src/run_spec.py` | cordura de la spec, solvers de referencia y los 39 casos del juez | ~11 min |
| `uv run python src/check_solver.py haiku` (o `hydrogen`, `empty`) | **el juez** sobre un solver (`--lang`, `--out` opcionales) | ~2 min |
| `uv run python src/check_spec.py` | ¿cambió algo congelado? (`--freeze` recongela, solo tras revisar) | <1 s |

Estos comandos usan mucha memoria (Lean, Verus y CrossHair a la vez); **ejecútalos de uno en uno**.

**Orden de lectura sugerido:**
1. Esta guía, secciones 1 y 2.
2. `src/lean/Veriftop/Spec.lean` y `SpecSanity.lean` (sección 3), con `results/spec/summary.txt` al lado.
3. Los peldaños: `src/python/01..04`, `src/rust/demos/01..05`, `src/lean/Veriftop/Demo/*.lean`, cada uno
   junto a su pareja con fallo y su salida en `results/`.
4. Un solver: `src/lean/Veriftop/SolverHaiku/Greedy.lean` (heurística de 33 líneas), luego `Feasible.lean`
   (la prueba); compárelo con `src/python/solver_haiku.py` (la misma idea sin prueba).
5. El juez: `src/check_solver.py`, `src/judge/`, `src/lean/JudgeLean.lean` y `src/judge_cases/` (cada caso
   explica en su cabecera qué truco usa y qué barrera lo para).

---

## 8. Glosario

- **Especificación (spec)**: definición matemática de qué es una respuesta correcta. Aquí, `Spec.lean`.
- **Prueba / demostración**: argumento que el verificador comprueba paso a paso. No es un test.
- **Kernel (núcleo)**: la parte pequeña de Lean que comprueba cada paso de una prueba. Es lo único de lo que
  hay que fiarse (junto con la spec).
- **Lean 4**: asistente de demostración y lenguaje de programación. Las pruebas son programas.
- **Verus**: verificador de Rust: funciones con contratos que z3 demuestra.
- **SMT / z3**: *Satisfiability Modulo Theories*. z3 decide si una fórmula tiene solución. «`unsat` de la
  negación» = demostración.
- **Contrato** (`requires`/`ensures`, `pre:`/`post:`): lo que una función exige y lo que promete.
- **Invariante de bucle**: afirmación que se cumple al entrar en cada vuelta; sirve para razonar sobre el
  bucle.
- **`decreases`**: expresión que baja en cada vuelta/llamada, y prueba que el código termina.
- **Trigger**: pista que dice a z3 cuándo usar un cuantificador; Verus los elige o los pide.
- **`sorry`**: «ya lo demostraré»; compila con un aviso, no es una prueba. Deja el axioma `sorryAx`.
- **`axiom`**: afirmar algo sin demostrar. Solo se aceptan `propext`, `Classical.choice` y `Quot.sound`.
- **`native_decide`**: cálculo con código compilado, no con el kernel; añade un axioma propio.
- **`#print axioms`**: lista de los axiomas que usa un teorema; sirve para comprobar que no hay trampas.
- **`leanchecker`**: vuelve a pasar los módulos compilados por el kernel.
- **`decide`**: táctica de Lean que evalúa una afirmación decidible; su resultado es una prueba.
- **Base de confianza**: lo que hay que creer para aceptar un veredicto (kernel, Verus + z3 + rustc, la spec,
  el juez, la máquina).
- **Cordura (sanity check)**: comprobar que la spec acepta lo bueno y rechaza lo malo en un caso concreto.
- **Huella (hash)**: SHA-256 de los ficheros congelados; cualquier cambio se detecta.
- **Shrinking**: Hypothesis reduce un contraejemplo al más pequeño posible.
- **Ejecución simbólica**: ejecutar el programa con valores simbólicos (z3) en lugar de concretos.
- **Factible / maximal / óptimo**: cumple las reglas / no queda ningún cliente que quepa / no hay una
  solución mejor. Cada uno es más fuerte que el anterior.
- **Modelo de amenaza**: contra qué se defiende el juez (errores honrados y trampas baratas) y contra qué no
  (un atacante decidido, que exigiría una caja de arena).
