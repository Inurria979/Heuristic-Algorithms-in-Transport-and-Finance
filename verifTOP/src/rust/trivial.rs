// Smallest possible Verus check: the verifier proves the `ensures` clause for every input.
// Run (after activating the tools):  verus src/rust/trivial.rs
use vstd::prelude::*;

verus! {

// Total length of a route made of two legs: it never exceeds the sum of the legs.
fn add_legs(a: u64, b: u64) -> (r: u64)
    requires
        a <= 1000,
        b <= 1000,
    ensures
        r == a + b,
        r >= a,
        r >= b,
{
    a + b
}

fn main() {}

} // verus!
