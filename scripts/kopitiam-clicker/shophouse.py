"""Original two-storey shophouse clicker. Millimetres; then render.py -- shophouse-clicker.

Base = street + ground-floor shop, holds the MX switch (same cutout as the saucer).
Cap = upper storey + roof. Front piers and party walls slide into pockets under the
cap so the building reads as one piece and the cap cannot twist. Bases join side by
side with a sliding dovetail. Two caps fit the same base: spot the differences.
"""
import json
import math
import zipfile
from pathlib import Path

import manifold3d as mf
import numpy as np

from colour_projects import GALLERY, component, export_gallery_set, export_project
from geometry import stl

CREAM, TERRA, PINK, JADE = "#F6F1E7", "#C4643C", "#F2B8B5", "#5FA88C"
SW = 2.5        # switch centre y
CAP_Z = 17.1    # cap bottom at rest; plate top 13.3 as on the saucer


def box(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def zcyl(r, z0, z1, x=0, y=0, seg=48):
    return mf.Manifold.cylinder(z1 - z0, r, circular_segments=seg).translate((x, y, z0))


def xcyl(r, x0, x1, y, z, seg=32):
    return zcyl(r, 0, x1 - x0, seg=seg).rotate((0, 90, 0)).translate((x0, y, z))


def ycyl(r, y0, y1, x, z, seg=32):
    return zcyl(r, 0, y1 - y0, seg=seg).rotate((-90, 0, 0)).translate((x, y0, z))


def along_x(profile_yz, x0, x1):
    # (y, z, w) -> (w, y, z) is a rotation, so orientation is kept.
    return mf.CrossSection([profile_yz]).extrude(x1 - x0).warp(lambda p: (p[2] + x0, p[0], p[1]))


def along_y(profile_xz, y0, y1):
    # (x, z, w) -> (x, y1 - w, z) is a rotation.
    return mf.CrossSection([profile_xz]).extrude(y1 - y0).warp(lambda p: (p[0], y1 - p[2], p[1]))


def union(parts):
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add)


def clean(solid):
    # Drop zero-volume slivers that coplanar boolean cuts can leave behind.
    return union([p for p in solid.decompose() if p.volume() > 1e-3])


def layered(pieces):
    """Earlier pieces win; returns disjoint colour components and their union."""
    out, taken = [], mf.Manifold()
    for name, colour, solid in pieces:
        out.append(component(name, colour, clean(solid - taken)))
        taken = taken + solid
    return out, clean(union([s for _, _, s in out]))


def base():
    plinth = box(-14.6, 14.6, -14.6, 14.6, 0, 3) + box(-3.5, 3.5, 14, 18.2, 0, 3) + zcyl(3.5, 0, 3, 0, 18.2)
    # Sliding dovetail along y: flared tongue on +x, slot with 0.2 mm clearance on -x.
    plinth += along_y([(14.5, 0), (16.0, 0), (16.0, 2.2), (14.5, 1.4)], -14.6, 14.6)
    plinth -= along_y([(-14.7, -0.1), (-12.9, -0.1), (-12.9, 2.4), (-14.7, 1.6)], -14.7, 14.7)
    plinth -= zcyl(2.0, -0.1, 3.1, 0, 18.4)
    tiles = {0: [], 1: []}
    for i in range(14):
        for j in range(4):
            x, y = -11.2 + i * 1.6, -14.2 + j * 1.55
            tiles[(i + j) % 2].append(box(x, x + 1.6, y, y + 1.55, 2.6, 3.0))
    shop = box(-11.2, 11.2, -8, 13, 3, 13.3) + box(-11.2, 11.2, -8, -6.5, 13.3, 18.5) + box(-11.2, 11.2, 11.5, 13, 13.3, 18.5)
    for s in (-1, 1):
        shop += box(*sorted((s * 11.2, s * 13.2)), -9, 13, 3, 18.5)        # party walls
        shop += box(*sorted((s * 10.8, s * 13.2)), -12.4, -10, 3, 18.1)    # front piers
    door, windows = box(-4.5, 4.5, -8.1, -7.5, 3, 11.5), [box(x, x + 4, -8.1, -7.4, 6, 10.5) for x in (-10, 6)]
    shop -= union([door] + windows)
    shop += union([box(x0 + k - 0.3, x0 + k + 0.3, -7.6, -7.4, 6, 10.5) for x0 in (-10, 6) for k in (1, 2, 3)])
    paint = union([box(-4.5, 4.5, -7.8, -7.5, 3, 11.5)] + [box(x, x + 4, -7.5, -7.4, 6, 10.5) for x in (-10, 6)])
    paint -= union([box(x - 0.2, x + 0.2, -7.9, -7.6, 3, 11.5) for x in (-1.5, 1.5)])  # folding-door joints
    cat = (xcyl(1.0, 7.1, 9.7, -11.6, 3.8) + zcyl(0.85, 3.6, 5.0, 6.6, -11.6, 24)
           + ycyl(0.4, -11.6, -9.9, 10.0, 3.35))
    for dx in (-0.45, 0.45):
        cat += along_x([(-0.35, 4.9), (0.35, 4.9), (0, 5.6)], 6.6 + dx - 0.2, 6.6 + dx + 0.2).translate((0, -11.6, 0))
    chamber = box(-9.05, 9.05, SW - 9.05, SW + 9.05, -0.2, 11.8) + box(-7.05, 7.05, SW - 7.05, SW + 7.05, -0.1, 14)
    pieces = [("Ginger cat", TERRA, cat), ("Cream tiles", CREAM, union(tiles[0])), ("Jade tiles", JADE, union(tiles[1])),
              ("Jade doors and windows", JADE, paint), ("Cream shop", CREAM, shop),
              ("Terracotta street", TERRA, plinth)]
    pieces = [(n, c, s - chamber) for n, c, s in pieces]
    return layered(pieces)


def cap(walls, accent, arched):
    """Built in place on the base, then lowered to the bed."""
    z0 = CAP_Z
    body = box(-14.4, 14.4, -13.6, 14.6, z0, 31.0)
    hollow = (box(-13.5, 13.5, -9.4, 13.4, z0 - 0.1, 24.1)
              + box(-13.5, -10.5, -12.7, -9.3, z0 - 0.1, 22.4) + box(10.5, 13.5, -12.7, -9.3, z0 - 0.1, 22.4))
    boss = zcyl(2.75, z0, 24.2, 0, SW) - box(-2.075, 2.075, SW - 0.66, SW + 0.66, z0 - 0.1, z0 + 4) \
        - box(-0.62, 0.62, SW - 2.075, SW + 2.075, z0 - 0.1, z0 + 4)
    trim, accents, extra = [], [], []
    openings = []
    for cx in (-6.4, 6.4):
        top = 26.6 if arched else 28.6
        openings.append(box(cx - 3.3, cx + 3.3, -13.7, -12.8, 21.6, top))
        if arched:
            openings.append(ycyl(3.3, -13.7, -12.8, cx, 26.6, 48))
        for s in (-1, 1):  # louvred shutters, closed
            x0, x1 = sorted((cx + s * 0.15, cx + s * 3.1))
            leaf = box(x0, x1, -13.35, -12.8, 21.6, top)
            for k in range(int((top - 22.2) / 0.9)):
                z = 22.2 + k * 0.9
                leaf -= box(x0 + 0.5, x1 - 0.5, -13.45, -13.15, z, z + 0.4)
            accents.append(leaf)
        trim.append(box(cx - 3.8, cx + 3.8, -14.4, -13.5, 20.9, 21.6))     # sill
        if not arched:  # pot of bougainvillea on each sill
            extra.append(("Terracotta pots", TERRA, zcyl(0.9, 21.6, 23.0, cx + 2.4, -13.95, 24)))
            extra.append(("Bougainvillea", PINK if walls == JADE else JADE,
                          mf.Manifold.sphere(1.15, 24).translate((cx + 2.4, -13.95, 23.6))))
    if arched:
        accents.append(union([ycyl(3.3, -13.35, -12.8, cx, 26.6, 48) - box(cx - 4, cx + 4, -14, -12, 20, 26.6)
                              for cx in (-6.4, 6.4)]) - union([box(cx - 0.15, cx + 0.15, -14, -12, 26, 30) for cx in (-6.4, 6.4)]))
    for x in (-13.9, -0.8, 12.3):  # pilasters with capitals
        trim += [box(x, x + 1.6, -14.1, -13.5, 21.6, 30.0), box(x - 0.25, x + 1.85, -14.35, -13.5, 29.2, 30.0)]
    trim.append(box(-14.8, 14.8, -14.3, 15.0, 30.0, 31.0))                 # cornice
    letters = []
    for x in (-6.3, -2.1, 2.1, 6.3):  # raised shop-name characters
        letters += [box(x - 1.2, x + 1.2, -14.5, -14.1, 18.4, 18.8), box(x - 1.2, x + 1.2, -14.5, -14.1, 19.4, 19.8),
                    box(x - 0.2, x + 0.2, -14.5, -14.1, 18.0, 20.2)]
    sign = box(-11.6, 11.6, -14.2, -13.5, 17.6, 20.6)
    front, back, ridge = (-14.9, 31.0), (15.3, 31.0), (0.2, 37.5)
    roof = along_x([front, back, ridge], -14.0, 14.0)
    ribs = []
    for (y0, zz) in (front, back):
        dy, dz = ridge[0] - y0, ridge[1] - zz
        length, ang = math.hypot(dy, dz), math.degrees(math.atan2(dz, dy))
        for x in np.arange(-13.2, 13.3, 1.6):
            ribs.append(zcyl(0.45, -length / 2, length / 2, seg=16).rotate((ang - 90, 0, 0))
                        .translate((x, (y0 + ridge[0]) / 2, (zz + ridge[1]) / 2 + 0.1)))
    roof += union(ribs) ^ box(-14.0, 14.0, front[0], back[0], 31.0, 40)
    fire = [along_x([(-14.3, 31.0), (14.7, 31.0), (14.7, 31.8), (0.2, 38.3), (-14.3, 31.8)], *sorted((s * 14.0, s * 14.4)))
            for s in (-1, 1)]
    trim += fire + [xcyl(0.75, -14.0, 14.0, ridge[0], ridge[1], 24)]
    pieces = extra + [("Cream trim and lettering", CREAM, union(trim + letters)),
                      ("Signboard and shutters", accent, union(accents + [sign])),
                      ("Terracotta roof", TERRA, roof),
                      ("Walls", walls, body - union(openings))]
    pieces = [(n, c, s - hollow) for n, c, s in pieces]
    pieces[-1] = (pieces[-1][0], pieces[-1][1], pieces[-1][2] + boss)
    comps, whole = layered(pieces)
    lower = lambda s: s.translate((0, 0, -CAP_Z))
    return [(n, c, lower(s)) for n, c, s in comps], lower(whole)


def main():
    product = json.loads(Path(__file__).with_name("shophouse.json").read_text())
    base_parts, base_solid = base()
    pink_parts, pink = cap(PINK, JADE, arched=True)
    jade_parts, jade = cap(JADE, PINK, arched=False)
    for name, solid in [("base", base_solid), ("pink", pink), ("jade", jade)]:
        assert solid.status() == mf.Error.NoError and len(solid.decompose()) == 1, name
    for solid in (pink, jade):
        for travel in np.linspace(0, 4, 17):
            assert (solid.translate((0, 0, CAP_Z - travel)) ^ base_solid).volume() < 1e-6, travel
    # The neighbour's tongue slides into this base's slot without touching it.
    assert (base_solid.translate((29.2, 0, 0)) ^ base_solid).volume() < 1e-6
    objects = {
        "Shop base": base_parts,
        "Pink upper floor": pink_parts,
        "Jade upper floor": jade_parts,
    }
    slug = product["id"]
    folder = GALLERY / slug
    folder.mkdir(exist_ok=True)
    export_gallery_set(folder, slug, product["title"], objects,
                       {"Shop base": base_solid, "Pink upper floor": pink, "Jade upper floor": jade}, glow=1.9)
    export_project(folder, slug, objects, [CREAM, TERRA, PINK, JADE])
    guide = """ORIGINAL SHOPHOUSE CLICKER
Print the shop base and either upper floor at 100% scale, in millimetres.
Use the 3MF for colours: 1 cream, 2 terracotta, 3 pink, 4 jade.
Open it as a project in Bambu Studio and match these to your AMS Lite spools.
A1 0.4 mm nozzle, 0.20 mm layers, PLA. Slice and inspect before printing.
Print the base flat. Print each upper floor roof-up, with the open cavity on the plate.
Keep support material out of the small cross recess.

Add one full-height plate-mount MX-style clicky switch with a cross stem.
Push the switch into the square opening until the clips engage. Lower the
upper floor so the front pillars and side walls slide into its pockets, then
press it onto the stem. Slide two bases together front-to-back on the
dovetail to build a street. A metal split ring fits the back eyelet.
The switch and ring are separate hardware, not printed parts.
No wiring is required. Test switch fit, travel, pillar slides and dovetail before use.
Original geometry made for this collection.
"""
    with zipfile.ZipFile(folder / "shophouse-stl-parts.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("shop-base.stl", stl(base_solid))
        archive.writestr("pink-upper-floor.stl", stl(pink))
        archive.writestr("jade-upper-floor.stl", stl(jade))
        archive.writestr("README.txt", guide)
    print("Base", base_solid.bounding_box(), "Cap", pink.bounding_box())


if __name__ == "__main__":
    main()
