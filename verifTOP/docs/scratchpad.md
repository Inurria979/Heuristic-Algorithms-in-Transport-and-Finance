# verifTOP — scratchpad de traspaso (20-12-2026, cerrado)

Notas internas, en español, para retomar el subproyecto. Leer antes: `README.md` (inglés, resumen),
`docs/guia_verificacion_formal.md` (la explicación completa) y `CLAUDE.md` (reglas del subproyecto).

## 1. Qué es y estado

Experimento **propio** (no del máster) para entender la verificación formal y por qué sirve para que una IA
programe: la TOP escrita como especificación en Lean 4, Rust + Verus y Python; seis herramientas de fuerza
creciente (mypy, Hypothesis, CrossHair, z3, Verus, Lean); y dos modelos pequeños (Claude Haiku xhigh, Gemini 4
Hydrogen High) que escriben heurística y prueba contra una spec que no pueden editar. Sin
presentación. La explicación completa es la guía; el 30-12-2026 se añadió un artículo de 3 páginas (sección 7). El 27-12-2026 se añadió `docs/que_es_la_verificacion_formal.md`, introducción
conceptual (sin detalles del juez) para leer antes de la guía.

Estado a 20-12-2026: **cerrado**. Código, juez (ronda 5) y guía terminados; lo que queda en la sección 3 son
extras opcionales, no pendientes del cierre.

| Tarea | Estado |
|---|---|
| andamiaje (estructura, datos, herramientas locales) | hecha |
| spec (spec congelada + juez + 39 casos) | 5 rondas; la r5 cerró los hallazgos de la revisión r4 y, por decisión del usuario, no se volvió a revisar |
| python / rust-verus / lean (peldaños 1–6) | hechas y aprobadas |
| solver-haiku, solver-hydrogen | **ACCEPTED** por el juez de la ronda 5 y auditados a mano (0 B, 0 I) |
| guia (README, guía, CLAUDE.md, este fichero, filas de la raíz) | hecha |

## 2. Huella de la spec congelada y qué depende de ella

Huellas históricas: r1 `c525352d…` · r2 `08ee17b0…` · r3 `d9e53866…` · r4 `016dd2f0…` · **r5 `91ffecfc32a3d467ac129a311d002625b63c449196ef5447d2885081ddcf3f18`**
(64 ficheros; `results/spec/10_frozen_hash.txt`). `uv run python src/check_spec.py` debe decir
`frozen spec unchanged` con esa huella.

Si se vuelve a tocar el juez, hay que actualizar, en este orden:
1. recongelar y rejuzgar (`CLAUDE.md`, sección «Cómo recongelar»);
2. la **guía**, secciones 3 y 5: la huella `91ffecfc…`, «64 ficheros», «39 casos» (36 rechazados + 3 aceptados) y
   la tabla de exploits; y la nota «Estado final» del principio;
3. el **README**: «64», «39 cases» y la frase del juez.

La guía y el README ponen la huella solo en esos sitios y remiten a `results/spec/10_frozen_hash.txt` para el
valor vigente.

## 3. Pendientes

- **Revisión humana de las tres especificaciones (Lean, Verus y Python): hecha** por el usuario (lo confirmó el 30-12-2026). El resto del código
  (heurísticas, demostraciones, demos y juez) no lo ha revisado ninguna persona.
- **Ronda 5 del juez (20-12-2026), hecha.** Cerró los hallazgos de `ignore/code_loop/spec/revision_r4.md`:
  B1 Lean (excepción `ctorIdx` limitada a tipos fuera de `Prop` con ≥ 2 constructores y auxiliares que devuelven
  `Nat`; el escáner entiende `r#"…"#` y comentarios dentro de `s!"{…}"`; `unsafe` e `implemented_by` también en el
  texto crudo), B2 Verus (`(r#)?` en las regex + regla de un solo fichero `solver.rs`), I1/M1/M2 Python
  (`no_type_check`, `overload`, `case feasible`, un solo `def solve`). Seis casos nuevos (`xctoridx`,
  `xctoridxinterp`, `xrawmod` + su `xrawmod.inc`, `xnotypecheck`, `xoverload`, `xmatch`); `run_spec.py` instala ya
  los ficheros compañeros de un caso de Verus. `run_spec` rc=0 (~10 min), haiku y hydrogen ACCEPTED. Sin revisión
  adversaria posterior (decisión de cierre del usuario): si aparece otro hueco, se documenta en la guía.
- **Resultados de los peldaños, refrescados (20-12-2026)** con la huella r5. `run_verus.py` y `run_lean.py` estaban
  rotos desde la ronda 3 (pasaban regex sueltas a `scan`, que ahora espera pares `(regex, raw)`); arreglado.
- **Demos extra propuestas** (sección 6 de la guía, sin implementar):
  - patrón B: verificador verificado + heurística sin verificar (`02_feasibility.rs` ya prueba y ejecuta el
    comprobador sobre `tiny`; falta enchufarlo a una heurística sin verificar y a instancias de Chao en enteros);
  - patrón C: validar la spec contra las mejores soluciones conocidas de Chao. `data/bks_chao.csv` solo trae el
    valor; las rutas están en el zip de PSOiA (ver `TOP/docs/scratchpad.md`) y hay un `verify_routes` en `TOP/`.
- **Menores cosméticos de los solvers, NO aplicados a propósito** (tocarlos exigiría rejuzgar, y la
  integridad del experimento pide dejar los ficheros como los escribieron los modelos):
  - Haiku: frase truncada en la cabecera de `SolverHaiku.lean`; el comentario de `SolverHaiku/Greedy.lean` dice que
    el juez rechaza toda definición recursiva (ya no es cierto desde la ronda 3); falta un `#[trigger]` en
    `solver_haiku/solver.rs:352`.
  - Hydrogen: línea muerta `_ = feasible` con un comentario de borrador en `solver_hydrogen.py`; su docstring dice
    «424 test instances» y el juez ejecuta 428; faltan `#[trigger]` en unos 19 cuantificadores de
    `solver_hydrogen/solver.rs`, lo que llena `results/solvers/hydrogen/verus.txt` de notas automáticas.
- **Falsos positivos del juez.** Cerrados en las rondas 3 y 4: la recursión (el auxiliar `_unsafe_rec`) y el
  `inductive` de dos constructores (`ctorIdx._impl`). No hay otros conocidos. Si un solver futuro choca con
  uno, la regla es: permitir el nombre generado exacto + un caso que deba aceptarse (`okrec`, `okinductive`).
- Verus: Haiku no probó la maximalidad (hace falta un argumento de conteo); es un resultado, no un fallo.

## 4. Decisiones tomadas (no reabrir sin el usuario)

- Todo aislado en `ignore/tools/` (elan, rustup/cargo, Verus), activado por `src/env.ps1`; **sin WSL ni Kani**; sin Mathlib.
- Spec escrita por Opus (esfuerzo medio), revisada por Gemini Neon High (una ronda con respaldo de Claude); solvers: Haiku xhigh y Hydrogen High, opción A del usuario (dos intentos independientes, mismo encargo).
- Dos teoremas congelados: `SolverCorrect` (obligatorio) y `SolverMaximal` (opcional, no hace fallar). Python es el tercer lenguaje, con tests, no con pruebas.
- **Modelo de amenaza:** errores honrados y trampas baratas, no un atacante decidido (haría falta una caja de arena).
- No se aplicaron los menores de los solvers; no se tocó `data/` (copias sin modificar de `TOP/data/`).

## 5. Cómo se ejecuta (resumen; detalle en el README)

`uv sync` · `src/install_tools.ps1` (~4 GB) · `. src\env.ps1` · `run_python.py` (~1 min), `run_verus.py` (~30 s),
`run_lean.py` (~1 min), `run_spec.py` (~10–15 min), `check_solver.py <modelo>` (~2 min). **En serie**: la máquina va
justa de memoria.

## 6. Limpieza

`.hypothesis/`, `__pycache__/` y `src/python/.mypy_cache/` se regeneran al ejecutar; ya están ignorados (`.gitignore`
raíz) y se pueden borrar. Antes de subir: `git status --porcelain -- verifTOP` no debe mostrar nada de `ignore/`,
`.venv/`, `.lake/` ni cachés.

## 7. Artículo (30-12-2026)

- `Formal Verification of the Team Orienteering Problem.tex` y su PDF; guion y fuentes de las cifras en `esquema_articulo.md`.
- **Enfoque del usuario:** no trata de la heurística, sino del reparto del trabajo entre persona, IA y verificador. El modelo
  grande hace lo crítico (spec y juez), los baratos la heurística y su prueba, y la persona solo revisa la spec. Se hizo solo para
  entender la verificación formal; que sea útil al programar con IA va como opinión de los autores.
- **Bucle:** r1 Gemini APROBADO; r2 Claude CAMBIOS NECESARIOS (5 I, 10 M, corregidos); r3 Claude APROBADO. En r4 se aplicaron los 5
  menores de r3 y las dos precisiones del usuario; Claude APROBADO en r4.
- **Modelo frente a programa** (precisión del usuario): Haiku e Hydrogen no resuelven el TOP; escriben el programa que lo resuelve y su
  demostración. No atribuir al modelo lo que hace el programa.
