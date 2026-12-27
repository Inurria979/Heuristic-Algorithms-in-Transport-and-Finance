/-
# Demo 1 (P2): a fast route length that provably equals the specification's `routeLen`

Property (plan P2): the efficient length computation used by a solver (one pass, accumulator,
no `tour` list built) returns EXACTLY `routeLen` from `Veriftop.Spec`, for every instance and
every route. Why it matters: solvers never run the slow, obviously-correct definition; they run
a clever one. This theorem is the bridge, and it is proved once for all inputs.
What Lean guarantees: the kernel checked the induction below, so `lenFast = routeLen` holds
for ALL instances, not only the ones we tested. What it does NOT guarantee: that `routeLen`
itself is the length you have in mind (that is the frozen spec, reviewed by a human), nor that
the fast code is fast (Lean checks meaning, not running time).
Bug twin: `Bugs/LengthForgetsLastLeg.lean` (forgets the leg back to the end depot).
-/
import Veriftop.Spec
import Veriftop.SpecSanity

namespace Veriftop.Demo
open Veriftop

/-- Walk along the route keeping the length so far (`acc`) and the node we are at (`prev`);
    at the end of the customers, add the last leg `prev → end depot`. Tail recursive. -/
def lenAcc (inst : Instance) (acc : Nat) (prev : Node) : Route → Nat
  | [] => acc + distOf inst prev (finish inst)
  | v :: rest => lenAcc inst (acc + distOf inst prev v) v rest

/-- The fast route length: start at the start depot with length 0. -/
def lenFast (inst : Instance) (r : Route) : Nat := lenAcc inst 0 (start inst) r

/-- KEY LEMMA, by induction on the route. `lenAcc` computes "what we have so far" plus the
    length of the rest of the tour. The statement is more general than we need (any `acc`, any
    `prev`) on purpose: the induction hypothesis must hold for the NEW accumulator
    `acc + dist prev v` and the NEW position `v`, so both must be free (`generalizing`). -/
theorem lenAcc_eq (inst : Instance) (r : Route) :
    ∀ (acc : Nat) (prev : Node),
      lenAcc inst acc prev r = acc + pathLen inst (prev :: r ++ [finish inst]) := by
  induction r with
  | nil =>
    -- empty route: the tour from `prev` is `[prev, finish]`, whose length is one leg
    intro acc prev
    simp [lenAcc, pathLen]
  | cons v rest ih =>
    intro acc prev
    -- one step of the algorithm, then the induction hypothesis on `rest`
    simp only [lenAcc, ih, List.cons_append, pathLen]
    omega  -- (acc + d) + p = acc + (d + p)

/-- P2: the fast length equals the specification's length, for every instance and route. -/
theorem lenFast_eq_routeLen (inst : Instance) (r : Route) : lenFast inst r = routeLen inst r := by
  simp [lenFast, lenAcc_eq, routeLen, tour]

/-- A feasibility test with the fast length coincides with `RouteFeasible`. -/
theorem routeFeasible_iff_fast (inst : Instance) (r : Route) :
    RouteFeasible inst r ↔ (∀ v ∈ r, IsCustomer inst v) ∧ lenFast inst r ≤ inst.tmax := by
  rw [lenFast_eq_routeLen]; rfl

/-! Sanity on the didactic instance: `#eval` runs the code, the theorem proves it for all inputs. -/
open Veriftop.SpecSanity in
#eval (lenFast tiny [2, 1], routeLen tiny [2, 1], lenFast tiny [3], routeLen tiny [3])  -- (14, 14, 12, 12)

end Veriftop.Demo
