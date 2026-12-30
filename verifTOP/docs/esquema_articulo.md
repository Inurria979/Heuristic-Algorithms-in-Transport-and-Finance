# Esquema del artículo de verifTOP (PDF, 3 páginas)

> Guion interno. No hay enunciado del profesor: es un experimento propio de los autores. Los requisitos son la petición del
> usuario y sus precisiones del 30-12-2026, que mandan sobre README, guía y scratchpad.

**Título:** *Formal Verification of the Team Orienteering Problem: Sharing the Work between Person, AI and Proof Checker*

**Tema:** el reparto del trabajo entre la persona, la IA generativa y el verificador. La heurística es solo el ejemplo.

## Requisito → dónde se cubre

| Requisito (petición del usuario) | Dónde se cubre |
|---|---|
| «Crea un artículo similar a los demás» | Todo: 3 páginas A4, `plantilla.tex`, inglés británico, dos tablas y una figura (listado) |
| «Realizado simplemente para entender la verificación formal» | Línea de autores, abstract, §1 y §6 |
| «Los autores piensan que con el uso de la IA […] puede ser útil» (opinión, no resultado) | Abstract, §1, §6 |
| «Permite demostrar matemáticamente un lema» | §1; §2, *Proof* (lema de quitar un cliente) |
| «La especificación la revisé yo en su momento. El resto del código no» | Abstract; Tabla 1; §5, *What the trust covers* |
| «El punto fuerte: el humano solo tiene que revisar la especificación» | Abstract; §1; §5, *What the person reads*; §6 |
| «Haiku o Hydrogen […] lo que hicieron fue el código encargado de resolver el problema» | §1 (la IA no resuelve ninguna instancia: escribe el *solver*); §4 define «the Haiku solver» y «the Hydrogen solver»; Tabla 2; §5; §6 |
| «Modelos más baratos para las partes que no son críticas» | §3, *The criterion* y Tabla 1 |
| «No tanto la metodología de la heurística sino el trabajo con la IA generativa y el humano» | Título, §1, §3 (sección central); los solvers, en pocas frases de §4 |
| «Modelos baratos u open source (también caros) sin perder la confianza» | §3, *The guarantee does not depend on the model*; §5; §6 |

## Presupuesto

| Sección | Espacio |
|---|---|
| Título y abstract | 0,3 pág. |
| 1 Introduction | 0,25 pág. |
| 2 What is proved | 0,5 pág. + Figura 1 |
| 3 Division of labour (criterio, flujo de trabajo, independencia del modelo) | 0,4 pág. + Tabla 1 |
| 4 Implementation | 0,25 pág. |
| 5 Results | 0,45 pág. + Tabla 2 |
| 6 Conclusions, code availability, referencias | 0,3 pág. |

## Mensajes clave

1. La IA escribe heurística y demostración, el verificador comprueba y la persona solo escribe o revisa la especificación.
2. Una parte no es crítica cuando un error en ella no puede pasar inadvertido, porque el verificador la rechaza: ahí bastan modelos
   baratos. La especificación y el juez son críticos porque nada los comprueba detrás.
3. La garantía no depende de quién escribe la prueba (modelo barato, caro o abierto). Con abiertos es lo esperado, no lo medido.
4. Lo que lee la persona no crece con el código: 61 líneas frente a 451 y 469.
5. La confianza cubre lo especificado y lo demostrado (Lean y Verus, no Python), y descansa en el verificador y en el juez.
6. Factible no es bueno: el solver vacío también está verificado.
7. Dos modelos y un intento cada uno: demostración, no benchmark. La utilidad es opinión de los autores.

**Terminología fija:** escribir código y demostraciones, sujeto el modelo (*Haiku*, *Hydrogen*); construir rutas, obtener premio o pasar
tests, sujeto el programa (*the Haiku solver*, *the Hydrogen solver*). z3 es «automatic prover», no *solver*.

## Cifras y fuentes

| Dato | Valor | Fuente |
|---|---|---|
| Quién revisó qué | Las tres especificaciones (Lean, Verus y Python): uno de los autores. Resto del código: ninguna persona | Comunicación del autor, 30-12-2026 («revisé todas las especificaciones») |
| Autoría de la spec y del juez | Claude Opus; revisiones adversarias, sobre todo de Gemini 4 Neon High (la r2, un revisor de Claude) | `ignore/orquestador/plan.md` (tareas y registro); guía, §4 |
| Autoría de las demos de herramientas | Claude Sonnet; revisión de Gemini Neon Medium | `ignore/orquestador/plan.md` |
| Autoría de los solvers | Claude Haiku (esfuerzo xhigh) y Gemini 4 Hydrogen High; un intento cada uno | Guía, §4; `plan.md` |
| Instancia `tiny` | 6 nodos, m=2, límite 14, óptimo 20 | `data/tiny.txt` |
| Líneas de la spec | 61 sin comentarios ni blancos (152 en total; incluye las instancias `Decidable`) | Recuento propio sobre `src/lean/Veriftop/Spec.lean` (`ignore/paper_loop/tmp/count_lines.py`) |
| Líneas de la gemela de Verus | 97 sin comentarios ni blancos | Mismo criterio, sobre `src/rust/spec.rs` |
| Líneas Lean de Haiku | 33 de heurística (`Greedy.lean`) / 418 de prueba (`Feasible.lean` 134 + `Maximal.lean` 284); suma 451 | Mismo recuento; sin las 3 líneas de importaciones de `SolverHaiku.lean` |
| Líneas Lean de Hydrogen | 68 (hasta `solve`) / 401; suma 469 | Mismo recuento sobre `SolverHydrogen.lean` |
| «over 7 times as many» | 451/61 = 7,4; 469/61 = 7,7 | Cálculo |
| 13 y 6 líneas de prueba por línea | 418/33 = 12,7; 401/68 = 5,9 | Cálculo |
| Lema sin desigualdad triangular | camino 0,1,2,3; de 0 a 1 | `results/python/04_proofs_z3_bug.txt` |
| Lema demostrado por inducción, tres casos | — | `src/lean/Veriftop/Demo/Removal.lean` |
| CrossHair no halla en 40 s el fallo que Hypothesis halla en ~1 s | 40 s / ~1 s | Cabecera de `src/python/03_contracts_crosshair.py` (observación anotada, sin salida en `results/`) |
| Error de la Figura 1(b) | literal | `results/lean/06_bug_LengthForgetsLastLeg.txt`; código en `src/lean/Bugs/LengthForgetsLastLeg.lean` |
| Factibilidad, maximalidad, 428/428, 20 en `tiny` | Tabla 2 | `results/solvers/{haiku,hydrogen}/summary.txt` |
| Solver vacío: 428/428 factible, 201/428 maximal, 0 puntos | Tabla 2 | `results/spec/07_judge_empty_accepted.txt`; `results/spec/solver_empty/python.txt` |
| Cotas de Verus: n ≤ 1000, valores ≤ 10⁶ | — | `src/rust/spec.rs` (`wf`) |
| Invariante de Haiku (reordenación de los clientes) | — | `src/lean/Veriftop/SolverHaiku/Feasible.lean` |
| Juez: 36 rechazados y 3 aceptados | 39 casos | `results/spec/09_judge_cases_rejected.txt` |
| Cuatro rondas de revisión del juez, todas con trucos aceptados; la versión final (r5) no se volvió a revisar | — | `ignore/orquestador/plan.md` (registro); guía, «Estado final» y §5 |
| Encargo a los modelos pequeños (voraz sugerida, comprobar cada inserción, solver vacío como modelo) | — | `ignore/code_loop/solver-{haiku,hydrogen}/prompt_escritor_r1.md` |
| Auditoría de los dos solvers por otro modelo, sin trampas | — | `ignore/code_loop/auditoria-solvers/revision_r1.md` |
| Base de confianza de Verus: Verus, z3 y rustc | — | `src/rust/spec.rs` (cabecera); guía, §1.5 |
| Siete soluciones infactibles, una regla cada una | 7 | `results/spec/06_python_spec.txt` |
| Contenido de los 428 tests | variantes de `tiny`, `p1.2.d`, `p1.3.e`, aleatorias | `src/judge/python_judge.py`; guía, §4 |
| Argumento de conteo que le faltó a Haiku | — | Guía, §4 |

## Figuras y tablas

- **Tabla 1** (principal): papeles (pieza, quién la escribe, quién la comprueba, si la lee una persona, si es crítica).
- **Tabla 2:** qué demostró cada solver (Haiku, Hydrogen y el vacío).
- **Figura 1** (listado, sin PNG): (a) núcleo de `Spec.lean` y el solver vacío con su prueba; (b) función con fallo y salida de Lean.
- La tabla de las seis herramientas se quitó por espacio y por el cambio de enfoque; queda un párrafo en §4.

## Referencias

Lean 4, Verus, Z3 y Dijkstra: datos comprobados en la web el 30-12-2026 (`notas_usuario.md`); no hay PDF en `docs/`. Chao et al. (1996):
entrada de `TOP/docs/Team Orienteering Problem.tex`.

## Pendiente

- `plan.md` atribuye las rondas 1–4 del juez a Opus y la 5 a «la sesión principal», sin decir el modelo; por eso la Tabla 1 pone
  «mainly Claude Opus».
- No hay costes medidos ni modelos abiertos probados: el artículo lo dice.
- No se citan por no estar en `results/`: los minutos de cada intento (~41 y ~83) y los 30 puntos en `p1.2.d` y `p1.3.e`. Tampoco se
  dan tiempos de verificación: `results/` no guarda los de los solvers ni el equipo.
