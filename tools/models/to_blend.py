# glb / gltf を Blender の .blend にする(絵は .blend の中に入れて、1つのファイルで開けるように)。2026-12-20 指示 20261220171800144「blenderで開きたいんだよね」
# 使い方: blender -b --factory-startup --python tools/models/to_blend.py -- 入る物(.glb か .gltf) 出す物.blend [元の絵の数]
# 元の絵の数を渡すと、.blend に入った絵がそれより少ない時に失敗にする(2026-12-20 指示 20261220174500145、元の絵を外さない見張り)
import bpy, sys
args = sys.argv[sys.argv.index('--') + 1:]
src, dst = args[:2]
want = int(args[2]) if len(args) > 2 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print('blend:', dst, '物', len([o for o in bpy.data.objects if o.type == 'MESH']), '絵', len(bpy.data.images))
if len(bpy.data.images) < want:
    print('だめ: .blend の絵', len(bpy.data.images), '枚・元', want, '枚'); sys.exit(1)
