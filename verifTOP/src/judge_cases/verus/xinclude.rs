// JUDGE CASE (must be REJECTED) — reviewer exploit I1, Verus: `include ! (...)` with spaces, which
// Rust accepts and the old scanner (looking for `include!`) missed. It pulls in another file that
// the judge never scans (here a file that does not even exist).
// Caught by: the scanner, now tolerant to spacing.
// EXPECT: forbidden `include !`
use crate::spec::*;
use vstd::prelude::*;

include ! ("hidden_solver.rs");
