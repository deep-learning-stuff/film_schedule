import math
import sys
import time

Schedule = list[int]

def read_input(path: str) -> tuple[list[str], list[set[int]], list[str]]:
    """Reads the instance and returns movie names, conflict lists (by index) and room names."""
    tokens = iter(open(path).read().split())

    n = int(next(tokens))
    movies = [next(tokens) for _ in range(n)]
    movie_index = {
        movie: i for i, movie in enumerate(movies)
    }  # FIX: antes se sobrescribía el dict

    n_res = int(next(tokens))
    restrictions: list[set[int]] = [set() for _ in range(n)]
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
        for movie_idx, day in enumerate(schedule):
            room_idx = next_room[day]
            next_room[day] += 1
            out.write(f"{movies[movie_idx]} {day + 1} {rooms[room_idx]}\n")

def clique_greedy(
    restrictions: list[set[int]]
) -> int: # Lower bound
    """Calculates a the size of clique using a graph coloring heuristic greedy. Returns the size of the clique."""
    n_movies = len(restrictions)
    degrees = [(len(restrictions[i]), i) for i in range(n_movies)]
    degrees.sort(reverse=True)

    clique: list[int] = []
    for _, movie in degrees:
        if all(movie in restrictions[other] for other in clique):
            clique.append(movie)

    return len(clique)

def greedy_upper_bound(
    restrictions: list[set[int]],
    n_rooms: int,
) -> tuple[int, Schedule]: # Upper bound
    """Build a quick valid schedule to use as an initial upper bound."""
    n_movies = len(restrictions)
    schedule = [-1] * n_movies
    days: list[set[int]] = []

    for _ in range(n_movies):
        # DSATUR: choose the unassigned movie whose incompatible movies
        # already occupy the most distinct days; break ties by degree.
        movie = max(
            (f for f in range(n_movies) if schedule[f] == -1),
            key=lambda f: (
                len({
                    schedule[g]
                    for g in restrictions[f]
                    if schedule[g] != -1
                }),
                len(restrictions[f]),
            ),
        )

        # Place it in the first valid day with room.
        for day, films in enumerate(days):
            if len(films) < n_rooms and all(
                schedule[g] != day for g in restrictions[movie]
            ):
                schedule[movie] = day
                films.add(movie)
                break
        else:
            # No existing day works, so open a new one.
            schedule[movie] = len(days)
            days.append({movie})

    return len(days), schedule

def solve_schedule_exhaustive(
    n_movies: int,
    restrictions: list[set[int]],
    n_rooms: int,
    output_path: str,
    movies: list[str],
    rooms: list[str],
) -> tuple[int, Schedule]:
    """Searches the optimal schedule. Every time a better solution is found it is
    written to output_path, so if the execution is stopped the best one is kept."""
    t_start = time.perf_counter()

    schedule = [-1 for _ in range(n_movies)]  # schedule[i] = day assigned to movie i
    conf: list[list[int]] = [
        [0] * n_movies for _ in range(n_movies)
    ]  # conf[f][d] = number of conflicts of movie f with movies assigned to day d
    sat = [
        0 for _ in range(n_movies)
    ]  # sat[f] = number of different days assigned to movies that conflict with movie f
    days_count = [
        0 for _ in range(n_movies)
    ]  # days_count[d] = number of movies assigned to day d

    best_num_days: int = n_movies + 1
    best_schedule: list[int] = []

    lower_bound = max(clique_greedy(restrictions), math.ceil(n_movies / n_rooms))

    best_num_days, best_schedule = greedy_upper_bound(restrictions, n_rooms)

    runtime = time.perf_counter() - t_start
    print_result(
        output_path, runtime, best_num_days, best_schedule, movies, rooms
    ) # Upper bound solution

    def assign(f: int, d: int) -> None:
        schedule[f] = d
        days_count[d] += 1
        for g in restrictions[f]:
            if schedule[g] == -1:
                conf[g][d] += 1
                if conf[g][d] == 1:
                    sat[g] += 1

    def unassign(f: int, d: int) -> None:
        schedule[f] = -1
        days_count[d] -= 1
        for g in restrictions[f]:
            if schedule[g] == -1:
                conf[g][d] -= 1
                if conf[g][d] == 0:
                    sat[g] -= 1

    def pick_movie() -> int:
        """Returns the index of the next movie to assign taking into account first the saturation and then the number of conflicts."""

        best_movie, best_key = -1, (-1, -1)
        for f in range(n_movies):
            if schedule[f] == -1:
                key = (sat[f], len(restrictions[f]))

                if key > best_key:
                    best_movie, best_key = f, key

        return best_movie

    def is_valid(f: int, d: int) -> bool:
        return days_count[d] < n_rooms and conf[f][d] == 0

    def solve_rec(
        i: int, days_used: int = 0
    ) -> bool:  # i is the number of movies assigned so far
        nonlocal best_num_days, best_schedule
        if days_used >= best_num_days:
            return False

        if i == n_movies:
            best_num_days = days_used
            best_schedule = schedule[:]
            runtime = time.perf_counter() - t_start
            print_result(
                output_path, runtime, best_num_days, best_schedule, movies, rooms
            )
            return best_num_days == lower_bound

        f = pick_movie()

        for d in range(days_used):  # try to assign movie i to an existing day
            if is_valid(f, d):
                assign(f, d)
                if solve_rec(i + 1, days_used):  # lower bound
                    return True

                unassign(f, d)

        assign(f, days_used)  # try to assign movie i to a new day
        if solve_rec(i + 1, days_used + 1):
            return True
        unassign(f, days_used)

        return False

    print(f"LB inicial: {lower_bound}, UB greedy: {best_num_days}")
    if best_num_days > lower_bound: # If UB == LB we alr found solution
        solve_rec(0)

    return best_num_days, best_schedule


def main() -> None:
    input_path, output_path = sys.argv[1], sys.argv[2]
    movies, restrictions, rooms = read_input(input_path)

    solve_schedule_exhaustive(
        len(movies), restrictions, len(rooms), output_path, movies, rooms
    )


if __name__ == "__main__":
    main()
