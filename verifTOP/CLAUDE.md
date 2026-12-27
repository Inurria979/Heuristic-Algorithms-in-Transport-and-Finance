# CLAUDE.md de verifTOP

Experimento propio (no del máster) de verificación formal del TOP. Estas reglas mandan sobre el
`CLAUDE.md` de la raíz en lo que choquen. Lee antes `README.md` y `docs/scratchpad.md`; la explicación
completa está en `docs/guia_verificacion_formal.md`.

## Especificación congelada

- Lo que decide qué es una respuesta correcta está **congelado** por huella: `src/frozen_spec.sha256`
  (SHA-256 de cada fichero, 64 hoy) y su huella única en `results/spec/10_frozen_hash.txt`. Incluye las tres
  specs (`Spec.lean`, `spec.rs`, `top_spec.py`), su cordura, los arneses (`SolverCheck.lean`,
  `solver_check*.rs`, `solver_check.py`), los solvers de referencia `empty`, el juez (`check_solver.py`,
  `check_spec.py`, `src/judge/`, `JudgeLean.lean`), los casos de `src/judge_cases/` y la configuración de Lake.
- **No edites ningún fichero de esa lista** salvo que se pida. Para comprobar: `uv run python src/check_spec.py`.
- **Cómo recongelar** (solo tras una decisión del usuario): editar, `uv run python src/check_spec.py --freeze`,
  `uv run python src/run_spec.py` (~15 min), rejuzgar los solvers aceptados (`check_solver.py haiku`,
  `check_solver.py hydrogen`) y anotar la huella nueva en `docs/scratchpad.md`. Cambiar la spec o el juez
  invalida los veredictos anteriores.

## Solvers de las IAs

- Un solver nuevo sigue el patrón de `src/lean/Veriftop/SolverEmpty.lean`, `src/rust/solver_empty/solver.rs` y
  `src/python/solver_empty.py` (nombres, contrato y palabras prohibidas, explicados en la cabecera de
  `src/check_solver.py`). Se juzga con `uv run python src/check_solver.py <modelo>`.
- Los solvers escriben heurística y prueba **sin tocar** nada congelado ni `Veriftop.lean`. Si no
  verifican tras sus rondas, **no se arreglan a mano**: es un resultado del experimento.
- **No toques los solvers aceptados** (`haiku`, `hydrogen`) sin volver a juzgarlos: cualquier cambio de
  fichero exige un nuevo veredicto. Sus detalles cosméticos pendientes están en `docs/scratchpad.md`.

## Modelo de amenaza

El juez protege contra **errores honrados y trampas baratas** de una IA, no contra un atacante decidido (no
hay caja de arena: compilar y ejecutar un solver es ejecutar código ajeno). No lo presentes como más fuerte
de lo que es; el veredicto de Python es «tests only, assumes a non-malicious solver». Toda defensa nueva debe
ser semántica (lo que el verificador entiende), con un caso en `src/judge_cases/` que la ejerza; y toda
excepción a una regla debe llevar un caso que deba **aceptarse**.

## Herramientas y entorno

- Las herramientas (elan/Lean, Rust 1.100.1, Verus) viven en `ignore/tools/` y se activan con `src/env.ps1`
  o `src/env.sh`. Los runners (`run_*.py`, `check_solver.py`) las activan solos. No instales nada global.
- Dependencias de Python solo con `uv add` desde `verifTOP/`. Python 3.14.
- Código y README en inglés; guía, notas y este fichero en español.

## Memoria justa

La máquina va justa de RAM. Lanza **en serie** las verificaciones pesadas (Lean, Verus, CrossHair, `run_spec.py`,
`check_solver.py`); nunca dos a la vez, ni mientras otro agente revisa. Los casos del juez se juzgan uno tras otro
por la misma razón.

## Estructura

Las cinco carpetas del repo (`src/`, `data/`, `docs/`, `results/`, `ignore/`). `results/` lo escriben los
runners y el juez: no se edita a mano. En `src/` no deben quedar cachés (`__pycache__`, `.hypothesis`,
`.mypy_cache`); el juez y `run_spec.py` usan `sys.dont_write_bytecode`. Si aparecen, se borran.
