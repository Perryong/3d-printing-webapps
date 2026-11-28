# Mini dumpling implementation plan

> Execute in this session using superpowers:executing-plans.

**Goal:** Replace the external dumpling link with an original printable clicker and publish it.
**Architecture:** Extend the existing clicker mesh/export pipeline. Keep the product slug, replace the external manifest with a local product, and remove unused external-card support.
**Tech stack:** manifold3d, NumPy, Bambu Studio, Blender, React, Playwright.
**Spec:** docs/superpowers/specs/2026-11-28-mini-dumpling-design.md

## Constraints and review focus

- Two connected printable objects with no switch geometry in downloaded files.
- Three non-overlapping colour regions mapped to three PLA filaments on an A1 0.4 mm profile.
- Shared MX interface and clear basket throughout a 4 mm click stroke.
- Stable gallery anchor, working viewer and workspace round trip.
- No references to the external creator for the original design; no retired assets reintroduced.

## Tasks

- [x] Add a geometry check for connected solids, colour partitions, socket clearance, travel and bed bounds; run it before implementation to verify failure.
- [x] Implement `scripts/kopitiam-clicker/mini_dumpling.py` and `mini-dumpling.json`; export STL set, separate parts ZIP, 3MF and viewer.
- [x] Render with the existing Blender script; visually inspect shape and verify 3MF parts/profile. Slice a temporary copy to check toolpaths without sending a print.
- [x] Update catalog, sync script and gallery tests. Remove the unused external-card variant and manifest.
- [x] Run geometry checks, unit tests, TypeScript check, production build and desktop/mobile browser tests.
- [ ] Review the completed change, commit/push, and verify live deployment and downloads.

## Execution notes

User has already chosen the original design and instructed implementation and website update. Continue without a further design approval round. Preserve the established mesh pipeline instead of introducing a second geometry kernel.


Validation: the final basket rim is 16.4 mm tall to conceal more of the switch. The geometry check confirms a clear 4 mm click stroke and a continuous socket roof. The exported project round-trip matches the source geometry and has three named PLA colour assignments, an A1 0.4 mm nozzle profile and no repaired mesh faces. Bambu Studio sliced the final project successfully with no warnings. A fresh review found no blocking issues. Unit tests: 27 passed. Desktop/mobile viewer tests: 10 passed. TypeScript and production build passed. Physical fit remains untested.
