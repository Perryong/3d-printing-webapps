"""Render and save the actual printable mesh for each drink, without hardware or stands."""
import base64,gzip,json,re,sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]


def material(name,colour):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in colour)+(1,)
    shader=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value=m.diffuse_color;shader.inputs['Roughness'].default_value=.4
    return m


def render(product):
    folder=ROOT/'public/singapore-products'/product['id']
    payload=json.loads(gzip.decompress(base64.b64decode(re.search("const encoded='([^']+)'",(folder/'viewer.html').read_text())[1])))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=.001;scene.unit_settings.length_unit='MILLIMETERS'
    points=[];faces=[];indices=[];materials=[];lookup={}
    for group in payload:
        materials.append(material('Printed colour '+str(len(materials)+1),group['color']))
        remap=[]
        for point in group['vertices']:
            key=tuple(point)
            if key not in lookup:lookup[key]=len(points);points.append(point)
            remap.append(lookup[key])
        for tri in group['triangles']:
            faces.append([remap[i] for i in tri]);indices.append(len(materials)-1)
    mesh=bpy.data.meshes.new(product['title']);mesh.from_pydata(points,[],faces);mesh.update()
    obj=bpy.data.objects.new(product['title'],mesh);scene.collection.objects.link(obj)
    for mat in materials:mesh.materials.append(mat)
    for poly,idx in zip(mesh.polygons,indices,strict=True):poly.material_index=idx;poly.use_smooth=True
    mesh.set_sharp_from_angle(angle=.48)
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.overlay.show_overlays=False
            area.spaces.active.region_3d.view_location=(0,0,18);area.spaces.active.region_3d.view_distance=85
            area.spaces.active.region_3d.view_rotation=Vector((.45,-1,.65)).to_track_quat('Z','Y')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(product['id']+'.blend')),compress=True)
    # Rendering helpers are added only after saving the printable Blender file.
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.06))
    bpy.context.object.data.materials.append(material('Warm paper',(.89,.86,.80)))
    scene.world=bpy.data.worlds.new('Studio');scene.world.color=(.3,.3,.3)
    target=Vector((0,0,18))
    for pos,power,size in [((-40,-70,105),130000,85),((75,45,95),140000,65),((55,-60,70),55000,65)]:
        bpy.ops.object.light_add(type='AREA',location=pos);light=bpy.context.object;light.data.energy=power;light.data.shape='DISK';light.data.size=size
        light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(48,-120,75));camera=bpy.context.object;camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=53;scene.camera=camera
    scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
    scene.render.resolution_x=1000;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.filepath=str(folder/(product['id']+'.png'));bpy.ops.render.render(write_still=True)
    print('Rendered',product['id'],flush=True)


products=json.loads(Path(__file__).with_name('catalog.json').read_text())
if '--' in sys.argv:
    chosen=sys.argv[sys.argv.index('--')+1:];products=[p for p in products if p['id'] in chosen]
for product in products:render(product)
