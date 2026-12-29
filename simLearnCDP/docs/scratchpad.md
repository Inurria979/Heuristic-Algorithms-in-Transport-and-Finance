# simLearnCDP — notas de trabajo

## Datos (descargados el 28-12-2026)

- Paper: Ghorbani, Gomez, Panadero y Juan (2024), `math-09-09-1180.pdf`.
- Fuente: <https://github.com/Elnazghorbani/Sim-learnheuristic_CDP> (el repositorio que cita el
  paper), commit `5ecd42aed473017503a95cf76cef63a07595cfd9`.
- `data/`: las 40 instancias de las tablas 3 y 4, sin modificar: GKD-b 11–20 (n = 50) y 41–50
  (n = 150), GKD-c 01–10 y MDG-b 01–10 (n = 500). Todas son `b02` (demanda = 20 % de la capacidad total).
- `ignore/repo_autores/` (no se sube): repositorio completo, con su código y las 40 variantes
  `b03` (30 %), que el paper no usa.
- Formato: `n`; demanda `b`; `n` capacidades; matriz `n × n` de distancias, separada por
  tabuladores y con líneas en blanco entre bloques. El `m` del nombre viene del problema original
  y su lector no lo usa.
- Comprobado: dimensiones, simetría, diagonal nula y b ≈ 0.2 · Σc en las 40. En MDG-b hay entre
  2 y 8 pares de nodos con distancia 0: son datos, no errores de lectura.
