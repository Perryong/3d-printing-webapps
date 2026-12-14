"""Publish the USB puck mood lamps (concepts/lamp-*) to the gallery.

uv run --with numpy python scripts/mood-lamps/build.py
"""
import json
import shutil
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/kopitiam-clicker"))
from viewer import write_viewer  # noqa: E402

# The viewer lights side faces at only 32-52% and clamps after, so a colour above 1 makes the shade read as lit.
GLOW = 1.8
SHARED = ROOT / "concepts/lamp-rib-bulb"  # base, diffuser and puck fit test are shared by every shade
NOTE = ("Parts ZIP: print the puck fit test first, then the base (dark PLA), diffuser and shade (white PLA). "
        "Print the shade in spiral vase mode with 0.6 mm line width and 0 bottom layers. "
        "Sliced Bambu Lab A1 files are included. Needs the Ø59.4 × 8 mm USB LED puck kit (not included). "
        "Fit and glow have not been physically tested.")
LAMPS = [  # display shade: hollow, open top; the vase-mode shade in the ZIP stays solid for slicing
    dict(slug="rib-bulb-lamp", title="Rib Bulb Mood Lamp", src=ROOT / "concepts/lamp-rib-bulb", shade="rib-bulb-shade",
         render="rib-bulb-v1.png", colour="#F3D9C8", dimensions="121 × 121 × 162 mm · 3 parts + USB LED puck (Ø59.4 mm)",
         description="A pleated, bulb-shaped mood lamp that glows from a USB LED puck. The shade prints in vase mode in about 75 minutes."),
    dict(slug="soft-twist-lamp", title="Soft Twist Mood Lamp", src=ROOT / "concepts/lamp-soft-twist", shade="soft-twist-shade",
         render="soft-twist-v1.png", colour="#C9D8C2", dimensions="91 × 91 × 172 mm · 3 parts + USB LED puck (Ø59.4 mm)",
         description="A slim, softly barrelled mood lamp whose ribs twist gently upward. Same USB LED puck and base as the rib bulb; the shade prints in vase mode in about 75 minutes."),
    dict(slug="rib-column-lamp", title="Rib Column Mood Lamp", src=ROOT / "concepts/lamp-rib-column", shade="rib-column-shade",
         render="rib-column-v1.png", colour="#F4ECDF", base="#8C6239", dimensions="78 × 78 × 172 mm · 3 parts + USB LED puck (Ø59.4 mm)",
         description="A straight fluted column of warm light on a wood-tone base. Same USB LED puck and base as the rib bulb; the shade has no overhangs and prints in vase mode in about 80 minutes."),
]

def read_stl(path):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    assert len(data) == 84 + 50 * n, f"{path.name} is not a binary STL"
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=n, offset=84)
    return rec["v"].reshape(-1, 3)  # 3 rows per triangle


def write_stl(path, tris):
    count = len(tris) // 3
    body = np.zeros(count, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    body["v"] = tris.reshape(count, 9)
    path.write_bytes(b"mood lamp".ljust(80, b" ") + struct.pack("<I", count) + body.tobytes())


def build(lamp):
    slug, src = lamp["slug"], lamp["src"]
    out = ROOT / "public/singapore-products" / slug
    out.mkdir(parents=True, exist_ok=True)
    parts = [(SHARED / "rib-bulb-base.stl", "Base", lamp.get("base", "#2A2B2E")), (SHARED / "rib-bulb-diffuser.stl", "Diffuser", "#FFF8EE"),
             (src / f"{lamp['shade']}-display.stl", "Shade", lamp["colour"])]
    meshes = [read_stl(f) for f, _, _ in parts]
    write_stl(out / f"{slug}.stl", np.concatenate(meshes))  # assembled, for preview and the print workspace

    payload = []
    for (_, label, colour), tris in zip(parts, meshes):
        verts, idx = np.unique(tris.round(4), axis=0, return_inverse=True)
        payload.append(dict(part=label, bedOffset=[0, 0, 0], vertices=verts.tolist(),
                            triangles=idx.reshape(-1, 3).tolist(),
                            color=[int(colour[i:i + 2], 16) / 255 * (GLOW if label == "Shade" else 1) for i in (1, 3, 5)]))
    write_viewer(out, slug, lamp["title"], payload)

    with zipfile.ZipFile(out / f"{slug}-parts.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in ["rib-bulb-puck-fit-test.stl", "rib-bulb-base.stl", "rib-bulb-diffuser.stl"]:
            z.write(SHARED / f, f)
        z.write(src / f"{lamp['shade']}-vase-mode.stl", f"{lamp['shade']}-vase-mode.stl")
        z.write(src / "README.md", "README.md")
        if src != SHARED:
            z.write(SHARED / "README.md", "README-base-and-diffuser.md")
        for f in sorted((SHARED / "sliced").glob("*/*.gcode.3mf")):
            if f.parent.name != "shade":
                z.write(f, f"bambu-a1-sliced/{f.name}")
        z.write(src / "sliced/shade/shade.gcode.3mf", "bambu-a1-sliced/shade.gcode.3mf")

    shutil.copy(src / lamp["render"], out / f"{slug}.png")
    shutil.copy(src / f"{slug}.blend", out / f"{slug}.blend")

    prefix = f"/singapore-products/{slug}/"
    print("wrote", slug, sorted(p.name for p in out.iterdir()))
    return dict(
        id=slug, title=lamp["title"], description=lamp["description"], dimensions=lamp["dimensions"],
        status="Test print", updated=True, printNote=NOTE,
        stl=prefix + f"{slug}.stl", stlLabel="Assembled STL", stlParts=prefix + f"{slug}-parts.zip",
        blend=prefix + f"{slug}.blend", preview=prefix + f"{slug}.png", viewer=prefix + "viewer.html",
    )


def main():
    catalog = [build(lamp) for lamp in LAMPS]
    (Path(__file__).parent / "catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main()
