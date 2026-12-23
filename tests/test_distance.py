import unittest

import maze_fakes
from maze_fakes import FakeGrid
from maze_generator.maze.pathfinding.distance import Distances


class PathToTest(unittest.TestCase):
    def test_unreachable_linked_goal_returns_empty_path(self):
        grid = FakeGrid(4, 1)
        grid.link((0, 0), (1, 0))
        grid.link((2, 0), (3, 0))
        distances = Distances(grid.cell(0, 0))

        self.assertEqual(distances.path_to(grid.cell(3, 0)).path, [])

    def test_unreachable_isolated_goal_returns_empty_path(self):
        grid = FakeGrid(3, 1)
        grid.link((0, 0), (1, 0))
        distances = Distances(grid.cell(0, 0))

        self.assertEqual(distances.path_to(grid.cell(2, 0)).path, [])

    def test_reachable_goal_still_returns_path(self):
        grid = FakeGrid(3, 1)
        grid.link((0, 0), (1, 0))
        grid.link((1, 0), (2, 0))
        distances = Distances(grid.cell(0, 0))

        self.assertEqual(distances.path_to(grid.cell(2, 0)).path, [grid.cell(i, 0) for i in range(3)])

    def test_missing_goal_returns_empty_path(self):
        grid = FakeGrid(2, 1)
        grid.link((0, 0), (1, 0))
        self.assertEqual(Distances(grid.cell(0, 0)).path_to(None).path, [])
