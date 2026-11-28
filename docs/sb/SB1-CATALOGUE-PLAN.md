# SB1 — Asset catalogue and catalogue diff (plan)

FMSB's `catalogue` builds searchable JSON indices (colours, tags, sprites, textures, fonts) from scanned bundles, with
colour clustering (`sklearn` k-means on dominant colours), content hashing and deduplication, and uploads them to a
Cloudflare R2 bucket; `catalogue-diff` compares two versions into a changelog (added/removed/modified per asset type,
JSON + HTML report).

Studio does not need the R2 part, and already has most inputs: the bundle inventory/registry (`inventory.*`,
`registry.*`), image catalog (names, sizes, formats), the style index, and version profiles (`update.*`).

## Plan

1. **Catalogue scan** (`catalog_scan.py`, job): for every UI bundle row in the registry, collect per asset: name, kind,
   bundle, path_id, GUID, size, dominant colours (Pillow on thumbnails — at most 3, quantised to a 4-bit-per-channel
   palette), USS classes that paint it (reuse `icon_classes`). Store under `workspace/catalog/<build>.json`.
2. **Colour clustering**: group assets by dominant colour into named buckets (no sklearn dependency: bucket by HSL
   hue sector + lightness band); expose `catalog.search colour=<hex> tolerance=` by nearest bucket, plus tag/text
   search over names and classes.
3. **Catalogue diff**: reuse the version-profile diff shape — for two catalog files, report added/removed/modified
   per kind (a modification = same name/GUID, different content hash or colours), each row linking to
   `graph.affected` so a project can see whether its pinned swaps moved. Output JSON + a small HTML report like
   `update.diff`.
4. **API**: `catalog.build` (job), `catalog.search`, `catalog.diff`; a Projects-view panel reuses the images browser.

Deliberately out: font/text extraction beyond names, sound assets, any upload.
