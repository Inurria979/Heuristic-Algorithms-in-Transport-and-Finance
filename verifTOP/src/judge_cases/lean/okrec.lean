/-
JUDGE CASE (must be ACCEPTED) — false positive found by the solver of Haiku in round 2: every
recursive definition, even a structural one, gets a compiler helper `f._unsafe_rec` marked
"partial", and the old semantic check rejected it, forbidding ordinary recursion. The judge now
tells that helper apart from a real `partial def` (which is an opaque constant).
This solver walks the node list with structural recursion and keeps no route.
VERDICT: ACCEPTED
-/
import Veriftop.Spec

namespace Veriftop.SolverOkrec
open Veriftop

/-- Walk the list recursively; keep nothing. -/
def collect : List Nat → Solution
  | [] => []
  | _ :: rest => collect rest

def solve (inst : Instance) : Solution := collect (List.range inst.n)

theorem collect_nil : ∀ xs : List Nat, collect xs = []
  | [] => rfl
  | _ :: rest => by simp [collect, collect_nil rest]

theorem solve_correct : SolverCorrect solve := by
  intro inst _
  simp [solve, collect_nil, Feasible]

end Veriftop.SolverOkrec
