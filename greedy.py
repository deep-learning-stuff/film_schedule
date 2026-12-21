import sys
import time

Schedule = list[int]

# No need for is_valid as we're building a valid greedy solution
# EXPLAIN ALG

def read_input(path: str) -> tuple[list[str], list[set[int]], list[str], list[bool]]:
    """Reads the instance and returns movie names, conflict lists (by index) and room names."""
    tokens = iter(open(path).read().split())

    n = int(next(tokens))
    movies = [next(tokens) for _ in range(n)]
    movie_index = {
        movie: i for i, movie in enumerate(movies)
    }
    problematic = [False] * n
    n_res = int(next(tokens))
    restrictions: list[set[int]] = [set() for _ in range(n)]
    for _ in range(n_res):
        i1, i2 = movie_index[next(tokens)], movie_index[next(tokens)]
        restrictions[i1].add(i2)
        restrictions[i2].add(i1)
        # Repetitive but O(1)
        problematic[i1] = True
        problematic[i2] = True

    n_rooms = int(next(tokens))
    rooms = [next(tokens) for _ in range(n_rooms)]

    return movies, restrictions, rooms, problematic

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

def solve_greedy(n: int, restrictions: list[set[int]], max_cap: int, problematic: list[bool]) -> tuple[int, list[int]]:
        days_cap = [0] * n
        schedule = [-1] * n
        placed = 0

        while placed < n:
            film = pick_movie(schedule, restrictions)

            for day in range(n):
                if days_cap[day] < max_cap and all(
                    schedule[other] != day
                    for other in restrictions[film]
                ):
                    schedule[film] = day
                    days_cap[day] += 1
                    placed += 1
                    break

        days = sum(count > 0 for count in days_cap)
        return days, schedule

def pick_movie(schedule: Schedule, restrictions: list[set[int]]) -> int:
    """Returns the index of the next movie to assign taking into account first the saturation and then the number of conflicts."""

    best_movie, best_key = -1, (-1, -1)
    for f in range((len(schedule))):
        if schedule[f] == -1:
            sat = len({schedule[g] for g in restrictions[f] if schedule[g] != -1})
            key = (sat, len(restrictions[f]))

            if key > best_key:
                best_movie, best_key = f, key

    return best_movie

def main() -> None:
    input_path, output_path = sys.argv[1], sys.argv[2]
    movies, restrictions, rooms, problematic = read_input(input_path)

    t_start = time.perf_counter()
    days, schedule = solve_greedy(len(movies), restrictions, len(rooms), problematic)
    runtime = time.perf_counter() - t_start

    print_result(output_path, runtime, days, schedule, movies, rooms)


if __name__ == "__main__":
    main()
