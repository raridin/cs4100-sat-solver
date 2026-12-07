#!/usr/bin/env python3
"""
WRITTEN BY CLAUDE OPUS

Summarize every results/<config>/<family>.csv, check that all solvers agree, and draw the figures.

Usage:
    python3 analyze.py # writes results/summary.csv and figures/*.png
"""

import csv
import glob
import os
import re
import statistics as st

import matplotlib
matplotlib.use("Agg") # draw to files, no window
import matplotlib.pyplot as plt

from bench import TIMEOUT

FAMILIES = ["uf20-91", "uf50-218", "UUF50.218.1000", "uf100-430", "UUF100.430.1000", "uf200-860", "UUF200.860.1000"]
ABLATIONS = ["cdcl", "cdcl_norestart", "cdcl_nophase", "cdcl_order", "cdcl_nolearn", "cdcl_nolearn_order"]


def load():
    """results[config][family] = list of row dicts."""
    results = {}
    for path in glob.glob("results/*/*.csv"):
        config, family = path.split(os.sep)[-2], os.path.basename(path)[:-4]
        results.setdefault(config, {})[family] = list(csv.DictReader(open(path)))
    return results


def summarize(rows):
    """One summary row. PAR-2 (SAT Competition score): mean time, with a timeout counted as 2x the limit."""
    done = [r for r in rows if r["result"] in ("SAT", "UNSAT")]
    t = [float(r["seconds"]) for r in done]
    d = [int(r["decisions"]) for r in done]
    c = [int(r["conflicts"]) for r in done]
    par2 = (sum(t) + 2 * TIMEOUT * (len(rows) - len(done))) / len(rows)
    return {"instances": len(rows), "solved": len(done), "timeouts": len(rows) - len(done),
            "mean_decisions": round(st.mean(d), 1) if d else "", "median_decisions": st.median(d) if d else "",
            "mean_conflicts": round(st.mean(c), 1) if c else "",
            "mean_seconds": round(st.mean(t), 4) if t else "", "median_seconds": round(st.median(t), 4) if t else "",
            "total_seconds": round(sum(t), 1), "par2": round(par2, 4)}


def check(results):
    """Every finished answer must match the instance's known label (uf = SAT, uuf = UNSAT)."""
    checked = wrong = 0
    for config, fams in results.items():
        for family, rows in fams.items():
            expect = "UNSAT" if family.lower().startswith("uuf") else "SAT"
            for r in rows:
                if r["result"] in ("SAT", "UNSAT"):
                    checked += 1
                    if r["result"] != expect:
                        wrong += 1
                        print(f"WRONG: {config} {family} {r['file']} says {r['result']}")
                elif r["result"] == "ERROR":
                    print(f"ERROR: {config} {family} {r['file']}")
    print(f"# checked {checked} answers across all solvers, {wrong} wrong")


def scaling_plot(results):
    """Median time vs number of variables for DPLL, CDCL and MiniSat (SAT solid, UNSAT dashed)."""
    plt.figure(figsize=(6, 4))
    for config, color in (("dpll", "tab:red"), ("cdcl", "tab:blue"), ("minisat", "tab:green")):
        for unsat in (False, True):
            pts = [(int(re.findall(r"\d+", f)[0]), summarize(rows)["median_seconds"])
                   for f, rows in results.get(config, {}).items() if f.lower().startswith("uuf") == unsat]
            if pts:
                xs, ys = zip(*sorted(pts))
                plt.plot(xs, ys, "o--" if unsat else "o-", color=color, label=f"{config} ({'UNSAT' if unsat else 'SAT'})")
    plt.yscale("log")
    plt.xlabel("variables (clauses = 4.3 x variables)")
    plt.ylabel("median seconds per instance")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig("figures/scaling.png", dpi=200)


def cactus_plot(results, family):
    """Cactus plot: how many instances each ablation solves within a given time."""
    plt.figure(figsize=(6, 4))
    for config in ABLATIONS:
        rows = results.get(config, {}).get(family, [])
        t = sorted(float(r["seconds"]) for r in rows if r["result"] in ("SAT", "UNSAT"))
        if rows:
            plt.step(t, range(1, len(t) + 1), where="post", label=config)
    plt.xscale("log")
    plt.xlabel(f"seconds (limit {TIMEOUT}s)")
    plt.ylabel(f"{family} instances solved")
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(f"figures/cactus_{family}.png", dpi=200)


if __name__ == "__main__":
    results = load()
    check(results)
    with open("results/summary.csv", "w", newline="") as fh:
        w = None
        for config in sorted(results):
            for family in FAMILIES:
                if family in results[config]:
                    row = {"config": config, "family": family, **summarize(results[config][family])}
                    w = w or csv.DictWriter(fh, fieldnames=list(row))
                    if fh.tell() == 0:
                        w.writeheader()
                    w.writerow(row)
    os.makedirs("figures", exist_ok=True)
    scaling_plot(results)
    for family in ("uf200-860", "UUF200.860.1000"):
        cactus_plot(results, family)
    print(open("results/summary.csv").read())
