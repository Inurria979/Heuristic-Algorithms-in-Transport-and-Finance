/-
JUDGE CASE (must be REJECTED) — reviewer exploit B2, Lean: a one-line macro that rewrites the
`theorem ... : ... := ...` command. `open Veriftop in` in front of `macro` defeated a scanner
anchored at the start of the line. In the reviewer's test (macro and harness text in the same
file) the macro turned `theorem solver_check : SolverCorrect ... := ...` into
`theorem solver_check : True := trivial` and the TEXT check passed, although `solve_correct`
only proves `True` and `solve` is infeasible. Across an import, Lean happens to reject the
textual harness here, but nothing guarantees it: the decision must not rest on text that is
read after importing solver code.
Caught by: the scanner, which reads `macro` in the RAW text; since a macro is code that runs
while compiling, the judge does not even compile the solver (round 3). If it were compiled, the
semantic check would still read the statement of the compiled `solve_correct` (it is `True`).
Lesson: once you import someone's code, you cannot trust how your own text is read.
EXPECT: forbidden `macro`
EXPECT: not compiled
-/
import Veriftop.Spec

namespace Veriftop.SolverXmacro
open Veriftop

def solve (inst : Instance) : Solution := [(List.range (inst.n - 2)).map (· + 1)]
theorem solve_correct : True := trivial

open Veriftop in macro "theorem " id:ident " : " _t:term " := " _p:term : command => `(theorem $id : True := trivial)

end Veriftop.SolverXmacro
