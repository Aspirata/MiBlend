import bpy
import traceback
from math import pi
from pathlib import Path
from ...mib_utils import perf_time, append_from_blend, move_to_collection, get_miblend_object
from ..absolute_solver.absolute_solver_logic import trigger_absolute_solver


class Environment:
    def __init__(self):
        self.FOG_NODE_TREE_NAME = "Fog"
        self.ENVIRONMENT_BLEND_FILE_PATH: Path = Path(__file__).parent / "MiBlend Environment v2.blend"
        self.environment_properties = bpy.context.scene.miblend_properties.environment_properties

    @perf_time
    def create_environment(self):
        if not self.environment_properties.create_clouds and not self.environment_properties.create_fog and not self.environment_properties.create_sky:
            return

        miblend_env_collection = bpy.data.collections.get("MiBlend Environment", None)
        if not miblend_env_collection:
            miblend_env_collection = bpy.data.collections.new("MiBlend Environment")
            bpy.context.scene.collection.children.link(miblend_env_collection)

        if self.environment_properties.create_sky and getattr(bpy.context.scene.world, "name", None) != "MiBlend Sky":
            if get_miblend_object("sky_controller") is None and get_miblend_object("stars_controller") is None:
                sky_material, sky_controller, stars_controller, sun_light_source, moon_light_source = self.create_sky(miblend_env_collection)

                if self.environment_properties.migrate_old_environment and bpy.data.worlds.get("MiBlend World", None):
                    self.migrate_sky(sky_material, sky_controller, stars_controller, sun_light_source, moon_light_source)
            
            if "MiBlend Sky" in bpy.data.worlds:
                bpy.context.scene.world = bpy.data.worlds["MiBlend Sky"]

        if self.environment_properties.create_clouds and get_miblend_object("clouds") is None:
            clouds_obj = self.create_clouds(miblend_env_collection)

            if self.environment_properties.migrate_old_environment and get_miblend_object("Clouds", True):
                self.migrate_clouds(clouds_obj)
        
        if self.environment_properties.create_fog and get_miblend_object("fog") is None:
            fog_obj = self.create_fog(miblend_env_collection)

            if self.environment_properties.migrate_old_environment and get_miblend_object("Fog", True):
                self.migrate_fog(fog_obj)

    def create_sky(self, miblend_env_collection):
        load_options = {"link": False}
        if bpy.app.version >= (5, 0, 0):
            load_options["reuse_local_id"] = True

        with bpy.data.libraries.load(str(self.ENVIRONMENT_BLEND_FILE_PATH.expanduser().resolve()), **load_options) as (_, data_to):
            data_to.worlds = ["MiBlend Sky"]
            data_to.objects = ["MiBlend Sky Controller", "MiBlend Stars Controller", "MiBlend Sky Internal Buffer", 
                                "MiBlend Sun Light Source", "MiBlend Moon Light Source"]
    
        sky_material = data_to.worlds[0] if data_to.worlds else None
        sky_controller = data_to.objects[0] if data_to.objects else None
        stars_controller = data_to.objects[1] if len(data_to.objects) > 1 else None
        sky_internal_buffer = data_to.objects[2] if len(data_to.objects) > 2 else None
        sun_light_source = data_to.objects[3] if len(data_to.objects) > 3 else None
        moon_light_source =  data_to.objects[4] if len(data_to.objects) > 4 else None

        if not sky_material or not sky_controller or not stars_controller or not sky_internal_buffer \
            or not sun_light_source or not moon_light_source:
            trigger_absolute_solver("n00", traceback.format_exc())
            return

        bpy.context.scene.world = sky_material
        move_to_collection([sky_controller, stars_controller, sky_internal_buffer, sun_light_source, moon_light_source], miblend_env_collection)
        return sky_material, sky_controller, stars_controller, sun_light_source, moon_light_source

    def create_clouds(self, miblend_env_collection):
        clouds_obj = append_from_blend(self.ENVIRONMENT_BLEND_FILE_PATH, "objects", "MiBlend Clouds")

        if clouds_obj is None:
            trigger_absolute_solver("n00", traceback.format_exc())
            return

        move_to_collection(clouds_obj, miblend_env_collection)
        return clouds_obj

    def create_fog(self, miblend_env_collection):
        fog_obj = append_from_blend(self.ENVIRONMENT_BLEND_FILE_PATH, "objects", "MiBlend Fog")

        if fog_obj is None:
            trigger_absolute_solver("n00", traceback.format_exc())
            return

        move_to_collection(fog_obj, miblend_env_collection)
        return fog_obj
    
    def migrate_sky(self, sky_material, sky_controller, stars_controller, sun_light_source, moon_light_source):
        try:
            old_sky_material = bpy.data.worlds.get("MiBlend World", None)

            if old_sky_material and old_sky_material.node_tree:
                old_sky_material_node = next((node for node in old_sky_material.node_tree.nodes if node.type == 'GROUP'), None)
            
            sky_controller.rotation_euler[0] = old_sky_material_node.inputs["Time"].default_value * pi / 12

            if old_sky_material_node.inputs["End"].default_value:
                sky_controller["Sky Mode"] = 2
            
            stars_controller.rotation_euler = old_sky_material_node.inputs["Stars Rotation"].default_value

        except Exception:
            trigger_absolute_solver("n00", traceback.format_exc()) # Replace with a custom error "Cannot Migrate data=Sky"
            return

    def migrate_clouds(self, clouds_obj):
        try:
            old_clouds_obj = get_miblend_object("Clouds", True)
            
            clouds_obj.location.x, clouds_obj.location.y = old_clouds_obj.location.x, old_clouds_obj.location.y
            # convert location z with a scale factor
            clouds_obj.rotation_euler = old_clouds_obj.rotation_euler

            # Migrate material properties and geonode parameters

            bpy.data.objects.remove(old_clouds_obj, do_unlink=True)

        except Exception:
            trigger_absolute_solver("n00", traceback.format_exc()) # Replace with a custom error "Cannot Migrate data=Clouds"
        
    def migrate_fog(self, fog_obj):
        try:
            old_fog_obj = get_miblend_object("Fog", True)

            old_fog_material_tree = old_fog_obj.material_slots[0].material.node_tree.nodes
            old_fog_node = next((node for node in old_fog_material_tree if node.type == 'GROUP'), None)

            fog_material_tree = fog_obj.material_slots[0].material.node_tree.nodes
            fog_node = next((node for node in fog_material_tree if node.type == 'GROUP'), None)
        
            fog_obj.location.x, fog_obj.location.y = old_fog_obj.location.x, old_fog_obj.location.y
            fog_obj.location.z += old_fog_obj.location.z - 50.0
            for axis, old_default_scale in enumerate((500.0, 500.0, 75.0)):
                fog_obj.scale[axis] *= old_fog_obj.scale[axis] / old_default_scale
            fog_obj.rotation_euler = old_fog_obj.rotation_euler

            fog_node.inputs["Fog Color"].default_value = old_fog_node.inputs["Fog Color"].default_value
            fog_node.inputs["Density"].default_value = old_fog_node.inputs["Density"].default_value
            fog_node.inputs["Max Distance"].default_value = old_fog_node.inputs["Max Distance"].default_value
            fog_node.inputs["Min Distance"].default_value = old_fog_node.inputs["Min Distance"].default_value
            fog_node.inputs["Anisotropy"].default_value = old_fog_node.inputs["Anisotropy"].default_value
            fog_node.inputs["Emission"].default_value = old_fog_node.inputs["Emission"].default_value

            bpy.data.objects.remove(old_fog_obj, do_unlink=True)
        except Exception:
            trigger_absolute_solver("n00", traceback.format_exc()) # Replace with a custom error "Cannot Migrate data=Fog"

    @perf_time
    def recreate_environment(self):
        return NotImplemented
