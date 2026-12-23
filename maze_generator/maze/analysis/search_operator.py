"""Search seeds incrementally while periodically displaying the best maze."""

import random
import traceback

import bpy

from maze_generator.blender.generation.operators.generate_maze import build_grid
from maze_generator.maze.analysis.rating import rate_maze
from maze_generator.maze.analysis.seed_search import SeedSearch


def evaluate_seed(props, seed):
    original_seed = props.algorithm.seed
    original_start = tuple(props.path.last_start_cell)
    random_state = random.getstate()
    try:
        props.algorithm["seed"] = seed
        grid = build_grid(props)
        if grid is None:
            raise ValueError("The selected algorithm is incompatible with this maze")
        rating = rate_maze(grid, seed)
        if not rating.ratable and rating.reason == "internal error":
            raise RuntimeError("Maze rating failed with an internal error")
        return rating
    finally:
        props.algorithm["seed"] = original_seed
        props.path.last_start_cell = original_start
        random.setstate(random_state)


def apply_seed(context, seed):
    props = context.scene.mg_props
    previous_seed = props.algorithm.seed
    props.algorithm["seed"] = seed
    try:
        result = bpy.ops.maze.generate()
        if "FINISHED" not in result:
            raise RuntimeError("Could not generate the selected maze")
    except Exception:
        props.algorithm["seed"] = previous_seed
        raise


def maze_settings(props):
    algorithm = props.algorithm
    path = props.path
    return (
        props.maze_columns, props.maze_rows_or_radius, props.maze_levels,
        props.maze_polar_branch, props.maze_weave,
        props.cell_props.type, props.cell_props.inset, props.space_rep_props.representation,
        algorithm.algorithm, algorithm.bias, algorithm.room_size, algorithm.room_size_deviation,
        algorithm.sparse_dead_ends, algorithm.keep_dead_ends,
        path.solution, path.force_outside, tuple(path.start), tuple(path.end),
    )


class MG_OT_SearchSeeds(bpy.types.Operator):
    """Search the inclusive seed range using the difficulty and fun ratings"""

    bl_idname = "maze.search_seeds"
    bl_label = "Find Best Maze"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and not context.scene.mg_props.display.search_running

    def invoke(self, context, event):
        props = context.scene.mg_props
        display = props.display
        if display.search_seed_start > display.search_seed_end:
            self.report({"ERROR"}, "First seed must not exceed last seed")
            return {"CANCELLED"}

        self._scene = context.scene
        self._settings = maze_settings(props)
        self._expected_seed = props.algorithm.seed
        self._search = SeedSearch(display.search_weight)
        self._next_seed = display.search_seed_start
        self._end_seed = display.search_seed_end
        self._total = self._end_seed - self._next_seed + 1
        self._processed = 0
        self._invalid = 0
        self._interval = display.search_preview_interval
        self._preview_seed = None
        self._timer = context.window_manager.event_timer_add(0.01, window=context.window)
        context.window_manager.modal_handler_add(self)
        display.search_running = True
        display.search_cancel = False
        display.search_progress = 0
        display.search_status = f"Searching: 0 / {self._total}"
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if context.scene != self._scene:
            return self._finish(context, "Search stopped: active scene changed", error=True, apply=False)
        props = self._scene.mg_props
        display = props.display
        if maze_settings(props) != self._settings or props.algorithm.seed != self._expected_seed:
            return self._finish(context, "Search stopped: maze settings changed", error=True, apply=False)
        if display.search_cancel or (event.type == "ESC" and event.value == "PRESS"):
            return self._finish(context, "Search cancelled")
        if event.type != "TIMER":
            return {"PASS_THROUGH"}

        try:
            rating = evaluate_seed(props, self._next_seed)
            self._search.consider(self._next_seed, rating)
            self._invalid += not rating.ratable
            self._next_seed += 1
            self._processed += 1
            display.search_progress = self._processed / self._total
            display.search_status = f"Searching: {self._processed} / {self._total}"
            if self._search.best_seed is not None:
                display.search_status += f" | Best seed: {self._search.best_seed}"
            if self._processed == self._total:
                return self._finish(context, "Search complete")
            if self._processed % self._interval == 0:
                self._preview(context)
            if context.area:
                context.area.tag_redraw()
        except Exception as exc:
            traceback.print_exc()
            return self._finish(context, f"Search failed: {exc}", error=True, apply=False)
        return {"RUNNING_MODAL"}

    def _preview(self, context):
        seed = self._search.best_seed
        if seed is not None and seed != self._preview_seed:
            apply_seed(context, seed)
            self._preview_seed = seed
            self._expected_seed = seed

    def _finish(self, context, message, error=False, apply=True):
        display = self._scene.mg_props.display
        try:
            if apply and self._search.best_seed is not None:
                self._preview(context)
                message += f": seed {self._search.best_seed}"
                if self._invalid:
                    message += f" ({self._invalid} unrated)"
            elif apply:
                message += ": no ratable maze found"
                error = True
        except Exception as exc:
            traceback.print_exc()
            message = f"Could not display the best maze: {exc}"
            error = True
        finally:
            context.window_manager.event_timer_remove(self._timer)
            display.search_running = False
            display.search_cancel = False
            display.search_status = message
            if context.area:
                context.area.tag_redraw()
        self.report({"ERROR"} if error else {"INFO"}, message)
        return {"CANCELLED"} if error else {"FINISHED"}


class MG_OT_CancelSeedSearch(bpy.types.Operator):
    """Stop searching and display the best seed found so far"""

    bl_idname = "maze.cancel_seed_search"
    bl_label = "Stop and Use Best"

    def execute(self, context):
        context.scene.mg_props.display.search_cancel = True
        return {"FINISHED"}
