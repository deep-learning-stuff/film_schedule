import math
import random
import yogi
from collections import deque

Sol = list[int]
Move = tuple[int, int]  # movie, day
Restrictions = list[set[int]]


# we define the cost as the num of conflicts, so we want to minimize it
def total_conflicts(day_of: list[int], restrictions: Restrictions) -> int:
    return sum(
        1
        for f in range(len(day_of))
        for g in restrictions[f]
        if g > f and day_of[g] == day_of[f]
    )


def delta_move(
    f: int, new_d: int, day_of: list[int], restrictions: Restrictions
) -> int:
    old_d = day_of[f]
    before = sum(1 for g in restrictions[f] if day_of[g] == old_d)
    after = sum(1 for g in restrictions[f] if day_of[g] == new_d)
    return after - before


# change
def calculate_neighbours(n: int, ac: Sol) -> list[tuple[Move, Sol]]:
    neighbours: list[tuple[Move, Sol]] = []
    for i in range(1, n - 1):
        for j in range(i + 1, n):
            v = ac[:]
            v[i], v[j] = v[j], v[i]
            move = (min(ac[i], ac[j]), max(ac[i], ac[j]))
            neighbours.append((move, v))

    return neighbours


def tsp_tabu_list(
    n_movies: int,
    restrictions: Restrictions,
    n_rooms: int,
    runs: int,
    ite: int,
    tl_sizes: list[int],
) -> list[list[int]]:

    def solve(
        ac: Sol, tl_size: int
    ) -> tuple[int, Sol]:  # used for calcualting if is posible with 1 day less
        best, best_cost = ac[:], total_conflicts(ac, restrictions)

        tl: deque[Move] = deque(maxlen=tl_size)  # ya hace la fifo con size max
        before_cost = total_conflicts(ac, restrictions)

        for _ in range(ite):
            neighbours = calculate_neighbours(n_movies, ac)
            costs = [
                before_cost + delta_move(f, new_d, ac, restrictions)
                for f, new_d in neighbours
            ]

            valid_neigh = [
                (move, neigh, c)
                for (move, neigh), c in zip(neighbours, costs)
                if move not in tl or c < best_cost
            ]

            if not valid_neigh:
                valid_neigh = [
                    (move, sol, c) for (move, sol), c in zip(neighbours, costs)
                ]

            move, sol, c = min(valid_neigh, key=lambda x: x[2])
            tl.append(move)
            if c < best_cost:
                best, best_cost = sol[:], c

            ac = sol

        return best_cost, best

    results: list[list[int]] = []

    for tl_size in tl_sizes:
        run: list[int] = []
        for _ in range(runs):
            c, _ = solve(tl_size)
            run.append(c)

        results.append(run)

    return results


def tsp_simulated_annealing(
    n: int, M: list[list[int]], runs: int, ite: int, alfa: float, T0s: list[float]
) -> list[list[int]]:

    def solve(T0: float) -> list[int]:
        run_res: list[int] = []

        for _ in range(runs):
            ac = [0] + random.sample(range(1, n), n - 1)
            ac_cost = calc_cost(n, M, ac)
            best_cost = ac_cost
            temp = T0

            for _ in range(ite):
                v = ac[:]
                swap = random.randint(1, n - 2)  # randint incluye los extremos
                v[swap], v[swap + 1] = v[swap + 1], v[swap]
                n_cost = calc_cost(n, M, v)

                dif = n_cost - ac_cost

                # exp solo se calcula si dif > 0 (evita OverflowError)
                if dif <= 0 or (temp > 0 and random.random() < math.exp(-dif / temp)):
                    ac = v
                    ac_cost = n_cost
                    best_cost = min(best_cost, ac_cost)

                temp *= alfa

            run_res.append(best_cost)
        return run_res

    return [solve(T0) for T0 in T0s]


def print_table(
    title: str,
    param: str,
    values: list[int] | list[float],
    results: list[list[int]],
    opt_cost: int,
    runs: int,
) -> None:
    print(f"\n{title}")
    header = f"{param:>7} | {'%':>6} | {'Mejor':>6} | {'Media':>7}"
    print(header)
    print("-" * len(header))
    for value, res in zip(values, results):
        hits = res.count(opt_cost)
        print(
            f"{value:>7g} | {100 * hits / runs:>5.1f}% | "
            f"{min(res):>6} | {sum(res) / runs:>7.2f}"
        )


def solve_metaheuristic(
    n: int,
    M: list[list[int]],
    runs: int,
    ite: int,
    tl_sizes: list[int],
    alfa: float,
    T0s: list[float],
) -> None:

    res_tabu = tsp_tabu_list(n, M, runs, ite, tl_sizes)
    res_sa = tsp_simulated_annealing(n, M, runs, ite, alfa, T0s)

    print(f"runs={runs}  ite={ite}")

    print_table("TABU SEARCH", "TL size", tl_sizes, res_tabu, opt_cost, runs)
    print_table(f"SIMULATED ANNEALING (alfa={alfa})", "T0", T0s, res_sa, opt_cost, runs)


def main() -> None:
    n = yogi.read(int)
    M = [[yogi.read(int) for _ in range(n)] for _ in range(n)]

    runs, ite = yogi.read(int), yogi.read(int)

    num_tl_sizes = yogi.read(int)
    tl_sizes = [yogi.read(int) for _ in range(num_tl_sizes)]

    alfa = yogi.read(float)
    num_T0s = yogi.read(int)
    T0s = [yogi.read(float) for _ in range(num_T0s)]

    solve_metaheuristic(n, M, runs, ite, tl_sizes, alfa, T0s)


if __name__ == "__main__":
    main()
