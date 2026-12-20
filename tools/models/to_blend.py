# glb / gltf を Blender の .blend にする(絵は .blend の中に入れて、1つのファイルで開けるように)。2026-12-20 指示 20261220171800144「blenderで開きたいんだよね」
# 使い方: blender -b --factory-startup --python tools/models/to_blend.py -- 入る物(.glb か .gltf) 出す物.blend
import bpy, sys
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print('blend:', dst, '物', len([o for o in bpy.data.objects if o.type == 'MESH']), '絵', len(bpy.data.images))
