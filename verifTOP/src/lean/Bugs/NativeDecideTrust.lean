/-
# WEAKER TRUST (twin of Veriftop/Demo/Tiny.lean): the same check proved with `native_decide`

Not a wrong claim: the statement below is TRUE and Lean accepts it.
The difference is WHO checked it. `decide` makes the small trusted kernel evaluate the claim;
`native_decide` compiles the claim to machine code, runs it, and takes the Boolean answer on
trust: it adds an axiom (in Lean 4.36 a fresh one named `<theorem>._native.native_decide.ax_1_1`,
which just records that the compiled code answered "true"), so the compiler and the code
generator join the base of trust. A bug there (or a tampered build) could "prove" a false
statement.
`#print axioms` shows the difference: that extra axiom is in the list.
Expected: `lean` exits with 0 and prints `native_decide.ax`; `src/run_lean.py` counts it as
REJECTED for the good library (its axiom whitelist and the forbidden-word scan stop it) and
the frozen judge forbids `native_decide` in solvers. Lesson: "proved" has degrees; read the axioms.
-/
import Veriftop.Spec
import Veriftop.SpecSanity
import Veriftop.Demo.Tiny

namespace Bugs
open Veriftop Veriftop.Demo
open Veriftop.SpecSanity (tiny)

-- EXPECT: native_decide.ax
theorem candidates_bounded_native :
    ∀ sol ∈ candidates, Feasible tiny sol → score tiny sol ≤ 20 := by
  native_decide

#print axioms candidates_bounded_native

end Bugs
