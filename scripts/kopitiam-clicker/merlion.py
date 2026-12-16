"""Original stylised Merlion clicker. Millimetres; then render.py -- merlion-clicker.

Base = the proven saucer (MX cutout + eyelet) in stone grey.
Cap = a Merlion on a wave mound: lion head with scalloped mane, scaled fish body,
tail curling up behind, white spray arcing from the mouth into the waves. Press the Merlion to click.
"""
import json
import math
import zipfile
from pathlib import Path

import manifold3d as mf
import numpy as np

from colour_projects import GALLERY, component, export_gallery_set, export_project
from geometry import saucer, socket, stl, turned

WHITE, BLUE, STONE = "#F4F1EA", "#4FA3D9", "#8D8F92"
CAP_Z = 17.1


def ball(r, at, scale=(1, 1, 1), seg=32):
    return mf.Manifold.sphere(r, seg).scale(scale).translate(at)


def chain(points):
    """Smooth tube through (x, y, z, r) points: hull of each neighbouring sphere pair."""
    balls = [ball(r, (x, y, z)) for x, y, z, r in points]
    return mf.Manifold.batch_boolean([(a + b).hull() for a, b in zip(balls, balls[1:])], mf.OpType.Add)


def clean(solid):
    # Drop zero-volume slivers that tangent boolean cuts can leave behind.
    return mf.Manifold.batch_boolean([p for p in solid.decompose() if p.volume() > 1e-3], mf.OpType.Add)


def body_radius(z):
    return float(np.interp(z, [7, 13, 19, 23], [8.0, 6.6, 5.6, 5.0]))


def body_y(z):
    return float(np.interp(z, [7, 13, 19, 23], [2.5, 1.0, 0.0, -0.5]))


def merlion():
    mound = socket(turned([
        (13.2, 0, 0), (14.0, 0.8, 0), (14.4, 3, 0.4), (14.1, 5.5, 1.1), (13.0, 7.4, 1.5),
        (10.5, 8.8, 1.2), (6.0, 9.4, 0.4), (2.5, 9.6, 0), (1.5, 9.65, 0),
    ], 9))
    body = chain([(0, body_y(z), z, body_radius(z)) for z in (7, 13, 19, 23)])
    # Fine, flattened scales: each bump stands only 0.35 mm proud.
    scales = []
    for row, z in enumerate(np.arange(9.0, 20.5, 1.3)):
        r = body_radius(z) - 0.75
        for k in range(18):
            a = math.tau * (k + 0.5 * (row % 2)) / 18
            scales.append(ball(1.1, (0, 0, 0), (1, 1, 0.65), 16).translate((r * math.cos(a), body_y(z) + r * math.sin(a), z)))
    tail = chain([(0, 8, 10, 4.5), (0, 12.5, 13, 3.6), (0, 13.5, 18, 2.8), (0, 12, 22, 2.2), (0, 9.5, 24.5, 1.8)])
    fin = mf.Manifold.batch_boolean([
        ball(1, (0, 0, 0), (3.6, 1.0, 0.8)).rotate((0, s * 35, 0)).translate((s * 2.0, 9.4, 25.4)) for s in (-1, 1)
    ], mf.OpType.Add)
    flippers = mf.Manifold.batch_boolean([
        ball(1, (0, 0, 0), (0.9, 2.6, 1.7)).rotate((25, 0, s * 20)).translate((s * 6.6, -1.0, 13.5)) for s in (-1, 1)
    ], mf.OpType.Add)
    head = ball(1, (0, -1.5, 27), (5.0, 4.6, 5.2), 48)
    # Scalloped mane ruff: a pleated disc facing forward, behind the face.
    mane = turned([(1.0, 0, 0), (7.6, 0.4, 1.3), (8.3, 1.8, 1.5), (7.7, 3.4, 1.3), (5.0, 4.2, 0.5), (1.0, 4.4, 0)], 12)
    mane = mane.rotate((90, 0, 0)).translate((0, 2.6, 27.4))
    snout = ball(1, (0, -5.6, 25.6), (3.0, 2.6, 2.2)) + ball(0.8, (0, -8.0, 26.6), seg=16)
    brow = ball(1, (0, -4.6, 28.6), (3.6, 1.2, 0.9))
    snout += brow
    lion = mf.Manifold.batch_boolean([body, tail, fin, flippers, head, mane, snout] + scales, mf.OpType.Add)
    mouth = mf.Manifold.cylinder(6, 1.3, circular_segments=24).rotate((90, 0, 0)).translate((0, -4.6, 24.6))
    eyes = ball(0.75, (2.0, -5.6, 27.7), seg=16) + ball(0.75, (-2.0, -5.6, 27.7), seg=16)
    lion -= mouth + eyes
    spout = chain([(0, -6.5, 24.6, 1.15), (0, -9.5, 25.2, 1.15), (0, -12.5, 23.8, 1.2),
                   (0, -14.3, 20.5, 1.25), (0, -14.8, 16.0, 1.3), (0, -14.0, 10.5, 1.5)])
    hollow = mf.Manifold.cylinder(12, 11.85, circular_segments=96).translate((0, 0, -5.1))
    # The mound keeps the socket and stem boss; the Merlion is trimmed to sit on it.
    # White spray keeps the blue to the wave mound, so colour swaps stay in a few layers.
    water = clean(mound)
    white = clean(lion + spout - water - hollow)
    return [component("Water", BLUE, water), component("Merlion", WHITE, white)], clean(water + white)


def main():
    product = json.loads(Path(__file__).with_name("merlion.json").read_text())
    base = saucer()
    parts, cap = merlion()
    assert cap.status() == mf.Error.NoError
    assert len(cap.decompose()) == 1
    assert abs(sum(s.volume() for _, _, s in parts) - cap.volume()) < 1e-2
    for travel in np.linspace(0, 4, 17):
        assert (cap.translate((0, 0, CAP_Z - travel)) ^ base).volume() < 1e-6, travel
    objects = {"Stone base": [component("Stone base", STONE, base)], "Merlion": parts}
    slug = product["id"]
    folder = GALLERY / slug
    folder.mkdir(exist_ok=True)
    export_gallery_set(folder, slug, product["title"], objects, {"Stone base": base, "Merlion": cap}, glow=1.6)
    export_project(folder, slug, objects, [WHITE, BLUE, STONE], supported_object="Merlion")
    guide = """ORIGINAL MERLION CLICKER
Print the stone base and the Merlion cap at 100% scale, in millimetres.
Use the 3MF for colours: 1 white, 2 water blue, 3 stone grey.
Open it as a project in Bambu Studio and match these to your AMS Lite spools.
A1 0.4 mm nozzle, 0.20 mm layers, PLA. Slice and inspect before printing.
Print the base flat and the Merlion upright, socket on the plate.
The project turns on tree supports for the Merlion (chin, snout and water spout).
Keep support material out of the small cross recess.

Add one full-height plate-mount MX-style clicky switch with a cross stem.
Push the switch into the square opening until the clips engage. Gently seat
the Merlion on its stem. A metal split ring fits the side eyelet.
The switch and ring are separate hardware, not printed parts.
No wiring is required. Test switch fit, travel, eyelet and spout strength before use.
Original stylised geometry made for this collection.
"""
    with zipfile.ZipFile(folder / "merlion-stl-parts.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("stone-base.stl", stl(base))
        archive.writestr("merlion-cap.stl", stl(cap))
        archive.writestr("README.txt", guide)
    print("Cap bounds", cap.bounding_box())


if __name__ == "__main__":
    main()
