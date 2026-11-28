#!/bin/sh
# Check B's index filter: remove the game-derived files from every tree in the rewritten range.
# --ignore-unmatch makes missing paths a no-op (the protected commit's tree does not carry them).
git rm -r --cached --ignore-unmatch -- \
  "docs/rea/evidence/fm27-set-c-il2cpp-20261117.json" \
  "docs/rea/evidence/stage-5join/reach-full-index.json" \
  "docs/rea/STAGE-2D-SQUADSCREEN-STYLING-MAP.md" \
  "docs/rea/evidence/stage-3d/native/addresses.json" \
  "docs/rea/evidence/stage-3d/native/callees.json" \
  "docs/rea/evidence/stage-3d/native/images.txt" \
  "docs/rea/evidence/stage-5join/goldenboy-diff.json" \
  "docs/rea/stage-3b-catalog-records.json"
exit 0
