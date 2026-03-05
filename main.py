from maze import Maze
from mazes import SAMPLE_MAZES
from solver import astar

_SEP = "=" * 60


def run_maze(label: str, raw: str) -> None:
    print(_SEP)
    print(f"Maze: {label}")
    print(_SEP)

    maze = Maze(raw)
    print(f"Grid size: {maze.rows} rows x {maze.cols} cols")
    print(f"Start: {maze.start}  End: {maze.end}")

    print("\nOriginal maze:")
    print(maze.display())

    path = astar(maze)

    print("\nSolved maze ('*' marks the path):")
    if path is None:
        print(maze.display())
        print("\nNo solution found.")
    else:
        print(maze.display(path))
        print(f"\nPath length: {len(path)} steps")
    print()


def main() -> None:
    for label, raw in SAMPLE_MAZES:
        run_maze(label, raw)


if __name__ == "__main__":
    main()
