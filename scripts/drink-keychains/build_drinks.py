"""Build printable, colour-separated drinks from evaluated Blender meshes.

First run extract_concepts.py in Blender with source-concepts.blend and an output JSON.
Then: uv run --with manifold3d --with numpy python scripts/drink-keychains/build_drinks.py INPUT.json
"""
import itertools
import json
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kopitiam-clicker'))
from colour_projects import component, export_project, GALLERY
from geometry import stl
from viewer import write_viewer

PALETTE={
 'Porcelain cream':'#F6E9CD','Kopitiam green':'#287B61','Kopi coffee':'#492B20',
 'Teh caramel':'#BF8150','Bandung rose':'#E790AA','Lid ivory':'#FFF7E7',
 'Cola red':'#C6382F','Root beer brown':'#68402C','Printed can top grey':'#BDC2C2',
}
PRODUCTS={
 '01 Kopi':('kopi-drink-keychain','Kopi Drink Keychain', ['Porcelain cream','Kopitiam green','Kopi coffee']),
 '02 Teh':('teh-drink-keychain','Teh Drink Keychain', ['Porcelain cream','Kopitiam green','Teh caramel']),
 '03 Bandung':('bandung-drink-keychain','Bandung Drink Keychain', ['Bandung rose','Lid ivory']),
 '04 Cola':('cola-can-keychain','Cola Can Keychain', ['Cola red','Lid ivory','Printed can top grey']),
 '05 Root beer':('root-beer-can-keychain','Root Beer Can Keychain', ['Root beer brown','Porcelain cream','Printed can top grey']),
}


def solid_from_mesh(part):
    vertices,index=np.unique(np.round(np.asarray(part['vertices']),5),axis=0,return_inverse=True)
    faces=index[np.asarray(part['triangles'])]
    triangle=vertices[faces]
    areas=np.linalg.norm(np.cross(triangle[:,1]-triangle[:,0],triangle[:,2]-triangle[:,0]),axis=1)
    faces=faces[areas>1e-10]
    mesh=mf.Mesh(vertices.astype(np.float32),faces.astype(np.uint32))
    mesh.merge()
    solid=mf.Manifold(mesh)
    assert solid.status()==mf.Error.NoError, (part['name'],solid.status())
    assert solid.volume()>0,part['name']
    return solid


def make_product(source):
    slug,title,materials=PRODUCTS[source['name']]
    groups={m:[] for m in materials}
    for part in source['parts']:
        assert not any(word in part['name'] for word in ['Metal split ring','Display disc','Concept caption'])
        groups[part['material']].append(solid_from_mesh(part))
    groups={m:mf.Manifold.batch_boolean(solids,mf.OpType.Add) for m,solids in groups.items()}
    tagged={name:solid.as_original() for name,solid in groups.items()}
    original=mf.Manifold.batch_boolean(list(tagged.values()),mf.OpType.Add)
    components=original.decompose()
    assert len(components)==1,(slug,'disconnected components',[(p.volume(),p.bounding_box()) for p in components])
    assert original.status()==mf.Error.NoError
    # Later materials win inside overlapping decorative parts, without duplicated volume.
    parts=[];occupied=mf.Manifold()
    for material in reversed(materials):
        region=groups[material]-occupied
        parts.insert(0,component(material,PALETTE[material],region))
        occupied+=groups[material]
    assert abs(sum(s.volume() for _,_,s in parts)-original.volume())<.01
    for a,b in itertools.combinations(parts,2):assert (a[2]^b[2]).volume()<1e-5
    assert np.isclose(original.bounding_box()[2],0,atol=.001)
    assert max(np.array(original.bounding_box()[3:])-original.bounding_box()[:3])<40
    # Printed eyelet uses a 2.7 mm centreline and 1.25 mm tube: nominal 2.9 mm bore.
    eyelet=next(p for p in source['parts'] if p['name'].startswith('Printed keyring eyelet'))
    bounds=np.asarray(eyelet['vertices']);centre=(bounds.min(axis=0)+bounds.max(axis=0))/2
    bore=mf.Manifold.cylinder(4,1.40,circular_segments=64).rotate((0,90,0)).translate(centre+[-2,0,0])
    assert (original^bore).volume()<1e-5,(slug,'blocked eyelet')
    return slug,title,parts,original,tagged


def export_print_mesh(folder,slug,title,original,tagged):
    # Use the original union's topology, not another boolean of touching colour regions.
    # Keep full float32 precision so shared vertices stay identical in the Blender file.
    mesh=original.to_mesh()
    triangles=mesh.vert_properties[mesh.tri_verts,:3].astype(np.float64)
    valid=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)>0
    payload=[]
    for name,source in tagged.items():
        faces=[]
        for run,origin in enumerate(mesh.run_original_id):
            if origin==source.original_id():
                start,end=mesh.run_index[run]//3,mesh.run_index[run+1]//3
                faces.extend(mesh.tri_verts[start:end][valid[start:end]])
        unique,inverse=np.unique(faces,return_inverse=True)
        colour=PALETTE[name]
        payload.append(dict(part=title,bedOffset=[0,0,0],
            vertices=mesh.vert_properties[unique,:3].tolist(),triangles=inverse.reshape(-1,3).tolist(),
            color=[int(colour[i:i+2],16)/255 for i in (1,3,5)]))
    assert sum(len(p['triangles']) for p in payload)==int(valid.sum())
    (folder/(slug+'.stl')).write_bytes(stl(original))
    write_viewer(folder,slug,title,payload)


def main():
    sources=json.loads(Path(sys.argv[1]).read_text())
    assert len(sources)==5
    catalog=[];report=[]
    for source in sources:
        slug,title,parts,original,tagged=make_product(source)
        bounds=original.bounding_box();dimensions=np.asarray(bounds[3:])-bounds[:3]
        print(slug,'closed single body',dimensions.tolist(),len(parts),'colours',flush=True)
        folder=GALLERY/slug;folder.mkdir(exist_ok=True)
        objects={title:parts}
        export_print_mesh(folder,slug,title,original,tagged)
        export_project(folder,slug,objects,[colour for _,colour,_ in parts],supported_object=title if '-can-' in slug else None)
        prefix='/singapore-products/'+slug+'/'
        notes='Open the 3MF as a project in Bambu Studio and match the named PLA colours to your AMS Lite spools. Print upright at 100% scale. Add a metal split ring through the printed eyelet. The metal ring and display stand are not included. Test loop strength and fit before use.'
        if '-can-' in slug:
            notes += ' Tree supports are enabled for the can details. Remove supports and check the eyelet after printing.'
        catalog.append(dict(id=slug,title=title,description='A solid miniature drink keychain with raised lettering and an integrated loop.',
          dimensions=' × '.join(f'{v:.1f}' for v in dimensions)+' mm · solid keychain',status='Printable prototype',updated=True,
          printNote=notes,stl=prefix+slug+'.stl',threemf=prefix+slug+'.3mf',blend=prefix+slug+'.blend',preview=prefix+slug+'.png',viewer=prefix+'viewer.html'))
        (folder/'printing-guide.txt').write_text(title+'\n\n'+notes+'\n\nFilaments:\n'+'\n'.join(f'{i+1}. {name}' for i,(name,_,_) in enumerate(parts))+'\n')
        report.append(dict(id=slug,bounds=list(bounds),volume=original.volume(),colours=[dict(name=n,hex=c,volume=s.volume()) for n,c,s in parts]))
    Path(__file__).with_name('catalog.json').write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n')
    Path('/tmp/drink-geometry-report.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':main()
