#!/usr/bin/env python3
"""
WRITTEN BY CLAUDE OPUS 

Benchmark runner: solve every instance in one or more folders, 7 at a time, with a time limit.

Each instance runs in its own process, so a slow one can be killed without losing the rest.
Writes OUT_DIR/<folder name>.csv with the same columns the solvers print.

Usage:
    python3 bench.py OUT_DIR SOLVER.py [solver flags] -- FOLDER [FOLDER ...]
    python3 bench.py results/cdcl_nolearn cdcl.py --no-learning -- Benchmarks/uf50-218 Benchmarks/UUF50.218.1000
"""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

TIMEOUT = 60  # seconds per instance before we give up on it
JOBS = 7      # instances solved in parallel (same as our earlier runs)


def run(cmd, path):
    """Solve one instance in a new process. Returns its CSV row, or a TIMEOUT/ERROR row."""
    name = os.path.basename(path)
    try:
        out = subprocess.run(cmd + [path], capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired: # killed at the time limit
        return f"{name},TIMEOUT,,,{TIMEOUT}"
    if out.returncode != 0: # solver crashed or its model check failed
        return f"{name},ERROR,,,"
    return out.stdout.strip().splitlines()[-1] # the solver's own row for this file


def number(path):
    """Instance number from a name like uf20-0999.cnf, for natural sort order."""
    return int(re.findall(r"\d+", os.path.basename(path))[-1])


if __name__ == "__main__":
    split = sys.argv.index("--")
    out_dir, cmd, folders = sys.argv[1], [sys.executable] + sys.argv[2:split], sys.argv[split + 1:]
    os.makedirs(out_dir, exist_ok=True)
    for folder in folders:
        files = sorted((os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".cnf")), key=number)
        with ThreadPoolExecutor(JOBS) as pool: # threads only wait on the solver processes
            rows = list(pool.map(lambda f: run(cmd, f), files))
        out = os.path.join(out_dir, os.path.basename(folder.rstrip("/")) + ".csv")
        with open(out, "w") as fh:
            fh.write("file,result,decisions,conflicts,seconds\n" + "\n".join(rows) + "\n")
        timeouts = sum(",TIMEOUT," in r for r in rows)
        print(f"# {out}: {len(rows)} instances, {timeouts} timeouts", file=sys.stderr)
