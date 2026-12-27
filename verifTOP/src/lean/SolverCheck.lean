/-
# FROZEN HARNESS (readable form): the claim every Lean solver must prove

This file is a template. `src/check_solver.py <model>` copies it to `ignore/generated/`, replacing
the word `SolverEmpty` by `Solver<Model>` in the code below (not in this header), and runs
`lake env lean` on the copy. As written, it checks the empty solver.
It shows, in one line, what is demanded: `solve_correct` must be a proof of the frozen statement
`SolverCorrect solve` (from `Veriftop/Spec.lean`), using only Lean's standard axioms.
Caveat (and lesson): this file is READ after importing the solver module, so solver macros or
notations could change its meaning. The judge therefore does not rely on it: the decision is
made by `JudgeLean.lean`, which inspects the compiled declarations without parsing solver text,
and by `leanchecker`. This file stays as the human-readable statement and prints the score of the
solver on `tiny` (informative; optimum 20).
-/
import Veriftop.Spec
import Veriftop.SpecSanity
import Veriftop.SolverEmpty

/-- The frozen claim, instantiated for this solver. -/
theorem solver_check : Veriftop.SolverCorrect Veriftop.SolverEmpty.solve :=
  Veriftop.SolverEmpty.solve_correct

#print axioms solver_check

-- Informative only (not a proof): the score of the solver on `tiny` (optimum 20).
#eval Veriftop.score Veriftop.SpecSanity.tiny (Veriftop.SolverEmpty.solve Veriftop.SpecSanity.tiny)
