-- Root of the `Veriftop` library: every module imported here is built by `lake build`.
-- Solvers (`Veriftop.Solver<Model>`) are NOT listed here: `src/check_solver.py` builds each one.
import Veriftop.Spec
import Veriftop.SpecSanity
import Veriftop.SolverEmpty
-- Didactic proofs (read them in this order); `Bugs/` holds their failing twins, outside the library.
import Veriftop.Demo.Length
import Veriftop.Demo.Removal
import Veriftop.Demo.Score
import Veriftop.Demo.Tiny
import Veriftop.Demo.Axioms
