"""Original pleated dumpling and bamboo steamer. Dimensions in millimetres."""
import json
import math
import zipfile
from pathlib import Path

import manifold3d as mf

from colour_projects import GALLERY, component, export_gallery_set, export_project
from geometry import box, cylinder, socket, stl, turned

BAMBOO, BANDS, DOUGH = '#D5AA6D', '#916037', '#FFF1D5'


def make_parts():
    # Cylindrical steamer with a recessed interior and the shared MX support lip.
    basket = turned([
        (18.0, 0, 0), (18.6, 0.6, 0), (18.6, 15.3, 0),
        (18.3, 16.0, 0), (17.8, 16.4, 0), (16.1, 16.4, 0),
        (15.6, 15.9, 0), (15.6, 3.0, 0),
        (11.45, 3.0, 0), (11.45, 13.3, 0),
    ])
    # Shallow seams suggest bamboo slats without weakening the basket wall.
    for i in range(28):
        angle = math.tau * i / 28
        seam = cylinder(0.48, 12.8, 2.5).translate((18.72 * math.cos(angle), 18.72 * math.sin(angle), 0))
        basket -= seam
    eyelet = cylinder(4.8, 4).translate((-18.0, 0, 0))
    basket += eyelet
    basket -= cylinder(2.25, 4.2, -0.1).translate((-18.0, 0, 0))
    chamber = box(18.1, 18.1, 12.0, -0.2) ^ cylinder(11.0, 12.0, -0.2)
    base = basket - chamber - box(14.1, 14.1, 14, -0.1)
    # Separate colour volumes share boundaries, so Studio can assign filaments.
    band_mask = ((cylinder(19, 1.2, 1.2) - cylinder(17.7, 1.4, 1.1)) +
                 (cylinder(19, 1.2, 12.4) - cylinder(17.7, 1.4, 12.3)))
    dark = base ^ band_mask
    light = base - band_mask

    # Twelve swept folds rise from a rounded belly into a pinched, dimpled crown.
    cap = socket(turned([
        (13.15, 0, 0), (13.8, 0.6, 0), (14.55, 1.5, 0),
        (15.0, 2.8, 0.04), (15.2, 4.2, 0.12),
        (15.15, 5.7, 0.28), (14.8, 7.2, 0.50),
        (14.1, 8.8, 0.85), (13.2, 10.3, 1.25),
        (12.0, 11.7, 1.75), (10.5, 13.0, 2.05),
        (8.7, 14.2, 2.15), (6.9, 15.3, 1.85),
        (5.4, 16.2, 1.35), (4.3, 17.0, 0.95),
        (3.5, 17.8, 0.65), (2.65, 18.4, 0.35),
        (1.9, 18.5, 0.10),
    ], 12))
    cap -= mf.Manifold.sphere(1.0, 32).translate((0, 0, 18.7))
    return base, cap, {'Basket': light, 'Bands': dark, 'Dumpling': cap}


def main():
    product = json.loads(Path(__file__).with_name('mini-dumpling.json').read_text())
    base, cap, parts = make_parts()
    objects = {
        'Bamboo steamer': [component('Light bamboo basket', BAMBOO, parts['Basket']),
                           component('Dark bamboo bands', BANDS, parts['Bands'])],
        'Dumpling cap': [component('Cream dumpling', DOUGH, cap)],
    }
    slug = product['id']
    folder = GALLERY / slug
    folder.mkdir(exist_ok=True)
    export_gallery_set(folder, slug, product['title'], objects, {'Bamboo steamer': base, 'Dumpling cap': cap})
    export_project(folder, slug, objects, [BAMBOO, BANDS, DOUGH])
    instructions = '''ORIGINAL MINI DUMPLING CLICKER
Print the steamer base and dumpling cap at 100% scale in millimetres.
Use the 3MF for colours: 1 light bamboo, 2 dark bands, 3 cream dough.
Open as a project in Bambu Studio. Match these to your AMS Lite spools.
A1 0.4 mm nozzle, 0.20 mm layers, PLA. Slice and inspect before printing.
Both parts print flat, cap socket facing down. Check the cavity bridges;
keep support material out of the small cross recess.

Add one full-height plate-mount MX-style clicky switch with a cross stem.
Push the switch into the square opening until the clips engage. Gently
seat the dumpling on its stem. A metal split ring fits the side eyelet.
The switch and ring are separate hardware, not printed parts.
No wiring is required. Test switch fit, travel and eyelet strength before use.
Adult desk object and souvenir prototype. Original geometry made for this collection.
'''
    (folder / 'printing-guide.txt').write_text(instructions)
    with zipfile.ZipFile(folder / 'mini-dumpling-stl-parts.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('bamboo-steamer.stl', stl(base))
        archive.writestr('dumpling-cap.stl', stl(cap))
        archive.writestr('README.txt', instructions)
    print('Base bounds:', base.bounding_box(), 'Cap bounds:', cap.bounding_box())


if __name__ == '__main__':
    main()
