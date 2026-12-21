"""Benchmark genérico: tiempo por instancia/nivel, validez (checker) y gap con el óptimo.

Uso: python bench/bench.py <solver.py> [--limit SEG] [--jobs N] [--insts CARPETA] [--opt optimal.txt]

Si el solver supera --limit se mata y se marca como TIMEOUT.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_optimal(path):
    opt = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or not line.strip():
                continue
            f, _, _, lb, ub, st = line.split("\t")
            opt[f] = (int(lb), int(ub), st.strip())
    return opt


def run_one(solver, inp, out, limit):
    t0 = time.perf_counter()
    timeout = False
    try:
        subprocess.run([sys.executable, solver, inp, out], timeout=limit,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        timeout = True
    wall = time.perf_counter() - t0
    if not os.path.exists(out):
        return wall, None, "TIMEOUT" if timeout else "NO-OUT"
    try:
        days = int(open(out).read().split("\n")[1])
    except (IndexError, ValueError):
        return wall, None, "BAD-OUT"
    chk = subprocess.run([sys.executable, os.path.join(ROOT, "checker.py"), inp, out],
                         capture_output=True, text=True)
    if chk.returncode != 0:
        return wall, days, "FAIL"
    return wall, days, "TO+OK" if timeout else "OK"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("solver")
    ap.add_argument("--limit", type=float, default=5.0)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--insts", default=os.path.join(ROOT, "public_benchs"))
    ap.add_argument("--opt", default=os.path.join(ROOT, "optimal.txt"))
    a = ap.parse_args()
    opt = load_optimal(a.opt)

    def key(f):
        lvl, num = f[:-4].split("-")
        return ({"easy": 0, "med": 1, "hard": 2}[lvl], int(num))

    files = sorted((f for f in os.listdir(a.insts) if f.endswith(".inp")), key=key)
    tmp = tempfile.mkdtemp()
    with ThreadPoolExecutor(a.jobs) as ex:
        futs = {f: ex.submit(run_one, a.solver, os.path.join(a.insts, f),
                             os.path.join(tmp, f[:-4] + ".out"), a.limit) for f in files}
        res = {f: futs[f].result() for f in files}

    print(f"solver: {a.solver}   límite: {a.limit:.0f}s\n")
    print(f"{'instancia':<14}{'wall(s)':>9}{'estado':>9}{'días':>6}{'ópt':>8}{'gap':>6}")
    per_level = defaultdict(list)
    for f in files:
        wall, days, st = res[f]
        lb, ub, ost = opt.get(f, (None, None, "?"))
        ref = str(ub) if ost == "OPTIMAL" else (f"{lb}-{ub}" if lb is not None else "?")
        gap = f"+{days - ub}" if days is not None and ub is not None else ""
        print(f"{f:<14}{wall:>9.2f}{st:>9}{days if days is not None else '-':>6}{ref:>8}{gap:>6}")
        per_level[f.split("-")[0]].append((wall, days, ub, st))

    print("\nResumen por nivel:")
    for lvl in ("easy", "med", "hard"):
        r = per_level[lvl]
        if not r:
            continue
        walls = [w for w, *_ in r]
        solved = [x for x in r if x[3] in ("OK", "TO+OK")]
        hits = sum(1 for _, d, u, _ in solved if u is not None and d == u)
        to = sum(1 for x in r if x[3] in ("TIMEOUT", "TO+OK"))
        print(f"  {lvl:<5} media {sum(walls)/len(r):.2f}s  máx {max(walls):.2f}s  "
              f"resueltas {len(solved)}/{len(r)}  timeouts {to}  "
              f"óptimas {hits}/{len(r)}  días de más (resueltas): "
              f"{sum(d - u for _, d, u, _ in solved if u is not None)}")
    over = [f for f in files if res[f][2] in ("TIMEOUT", "TO+OK")]
    print(f"\n¿Alguna supera {a.limit:.0f}s? ", f"Sí: {', '.join(over)}" if over else "No")


if __name__ == "__main__":
    main()
