#!/usr/bin/env python3
"""Reference baseline: MiniSat 2.2 (Een & Sorensson 2003) through PySAT (Ignatiev, Morgado & Marques-Silva 2018).

Same command line and CSV output as dpll.py and cdcl.py, so bench.py can run all three.

Usage:
    python3 minisat.py file.cnf # solve one instance
    python3 minisat.py uf20-91/ # solve every .cnf in a folder
"""

import os
import sys
import time

from pysat.solvers import Minisat22

from dpll import parse  # same SATLIB DIMACS reader as our solvers


def solve(path):
    """Return (sat, decisions, conflicts, seconds). Time includes parsing, like our solvers."""
    start = time.time()
    with Minisat22(bootstrap_with=parse(path)) as s: # load the clauses into MiniSat
        sat = s.solve()
        st = s.accum_stats() # MiniSat's own counters
    return sat, st["decisions"], st["conflicts"], time.time() - start


if __name__ == "__main__":
    target = sys.argv[1]
    if os.path.isdir(target):
        files = sorted(os.path.join(target, f) for f in os.listdir(target) if f.endswith(".cnf"))
    else:
        files = [target]

    total = 0.0
    print("file,result,decisions,conflicts,seconds")
    for f in files:
        sat, decisions, conflicts, secs = solve(f)
        total += secs
        print(f"{os.path.basename(f)},{'SAT' if sat else 'UNSAT'},{decisions},{conflicts},{secs:.4f}")
    print(f"# {len(files)} instances, {total:.2f}s total", file=sys.stderr)
