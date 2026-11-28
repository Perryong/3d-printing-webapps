"""Validate all five exported STL/3MF files and optionally slice temporary copies."""
import json,struct,sys,tempfile,subprocess,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import manifold3d as mf
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/kopitiam-clicker'))
from colour_projects import STUDIO
from build_drinks import PRODUCTS, PALETTE
products=json.loads(Path(__file__).with_name('catalog.json').read_text())
ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02','p':'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'}


def from_stl(path):
    data=path.read_bytes();count=struct.unpack_from('<I',data,80)[0]
    assert len(data)==84+50*count
    tris=np.array([struct.unpack_from('<9f',data,84+50*i+12) for i in range(count)]).reshape(-1,3)
    vertices,index=np.unique(tris,axis=0,return_inverse=True)
    solid=mf.Manifold(mf.Mesh(vertices.astype(np.float32),index.reshape(-1,3).astype(np.uint32)))
    assert solid.status()==mf.Error.NoError and len(solid.decompose())==1
    return solid


def transformed(vertices,node):
    matrix=np.array([float(v) for v in node.get('transform').split()]).reshape(4,3)
    return vertices@matrix[:3]+matrix[3]


results=[]
for p in products:
    folder=ROOT/'public/singapore-products'/p['id']
    original=from_stl(folder/(p['id']+'.stl'))
    with zipfile.ZipFile(folder/(p['id']+'.3mf')) as archive:
        settings=json.loads(archive.read('Metadata/project_settings.config'))
        colours=settings['filament_colour']
        expected=next(materials for slug,_,materials in PRODUCTS.values() if slug==p['id'])
        assert colours==[PALETTE[name] for name in expected]
        assert settings['layer_height']=='0.2' and settings['wall_loops']=='3'
        assert settings['printer_model']=='Bambu Lab A1' and settings['nozzle_diameter']==['0.4']
        assert len(colours) in (2,3) and settings['filament_type']==['PLA']*len(colours)
        config=ET.fromstring(archive.read('Metadata/model_settings.config'))
        objects=config.findall('object');assert len(objects)==1
        obj=objects[0];parent=obj.find("metadata[@key='extruder']").get('value')
        assert [part.find("metadata[@key='name']").get('value') for part in obj.findall('part')]==expected
        if '-can-' in p['id']:
            assert obj.find("metadata[@key='enable_support']").get('value')=='1'
            assert obj.find("metadata[@key='support_type']").get('value')=='tree(auto)'
        assignments=[]
        for part in obj.findall('part'):
            extruder=part.find("metadata[@key='extruder']")
            assignments.append(int(parent if extruder is None else extruder.get('value')))
            assert all(int(v)==0 for k,v in part.find('mesh_stat').attrib.items() if k!='face_count')
        assert assignments==list(range(1,len(colours)+1)),assignments
        model=ET.fromstring(archive.read('3D/3dmodel.model'));assert model.get('unit')=='millimeter'
        items=model.findall('m:build/m:item',ns);assert len(items)==1
        item=items[0];assembly=model.find(f"m:resources/m:object[@id='{item.get('objectid')}']",ns)
        meshes=[]
        for part in assembly.findall('m:components/m:component',ns):
            source=ET.fromstring(archive.read(part.get('{'+ns['p']+'}path').lstrip('/')))
            mesh=source.find(f"m:resources/m:object[@id='{part.get('objectid')}']/m:mesh",ns)
            vertices=np.array([[float(v.get(k)) for k in ('x','y','z')] for v in mesh.findall('m:vertices/m:vertex',ns)])
            faces=np.array([[int(v.get(k)) for k in ('v1','v2','v3')] for v in mesh.findall('m:triangles/m:triangle',ns)],np.uint32)
            vertices=transformed(transformed(vertices,part),item)-[105,105,0]
            solid=mf.Manifold(mf.Mesh(vertices.astype(np.float32),faces));assert solid.status()==mf.Error.NoError
            meshes.append(solid)
        union=mf.Manifold.batch_boolean(meshes,mf.OpType.Add)
        # Bambu recentres each colour mesh; float round-trips can leave zero-volume slivers.
        components=union.decompose()
        assert sum(c.volume()>1e-5 for c in components)==1
        assert sum(abs(c.volume()) for c in components if c.volume()<=1e-5)<1e-4
        assert np.allclose(union.bounding_box(),original.bounding_box(),atol=.0002)
        assert abs(union.volume()-original.volume())<.05
        assert abs(sum(m.volume() for m in meshes)-union.volume())<.05
    result=dict(id=p['id'],colours=colours,bounds=list(original.bounding_box()),volume=original.volume())
    if '--slice' in sys.argv:
        with tempfile.TemporaryDirectory(prefix=p['id']+'-') as tmp:
            subprocess.run([str(STUDIO),'--slice','0','--outputdir',tmp,'--export-3mf','sliced.3mf',str(folder/(p['id']+'.3mf'))],cwd=tmp,check=True,stdout=subprocess.DEVNULL)
            report=json.loads((Path(tmp)/'result.json').read_text());assert report['return_code']==0,report
            plate=report['sliced_plates'][0]
            assert not plate['warning_message'],plate['warning_message']
            assert len(plate['objects'])==1
            assert sorted(int(f['id']) for f in plate['filaments'])==list(range(1,len(colours)+1))
            result.update(slice_warning=plate['warning_message'],estimated_seconds=plate['total_predication'])
    results.append(result)
    print('PASS',p['id'],'STL and 3MF geometry match;',len(colours),'PLA colours;', 'sliced without warnings' if '--slice' in sys.argv else 'unsliced project checked',flush=True)
Path('/tmp/drink-export-checks.json').write_text(json.dumps(results,indent=2))
