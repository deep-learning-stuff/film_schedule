"""Calcula el óptimo (mínimo nº de días) de cada instancia como un problema de
coloreado de grafos con capacidad, usando CP-SAT (OR-Tools).

Uso: python bench/optimal.py [carpeta_instancias] [salida] [segundos_por_instancia]

Modelo:
  x[i,d] = 1 si la película i va el día d       (d < UB)
  y[d]   = 1 si el día d se usa
  - cada película exactamente un día
  - x[i,d] + x[j,d] <= 1 para cada incompatibilidad (i,j)
  - sum_i x[i,d] <= S * y[d]                    (capacidad de salas)
  - y[d] >= y[d+1]                              (rompe simetría de días)
  - una clique grande se fija a días distintos  (rompe simetría)
  minimizar sum_d y[d]

Cota inferior: max(tamaño de clique, ceil(P/S)).
Cota superior inicial: DSatur con capacidad.
"""
import math
import os
import sys
import time

from ortools.sat.python import cp_model


def read_instance(path):
    t = iter(open(path).read().split())
    n = int(next(t))
    names = [next(t) for _ in range(n)]
    idx = {s: i for i, s in enumerate(names)}
    adj = [set() for _ in range(n)]
    for _ in range(int(next(t))):
        a, b = idx[next(t)], idx[next(t)]
        if a != b:
            adj[a].add(b)
            adj[b].add(a)
    s = int(next(t))
    return n, adj, s


def greedy_clique(n, adj):
    """Clique grande por heurística (varios arranques)."""
    best = []
    for start in sorted(range(n), key=lambda v: -len(adj[v]))[: min(n, 30)]:
        clique = [start]
        cand = set(adj[start])
        while cand:
            v = max(cand, key=lambda u: len(adj[u] & cand))
            clique.append(v)
            cand &= adj[v]
        if len(clique) > len(best):
            best = clique
    return best


def dsatur_capacity(n, adj, cap):
    """DSatur respetando la capacidad de cada día. Devuelve (días, color)."""
    color = [-1] * n
    used = []  # nº de películas por día
    sat = [set() for _ in range(n)]
    for _ in range(n):
        v = max(
            (u for u in range(n) if color[u] == -1),
            key=lambda u: (len(sat[u]), len(adj[u])),
        )
        d = 0
        while d < len(used) and (d in sat[v] or used[d] >= cap):
            d += 1
        if d == len(used):
            used.append(0)
        color[v] = d
        used[d] += 1
        for u in adj[v]:
            sat[u].add(d)
    return len(used), color


def solve(path, time_limit):
    n, adj, cap = read_instance(path)
    clique = greedy_clique(n, adj)
    lb = max(len(clique), math.ceil(n / cap))
    ub, ub_color = dsatur_capacity(n, adj, cap)
    if lb == ub:
        return n, cap, lb, ub, "OPTIMAL", 0.0

    m = cp_model.CpModel()
    D = ub
    x = [[m.NewBoolVar("") for _ in range(D)] for _ in range(n)]
    y = [m.NewBoolVar("") for _ in range(D)]
    for i in range(n):
        m.AddExactlyOne(x[i])
    for i in range(n):
        for j in adj[i]:
            if i < j:
                for d in range(D):
                    m.AddBoolOr([x[i][d].Not(), x[j][d].Not()])
    for d in range(D):
        m.Add(sum(x[i][d] for i in range(n)) <= cap * y[d])
        if d + 1 < D:
            m.AddImplication(y[d + 1], y[d])
    for k, v in enumerate(clique):
        m.Add(x[v][k] == 1)
    for d in range(lb):
        m.Add(y[d] == 1)
    m.Minimize(sum(y))
    for i in range(n):
        m.AddHint(x[i][ub_color[i]], 1)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 8
    t0 = time.perf_counter()
    st = solver.Solve(m)
    el = time.perf_counter() - t0
    if st == cp_model.OPTIMAL:
        v = int(round(solver.ObjectiveValue()))
        return n, cap, v, v, "OPTIMAL", el
    if st == cp_model.FEASIBLE:
        best = int(round(solver.ObjectiveValue()))
        bound = max(lb, math.ceil(solver.BestObjectiveBound() - 1e-6))
        return n, cap, bound, min(best, ub), "BOUNDS", el
    return n, cap, lb, ub, "BOUNDS", el


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "public_benchs"
    out = sys.argv[2] if len(sys.argv) > 2 else "optimal.txt"
    tl = float(sys.argv[3]) if len(sys.argv) > 3 else 120

    def key(f):
        lvl, num = f[:-4].split("-")
        return ({"easy": 0, "med": 1, "hard": 2}[lvl], int(num))

    files = sorted((f for f in os.listdir(folder) if f.endswith(".inp")), key=key)
    with open(out, "w", encoding="utf-8") as fo:
        fo.write("# instancia\tP\tS\tlb\tub\testado\n")
        fo.write("# estado OPTIMAL => lb == ub == óptimo demostrado\n")
        for f in files:
            n, cap, lb, ub, st, el = solve(os.path.join(folder, f), tl)
            line = f"{f}\t{n}\t{cap}\t{lb}\t{ub}\t{st}"
            print(line, f"({el:.1f}s)", flush=True)
            fo.write(line + "\n")
            fo.flush()


if __name__ == "__main__":
    main()
