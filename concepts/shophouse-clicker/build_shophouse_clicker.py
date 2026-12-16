"""Shophouse keycap clicker concept (run inside Blender).

An original two-storey Singapore shophouse on an MX-style click switch.
The base is the street and the ground-floor shop; it holds the switch.
The cap is the upper storey and roof; it presses down 4 mm.
Front piers and party walls slide into pockets under the cap, so the
building reads as one piece and the cap cannot twist.
Bases join side by side with a dovetail, so a street can be built.

Units are millimetres. Switch numbers match the Kopitiam keycap clicker:
plate top at z 13.3 with a 1.5 mm clip lip, cap seated at z 17.1.
"""
import math
import os

import bmesh
import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(ROOT, "shophouse-clicker.blend")
RENDER = os.path.join(ROOT, "shophouse-clicker-v1.png")

SW = (0.0, 2.5)   # switch centre
CAP_Z = 17.1      # cap bottom at rest

STYLES = {
    "Pink": dict(wall="#F2B8B5", shutter="#3E8E7E", sign="#2B3A33", window="arch", has_cat=True),
    "Mint": dict(wall="#A8D8C4", shutter="#2F5D8A", sign="#7A1F1F", window="square", has_cat=False),
}
COMMON = dict(trim="#F6F1E7", roof="#C4643C", street="#9A9893", wood="#7A4E2D",
              glass="#26323A", gold="#D9A441", tile="#E7D7BC", tile2="#B5533C",
              cat="#E39A4B", switch="#3A3A3A", stem="#3B6FD9", pot="#B5533C", leaf="#4F8A3C")


def mat(name, hexcol):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    rgb = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c < 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.55
    m.diffuse_color = (*rgb, 1)
    return m


def obj_from_bm(bm, name, material):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def box(x0, x1, y0, y1, z0, z1, material, name="box"):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    return obj_from_bm(bm, name, material)


def cyl(r, length, loc, material, axis="z", seg=48, name="cyl"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=length)
    ob = obj_from_bm(bm, name, material)
    ob.location = loc
    if axis == "x":
        ob.rotation_euler = (0, math.pi / 2, 0)
    if axis == "y":
        ob.rotation_euler = (math.pi / 2, 0, 0)
    return ob


def prism(profile_yz, x0, x1, material, name="prism"):
    """Extrude a closed YZ polygon along X."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in profile_yz]
    b = [bm.verts.new((x1, y, z)) for y, z in profile_yz]
    n = len(a)
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name, material)


def prism_z(profile_xy, z0, z1, material, name="prism"):
    bm = bmesh.new()
    a = [bm.verts.new((x, y, z0)) for x, y in profile_xy]
    b = [bm.verts.new((x, y, z1)) for x, y in profile_xy]
    n = len(a)
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(bm, name, material)


def bake(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def cut(target, *cutters):
    for c in cutters:
        m = target.modifiers.new("cut", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
        if hasattr(m, "material_mode"):
            m.material_mode = "TRANSFER"
        c.hide_set(True)
        bake(target)
        bpy.data.objects.remove(c)
    return target


def join(objs, name):
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs,
                                   selected_objects=objs):
        bpy.ops.object.join()
    objs[0].name = name
    return objs[0]


def base(M):
    parts = []
    plinth = box(-14.6, 14.6, -14.6, 14.6, 0, 3, M["street"], "plinth")
    # dovetail: tongue on +x, matching slot (0.2 clearance) on -x
    tongue = [(14.5, -2.5), (17.1, -3.5), (17.1, 3.5), (14.5, 2.5)]
    slot = [(-14.7, -2.7), (-12.1, -3.7), (-12.1, 3.7), (-14.7, 2.7)]
    plinth = cut(plinth, prism_z(slot, -0.1, 3.1, M["street"]))
    parts += [plinth, prism_z(tongue, 0, 3, M["street"], "tongue")]
    # keyring eyelet at the back
    eye = cyl(3.5, 3, (0, 18.2, 1.5), M["street"])
    eye = cut(eye, cyl(2.0, 4, (0, 18.6, 1.5), M["street"]))
    parts += [eye, box(-3.5, 3.5, 14.0, 18.2, 0, 3, M["street"])]
    # five-foot way: Peranakan-style checker tiles
    for i in range(14):
        for j in range(4):
            col = M["tile"] if (i + j) % 2 else M["tile2"]
            x = -11.2 + i * 1.6
            y = -14.2 + j * 1.55
            parts.append(box(x, x + 1.6, y, y + 1.55, 2.9, 3.08, col))
    # ground-floor shop, party walls, front piers
    shop = box(-11.2, 11.2, -8, 13, 3, 13.3, M["wall"], "shop")
    shop = cut(shop,
               box(-9.05, 9.05, SW[1] - 9.05, SW[1] + 9.05, -0.2, 11.8, M["street"]),
               box(-7.05, 7.05, SW[1] - 7.05, SW[1] + 7.05, -0.1, 14, M["street"]),
               box(-4.5, 4.5, -8.2, -7.5, 3.2, 11.5, M["wood"]),
               box(-10, -6, -8.2, -7.5, 6, 10.5, M["glass"]),
               box(6, 10, -8.2, -7.5, 6, 10.5, M["glass"]))
    parts.append(shop)
    for x in (-3, 0, 3):  # folding door panels
        parts.append(box(x - 1.3, x + 1.3, -7.75, -7.5, 3.6, 11.0, M["wood"]))
    for x0 in (-10, 6):  # window grilles
        for k in range(1, 4):
            parts.append(box(x0 + k - 0.15 + (k - 1) * 0.0, x0 + k + 0.15, -7.85, -7.5, 6, 10.5, M["trim"]))
    parts += [box(-11.2, 11.2, -8, -6.5, 13.3, 18.5, M["wall"], "fascia"),
              box(-11.2, 11.2, 11.5, 13, 13.3, 18.5, M["wall"], "backwall")]
    for s in (-1, 1):
        parts.append(box(*sorted((s * 11.2, s * 13.2)), -9, 13, 3, 18.5, M["wall"]))
        parts.append(box(*sorted((s * 10.8, s * 13.2)), -12.4, -10, 3, 18.1, M["trim"]))
    if M["has_cat"]:  # the hidden detail: a cat napping by the pier
        parts.append(cyl(1.0, 2.6, (8.4, -11.6, 3.8), M["cat"], axis="x", seg=24))
        head = cyl(0.85, 1.4, (6.6, -11.6, 4.3), M["cat"], seg=24)
        parts += [head, cyl(0.35, 2.2, (10.2, -10.9, 3.4), M["cat"], axis="y", seg=12)]
        for dx in (-0.45, 0.45):
            ear = prism([(-0.3, 0), (0.3, 0), (0, 0.7)], 6.6 + dx - 0.2, 6.6 + dx + 0.2, M["cat"])
            ear.location = (0, -11.6, 5.0)
            parts.append(ear)
    return join(parts, "Base")


def cap(M):
    parts = []
    z0 = CAP_Z
    body = box(-14.4, 14.4, -13.6, 14.6, z0, 31.0, M["wall"], "upper")
    cutters = [
        box(-13.4, 13.4, -9.4, 13.4, z0 - 0.1, 24.1, M["street"]),      # slides over shop
        box(-13.5, -10.5, -12.7, -9.4, z0 - 0.1, 22.4, M["street"]),    # pier pockets
        box(10.5, 13.5, -12.7, -9.4, z0 - 0.1, 22.4, M["street"]),
    ]
    for cx in (-6.4, 6.4):
        if M["window"] == "arch":
            cutters += [box(cx - 3.3, cx + 3.3, -13.7, -12.8, 21.6, 26.6, M["glass"]),
                        cyl(3.3, 0.9, (cx, -13.25, 26.6), M["glass"], axis="y")]
        else:
            cutters.append(box(cx - 3.3, cx + 3.3, -13.7, -12.8, 21.6, 28.6, M["glass"]))
    body = cut(body, *cutters)
    parts.append(body)
    # stem boss with cross socket, hanging from the cavity roof
    boss = cyl(2.75, 7.05, (SW[0], SW[1], z0 + 3.525), M["wall"])
    boss = cut(boss, box(-2.075, 2.075, SW[1] - 0.66, SW[1] + 0.66, z0 - 0.1, z0 + 4, M["stem"]),
               box(-0.62, 0.62, SW[1] - 2.075, SW[1] + 2.075, z0 - 0.1, z0 + 4, M["stem"]))
    parts.append(boss)
    top = 28.4 if M["window"] == "square" else 29.7
    for cx in (-6.4, 6.4):
        for s in (-1, 1):  # louvred shutters, folded half open
            x0, x1 = sorted((cx + s * 0.15, cx + s * 3.1))
            parts.append(box(x0, x1, -13.25, -12.85, 21.8, top - 3.2 if M["window"] == "arch" else top, M["shutter"]))
            z = 22.2
            while z < (top - 3.4 if M["window"] == "arch" else top - 0.2):
                parts.append(box(x0 + 0.2, x1 - 0.2, -13.45, -13.2, z, z + 0.3, M["shutter"]))
                z += 0.75
        parts.append(box(cx - 3.8, cx + 3.8, -14.4, -13.5, 20.9, 21.6, M["trim"]))   # sill
        if M["window"] == "square":  # potted plant on the sill
            parts.append(cyl(0.9, 1.4, (cx + 2.2, -13.95, 22.3), M["pot"], seg=20))
            parts.append(cyl(1.1, 1.0, (cx + 2.2, -13.95, 23.4), M["leaf"], seg=20))
    for x in (-13.9, -0.8, 12.3):  # pilasters + capitals
        parts.append(box(x, x + 1.6, -14.1, -13.5, 21.6, 30.0, M["trim"]))
        parts.append(box(x - 0.25, x + 1.85, -14.35, -13.5, 29.2, 30.0, M["trim"]))
    parts.append(box(-11.6, 11.6, -14.2, -13.5, 17.6, 20.6, M["sign"], "signboard"))
    for x in (-6.3, -2.1, 2.1, 6.3):  # gold shop-name blocks
        parts.append(box(x - 1.2, x + 1.2, -14.45, -14.1, 18.3, 19.9, M["gold"]))
        parts.append(box(x - 0.2, x + 0.2, -14.6, -14.3, 18.0, 20.2, M["gold"]))
    parts.append(box(-14.8, 14.8, -14.3, 15.0, 30.0, 31.0, M["trim"], "cornice"))
    # pitched clay-tile roof, ridge parallel to the street, firewalls at the sides
    front, back, ridge = (-14.9, 31.0), (15.3, 31.0), (0.2, 37.5)
    parts.append(prism([front, back, ridge], -14.0, 14.0, M["roof"], "roof"))
    for s in (-1, 1):
        fw = [(-14.3, 31.0), (14.7, 31.0), (14.7, 31.8), (0.2, 38.3), (-14.3, 31.8)]
        parts.append(prism(fw, *sorted((s * 14.0, s * 14.4)), M["trim"]))
    for y0, z0_ in (front, back):
        dy, dz = ridge[0] - y0, ridge[1] - z0_
        L = math.hypot(dy, dz)
        ang = math.atan2(dz, dy)
        x = -13.2
        while x < 13.4:
            rib = cyl(0.35, L, ((x), (y0 + ridge[0]) / 2, (z0_ + ridge[1]) / 2 + 0.05), M["roof"], seg=12)
            rib.rotation_euler = (ang - math.pi / 2, 0, 0)
            parts.append(rib)
            x += 1.6
    parts.append(cyl(0.75, 28.0, (0, ridge[0], ridge[1]), M["trim"], axis="x", seg=24))
    return join(parts, "Cap")


def switch(M):
    parts = [box(-7, 7, -7 + SW[1], 7 + SW[1], 8.3, 13.3, M["switch"]),
             box(-7.8, 7.8, -7.8 + SW[1], 7.8 + SW[1], 13.3, 19.9, M["switch"]),
             cyl(2.6, 2.0, (0, SW[1], 20.9), M["stem"]),
             box(-2.0, 2.0, SW[1] - 0.6, SW[1] + 0.6, 21.9, 23.5, M["stem"]),
             box(-0.55, 0.55, SW[1] - 2.0, SW[1] + 2.0, 21.9, 23.5, M["stem"])]
    return join(parts, "Switch")


def build():
    sc = bpy.data.scenes.get("Shophouse clicker") or bpy.data.scenes.new("Shophouse clicker")
    if bpy.context.window:
        bpy.context.window.scene = sc
    for ob in list(sc.collection.objects):
        bpy.data.objects.remove(ob)
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = "MILLIMETERS"
    out = {}
    for i, (name, st) in enumerate(STYLES.items()):
        M = {k: mat(f"Shop {k} {v}", v) for k, v in {**COMMON, **st}.items() if isinstance(v, str) and v.startswith("#")}
        M.update({k: v for k, v in st.items() if not (isinstance(v, str) and v.startswith("#"))})
        b, c = base(M), cap(M)
        b.name, c.name = f"{name} base", f"{name} cap"
        dx = i * 29.2  # dovetails meet
        b.location.x = c.location.x = dx
        out[name] = (b, c, M)
    # exploded pink set to the left: base, switch, cap lifted
    M = out["Pink"][2]
    eb, ec, es = base(M), cap(M), switch(M)
    eb.name, ec.name, es.name = "Exploded base", "Exploded cap", "Exploded switch"
    for ob in (eb, ec, es):
        ob.location.x = -48
    es.location.z = 14
    ec.location.z = 34
    return sc


if __name__ == "__main__":
    build()
