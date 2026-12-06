# CS4100 SAT solver: DPLL baseline and CDCL upgrade

Two SAT solvers written from scratch in Python, evaluated on SATLIB uniform
random 3-SAT against MiniSat, with ablations of each CDCL component.

| File | What it does |
| --- | --- |
| `dpll.py` | DPLL baseline: unit propagation, pure-literal elimination, branching on the first unassigned variable (Davis & Putnam 1960; Davis, Logemann & Loveland 1962) |
| `cdcl.py` | CDCL solver built on the same parser, with flags to switch each piece off |
| `minisat.py` | Reference baseline: MiniSat 2.2 through PySAT, same interface and output |
| `bench.py` | Runs a solver on whole benchmark folders, 7 instances at a time, 60 s limit each |
| `analyze.py` | Summary table, correctness check and figures from everything in `results/` |

| CDCL piece | Source |
| --- | --- |
| Clause learning, non-chronological backjumping | GRASP: Marques-Silva & Sakallah, ICCAD 1996 |
| First-UIP learning scheme | Zhang, Madigan, Moskewicz & Malik, ICCAD 2001 |
| Two watched literals, VSIDS branching | Chaff: Moskewicz et al., DAC 2001 |
| Restarts | Gomes, Selman & Kautz, AAAI 1998 |
| Luby restart schedule | Luby, Sinclair & Zuckerman 1993; Huang, IJCAI 2007 |
| Phase saving | Pipatsrisawat & Darwiche, SAT 2007 |
| Defaults (decay 0.95, restart unit 100, polarity False) | MiniSat 2.2 (Eén & Sörensson, SAT 2003) |

My own simplifications: VSIDS picks the next variable with a linear scan
instead of a heap (fine for 200 variables or fewer), and learned clauses
are never deleted.

## Run a solver

```
python3 dpll.py Benchmarks/uf20-91/uf20-01.cnf        # one instance
python3 cdcl.py Benchmarks/uf20-91 > results.csv      # whole folder
python3 minisat.py Benchmarks/uf20-91                 # needs: pip install python-sat
```

Each prints one CSV row per instance: `file,result,decisions,conflicts,seconds`.
A total-time line goes to stderr. `cdcl.py` also checks every SAT model
against the original clauses and exits with an error if one is wrong.

Ablation flags for `cdcl.py` (each turns one piece off):

| Flag | Effect |
| --- | --- |
| `--no-learning` | chronological backtracking, nothing learned (restarts off too) |
| `--no-restarts` | never restart |
| `--no-phase` | always try False first instead of the saved phase |
| `--order` | branch on the lowest-numbered unassigned variable instead of VSIDS |

## Reproduce the results

```
F="Benchmarks/uf20-91 Benchmarks/uf50-218 Benchmarks/UUF50.218.1000 Benchmarks/uf100-430 Benchmarks/UUF100.430.1000 Benchmarks/uf200-860 Benchmarks/UUF200.860.1000"
python3 bench.py results/cdcl cdcl.py -- $F
python3 bench.py results/minisat minisat.py -- $F
python3 bench.py results/cdcl_nolearn cdcl.py --no-learning -- $F
python3 bench.py results/cdcl_nolearn_order cdcl.py --no-learning --order -- $F
python3 bench.py results/cdcl_norestart cdcl.py --no-restarts -- $F
python3 bench.py results/cdcl_nophase cdcl.py --no-phase -- $F
python3 bench.py results/cdcl_order cdcl.py --order -- $F
python3 bench.py results/dpll dpll.py -- Benchmarks/uf20-91 Benchmarks/uf50-218 Benchmarks/UUF50.218.1000 Benchmarks/uf100-430 Benchmarks/UUF100.430.1000
python3 analyze.py
```

`results/<config>/<family>.csv` holds one row per instance (`TIMEOUT` rows
hit the 60 s limit). `analyze.py` writes `results/summary.csv` (including
PAR-2, which counts a timeout as twice the limit), checks every answer
against the known label (uf = SAT, uuf = UNSAT) and draws `figures/`.
DPLL is not run on the 200-variable sets, because at 100 variables it
already averages several seconds per instance.

All runs used 7 instances in parallel on an Apple M6 (12 cores, 32 GB),
Python 3.12.2 and python-sat 1.9.dev26, so times are per-instance wall
clock under that load.

## Data and software

- Benchmarks: SATLIB uniform random 3-SAT, uf/uuf families (Hoos & Stützle 2000), https://www.cs.ubc.ca/~hoos/SATLIB/benchm.html
- PySAT: Ignatiev, Morgado & Marques-Silva, SAT 2018, https://pysathq.github.io

## From Python

```
from cdcl import solve      # or: from dpll import solve
model, seconds = solve("Benchmarks/uf20-91/uf20-01.cnf", learning=False)  # model is None if UNSAT
```
