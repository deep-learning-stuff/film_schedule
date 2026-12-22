"""Exhaustive search for the film-festival scheduling problem."""

import os
import random
import sys
import time
from typing import List, Optional, Tuple


# The project allows at most three minutes for the exhaustive-search program.
TIME_LIMIT = float(os.environ.get("EXH_TIME_LIMIT", "170.0"))


def read_instance(filename: str) -> Tuple[List[str], List[str], List[int]]:
    """Read an instance and return film names, room names and adjacency masks."""
    with open(filename, "r", encoding="utf-8") as file:
        data = file.read().split()

    pos = 0
    n = int(data[pos])
    pos += 1
    films = data[pos:pos + n]
    pos += n

    film_index = {name: i for i, name in enumerate(films)}

    edge_count = int(data[pos])
    pos += 1
    adjacency = [0] * n
    for _ in range(edge_count):
        u = film_index[data[pos]]
        v = film_index[data[pos + 1]]
        pos += 2
        adjacency[u] |= 1 << v
        adjacency[v] |= 1 << u

    room_count = int(data[pos])
    pos += 1
    rooms = data[pos:pos + room_count]

    return films, rooms, adjacency


def greedy_dsatur(
    adjacency: List[int], room_count: int, rng: random.Random
) -> List[int]:
    """Build a valid coloring using randomized DSATUR."""
    n = len(adjacency)
    colors = [-1] * n
    forbidden = [0] * n
    sizes: List[int] = []
    uncolored = (1 << n) - 1

    while uncolored:
        candidates = []
        best_key = (-1, -1, -1)
        remaining = uncolored

        while remaining:
            bit = remaining & -remaining
            v = bit.bit_length() - 1
            remaining ^= bit
            key = (
                forbidden[v].bit_count(),
                (adjacency[v] & uncolored).bit_count(),
                adjacency[v].bit_count(),
            )
            if key > best_key:
                best_key = key
                candidates = [v]
            elif key == best_key:
                candidates.append(v)

        v = rng.choice(candidates)
        available = [
            c for c in range(len(sizes))
            if sizes[c] < room_count and not (forbidden[v] >> c) & 1
        ]

        if available:
            # Randomized tie-breaking helps produce a tighter initial bound.
            smallest_size = min(sizes[c] for c in available)
            least_used = [c for c in available if sizes[c] == smallest_size]
            color = rng.choice(least_used)
        else:
            color = len(sizes)
            sizes.append(0)

        colors[v] = color
        sizes[color] += 1
        uncolored ^= 1 << v

        color_bit = 1 << color
        neighbors = adjacency[v] & uncolored
        while neighbors:
            bit = neighbors & -neighbors
            u = bit.bit_length() - 1
            neighbors ^= bit
            forbidden[u] |= color_bit

    return colors


def greedy_clique(adjacency: List[int]) -> List[int]:
    """Find a large clique; it provides a lower bound and breaks color symmetry."""
    n = len(adjacency)
    order = sorted(range(n), key=lambda v: adjacency[v].bit_count(), reverse=True)
    best: List[int] = []

    for start in order:
        clique = [start]
        candidates = adjacency[start]
        while candidates:
            remaining = candidates
            vertex = -1
            best_degree = -1
            while remaining:
                bit = remaining & -remaining
                v = bit.bit_length() - 1
                remaining ^= bit
                degree = (adjacency[v] & candidates).bit_count()
                if degree > best_degree:
                    best_degree = degree
                    vertex = v
            clique.append(vertex)
            candidates &= adjacency[vertex]
        if len(clique) > len(best):
            best = clique

    return best


def write_solution(
    output_file: str,
    films: List[str],
    rooms: List[str],
    colors: List[int],
    start_time: float,
) -> None:
    """Atomically write a valid solution in the required output format."""
    day_count = max(colors) + 1
    room_indices = [0] * day_count
    assignments = []

    for film, day in zip(films, colors):
        room = rooms[room_indices[day]]
        room_indices[day] += 1
        assignments.append(f"{film} {day + 1} {room}")

    elapsed = time.monotonic() - start_time
    temporary_file = output_file + ".tmp"
    with open(temporary_file, "w", encoding="utf-8") as file:
        file.write(f"{elapsed:.1f}\n")
        file.write(f"{day_count}\n")
        file.write("\n".join(assignments))
        file.write("\n")
    os.replace(temporary_file, output_file)


def exhaustive_search(
    films: List[str], rooms: List[str], adjacency: List[int], output_file: str
) -> None:
    """Run branch-and-bound DSATUR and save every improvement."""
    start_time = time.monotonic()
    n = len(films)
    room_count = len(rooms)
    rng = random.Random(20261222)

    # Obtain an initial valid solution before starting the expensive search.
    best_colors: Optional[List[int]] = None
    best_days = n + 1
    for _ in range(80):
        candidate = greedy_dsatur(adjacency, room_count, rng)
        candidate_days = max(candidate) + 1
        if candidate_days < best_days:
            best_days = candidate_days
            best_colors = candidate
            write_solution(output_file, films, rooms, best_colors, start_time)

    if best_colors is None:
        raise RuntimeError("Could not construct an initial valid schedule")

    # A clique of size q proves that at least q days are necessary.
    clique = greedy_clique(adjacency)
    lower_bound = max(len(clique), (n + room_count - 1) // room_count)
    if lower_bound >= best_days:
        return

    # Fix the colors of the clique. Any coloring can be renamed this way,
    # which removes the factorial symmetry between day labels.
    colors = [-1] * n
    forbidden = [0] * n
    sizes = [0] * (best_days - 1)
    uncolored = (1 << n) - 1
    for color, vertex in enumerate(clique):
        colors[vertex] = color
        sizes[color] = 1
        uncolored ^= 1 << vertex

    for color, vertex in enumerate(clique):
        color_bit = 1 << color
        neighbors = adjacency[vertex] & uncolored
        while neighbors:
            bit = neighbors & -neighbors
            u = bit.bit_length() - 1
            neighbors ^= bit
            forbidden[u] |= color_bit

    # The search only considers solutions strictly better than best_days.
    # At most best_days - 1 colors may therefore be used.
    max_colors = best_days - 1
    nodes = 0
    stop_search = False
    last_time_check = 0

    def save_if_better(used_colors: int) -> None:
        nonlocal best_days, best_colors, max_colors
        best_days = used_colors
        best_colors = colors.copy()
        max_colors = best_days - 1
        write_solution(output_file, films, rooms, best_colors, start_time)

    def search(remaining: int, used_colors: int) -> None:
        nonlocal nodes, stop_search, last_time_check

        nodes += 1
        if nodes - last_time_check >= 2048:
            last_time_check = nodes
            if time.monotonic() - start_time >= TIME_LIMIT:
                stop_search = True
                return

        if used_colors >= best_days:
            return
        if not remaining:
            save_if_better(used_colors)
            return

        # Capacity bound: even if all remaining rooms are used, there must
        # be enough available slots to place every uncolored film.
        free_slots = 0
        for color in range(used_colors):
            free_slots += room_count - sizes[color]
        free_slots += (max_colors - used_colors) * room_count
        if free_slots < remaining.bit_count():
            return

        # DSATUR: maximum saturation, then maximum uncolored degree.
        candidates = []
        best_key = (-1, -1, -1)
        scan = remaining
        while scan:
            bit = scan & -scan
            vertex = bit.bit_length() - 1
            scan ^= bit
            key = (
                forbidden[vertex].bit_count(),
                (adjacency[vertex] & remaining).bit_count(),
                adjacency[vertex].bit_count(),
            )
            if key > best_key:
                best_key = key
                candidates = [vertex]
            elif key == best_key:
                candidates.append(vertex)

        vertex = candidates[0]
        available_mask = ((1 << used_colors) - 1) & ~forbidden[vertex]
        available_colors = []
        while available_mask:
            bit = available_mask & -available_mask
            color = bit.bit_length() - 1
            available_mask ^= bit
            if sizes[color] < room_count:
                available_colors.append(color)

        # Try the next new day first; after finding a better solution, the
        # reduced bound prevents opening that day again.
        available_colors.sort(key=lambda color: sizes[color], reverse=True)
        if used_colors < max_colors:
            available_colors.insert(0, used_colors)

        vertex_bit = 1 << vertex
        next_remaining = remaining ^ vertex_bit
        for color in available_colors:
            if stop_search:
                return
            if color == used_colors and used_colors >= max_colors:
                continue

            if color == used_colors:
                sizes[color] = 0

            colors[vertex] = color
            sizes[color] += 1
            color_bit = 1 << color
            changed = []

            neighbors = adjacency[vertex] & next_remaining
            while neighbors:
                bit = neighbors & -neighbors
                neighbor = bit.bit_length() - 1
                neighbors ^= bit
                old_mask = forbidden[neighbor]
                if not (old_mask & color_bit):
                    changed.append((neighbor, old_mask))
                    forbidden[neighbor] = old_mask | color_bit

            next_used = max(used_colors, color + 1)
            search(next_remaining, next_used)

            for neighbor, old_mask in reversed(changed):
                forbidden[neighbor] = old_mask
            sizes[color] -= 1
            colors[vertex] = -1
            if color == used_colors:
                sizes[color] = 0

    search(uncolored, len(clique))


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python3 exh.py INPUT_FILE OUTPUT_FILE")

    input_file, output_file = sys.argv[1], sys.argv[2]
    films, rooms, adjacency = read_instance(input_file)
    exhaustive_search(films, rooms, adjacency, output_file)


if __name__ == "__main__":
    main()
