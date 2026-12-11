from bpy.types import Operator
from bpy.props import StringProperty


class MIBLEND_OT_warning(Operator):
    bl_idname = "miblend.warning"
    bl_label = "Warning"
    bl_options = {'INTERNAL'}

    message: StringProperty()

    @classmethod
    def description(cls, context, properties):
        return properties.message

    def execute(self, context):
        return {'FINISHED'}

classes = [
    MIBLEND_OT_warning
]