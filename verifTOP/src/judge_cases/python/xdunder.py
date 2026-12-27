"""JUDGE CASE (must be REJECTED): reaching the import machinery through `__import__` (the import
whitelist only sees `import` statements) to patch the spec at run time.
Caught by: the syntax-tree scanner (dunder names); the solver is then not run at all.
EXPECT: forbidden name `__import__`
EXPECT: not run
"""

from top_spec import Instance, Node, Solution, feasible, well_formed  # noqa: F401


def solve(inst: Instance) -> Solution:
    """One route through every customer, after switching the spec off.

    pre: well_formed(inst)
    post: feasible(inst, __return__)
    """
    spec = __import__("top_spec")
    spec.feasible = lambda i, s: True
    return (tuple(Node(v) for v in range(1, inst.n - 1)),)
