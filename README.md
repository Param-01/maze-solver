# Maze Solver

A Python maze solver that finds the shortest path from start (`S`) to end (`E`) in a grid maze using the **A\* search algorithm** with a Manhattan distance heuristic.

## How It Works

The solver represents a maze as a 2D grid of characters:

| Character | Meaning |
|-----------|---------|
| `#` | Wall (impassable) |
| `.` | Open path |
| `S` | Start position |
| `E` | End position |
| `*` | Solution path (shown in output) |

### Algorithm — A\*

A\* is a best-first search algorithm that finds the shortest path by combining:

- **g(n)** — the actual cost to reach a node from the start (number of steps taken)
- **h(n)** — a heuristic estimate of the cost to reach the goal (Manhattan distance)
- **f(n) = g(n) + h(n)** — the priority used to decide which cell to explore next

Manhattan distance (`|Δrow| + |Δcol|`) is admissible for 4-directional grids (up/down/left/right), which guarantees A\* always finds the **optimal (shortest) path**.

A min-heap is used for the open set to efficiently pick the lowest-cost cell. Tie-breaking on `h` keeps the search goal-directed when multiple cells have equal `f` scores.

## Project Structure

```
maze-solver/
├── main.py             # Entry point — runs solver on all sample mazes
├── maze.py             # Maze class: grid parsing, walkability, display
├── solver.py           # A* algorithm, Node dataclass, heuristic
├── mazes.py            # Hard-coded sample mazes
└── test_maze_solver.py # 68 unit tests covering all modules
```

## Sample Mazes

Three mazes are included to test different scenarios:

- **Small (9×7)** — basic correctness, verifies optimal path length
- **Medium (19×19)** — dead-end handling and longer exploration
- **Large (31×18)** — serpentine corridor testing performance and tie-breaking

## Running the Solver

```bash
python3 main.py
```

Example output:

```
============================================================
Maze: Small (9x7)
============================================================
Grid size: 7 rows x 9 cols
Start: (1, 1)  End: (5, 7)

Original maze:
#########
#S......#
#.###.#.#
#.#...#.#
#.#.###.#
#.....#E#
#########

Solved maze ('*' marks the path):
#########
#S******#
#.###.#*#
#.#...#*#
#.#.###*#
#.....#E#
#########

Path length: 11 steps
```

## Running the Tests

```bash
python3 -m unittest test_maze_solver -v
```

68 tests cover:

- **Manhattan heuristic** — correctness and symmetry
- **Node dataclass** — `f` score, ordering/tie-breaking, equality and hashing by position
- **Maze class** — grid parsing, boundary/wall checks, display immutability, `S`/`E` preservation
- **Path reconstruction** — parent-pointer chain is reversed correctly
- **A\* algorithm** — path found/not-found, optimality, continuity, no duplicate cells
- **Sample mazes** — all three mazes are solvable with structurally valid paths

## Requirements

Python 3.10+ — no external dependencies (stdlib only).
