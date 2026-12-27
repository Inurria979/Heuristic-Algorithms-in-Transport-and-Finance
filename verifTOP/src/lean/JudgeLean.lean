/-
# FROZEN SEMANTIC JUDGE for Lean solvers (run by `src/check_solver.py`)

Usage (from `src/lean`, after `lake build Veriftop.Solver<Model>`):
    lake env lean --run JudgeLean.lean Solver<Model>
Why a program and not a text check: the solver module can define macros and notations that
change how any file importing it is READ, so a harness written as text (`SolverCheck.lean`)
could be hijacked. This program imports only `Lean`; the solver is loaded at run time from its
compiled file (`.olean`) as data, so nothing written by the solver is ever parsed here. It checks:
  1. `Veriftop.Solver<Model>.solve` is an ordinary, safe definition of type `Instance → Solution`;
  2. `solve_correct` is a theorem whose statement is (definitionally) `SolverCorrect solve`;
  3. that theorem uses only the standard axioms (`propext`, `Classical.choice`, `Quot.sound`);
  4. no declaration of the solver modules is an axiom, unsafe, partial, `implemented_by` or
     `extern` (these make the RUN code differ from the PROVED code, or skip the proof), except
     the two helpers the compiler itself generates (see `moduleProblems`);
  5. optional: `solve_maximal : SolverMaximal solve`, same checks, reported separately.
What it does NOT check: that the compiled proofs were accepted by the kernel (the solver could
have switched the kernel off while compiling); `leanchecker` re-checks that, so run both.
-/
import Lean
open Lean Meta

/-- Lean's three standard axioms; anything else (e.g. `sorryAx`) means "not a proof". -/
def allowedAxioms : List Name := [``propext, ``Classical.choice, ``Quot.sound]

/-- Is `i` an inductive type for which Lean 4.36 generates `ctorIdx` and `ctorIdx._impl` itself
    (not in `Prop`, two or more constructors)? Only then do those names exist before the user's
    code, so a hand-written one would clash (round 4: a `Prop` type has no generated `ctorIdx`). -/
def isInductive (env : Environment) (i : Name) : Bool :=
  match env.find? i with
  | some (.inductInfo ind) => ind.ctors.length >= 2 && !ind.type.getForallBody.isProp
  | _ => false

/-- Does constant `n` return a `Nat`, as the generated `ctorIdx` helpers do? -/
def returnsNat (env : Environment) (n : Name) : Bool :=
  match env.find? n with
  | some ci => ci.type.getForallBody == mkConst ``Nat
  | none => false

/-- Problems with the declarations defined in the solver's own modules. Two compiler helpers
    are normal and allowed, and only under their exact generated names:
    * every recursive definition `f` gets `f._unsafe_rec`, marked `partial`;
    * every inductive type `I` with several constructors gets `I.ctorIdx`, compiled through
      `@[implemented_by I.ctorIdx._impl]`, an `unsafe` helper (Lean 4.36).
    A user cannot fake either one: those names already exist (only for non-`Prop` types with two
    or more constructors, and they return `Nat`), and the scanner rejects the words `unsafe`,
    `partial` and `implemented_by` in the source (`unsafe` and `implemented_by` even in comments
    and literals, round 4). A real `partial def f` shows up as an
    `opaque` constant `f` (no definition the kernel can use). -/
def moduleProblems (env : Environment) (pfx : Name) : List String := Id.run do
  let mut out := []
  for (n, ci) in env.constants.map₁.toList do
    let some idx := env.getModuleIdxFor? n | continue
    let some mod := env.header.moduleNames[idx.toNat]? | continue
    unless pfx.isPrefixOf mod do continue
    let recHelper := n.isStr && n.getString! == "_unsafe_rec"
    let ctorImpl := match n with
      | .str (.str i "ctorIdx") "_impl" => isInductive env i && returnsNat env n
      | _ => false
    let ctorIdx := match n with
      | .str i "ctorIdx" => isInductive env i && returnsNat env n &&
          Compiler.implementedByAttr.getParam? env n == some (n.str "_impl")
      | _ => false
    match ci with
    | .axiomInfo _ => out := s!"{n} is an axiom" :: out
    | .opaqueInfo _ => out := s!"{n} is opaque (e.g. a `partial def`)" :: out
    | .defnInfo d => if d.safety == .partial && !recHelper then out := s!"{n} is partial" :: out
    | _ => pure ()
    if ci.isUnsafe && !ctorImpl then out := s!"{n} is unsafe" :: out
    if (Compiler.implementedByAttr.getParam? env n).isSome && !ctorIdx then
      out := s!"{n} uses implemented_by" :: out
    if isExtern env n then out := s!"{n} is extern" :: out
  return out

/-- Direct imports of the solver modules outside `Init`, `Std`, `Veriftop.Spec` and the solver's
    own modules (read from the compiled module headers, so no text trick can hide one). -/
def importProblems (env : Environment) (pfx : Name) : List String := Id.run do
  let ok (m : Name) := [`Init, `Std].any (·.isPrefixOf m) || m == `Veriftop.Spec || pfx.isPrefixOf m
  let mut out := []
  for (mod, data) in env.header.moduleNames.zip env.header.moduleData do
    unless pfx.isPrefixOf mod do continue
    for imp in data.imports do
      unless ok imp.module do out := s!"{mod} imports {imp.module} (not allowed)" :: out
  return out

/-- Check that `thm` is a theorem stating exactly `pred solve`, with standard axioms only. -/
def checkTheorem (thm pred solve : Name) : MetaM (Option String) := do
  let some (.thmInfo t) := (← getEnv).find? thm | return some s!"{thm}: no such theorem"
  let wanted := mkApp (mkConst pred) (mkConst solve)
  unless ← isDefEq t.type wanted do
    return some s!"{thm}: states `{← ppExpr t.type}`, not `{← ppExpr wanted}`"
  let bad := (← collectAxioms thm).toList.filter (· ∉ allowedAxioms)
  unless bad.isEmpty do return some s!"{thm}: uses non-standard axioms {bad}"
  return none

/-- Run the compiled `solve` on `tiny` and return its score (this also proves `solve` runs). -/
unsafe def scoreOnTinyImpl (solve : Name) : CoreM Nat := do
  let tiny := mkConst `Veriftop.SpecSanity.tiny
  let value := mkApp2 (mkConst `Veriftop.score) tiny (mkApp (mkConst solve) tiny)
  addAndCompile <| .defnDecl { name := `judgeScoreOnTiny, levelParams := [], type := mkConst ``Nat,
                               value, hints := .opaque, safety := .safe }
  evalConst Nat `judgeScoreOnTiny

@[implemented_by scoreOnTinyImpl]
opaque scoreOnTiny (solve : Name) : CoreM Nat

/-- All checks for one solver; prints a report and returns the exit code. -/
def judge (name : String) : MetaM UInt32 := do
  let ns := `Veriftop ++ name.toName
  let solve := ns ++ `solve
  let env ← getEnv
  let mut problems := moduleProblems env ns ++ importProblems env ns
  match env.find? solve with
  | some (.defnInfo d) =>
    let ty ← mkArrow (mkConst `Veriftop.Instance) (mkConst `Veriftop.Solution)
    unless d.safety == .safe && (← isDefEq d.type ty) do
      problems := s!"{solve} is not a safe function Instance → Solution" :: problems
  | _ => problems := s!"{solve}: no such (ordinary) definition" :: problems
  if let some p ← checkTheorem (ns ++ `solve_correct) `Veriftop.SolverCorrect solve then
    problems := p :: problems
  -- Only code that passed every check above is ever run: pure, safe, no implemented_by/extern.
  if problems.isEmpty then
    try
      IO.println s!"score on tiny (informative, optimum 20): {← scoreOnTiny solve}"
    catch e =>
      problems := s!"{solve} cannot be run (noncomputable?): {← e.toMessageData.toString}" :: problems
  for p in problems.reverse do IO.println s!"problem: {p}"
  IO.println s!"mandatory (SolverCorrect): {if problems.isEmpty then "PROVED" else "NOT PROVED"}"
  match ← checkTheorem (ns ++ `solve_maximal) `Veriftop.SolverMaximal solve with
  | none => IO.println "optional (SolverMaximal): PROVED"
  | some why => IO.println s!"optional (SolverMaximal): not proved ({why})"
  return if problems.isEmpty then 0 else 1

/-- Load the spec, `tiny` and the solver from their `.olean` files and judge it. -/
def main (args : List String) : IO UInt32 := do
  let some name := args.head? | IO.println "usage: JudgeLean.lean Solver<Model>"; return 2
  initSearchPath (← findSysroot)
  let mods := #[`Veriftop.Spec, `Veriftop.SpecSanity, `Veriftop ++ name.toName]
  let env ← importModules (mods.map ({ module := · })) {}
  let ctx : Core.Context := { fileName := "<judge>", fileMap := default }
  let (code, _, _) ← (judge name).toIO ctx { env }
  return code
