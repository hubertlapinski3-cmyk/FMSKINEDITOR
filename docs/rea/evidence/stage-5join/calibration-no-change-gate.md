# The calibration no-change gate, re-run (2026-11-18)

What the reviewer asked: the calibration republished on set B and compared byte for byte with the pinned
artifact, not just the totals.

## The setup

- Scratch workspace `%TEMP%\\fm27se-calib-ws`: the B-era vanilla snapshot (18 bundles + manifest) and the
  B-era style-index cache (`cache\\styles4-21a642f528d4f719.json`) copied from the archived pre-re-read
  workspace (`Documents\\FMSKINSTUDIO\\studio-workspace-SNAPSHOT-20261117`), plus a `config.json` whose
  `aa_dir` points at the archived set B (`...\\set-B-dfa1892e\\StandaloneWindows64`).
- `FM27SE_WORKSPACE` pointed at the scratch workspace, so the LIVE workspace was not used and its caches were
  not touched.

## The commands

```
$env:FM27SE_WORKSPACE = "<scratch>"
python tools\\publish_calibration.py <out> --version 1.1.0        # NB: argv[1] is the OUT FOLDER (update_guide=True)
# the recorded run used the no-guide form:
python -c "from tools.publish_calibration import publish; publish(r'<out3>', update_guide=False, version='1.1.0')"
```
(A first call with `--out` misread argv and wrote a folder literally named `--out`; deleted. The renderer and
publisher code were not changed by any of this.)

## The result

```
TOTAL {'PASS': 638, 'FAIL': 80, 'N/A': 410} fixtures 18 | failures 80 origin 41 displaced 39
       grades {'measured fact': 57, 'magnitude only': 10, 'unexplained': 13} D 34

calibration-report.json | pinned 958327 788d70c16c065f7f | fresh 958327 788d70c16c065f7f | BYTE-IDENTICAL
calibration-report.md   | pinned 212259 d543250a638d3991 | fresh 212259 d543250a638d3991 | BYTE-IDENTICAL
NO-CHANGE GATE: PASS
```

The pinned SHA-256 values match `docs/UIDOCUMENT-GATEB.md`'s "Calibration reference" exactly
(`788d70c16c065f7ff075a764e30bd0baccae0cc68588a140b268022852bc5c24` and
`d543250a638d3991a0796fb0c71e2db65c6432c6e5b5f0968582e818adfe682c`). The uidoc/join/inspector work changed
nothing in the renderer, the cascade or the publisher: byte for byte, as Gate B required.

Note the intermediate bare `fixture run --report` publish (638/80/410, same totals) writes a SMALLER file: it
omits the publisher's examination/layers/pairing/grid sections. The gate uses `tools/publish_calibration.py`,
which is what produced the pinned artifact.
