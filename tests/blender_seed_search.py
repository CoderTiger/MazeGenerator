"""Run with Blender in background mode to verify seed search integration."""

import random
import sys
from pathlib import Path
from types import SimpleNamespace

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
addon_utils.enable("maze_generator", default_set=True)

from maze_generator.maze.analysis.search_operator import MG_OT_SearchSeeds, evaluate_seed, apply_seed, maze_settings
from maze_generator.maze.analysis import search_operator
from maze_generator.maze.analysis.rating import MazeRating
from maze_generator.maze.analysis.seed_search import SeedSearch
from maze_generator.maze.analysis.store import get_rating


props = bpy.context.scene.mg_props
props.generation.auto_update = False
props.maze_columns = props.maze_rows_or_radius = 8
bpy.ops.maze.generate()
original_seed = props.algorithm.seed

for solution in ("Longest", "Random", "Custom"):
    props.path.solution = solution
    props.path.start = (0, 0)
    props.path.end = (7, 7)
    before_random = random.getstate()
    before_start = tuple(props.path.last_start_cell)
    rating = evaluate_seed(props, 123)
    assert rating.ratable, rating.reason
    assert props.algorithm.seed == original_seed
    assert tuple(props.path.last_start_cell) == before_start
    assert random.getstate() == before_random
    apply_seed(bpy.context, 123)
    actual = get_rating(bpy.context.scene.name_full)
    assert rating == actual, (solution, rating, actual)
    props.algorithm["seed"] = original_seed


class TestOperator:
    modal = MG_OT_SearchSeeds.modal
    _preview = MG_OT_SearchSeeds._preview
    _finish = MG_OT_SearchSeeds._finish

    def report(self, level, message):
        self.message = message


def new_search(first, last, interval):
    op = TestOperator()
    op._scene = bpy.context.scene
    op._settings = maze_settings(props)
    op._expected_seed = props.algorithm.seed
    op._search = SeedSearch(0)
    op._next_seed = first
    op._end_seed = last
    op._total = last - first + 1
    op._processed = 0
    op._invalid = 0
    op._interval = interval
    op._preview_seed = None
    op._timer = object()
    props.display.search_running = True
    props.display.search_cancel = False
    wm = SimpleNamespace(event_timer_remove=lambda timer: None)
    context = SimpleNamespace(scene=bpy.context.scene, window_manager=wm, area=None)
    event = SimpleNamespace(type="TIMER", value="NOTHING")
    return op, context, event


props.path.solution = "Longest"
expected = max(
    range(10, 14),
    key=lambda seed: (
        (lambda rating: rating.fun + rating.difficulty)(evaluate_seed(props, seed)),
        -seed,
    ),
)
op, context, event = new_search(10, 13, 2)
assert op.modal(context, event) == {"RUNNING_MODAL"}
assert props.algorithm.seed == original_seed
assert op.modal(context, event) == {"RUNNING_MODAL"}
assert props.algorithm.seed == op._search.best_seed
assert get_rating(context.scene.name_full) == op._search.best_rating
assert op.modal(context, event) == {"RUNNING_MODAL"}
assert op.modal(context, event) == {"FINISHED"}
assert props.algorithm.seed == op._search.best_seed
assert props.algorithm.seed == expected
assert get_rating(context.scene.name_full) == op._search.best_rating
assert not props.display.search_running

op, context, event = new_search(20, 24, 10)
assert op.modal(context, event) == {"RUNNING_MODAL"}
props.display.search_cancel = True
assert op.modal(context, event) == {"FINISHED"}
assert props.algorithm.seed == 20
assert not props.display.search_running

previous_seed = props.algorithm.seed
op, context, event = new_search(30, 31, 1)
original_evaluate = search_operator.evaluate_seed
try:
    search_operator.evaluate_seed = lambda props, seed: MazeRating(ratable=False, reason="no solution path")
    assert op.modal(context, event) == {"RUNNING_MODAL"}
    assert op.modal(context, event) == {"CANCELLED"}
    assert props.algorithm.seed == previous_seed
    assert "no ratable maze" in op.message
finally:
    search_operator.evaluate_seed = original_evaluate

op, context, event = new_search(40, 41, 10)
assert op.modal(context, event) == {"RUNNING_MODAL"}
props.algorithm.bias = 0.1
assert op.modal(context, event) == {"CANCELLED"}
assert "maze settings changed" in op.message
props.algorithm.bias = 0

props.display.search_weight = -1
assert props.display.search_weight == -1
props.display.search_weight = 1
assert props.display.search_weight == 1

props.maze_columns = props.maze_rows_or_radius = 10
props.algorithm.sparse_dead_ends = 30
props.path.solution = "Random"
props.path.force_outside = True
unreachable = evaluate_seed(props, 2)
assert not unreachable.ratable and unreachable.reason == "no solution path"
apply_seed(bpy.context, 2)
assert not get_rating(bpy.context.scene.name_full).ratable

op, context, event = new_search(0, 6, 2)
for _ in range(6):
    assert op.modal(context, event) == {"RUNNING_MODAL"}
assert op.modal(context, event) == {"FINISHED"}
assert op._invalid > 0
assert op._search.best_seed in (5, 6)
assert get_rating(context.scene.name_full) == op._search.best_rating

print("BLENDER_SEED_SEARCH_OK")
