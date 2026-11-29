"""Run in background Blender. Export evaluated meshes of printable drink parts."""
import json, sys
from pathlib import Path
import bpy
from mathutils import Vector

source=Path(sys.argv[sys.argv.index('--')+1])
out=Path(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.open_mainfile(filepath=str(source))
# Slightly heavier lettering makes the small labels more suitable for a 0.4 mm nozzle.
for obj in bpy.data.objects:
    if obj.type=='CURVE':
        obj.data.use_fill_caps=True
    if obj.type=='FONT' and obj.name.startswith('Raised label'):
        obj.data.bevel_depth=.12
        obj.data.bevel_resolution=3
        obj.data.extrude=.40
# Lift the can eyelets slightly so the rolled lid cannot obstruct the ring hole.
for collection in bpy.data.collections:
    if collection.name in ('04 Cola','05 Root beer'):
        for obj in collection.objects:
            if obj.name.startswith('Printed keyring eyelet'):
                obj.location.z += .6
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
products=[]
for collection in bpy.data.collections:
    if not collection.get('type'):continue
    # The can keychains use a plain closed lid, without a pull-tab or its rivet.
    objects=[o for o in collection.objects if not o.name.startswith(('Display disc','Metal split ring','Concept caption','Fixed pull-tab detail','Pull-tab rivet'))]
    # The solid cup or can establishes the local origin. Its base is 2 mm above the concept floor.
    body=next(o for o in objects if o.name.startswith(('Solid cup body','Solid drink body','Solid can body')))
    origin=Vector((body.location.x,body.location.y,2))
    parts=[]
    for obj in objects:
        evaluated=obj.evaluated_get(deps)
        mesh=evaluated.to_mesh();mesh.calc_loop_triangles()
        points=[list(obj.matrix_world @ v.co-origin) for v in mesh.vertices]
        faces=[list(t.vertices) for t in mesh.loop_triangles]
        material=obj.data.materials[0]
        parts.append(dict(name=obj.name,material=material.name,vertices=points,triangles=faces))
        evaluated.to_mesh_clear()
    products.append(dict(name=collection.name,parts=parts))
assert len(products)==5 and not any('boba' in p['name'].lower() for p in products)
out.write_text(json.dumps(products,separators=(',',':')))
print('Extracted five drinks, excluding hardware, stands and captions:',out)
