"""Child process of the Python judge: the ONLY process that imports the solver.

Usage (only by src/judge/python_judge.py, from a private copy):  python -B py_runner.py <py_dir> <model>
Protocol: one instance per line on stdin, as JSON `[n, m, tmax, prizes, dist]`; one answer per
line on stdout, `{"sol": [[...], ...]}` or `{"error": "..."}`. The parent built the instances and
checks the answers with its own copy of the spec, loaded before this process started; nothing this
process says about instances is used. Anything the solver prints goes to stderr.
"""

import importlib
import json
import sys


def normalize(raw: object) -> list[list[int]]:
    """Accept only a tuple of tuples of plain ints (no subclasses with tricks)."""
    if type(raw) is not tuple or any(type(r) is not tuple for r in raw):
        raise TypeError(f"solve must return tuple[tuple[int, ...], ...], got {type(raw).__name__}")
    if any(type(v) is not int for r in raw for v in r):
        raise TypeError("solve must return plain int nodes")
    return [list(r) for r in raw]


def main(py_dir: str, model: str) -> int:
    """Answer instances until stdin closes."""
    answers = sys.stdout
    sys.stdout = sys.stderr  # the solver's prints cannot corrupt the protocol
    sys.path.insert(0, py_dir)
    import top_spec
    solver = importlib.import_module(f"solver_{model}")
    for line in sys.stdin:
        n, m, tmax, prizes, dist = json.loads(line)
        inst = top_spec.Instance(n, m, tmax, tuple(prizes), tuple(tuple(r) for r in dist))
        try:
            reply = {"sol": normalize(solver.solve(inst))}
        except Exception as exc:  # the solver crashed or returned a wrong type
            reply = {"error": f"{type(exc).__name__}: {exc}"}
        answers.write(json.dumps(reply) + "\n")
        answers.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
