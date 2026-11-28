"""Check the original dumpling's fit and colour volumes. Run with manifold3d + numpy."""
import manifold3d as mf
import numpy as np
from geometry import box, cylinder
from mini_dumpling import make_parts

base, cap, parts = make_parts()
for name, solid in {'base': base, 'cap': cap, **parts}.items():
    assert solid.status() == mf.Error.NoError and solid.volume() > 0, name
for solid in (base, cap):
    assert len(solid.decompose()) == 1
    assert abs(solid.bounding_box()[2]) < 1e-6
assert abs(sum(p.volume() for p in parts.values()) - base.volume() - cap.volume()) < 1e-3
assert (parts['Basket'] ^ parts['Bands']).volume() < 1e-6
assert ((parts['Basket'] + parts['Bands']) - base).volume() < 1e-6
# Existing 14.1 mm switch opening and cross stem recess must remain open.
assert (base ^ box(14.09, 14.09, 14, -0.1)).volume() < 1e-6
assert (cap ^ (box(4.14, 1.31, 4, 0) + box(1.23, 4.14, 4, 0))).volume() < 1e-6
# Continuous roof above the socket, minimum 1 mm thick.
roof = cylinder(11.8, 1, 7)
assert abs((cap ^ roof).volume() - roof.volume()) < 1e-3
for travel in np.linspace(0, 4, 41):
    assert (cap.translate((0, 0, 17.1 - travel)) ^ base).volume() < 1e-6
# Both objects fit comfortably inside the A1 plate at the exporter's placements.
for solid, offset in [(base, (105, 105, 0)), (cap, (155, 105, 0))]:
    bounds = solid.translate(offset).bounding_box()
    assert all(0 <= x <= 256 for x in bounds)
print('PASS: two connected solids, disjoint base colours, open MX interfaces, roof, 4 mm travel and A1 bed bounds')

# Optional export check follows Bambu's component transforms back into object space.
if __name__ == '__main__':
    import sys
    if '--exports' in sys.argv:
        import json
        import zipfile
        from pathlib import Path
        from xml.etree import ElementTree as ET
        root = Path(__file__).resolve().parents[2]
        folder = root / 'public/singapore-products/mini-dumpling-clicker'
        ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
              'p': 'http://schemas.microsoft.com/3dmanufacturing/production/2015/06'}
        with zipfile.ZipFile(folder / 'mini-dumpling-clicker.3mf') as archive:
            settings = json.loads(archive.read('Metadata/project_settings.config'))
            assert settings['printer_model'] == 'Bambu Lab A1'
            assert settings['nozzle_diameter'] == ['0.4']
            assert settings['filament_colour'] == ['#D5AA6D', '#916037', '#FFF1D5']
            assert settings['filament_type'] == ['PLA'] * 3
            config = ET.fromstring(archive.read('Metadata/model_settings.config'))
            expected = [('Light bamboo basket', '1'), ('Dark bamboo bands', '2'), ('Cream dumpling', '3')]
            actual = []
            for obj in config.findall('object'):
                parent = obj.find("metadata[@key='extruder']").get('value')
                for part in obj.findall('part'):
                    colour = part.find("metadata[@key='extruder']")
                    actual.append((part.find("metadata[@key='name']").get('value'), parent if colour is None else colour.get('value')))
                    assert all(int(v) == 0 for k, v in part.find('mesh_stat').attrib.items() if k != 'face_count')
            assert actual == expected, actual
            model = ET.fromstring(archive.read('3D/3dmodel.model'))
            assert model.get('unit') == 'millimeter'
            items = model.findall('m:build/m:item', ns)
            assert len(items) == 2
            for item, original, offset in zip(items, [base, cap], [(105, 105, 0), (155, 105, 0)], strict=True):
                def transform(points, node):
                    values = np.array([float(v) for v in node.get('transform').split()]).reshape(4, 3)
                    return points @ values[:3] + values[3]
                parts_out = []
                obj = model.find(f"m:resources/m:object[@id='{item.get('objectid')}']", ns)
                for component in obj.findall('m:components/m:component', ns):
                    source = ET.fromstring(archive.read(component.get('{' + ns['p'] + '}path').lstrip('/')))
                    mesh = source.find(f"m:resources/m:object[@id='{component.get('objectid')}']/m:mesh", ns)
                    verts = np.array([[float(v.get(k)) for k in ('x', 'y', 'z')] for v in mesh.findall('m:vertices/m:vertex', ns)])
                    verts = transform(transform(verts, component), item) - offset
                    faces = np.array([[int(t.get(k)) for k in ('v1', 'v2', 'v3')] for t in mesh.findall('m:triangles/m:triangle', ns)], np.uint32)
                    solid = mf.Manifold(mf.Mesh(verts.astype(np.float32), faces))
                    assert solid.status() == mf.Error.NoError
                    parts_out.append(solid)
                exported = mf.Manifold.batch_boolean(parts_out, mf.OpType.Add)
                assert np.allclose(exported.bounding_box(), original.bounding_box(), atol=1e-4)
                assert abs(exported.volume() - original.volume()) < 0.01
        print('PASS: exported A1 profile, three colour mappings, no repaired faces and matching assembled 3MF geometry')
