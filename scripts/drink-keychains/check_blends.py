"""Run in background Blender with --python-exit-code 1 to verify print-only files."""
import bpy,bmesh,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
for p in json.loads((root/'scripts/drink-keychains/catalog.json').read_text()):
    bpy.ops.wm.open_mainfile(filepath=str(root/'public'/p['blend'].lstrip('/')))
    objects=list(bpy.context.scene.objects)
    assert len(objects)==1 and objects[0].type=='MESH'
    bm=bmesh.new();bm.from_mesh(objects[0].data)
    bad=sum(not e.is_manifold for e in bm.edges)
    print(p['id'], 'objects',len(objects),'non-manifold edges',bad,'materials',len(objects[0].data.materials),flush=True)
    assert bad==0
    bm.free()
