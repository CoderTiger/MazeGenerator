import bpy
from bpy.props import (
    IntProperty,
    BoolProperty,
    EnumProperty,
    FloatProperty,
    PointerProperty,
    StringProperty,
    IntVectorProperty,
)
from maze_generator.blender.mesh.constants import (
    CELL_VISUAL_ENUM,
    DEFAULT_CELL_VISUAL_TYPE,
)
from maze_generator.blender.shading.material.main import update_links
from maze_generator.blender.shading.material.prop import MaterialsPropertyGroup


def update_paint(self, context: bpy.types.Context) -> None:
    mg_props = context.scene.mg_props
    update_links(mg_props)
    if not self.show_longest_path:
        mg_props.objects.cells.modifiers[mg_props.mod_names.mask_longest_path].show_viewport = False


class DisplayPropertyGroup(bpy.types.PropertyGroup):
    """
    Property group storing display parameters
    """
    materials: PointerProperty(type=MaterialsPropertyGroup)

    seed_color: IntProperty(
        name="Color Seed",
        description="Configure the wall default width",
    )

    show_longest_path: BoolProperty(
        name="Longest Path",
        description="Toggle this property to show the longest path",
        default=False,
        update=update_paint,
    )

    paint_style: EnumProperty(
        name="Paint Style",
        description="Choose how to paint the cells",
        items=CELL_VISUAL_ENUM,
        default=DEFAULT_CELL_VISUAL_TYPE,
        update=update_paint,
    )

    show_rating_details: BoolProperty(
        name="Show Rating Details",
        description="Show the sub-scores behind the difficulty and fun ratings",
        default=False,
    )

    search_seed_start: IntProperty(name="First Seed", default=0)
    search_seed_end: IntProperty(name="Last Seed", default=99)
    search_weight: FloatProperty(
        name="Difficulty Weight",
        description="-1 favors fun, 0 balances both scores, and 1 favors difficulty",
        default=0,
        min=-1,
        max=1,
        subtype="FACTOR",
    )
    search_preview_interval: IntProperty(
        name="Preview Every",
        description="Show the best maze found after this many seeds",
        default=10,
        min=1,
    )
    search_running: BoolProperty(default=False, options={"SKIP_SAVE"})
    search_cancel: BoolProperty(default=False, options={"SKIP_SAVE"})
    search_progress: FloatProperty(default=0, min=0, max=1, options={"SKIP_SAVE"})
    search_status: StringProperty(default="", options={"SKIP_SAVE"})
