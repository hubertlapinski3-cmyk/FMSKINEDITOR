# SB1 — Bundle-route font swap for Studio (proposal + test plan)

FM Skin Builder refuses (or converts) a font whose table format does not match the game asset: TTF has a `glyf`
table, OTF has CFF; Unity renders them through different Unity font asset references, so a mismatch renders nothing.
Studio's native route sidesteps this (the skin folder carries the file and a `url()` rule), but a **bundles** project
has no font route today.

## Proposal

1. `fonts.py` (new): scan the snapshot bundles for `Font` and `TMP_FontAsset` objects (name, bundle, path_id, format
   detected from the referenced file data — TTF `\x00\x01\x00\x00|true|ttcf`, OTF `OTTO`).
2. Project model: `font_swaps` gains an optional bundle target `{"token": "--...", "source": "file.ttf",
   "target": {"bundle": ..., "path_id": ...}}` (validated: token XOR target).
3. Build (bundle route): write the replacement file's bytes into the target bundle as a new TextAsset-backed font
   resource and repoint the Font asset's data — same transaction, gate and verification as image swaps; refuse a
   format mismatch with the game asset (offer conversion later, do not convert silently in v1).
4. `edit.read` on a Font asset surfaces the format evidence so the refusal is explainable.

## Test plan (no game launch needed)

1. Unit: magic-byte classifier on synthetic TTF/OTF bytes (fixture strings).
2. Unit: model validation — a swap with both token and target, or neither, is refused.
3. Integration on synthetic bundles (UnityPy writer, like the image-swap tests): patch a Font asset in a copy, re-read
   the bundle, assert the referenced font data bytes hash-equal the replacement and the format matches.
4. Gate: a deliberate TTF-for-OTF swap must be refused with the plain-words reason.
5. Launch test (later prompt, game running): load a screen using the swapped token, screenshot through the inspector,
   compare with `verify.screenshot`.
