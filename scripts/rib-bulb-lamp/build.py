"""Publish the rib bulb lamp (concepts/lamp-rib-bulb) to the gallery.

uv run --with numpy python scripts/rib-bulb-lamp/build.py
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

SRC = ROOT / "concepts/lamp-rib-bulb"
SLUG = "rib-bulb-lamp"
TITLE = "Rib Bulb Mood Lamp"
OUT = ROOT / "public/singapore-products" / SLUG
PARTS = [  # file, viewer label, colour (display shade: hollow, open top; the vase-mode file stays solid for slicing)
    ("rib-bulb-base.stl", "Base", "#2A2B2E"),
    ("rib-bulb-diffuser.stl", "Diffuser", "#FFF8EE"),
    ("rib-bulb-shade-display.stl", "Shade", "#F3D9C8"),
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
    path.write_bytes(b"rib bulb lamp".ljust(80, b" ") + struct.pack("<I", count) + body.tobytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    meshes = [read_stl(SRC / f) for f, _, _ in PARTS]
    write_stl(OUT / f"{SLUG}.stl", np.concatenate(meshes))  # assembled, for preview and the print workspace

    payload = []
    for (_, label, colour), tris in zip(PARTS, meshes):
        verts, idx = np.unique(tris.round(4), axis=0, return_inverse=True)
        payload.append(dict(part=label, bedOffset=[0, 0, 0], vertices=verts.tolist(),
                            triangles=idx.reshape(-1, 3).tolist(),
                            color=[int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
    write_viewer(OUT, SLUG, TITLE, payload)

    with zipfile.ZipFile(OUT / f"{SLUG}-parts.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in ["rib-bulb-puck-fit-test.stl", "rib-bulb-base.stl", "rib-bulb-diffuser.stl", "rib-bulb-shade-vase-mode.stl", "README.md"]:
            z.write(SRC / f, f)
        for f in sorted((SRC / "sliced").glob("*/*.gcode.3mf")):
            z.write(f, f"bambu-a1-sliced/{f.name}")

    shutil.copy(SRC / "rib-bulb-v1.png", OUT / f"{SLUG}.png")
    shutil.copy(SRC / f"{SLUG}.blend", OUT / f"{SLUG}.blend")

    prefix = f"/singapore-products/{SLUG}/"
    item = dict(
        id=SLUG, title=TITLE,
        description="A pleated, bulb-shaped mood lamp that glows from a USB LED puck. The shade prints in vase mode in about 75 minutes.",
        dimensions="121 × 121 × 162 mm · 3 parts + USB LED puck (Ø59.4 mm)",
        status="Test print", updated=True,
        printNote="Parts ZIP: print the puck fit test first, then the base (dark PLA), diffuser and shade (white PLA). "
                  "Print the shade in spiral vase mode with 0.6 mm line width and 0 bottom layers. "
                  "Sliced Bambu Lab A1 files are included. Needs the Ø59.4 × 8 mm USB LED puck kit (not included). "
                  "Fit and glow have not been physically tested.",
        stl=prefix + f"{SLUG}.stl", stlLabel="Assembled STL", stlParts=prefix + f"{SLUG}-parts.zip",
        blend=prefix + f"{SLUG}.blend", preview=prefix + f"{SLUG}.png", viewer=prefix + "viewer.html",
    )
    (Path(__file__).parent / "catalog.json").write_text(json.dumps([item], indent=2, ensure_ascii=False) + "\n")
    print("wrote", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
