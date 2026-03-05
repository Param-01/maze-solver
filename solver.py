from __future__ import annotations

import heapq
import math
from dataclasses import dataclass

from maze import Maze


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass
class Node:
    pos: tuple[int, int]
    g: int
    h: int
    parent: Node | None

    @property
    def f(self) -> int:
        return self.g + self.h

    def __lt__(self, other: Node) -> bool:
        if self.f == other.f:
            return self.h < other.h
        return self.f < other.f

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Node):
            return NotImplemented
        return self.pos == other.pos

    def __hash__(self) -> int:
        return hash(self.pos)


def reconstruct_path(node: Node) -> list[tuple[int, int]]:
    path: list[tuple[int, int]] = []
    current: Node | None = node
    while current is not None:
        path.append(current.pos)
        current = current.parent
    path.reverse()
    return path


def astar(maze: Maze) -> list[tuple[int, int]] | None:
    start = maze.start
    end = maze.end

    start_node = Node(pos=start, g=0, h=manhattan(start, end), parent=None)
    open_heap: list[Node] = [start_node]
    open_map: dict[tuple[int, int], int] = {start: 0}
    closed: set[tuple[int, int]] = set()

    while open_heap:
        current = heapq.heappop(open_heap)

        if current.pos in closed:
            continue

        if current.pos == end:
            return reconstruct_path(current)

        closed.add(current.pos)

        r, c = current.pos
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            neighbor = (nr, nc)

            if neighbor in closed or not maze.is_walkable(nr, nc):
                continue

            tentative_g = current.g + 1
            if tentative_g < open_map.get(neighbor, math.inf):
                new_node = Node(
                    pos=neighbor,
                    g=tentative_g,
                    h=manhattan(neighbor, end),
                    parent=current,
                )
                heapq.heappush(open_heap, new_node)
                open_map[neighbor] = tentative_g

    return None
