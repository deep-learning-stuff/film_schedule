"""Film festival scheduling with tabu search.

We start with one movie per day, which is always valid. Then we repeatedly remove
one day and use tabu search to repair the schedule. If it succeeds we keep the
shorter schedule and try again with one day less.
"""

import math
import random
import sys
import time
from collections import deque

Schedule = list[int]  # schedule[f] = day assigned to movie f
Restrictions = list[set[int]]  # restrictions[f] = movies incompatible with f
Move = tuple[int, int]  # (movie, day)

TIME_LIMIT = 55.0  # seconds (the maximum allowed is 60)
TABU_SIZE = 20


def read_input(path: str) -> tuple[list[str], Restrictions, list[str]]:
    """Reads the instance and returns movie names, conflict lists (by index) and room names."""
    with open(path) as file:
        tokens = iter(file.read().split())

    n = int(next(tokens))
    movies = [next(tokens) for _ in range(n)]
    movie_index = {movie: i for i, movie in enumerate(movies)}

    n_res = int(next(tokens))
    restrictions: Restrictions = [set() for _ in range(n)]
    for _ in range(n_res):
        i1, i2 = movie_index[next(tokens)], movie_index[next(tokens)]
        restrictions[i1].add(i2)
        restrictions[i2].add(i1)

    n_rooms = int(next(tokens))
    rooms = [next(tokens) for _ in range(n_rooms)]

    return movies, restrictions, rooms


def print_result(
    path: str,
    runtime: float,
    days: int,
    schedule: Schedule,
    movies: list[str],
    rooms: list[str],
) -> None:
    """Overwrites the output file with the given solution."""
    next_room = [0] * days  # next free room for each day
    with open(path, "w") as out:
        out.write(f"{runtime:.1f}\n")
        out.write(f"{days}\n")
        for movie, day in enumerate(schedule):
            out.write(f"{movies[movie]} {day + 1} {rooms[next_room[day]]}\n")
            next_room[day] += 1


def clique_greedy(restrictions: Restrictions) -> int:
    """Returns the size of a clique: all its movies need different days."""
    by_degree = sorted(
        range(len(restrictions)), key=lambda f: len(restrictions[f]), reverse=True
    )
    clique: list[int] = []
    for movie in by_degree:
        if all(movie in restrictions[other] for other in clique):
            clique.append(movie)

    return len(clique)


def count_conflicts(
    schedule: Schedule, days: int, restrictions: Restrictions
) -> list[list[int]]:
    """Returns conf, where conf[f][d] = movies of day d incompatible with movie f."""
    conf = [[0] * days for _ in schedule]
    for f, incompatible in enumerate(restrictions):
        for g in incompatible:
            conf[f][schedule[g]] += 1
    return conf


def total_cost(
    schedule: Schedule, conf: list[list[int]], days_count: list[int], n_rooms: int
) -> int:
    """Incompatible pairs on the same day + movies without a room. 0 means valid."""
    pairs = sum(conf[f][d] for f, d in enumerate(schedule)) // 2
    without_room = sum(max(0, count - n_rooms) for count in days_count)
    return pairs + without_room


def remove_day(schedule: Schedule, days: int) -> Schedule:
    """Removes the day with fewest movies, sending each of them to a random day."""
    days_count = [schedule.count(d) for d in range(days)]
    removed = days_count.index(min(days_count))
    last = days - 1

    new_schedule: Schedule = []
    for d in schedule:
        if d == removed:
            new_schedule.append(random.randrange(last))
        elif d == last:  # the last day takes the number of the removed one
            new_schedule.append(removed)
        else:
            new_schedule.append(d)

    return new_schedule


def tabu_search(
    schedule: Schedule,
    days: int,
    restrictions: Restrictions,
    n_rooms: int,
    deadline: float,
) -> Schedule | None:
    """Moves movies between days until the schedule is valid. Returns None if the
    deadline is reached first."""
    schedule = schedule[:]
    conf = count_conflicts(schedule, days, restrictions)
    days_count = [schedule.count(d) for d in range(days)]
    cost = best_cost = total_cost(schedule, conf, days_count, n_rooms)
    tabu: deque[Move] = deque(maxlen=TABU_SIZE)

    def best_move() -> tuple[int, Move | None]:
        """Returns the best allowed move and its delta (ties are broken at random)."""
        best_delta: float = math.inf
        best_moves: list[Move] = []
        for f, old_d in enumerate(schedule):
            overfull = days_count[old_d] > n_rooms
            if conf[f][old_d] == 0 and not overfull:
                continue  # this movie causes no problem, so we don't move it

            gain = conf[f][old_d] + overfull

    def apply_move(f: int, new_d: int) -> None:
        old_d = schedule[f]
        schedule[f] = new_d
        days_count[old_d] -= 1
        days_count[new_d] += 1
        for g in restrictions[f]:
            conf[g][old_d] -= 1
            conf[g][new_d] += 1
        tabu.append((f, old_d))  # f can't go back to old_d for a while

    while cost > 0:
        if time.perf_counter() >= deadline:
            return None

        delta, move = best_move()
        if move is None:  # everything is tabu: forget the oldest move
            tabu.popleft()
            continue

        apply_move(*move)
        cost += delta
        best_cost = min(best_cost, cost)

    return schedule


def solve_metaheuristic(
    restrictions: Restrictions,
    movies: list[str],
    rooms: list[str],
    output_path: str,
) -> tuple[int, Schedule]:
    """Removes days one by one while tabu search finds a valid schedule. Every
    better solution is written to output_path."""
    t_start = time.perf_counter()
    deadline = t_start + TIME_LIMIT

    n_movies, n_rooms = len(movies), len(rooms)
    lower_bound = max(clique_greedy(restrictions), math.ceil(n_movies / n_rooms))

    days, schedule = n_movies, list(range(n_movies))  # one movie per day
    print_result(output_path, 0.0, days, schedule, movies, rooms)

    while days > lower_bound:
        candidate = remove_day(schedule, days)
        solution = tabu_search(candidate, days - 1, restrictions, n_rooms, deadline)
        if solution is None:
            break

        days, schedule = days - 1, solution
        runtime = time.perf_counter() - t_start
        print_result(output_path, runtime, days, schedule, movies, rooms)

    return days, schedule


def main() -> None:
    input_path, output_path = sys.argv[1], sys.argv[2]
    movies, restrictions, rooms = read_input(input_path)
    solve_metaheuristic(restrictions, movies, rooms, output_path)


if __name__ == "__main__":
    main()

# def tabu_search(
#     restrictions: list[set[int]],
#     n_rooms: int,
#     start: Schedule,
#     k: int,
#     max_iterations: int = 100_000,
# ) -> Schedule | None:
#     """Tries to build a schedule with only k days. Starts with some conflicts and
#     repeatedly moves one conflicting movie to another day. Returns None if it fails."""
#     n_movies = len(restrictions)
#     schedule = [-1] * n_movies
#     days_count = [0] * k
#     # conf[f][d] = movies incompatible with f that are on day d
#     conf = [[0] * k for _ in range(n_movies)]

#     def place(f: int, d: int) -> None:
#         schedule[f] = d
#         days_count[d] += 1
#         for g in restrictions[f]:
#             conf[g][d] += 1

#     def remove(f: int) -> None:
#         d = schedule[f]
#         days_count[d] -= 1
#         for g in restrictions[f]:
#             conf[g][d] -= 1

#     # Keep the previous solution, except for the movies on days that disappear
#     for f in range(n_movies):
#         if start[f] < k:
#             place(f, start[f])
#     for f in range(n_movies):
#         if schedule[f] == -1:
#             free = [d for d in range(k) if days_count[d] < n_rooms]
#             place(f, min(free, key=lambda d: conf[f][d]))

#     conflicts = sum(conf[f][schedule[f]] for f in range(n_movies)) // 2
#     fewest = conflicts
#     tabu = [[0] * k for _ in range(n_movies)]  # iteration until a move is banned

#     for it in range(max_iterations):
#         if conflicts == 0:
#             return schedule

#         best_delta, moves = math.inf, []
#         bad = [f for f in range(n_movies) if conf[f][schedule[f]] > 0]
#         for f in bad:
#             current = conf[f][schedule[f]]
#             for d in range(k):
#                 if d == schedule[f] or days_count[d] >= n_rooms:
#                     continue
#                 delta = conf[f][d] - current
#                 # A banned move is allowed only if it beats the best so far
#                 if tabu[f][d] > it and conflicts + delta >= fewest:
#                     continue
#                 if delta < best_delta:
#                     best_delta, moves = delta, [(f, d)]
#                 elif delta == best_delta:
#                     moves.append((f, d))
#         if not moves:
#             continue

#         f, d = random.choice(moves)
#         old = schedule[f]
#         remove(f)
#         place(f, d)
#         conflicts += best_delta
#         fewest = min(fewest, conflicts)
#         # Forbid going straight back, so it does not loop
#         tabu[f][old] = it + int(0.6 * len(bad)) + random.randrange(10)

#     return schedule if conflicts == 0 else None