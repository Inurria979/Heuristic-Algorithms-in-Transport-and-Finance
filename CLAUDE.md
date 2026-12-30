# CLAUDE.md

Prácticas del máster *Heuristic Algorithms in Transport and Finance*. Una carpeta por
problema, cada una es un proyecto uv independiente (salvo `TOP/`, que es Rust, y `DTOP/`, sin
código). El `README.md` de la raíz es la
referencia general; cada subproyecto tiene su propio `README.md` con modelo, método y
resultados, y puede tener su propio `CLAUDE.md` (hoy `POP/` y `verifTOP/`), que manda sobre este.

**Al empezar una sesión, lee `scratchpad.md` (raíz):** notas de traspaso con el estado del
trabajo, las revisiones hechas y lo pendiente. Actualízalo al terminar algo que afecte a varios
proyectos; lo de un solo proyecto va en su `docs/` (p. ej. `TOP/docs/scratchpad.md`).

| Carpeta | Problema | Estado |
|---|---|---|
| `POP/` | Portfolio Optimization (Markowitz + OSQP, OR-Library port1–5) | Terminado |
| `TSP/` | Travelling Salesman (vecino más próximo y greedy edge, TSPLIB) | Código terminado |
| `VRP/` | Capacitated Vehicle Routing, heurística de ahorros de Clarke & Wright (33 instancias A/B/E/F/M/P) | Terminado (código, artículo y presentación) |
| `DTOP/` | Dynamic Team Orienteering (Transformers + RL) | Terminado, sin código (presentación en clase) |
| `TOP/` | Team Orienteering, heurística PJS + GRASP + búsqueda local, en Rust (387 instancias de Chao) | Código, artículo y presentación terminados |
| `GRASP/` | GRASP con ahorros y aleatorización sesgada para el TSP (10 instancias TSPLIB) | Código, artículo y presentación terminados |
| `PFSP/` | Permutation Flow-Shop, NEH / RandNEH / ILS-ESP con β adaptativo (5 instancias de Taillard) | Código, artículo y presentación terminados; faltan las instancias en `data/` |
| `GA/` | One-Max con un algoritmo genético (DEAP): selección por ruleta, torneo y aleatorización sesgada, ajuste de parámetros y validación | Código y presentación terminados (sin artículo) |
| `simTOP/` | TOP con tiempos de viaje estocásticos: simheurística (PJS + BR + búsqueda local + simulación Monte Carlo) del paper de Juan et al. (2019), 141 instancias de p1–p3 (Numba) | Código, artículo y presentación terminados |
| `simLearnCDP/` | CDP con capacidades estocásticas y no estáticas: sim-learnheurística de Ghorbani et al. (2024), 40 instancias `b02` de GKD-b/GKD-c/MDG-b (Python 3.14t + Numba, 12 hilos) | Código y artículo terminados (sin presentación: no es necesaria) |
| `BRTAOP/` | TOP con un Transformer entrenado con REINFORCE y decodificado con greedy, BR-Native o BR-Geo (Juan et al., 2026), probado en 3 instancias de Chao (PyTorch; entrenado en la GPU de Colab) | Código y artículo terminados (sin presentación: no es necesaria) |
| `2E-VRP/` | VRP de dos niveles con recogida y entrega: heurística de ahorros LH y su versión sesgada en paralelo BRLH (Martins et al., 2021), en Python + Numba y en Julia (80 instancias: `a1` real y 79 sintéticas) | Código y artículo terminados (sin presentación: no es necesaria) |
| `RCPSP/` | Resource-Constrained Project Scheduling: heurística de eventos discretos BR-DEH (Martin et al., 2024) y estudio de ablación de sus componentes (PSPLIB j30/j60/j90/j120, Python + Numba) | Código y artículo terminados (sin presentación: no es necesaria) |
| `simExact/` | VRP con demandas estocásticas: método sim-exact de Juan et al. (2026), MILP con HiGHS y cortes + simulación rápida e intensiva, 8 de las 16 instancias del paper (Python + Numba) | Código y artículo terminados |
| `verifTOP/` | **Experimento propio, NO del máster.** Verificación formal del TOP con Lean 4, Rust + Verus y Python (mypy --strict, Hypothesis, CrossHair, z3); instancias de Chao y una mínima didáctica | Terminado (código, juez en ronda 5, guía y artículo en `verifTOP/docs/`; sin presentación) |

## Estructura obligatoria de cada subproyecto

Todos los subproyectos, incluidos `DTOP/` y los que se añadan, tienen estas carpetas (si una está vacía,
lleva un `.gitkeep`, salvo `ignore/`):

- `src/` — código: notebooks y módulos `.py`. Nada más, salvo cuatro excepciones:
  - `VRP/src/cpp/`: fuentes C++; se compilan con Zig instalado vía uv y el ejecutable va a
    `ignore/bin/`.
  - `TOP/src/rust/`: proyecto Cargo con todo el flujo de TOP. `cargo` se lanza siempre desde
    `TOP/src/rust`, para que `.cargo/config.toml` mande los compilados a `TOP/ignore/target`.
  - `2E-VRP/src/`: además de los `.py`, los `.jl` de la parte de Julia.
  - `verifTOP/src/`: contiene `python/`, `rust/` (Verus) y `lean/` (proyecto Lake) más los scripts de
    instalación y activación de las herramientas (`install_tools.ps1`, `env.ps1`, `env.sh`). Las
    herramientas (elan/Lean, Verus, rustup/cargo) se instalan aisladas en `verifTOP/ignore/tools/`,
    nunca en el perfil del usuario.
- `data/` — instancias del problema (benchmarks, soluciones de referencia), sin modificar.
- `docs/` — PDFs del profesor (transparencias, enunciados, papers que da) y documentos
  propios (artículos `.tex` + PDF, guiones, notas). **Se sube a GitHub, PDFs incluidos.**
- `results/` — salidas generadas: CSV y figuras. Se sube.
- `ignore/` — todo lo que no se quiere subir (descargas originales, zips, scripts
  archivados, pruebas). Está en `.gitignore`.

En la raíz de cada subproyecto solo quedan `README.md`, `CLAUDE.md` (opcional),
`pyproject.toml`, `uv.lock` y `.python-version` (en `TOP/`, solo `README.md`: no tiene entorno
de Python). No dejes ficheros sueltos: colócalos en una de las cinco carpetas y, si no está
claro cuál, pregunta.

`DTOP/` tiene la misma estructura, pero **no contiene código y está terminado**: la actividad consistía
solo en hacer una presentación en clase, así que todo está en `docs/`. No crees código en `DTOP/` salvo
que se pida expresamente.

## Rutas en el código

- Los notebooks se ejecutan con `src/` como directorio de trabajo: leen de `../data/` y
  escriben en `../results/` (figuras en `../results/figures/`).
- Los módulos `.py` construyen las rutas a partir de su propia ubicación, p. ej.
  `Path(__file__).resolve().parent.parent / "data"`.
- Si mueves ficheros, actualiza las rutas del código, del `.tex` y de los README.

## Entorno

- Python 3.14 y **uv** en todos los proyectos, salvo `GRASP/`, `PFSP/`, `GA/`, `2E-VRP/` y `RCPSP/`,
  que fijan 3.13 porque sus resultados se generaron con esa versión, y `simLearnCDP/`, que fija `3.14t`
  (free-threaded). No hay `pyproject.toml` en la
  raíz ni workspace de uv: cada carpeta resuelve y bloquea sus dependencias por separado.
- `TOP/` es solo Rust (rayon, perfil release agresivo único): experimentos, figuras e informes
  van en el crate; no se añade Python a su flujo.
- Trabaja siempre desde dentro del subproyecto: `cd TSP && uv sync`.
- Dependencias con `uv add` / `uv add --dev`, nunca con `pip`. Los `uv.lock` se suben.
- Ejecutar un notebook sin interfaz (desde la carpeta del subproyecto):
  `uv run --with nbconvert jupyter nbconvert --to notebook --execute --inplace src/<nb>.ipynb`
- Windows: si uv falla al enlazar ficheros, usa `UV_LINK_MODE=copy`.
- Algunos experimentos tardan (POP ~6 min, TSP ~75 s, GRASP ~22 min, simTOP ~25 s, simLearnCDP
  E1 ~160 min y E2 ~20 min, PFSP con `PFSP_RERUN=1` mucho más, rejilla de TOP ~2 min,
  2E-VRP ~1 h (su parte de Julia necesita Julia 1.12), RCPSP ~4 h, simExact ~55 min si se borra `results/milp.csv` (si no, ~1 s),
  entrenamiento de BRTAOP ~6,8 h en una GPU de Colab, que gasta unidades): no los relances sin necesidad.

## Git

- Se sube: `src/`, `data/`, `docs/` (con PDFs), `results/`, `pyproject.toml`, `uv.lock`,
  `.python-version`, README y CLAUDE.md.
- No se sube: `ignore/`, `.venv/`, cachés de Python y herramientas, auxiliares de LaTeX.
- No añadas reglas al `.gitignore` que excluyan PDFs de `docs/`.
- Git está en Windows con `core.ignorecase=true`: los nombres de carpeta van en mayúsculas
  (`POP`, `TSP`, `VRP`, `DTOP`, `TOP`, `GRASP`, `PFSP`, `GA`, `BRTAOP`, `2E-VRP`, `RCPSP`), salvo las prácticas de simulación, que empiezan por `sim` en minúsculas
  seguido del problema (`simTOP`, `simLearnCDP`, `simExact`); para cambiar solo mayúsculas/minúsculas hay que pasar por
  un nombre intermedio o por `git rm --cached`.
- Solo haz commit o push cuando se pida.

## Convenciones

- Código, notebooks y README en inglés; conversación, guiones y notas internas en español.
- Estilo: funciones cortas con docstring de una línea, numpy/scipy, sin clases salvo que
  hagan falta.
- Los resultados publicados (tablas de README, artículos) dependen de la configuración de
  cada método: no cambies parámetros de los solvers o heurísticas sin que se pida, y si
  cambian cifras, actualiza a la vez notebook, README y documentos de `docs/`.
- Nuevo proyecto: crea las cinco carpetas, sigue la receta de "Adding a new project" del
  README raíz y añade una fila a la tabla de proyectos del README y de este fichero.

## Artículos, agentes y segunda opinión

- Artículos de 3 páginas: `/paper-loop <CARPETA> [rondas]`. El visto bueno final lo da siempre un revisor de Claude.
- Trabajos de varias fases: `/orquestar <CARPETA> <objetivo>`. El protocolo (agentes, modelos, revisión con Gemini
  vía `agente.py`) está en `.claude/agents/orquestador.md`. El orquestador no escribe código ni artículos.
- Paper nuevo: antes de programar, `/leer-paper <CARPETA>` o `claude --agent lector-papers`. Si existe
  `<CARPETA>/docs/explicacion_paper.md`, es la especificación del código.
- Notebooks: skill `cuaderno-explicado`, sin cambiar `results/`.
- Orden habitual: (`explicacion_paper.md` →) código → `results/` → README → artículo → presentación → `revisor-final`.
- Los revisores de Claude piden **siempre** la segunda opinión al final de su revisión; solo cuentan los hallazgos
  confirmados y, si falla, se anota y se sigue. Configuración en `.claude/mcp/segunda-opinion/README.md`; las
  claves, nunca en el repo.
- Planes e informes van en `<CARPETA>/ignore/` y no se suben.
