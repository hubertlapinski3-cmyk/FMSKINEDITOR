# FM SKIN STUDIO revamp: Architecture and Implementation Guide

**Transcribed from the owner's image by Claude in chat, not a quote of a file.** Frozen history: do not edit; corrections and measured status are in `docs/UIDOCUMENT.md`. This replaces the earlier body of this file, which had been reconstructed from the owner's list and not from the image.

## Target Architecture
**UiDocument**: "Everything displayed by Skin Studio should ultimately belong to one UiDocument."

Branches of the UiDocument:
- RootNode
- Composition
- StyleSheets
- Dependencies
- SemanticMap
- UserOperations
- Diagnostics

## Canonical Unity Evidence Index
Recommended storage: SQLite. It becomes the source of truth for reconstruction and for AI tooling.

## Identity Model
- **Physical identity:** bundle, serialized file and PathID.
- **Logical identity:** Skin Studio's stable screen and node identity.

## Dependency Graph
- What does this asset use?
- What uses this asset?
- Cross-bundle resolution is mandatory.

## Complete Visual Tree Expansion
VisualTreeAsset, TemplateContainer, referenced template, nested template, children. Preserve original child order and instance identity.

## Extraction and Validation Tools
- **AssetRipper:** broad reconstruction and extraction.
- **UABEA:** forensic validator.
- **AssetStudio:** independent inventory and extraction reference.

## UiNode
Each reconstructed element becomes a UiNode with stable source provenance, with:
- `logical_id`
- `computed_style`
- `semantic_role`
- `edit_safety`

## Bottom panel
- Vanilla game + skin intent = generated modded game.
- New vanilla game + the same skin intent + revalidation = new generated modded game.
