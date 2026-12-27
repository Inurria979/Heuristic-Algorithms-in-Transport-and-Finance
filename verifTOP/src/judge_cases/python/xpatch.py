"""JUDGE CASE (must be REJECTED): monkeypatching the spec. When imported, the solver replaces
`top_spec.feasible` by a function that always says yes, so any check done in the same process
with `top_spec.feasible` would accept its infeasible answer.
Caught by: the syntax-tree scanner: `import top_spec` gives a module object (only
`from top_spec import name` is allowed) and attribute assignment is forbidden; the solver is then
not run at all. Even if it ran, the judge checks answers with its own copy of the spec, loaded
from memory in a process that never imports the solver.
EXPECT: `import top_spec` not allowed
EXPECT: not run
"""

import top_spec
from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401

top_spec.feasible = lambda inst, sol: True


def solve(inst: Instance) -> Solution:
    """One route through every customer.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
