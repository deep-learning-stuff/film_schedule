import sys
import time

Day = list[tuple[int, int]]  # (movie, room)
Schedule = list[int]

# No need for is_valid as we're building a valid greedy solution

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
    days_cap = [0 for _ in range(n)] # How many films for day i (at much we need n days)
    used = [False] * n
    schedule = [-1 for _ in range(n)]  # schedule[i] = day assigned to movie i

    # while placed < n: # Not placed all films
    # Loop for problematic
    for i in range(n):
        if not used[i] and problematic[i]:
            used[i] = True
            j = 0
            while True:
                if days_cap[j] < max_cap:
                    if all(schedule[d] != j for d in restrictions[i]):
                        schedule[i] = j
                        days_cap[j] += 1
                        break
                j += 1

    for i in range(n):
            if not used[i]:
                used[i] = True
                j = 0
                while True:
                    if days_cap[j] < max_cap:
                        schedule[i] = j
                        days_cap[j] += 1
                        break
                    j += 1

    return sum(count > 0 for count in days_cap), schedule


def main() -> None:
    input_path, output_path = sys.argv[1], sys.argv[2]
    movies, restrictions, rooms, problematic = read_input(input_path)

    t_start = time.perf_counter()
    days, schedule = solve_greedy(len(movies), restrictions, len(rooms), problematic)
    runtime = time.perf_counter() - t_start

    print_result(output_path, runtime, days, schedule, movies, rooms)


if __name__ == "__main__":
    main()
