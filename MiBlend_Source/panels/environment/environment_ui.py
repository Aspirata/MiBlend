import traceback
import bpy
from bpy.types import Panel
from ...mib_utils import get_preferences, draw_toggle_button, get_miblend_object, draw_gui_failure, draw_warning_icon


class MIBLEND_PT_environment(Panel):
    bl_label = "Environment"
    bl_idname = "miblend.environment_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'MiBlend'

    def draw(self, context):
        try:
            layout = self.layout
            preferences = get_preferences()

            if preferences.transparent_ui:
                self.bl_options = {'HIDE_HEADER'}
            else:
                self.bl_options = set()
            
            # Get Environment Objects and Nodes
            sky_material = bpy.data.worlds.get("MiBlend Sky", None)
            sky_controller = get_miblend_object("sky_controller")
            sun_light_source = get_miblend_object("sun_light_source")
            moon_light_source = get_miblend_object("moon_light_source")

            if sky_material and sky_material.node_tree:
                sky_material_node = next((node for node in sky_material.node_tree.nodes if node.type == 'GROUP'), None)

            clouds_obj = get_miblend_object("clouds")
            if clouds_obj:
                if clouds_obj.active_material and clouds_obj.active_material.node_tree:
                    clouds_material_node = next((node for node in clouds_obj.active_material.node_tree.nodes if node.type == 'GROUP'), None)
                
                clouds_geometry_node_modifier = next((node for node in clouds_obj.modifiers if node.type == 'NODES'), None)
                clouds_solidify_modifier = next((node for node in clouds_obj.modifiers if node.type == 'SOLIDIFY'), None)
                clouds_bevel_modifier = next((node for node in clouds_obj.modifiers if node.type == 'BEVEL'), None)

            fog_obj = get_miblend_object("fog")
            if fog_obj and fog_obj.active_material and fog_obj.active_material.node_tree:
                fog_node = next((node for node in fog_obj.active_material.node_tree.nodes if node.type == 'GROUP'), None)

            is_old_environment = get_miblend_object("Clouds", True) or get_miblend_object("Fog", True) or \
                                 getattr(bpy.context.scene.world, "name", None) == "MiBlend World"
            
            is_environment_exists = sky_material or sky_controller or sun_light_source or moon_light_source or clouds_obj or fog_obj

            # Draw UI Elements
            box = layout.box()
            row = box.row()
            row.label(text="Environment", icon="FORCE_WIND")

            row = box.row()
            row.prop(context.scene.miblend_properties.environment_properties, "create_sky")
            if getattr(bpy.context.scene.world, "name", None) == "MiBlend Sky" and sky_controller and sky_material_node:
                draw_toggle_button(row, context.scene.miblend_properties.environment_properties, "sky_settings")
                self.draw_sky_settings(box, context, sky_material_node, sky_controller, sun_light_source, moon_light_source)

            row = box.row()
            row.prop(context.scene.miblend_properties.environment_properties, "create_clouds")
            if clouds_obj:
                draw_toggle_button(row, context.scene.miblend_properties.environment_properties, "cloud_settings")
                self.draw_cloud_settings(box, context, preferences, clouds_obj, clouds_material_node,
                                         clouds_geometry_node_modifier, clouds_solidify_modifier, clouds_bevel_modifier)

            row = box.row()
            row.prop(context.scene.miblend_properties.environment_properties, "create_fog")
            if fog_obj:
                draw_toggle_button(row, context.scene.miblend_properties.environment_properties, "fog_settings")
                self.draw_fog_settings(box, context, fog_obj, fog_node)

            if is_old_environment:
                row = box.row()
                row.prop(context.scene.miblend_properties.environment_properties, "migrate_old_environment")
                draw_warning_icon(row, (
                    "Compatible settings will be transferred to the new environment. "
                    "Some settings may be lost or reset. "
                    "Old environment objects will be replaced"
                ))

            row = box.row()
            row.scale_y = 1.4
            row.operator("miblend.create_environment")
        except Exception:
            draw_gui_failure(self, layout)
            print(f"Error in Environment Panel: {traceback.format_exc()}")
    
    def draw_sky_settings(self, layout, context, sky_material_node, sky_controller, sun_light_source, moon_light_source):
        if not context.scene.miblend_properties.environment_properties.sky_settings:
            return

        box = layout.box()
        row = box.row()
        row.label(text="Sky Settings:", icon="MODIFIER")

        sbox = box.box()
        row = sbox.row()
        row.label(text="Main Settings:", icon="PROPERTIES")

        row = sbox.row()
        row.prop(sky_controller, '["Sky Mode"]', expand=True)

        if sky_controller.get("Sky Mode") == 0:
            row = sbox.row()
            row.prop(sky_controller, "rotation_euler", text="Rotation X", index=0)

            row = sbox.row()
            row.scale_y = 0.7
            row.label(text=f"Time - {sky_controller.get('local_time'):.2f}", icon="INFO")

        sbox = box.box()
        row = sbox.row()
        row.label(text="Atmosphere:", icon="OUTLINER_DATA_VOLUME")

        row = sbox.row()
        row.prop(sky_material_node.inputs["Camera Sky Strength"], "default_value", text="Atmosphere Emission Strength")

        row = sbox.row()
        row.prop(sky_material_node.inputs["Non-Camera Sky Strength"], "default_value", text="Atmosphere Light Strength")

        if sky_controller.get("Sky Mode") == 0:
            sbox = box.box()
            row = sbox.row()
            row.label(text="Sun & Moon:", icon="LIGHT_SUN")

            row = sbox.row()
            row.prop(sky_material_node.inputs["Sun & Moon Strength"], "default_value", text="Sun & Moon Emission Strength")

            row = sbox.row()
            row.prop(sky_controller, '["Sun Light Strength"]', text="Sun Light Strength")

            row = sbox.row()
            row.prop(sun_light_source.data, 'angle', text="Sun Light Angle")

            row = sbox.row()
            row.prop(sky_controller, '["Moon Light Strength"]', text="Moon Light Strength")

            row = sbox.row()
            row.prop(moon_light_source.data, 'angle', text="Moon Light Angle")

        if sky_controller.get("Sky Mode") != 1:
            sbox = box.box()
            row = sbox.row()
            row.label(text="Stars:", icon="SOLO_ON")

            row = sbox.row()
            row.prop(sky_material_node.inputs["Stars Strength"], "default_value", text="Stars Emission Strength")

            row = sbox.row()
            row.prop(sky_material_node.inputs["Stars Seed"], "default_value", text="Stars Seed")
            

    def draw_cloud_settings(self, layout, context, preferences, clouds_obj, clouds_material_node,
                            clouds_geometry_node_modifier, clouds_solidify_modifier, clouds_bevel_modifier):
        if not context.scene.miblend_properties.environment_properties.cloud_settings:
            return

        box = layout.box()
        row = box.row()
        row.label(text="Cloud Settings:", icon="MODIFIER")

        sbox = box.box()
        row = sbox.row()
        row.label(text="Main Settings:", icon="PROPERTIES")

        if bpy.app.version >= (5, 2, 0):
            row = sbox.row()
            row.prop(clouds_geometry_node_modifier.properties.inputs.Socket_4, "value", text="1.21.6 Clouds")
        else:
            row = sbox.row()
            row.prop(clouds_geometry_node_modifier, '["Socket_4"]', text="1.21.6 Clouds")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["Fade Distance"], "default_value", text="Fade Distance")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["Subsurface Weight"], "default_value", text="Subsurface Weight")

        sbox = box.box()
        row = sbox.row()
        row.label(text="Mesh Settings:", icon="MESH_CUBE")

        row = sbox.row(align=True)
        row.prop(clouds_solidify_modifier, "show_viewport", icon_only=True)
        sub = row.row(align=True)
        sub.prop(clouds_solidify_modifier, "thickness", text="3D Layer Thickness", slider=True)
        sub.enabled = clouds_solidify_modifier.show_viewport

        if preferences.experimental_features:
            row = sbox.row(align=True)
            row.prop(clouds_bevel_modifier, "show_viewport", icon_only=True)
            row.prop(clouds_bevel_modifier, "show_render", icon_only=True)
            sub = row.row(align=True)
            sub.prop(clouds_bevel_modifier, "width", text="Bevel Amount")
            sub.enabled = clouds_bevel_modifier.show_viewport or clouds_bevel_modifier.show_render
            draw_warning_icon(row, (
                "Experimental Feature: Major Performance Issues. "
                "This feature causes massive performance issues. "
                "Use only on final render."
            ))

        if bpy.app.version >= (5, 2, 0):
            row = sbox.row()
            row.prop(clouds_geometry_node_modifier.properties.inputs.Socket_6, "value", text="Second Layer")

            row = sbox.row()
            row.use_property_split = True
            row.use_property_decorate = False
            row.prop(clouds_geometry_node_modifier.properties.inputs.Socket_12, "value")
            row.enabled = clouds_geometry_node_modifier.properties.inputs.Socket_6.value
        else:
            row = sbox.row()
            row.prop(clouds_geometry_node_modifier, '["Socket_6"]', text="Second Layer")

            row = sbox.row()
            row.use_property_split = True
            row.use_property_decorate = False
            row.prop(clouds_geometry_node_modifier, '["Socket_12"]')
            row.enabled = clouds_geometry_node_modifier["Socket_6"]

        sbox = box.box()
        row = sbox.row()
        row.label(text="Material Settings:", icon="MATERIAL")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["Fade Smoothness"], "default_value", text="Fade Smoothness")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["Subsurface Scale"], "default_value", text="Subsurface Scale")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["1st Layer Opacity"], "default_value", text="1st Layer Opacity")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["2nd Layer Opacity"], "default_value", text="2nd Layer Opacity")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["Shadow Intensity"], "default_value", text="Shadow Intensity")

        row = sbox.row()
        row.prop(clouds_material_node.inputs["Diffuse Intensity"], "default_value", text="Diffuse Intensity")

    
    def draw_fog_settings(self, layout, context, fog_obj, fog_node):
        if not context.scene.miblend_properties.environment_properties.fog_settings:
            return

        box = layout.box()
        row = box.row()
        row.label(text="Fog Settings:", icon="MODIFIER")
        
        sbox = box.box()
        row = sbox.row()
        row.label(text="Main Settings:", icon="PROPERTIES")

        row = sbox.row()
        row.prop(fog_node.inputs["Fog Color"], "default_value", text="Fog Color")

        row = sbox.row()
        row.prop(fog_node.inputs["Density"], "default_value", text="Density")

        row = sbox.row()
        row.prop(fog_node.inputs["Max Distance"], "default_value", text="Max Distance")

        row = sbox.row()
        row.prop(fog_node.inputs["Min Distance"], "default_value", text="Min Distance")

        sbox = box.box()
        row = sbox.row()
        row.label(text="Advanced Settings:", icon="PREFERENCES")

        row = sbox.row()
        row.prop(fog_node.inputs["Anisotropy"], "default_value", text="Anisotropy")

        row = sbox.row()
        row.prop(fog_node.inputs["Emission"], "default_value", text="Emission")