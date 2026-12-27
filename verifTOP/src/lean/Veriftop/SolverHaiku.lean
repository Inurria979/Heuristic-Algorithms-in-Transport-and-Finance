/-
# Solver `haiku` (Lean): greedy insertion for the TOP, with its proofs

Entry point of the solver. The algorithm is in `SolverHaiku/Greedy.lean` (`solve`), the claim that its
answer is feasible in `SolverHaiku/Feasible.lean` (`solve_correct`, mandatory) and the optional claim that
(`src/check_solver.py haiku`) checks the compiled declarations; it does not read this text.
-/
import Veriftop.SolverHaiku.Greedy
import Veriftop.SolverHaiku.Feasible
import Veriftop.SolverHaiku.Maximal
