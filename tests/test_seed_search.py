import unittest

import maze_fakes
from maze_generator.maze.analysis.rating import MazeRating
from maze_generator.maze.analysis.seed_search import SeedSearch


class SeedSearchTest(unittest.TestCase):
    def test_weight_changes_winner(self):
        interesting = MazeRating(ratable=True, fun=90, difficulty=30)
        difficult = MazeRating(ratable=True, fun=40, difficulty=90)
        for weight, expected in ((-1, 3), (0, 7), (1, 7)):
            search = SeedSearch(weight)
            search.consider(3, interesting)
            search.consider(7, difficult)
            self.assertEqual(search.best_seed, expected)

    def test_equal_scores_choose_smaller_seed(self):
        search = SeedSearch(0)
        search.consider(9, MazeRating(ratable=True, fun=50, difficulty=70))
        search.consider(4, MazeRating(ratable=True, fun=70, difficulty=50))
        self.assertEqual(search.best_seed, 4)

    def test_unratable_candidate_is_not_selected(self):
        search = SeedSearch(0)
        search.consider(1, MazeRating(ratable=False, reason="no solution path"))
        self.assertIsNone(search.best_seed)
        search.consider(2, MazeRating(ratable=True, fun=0, difficulty=0))
        self.assertEqual(search.best_seed, 2)
