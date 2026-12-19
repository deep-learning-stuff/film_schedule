import sys
import time

Day = list[tuple[int, int]]  # (movie, room)
Schedule = list[set[int]]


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
    with open(path, "w") as out:
        out.write(f"{runtime:.1f}\n")
        out.write(f"{days}\n")
        for day in range(days):
            for room_idx, movie_idx in enumerate(schedule[day]):
                out.write(f"{movies[movie_idx]} {day + 1} {rooms[room_idx]}\n")


def is_valid(
    i: int, d: int, schedule: Schedule, restrictions: list[set[int]], n_rooms: int
) -> bool:
    if len(schedule[d]) >= n_rooms:
        return False

    for m in schedule[d]:
        if i in restrictions[m]:
            return False

    return True


def solve_schedule_exhaustive(
    n_movies: int, restrictions: list[set[int]], n_rooms: int
) -> tuple[int, Schedule]:
    schedule: Schedule = []  # every set is a day of the films projected that day
    best_num_days: int = n_movies + 1
    best_schedule: list[set[int]] = []

    def solve_rec(i: int):  # i is the movie assigned each recursive iteration
        nonlocal best_num_days, best_schedule
        days_opened = len(schedule)
        if days_opened >= best_num_days:
            return

        if i == n_movies:
            best_num_days = days_opened
            best_schedule = [set(day) for day in schedule]
            # write output file
            return

        for d in range(days_opened):
            if is_valid(i, d, schedule, restrictions, n_rooms):
                schedule[d].add(i)
                solve_rec(i + 1)
                schedule[d].remove(i)

        schedule.append({i})  # check the new day case
        solve_rec(i + 1)
        schedule.pop()

    solve_rec(0)

    return (best_num_days, best_schedule)


def main() -> None:
    input_path, output_path = sys.argv[1], sys.argv[2]
    movies, restrictions, rooms = read_input(input_path)

    t_start = time.perf_counter()
    days, schedule = solve_schedule_exhaustive(len(movies), restrictions, len(rooms))
    runtime = time.perf_counter() - t_start

    print_result(output_path, runtime, days, schedule, movies, rooms)


if __name__ == "__main__":
    main()
