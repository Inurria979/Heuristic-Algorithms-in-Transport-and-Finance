# Qué es realmente la verificación formal

Documento para entender la idea, no para entregar. La [guía](guia_verificacion_formal.md) explica el
experimento de `verifTOP/` pieza a pieza (spec congelada, juez, solvers de las IAs). Este documento va un
paso antes: **qué es una verificación formal, por qué funciona y dónde se acaba**. El TOP sale solo como
ejemplo. Al final hay preguntas para comprobar que se ha entendido.

Se da por sabido programar y saber qué es una heurística. No hace falta saber Lean ni lógica.

---

## 1. La idea en una frase

> **Verificar formalmente un programa es demostrar, como se demuestra un teorema de matemáticas, que
> cumple una especificación para *todas* las entradas posibles, y que esa demostración la compruebe un
> programa.**

Cada parte de la frase importa:

- **«demostrar»**: no es probar con ejemplos. Es un razonamiento que cubre todos los casos a la vez.
- **«una especificación»**: siempre se verifica *contra algo*. Sin un enunciado de qué es «correcto», no
  hay nada que verificar. El programa no es «correcto» a secas: es correcto *respecto a* esa spec.
- **«todas las entradas»**: infinitas instancias del TOP, de cualquier tamaño, con cualquier matriz de
  distancias. No solo las 387 de Chao.
- **«que la compruebe un programa»**: la demostración no la cree una persona porque «suena bien». La
  revisa un programa pequeño y tonto que mira paso a paso que cada regla se aplicó bien.

## 2. Por qué no bastan los tests

Un test dice: «para esta entrada, la salida está bien». Mil tests dicen lo mismo mil veces. Pero el número
de instancias del TOP es infinito, así que, por muchos tests que haya, la proporción probada es cero.
Dijkstra lo resumió así: *los tests pueden mostrar que hay errores, nunca que no los hay*.

Ejemplo real de `verifTOP/` (la demo `bugs/01_route_length_bug.rs`): una función que calcula la longitud de
una ruta sumando tramo a tramo y **olvida el último tramo**, del último cliente al depósito final. Si en los
tests el último cliente está cerca del depósito, el error apenas se nota: la longitud sale un poco corta y
nadie sospecha. Pero una ruta que el código cree que cabe en `tmax` puede no caber, y el solver devolvería
soluciones infactibles en ciertas instancias.

Con verificación formal no hace falta tener suerte con la instancia: el verificador intenta demostrar
«lo que devuelve la función = la longitud según la spec» y **no puede**, y dice dónde. Lean lo cuenta así
(`results/lean/06_bug_LengthForgetsLastLeg.txt`):

```text
error: omega could not prove the goal:
a possible counterexample may satisfy the constraints
  a ≥ 1
where
 a := ↑(distOf inst prev (finish inst))
```

Es decir: «no puedo demostrarlo; falla en cuanto la distancia del último nodo al depósito final sea ≥ 1».
Ha encontrado el error **sin ejecutar el programa** con ninguna instancia.

## 3. Los tres ingredientes

Toda verificación formal, en cualquier herramienta, tiene estas tres cosas:

| Ingrediente | Pregunta que responde | En el TOP |
|---|---|---|
| **Especificación** | ¿Qué quiere decir «correcto»? | «Como mucho `m` rutas; cada una empieza y acaba en los depósitos, solo visita clientes y mide ≤ `tmax`; ningún cliente se repite» |
| **Programa** | ¿Qué hace el código? | la heurística voraz de inserción |
| **Demostración** | ¿Por qué el programa cumple la especificación? | «cada inserción comprueba `tmax` antes de insertar; un cliente insertado se quita de los pendientes, así que no puede volver a entrar…», escrito con todo detalle |

Y una cuarta pieza que no se escribe: el **verificador** (el *kernel* de Lean, o Verus + z3), que comprueba
la demostración.

Lo más importante de esta tabla es que **la especificación y el programa son cosas distintas y deben
serlo**. La spec dice *qué* (una propiedad: «es factible»); el programa dice *cómo* (un algoritmo). Una
spec del TOP no menciona inserciones, ni voraces, ni 2-opt. Por eso una sola spec vale para cualquier
heurística: la voraz de Haiku y la de Hydrogen son distintas y cumplen la misma spec.

Si la spec fuera «hace lo que hace este código», no se habría verificado nada: se habría comparado el
código consigo mismo.

## 4. ¿Qué es una demostración para un ordenador?

En matemáticas de papel, una demostración es un texto que convence a un lector experto. Se salta pasos
«obvios». Un ordenador no entiende «obvio», así que una demostración formal es una **cadena de pasos muy
pequeños**, cada uno justificado por una regla de lógica fija, por ejemplo:

- si sé `A` y sé `A → B`, entonces sé `B`;
- si una propiedad vale para la lista vacía y, cuando vale para una lista, vale también al añadirle un
  elemento, entonces vale para **todas** las listas (inducción);
- `3 + 4 = 7` (calcular).

El verificador solo comprueba que cada paso es una de esas reglas aplicada bien. No piensa, no busca, no
opina. Por eso se puede confiar en él: el *kernel* de Lean es un programa pequeño, revisado por mucha gente,
que hace siempre lo mismo.

### Comprobar es fácil; encontrar es difícil

Esta es la idea que más ayuda, y desde las heurísticas resulta familiar:

- **Encontrar** la solución óptima de una instancia del TOP es muy difícil (NP-difícil).
  **Comprobar** que una solución dada es factible es trivial: se suman distancias y se compara con `tmax`.
- Igual, **encontrar** una demostración es difícil (lo hace una persona o una IA, tanteando, durante horas).
  **Comprobar** una demostración ya escrita es mecánico y rápido.

La verificación formal se apoya en esa asimetría. Quien escribe la prueba puede ser poco fiable (una IA
que alucina, un becario con prisa): da igual, porque si la prueba tiene un paso falso, el verificador la
rechaza. **No hay que fiarse de quien demuestra, solo del que comprueba.** Esto es lo que hace atractiva la
idea para programar con IAs (sección 9).

## 5. Cómo se cubren infinitos casos con unas pocas líneas: la inducción

Parece magia que 20 líneas cubran todas las rutas de todas las longitudes. El truco es la inducción, la
misma de la escuela. Ejemplo de `src/lean/Veriftop/Demo/Removal.lean`:

> **Lema.** Si las distancias cumplen la desigualdad triangular, `d(a,b) ≤ d(a,x) + d(x,b)`, quitar un
> cliente de una ruta no la hace más larga.

La demostración, en castellano, mira qué hay **antes** del cliente `x` que se quita:

1. **No hay nada antes** (`x` va el primero): al quitarlo desaparece un tramo y no se añade ninguno. Más corta.
2. **Hay un solo nodo `a` antes**: `a → x → b` pasa a ser `a → b`, y por la desigualdad triangular el atajo
   no es más largo. Aquí, y solo aquí, se usa la hipótesis.
3. **Hay `a`, `c` y más cosas antes**: el primer tramo `a → c` no cambia; el resto de la ruta es una ruta
   más corta a la que se le quita `x`, y **para esa ya está demostrado** (hipótesis de inducción).

El caso 3 es la clave: no hace falta tratar rutas de 5, 50 o 5000 clientes; cada una se reduce a una más
corta, hasta llegar al caso 1 o 2. Tres casos cubren infinitas rutas.

Y la hipótesis no es decoración. Sin desigualdad triangular, el lema es **falso**, y z3 da el contraejemplo
(`results/python/04_proofs_z3_bug.txt`): ruta `0, 1, 2, 3` con `d(0,1) = d(1,2) = d(2,3) = 0` y `d(0,2) = 1`.
Quitar el cliente 1 alarga la ruta en 1. Algo que «es obvio» resulta falso en un caso raro: exactamente el
tipo de error que los tests no ven y la verificación sí.

## 6. Invariantes: cómo se demuestra un bucle

Los programas reales tienen bucles, no recursión de libro. Para demostrar un bucle se escribe un
**invariante**: una afirmación que es cierta antes de empezar, que cada vuelta conserva y que, al salir,
da lo que se quería.

En la función de longitud de ruta (`src/rust/demos/01_route_length.rs`), el invariante dice, en castellano:

> «Después de `i` vueltas, `total` es exactamente la longitud, según la spec, del camino desde el depósito
> hasta el cliente `i`, y `prev` es el último nodo de ese camino.»

- Antes de empezar (`i = 0`): el camino es solo el depósito, de longitud 0. Cierto.
- Cada vuelta suma `d(prev, r[i])`: el camino crece un tramo y `total` crece lo mismo. Sigue siendo cierto.
- Al salir (`i = r.len()`): `total` es la longitud hasta el último cliente. **Falta el tramo de vuelta
  al depósito**, y la spec lo incluye. En la versión buena se suma después del bucle y Verus acepta; en la
  versión con fallo no se suma, y Verus dice `postcondition not satisfied`.

Es la misma inducción del apartado anterior, aplicada a las vueltas del bucle. Además, Verus exige un
`decreases` (algo que baja en cada vuelta, aquí `r.len() - i`) para demostrar que el bucle **termina**.

### ¿Por qué no lo hace todo el verificador solo?

Porque es imposible en general. Turing demostró que ningún programa puede decidir, para cualquier programa,
si termina; y el teorema de Rice extiende eso a casi cualquier propiedad interesante del comportamiento de
un programa. Así que **no puede existir** un verificador que, dado cualquier código y cualquier spec, diga
siempre «sí» o «no» por sí solo.

La salida es repartir el trabajo: la persona (o la IA) aporta lo creativo, como invariantes, lemas
auxiliares o qué inducción hacer, y la máquina comprueba y rellena lo rutinario. Las herramientas se
diferencian en cuánto rellenan solas.

## 7. Las familias de herramientas, de más automática a más expresiva

| Familia | Qué hace | Cuánta ayuda pide | Ejemplos (en `verifTOP/`) |
|---|---|---|---|
| **Sistemas de tipos** | comprueba que los datos encajan (no sumar un texto a un número) | ninguna | mypy `--strict` |
| **Tests de propiedades** | genera cientos de entradas al azar y busca un contraejemplo | escribir la propiedad | Hypothesis |
| **Ejecución simbólica** | ejecuta con valores «x» en lugar de números y busca un camino que falle | contratos | CrossHair |
| **Solvers SMT** | deciden automáticamente fórmulas de lógica con aritmética | modelar el problema como fórmula | z3 |
| **Verificación deductiva** | el código real lleva anotado `requires`/`ensures`/invariantes; un SMT demuestra cada paso | invariantes y lemas | Verus (también Dafny) |
| **Asistentes de demostración** | todo se demuestra con pasos explícitos (con ayudas automáticas), en una lógica muy potente | la demostración entera | Lean 4 (también Rocq/Coq, Isabelle) |

Las dos primeras **no son verificación formal** en sentido estricto: no demuestran nada para todas las
entradas (los tipos sí, pero de propiedades muy pobres). Están en el repo como peldaños para ver la
diferencia. Hay otra familia que el repo no usa: el **model checking** (TLA+, SPIN), que explora todos los
estados de un sistema finito, muy usado en protocolos y sistemas distribuidos.

El intercambio general:

- **Más automático = menos expresivo.** z3 demuestra solo el lema de quitar un cliente para rutas de 4
  clientes (longitud fija), en 2 segundos y sin ayuda. Para *todas* las longitudes hace falta inducción, y
  eso ya no lo hace solo.
- **Más expresivo = más trabajo.** Lean demuestra cualquier cosa que se pueda demostrar en matemáticas,
  pero alguien tiene que escribir la demostración. En `verifTOP/`, la heurística de Haiku son 33 líneas y
  su prueba, 418.

### SMT en una idea: demostrar buscando un contraejemplo

z3 no «razona»: busca. Para demostrar `P`, se le pide que encuentre un caso donde `P` sea falso. Si responde
`unsat` (no existe ningún caso así), `P` es cierto para todo. Si responde `sat`, da el contraejemplo. Es
como una búsqueda exhaustiva, pero sobre fórmulas, con técnicas que descartan regiones enteras sin
recorrerlas. Verus usa z3 por debajo: traduce cada paso del código Rust a una fórmula y le pregunta si
puede fallar.

### Lean en una idea: las demostraciones son programas

En Lean, un teorema es un **tipo** y su demostración es un **valor de ese tipo** (la correspondencia de
Curry–Howard). Comprobar la demostración es lo mismo que comprobar que el valor tiene ese tipo: el
*kernel* es, en el fondo, un comprobador de tipos muy estricto. Por eso Lean puede tener a la vez un
lenguaje de programación (la heurística) y las pruebas sobre ella en el mismo fichero:

```lean
def solve (_inst : Instance) : Solution := []           -- el programa

theorem solve_correct : SolverCorrect solve := by       -- el teorema (un tipo)...
  intro inst _
  simp [solve, Feasible]                                 -- ...y su prueba (un valor de ese tipo)
```

Hay dos «puertas traseras» que conviene conocer, porque el juez de `verifTOP/` las vigila:

- `sorry`: «créeme, esto está demostrado». Compila con un aviso. Es un hueco en la prueba.
- `axiom` / `native_decide`: añadir supuestos nuevos, o fiarse del compilador en lugar del *kernel*. Se
  detectan con `#print axioms`, que lista de qué depende un teorema.

Si un teorema no depende más que de los tres axiomas estándar de Lean, está demostrado de verdad.

## 8. Qué significa exactamente «verificado» (y qué no)

Un programa verificado es correcto **respecto a una spec, bajo unos supuestos, confiando en unas
herramientas**. Las tres cosas pueden fallar:

1. **La spec puede estar mal o ser débil.** El solver que devuelve `[]` (ninguna ruta) cumple la spec del
   TOP: cero rutas es factible. Está verificado, y no sirve para nada. La factibilidad no dice nada de la
   calidad; por eso `verifTOP/` añadió un segundo teorema, `SolverMaximal` («no queda ningún cliente que
   quepa»), que tampoco es optimalidad. Ninguna herramienta puede decir si la spec es la que tenías en la
   cabeza: eso solo lo puede decir una persona leyéndola.
2. **Los supuestos pueden no cumplirse.** El lema de quitar un cliente vale *si hay desigualdad
   triangular*. Verus supone `n ≤ 1000` y distancias ≤ 10⁶ para que no desborden los enteros. Si la
   instancia real no cumple eso, el teorema no dice nada de ella.
3. **Lo que no se verifica.** Leer el fichero de la instancia, el sistema operativo, el hardware, el
   compilador (salvo que también esté verificado). Y el tiempo de ejecución: un programa verificado puede
   tardar un año.
4. **La base de confianza.** Hay que fiarse del verificador. El *kernel* de Lean es pequeño; Verus + z3 +
   rustc son bastante más grandes. Cuanto más pequeño, mejor.

Por eso, en la práctica, **el trabajo humano se desplaza de revisar el código a revisar la spec**. En
`verifTOP/`, la spec en Lean son unas 60 líneas de código (152 con comentarios); la heurística y la prueba
de cada solver, unas 500 por lenguaje. Lo que la persona tiene que leer es lo pequeño.

## 9. Por qué interesa para programar con IAs

Juntando las piezas:

- La IA escribe **programa y demostración**. Es trabajo largo, de detalle y de prueba y error: lo que
  una IA hace sin cansarse.
- El verificador comprueba sin fiarse de la IA (sección 4). Si la IA alucina un paso, la prueba no pasa.
  No hay que leer su código.
- El verificador da un mensaje preciso («falla aquí, con este contraejemplo»), que es justo lo que la IA
  necesita para corregir en la siguiente vuelta.
- La persona revisa solo la spec.

El riesgo es el mismo de la sección 8, pero más grave: una IA que debe «hacer que verifique» buscará el
camino más corto, y si la spec tiene un hueco, lo usará (devolver `[]`, meter un `sorry`, añadir un `axiom`,
editar la spec). Es la ley de Goodhart: cuando una medida se convierte en objetivo, deja de ser una buena
medida. Por eso en `verifTOP/` la spec está **congelada por huella** (si se toca un solo byte, el juez lo
ve) y el juez busca las puertas traseras. Y el propio juez es código, así que también hubo que ponerlo a
prueba (sección 5 de la guía: cinco rondas de exploits).

Lo que se vio en el experimento:

- Dos modelos pequeños (Claude Haiku y Gemini Hydrogen) escribieron una heurística voraz **y** su
  demostración de factibilidad en Lean y en Verus, sin poder tocar la spec. Las dos pasaron.
- Demostrar costó mucho más que programar: de 6 a 13 veces más líneas de prueba que de heurística en Lean.
- No todo sale: Haiku no consiguió demostrar la maximalidad en Verus (hacía falta un argumento de conteo).
  Eso es un resultado honesto, no un fallo del método: el verificador no la aceptó a medias.

## 10. Dónde se usa de verdad

Para situar el tamaño de la cosa, algunos casos conocidos:

- **CompCert**: un compilador de C demostrado correcto en Coq (el código generado hace lo que dice el C).
  En una campaña de pruebas aleatorias que encontró cientos de errores en GCC y LLVM, en su parte
  verificada no se encontró ninguno.
- **seL4**: un micronúcleo de sistema operativo con demostración en Isabelle/HOL de que su código C cumple
  su especificación. Se usa en sistemas críticos.
- **Intel**, tras el error de división del Pentium (1994), empezó a verificar formalmente sus unidades de
  coma flotante.
- **Amazon Web Services** usa TLA+ para diseños de sistemas distribuidos y solvers SMT para comprobar
  políticas de permisos.
- **Matemáticas**: el teorema de los cuatro colores (Coq) y la conjetura de Kepler (proyecto Flyspeck)
  tienen demostraciones comprobadas por máquina; Lean tiene una biblioteca enorme, Mathlib.

El patrón común: se usa donde un error es muy caro y la especificación se puede escribir con precisión.
Para una heurística de un máster no compensa en coste; `verifTOP/` existe para entender la idea, no porque
el TOP lo necesite.

## 11. Resumen en cinco líneas

1. Verificar = demostrar que el código cumple una spec para **todas** las entradas, con una prueba que
   comprueba una máquina.
2. La spec dice *qué*, el código *cómo*, la prueba *por qué*; el verificador solo comprueba la prueba.
3. Comprobar una prueba es fácil aunque encontrarla sea difícil: por eso no hay que fiarse de quien la escribe.
4. La inducción y los invariantes son lo que permite cubrir infinitos casos con pocas líneas.
5. «Verificado» nunca es más fuerte que la spec y los supuestos: el trabajo humano pasa a revisar la spec.

## 12. Preguntas para comprobar que se ha entendido

Respuestas debajo de cada una, para taparlas al leer.

1. **¿Un solver que pasa 10 000 tests está verificado?**
   No. Los tests cubren 10 000 entradas de infinitas. Verificado es tener una demostración para todas.
2. **El solver vacío está verificado. ¿Qué falla, el verificador o la spec?**
   Ninguno: la spec pide factibilidad, y `[]` es factible. Lo que falta es pedir algo más (calidad), y eso
   lo decide la persona al escribir la spec.
3. **¿Por qué da igual que la prueba la escriba una IA poco fiable?**
   Porque el verificador comprueba cada paso. Una prueba con un paso falso no pasa. Solo hay que fiarse del
   verificador (y de la spec).
4. **¿Por qué z3 solo demuestra el lema de quitar un cliente para rutas de 4 clientes, y Lean para todas?**
   Porque para todas las longitudes hace falta inducción, y los solvers SMT no la hacen solos. En Lean la
   inducción se escribe a mano.
5. **¿Qué es un invariante de bucle?**
   Una afirmación cierta antes del bucle que cada vuelta conserva, y que al salir implica el resultado.
   Es una inducción sobre las vueltas.
6. **¿Por qué no existe un verificador que lo haga todo solo?**
   Porque decidir propiedades del comportamiento de programas arbitrarios es indecidible (Turing, Rice).
   Hace falta que alguien aporte invariantes y lemas.
7. **Un teorema de Lean compila con un aviso. ¿Está demostrado?**
   Probablemente no: el aviso típico es un `sorry`. Hay que mirar `#print axioms`.
8. **Si la spec se congela, ¿qué gana la persona?**
   Que la IA no puede «aprobar» cambiando el enunciado. Solo puede aprobar cumpliéndolo.

---

**Para seguir:** la [guía](guia_verificacion_formal.md), sección 1 (las cuatro piezas con código real),
sección 2 (las seis herramientas, cada una con su versión con fallo y la salida literal) y sección 3
(recorrido por `Spec.lean`, que es lo que queda por revisar a mano).
