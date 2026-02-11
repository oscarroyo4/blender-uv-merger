bl_info = {
    "name": "UV Merger",
    "author": "Oscar Royo",
    "version": (1, 2),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > UV Tools",
    "description": "Merge multiple UV maps into a single UV map safely, including the active UV, handling linked/readonly meshes",
    "category": "UV",
}

import bpy
from mathutils import Vector
import traceback

# ---------------- Utility Functions ----------------

def poly_uv_area(uvs):
    if len(uvs) < 3: return 0.0
    area = 0.0
    n = len(uvs)
    for i in range(n):
        x1,y1 = uvs[i].x, uvs[i].y
        x2,y2 = uvs[(i+1)%n].x, uvs[(i+1)%n].y
        area += (x1*y2 - x2*y1)
    return 0.5 * area

def pick_target_layer(mesh, preferred_name):
    """
    Pick a layer to write into.
    Prefer preferred_name if it exists, else active UV layer, else first layer.
    """
    if preferred_name in mesh.uv_layers.keys():
        return mesh.uv_layers[preferred_name]
    if mesh.uv_layers.active:
        return mesh.uv_layers.active
    if len(mesh.uv_layers) > 0:
        return mesh.uv_layers[0]
    return None

def merge_into_layer(mesh, target_layer, remove_old=False, final_name="MergedUV"):
    """
    Merge all UV layers, including the active one, into the target_layer.
    """
    try:
        new_data = target_layer.data
    except Exception:
        return {"status":"failed_target_data"}

    # Include all layers as sources, including the target layer itself
    read_layers = list(mesh.uv_layers)
    layer_data = [l.data for l in read_layers]

    for poly in mesh.polygons:
        best_area = -1.0
        best_uvs = None
        for data in layer_data:
            uvs = [Vector((data[li].uv.x, data[li].uv.y)) for li in poly.loop_indices]
            area = abs(poly_uv_area(uvs))
            if area > best_area:
                best_area = area
                best_uvs = uvs
        if best_uvs is None:
            fallback = layer_data[0]
            best_uvs = [Vector((fallback[li].uv.x, fallback[li].uv.y)) for li in poly.loop_indices]
        for idx, li in enumerate(poly.loop_indices):
            try:
                new_data[li].uv = best_uvs[idx]
            except Exception:
                new_data[li].uv = Vector((0.0,0.0))

    if remove_old:
        names_to_remove = [l.name for l in mesh.uv_layers if l != target_layer]
        for n in names_to_remove:
            try:
                mesh.uv_layers.remove(mesh.uv_layers[n])
            except Exception:
                pass

    try:
        target_layer.name = final_name
    except Exception:
        pass

    return {"status":"merged", "new_uv_name": final_name}

def create_local_from_evaluated_copy(obj, suffix="_baked_local"):
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(dg)

    mesh_eval = None
    if hasattr(eval_obj, "to_mesh"):
        try: mesh_eval = eval_obj.to_mesh()
        except TypeError:
            try: mesh_eval = eval_obj.to_mesh(depsgraph=dg)
            except Exception: mesh_eval = None
    if mesh_eval is None: return None

    try:
        new_mesh = mesh_eval.copy()
        new_mesh.name = f"{obj.name}{suffix}_mesh"
    except: return None

    try: eval_obj.to_mesh_clear()
    except: pass

    try:
        new_name = obj.name + suffix
        new_obj = bpy.data.objects.new(new_name, new_mesh)
    except: return None

    # Copy materials
    for slot in obj.material_slots:
        if slot.material:
            new_obj.data.materials.append(slot.material)

    # Link to collections
    cols = list(obj.users_collection) if obj.users_collection else []
    if cols:
        for c in cols:
            try: c.objects.link(new_obj)
            except: pass
    else:
        try: bpy.context.collection.objects.link(new_obj)
        except: pass

    # Copy transform
    try: new_obj.matrix_world = obj.matrix_world.copy()
    except: pass

    return new_obj

# ---------------- Operator ----------------

class UV_OT_merge_safe(bpy.types.Operator):
    bl_idname = "uv.merge_safe"
    bl_label = "Merge UVs Safe"
    bl_description = "Merge multiple UV maps into one, handling linked/readonly objects"
    bl_options = {'REGISTER', 'UNDO'}

    uv_name: bpy.props.StringProperty(
        name="Merged UV Name",
        default="MergedUV"
    )

    remove_old: bpy.props.BoolProperty(
        name="Remove Old UV Maps",
        default=False
    )

    def execute(self, context):
        sel_objs = [o for o in context.selected_objects if o.type == 'MESH']
        if not sel_objs:
            self.report({'WARNING'}, "No mesh objects selected")
            return {'CANCELLED'}

        merged_objs = []
        created_objs = []
        failed_objs = []

        for ob in sel_objs:
            mesh = ob.data
            target_layer = pick_target_layer(mesh, self.uv_name)
            res = merge_into_layer(mesh, target_layer, self.remove_old, self.uv_name)
            if res.get("status") == "merged":
                merged_objs.append(ob.name)
                continue
            # fallback: create local copy
            new_obj = create_local_from_evaluated_copy(ob)
            if new_obj:
                target_layer = pick_target_layer(new_obj.data, self.uv_name)
                merge_into_layer(new_obj.data, target_layer, self.remove_old, self.uv_name)
                created_objs.append(new_obj.name)
            else:
                failed_objs.append(ob.name)

        msg = f"Merged: {merged_objs}, Created copies: {created_objs}, Failed: {failed_objs}"
        self.report({'INFO'}, msg)
        print(msg)
        return {'FINISHED'}

# ---------------- Panel ----------------

class UV_PT_merge_safe_panel(bpy.types.Panel):
    bl_label = "UV Merger Safe"
    bl_idname = "UV_PT_merge_safe_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "UV Tools"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        layout.label(text="Merge Multiple UVs:")
        col = layout.column(align=True)
        col.prop(scene, "uv_merger_name")
        col.prop(scene, "uv_merger_remove_old")

        # Assign operator props from scene properties
        op = col.operator("uv.merge_safe")
        op.uv_name = scene.uv_merger_name
        op.remove_old = scene.uv_merger_remove_old

# ---------------- Registration ----------------

classes = [UV_OT_merge_safe, UV_PT_merge_safe_panel]

def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.uv_merger_name = bpy.props.StringProperty(
        name="Merged UV Name",
        default="MergedUV"
    )
    bpy.types.Scene.uv_merger_remove_old = bpy.props.BoolProperty(
        name="Remove Old UV Maps",
        default=False
    )

def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    del bpy.types.Scene.uv_merger_name
    del bpy.types.Scene.uv_merger_remove_old

if __name__ == "__main__":
    register()
