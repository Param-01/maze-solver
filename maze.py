import copy


class Maze:
    def __init__(self, raw: str) -> None:
        self._grid: list[list[str]] = [list(line) for line in raw.splitlines()]
        self.start: tuple[int, int] | None = None
        self.end: tuple[int, int] | None = None
        for r, row in enumerate(self._grid):
            for c, ch in enumerate(row):
                if ch == "S":
                    self.start = (r, c)
                elif ch == "E":
                    self.end = (r, c)
        if self.start is None or self.end is None:
            raise ValueError("Maze must contain both 'S' (start) and 'E' (end).")

    @property
    def rows(self) -> int:
        return len(self._grid)

    @property
    def cols(self) -> int:
        return len(self._grid[0]) if self._grid else 0

    def is_walkable(self, row: int, col: int) -> bool:
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            return False
        return self._grid[row][col] != "#"

    def display(self, path: list[tuple[int, int]] | None = None) -> str:
        grid = copy.deepcopy(self._grid)
        if path:
            for r, c in path:
                if grid[r][c] not in ("S", "E"):
                    grid[r][c] = "*"
        return "\n".join("".join(row) for row in grid)
