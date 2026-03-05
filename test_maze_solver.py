"""
Comprehensive tests for the maze solver.
No mocking is used (all tests run against real implementations).

Test modules:
  TestManhattan       — heuristic function
  TestNode            — Node dataclass properties and ordering
  TestMazeClass       — Maze parsing, walkability, display
  TestReconstructPath — path back-tracking from parent pointers
  TestAstar           — core A* correctness on controlled mazes
  TestSampleMazes     — integration tests on all three sample mazes
"""

import unittest

from maze import Maze
from mazes import MAZE_LARGE, MAZE_MEDIUM, MAZE_SMALL, SAMPLE_MAZES
from solver import Node, astar, manhattan, reconstruct_path

# ---------------------------------------------------------------------------
# Minimal mazes used only inside the test module
# ---------------------------------------------------------------------------

# Straight corridor: S → . → E  (3 cells, path length = 3)
TRIVIAL_MAZE = """\
####
#S.#
#.##
#E##
####"""

# Slightly larger maze with a single winding path (7 cells)
#   #####
#   #S..#
#   ###.#
#   #E..#
#   #####
SIMPLE_MAZE = """\
#####
#S..#
###.#
#E..#
#####"""

# S and E separated by a wall — no solution
UNSOLVABLE_MAZE = """\
#####
#S#E#
#####"""


# ---------------------------------------------------------------------------
# Helpers shared by multiple test cases
# ---------------------------------------------------------------------------

def _assert_valid_path(test: unittest.TestCase, label: str,
                       raw: str, path: list) -> None:
    """
    Verify a path satisfies every structural invariant:
      1. Not None
      2. Starts at S, ends at E
      3. Every step is to an adjacent cell (Manhattan distance == 1)
      4. Every cell is walkable in the maze
      5. Every intermediate cell (not S, not E) was '.' in the original grid
    """
    maze = Maze(raw)
    raw_lines = raw.splitlines()

    test.assertIsNotNone(path, f"{label}: expected a path but got None")
    test.assertEqual(path[0], maze.start,
                     f"{label}: path[0]={path[0]} != start={maze.start}")
    test.assertEqual(path[-1], maze.end,
                     f"{label}: path[-1]={path[-1]} != end={maze.end}")

    for i in range(len(path) - 1):
        r1, c1 = path[i]
        r2, c2 = path[i + 1]
        step = abs(r2 - r1) + abs(c2 - c1)
        test.assertEqual(step, 1,
                         f"{label}: non-adjacent step {path[i]} → {path[i+1]}")

    for r, c in path:
        test.assertTrue(maze.is_walkable(r, c),
                        f"{label}: cell ({r},{c}) is not walkable")

    for r, c in path[1:-1]:
        ch = raw_lines[r][c]
        test.assertEqual(ch, '.',
                         f"{label}: intermediate ({r},{c}) was '{ch}', not '.'")


# ===========================================================================
class TestManhattan(unittest.TestCase):
    def test_same_point(self):
        self.assertEqual(manhattan((0, 0), (0, 0)), 0)

    def test_horizontal(self):
        self.assertEqual(manhattan((0, 0), (0, 5)), 5)

    def test_vertical(self):
        self.assertEqual(manhattan((0, 0), (3, 0)), 3)

    def test_diagonal_sum(self):
        self.assertEqual(manhattan((0, 0), (3, 4)), 7)

    def test_reversed_direction(self):
        # Must be symmetric
        self.assertEqual(manhattan((5, 7), (2, 3)), manhattan((2, 3), (5, 7)))

    def test_non_zero_origin(self):
        self.assertEqual(manhattan((2, 3), (5, 7)), 7)


# ===========================================================================
class TestNode(unittest.TestCase):

    def _n(self, pos, g, h, parent=None):
        return Node(pos=pos, g=g, h=h, parent=parent)

    def test_f_property(self):
        n = self._n((0, 0), g=3, h=4)
        self.assertEqual(n.f, 7)

    def test_f_zero(self):
        n = self._n((0, 0), g=0, h=0)
        self.assertEqual(n.f, 0)

    def test_lt_lower_f_wins(self):
        a = self._n((0, 0), g=1, h=1)   # f=2
        b = self._n((1, 0), g=2, h=2)   # f=4
        self.assertLess(a, b)
        self.assertFalse(b < a)

    def test_lt_tiebreak_on_h(self):
        a = self._n((0, 0), g=2, h=1)   # f=3, h=1
        b = self._n((1, 0), g=1, h=2)   # f=3, h=2
        self.assertLess(a, b)

    def test_lt_equal_f_and_h(self):
        a = self._n((0, 0), g=1, h=1)
        b = self._n((1, 0), g=1, h=1)
        # Neither should raise; result may be arbitrary but must be bool
        result = a < b
        self.assertIsInstance(result, bool)

    def test_eq_same_pos(self):
        a = self._n((1, 2), g=1, h=5)
        b = self._n((1, 2), g=99, h=0)
        self.assertEqual(a, b)

    def test_neq_different_pos(self):
        a = self._n((1, 2), g=1, h=5)
        b = self._n((1, 3), g=1, h=5)
        self.assertNotEqual(a, b)

    def test_eq_not_implemented_for_non_node(self):
        n = self._n((0, 0), g=0, h=0)
        self.assertNotEqual(n, "not a node")

    def test_hash_allows_set_membership(self):
        a = self._n((1, 2), g=1, h=5)
        b = self._n((1, 2), g=99, h=0)
        s = {a}
        self.assertIn(b, s)

    def test_hash_allows_dict_key(self):
        n = self._n((3, 4), g=2, h=3)
        d = {n: "value"}
        n2 = self._n((3, 4), g=0, h=0)
        self.assertEqual(d[n2], "value")

    def test_parent_chain_preserved(self):
        n0 = self._n((0, 0), g=0, h=3)
        n1 = self._n((1, 0), g=1, h=2, parent=n0)
        self.assertIs(n1.parent, n0)
        self.assertIsNone(n0.parent)


# ===========================================================================
class TestReconstructPath(unittest.TestCase):

    def test_single_node(self):
        n = Node(pos=(0, 0), g=0, h=5, parent=None)
        self.assertEqual(reconstruct_path(n), [(0, 0)])

    def test_two_nodes(self):
        n0 = Node(pos=(0, 0), g=0, h=2, parent=None)
        n1 = Node(pos=(1, 0), g=1, h=1, parent=n0)
        self.assertEqual(reconstruct_path(n1), [(0, 0), (1, 0)])

    def test_three_nodes_order(self):
        n0 = Node(pos=(0, 0), g=0, h=3, parent=None)
        n1 = Node(pos=(1, 0), g=1, h=2, parent=n0)
        n2 = Node(pos=(2, 0), g=2, h=1, parent=n1)
        self.assertEqual(reconstruct_path(n2), [(0, 0), (1, 0), (2, 0)])

    def test_result_is_list_of_tuples(self):
        n = Node(pos=(5, 3), g=0, h=0, parent=None)
        path = reconstruct_path(n)
        self.assertIsInstance(path, list)
        self.assertIsInstance(path[0], tuple)


# ===========================================================================
class TestMazeClass(unittest.TestCase):

    def setUp(self):
        self.maze = Maze(MAZE_SMALL)

    # --- parsing ---

    def test_start_position(self):
        self.assertEqual(self.maze.start, (1, 1))

    def test_end_position(self):
        self.assertEqual(self.maze.end, (5, 7))

    def test_rows(self):
        self.assertEqual(self.maze.rows, 7)

    def test_cols(self):
        self.assertEqual(self.maze.cols, 9)

    def test_missing_start_raises(self):
        with self.assertRaises(ValueError):
            Maze("#E#\n#.#\n###")

    def test_missing_end_raises(self):
        with self.assertRaises(ValueError):
            Maze("#S#\n#.#\n###")

    # --- is_walkable ---

    def test_walkable_open_cell(self):
        self.assertTrue(self.maze.is_walkable(1, 2))   # '.'

    def test_walkable_start_cell(self):
        self.assertTrue(self.maze.is_walkable(1, 1))   # 'S'

    def test_walkable_end_cell(self):
        self.assertTrue(self.maze.is_walkable(5, 7))   # 'E'

    def test_not_walkable_wall(self):
        self.assertFalse(self.maze.is_walkable(0, 0))  # '#'

    def test_not_walkable_negative_row(self):
        self.assertFalse(self.maze.is_walkable(-1, 0))

    def test_not_walkable_negative_col(self):
        self.assertFalse(self.maze.is_walkable(0, -1))

    def test_not_walkable_row_too_large(self):
        self.assertFalse(self.maze.is_walkable(self.maze.rows, 0))

    def test_not_walkable_col_too_large(self):
        self.assertFalse(self.maze.is_walkable(0, self.maze.cols))

    # --- display ---

    def test_display_no_path_matches_original(self):
        self.assertEqual(self.maze.display(), MAZE_SMALL)

    def test_display_does_not_mutate_maze(self):
        path = [(1, 2), (1, 3), (1, 4)]
        self.maze.display(path)
        # A second call with no path should still return original
        self.assertEqual(self.maze.display(), MAZE_SMALL)

    def test_display_marks_intermediate_as_star(self):
        path = [(1, 1), (1, 2), (1, 3), (5, 7)]
        lines = self.maze.display(path).splitlines()
        self.assertEqual(lines[1][2], '*')
        self.assertEqual(lines[1][3], '*')

    def test_display_preserves_S(self):
        path = [(1, 1), (1, 2)]
        lines = self.maze.display(path).splitlines()
        self.assertEqual(lines[1][1], 'S')

    def test_display_preserves_E(self):
        path = [(1, 1), (5, 7)]
        lines = self.maze.display(path).splitlines()
        self.assertEqual(lines[5][7], 'E')

    def test_display_with_none_path_same_as_no_arg(self):
        self.assertEqual(self.maze.display(None), self.maze.display())


# ===========================================================================
class TestAstar(unittest.TestCase):

    def test_trivial_path_found(self):
        maze = Maze(TRIVIAL_MAZE)
        path = astar(maze)
        self.assertIsNotNone(path)

    def test_trivial_path_length(self):
        # S(1,1) → (2,1) → E(3,1) — straight corridor, 3 cells
        maze = Maze(TRIVIAL_MAZE)
        path = astar(maze)
        self.assertEqual(len(path), 3)

    def test_simple_path_found(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        self.assertIsNotNone(path)

    def test_no_solution_returns_none(self):
        maze = Maze(UNSOLVABLE_MAZE)
        self.assertIsNone(astar(maze))

    def test_path_starts_at_start(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        self.assertEqual(path[0], maze.start)

    def test_path_ends_at_end(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        self.assertEqual(path[-1], maze.end)

    def test_path_is_continuous(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        for i in range(len(path) - 1):
            r1, c1 = path[i]
            r2, c2 = path[i + 1]
            self.assertEqual(abs(r2 - r1) + abs(c2 - c1), 1,
                             f"Non-adjacent step: {path[i]} → {path[i+1]}")

    def test_all_cells_walkable(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        for r, c in path:
            self.assertTrue(maze.is_walkable(r, c))

    def test_intermediate_cells_were_dots(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        raw_lines = SIMPLE_MAZE.splitlines()
        for r, c in path[1:-1]:
            self.assertEqual(raw_lines[r][c], '.',
                             f"Intermediate ({r},{c}) was not '.'")

    def test_optimal_path_small_maze(self):
        # MAZE_SMALL: S=(1,1) E=(5,7), Manhattan=10 → optimal path = 11 cells
        maze = Maze(MAZE_SMALL)
        path = astar(maze)
        self.assertIsNotNone(path)
        self.assertEqual(len(path), 11,
                         f"Expected optimal 11-cell path, got {len(path)}")

    def test_path_contains_no_duplicates(self):
        maze = Maze(SIMPLE_MAZE)
        path = astar(maze)
        self.assertEqual(len(path), len(set(path)),
                         "Path contains duplicate cells")

    def test_start_is_not_overwritten_in_display(self):
        maze = Maze(MAZE_SMALL)
        path = astar(maze)
        lines = maze.display(path).splitlines()
        sr, sc = maze.start
        self.assertEqual(lines[sr][sc], 'S')

    def test_end_is_not_overwritten_in_display(self):
        maze = Maze(MAZE_SMALL)
        path = astar(maze)
        lines = maze.display(path).splitlines()
        er, ec = maze.end
        self.assertEqual(lines[er][ec], 'E')


# ===========================================================================
class TestSampleMazes(unittest.TestCase):
    """Integration tests: every sample maze must be solvable with a valid path."""

    def test_sample_mazes_count(self):
        self.assertEqual(len(SAMPLE_MAZES), 3)

    def test_sample_mazes_have_label_and_raw(self):
        for item in SAMPLE_MAZES:
            self.assertEqual(len(item), 2)
            label, raw = item
            self.assertIsInstance(label, str)
            self.assertIsInstance(raw, str)

    # --- Small ---

    def test_small_maze_grid_dimensions(self):
        maze = Maze(MAZE_SMALL)
        self.assertEqual(maze.rows, 7)
        self.assertEqual(maze.cols, 9)

    def test_small_maze_solvable(self):
        maze = Maze(MAZE_SMALL)
        path = astar(maze)
        _assert_valid_path(self, "Small", MAZE_SMALL, path)

    def test_small_maze_optimal_length(self):
        maze = Maze(MAZE_SMALL)
        path = astar(maze)
        self.assertEqual(len(path), 11)

    # --- Medium ---

    def test_medium_maze_grid_dimensions(self):
        maze = Maze(MAZE_MEDIUM)
        self.assertEqual(maze.rows, 19)
        self.assertEqual(maze.cols, 19)

    def test_medium_maze_solvable(self):
        maze = Maze(MAZE_MEDIUM)
        path = astar(maze)
        _assert_valid_path(self, "Medium", MAZE_MEDIUM, path)

    # --- Large ---

    def test_large_maze_grid_dimensions(self):
        maze = Maze(MAZE_LARGE)
        self.assertEqual(maze.rows, 18)
        self.assertEqual(maze.cols, 31)

    def test_large_maze_solvable(self):
        maze = Maze(MAZE_LARGE)
        path = astar(maze)
        _assert_valid_path(self, "Large", MAZE_LARGE, path)

    # --- All mazes via subTest ---

    def test_all_sample_mazes_solvable(self):
        for label, raw in SAMPLE_MAZES:
            with self.subTest(maze=label):
                maze = Maze(raw)
                path = astar(maze)
                _assert_valid_path(self, label, raw, path)

    def test_all_sample_mazes_display_preserves_s_and_e(self):
        for label, raw in SAMPLE_MAZES:
            with self.subTest(maze=label):
                maze = Maze(raw)
                path = astar(maze)
                self.assertIsNotNone(path, f"{label}: no solution found")
                lines = maze.display(path).splitlines()
                sr, sc = maze.start
                er, ec = maze.end
                self.assertEqual(lines[sr][sc], 'S',
                                 f"{label}: start cell was overwritten")
                self.assertEqual(lines[er][ec], 'E',
                                 f"{label}: end cell was overwritten")

    def test_all_sample_mazes_intermediate_marked_star(self):
        for label, raw in SAMPLE_MAZES:
            with self.subTest(maze=label):
                maze = Maze(raw)
                path = astar(maze)
                self.assertIsNotNone(path, f"{label}: no solution found")
                lines = maze.display(path).splitlines()
                for r, c in path[1:-1]:
                    self.assertEqual(lines[r][c], '*',
                                     f"{label}: cell ({r},{c}) should be '*'")

    def test_all_sample_mazes_no_duplicate_cells(self):
        for label, raw in SAMPLE_MAZES:
            with self.subTest(maze=label):
                maze = Maze(raw)
                path = astar(maze)
                self.assertIsNotNone(path)
                self.assertEqual(len(path), len(set(path)),
                                 f"{label}: path contains duplicate cells")

    def test_all_rows_same_width(self):
        """Each maze must be a proper rectangle (uniform row width)."""
        for label, raw in SAMPLE_MAZES:
            with self.subTest(maze=label):
                rows = raw.splitlines()
                widths = {len(r) for r in rows}
                self.assertEqual(len(widths), 1,
                                 f"{label}: rows have mixed widths {widths}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
