# Drink keychains implementation plan

**Goal:** Publish the five approved solid drink keychains with printable assets.
**Spec:** docs/superpowers/specs/2026-11-29-drink-keychains.md
**Architecture:** Blender evaluates the approved concept meshes; manifold3d unions each drink and partitions its colour regions. Reuse the existing A1 3MF and gallery viewer exporters. Keep drink metadata in scripts/drink-keychains/catalog.json, consumed by gallery sync.
**Execution:** Continue in this session using the existing Superpowers execution and verification workflow. The user has approved the concept and implementation.

- [x] Extract only the printed parts, increase raised-label thickness, and verify connected solids, open eyelets and separate colour volumes.
- [x] Export and inspect all five STL/3MF/viewer/Blender/preview sets. Slice each project with Bambu Studio and inspect results.
- [x] Add the products to the catalog and sync script, then update existing catalog/browser tests.
- [x] Verify build, desktop/mobile interaction, each product's workspace route and downloads. Review the full change.
- [ ] Commit, push and verify the deployed fourteen-product gallery.

Review focus: no hardware or display stands in downloads; no disconnected text or blocked eyelets; three or fewer filament assignments per product; exact agreement between displayed and downloadable geometry; no boba or removed clickers.

Verification: 27 unit tests and 12 desktop/narrow Playwright tests passed; production build passed. All five 3MFs slice in Bambu Studio without warnings, with every assigned colour used. Blender downloads contain one mesh with zero non-manifold edges. Independent review confirmed viewer triangles match the STL exactly. Physical print fit and loop strength remain untested.
