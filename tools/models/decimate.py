# モデルの三角形を減らした版を作る(Blender の Decimate、2026-12-20 指示 20261220185000153「もっと軽いアセットをさがしなよ」)。
# 形が変わるので、試しの画を本人に見せて返事をもらうまでワールドに入れない。絵は元のまま glb に入れる(外さない)
# 使い方: blender -b --factory-startup --python tools/models/decimate.py -- 入る物.gltf 出す物.glb 割合(0.5 なら三角形を約半分に)
import bpy, sys
src, dst, ratio = sys.argv[sys.argv.index('--') + 1:][:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
tri = lambda: sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
before = tri()
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = float(ratio); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB')
print('decimate:', dst, '三角形', before, '→', tri(), '絵', len(bpy.data.images))
