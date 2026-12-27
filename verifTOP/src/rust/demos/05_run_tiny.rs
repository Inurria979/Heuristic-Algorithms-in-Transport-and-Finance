// Verified code is ordinary Rust: after Verus accepts it, `--compile` builds a normal executable.
// This program runs the checker `is_feasible` of 02_feasibility.rs (the version proved equal to the
// frozen spec's `feasible`) on the didactic instance `tiny` (data/tiny.txt): the known optimum, an
// empty solution, and three solutions that each break one rule. The verdicts printed are the
// spec's verdicts BECAUSE of the proof in 02; this file only shows the code runs.
// What is guaranteed: `is_feasible` agrees with `feasible` whenever its preconditions hold (they
// do for `tiny`: n = 6 <= 1000, distances <= 1_000_000, routes shorter than n). This `main` is
// plain Rust outside `verus!`, so Verus does NOT check that the calls here meet the preconditions
// (a hand check is enough here) and the printing is outside the proof.
// Run: verus src/rust/demos/05_run_tiny.rs --compile   (then run the executable it writes)
#[path = "02_feasibility.rs"]
mod feasibility;

use feasibility::is_feasible;
use feasibility::spec::{Instance, Solution};

/// `tiny`: 6 nodes (0 start, 5 end), 2 vehicles, routes of length at most 14 (same numbers as data/tiny.txt).
fn tiny() -> Instance {
    Instance {
        n: 6,
        m: 2,
        tmax: 14,
        prizes: vec![0, 6, 9, 5, 8, 0],
        dist: vec![0, 4, 5, 8, 10, 6, 4, 0, 5, 4, 6, 4, 5, 5, 0, 5, 5, 9,
                   8, 4, 5, 0, 4, 4, 10, 6, 5, 4, 0, 8, 6, 4, 9, 4, 8, 0],
    }
}

fn main() {
    let inst = tiny();
    let cases: Vec<(&str, Solution)> = vec![
        ("optimum 0-2-1-5 and 0-3-5 (score 20)", vec![vec![2, 1], vec![3]]),
        ("no routes at all", vec![]),
        ("route too long (18 > 14)", vec![vec![2, 1, 3]]),
        ("customer 1 visited by both routes", vec![vec![1], vec![1]]),
        ("three routes but only 2 vehicles", vec![vec![1], vec![2], vec![3]]),
    ];
    for (name, sol) in &cases {
        println!("is_feasible = {:<5}  {}", is_feasible(&inst, sol), name);
    }
}
